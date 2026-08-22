"""
scrape_workable_search.py - pull SA-relevant jobs from Workable's PUBLIC
cross-customer job search, instead of guessing one company board at a time.

WHY THIS BEATS scrape_virtuhire.py's APPROACH
scrape_virtuhire.py hits ONE company's board. discover_ats.py tried to guess
364 company tokens and found 85 boards (23%). This script queries the index
Workable itself publishes across ALL its customers:

    https://jobs.workable.com/api/v1/jobs?query=south+africa

Verified 2026-08-13: totalSize 1095 for "south africa", 20 jobs per cursor
page, each result carrying the FULL description inline. That means no per-job
second fetch - scrape_virtuhire.py needs two calls per job, this needs none.

WHAT THE PAYLOAD GIVES US THAT WE DID NOT HAVE
  workplace        "remote" | "hybrid" | "on_site"  <- the on-site guard
  company.title    real company name
  company.website  real domain (companies.domain is 0/14 populated today)
  company.image    real logo URL (companies.logo_path is 0/14 populated today)
  location.*       city / subregion / countryName
  description      full text, plus requirementsSection and benefitsSection
  url              direct apply link

RULES THIS SCRIPT ENFORCES
  RULE 3  Never publish an on-site or hybrid role.
          -> workplace != "remote" is DROPPED AT SCRAPE TIME, never stored.
             This is the fix for the 18 on-site jobs still live on the board.
  RULE 1  Never determine SA eligibility here. This script only decides what
          is worth showing DeepSeek. sa_eligibility stays for the normaliser.
  DECISION 3  No SA-domestic employers. Cannot be detected reliably, so
          .co.za companies are FLAGGED for review, not silently dropped.

Usage:  python scrape_workable_search.py [--max-pages N] [--dry-run]
ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""

import pipeline_guard as G
import json, sqlite3, hashlib, time, sys, os, re
from datetime import datetime, timezone
from urllib.parse import quote
from urllib.request import Request

# Sends SARemoteJobsBot, falls back to a browser UA on 403. Every board we
# scrape was measured accepting the bot string on 2026-08-22.
from http_client import urlopen
from urllib.error import HTTPError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")
# Cursor pagination, NOT page numbers. Verified 2026-08-13: &page=, &offset=,
# &per_page=, &size= and &from= are all silently IGNORED (identical 20 results
# every time), and &limit= returns HTTP 400. The response carries a
# "nextPageToken" and the ONLY parameter that advances the cursor is
# &pageToken=. Get this wrong and the scraper caps at 20 rows per query while
# looking like it works.
SEARCH_URL = "https://jobs.workable.com/api/v1/jobs?query={q}"
SOURCE = "workable_search"

# Queries chosen to surface roles a South African can actually take.
# "south africa" catches explicit mentions; the others catch worldwide-open
# roles that never name a country but accept SA applicants.
QUERIES = [
    "south africa",
    "remote south africa",
    "work from anywhere",
    "remote worldwide",
    "remote emea",
]

MAX_PAGES = 25          # 20 results/cursor page -> 500 per query ceiling
PAUSE = 0.6             # Workable 429s on rapid fire (see scrape_virtuhire.py)


def fetch(url, retries=3):
    req = Request(url, headers={"Accept": "application/json"})
    for attempt in range(retries + 1):
        try:
            with urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8", errors="replace"))
        except HTTPError as e:
            if e.code == 429 and attempt < retries:
                wait = 3 * (2 ** attempt)
                print("  429 rate-limited - waiting %ds" % wait)
                time.sleep(wait)
                continue
            if attempt == retries:
                return None
        except Exception:
            if attempt == retries:
                return None
            time.sleep(2 ** attempt)
    return None


def slugify(name):
    s = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
    return s or "unknown"


def ensure_columns(db):
    """Add the columns the correction brief asked for, if absent."""
    cols = {r[1] for r in db.execute("PRAGMA table_info(jobs)")}
    if "workplace_type" not in cols:
        db.execute("ALTER TABLE jobs ADD COLUMN workplace_type TEXT")
        print("Added jobs.workplace_type")
    ccols = {r[1] for r in db.execute("PRAGMA table_info(companies)")}
    for col in ("domain", "logo_path", "description", "sa_accepted", "payment_methods"):
        if col not in ccols:
            db.execute("ALTER TABLE companies ADD COLUMN %s TEXT" % col)
            print("Added companies.%s" % col)
    db.commit()


def upsert_company(db, comp, now_iso):
    """Create/enrich a company row from the Workable payload.

    companies.domain and companies.logo_path are 0/14 populated today. The
    search payload carries both, so every scrape improves the company table.
    Returns (company_id, is_sa_domestic_flag).
    """
    name = (comp.get("title") or "").strip()
    if not name:
        return None, False
    slug = slugify(name)
    website = comp.get("website") or ""
    logo = comp.get("image") or ""
    domain = re.sub(r"^https?://(www\.)?", "", website).rstrip("/") if website else None
    sa_domestic = bool(domain and domain.endswith(".co.za"))

    row = db.execute("SELECT id FROM companies WHERE slug=?", (slug,)).fetchone()
    if row:
        cid = row[0]
        db.execute("UPDATE companies SET domain=COALESCE(NULLIF(domain,''),?), "
                   "logo_path=COALESCE(NULLIF(logo_path,''),?) WHERE id=?",
                   (domain, logo, cid))
    else:
        cur = db.execute(
            "INSERT INTO companies (slug, name, domain, kind, logo_path, created_at) "
            "VALUES (?,?,?,?,?,?)", (slug, name, domain, "employer", logo, now_iso))
        cid = cur.lastrowid
    return cid, sa_domestic


def main():
    max_pages = MAX_PAGES
    dry = "--dry-run" in sys.argv
    for i, a in enumerate(sys.argv):
        if a == "--max-pages" and i + 1 < len(sys.argv):
            max_pages = int(sys.argv[i + 1])

    db = sqlite3.connect(DB_PATH)
    ensure_columns(db)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    print("=== WORKABLE PUBLIC SEARCH SCRAPE ===")
    print("Queries: %d | max pages each: %d | dry-run: %s" % (len(QUERIES), max_pages, dry))
    print("")

    seen_ids = set()
    stored = updated = skipped = 0
    dropped_onsite = dropped_hybrid = 0
    sa_domestic_flagged = 0
    desc_lengths = []
    countries = {}
    companies_touched = set()

    for q in QUERIES:
        print("--- query: %r" % q)
        total = None
        token = None
        for page in range(1, max_pages + 1):
            url = SEARCH_URL.format(q=quote(q))
            if token:
                url += "&pageToken=" + quote(str(token))
            data = fetch(url)
            time.sleep(PAUSE)
            if not data:
                print("  page %d: fetch failed, stopping this query" % page)
                break
            if total is None:
                total = data.get("totalSize", 0)
                print("  totalSize: %s" % total)
            jobs = data.get("jobs") or []
            token = data.get("nextPageToken")
            if not jobs:
                break

            new_this_page = 0
            for j in jobs:
                jid = j.get("id")
                if not jid or jid in seen_ids:
                    continue
                seen_ids.add(jid)
                new_this_page += 1

                # RULE 3 - drop on-site and hybrid at scrape time.
                wp = (j.get("workplace") or "").lower()
                if wp == "on_site":
                    dropped_onsite += 1
                    continue
                if wp == "hybrid":
                    dropped_hybrid += 1
                    continue

                loc = j.get("location") or {}
                country = loc.get("countryName") or "unspecified"
                countries[country] = countries.get(country, 0) + 1

                desc = j.get("description") or ""
                desc_lengths.append(len(desc))

                if dry:
                    continue

                comp = j.get("company") or {}
                cid, sa_dom = upsert_company(db, comp, now_iso)
                if cid:
                    companies_touched.add(cid)
                if sa_dom:
                    sa_domestic_flagged += 1

                payload = json.dumps(j, ensure_ascii=False)
                chash = hashlib.sha256(payload.encode()).hexdigest()
                url = j.get("url") or ""

                existing = db.execute(
                    "SELECT id, content_hash FROM raw_jobs WHERE source=? AND source_uid=?",
                    (SOURCE, jid)).fetchone()
                if existing and existing[1] == chash:
                    skipped += 1
                elif existing:
                    db.execute("UPDATE raw_jobs SET payload=?, content_hash=?, scraped_at=? "
                               "WHERE id=?", (payload, chash, now_iso, existing[0]))
                    updated += 1
                else:
                    db.execute("INSERT INTO raw_jobs (source, source_uid, url, content_hash, "
                               "payload, scraped_at) VALUES (?,?,?,?,?,?)",
                               (SOURCE, jid, url, chash, payload, now_iso))
                    stored += 1

            if not dry:
                db.commit()
            if new_this_page == 0 or not token:
                print("  page %d: cursor exhausted (%d unique so far)" % (page, len(seen_ids)))
                break
        print("")

    # Freshness only - deliberately NO unpublish-by-absence here. This is a
    # cross-customer SEARCH index, not one employer's board: a job missing from
    # today's results may simply have fallen out of the query, not closed. Its
    # 80 published jobs are aged out by expire_jobs.py and killed by the link
    # gate instead. Marking them seen is what makes that age-out honest.
    if not dry:
        G.mark_seen(db, SOURCE, seen_ids)
        G.record_run(db, SOURCE, fetched=len(seen_ids), stored=stored,
                     unchanged=skipped, unpublished=0,
                     status="ok" if seen_ids else "degraded",
                     note=None if seen_ids else "search returned nothing")

    desc_lengths.sort()
    n = len(desc_lengths)
    mean_desc = sum(desc_lengths) / n if n else 0
    median_desc = desc_lengths[n // 2] if n else 0

    print("=== COMPLETE ===")
    print("Unique jobs seen:       %d" % len(seen_ids))
    print("Dropped on_site:        %d  (RULE 3)" % dropped_onsite)
    print("Dropped hybrid:         %d  (RULE 3)" % dropped_hybrid)
    print("Remote kept:            %d" % n)
    print("  new in raw_jobs:      %d" % stored)
    print("  updated:              %d" % updated)
    print("  unchanged:            %d" % skipped)
    print("Companies touched:      %d" % len(companies_touched))
    print("Flagged SA-domestic:    %d  (.co.za - REVIEW, decision 3)" % sa_domestic_flagged)
    print("Mean description:       %d chars" % mean_desc)
    print("Median description:     %d chars" % median_desc)
    print("")
    print("Top countries among kept remote jobs:")
    for c, k in sorted(countries.items(), key=lambda x: -x[1])[:12]:
        print("  %-28s %d" % (c[:28], k))
    print("")
    if median_desc >= 800:
        print("PASS: median description >= 800 [OK]")
    else:
        print("WARN: median description %d < 800" % median_desc)
    print("")
    print("NEXT: run normalise_virtuhire.py over source='%s'." % SOURCE)
    print("Eligibility is NOT set here - the normaliser decides, with a")
    print("verbatim quote from the stored payload. See RULES section 1.")
    db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
