"""
scrape_somewhere.py - Somewhere (somewhere.com) job scraper.

somewhere.com/jobs serves no listings to a plain fetch: it is a Webflow shell
wrapping an iframe to a Next.js app that loads its jobs client-side. That app
talks to a tRPC endpoint which IS reachable directly, unauthenticated:

    GET https://salarycalculator.somewheretypingtest.com/api/trpc/jobs.getJobs
        ?input={"json":{"query":"","limit":100,"cursor":N}}

`limit` caps at 100 per page; `cursor` is a 1-based page number. The response
carries totalCount / nextCursor / hasNextPage. Same category of undocumented-
but-public endpoint as the Workable cross-customer search this project already
depends on. Somewhere runs on RecruitCRM and posts on behalf of client
companies, so apply URLs point at recruitcrm.io.

RULE 3 is enforced on the platform's own structured `custom_fields -> Type of
Job` value, never guessed from description text.
RULE 1: SA filtering here only decides what DeepSeek gets to see. The full
`country` list is passed through as location context so the model can judge
eligibility from what Somewhere actually publishes.

SALARY IS DELIBERATELY NOT IMPORTED. The rows carry min/max_annual_salary and
a salary_type, but `currency_id` cannot be resolved from this API (2 on ~447
rows, 108 on 9 with ZAR-looking 20000-80000 monthly ranges, 124 on 3) and the
field is named *_annual_salary while salary_type frequently says "Monthly
Salary". Publishing a guessed currency would put invented pay figures in front
of job seekers (RULE 6). Resolve the currency_id mapping before importing any
of it.

Usage:
  python scrape_somewhere.py [--dry-run] [--limit N]

ASCII-only prints - Windows console is cp1252.
"""
import pipeline_guard as G
import json, sqlite3, hashlib, os, sys, argparse, ssl, time
import urllib.parse as up
from datetime import datetime, timezone
from urllib.request import Request

# Sends SARemoteJobsBot, falls back to a browser UA on 403. Every board we
# scrape was measured accepting the bot string on 2026-08-22.
from http_client import urlopen
from urllib.error import HTTPError, URLError

from scrape_workable_search import slugify as company_slugify  # never drift
from scrape_lever_company import html_to_text                  # shared helper

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")

API = ("https://salarycalculator.somewheretypingtest.com"
       "/api/trpc/jobs.getJobs?input=")
PAGE_SIZE = 100
MAX_PAGES = 60          # 1731 postings at 100/page; generous ceiling, not a filter

COMPANY_SLUG = "somewhere"
COMPANY_NAME = "Somewhere"
SOURCE = "somewhere"

_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE


def fetch_page(cursor):
    payload = {"json": {"query": "", "limit": PAGE_SIZE, "cursor": cursor}}
    url = API + up.quote(json.dumps(payload))
    req = Request(url, headers={
        "Referer": "https://www.somewhere.com/",
        "Accept": "application/json",
    })
    with urlopen(req, timeout=60, context=_CTX) as resp:
        body = json.loads(resp.read().decode("utf-8", errors="replace"))
    return body["result"]["data"]["json"]


def fetch_all():
    """Page through the whole board. Raises on failure - never returns a
    partial list silently, because a short read would look like the board
    shrank and would unpublish live jobs."""
    jobs, cursor, total = [], 1, None
    for _ in range(MAX_PAGES):
        page = fetch_page(cursor)
        total = page.get("totalCount")
        jobs.extend(page.get("jobs") or [])
        if not page.get("hasNextPage"):
            break
        cursor = page.get("nextCursor")
        if cursor is None:
            break
        time.sleep(0.2)
    if total is not None and len(jobs) < total:
        raise RuntimeError(
            f"Incomplete fetch: got {len(jobs)} of {total} postings. "
            "Refusing to continue - a partial read would unpublish live jobs.")
    return jobs, total


def job_type_of(job):
    """The platform's own remote/onsite flag."""
    for field in (job.get("custom_fields") or []):
        if str(field.get("field_name", "")).lower().startswith("type of job"):
            return (field.get("value") or "").strip()
    return ""


def mentions_sa(job):
    blob = " ".join(str(job.get(k) or "") for k in ("country", "city", "state"))
    return "south africa" in blob.lower()


def is_open(job):
    return (job.get("job_status") or {}).get("label") == "Open"


