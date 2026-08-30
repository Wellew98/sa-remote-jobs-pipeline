"""
scrape_teamtailor_company.py - generic single-company Teamtailor scraper.

New ATS type surfaced by the 2026-08-20 agency sweep (RAY AI at
careers.getray.ai). Teamtailor career sites are server-rendered and every job
detail page embeds a schema.org JobPosting block:

    <script type="application/ld+json"> {"@type":"JobPosting", ...} </script>

carrying title, full description, datePosted, employmentType, jobLocationType
and jobLocation.address.addressCountry. That is cleaner than parsing markup,
so this scraper reads the list page for links and then the JSON-LD per job.

RULE 3 is enforced on `jobLocationType == "TELECOMMUTE"`.

RULE 1: eligibility filtering uses `jobLocation.address.addressCountry == ZA`.
It deliberately IGNORES `applicantLocationRequirements` - on RAY AI's board
that field reads "Argentina" on all 20 postings including the South African
ones, which is default/misconfigured data rather than a real restriction.
Trusting it would have excluded every genuine SA role. Where a board sets that
field meaningfully the description text still reaches DeepSeek, which is what
actually decides eligibility.

Note these boards commonly repost one role per target country (RAY AI lists
"Virtual Executive Assistant" seven times, one each for ZA/KE/AR/HN/CR/BO/PY).
Only the ZA variants are stored; dedupe_jobs.py handles any residual overlap.

Usage:
  python scrape_teamtailor_company.py --base-url https://careers.getray.ai \
      --source ray_ai --company-slug ray-ai --company-name "RAY AI"

ASCII-only prints - Windows console is cp1252.
"""
import pipeline_guard as G
import json, sqlite3, hashlib, os, sys, re, argparse, ssl, time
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

_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE

LD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def fetch(url, timeout=30):
    req = Request(url)
    with urlopen(req, timeout=timeout, context=_CTX) as resp:
        return resp.read(3_000_000).decode("utf-8", errors="replace")


def job_links(base_url, listing_html):
    host = re.escape(base_url.rstrip("/"))
    found = re.findall(rf'href="({host}/jobs/[0-9a-zA-Z\-]+)"', listing_html)
    found += [base_url.rstrip("/") + p
              for p in re.findall(r'href="(/jobs/[0-9a-zA-Z\-]+)"', listing_html)]
    return sorted(set(found))


def job_posting_ld(html):
    for block in LD_RE.findall(html):
        try:
            data = json.loads(block)
        except (ValueError, TypeError):
            continue
        if isinstance(data, dict) and data.get("@type") == "JobPosting":
            return data
    return None


def countries_of(ld):
    locs = ld.get("jobLocation") or []
    if isinstance(locs, dict):
        locs = [locs]
    out = []
    for loc in locs:
        addr = (loc or {}).get("address") or {}
        country = addr.get("addressCountry")
        if country:
            out.append(str(country).strip().upper())
    return out


def location_label(ld):
    """Human location string for the adapter, from the board's own address."""
    locs = ld.get("jobLocation") or []
    if isinstance(locs, dict):
        locs = [locs]
    parts = []
    for loc in locs:
        addr = (loc or {}).get("address") or {}
        for key in ("addressLocality", "streetAddress", "addressCountry"):
            val = (addr.get(key) or "").strip()
            if val and val not in parts:
                parts.append(val)
    return ", ".join(parts) if parts else "South Africa"


EMP_MAP = {"FULL_TIME": "Full-time", "PART_TIME": "Part-time",
           "CONTRACTOR": "Contract", "TEMPORARY": "Contract",
           "INTERN": "Internship", "OTHER": None}


