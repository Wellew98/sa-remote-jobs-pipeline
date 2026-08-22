"""
scrape_mercor_v2.py — real Mercor scraper, replaces the hand-curated
scrape_mercor.py (SUPERSEDED, see that file's top comment).

scrape_mercor.py hand-transcribed ~16 listings with ONE boilerplate
sa_evidence sentence and a generated one-line description, explicitly
documented as "skip LLM normalisation — these are curated" — it bypassed
RULE 1-3 entirely (14 of its 16 rows were unpublished 2026-08-19 for failing
RULE 3 once workplace_type was actually checked).

Investigation 2026-08-19 found `https://work.mercor.com/jobs` is server-
rendered (Next.js) and embeds ALL current listings as real structured JSON
in the page's own <script id="__NEXT_DATA__"> tag, at:
    props.pageProps.dehydratedState.queries[0].state.data.listings
Confirmed live: 362 listings, each with a REAL full description (hundreds to
thousands of chars, not a boilerplate one-liner), a structured
`workArrangement` field ("remote"/"hybrid"/"onsite" - 353/6/3 today - this
IS the RULE 3 signal, never derive workplace_type from the free-text
`location` field the way scrape_greenhouse_company.py has to), and an
`eligibleLocation` array of ISO3 country codes on ~1/3 of listings (real
structured RULE 1 context - fed to DeepSeek as an explicit "ELIGIBLE
COUNTRIES:" line in requirementsSection, never used to decide eligibility
ourselves - RULE 1 says only an LLM may do that).

Stores the same normalise_jobs.py-shaped adapter payload as the other
company scrapers (see scrape_ashby_company.py's docstring for why this
needs no changes to normalise_jobs.py itself).

Uses a NEW raw_jobs.source ("mercor_v2") distinct from the old boilerplate
source ("mercor.com") - same precedent already set by greenhouse_alxafrica
vs the old greenhouse.io/alxafrica - so old rows stay identifiable and are
retired explicitly (see dedupe_jobs.py / manual cleanup), never silently
overwritten.

Usage:
  python scrape_mercor_v2.py

ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import pipeline_guard as G
import json, sqlite3, hashlib, sys, os, re
from datetime import datetime, timezone
from urllib.request import Request

# Sends SARemoteJobsBot, falls back to a browser UA on 403. Every board we
# scrape was measured accepting the bot string on 2026-08-22.
from http_client import urlopen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")

JOBS_URL = "https://work.mercor.com/jobs"
REFERRAL_URL = "https://work.mercor.com/?referralCode=8f563416-2185-3721-d5f2-b427ce4092fb"

WORKPLACE_MAP = {"remote": "remote", "hybrid": "hybrid", "onsite": "on_site"}

# Reference table (objective, standard ISO 3166-1 alpha-3 names) - not an
# invented fact, same category as the WORKPLACE_MAP dicts in the other
# company scrapers. Covers the codes actually seen on live Mercor listings
# plus the common rest; an unmapped code falls back to itself, never blocks.
ISO3_NAMES = {
    "ZAF": "South Africa", "USA": "United States", "CAN": "Canada",
    "GBR": "United Kingdom", "IRL": "Ireland", "FRA": "France", "DEU": "Germany",
    "ESP": "Spain", "PRT": "Portugal", "ITA": "Italy", "NLD": "Netherlands",
    "BEL": "Belgium", "LUX": "Luxembourg", "AUT": "Austria", "DNK": "Denmark",
    "SWE": "Sweden", "FIN": "Finland", "NOR": "Norway", "ISL": "Iceland",
    "LIE": "Liechtenstein", "POL": "Poland", "CZE": "Czechia", "SVK": "Slovakia",
    "HUN": "Hungary", "SVN": "Slovenia", "HRV": "Croatia", "ROU": "Romania",
    "BGR": "Bulgaria", "GRC": "Greece", "CYP": "Cyprus", "MLT": "Malta",
    "EST": "Estonia", "LVA": "Latvia", "LTU": "Lithuania", "IND": "India",
    "MEX": "Mexico", "GTM": "Guatemala", "SLV": "El Salvador", "HND": "Honduras",
    "CRI": "Costa Rica", "PAN": "Panama", "DOM": "Dominican Republic",
    "COL": "Colombia", "ECU": "Ecuador", "PER": "Peru", "BOL": "Bolivia",
    "CHL": "Chile", "ARG": "Argentina", "URY": "Uruguay", "PRY": "Paraguay",
    "BRA": "Brazil", "JPN": "Japan", "AUS": "Australia", "NZL": "New Zealand",
    "SGP": "Singapore", "NGA": "Nigeria", "KEN": "Kenya", "EGY": "Egypt",
    "MAR": "Morocco", "GHA": "Ghana", "ARE": "United Arab Emirates",
    "ISR": "Israel", "PHL": "Philippines", "IDN": "Indonesia",
}


def fetch(url):
    req = Request(url)
    with urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_listings():
    html = fetch(JOBS_URL)
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        print("FAIL: __NEXT_DATA__ not found on work.mercor.com/jobs — page structure changed")
        sys.exit(1)
    data = json.loads(m.group(1))
    try:
        return data["props"]["pageProps"]["dehydratedState"]["queries"][0]["state"]["data"]["listings"]
    except (KeyError, IndexError) as e:
        print(f"FAIL: expected JSON path not found ({e}) — page structure changed")
        sys.exit(1)


def format_pay(j):
    freq = j.get("payRateFrequency") or "hour"
    rmin, rmax = j.get("rateMin"), j.get("rateMax")
    hourly = j.get("hourlyPayRate")
    if rmin and rmax and rmin != rmax:
        return f"${rmin}-${rmax}/{freq}"
    if hourly:
        return f"${hourly}/{freq}"
    if rmin:
        return f"${rmin}/{freq}"
    return None


def build_requirements(j):
    lines = []
    pay = format_pay(j)
    if pay:
        lines.append(f"PAY: {pay}")
    elig = j.get("eligibleLocation") or []
    if elig:
        names = [f"{ISO3_NAMES.get(code, code)} ({code})" for code in elig]
        lines.append(f"ELIGIBLE COUNTRIES: {', '.join(names)}")
    return "\n".join(lines)


def main():
    db = sqlite3.connect(DB_PATH)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    row = db.execute("SELECT id FROM companies WHERE slug='mercor'").fetchone()
    if not row:
        print("FAIL: companies.slug='mercor' not found — expected an existing row")
        sys.exit(1)

    print("Fetching Mercor listings (work.mercor.com/jobs)...")
    listings = fetch_listings()
    print(f"  Found {len(listings)} total listings")

    stored = skipped = dropped_onsite = dropped_hybrid = 0
    desc_lengths = []

    for j in listings:
        wp_raw = str(j.get("workArrangement") or "").lower()
        wp = WORKPLACE_MAP.get(wp_raw)
        if wp == "on_site":
            dropped_onsite += 1
            continue
        if wp == "hybrid":
            dropped_hybrid += 1
            continue
        if wp != "remote":
            # unrecognised/missing workArrangement - do not guess, do not store
            continue

        desc = j.get("description") or ""
        desc_lengths.append(len(desc))

        company_name = (j.get("companyName") or "").strip()
        department = [] if (not company_name or company_name == "Mercor") else [company_name]

        adapter = {
            "title": j.get("title", ""),
            "description": desc,
            "requirementsSection": build_requirements(j),
            "department": department,
            "location": {"countryName": "", "city": j.get("location") or ""},
            "remote": True,
            "workplace": "remote",
            "employmentType": j.get("commitment"),
            "published": j.get("postedAt"),
            "company": {"title": "Mercor", "website": None, "image": None},
            "url": REFERRAL_URL,
        }

        source_uid = j.get("listingId") or j.get("uid")
        if not source_uid:
            continue
        payload = json.dumps(adapter, ensure_ascii=False)
        content_hash = hashlib.sha256(payload.encode()).hexdigest()

        existing = db.execute("SELECT id, content_hash FROM raw_jobs WHERE source='mercor_v2' AND source_uid=?",
                              (source_uid,)).fetchone()
        if existing and existing[1] == content_hash:
            skipped += 1
            continue
        if existing:
            db.execute("UPDATE raw_jobs SET payload=?, content_hash=?, scraped_at=? WHERE id=?",
                       (payload, content_hash, now_iso, existing[0]))
        else:
            db.execute("INSERT INTO raw_jobs (source, source_uid, url, content_hash, payload, scraped_at) "
                       "VALUES ('mercor_v2',?,?,?,?,?)", (source_uid, adapter["url"], content_hash, payload, now_iso))
        stored += 1

    db.commit()

    # Unpublish mercor_v2 jobs no longer live
    live_ids = {j.get("listingId") or j.get("uid") for j in listings}
    # GUARDED 2026-08-22. This used to unpublish every stored job whose id
    # was absent from the fetch, with no floor - so a 200 carrying an empty
    # list emptied the source. See pipeline_guard.py.
    G.mark_seen(db, 'mercor_v2', live_ids)
    unpublished, guard_status, guard_note = G.guard_unpublish(
        db, 'mercor_v2', live_ids, len(listings), stored=stored, unchanged=skipped)
    if guard_note:
        print("GUARD: %s" % guard_note)
    db.commit()

    desc_lengths.sort()
    n = len(desc_lengths)
    median_desc = desc_lengths[n // 2] if n else 0

    print("\n--- Mercor v2 SCRAPE COMPLETE ---")
    print(f"Stored: {stored} | Skipped (unchanged): {skipped}")
    print(f"Dropped on-site: {dropped_onsite} | Dropped hybrid: {dropped_hybrid} (RULE 3)")
    print(f"Median description length: {median_desc}")
    if unpublished:
        print(f"Unpublished {unpublished} jobs no longer live")
    print("NEXT: python normalise_jobs.py --source mercor_v2")
    db.close()


if __name__ == "__main__":
    main()