def country_label(job):
    """Every country Somewhere lists, not just the first. Showing only the
    primary location is what made 32 Assist World jobs read as excluding
    South Africa when the board explicitly listed it."""
    raw = (job.get("country") or "").strip()
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if not parts:
        for key in ("state", "city"):
            val = (job.get(key) or "").strip()
            if val:
                return val
        return "South Africa"
    return ", ".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=None,
                    help="cap stored rows (testing only)")
    args = ap.parse_args()

    print("Fetching Somewhere board via tRPC jobs.getJobs ...")
    try:
        jobs, total = fetch_all()
    except (HTTPError, URLError, KeyError, RuntimeError) as exc:
        # Fail loudly. A silent empty result would unpublish every live row.
        print(f"FAIL: could not read the Somewhere board: {exc}")
        sys.exit(1)
    print(f"  Fetched {len(jobs)} of {total} postings")

    sa = [j for j in jobs if mentions_sa(j)]
    opened = [j for j in sa if is_open(j)]
    remote = [j for j in opened if job_type_of(j).lower() == "remote"]
    print(f"  South Africa mentioned: {len(sa)}")
    print(f"  ... and Open:           {len(opened)}")
    print(f"  ... and Remote:         {len(remote)}  (RULE 3, dropped {len(opened) - len(remote)})")

    if args.limit:
        remote = remote[:args.limit]
        print(f"  --limit: capped to {len(remote)}")

    db = sqlite3.connect(DB_PATH)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    db.execute("""INSERT OR IGNORE INTO companies (slug, name, domain, kind, created_at, updated_at)
                  VALUES (?,?,?,?,?,?)""",
               (COMPANY_SLUG, COMPANY_NAME, "somewhere.com", "agency", now_iso, now_iso))
    db.commit()

    stored = skipped = no_desc = 0
    desc_lengths = []

    for j in remote:
        desc = html_to_text(j.get("job_description_text") or "")
        if not desc.strip():
            no_desc += 1
        desc_lengths.append(len(desc))

        adapter = {
            "title": j.get("name") or "",
            "description": desc,
            # The real eligibility sentence where Somewhere provides one, so the
            # model has something genuine to quote rather than a location line.
            "requirementsSection": (j.get("note_for_candidates") or "").strip(),
            "department": [j.get("job_function") or j.get("job_industry") or ""],
            "location": {"countryName": country_label(j), "city": ""},
            "remote": True,
            "workplace": "remote",
            "employmentType": j.get("job_type"),
            "published": j.get("created_on"),
            "company": {"title": COMPANY_NAME, "website": "somewhere.com", "image": None},
            "url": j.get("application_form_url") or "",
            # salary intentionally absent - see module docstring
        }

        source_uid = str(j.get("slug") or j.get("id"))
        payload = json.dumps(adapter, ensure_ascii=False)
        content_hash = hashlib.sha256(payload.encode()).hexdigest()

        if args.dry_run:
            stored += 1
            continue

        existing = db.execute(
            "SELECT id, content_hash FROM raw_jobs WHERE source=? AND source_uid=?",
            (SOURCE, source_uid)).fetchone()
        if existing and existing[1] == content_hash:
            skipped += 1
            continue
        if existing:
            db.execute("UPDATE raw_jobs SET payload=?, content_hash=?, scraped_at=?, url=? WHERE id=?",
                       (payload, content_hash, now_iso, adapter["url"], existing[0]))
        else:
            db.execute("INSERT INTO raw_jobs (source, source_uid, url, content_hash, payload, scraped_at) "
                       "VALUES (?,?,?,?,?,?)",
                       (SOURCE, source_uid, adapter["url"], content_hash, payload, now_iso))
        stored += 1

    unpublished = 0
    if not args.dry_run:
        db.commit()
        live_uids = {str(j.get("slug") or j.get("id")) for j in remote}
        # GUARDED 2026-08-22. This used to unpublish every stored job whose id
        # was absent from the fetch, with no floor - so a 200 carrying an empty
        # list emptied the source. See pipeline_guard.py.
        G.mark_seen(db, SOURCE, live_uids)
        unpublished, guard_status, guard_note = G.guard_unpublish(
            db, SOURCE, live_uids, len(remote), stored=stored, unchanged=skipped)
        if guard_note:
            print("GUARD: %s" % guard_note)
        db.commit()

    desc_lengths.sort()
    median = desc_lengths[len(desc_lengths) // 2] if desc_lengths else 0
    print(f"\n--- Somewhere SCRAPE COMPLETE{' (DRY RUN)' if args.dry_run else ''} ---")
    print(f"Stored: {stored} | Skipped (unchanged): {skipped}")
    print(f"Median description length: {median}")
    if no_desc:
        print(f"Empty descriptions: {no_desc} (will normalise to unknown and stay unpublished)")
    if unpublished:
        print(f"Unpublished {unpublished} jobs no longer live")
    print(f"NEXT: python normalise_jobs.py --source {SOURCE}")
    db.close()


if __name__ == "__main__":
    main()
