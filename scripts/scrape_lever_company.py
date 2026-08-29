"""
scrape_lever_company.py — generic single-company Lever scraper.

New ATS type surfaced by the 2026-08-19 Tier A research round (Welo Data,
Appen/CrowdGen). Lever's public postings API returns the full list and full
descriptions in one call, same shape convenience as Ashby:

    https://api.lever.co/v0/postings/{slug}?mode=json

Stores the same normalise_jobs.py-shaped adapter payload as
scrape_ashby_company.py - see that file's docstring for why.

RULE 3 enforced via the posting's own `workplaceType` field.
RULE 1: SA-relevance filtering here only decides what's worth showing
DeepSeek - checks `categories.location` / `categories.allLocations`, which
Lever exposes directly, never keyword-guessing the description.

Usage:
  python scrape_lever_company.py --account weloglobal --source welo_data \
      --company-slug welo-data --company-name "Welo Data"

  # EU-hosted board (jobs.eu.lever.co/...) - the US API 404s for these:
  python scrape_lever_company.py --account lionbridge --base-url https://api.eu.lever.co \
      --source lever_lionbridge --company-slug lionbridge --company-name Lionbridge

ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import pipeline_guard as G
import json, sqlite3, hashlib, sys, os, argparse, re
import html as _html
from datetime import datetime, timezone
from urllib.request import Request

# Sends SARemoteJobsBot, falls back to a browser UA on 403. Every board we
# scrape was measured accepting the bot string on 2026-08-22.
from http_client import urlopen

from scrape_workable_search import slugify as company_slugify  # never drift

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")

API_URL = "{base}/v0/postings/{slug}?mode=json"

# Lever runs regional instances, and a board on one is a 404 on the other -
# there is no cross-region fallback. Lionbridge is served from the EU instance
# (its live apply links are jobs.eu.lever.co/lionbridge/...), and every guess
# at api.lever.co - lionbridge, lionbridge-technologies, lionbridge-ai - 404s.
# Default stays the US instance; pass --base-url for an EU-hosted board.
DEFAULT_BASE_URL = "https://api.lever.co"

WORKPLACE_MAP = {"remote": "remote", "hybrid": "hybrid", "onsite": "on_site", "on-site": "on_site"}


def fetch(url):
    req = Request(url, headers={"Accept": "application/json"})
    with urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def html_to_text(raw):
    """Lever's *Plain fields are empty on a sizeable minority of postings while
    the HTML ones carry the full text (28 of Assist World's 96 SA roles, each
    ~4.3k chars). Reading only the Plain field silently produced near-empty
    descriptions, which then cannot support a RULE 1 eligibility judgement."""
    if not raw:
        return ""
    text = re.sub(r'<(br|/p|/div|/li|/h[1-6])\s*/?>', '\n', raw, flags=re.I)
    text = re.sub(r'<li[^>]*>', '- ', text, flags=re.I)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = _html.unescape(text)
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
    return text.strip()


def best_text(job, *field_pairs):
    """First non-empty of each (plain_field, html_field) pair, in order."""
    for plain, htmlf in field_pairs:
        val = (job.get(plain) or "").strip()
        if val:
            return val
        val = html_to_text(job.get(htmlf))
        if val:
            return val
    return ""


def is_south_africa(job):
    cats = job.get("categories") or {}
    all_locs = cats.get("allLocations") or []
    loc = cats.get("location") or ""
    if any((l or "").strip().lower() == "south africa" for l in all_locs):
        return True
    if (loc or "").strip().lower() == "south africa":
        return True
    return (job.get("country") or "").strip().upper() == "ZA"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--account", required=True, help="Lever job-board slug")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL,
                    help="Lever API instance, e.g. https://api.eu.lever.co for "
                         "an EU-hosted board (default: %s)" % DEFAULT_BASE_URL)
    ap.add_argument("--source", required=True)
    ap.add_argument("--company-slug", required=True)
    ap.add_argument("--company-name", required=True)
    ap.add_argument("--company-domain", default=None)
    ap.add_argument("--company-kind", default="employer")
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

    print(f"Fetching {args.company_name} ({args.account}) Lever board...")
    jobs = fetch(API_URL.format(base=args.base_url.rstrip("/"), slug=args.account))
    print(f"  Found {len(jobs)} total postings")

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

        desc = best_text(j, ("descriptionPlain", "description"),
                            ("descriptionBodyPlain", "descriptionBody"))
        extra = best_text(j, ("additionalPlain", "additional"))
        desc_lengths.append(len(desc))

        cats = j.get("categories") or {}
        # Report EVERY location Lever lists, not just the primary one. Assist
        # World posts 40 roles whose primary location is "Philippines" while
        # allLocations is ["Philippines", "South Africa"] - showing only the
        # primary made the model read those as excluding South Africa when the
        # board explicitly lists it as eligible.
        all_locs = [l.strip() for l in (cats.get("allLocations") or []) if (l or "").strip()]
        primary = (cats.get("location") or "").strip()
        if primary and primary not in all_locs:
            all_locs.insert(0, primary)
        loc_label = ", ".join(all_locs) if all_locs else "South Africa"
        adapter = {
            "title": j.get("text", ""),
            "description": desc,
            "requirementsSection": extra,
            "department": [cats.get("department") or cats.get("team") or ""],
            "location": {"countryName": loc_label, "city": ""},
            "remote": wp == "remote",
            "workplace": wp,
            "employmentType": cats.get("commitment"),
            "published": None,
            "company": {"title": args.company_name, "website": None, "image": None},
            "url": j.get("applyUrl") or j.get("hostedUrl") or "",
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

    print(f"\n--- {args.company_name} (Lever) SCRAPE COMPLETE ---")
    print(f"Stored: {stored} | Skipped (unchanged): {skipped}")
    print(f"Dropped on-site: {dropped_onsite} | Dropped hybrid: {dropped_hybrid} (RULE 3)")
    print(f"Median description length: {median_desc}")
    if unpublished:
        print(f"Unpublished {unpublished} jobs no longer live")
    print(f"NEXT: python normalise_jobs.py --source {args.source}")
    db.close()


if __name__ == "__main__":
    main()
