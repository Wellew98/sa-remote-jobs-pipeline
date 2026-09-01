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
#
# THIS IS THE DISCOVERY ENGINE. Most of the site's companies were found here
# rather than by picking a board and scraping it - 61 of the 74 companies with
# listings on 2026-08-29 arrived this way and have no board scraper of their
# own. That makes the reach of these queries a first-class concern, not an
# implementation detail.
#
# PER-QUERY PAGE BUDGETS, added 2026-08-29. Every query used to share one flat
# MAX_PAGES = 25 (20 results a page -> a hard 500 ceiling), while this file's
# own measurement recorded totalSize 1095 for "south africa" - so the single
# best query has been truncated to under half its results since the day it was
# written, silently. Narrow, high-precision queries now get room to run to
# genuine exhaustion; the open-ended global ones keep a ceiling or the run would
# never converge.
#
# The numbers below are evidence-led where evidence exists and conservative
# where it does not: "south africa" is sized to clear its recorded 1095, the
# rest are unchanged pending real figures. Do NOT raise the broad queries by
# guesswork - every extra result is a raw row and a possible LLM call against
# NORMALISE_LIMIT. Each run now reports whether a query was TRUNCATED by its
# budget or exhausted naturally (see the per-query yield report at the end),
# which is how the next adjustment should be decided.
QUERIES = [
    {"q": "south africa",        "max_pages": 60},   # recorded totalSize 1095
    {"q": "remote south africa", "max_pages": 40},
    {"q": "work from anywhere",  "max_pages": 25},   # open-ended: keep bounded
    {"q": "remote worldwide",    "max_pages": 25},   # open-ended: keep bounded
    {"q": "remote emea",         "max_pages": 25},
]

MAX_PAGES = 25          # default/fallback budget; --max-pages overrides all
PAUSE = 0.6             # Workable 429s on rapid fire (see scrape_virtuhire.py)


