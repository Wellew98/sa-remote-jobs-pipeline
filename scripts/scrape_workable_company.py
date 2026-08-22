"""
scrape_workable_company.py — generic single-company Workable scraper.

Generalises scrape_virtuhire.py (same relationship normalise_jobs.py has to
normalise_virtuhire.py) so any Workable-hosted company board can be scraped
by passing its account slug, instead of writing a new one-off script per
company. Two-step fetch (widget listing -> per-job detail for the full
description), identical schema to scrape_virtuhire.py's proven pattern.

NEW vs scrape_virtuhire.py: the widget listing itself carries a `locations`
array per job (confirmed live 2026-08-19), so SA-relevance can be checked
BEFORE spending a detail-fetch on a job that's clearly not SA-eligible —
useful when a board has hundreds of postings and only a fraction are SA
(e.g. Hire Overseas: 384 total, 72 SA). This mirrors RULE 1 exactly as
scrape_workable_search.py already does it: deciding what's worth showing
DeepSeek, never deciding eligibility here.

RULE 3 (never publish on-site/hybrid) is enforced at scrape time using the
detail endpoint's `workplace` field, same as scrape_workable_search.py.

Usage:
  python scrape_workable_company.py --account scalesource-1 --source scalesource \
      --company-slug scalesource --company-name Scalesource

ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import pipeline_guard as G
import json, sqlite3, hashlib, time, sys, os, argparse
from datetime import datetime, timezone
from urllib.request import Request

# Sends SARemoteJobsBot, falls back to a browser UA on 403. Every board we
# scrape was measured accepting the bot string on 2026-08-22.
from http_client import urlopen
from urllib.error import HTTPError

from scrape_workable_search import slugify as company_slugify  # never drift

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")

SA_TERMS = ["south africa", "cape town", "johannesburg", "durban", "pretoria",
            "gauteng", "sa-based", "africa"]
GLOBAL_TERMS = ["worldwide", "anywhere", "emea", "all countries", "any country",
                "across the globe", "globally remote"]


def fetch(url, retries=2):
    req = Request(url, headers={"Accept": "application/json"})
    for attempt in range(retries + 1):
        try:
            with urlopen(req, timeout=15) as resp:
                return json.loads(resp.read())
        except HTTPError as e:
            if e.code == 429 and attempt < retries:
                wait = 3 * (2 ** attempt)
                print(f"  429 rate-limited - waiting {wait}s")
                time.sleep(wait)
                continue
            if attempt == retries:
                raise
        except Exception:
            if attempt == retries:
                raise
            time.sleep(2)


def worth_showing(job_summary):
    """Is this job worth a detail-fetch? Checks structured locations first
    (reliable), falls back to title/department text for worldwide wording.
    Decides what's worth scraping, NOT eligibility (RULE 1)."""
    locs = job_summary.get("locations") or []
    for loc in locs:
        if (loc.get("country") or "").strip().lower() == "south africa":
            return True
    text = " ".join([job_summary.get("title") or "", job_summary.get("department") or ""]).lower()
    if any(t in text for t in SA_TERMS):
        return True
    if any(t in text for t in GLOBAL_TERMS):
        return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--account", required=True, help="Workable account slug in the board URL")
    ap.add_argument("--source", required=True, help="raw_jobs.source value for this company")
    ap.add_argument("--company-slug", required=True)
    ap.add_argument("--company-name", required=True)
    ap.add_argument("--company-domain", default=None)
    ap.add_argument("--company-kind", default="agency")
    args = ap.parse_args()

    if company_slugify(args.company_name) != args.company_slug:
        print(f"FAIL: --company-name '{args.company_name}' slugifies to "
              f"'{company_slugify(args.company_name)}', not --company-slug "
              f"'{args.company_slug}'. normalise_jobs.py's company lookup "
              f"would silently create a duplicate company row. Fix one or the other.")
        sys.exit(1)

    widget_url = f"https://apply.workable.com/api/v1/widget/accounts/{args.account}"
    detail_url = f"https://apply.workable.com/api/v1/accounts/{args.account}/jobs/{{}}"

    db = sqlite3.connect(DB_PATH)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Company row should already exist (backfill_tier.py) - INSERT OR IGNORE
    # for safety/rerun without touching the carefully-written tier/description.
    db.execute("""INSERT OR IGNORE INTO companies (slug, name, domain, kind, created_at, updated_at)
                  VALUES (?,?,?,?,?,?)""",
               (args.company_slug, args.company_name, args.company_domain,
                args.company_kind, now_iso, now_iso))
    db.commit()

    print(f"Fetching {args.company_name} ({args.account}) job listing...")
    listing = fetch(widget_url)
    jobs_list = listing.get("jobs", [])
    print(f"  Found {len(jobs_list)} total jobs in listing")

    candidates = [j for j in jobs_list if worth_showing(j)]
    print(f"  {len(candidates)} worth a detail-fetch (SA-located or worldwide/EMEA wording)")

    stored = skipped = failed = dropped_onsite = dropped_hybrid = 0
    desc_lengths = []

    for i, job_summary in enumerate(candidates):
        shortcode = job_summary["shortcode"]
        title = job_summary.get("title", "Untitled")
        url = f"https://apply.workable.com/j/{shortcode}"

        existing = db.execute(
            "SELECT id, content_hash FROM raw_jobs WHERE source=? AND source_uid=?",
            (args.source, shortcode)).fetchone()

        detail = None
        last_err = None
        for attempt in range(4):
            try:
                detail = fetch(detail_url.format(shortcode))
                break
            except HTTPError as e:
                last_err = e
                if e.code == 429:
                    wait = 3 * (2 ** attempt)
                    print(f"  [{i+1}/{len(candidates)}] 429 rate-limited - waiting {wait}s")
                    time.sleep(wait)
                    continue
                raise
            except Exception as e:
                last_err = e
                time.sleep(2)
                continue

        if detail is None:
            print(f"  [{i+1}/{len(candidates)}] FAILED {shortcode}: {last_err}")
            failed += 1
            continue

        # RULE 3 - drop on-site/hybrid at scrape time, same as scrape_workable_search.py
        wp = str(detail.get("workplace", "")).lower()
        if wp in ("on_site", "onsite", "on-site", "in_office"):
            dropped_onsite += 1
            continue
        if wp == "hybrid":
            dropped_hybrid += 1
            continue

        # normalise_jobs.py's company lookup keys off payload["company"]["title"]
        # (via company_slugify) and falls back to hardcoding 'virtuhire' when
        # that key is absent - true for scrape_virtuhire.py's payloads, but
        # this generic per-company detail endpoint ALSO carries no "company"
        # key (confirmed live 2026-08-19: same schema, company-scoped by URL
        # instead). Inject it so every non-VirtuHire source attributes
        # correctly instead of silently landing on VirtuHire's company row.
        # --company-name MUST slugify (company_slugify rule) to --company-slug.
        detail["company"] = {"title": args.company_name}

        payload = json.dumps(detail, ensure_ascii=False)
        content_hash = hashlib.sha256(payload.encode()).hexdigest()
        desc_lengths.append(len(detail.get("description", "")))

        if existing and existing[1] == content_hash:
            skipped += 1
            continue
        if existing:
            db.execute("UPDATE raw_jobs SET payload=?, content_hash=?, scraped_at=? WHERE id=?",
                       (payload, content_hash, now_iso, existing[0]))
        else:
            db.execute("INSERT INTO raw_jobs (source, source_uid, url, content_hash, payload, scraped_at) "
                       "VALUES (?,?,?,?,?,?)", (args.source, shortcode, url, content_hash, payload, now_iso))
        stored += 1
        if (i + 1) % 20 == 0:
            print(f"  [{i+1}/{len(candidates)}] stored={stored} skipped={skipped} failed={failed}")
        time.sleep(0.5)

    db.commit()

    # Unpublish jobs no longer in the live listing (filled/closed at source)
    live_codes = set(j["shortcode"] for j in jobs_list)
    # GUARDED 2026-08-22. This used to unpublish every stored job whose id
    # was absent from the fetch, with no floor - so a 200 carrying an empty
    # list emptied the source. See pipeline_guard.py.
    G.mark_seen(db, args.source, live_codes)
    unpublished, guard_status, guard_note = G.guard_unpublish(
        db, args.source, live_codes, len(jobs_list), stored=stored, unchanged=skipped)
    if guard_note:
        print("GUARD: %s" % guard_note)
    db.commit()

    desc_lengths.sort()
    n = len(desc_lengths)
    median_desc = desc_lengths[n // 2] if n else 0

    print(f"\n--- {args.company_name} SCRAPE COMPLETE ---")
    print(f"Total in listing: {len(jobs_list)} | SA/worldwide candidates: {len(candidates)}")
    print(f"Stored: {stored} | Skipped (unchanged): {skipped} | Failed: {failed}")
    print(f"Dropped on-site: {dropped_onsite} | Dropped hybrid: {dropped_hybrid} (RULE 3)")
    print(f"Median description length: {median_desc}")
    if unpublished:
        print(f"Unpublished {unpublished} jobs no longer in the live listing")
    print(f"NEXT: python normalise_jobs.py --source {args.source}")
    db.close()


if __name__ == "__main__":
    main()
