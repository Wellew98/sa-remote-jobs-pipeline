"""
scrape_workable_companies.py - daily per-company refresh for the companies that
only ever arrived through the cross-customer search.

THE PROBLEM THIS FIXES
scrape_workable_search.py queries a fixed list of SA-flavoured phrases. A
company appears in the results only while one of its postings happens to match
one of those queries; nothing ever visits the company itself. Measured against
the bot's 2026-08-29 snapshot: 61 companies (152 published jobs) had no scraper
of their own, and 25 of them had not been re-confirmed that day - HireHawk, D2B
and ELVTR not since 2026-08-13. They were coasting on stale rows until
expire_jobs.py's 21-day age-out removed them.

WHY NOT scrape_workable_company.py (the per-company board adapter)
Two dead ends, both verified 2026-08-29:
  1. That adapter needs the company's Workable ACCOUNT SLUG, and the slug is not
     recoverable from anything we store. jobs.workable.com/view/<shortcode>/...
     carries a display name, not the account; the search payload has
     company.id/title/website but no subdomain; apply.workable.com/j/<shortcode>
     redirects to /oops; and the rendered job page contains no
     apply.workable.com/<account> link.
  2. It would also CHANGE EACH JOB'S IDENTITY. This source stores
     raw_jobs.source_uid = the job UUID; that adapter stores the Workable
     shortcode. normalise_jobs.py identifies a posting by (source, source_uid),
     so a different identity means a second row for the same posting - and its
     slug-collision retry (see normalise_jobs.py section 1c) just lengthens the
     uid instead of failing, so every job would silently re-URL itself and
     duplicate. That is the RAY AI duplicate shape, deliberately not repeated.

WHAT THIS DOES INSTEAD
The same public search endpoint accepts a per-company query. Verified live
2026-08-29: ?query=Pavago returned Pavago's listing, ?query=TydeCo returned
TydeCo's. So this script walks the companies we already carry and asks the index
about each one BY NAME, keeping only the results that really belong to that
company.

Identity is unchanged: source stays 'workable_search' and source_uid stays the
job UUID, so normalise_jobs.py UPDATEs the row it already has. That UPDATE does
not touch jobs.slug, so this causes NO url churn, no redirects, no
re-normalisation cost and no duplicates.

MATCHING A RESULT TO A COMPANY - why slug, not the UUID
The obvious key is company.id from the payload, but raw_jobs.payload is EMPTY
for settled rows in data/curated.sql (dump_db.py drops the payload once
normalised_hash == content_hash), so on a GitHub Actions cold start there is no
UUID to read. The dependable key is the one that attached these jobs to their
company in the first place: upsert_company() derives companies.slug from
slugify(company.title). This script matches on exactly that, so it agrees with
the existing mapping by construction and works on a cold database.

RULES
  RULE 3  on_site and hybrid are dropped at scrape time, same as the search.
  RULE 1  Eligibility is NOT decided here. New rows go to normalise_jobs.py,
          which still requires a verbatim quote. This script only refreshes
          what the index says is currently listed.
  No unpublish-by-absence. A single bad query must never be able to retire a
  company. Disappearance is handled by expire_jobs.py's age-out and by
  build_site.py's link gate, exactly as it already is for the search.

Usage:
  python scrape_workable_companies.py [--dry-run] [--only <company-slug>]
                                      [--max-pages N] [--limit N]
ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""

import pipeline_guard as G
import json, sqlite3, hashlib, time, sys, os, re, argparse
from datetime import datetime, timezone
from urllib.parse import quote

# Reuse the search scraper's proven pieces rather than growing a second copy:
# same fetch/backoff, same slugify (companies.slug must not drift), same
# company upsert, same identity constants.
from scrape_workable_search import (
    fetch, slugify, upsert_company, ensure_columns, SEARCH_URL, SOURCE,
)
# The same term lists the per-company board adapter uses to decide what is
# worth a fetch. Imported rather than re-typed so the two cannot drift.
from scrape_workable_company import SA_TERMS, GLOBAL_TERMS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")

# Observability only. mark_seen() stamps rows under SOURCE ('workable_search')
# because that is genuinely what they are; recording the RUN under its own name
# keeps this pass visible in data/runs.md and stops its fetch counts skewing
# pipeline_guard's median for the main search, which is a different shape of
# query entirely.
RUN_SOURCE = "workable_search_bycompany"

# Wellington, 2026-08-29: Cloudlinux is deliberately excluded.
EXCLUDE_SLUGS = {"cloudlinux"}

MAX_PAGES = 5        # 20 results/cursor page -> 100 per company ceiling
PAUSE = 1.0          # Workable 429s on rapid fire; slower than the search's 0.6


def worth_storing(j):
    """Is this NEW posting worth storing (and so worth an LLM call later)?

    Same job as worth_showing() in scrape_workable_company.py, but the payload
    shape differs: the board widget gives locations as dicts with a "country"
    key, while this search endpoint gives location.countryName plus a
    locations LIST OF STRINGS ("TELECOMMUTE", "Cape Town, South Africa").
    Sharing the function would silently match nothing; sharing the term lists
    is the part that must not drift, so those are imported.

    Decides what is worth scraping, NOT eligibility (RULE 1) - normalise_jobs.py
    still requires a verbatim quote before anything is published.

    WHY THIS FILTER EXISTS AT ALL - measured 2026-08-29 over 12 companies. A
    per-company query returns a company's ENTIRE remote listing, not just its
    SA-relevant roles: unfiltered that is ~2,255 new rows and ~1,280 needing
    normalisation across ~60 companies, against a NORMALISE_LIMIT of 250 a night
    in CI. That backlog would starve genuinely-new SA jobs for a week and burn
    the Gemini free tier - the 08-22->08-24 deadlock, re-created. With this
    filter the same sample drops to ~665, a ONE-OFF catch-up that drains in a
    few nights and then settles to the handful a day these boards really post.
    """
    loc = j.get("location") or {}
    if (loc.get("countryName") or "").strip().lower() == "south africa":
        return True
    for s in (j.get("locations") or []):
        if "south africa" in str(s).lower():
            return True
    text = " ".join([j.get("title") or "", j.get("department") or ""]).lower()
    if any(t in text for t in SA_TERMS):
        return True
    if any(t in text for t in GLOBAL_TERMS):
        return True
    return False


def targets(db, only=None, limit=None):
    """Companies to refresh: those carrying published jobs from the search.

    Ordered by job count so the biggest boards are refreshed first - if a run is
    cut short, it is cut short at the least valuable end.
    """
    rows = db.execute("""
        SELECT c.id, c.slug, c.name, c.domain, COUNT(*) n
        FROM jobs j JOIN companies c ON c.id = j.company_id
        WHERE j.is_published = 1 AND j.source = ?
        GROUP BY c.id ORDER BY n DESC, c.name
    """, (SOURCE,)).fetchall()
    out = []
    for cid, slug, name, domain, n in rows:
        if slug in EXCLUDE_SLUGS:
            continue
        if only and slug != only:
            continue
        out.append({"id": cid, "slug": slug, "name": name,
                    "domain": domain, "jobs": n})
    return out[:limit] if limit else out


def query_ladder(company):
    """Search terms to try, most specific first.

    The index is a fuzzy full-text search, not a company lookup, so the exact
    registered name does not always hit - 'ReWorks Solutions' returned 20 rows
    with none of them ReWorks. Falling back to a shorter token widens the net;
    the slug check below is what keeps the results honest.
    """
    seen, ladder = set(), []
    for term in (company["name"],
                 (company["name"] or "").split()[0] if company["name"] else None,
                 (company["domain"] or "").split(".")[0] if company["domain"] else None):
        t = (term or "").strip()
        if len(t) >= 2 and t.lower() not in seen:
            seen.add(t.lower())
            ladder.append(t)
    return ladder


def harvest(company, max_pages, stats):
    """Return {job_uuid: job_payload} for jobs that really are this company's.

    Stops at the first query term that yields any match - a broader fallback
    term is only there to rescue a miss, never to pile on extra noise.
    """
    found = {}
    for term in query_ladder(company):
        token = None
        for page in range(1, max_pages + 1):
            url = SEARCH_URL.format(q=quote(term))
            if token:
                url += "&pageToken=" + quote(str(token))
            data = fetch(url)
            time.sleep(PAUSE)
            stats["requests"] += 1
            if not data:
                break
            jobs = data.get("jobs") or []
            token = data.get("nextPageToken")
            for j in jobs:
                comp = j.get("company") or {}
                # The one identity check. Must agree with upsert_company().
                if slugify(comp.get("title") or "") != company["slug"]:
                    continue
                jid = j.get("id")
                if jid:
                    found[jid] = j
            if not jobs or not token:
                break
        if found:
            break
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", help="refresh a single company by slug")
    ap.add_argument("--max-pages", type=int, default=MAX_PAGES)
    ap.add_argument("--limit", type=int, help="cap how many companies to walk")
    args = ap.parse_args()

    db = sqlite3.connect(DB_PATH)
    ensure_columns(db)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    companies = targets(db, only=args.only, limit=args.limit)
    print("=== WORKABLE PER-COMPANY REFRESH ===")
    print("Companies: %d | max pages each: %d | dry-run: %s"
          % (len(companies), args.max_pages, args.dry_run))
    if EXCLUDE_SLUGS:
        print("Excluded: %s" % ", ".join(sorted(EXCLUDE_SLUGS)))
    print("")
    if not companies:
        print("No target companies found - nothing to do.")
        db.close()
        return 0

    seen_ids = set()
    stored = updated = skipped = 0
    dropped_onsite = dropped_hybrid = dropped_offtopic = 0
    no_match = []
    stats = {"requests": 0}

    for c in companies:
        found = harvest(c, args.max_pages, stats)
        if not found:
            no_match.append(c["slug"])
            print("  %-32s %3d stored jobs -> NO MATCH in index" % (c["slug"][:32], c["jobs"]))
            continue

        kept = 0
        for jid, j in found.items():
            # RULE 3 - drop on-site and hybrid at scrape time, never store them.
            wp = (j.get("workplace") or "").lower()
            if wp == "on_site":
                dropped_onsite += 1
                continue
            if wp == "hybrid":
                dropped_hybrid += 1
                continue

            existing = db.execute(
                "SELECT id, content_hash FROM raw_jobs WHERE source=? AND source_uid=?",
                (SOURCE, jid)).fetchone()

            # A row we ALREADY carry is always refreshed and always marked seen,
            # whatever worth_storing() would say about it today. Filtering an
            # existing job out here would stop mark_seen() stamping it, and
            # expire_jobs.py would then age out a listing this very request just
            # proved is still live - the exact staleness this script exists to
            # end. The filter gates DISCOVERY only.
            if not existing and not worth_storing(j):
                dropped_offtopic += 1
                continue

            seen_ids.add(jid)
            kept += 1
            if args.dry_run:
                continue

            comp = j.get("company") or {}
            upsert_company(db, comp, now_iso)

            payload = json.dumps(j, ensure_ascii=False)
            chash = hashlib.sha256(payload.encode()).hexdigest()
            url = j.get("url") or ""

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

        if not args.dry_run:
            db.commit()
        print("  %-32s %3d stored -> %3d live in index (%d remote kept)"
              % (c["slug"][:32], c["jobs"], len(found), kept))

    # Freshness only - deliberately NO unpublish-by-absence, same reasoning as
    # scrape_workable_search.py. Marking seen is what makes expire_jobs.py's
    # age-out honest: a job this pass confirmed today must not be aged out.
    if not args.dry_run:
        G.mark_seen(db, SOURCE, seen_ids)
        G.record_run(db, RUN_SOURCE, fetched=len(seen_ids), stored=stored,
                     unchanged=skipped, unpublished=0,
                     status="ok" if seen_ids else "degraded",
                     note=None if seen_ids else "no company query returned a match")
        db.commit()

    print("")
    print("=== COMPLETE ===")
    print("Companies walked:       %d" % len(companies))
    print("  with no index match:  %d" % len(no_match))
    print("Search requests:        %d" % stats["requests"])
    print("Unique jobs confirmed:  %d" % len(seen_ids))
    print("Dropped on_site:        %d  (RULE 3)" % dropped_onsite)
    print("Dropped hybrid:         %d  (RULE 3)" % dropped_hybrid)
    print("Dropped off-topic new:  %d  (no SA/worldwide signal; see worth_storing)"
          % dropped_offtopic)
    print("  new in raw_jobs:      %d" % stored)
    print("  updated:              %d" % updated)
    print("  unchanged:            %d" % skipped)
    if no_match:
        print("")
        print("No index match (kept as-is; age-out and link gate still apply):")
        for s in no_match:
            print("  %s" % s)
    print("")
    print("NEXT: python normalise_jobs.py --source %s" % SOURCE)
    db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