def identifier_value(ld, url):
    """schema.org's `identifier` on a JobPosting is typically a PropertyValue
    OBJECT ({"@type": "PropertyValue", "name": "...", "value": "7938916"}),
    not a bare string. str()-ing it directly used to stringify the whole dict
    into source_uid - and normalise_jobs.py builds the job slug from
    source_uid[:6], so that produced live slugs like 'ray-ai-{'@typ' for six
    RAY AI jobs (found 2026-08-27). Pull the real value out; fall back to the
    URL's own id segment if identifier is missing or an unrecognised shape."""
    ident = ld.get("identifier")
    if isinstance(ident, dict):
        ident = ident.get("value") or ident.get("name")
    return str(ident) if ident else url.rsplit("/", 1)[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True, help="careers site root, e.g. https://careers.getray.ai")
    ap.add_argument("--source", required=True)
    ap.add_argument("--company-slug", required=True)
    ap.add_argument("--company-name", required=True)
    ap.add_argument("--company-domain", default=None)
    ap.add_argument("--company-kind", default="agency")
    ap.add_argument("--country", default="ZA", help="ISO2 to keep (default ZA)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if company_slugify(args.company_name) != args.company_slug:
        print(f"FAIL: --company-name '{args.company_name}' slugifies to "
              f"'{company_slugify(args.company_name)}', not '{args.company_slug}'.")
        sys.exit(1)

    base = args.base_url.rstrip("/")
    print(f"Fetching {args.company_name} Teamtailor board at {base}/jobs ...")
    try:
        listing = fetch(base + "/jobs")
    except (HTTPError, URLError) as exc:
        print(f"FAIL: could not read the listing page: {exc}")
        sys.exit(1)

    links = job_links(base, listing)
    print(f"  Found {len(links)} job links")
    if not links:
        print("FAIL: no job links found - the board markup may have changed.")
        sys.exit(1)

    kept, dropped_country, dropped_onsite, no_ld = [], 0, 0, 0
    for url in links:
        try:
            ld = job_posting_ld(fetch(url))
        except (HTTPError, URLError):
            ld = None
        if not ld:
            no_ld += 1
            continue
        if str(ld.get("jobLocationType", "")).upper() != "TELECOMMUTE":
            dropped_onsite += 1
            continue
        if args.country.upper() not in countries_of(ld):
            dropped_country += 1
            continue
        kept.append((url, ld))
        time.sleep(0.15)

    print(f"  Remote ({args.country}): {len(kept)} | dropped other-country: {dropped_country} "
          f"| dropped non-remote: {dropped_onsite} (RULE 3) | no JSON-LD: {no_ld}")

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # --dry-run must not touch the DB at all, so it stays usable while another
    # pipeline stage holds a write lock.
    db = None
    if not args.dry_run:
        db = sqlite3.connect(DB_PATH, timeout=30)
        db.execute("""INSERT OR IGNORE INTO companies (slug, name, domain, kind, created_at, updated_at)
                      VALUES (?,?,?,?,?,?)""",
                   (args.company_slug, args.company_name, args.company_domain,
                    args.company_kind, now_iso, now_iso))
        db.commit()

    stored = skipped = 0
    desc_lengths = []
    for url, ld in kept:
        desc = html_to_text(ld.get("description") or "")
        desc_lengths.append(len(desc))
        adapter = {
            "title": ld.get("title") or "",
            "description": desc,
            "requirementsSection": "",
            "department": [(ld.get("hiringOrganization") or {}).get("name") or ""],
            "location": {"countryName": location_label(ld), "city": ""},
            "remote": True,
            "workplace": "remote",
            "employmentType": EMP_MAP.get(str(ld.get("employmentType") or "").upper()),
            "published": ld.get("datePosted"),
            "company": {"title": args.company_name, "website": args.company_domain, "image": None},
            "url": url,
        }
        source_uid = identifier_value(ld, url)
        payload = json.dumps(adapter, ensure_ascii=False)
        content_hash = hashlib.sha256(payload.encode()).hexdigest()

        if args.dry_run:
            stored += 1
            continue

        existing = db.execute("SELECT id, content_hash FROM raw_jobs WHERE source=? AND source_uid=?",
                              (args.source, source_uid)).fetchone()
        if existing and existing[1] == content_hash:
            skipped += 1
            continue
        if existing:
            db.execute("UPDATE raw_jobs SET payload=?, content_hash=?, scraped_at=?, url=? WHERE id=?",
                       (payload, content_hash, now_iso, url, existing[0]))
        else:
            db.execute("INSERT INTO raw_jobs (source, source_uid, url, content_hash, payload, scraped_at) "
                       "VALUES (?,?,?,?,?,?)", (args.source, source_uid, url, content_hash, payload, now_iso))
        stored += 1

    unpublished = 0
    if not args.dry_run:
        db.commit()
        # MUST use identifier_value() - the SAME function the store loop above
        # uses for source_uid. This line used to re-derive the id itself with
        # str(ld.get("identifier")), which stringifies the whole schema.org
        # PropertyValue DICT: "{'@type': 'PropertyValue', 'name': 'RAY AI',
        # 'value': '5686295'}". identifier_value() was fixed on 2026-08-27 and
        # this expression was not, so the two drifted apart and the overlap
        # between `live` and jobs.source_uid was EXACTLY ZERO. Consequences,
        # every single night: mark_seen() stamped nothing (so last_seen_at
        # froze and expire_jobs.py would age the jobs out regardless), and
        # guard_unpublish() saw every published job as absent from the board
        # and retired all of them - while the very same run reported
        # "Skipped (unchanged): 5". RAY AI's page read "Open roles: None today"
        # with five live South-African roles on its board.
        # Never derive an identity twice. One function, both call sites.
        live = {identifier_value(ld, u) for u, ld in kept}
        # GUARDED 2026-08-22. This used to unpublish every stored job whose id
        # was absent from the fetch, with no floor - so a 200 carrying an empty
        # list emptied the source. See pipeline_guard.py.
        G.mark_seen(db, args.source, live)
        unpublished, guard_status, guard_note = G.guard_unpublish(
            db, args.source, live, len(kept), stored=stored, unchanged=skipped)
        if guard_note:
            print("GUARD: %s" % guard_note)
        db.commit()

    desc_lengths.sort()
    median = desc_lengths[len(desc_lengths) // 2] if desc_lengths else 0
    print(f"\n--- {args.company_name} (Teamtailor) SCRAPE COMPLETE{' (DRY RUN)' if args.dry_run else ''} ---")
    print(f"Stored: {stored} | Skipped (unchanged): {skipped}")
    print(f"Median description length: {median}")
    if unpublished:
        print(f"Unpublished {unpublished} jobs no longer live")
    print(f"NEXT: python normalise_jobs.py --source {args.source}")
    if db is not None:
        db.close()


if __name__ == "__main__":
    main()
