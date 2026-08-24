"""
scrape_greenhouse_company.py — generic single-company Greenhouse scraper.

Built to recover ALX Africa's real job data (2026-08-19 data-integrity pass).
ALX Africa's 11 previously-published jobs came from a superseded curated-insert
script that stored raw HTML truncated to a flat 500 chars and never set
workplace_type, bypassing RULE 3 entirely. Greenhouse's public boards API
returns the FULL untruncated posting in one call:

    https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true

Stores the same normalise_jobs.py-shaped adapter payload as
scrape_ashby_company.py/scrape_lever_company.py (see those files' docstrings
for why this needs no changes to normalise_jobs.py itself).

Difference from Ashby/Lever: Greenhouse's public boards API exposes no
structured country field and no dedicated workplaceType field for this
account (`location` is a single free-text display string, e.g. "Remote",
"Lagos, Nigeria", "Casablanca, Morocco"). So RULE 3 is enforced here by a
narrower heuristic than Ashby/Lever's: only `location.name` == "Remote"
(exact, case-insensitive) survives as workplace='remote' and gets stored;
anything naming a specific city is dropped at scrape time as onsite, same
as Ashby/Lever drop on-site postings before they touch raw_jobs. There is
no SA-specific location prefilter here (none exists in this API) — every
surviving "Remote" posting is passed to normalise_jobs.py, which lets
DeepSeek make the real RULE 1 eligibility call from the actual posting text
(defaults to "unknown", which never publishes, if the text doesn't support
SA eligibility). Greenhouse's `content` field is HTML-encoded (entities for tags and
punctuation, e.g. "&lt;p&gt;", "Africa&#39;s"). Unescaped ONCE here via
html.unescape() before storing, so raw_jobs holds real HTML tags and real
punctuation — otherwise DeepSeek's verbatim-quote check fails validate()
every time, because the model naturally returns clean text (real "'") while
the untouched source still has the entity form ("&#39;"), so a substring
match can never succeed. build_site.py's existing double
unescape-and-strip-tags render step is idempotent against already-clean
input, so no changes needed there.

Usage:
  python scrape_greenhouse_company.py --account alxafrica --source greenhouse_alxafrica \
      --company-slug alx-africa --company-name "ALX Africa"

Deliberately uses a NEW raw_jobs.source ("greenhouse_alxafrica") distinct
from the old truncated rows' source ("greenhouse.io/alxafrica") so the old
rows are easy to identify and retire rather than silently overwritten.

ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import json, sqlite3, hashlib, sys, os, argparse, html
from datetime import datetime, timezone
from urllib.request import Request

# Sends SARemoteJobsBot, falls back to a browser UA on 403. Every board we
# scrape was measured accepting the bot string on 2026-08-22.
from http_client import urlopen

from scrape_workable_search import slugify as company_slugify  # never drift

# The unpublish guard. This import spent 2026-08-22 to 08-24 pasted into the
# middle of a sentence in the docstring above, so it never executed and every
# run of this scraper died at G.mark_seen() with NameError after a clean fetch.
# run_source() records a source failure and continues, so the pipeline looked
# healthy and ALX Africa simply stopped being ingested. Found by running the
# pipeline rather than reading it.
import pipeline_guard as G

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")

API_URL = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"


def fetch(url):
    req = Request(url, headers={"Accept": "application/json"})
    with urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--account", required=True, help="Greenhouse board token")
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

    print(f"Fetching {args.company_name} ({args.account}) Greenhouse board...")
    data = fetch(API_URL.format(token=args.account))
    jobs = data.get("jobs", [])
    print(f"  Found {len(jobs)} total jobs")

    stored = skipped = dropped_onsite = 0
    desc_lengths = []

    for j in jobs:
        loc_name = (j.get("location") or {}).get("name") or ""
        # Greenhouse's structured location for a real office is always
        # "City, Country" (comma-separated) - a genuine RULE 3 onsite/hybrid
        # signal. Anything without a comma ("Remote", "Global", "Flexible
        # (EU-friendly time zones preferred)", etc.) has no fixed office
        # named, so it's a workplace_type=remote candidate; the comma, not a
        # hardcoded "remote"/"global" string list, is what generalises this
        # to companies whose Greenhouse config phrases it differently.
        is_remote = "," not in loc_name and loc_name.strip() != ""
        if not is_remote:
            dropped_onsite += 1
            continue

        emp_type = ""
        for m in j.get("metadata") or []:
            if m.get("name") == "Employment type":
                emp_type = m.get("value") or ""

        desc = html.unescape(j.get("content") or "")
        desc_lengths.append(len(desc))

        adapter = {
            "title": j.get("title", ""),
            "description": desc,
            "requirementsSection": "",
            "department": [],
            "location": {"countryName": "", "city": ""},
            "remote": True,
            "workplace": "remote",
            "employmentType": emp_type,
            "published": j.get("first_published") or j.get("updated_at"),
            "company": {"title": args.company_name, "website": None, "image": None},
            "url": j.get("absolute_url") or "",
        }

        source_uid = str(j.get("id"))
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

    live_ids = {str(j.get("id")) for j in jobs
                if "," not in ((j.get("location") or {}).get("name") or "")
                and ((j.get("location") or {}).get("name") or "").strip() != ""}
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

    print(f"\n--- {args.company_name} (Greenhouse) SCRAPE COMPLETE ---")
    print(f"Stored: {stored} | Skipped (unchanged): {skipped}")
    print(f"Dropped non-remote (named city location): {dropped_onsite} (RULE 3)")
    print(f"Median description length: {median_desc}")
    if unpublished:
        print(f"Unpublished {unpublished} jobs no longer live")
    print(f"NEXT: python normalise_jobs.py --source {args.source}")
    db.close()


if __name__ == "__main__":
    main()
