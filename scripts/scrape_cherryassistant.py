"""
scrape_cherryassistant.py - Cherry Assistant (cherryassistant.com) scraper.

Cherry Assistant runs a Webflow site with no ATS behind it, but the job pages
are fully server-rendered with stable semantic classes, so a plain HTML parse
works and no browser is needed:

    /jobs                            -> links of the form /jobs/{slug}-{uuid}
    /jobs/{slug}-{uuid}              -> h1 title
                                        .jobs-detail-subtitle
                                        .jobs-detail-meta-label / -meta-value
                                        .jobs-detail-description

The meta block carries an explicit "Eligible locations" field ("South Africa",
"South Africa, Philippines", "Philippines", ...). That is the platform's own
statement of eligibility and is what RULE 1 filtering uses here - it is passed
through to DeepSeek as the location context rather than being keyword-matched
against description text.

Careful: the visible body text often names a client timezone such as
"Americas (North, Central, South America)". That is the client's working-hours
requirement, NOT candidate eligibility - the first job checked reads "Americas"
in the body while "Eligible locations" says "South Africa". Only the structured
field is trustworthy.

RULE 3: a posting must state it is remote somewhere in its own copy; anything
that does not is dropped rather than assumed.

Usage:
  python scrape_cherryassistant.py [--dry-run] [--limit N]

ASCII-only prints - Windows console is cp1252.
"""
import pipeline_guard as G
import json, sqlite3, hashlib, os, sys, re, argparse, ssl, time
import html as _html
from datetime import datetime, timezone
from urllib.request import Request

# Sends SARemoteJobsBot, falls back to a browser UA on 403. Every board we
# scrape was measured accepting the bot string on 2026-08-22.
from http_client import urlopen
from urllib.error import HTTPError, URLError

from scrape_lever_company import html_to_text  # shared helper

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")

BASE = "https://www.cherryassistant.com"
SOURCE = "cherry_assistant"
COMPANY_SLUG = "cherry-assistant"
COMPANY_NAME = "Cherry Assistant"

_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE


def fetch(url, timeout=30):
    with urlopen(Request(url), timeout=timeout, context=_CTX) as r:
        return r.read(3_000_000).decode("utf-8", errors="replace")


def flat(fragment):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def first(pattern, blob):
    found = re.findall(pattern, blob, re.S)
    return flat(found[0]) if found else ""


def parse_job(html_text, url):
    labels = [flat(x) for x in re.findall(r'class="jobs-detail-meta-label"[^>]*>(.*?)</', html_text, re.S)]
    values = [flat(x) for x in re.findall(r'class="jobs-detail-meta-value"[^>]*>(.*?)</', html_text, re.S)]
    meta = dict(zip(labels, values))

    desc_block = re.search(r'class="jobs-detail-description"[^>]*>(.*?)</div>\s*</div>', html_text, re.S)
    description = html_to_text(desc_block.group(1)) if desc_block else ""

    return {
        "url": url,
        "title": first(r"<h1[^>]*>(.*?)</h1>", html_text),
        "subtitle": first(r'class="jobs-detail-subtitle"[^>]*>(.*?)</', html_text),
        "eyebrow": first(r'class="jobs-detail-eyebrow"[^>]*>(.*?)</', html_text),
        "eligible": meta.get("Eligible locations", ""),
        "posted": meta.get("Posted", ""),
        "description": description,
    }


