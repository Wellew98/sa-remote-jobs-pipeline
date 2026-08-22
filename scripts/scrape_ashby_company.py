"""
scrape_ashby_company.py — generic single-company Ashby scraper.

New ATS type surfaced by the 2026-08-19 Tier A research round (Hire Hangar).
Ashby's public posting-api returns the FULL job list AND full descriptions
in one call (no per-job detail fetch needed, unlike Workable):

    https://api.ashbyhq.com/posting-api/job-board/{slug}

Stores an adapter payload shaped like normalise_jobs.py already expects
(title/description/requirementsSection/department/location/remote/workplace/
employmentType/published/company/url) so normalise_jobs.py needs NO changes
- it's source-agnostic as long as the payload dict has these keys, same
approach scrape_workable_search.py and scrape_workable_company.py rely on.

RULE 3 (never publish on-site/hybrid) enforced at scrape time via `workplaceType`.
RULE 1: SA-relevance filtering here only decides what's worth showing DeepSeek,
never eligibility itself - checks the structured `location`/`secondaryLocations`
fields for South Africa, which Ashby exposes directly (no keyword guessing).

Usage:
  python scrape_ashby_company.py --account hirehangar --source hire_hangar \
      --company-slug hire-hangar --company-name "Hire Hangar"

ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import pipeline_guard as G
import json, sqlite3, hashlib, sys, os, argparse, re
from datetime import datetime, timezone
from urllib.request import Request

# Sends SARemoteJobsBot, falls back to a browser UA on 403. Every board we
# scrape was measured accepting the bot string on 2026-08-22.
from http_client import urlopen

from scrape_workable_search import slugify as company_slugify  # never drift

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")

API_URL = "https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true"

WORKPLACE_MAP = {"remote": "remote", "hybrid": "hybrid", "onsite": "on_site", "on-site": "on_site"}


def fetch(url):
    req = Request(url, headers={"Accept": "application/json"})
    with urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def is_south_africa(job):
    """Structured location check - Ashby exposes country in the address
    object for both the primary and secondary locations."""
    locs = [job.get("location") or ""]
    for sl in job.get("secondaryLocations") or []:
        loc_text = sl.get("location") or ""
        country = ((sl.get("address") or {}).get("postalAddress") or {}).get("addressCountry") or ""
        locs.append(loc_text)
        locs.append(country)
    text = " | ".join(locs).lower()
    return "south africa" in text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--account", required=True, help="Ashby job-board slug")
    ap.add_argument("--source", required=True)
    ap.add_argument("--company-slug", required=True)
    ap.add_argument("--company-name", required=True)
    ap.add_argument("--company-domain", default=None)
    ap.add_argument("--company-kind", default="agency")
    args = ap.parse_args()

    if company_slugify(args.company_name) != args.company_slug:
        print(f"FAIL: --company-name '{args.company_name}' slugifies to "
              f"'{company_slugify(args.company_name)}', not --company-slug '{args.company_slug}'.")
        sys.exit(1)

    db = sqlite3.connect(DB_PATH)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    db.execute("""INSERT OR IGNORE INTO companies (slug, name, domain, kind, created_at, updated_at)
                  VALUES (?,?,?,?,?,?)""",
               (args.company_slug, args.company_name, args.company_domain,
                args.company_kind, now_iso, now_iso))
    db.commit()

    print(f"Fetching {args.company_name} ({args.account}) Ashby job board...")
    data = fetch(API_URL.format(slug=args.account))
    jobs = data.get("jobs", [])
    print(f"  Found {len(jobs)} total jobs")

    sa_jobs = [j for j in jobs if is_south_africa(j)]
    print(f"  {len(sa_jobs)} South Africa-located")

    stored = skipped = dropped_onsite = dropped_hybrid = 0
    desc_lengths = []

    for j in sa_jobs:
        wp_raw = str(j.get("workplaceType", "")).lower()
        wp = WORKPLACE_MAP.get(wp_raw, "unknown" if not wp_raw else wp_raw)
        if wp == "on_site":
            dropped_onsite += 1
            continue
        if wp == "hybrid":
            dropped_hybrid += 1
            continue

        desc = j.get("descriptionPlain") or ""
        desc_lengths.append(len(desc))

        adapter = {
            "title": j.get("title", ""),
            "description": desc,
            "requirementsSection": "",
            "department": [j.get("department") or j.get("team") or ""],
            "location": {"countryName": "South Africa", "city": ""},
            "remote": bool(j.get("isRemote")),
            "workplace": wp,
            "employmentType": j.get("employmentType"),
            "published": j.get("publishedAt"),
            "company": {"title": args.company_name, "website": None, "image": None},
            "url": j.get("applyUrl") or j.get("jobUrl") or "",
        }

        source_uid = j.get("id")
        payload = json.dumps(adapter, ensure_ascii=False)
        content_hash = hashlib.sha256(payload.encode()).hexdigest()

        existing = db.execute("SELECT id, content_hash FROM raw_jobs WHERE source=? AND source_uid=?",
                              (args.source, source_uid)).fetchone()
        if existing and existing[1] == content_hash:
            skipped += 1
            continue
        if existing:
            db.execute("UPDATE raw_jobs SET payload=?, content_hash=?, scraped_at=? WHERE id=?",
                       (payload, content_hash, now_iso, existing[0]))
        else:
            db.execute("INSERT INTO raw_jobs (source, source_uid, url, content_hash, payload, scraped_at) "
                       "VALUES (?,?,?,?,?,?)", (args.source, source_uid, adapter["url"], content_hash, payload, now_iso))
        stored += 1

    db.commit()

    # Unpublish jobs no longer live
    live_ids = set(j.get("id") for j in jobs)
    # GUARDED 2026-08-22. This used to unpublish every stored job whose id
    # was absent from the fetch, with no floor - so a 200 carrying an empty
    # list emptied the source. See pipeline_guard.py.
    G.mark_seen(db, args.source, live_ids)
    unpublished, guard_status, guard_note = G.guard_unpublish(
        db, args.source, live_ids, len(jobs), stored=stored, unchanged=skipped)
    if guard_note:
        print("GUARD: %s" % guard_note)
    db.commit()

    desc_lengths.sort()
    n = len(desc_lengths)
    median_desc = desc_lengths[n // 2] if n else 0

    print(f"\n--- {args.company_name} (Ashby) SCRAPE COMPLETE ---")
    print(f"Stored: {stored} | Skipped (unchanged): {skipped}")
    print(f"Dropped on-site: {dropped_onsite} | Dropped hybrid: {dropped_hybrid} (RULE 3)")
    print(f"Median description length: {median_desc}")
    if unpublished:
        print(f"Unpublished {unpublished} jobs no longer live")
    print(f"NEXT: python normalise_jobs.py --source {args.source}")
    db.close()


if __name__ == "__main__":
    main()