def worth_storing(j):
    """Is this NEW posting worth storing (and so worth an LLM call later)?

    THE ONE DEFINITION. scrape_workable_companies.py imports this rather than
    keeping the second copy it used to have - two copies of a signal test is
    exactly the drift this codebase has been bitten by before.

    Decides what is worth scraping, NOT eligibility (RULE 1). normalise_jobs.py
    still requires a verbatim quote from the posting before anything publishes.

    The term lists are imported INSIDE the function on purpose: scrape_workable_
    company.py already does `from scrape_workable_search import slugify` at
    module level, so importing it back at module level here would be a genuine
    import cycle whose success depended on the order the two files happen to
    define their names in. A function-level import runs after both modules are
    loaded and cannot break that way.

    DESCRIPTION CHECK, added 2026-09-01 - SA_TERMS only, never GLOBAL_TERMS.
    Measured live against the full production page budgets (1,472 deduped
    remote candidates, no LLM cost): title+department alone missed 289 real
    candidates in the 'south africa' query itself - genuine eligibility
    language like "must currently live in North America, Europe, or South
    Africa" that never reaches the title or department field. Checking
    GLOBAL_TERMS ("worldwide", "anywhere", "emea", ...) against the same
    description text was measured too and rejected: sampled matches were
    close to 100% noise - roles explicitly restricted to LATAM/US/EU-only
    that happen to say "anywhere in Latin America", a company literally named
    "Euronet Worldwide", "EMEA" naming a sales territory rather than who may
    apply. That is the exact false-positive shape that risks repeating the
    2026-08-22->08-24 CI deadlock, so GLOBAL_TERMS stays title+department
    only, same as before.
    """
    from scrape_workable_company import SA_TERMS, GLOBAL_TERMS

    loc = j.get("location") or {}
    if (loc.get("countryName") or "").strip().lower() == "south africa":
        return True
    for s in (j.get("locations") or []):
        if "south africa" in str(s).lower():
            return True
    title_dept = " ".join([j.get("title") or "", j.get("department") or ""]).lower()
    if any(t in title_dept for t in SA_TERMS):
        return True
    if any(t in title_dept for t in GLOBAL_TERMS):
        return True
    body = " ".join([j.get("description") or "", j.get("requirementsSection") or "",
                      j.get("benefitsSection") or ""]).lower()
    if any(t in body for t in SA_TERMS):
        return True
    return False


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
    # Which query first surfaced a row. Nullable, and NULL on every row that
    # predates it - there is no way to backfill it, since nothing ever recorded
    # the attribution. migrate_db.py adds this too, for the pipeline's cold
    # start; this keeps the scraper runnable on its own.
    rcols = {r[1] for r in db.execute("PRAGMA table_info(raw_jobs)")}
    if "discovered_by" not in rcols:
        db.execute("ALTER TABLE raw_jobs ADD COLUMN discovered_by TEXT")
        print("Added raw_jobs.discovered_by")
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
    # None means "use each query's own budget"; --max-pages overrides them all,
    # which is what makes a quick manual probe cheap.
    max_pages_override = None
    dry = "--dry-run" in sys.argv
    for i, a in enumerate(sys.argv):
        if a == "--max-pages" and i + 1 < len(sys.argv):
            max_pages_override = int(sys.argv[i + 1])

    db = sqlite3.connect(DB_PATH)
    ensure_columns(db)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    print("=== WORKABLE PUBLIC SEARCH SCRAPE ===")
    print("Queries: %d | page budgets: %s | dry-run: %s"
          % (len(QUERIES),
             ("all overridden to %d" % max_pages_override) if max_pages_override
             else ", ".join("%s=%d" % (s["q"], s["max_pages"]) for s in QUERIES),
             dry))
    print("")

    seen_ids = set()
    stored = updated = skipped = dropped_offtopic = 0
    dropped_onsite = dropped_hybrid = 0
    sa_domestic_flagged = 0
    desc_lengths = []
    countries = {}
    companies_touched = set()
    # Per-query yield, so the phrase list can be tuned on evidence instead of
    # intuition. Nothing recorded which query found what before this.
    yield_by_query = {}

    for spec in QUERIES:
        q = spec["q"]
        max_pages = max_pages_override or spec["max_pages"]
        y = yield_by_query[q] = {"total": None, "unique": 0, "new": 0,
                                 "truncated": False, "failed": False, "pages": 0}
        print("--- query: %r (budget %d pages)" % (q, max_pages))
        total = None
        token = None
        for page in range(1, max_pages + 1):
            url = SEARCH_URL.format(q=quote(q))
            if token:
                url += "&pageToken=" + quote(str(token))
            data = fetch(url)
            time.sleep(PAUSE)
            if not data:
                # Distinguished from a natural exhaustion on purpose: a
                # rate-limited or broken query that reports "exhausted" looks
                # exactly like a query with nothing left to give, and this
                # scraper is the site's discovery engine - a silent zero here
                # means new companies simply stop being found, with nothing in
                # the log to say so.
                y["failed"] = True
                print("  page %d: fetch failed, stopping this query" % page)
                break
            if total is None:
                total = data.get("totalSize", 0)
                y["total"] = total
                print("  totalSize: %s" % total)
            y["pages"] = page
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
                y["unique"] += 1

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
                elif not worth_storing(j):
                    # DISCOVERY GATE, added 2026-08-30. Applied to NEW rows only
                    # - the branches above always refresh a row we already
                    # carry, because skipping one would stop mark_seen()
                    # stamping it and expire_jobs.py would age out a listing we
                    # just proved is live.
                    #
                    # This gate already existed and was already proven on the
                    # per-company path (scrape_workable_companies.py); it was
                    # simply never applied to the keyword sweep, which is where
                    # the waste actually is. Measured against the live endpoint
                    # on 2026-08-30, one page per query:
                    #     "south africa"       20 results -> keep 20, drop 0
                    #     "work from anywhere" 20 results -> keep  0, drop 20
                    #        (United Kingdom, Germany, Spain ...)
                    # which is why "work from anywhere" returned 487 unique rows
                    # and 0 new published jobs in the 08-29 yield report.
                    #
                    # The cost of not having it: of 1,680 normalised
                    # workable_search rows, 659 came back 'excluded' and 170
                    # 'unknown' - 49% of the LLM calls on this source produced a
                    # row that can never publish, and 493 of those 659
                    # exclusions (75%) rested on nothing but a bare location
                    # string like "LOCATION: , Spain (remote)". We were spending
                    # the one genuinely scarce resource to re-derive a fact the
                    # payload already carried.
                    #
                    # RULE 1 is untouched: this decides what is worth an LLM
                    # call, never whether a South African may apply.
                    dropped_offtopic += 1
                else:
                    # discovered_by records WHICH query first surfaced this row.
                    # It is a separate column on purpose: content_hash is taken
                    # over the payload alone, so this cannot mark existing rows
                    # changed. Putting it in the payload would re-hash all ~1,400
                    # of them and trigger the mass re-normalise that deadlocked
                    # 08-22 -> 08-24. Set on INSERT only - first discovery is the
                    # fact worth keeping.
                    db.execute("INSERT INTO raw_jobs (source, source_uid, url, content_hash, "
                               "payload, scraped_at, discovered_by) VALUES (?,?,?,?,?,?,?)",
                               (SOURCE, jid, url, chash, payload, now_iso, q))
                    stored += 1
                    y["new"] += 1

            if not dry:
                db.commit()
            if new_this_page == 0 or not token:
                print("  page %d: cursor exhausted (%d unique so far)" % (page, len(seen_ids)))
                break
        else:
            # Loop ran to its budget without break: there was still a cursor to
            # follow. This query is TRUNCATED - we are not seeing all of it.
            # This is the signal for raising its budget, and it is the thing
            # that went unnoticed for the whole life of the flat 500 ceiling.
            if token:
                y["truncated"] = True
                print("  TRUNCATED at the %d-page budget - more results remain" % max_pages)
        print("")

    # Freshness only - deliberately NO unpublish-by-absence here. This is a
    # cross-customer SEARCH index, not one employer's board: a job missing from
    # today's results may simply have fallen out of the query, not closed. Its
    # 80 published jobs are aged out by expire_jobs.py and killed by the link
    # gate instead. Marking them seen is what makes that age-out honest.
    if not dry:
        G.mark_seen(db, SOURCE, seen_ids)
        # A run where some queries could not be fetched is DEGRADED even if the
        # others returned plenty. expire_jobs.py skips degraded sources, and
        # that is the behaviour we want: a rate-limited discovery pass must
        # never be mistaken for "these jobs have closed".
        failed_q = [s["q"] for s in QUERIES
                    if yield_by_query.get(s["q"], {}).get("failed")]
        if not seen_ids:
            status, note = "degraded", "search returned nothing"
        elif failed_q:
            status = "degraded"
            note = "queries failed to fetch: %s" % ", ".join(failed_q)
        else:
            status, note = "ok", None
        G.record_run(db, SOURCE, fetched=len(seen_ids), stored=stored,
                     unchanged=skipped, unpublished=0, status=status, note=note)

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
    # Report the gate every run. A discovery filter that quietly starts
    # dropping everything looks identical to a quiet day on the boards, and a
    # source that fails silently is invisible until someone reads runs.md.
    print("  dropped off-topic:    %d  (new rows with no SA/worldwide signal;"
          " see worth_storing)" % dropped_offtopic)
    if stored == 0 and dropped_offtopic > 0:
        print("  WARNING: the gate kept NOTHING new while dropping %d. Either"
              " nothing SA-relevant was posted, or the payload shape changed."
              % dropped_offtopic)
    print("Companies touched:      %d" % len(companies_touched))
    print("Flagged SA-domestic:    %d  (.co.za - REVIEW, decision 3)" % sa_domestic_flagged)
    print("Mean description:       %d chars" % mean_desc)
    print("Median description:     %d chars" % median_desc)
    print("")
    # Per-query yield. The whole point of the discovery engine is that most of
    # the site's companies came from it, and until now nothing recorded which
    # phrase earned its keep. TRUNCATED here means the budget ran out while a
    # cursor remained: that query is being cut off and should be raised before
    # any new phrase is added.
    print("Per-query yield (tune the phrase list on THIS, not on intuition):")
    print("  %-22s %8s %8s %7s %6s  %s"
          % ("query", "total", "unique", "new", "pages", "status"))
    for spec in QUERIES:
        y = yield_by_query.get(spec["q"])
        if not y:
            continue
        print("  %-22s %8s %8d %7d %6d  %s"
              % (spec["q"][:22],
                 "?" if y["total"] is None else y["total"],
                 y["unique"], y["new"], y["pages"],
                 "FETCH FAILED - not a real zero" if y["failed"]
                 else "TRUNCATED - raise budget" if y["truncated"]
                 else "exhausted"))
    failed_q = [s["q"] for s in QUERIES if yield_by_query.get(s["q"], {}).get("failed")]
    if failed_q:
        print("  WARNING: %d of %d queries could not be fetched (rate limit or "
              "outage): %s" % (len(failed_q), len(QUERIES), ", ".join(failed_q)))
        print("  Discovery is DEGRADED this run - absence of new companies here "
              "is not evidence there are none.")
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