def is_remote(job):
    """RULE 3 - require the posting to say so itself, never assume."""
    blob = " ".join((job.get("subtitle"), job.get("eyebrow"),
                     job.get("title"), job.get("description"))).lower()
    if "hybrid" in blob or "on-site" in blob or "onsite" in blob:
        return "remote" in blob and "hybrid" not in blob
    return "remote" in blob


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    print(f"Fetching {COMPANY_NAME} board at {BASE}/jobs ...")
    try:
        listing = fetch(BASE + "/jobs")
    except (HTTPError, URLError) as exc:
        print(f"FAIL: could not read the listing page: {exc}")
        sys.exit(1)

    links = sorted(set(re.findall(r'href="(/jobs/[a-z0-9\-]+)"', listing, re.I)))
    links = [BASE + l for l in links]
    print(f"  Found {len(links)} job links")
    if not links:
        print("FAIL: no job links found - the board markup may have changed.")
        sys.exit(1)

    kept, dropped_country, dropped_remote = [], 0, 0
    for url in links:
        try:
            job = parse_job(fetch(url), url)
        except (HTTPError, URLError):
            continue
        if "south africa" not in (job["eligible"] or "").lower():
            dropped_country += 1
            continue
        if not is_remote(job):
            dropped_remote += 1
            continue
        kept.append(job)
        time.sleep(0.15)

    print(f"  South Africa eligible and remote: {len(kept)} "
          f"| dropped other-country: {dropped_country} | dropped non-remote: {dropped_remote} (RULE 3)")

    if args.limit:
        kept = kept[:args.limit]

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    db = None
    if not args.dry_run:
        db = sqlite3.connect(DB_PATH, timeout=30)
        db.execute("""INSERT OR IGNORE INTO companies (slug, name, domain, kind, created_at, updated_at)
                      VALUES (?,?,?,?,?,?)""",
                   (COMPANY_SLUG, COMPANY_NAME, "cherryassistant.com", "agency", now_iso, now_iso))
        db.commit()

    stored = skipped = 0
    desc_lengths = []
    for job in kept:
        desc_lengths.append(len(job["description"]))
        adapter = {
            "title": job["title"],
            "description": job["description"],
            # The board's own eligibility statement, so the model quotes a real
            # field rather than inferring from client-timezone copy.
            "requirementsSection": f"Eligible locations: {job['eligible']}" if job["eligible"] else "",
            "department": [""],
            "location": {"countryName": job["eligible"] or "South Africa", "city": ""},
            "remote": True,
            "workplace": "remote",
            "employmentType": None,
            "published": job["posted"] or None,
            "company": {"title": COMPANY_NAME, "website": "cherryassistant.com", "image": None},
            "url": job["url"],
        }
        source_uid = job["url"].rsplit("/", 1)[-1]
        payload = json.dumps(adapter, ensure_ascii=False)
        content_hash = hashlib.sha256(payload.encode()).hexdigest()

        if args.dry_run:
            stored += 1
            continue

        existing = db.execute("SELECT id, content_hash FROM raw_jobs WHERE source=? AND source_uid=?",
                              (SOURCE, source_uid)).fetchone()
        if existing and existing[1] == content_hash:
            skipped += 1
            continue
        if existing:
            db.execute("UPDATE raw_jobs SET payload=?, content_hash=?, scraped_at=?, url=? WHERE id=?",
                       (payload, content_hash, now_iso, job["url"], existing[0]))
        else:
            db.execute("INSERT INTO raw_jobs (source, source_uid, url, content_hash, payload, scraped_at) "
                       "VALUES (?,?,?,?,?,?)",
                       (SOURCE, source_uid, job["url"], content_hash, payload, now_iso))
        stored += 1

    unpublished = 0
    if not args.dry_run:
        db.commit()
        live = {j["url"].rsplit("/", 1)[-1] for j in kept}
        # GUARDED 2026-08-22. This used to unpublish every stored job whose id
        # was absent from the fetch, with no floor - so a 200 carrying an empty
        # list emptied the source. See pipeline_guard.py.
        G.mark_seen(db, SOURCE, live)
        unpublished, guard_status, guard_note = G.guard_unpublish(
            db, SOURCE, live, len(kept), stored=stored, unchanged=skipped)
        if guard_note:
            print("GUARD: %s" % guard_note)
        db.commit()
        db.close()

    desc_lengths.sort()
    median = desc_lengths[len(desc_lengths) // 2] if desc_lengths else 0
    print(f"\n--- {COMPANY_NAME} SCRAPE COMPLETE{' (DRY RUN)' if args.dry_run else ''} ---")
    print(f"Stored: {stored} | Skipped (unchanged): {skipped}")
    print(f"Median description length: {median}")
    if unpublished:
        print(f"Unpublished {unpublished} jobs no longer live")
    print(f"NEXT: python normalise_jobs.py --source {SOURCE}")


if __name__ == "__main__":
    main()
