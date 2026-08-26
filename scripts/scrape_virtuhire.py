"""
PIPELINE PROOF — Step 1: Scrape VirtuHire with full job descriptions.
Target: https://apply.workable.com/virtuhire/
API: widget API for listings, detail API for full text.
"""
import pipeline_guard as G
import json, sqlite3, hashlib, time, sys, os
from datetime import datetime, timezone
from urllib.request import Request

# Sends SARemoteJobsBot, falls back to a browser UA on 403. Every board we
# scrape was measured accepting the bot string on 2026-08-22.
from http_client import urlopen
from urllib.error import HTTPError

WIDGET_URL = "https://apply.workable.com/api/v1/widget/accounts/virtuhire"
DETAIL_URL = "https://apply.workable.com/api/v1/accounts/virtuhire/jobs/{}"
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "jobs.db")

def fetch(url, retries=2):
    req = Request(url, headers={"Accept": "application/json"})
    for attempt in range(retries + 1):
        try:
            with urlopen(req, timeout=15) as resp:
                return json.loads(resp.read())
        except Exception as e:
            if attempt == retries:
                raise
            time.sleep(2 ** attempt)

def ensure_tables(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS raw_jobs (
            id INTEGER PRIMARY KEY,
            source        TEXT NOT NULL,
            source_uid    TEXT NOT NULL,
            url           TEXT NOT NULL,
            content_hash  TEXT NOT NULL,
            payload       TEXT NOT NULL,
            scraped_at    TEXT NOT NULL,
            UNIQUE(source, source_uid)
        );
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY,
            slug TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            domain TEXT,
            kind TEXT NOT NULL,
            evidence_urls TEXT,
            created_at TEXT, updated_at TEXT
        );
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY,
            raw_job_id INTEGER NOT NULL REFERENCES raw_jobs(id),
            company_id INTEGER REFERENCES companies(id),
            slug TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            summary TEXT,
            specialty TEXT,
            employment_type TEXT,
            seniority TEXT,
            salary_min REAL, salary_max REAL,
            salary_currency TEXT, salary_period TEXT,
            salary_note TEXT,
            salary_zar_min REAL, salary_zar_max REAL,
            fx_rate REAL, fx_date TEXT,
            sa_eligibility TEXT NOT NULL,
            sa_evidence TEXT,
            apply_url TEXT NOT NULL,
            link_status INTEGER, link_checked_at TEXT,
            hidden_badge INTEGER DEFAULT 0, badge_checked_at TEXT,
            posted_at TEXT,
            first_seen_at TEXT NOT NULL, last_seen_at TEXT NOT NULL,
            is_published INTEGER DEFAULT 0,
            reviewed_by_human INTEGER DEFAULT 0, reviewed_at TEXT
        );
        CREATE TABLE IF NOT EXISTS job_countries (job_id INTEGER, country TEXT, PRIMARY KEY (job_id, country));
        CREATE TABLE IF NOT EXISTS job_skills    (job_id INTEGER, skill   TEXT, PRIMARY KEY (job_id, skill));
    """)
    db.commit()

def main():
    db = sqlite3.connect(DB_PATH)
    ensure_tables(db)

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    source = "virtuhire"

    # Ensure VirtuHire company exists
    db.execute("""
        INSERT OR IGNORE INTO companies (slug, name, domain, kind, created_at)
        VALUES ('virtuhire', 'VirtuHire', 'virtuhire.com', 'agency', ?)
    """, (now_iso,))
    db.commit()

    # Step 1: Fetch listing
    print("Fetching VirtuHire job listing...")
    listing = fetch(WIDGET_URL)
    jobs_list = listing.get("jobs", [])
    print(f"  Found {len(jobs_list)} jobs in listing")

    # Step 2: Fetch details, store in raw_jobs.
    # Workable rate-limits aggressively (429 after ~20 rapid requests).
    # Polite pacing + exponential backoff on 429.
    stored = 0
    skipped = 0
    failed = 0
    desc_lengths = []

    for i, job_summary in enumerate(jobs_list):
        shortcode = job_summary["shortcode"]
        title = job_summary.get("title", "Untitled")
        url = f"https://apply.workable.com/j/{shortcode}"

        # Check if already in raw_jobs with same content
        existing = db.execute(
            "SELECT id, content_hash FROM raw_jobs WHERE source=? AND source_uid=?",
            (source, shortcode)
        ).fetchone()

        detail = None
        last_err = None
        for attempt in range(4):
            try:
                detail = fetch(DETAIL_URL.format(shortcode))
                break
            except HTTPError as e:
                last_err = e
                if e.code == 429:
                    wait = 3 * (2 ** attempt)  # 3, 6, 12, 24s
                    print(f"  [{i+1}/{len(jobs_list)}] 429 rate-limited — waiting {wait}s")
                    time.sleep(wait)
                    continue
                raise
            except Exception as e:
                last_err = e
                time.sleep(2)
                continue

        if detail is None:
            print(f"  [{i+1}/{len(jobs_list)}] FAILED {shortcode}: {last_err}")
            failed += 1
            continue

        # Full payload = the entire detail JSON
        payload = json.dumps(detail, ensure_ascii=False)
        content_hash = hashlib.sha256(payload.encode()).hexdigest()
        desc_text = detail.get("description", "")
        desc_lengths.append(len(desc_text))

        if existing and existing[1] == content_hash:
            skipped += 1
            continue

        if existing:
            db.execute(
                "UPDATE raw_jobs SET payload=?, content_hash=?, scraped_at=? WHERE id=?",
                (payload, content_hash, now_iso, existing[0])
            )
        else:
            db.execute(
                "INSERT INTO raw_jobs (source, source_uid, url, content_hash, payload, scraped_at) VALUES (?,?,?,?,?,?)",
                (source, shortcode, url, content_hash, payload, now_iso)
            )
        stored += 1
        if (i + 1) % 20 == 0:
            print(f"  [{i+1}/{len(jobs_list)}] stored={stored} skipped={skipped} failed={failed}")
        time.sleep(0.5)  # polite pacing — Workable 429s on rapid fire

    db.commit()

    # Step 2b: unpublish jobs whose shortcode has disappeared from the live
    # listing (filled/closed at source). Don't wait for the apply URL to
    # eventually 404 at build time - know directly from the listing diff.
    live_codes = set(j["shortcode"] for j in jobs_list)
    # GUARDED 2026-08-22 - see pipeline_guard.py. This block was missed in
    # the first sweep because its counter is named unpublished_count, not
    # unpublished. Same failure: an empty listing emptied all 82 jobs.
    G.mark_seen(db, source, live_codes)
    unpublished_count, guard_status, guard_note = G.guard_unpublish(
        db, source, live_codes, len(jobs_list), stored=stored, unchanged=skipped)
    if guard_note:
        print("GUARD: %s" % guard_note)
    db.commit()
    if unpublished_count:
        print(f"  Unpublished {unpublished_count} jobs no longer in VirtuHire's live listing")

    # Stats
    desc_lengths.sort()
    n = len(desc_lengths)
    mean_desc = sum(desc_lengths) / n if n else 0
    median_desc = desc_lengths[n // 2] if n else 0

    print(f"\n--- STEP 1 COMPLETE ---")
    print(f"Jobs in listing: {len(jobs_list)}")
    print(f"Stored in raw_jobs: {stored}")
    print(f"Skipped (unchanged): {skipped}")
    print(f"Failed: {failed}")
    print(f"Total in raw_jobs for VirtuHire: {db.execute('SELECT COUNT(*) FROM raw_jobs WHERE source=?', (source,)).fetchone()[0]}")
    print(f"Mean description length: {mean_desc:.0f}")
    print(f"Median description length: {median_desc:.0f}")

    # Acceptance test
    if median_desc >= 800:
        print("PASS: Median description >= 800 [OK]")
    else:
        print(f"FAIL: Median description {median_desc:.0f} < 800 [FAIL]")

    # Print 3 sample payloads. Debug output only: the CI database comes from the
    # cache chain, where dump_db.py writes payload='' for settled rows
    # (normalised_hash = content_hash). json.loads('') crashes, which failed
    # every nightly from 08-25 to 08-26 AFTER the scrape had succeeded and
    # passed its acceptance test. Guard it; an empty payload is expected there,
    # not a network problem.
    print("\n--- SAMPLE PAYLOADS ---")
    samples = db.execute("SELECT payload FROM raw_jobs WHERE source=? ORDER BY id LIMIT 3", (source,)).fetchall()
    for i, (payload,) in enumerate(samples):
        if not payload:
            print(f"\n--- Job {i+1}: (empty payload - row already normalised; nothing to show)")
            continue
        data = json.loads(payload)
        print(f"\n--- Job {i+1}: {data['title']} ---")
        print(f"  Country: {data.get('location',{}).get('country','?')}")
        print(f"  Dept: {data.get('department',[])}")
        print(f"  Published: {data.get('published','?')}")
        print(f"  Description length: {len(data.get('description',''))}")
        print(f"  First 200 chars: {data.get('description','')[:200]}...")

    db.close()

if __name__ == "__main__":
    main()
