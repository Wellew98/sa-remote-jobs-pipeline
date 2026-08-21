"""
normalise_jobs.py — source-generalised DeepSeek normaliser.
Reads raw_jobs for any source, calls DeepSeek v4-flash, validates, inserts into jobs.

Per NORMALISER_GENERALISATION.md §1:
  1a. --source parameter (default virtuhire), --limit, --dry-run
  1b. per-job company lookup (scraper's slugify, imported to prevent drift)
  1c. job slug: {title}-{company_slug}-{uid6}, IntegrityError retry with uid12
  1d. prompt, verbatim validator, workplace guard, publish gate unchanged.

§0a cost filter (workable_search only): skip payloads that mention neither
South Africa nor worldwide/anywhere/EMEA wording — they can only normalise to
'unknown', which never publishes. This decides what the MODEL sees, not
eligibility.
"""
import json, sqlite3, hashlib, os, re, time, sys, argparse
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from concurrent.futures import ThreadPoolExecutor, as_completed

from scrape_workable_search import slugify as company_slugify  # never drift

API_KEY = os.environ.get("DEEPSEEK_API_KEY")
BASE_URL = "https://api.deepseek.com"
MODEL = "deepseek-v4-flash"
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "jobs.db")

SYSTEM_PROMPT = """You extract structured data from job postings. Return ONLY valid JSON matching
the schema. No markdown, no commentary.

You are assessing whether a person living in SOUTH AFRICA can apply for and
legally hold this role. Be conservative. A wrong "yes" wastes a real person's
time and damages our credibility.

SCHEMA:
{
  "title": string,
  "company": string,
  "description": string,
  "summary": string,
  "specialty": string,
  "employment_type": "Full-time"|"Part-time"|"Contract"|"Freelance"|"Internship"|null,
  "seniority": "Entry"|"Mid"|"Senior"|"Lead"|"Executive"|null,
  "salary_min": number|null,
  "salary_max": number|null,
  "salary_currency": "USD"|"ZAR"|"EUR"|"GBP"|null,
  "salary_period": "hr"|"mo"|"yr"|null,
  "salary_note": string|null,
  "skills": [string],
  "countries": [string],
  "sa_eligibility": "explicit"|"global"|"unknown"|"excluded",
  "sa_evidence": string
}

SA ELIGIBILITY — THE MOST IMPORTANT FIELD:

"explicit"  The text names South Africa (or Africa) among eligible locations.
"global"    The text states worldwide/global/anywhere remote AND you found no
            country restriction anywhere in the posting.
"unknown"   You cannot determine it. THIS IS THE DEFAULT.
"excluded"  The text restricts to regions that exclude South Africa
            (US-only, EU-only, UK-only, "must be authorised to work in X",
            a specific non-SA city or country as the work location).

RULES:
1. DEFAULT TO "unknown". Absence of a restriction is NOT evidence of
   eligibility. If the posting simply says "Remote" with no further detail,
   that is "unknown", not "global".
2. sa_evidence MUST be a VERBATIM quote copied from the posting that justifies
   your call. Do not paraphrase. Do not summarise. If you cannot find such a
   quote, return "unknown" with an empty sa_evidence.
3. THE TITLE IS BINDING. If the title contains a geographic restriction
   ("100% Remote EU", "Remote - USA", "UK based"), return "excluded" no matter
   what the body says.
4. A named non-SA work location means "excluded", even alongside the word
   "remote". "Remote - New York" is excluded.
5. "countries" may ONLY contain countries explicitly listed in the posting.
   Never infer. Empty array if none are named.
6. Copy the description in full. Do not shorten it."""

ALLOWED_ELIGIBILITY = {"explicit", "global", "unknown", "excluded"}
ALLOWED_TYPES = {"Full-time", "Part-time", "Contract", "Freelance", "Internship"}
ALLOWED_SENIORITY = {"Entry", "Mid", "Senior", "Lead", "Executive"}
ALLOWED_CURRENCIES = {"USD", "ZAR", "EUR", "GBP"}
ALLOWED_PERIODS = {"hr", "mo", "yr"}

REQUIRED_KEYS = [
    "title", "company", "description", "summary", "specialty",
    "employment_type", "seniority", "salary_min", "salary_max",
    "salary_currency", "salary_period", "salary_note",
    "skills", "countries", "sa_eligibility", "sa_evidence"
]

# §0a filter terms — deciding what the model sees, NOT eligibility
SA_TERMS = ["south africa", "south african", "cape town", "johannesburg",
            "durban", "pretoria", "stellenbosch", "bloemfontein", "gqeberha",
            "sandton", "centurion", "sa-based", " africa", "africa "]
GLOBAL_TERMS = ["worldwide", "anywhere", "emea", "all countries", "any country",
                "across the globe", "globally remote"]


def legacy_slugify(text):
    """Job-slug rule. Keeps existing VirtuHire slugs byte-identical
    (the rule normalise_virtuhire.py always used). NOT for company lookups."""
    text = text.lower().strip()
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    text = re.sub(r'\s+', '-', text)
    text = re.sub(r'-+', '-', text)
    return text[:100].strip('-')


def passes_prefilter(payload):
    """§0a: skip rows with no SA reference and no worldwide wording."""
    text = (payload or "").lower()
    if any(t in text for t in SA_TERMS):
        return True
    if any(t in text for t in GLOBAL_TERMS):
        return True
    return False


def call_deepseek(payload_text):
    """Call DeepSeek v4-flash. Returns (content, usage_dict, error_string)."""
    req_body = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": payload_text},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0,
        "stream": False,
        "thinking": {"type": "disabled"},
    }

    req = Request(
        f"{BASE_URL}/chat/completions",
        data=json.dumps(req_body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except HTTPError as e:
        return None, None, f"HTTP {e.code}: {e.read().decode('utf-8', errors='replace')[:200]}"
    except Exception as e:
        return None, None, f"Request error: {e}"

    msg = data["choices"][0]["message"]
    content = msg.get("content", "")
    usage = data.get("usage", {})
    return content, usage, None



MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"], 1)}


def to_iso_date(value):
    """Normalise a posting date to YYYY-MM-DD.

    This used to be `published[:10]`, which is correct for an ISO timestamp
    and destroys anything else: "August 11, 2026" was stored as "August 11,"
    and rendered on the site - and in JSON-LD datePosted - as a broken date.
    Returns None rather than a guess when the value cannot be read.
    """
    if not value:
        return None
    v = str(value).strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", v)
    if m:
        return "%s-%s-%s" % m.groups()
    m = re.match(r"([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})", v)
    if m and m.group(1).lower() in MONTHS:
        return "%s-%02d-%02d" % (m.group(3), MONTHS[m.group(1).lower()], int(m.group(2)))
    m = re.match(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", v)
    if m and m.group(2).lower() in MONTHS:
        return "%s-%02d-%02d" % (m.group(3), MONTHS[m.group(2).lower()], int(m.group(1)))
    return None


def validate(parsed, source_text):
    """Validate normalised output. Returns (True, None) or (False, reason)."""
    for key in REQUIRED_KEYS:
        if key not in parsed:
            return False, f"Missing key: {key}"

    elig = parsed["sa_eligibility"]
    if elig not in ALLOWED_ELIGIBILITY:
        return False, f"Invalid sa_eligibility: {elig}"

    evidence = (parsed.get("sa_evidence") or "").strip()
    if elig in ("explicit", "global") and not evidence:
        return False, f"Empty sa_evidence with eligibility={elig}"

    if evidence:
        src_nohtml = re.sub(r'<[^>]+>', ' ', source_text)
        ev_norm = re.sub(r'\s+', ' ', evidence.lower()).strip()
        src_norm = re.sub(r'\s+', ' ', src_nohtml.lower()).strip()
        if ev_norm not in src_norm:
            return False, f"Evidence not found in source: \"{evidence[:80]}...\""

    # Casing-only drift ("Part-Time" vs "Part-time") is the model formatting a
    # label, not misreading the posting - canonicalise it in place rather than
    # throwing away an otherwise valid job. Anything that still doesn't match a
    # known value is a real disagreement and is rejected as before.
    for field, allowed in (("employment_type", ALLOWED_TYPES),
                           ("seniority", ALLOWED_SENIORITY),
                           ("salary_currency", ALLOWED_CURRENCIES),
                           ("salary_period", ALLOWED_PERIODS)):
        value = parsed.get(field)
        if not value:
            continue
        if value in allowed:
            continue
        canonical = next((a for a in allowed if a.lower() == str(value).strip().lower()), None)
        if canonical is None:
            return False, f"Invalid {field}: {value}"
        parsed[field] = canonical

    return True, None


def normalise_one(row, db):
    """Normalise one raw_job. Returns dict with result or error.
    Runs in a worker thread — uses its own DB connection (SQLite forbids
    cross-thread use of a connection)."""
    ldb = sqlite3.connect(DB_PATH)
    try:
        return _normalise_one(row, ldb)
    finally:
        ldb.close()


def _normalise_one(row, db):
    raw_id, source_uid, payload, content_hash, raw_url = row
    raw_data = json.loads(payload)

    title = raw_data.get("title", "")
    desc = raw_data.get("description", "")
    reqs = raw_data.get("requirementsSection") or raw_data.get("requirements", "")
    dept = raw_data.get("department", [])
    if isinstance(dept, str):
        dept = [dept]
    location = raw_data.get("location", {}) or {}
    country = location.get("countryName") or location.get("country", "")
    city = location.get("city", "")
    remote = raw_data.get("remote", None)
    workplace = str(raw_data.get("workplace", "")).lower()
    emp_type = raw_data.get("employmentType") or raw_data.get("employment_type", "")
    published = raw_data.get("published") or raw_data.get("publishedOn", "")

    posting_text = f"""TITLE: {title}
DEPARTMENT: {', '.join(dept) if dept else 'Not specified'}
LOCATION: {city}, {country} ({'Remote' if remote else workplace or 'Not specified'})
EMPLOYMENT TYPE: {emp_type or 'Not specified'}
PUBLISHED: {published}

DESCRIPTION:
{desc}

REQUIREMENTS:
{reqs}"""

    content, usage, error = call_deepseek(posting_text)
    if error:
        return {"raw_id": raw_id, "error": error, "source_uid": source_uid}

    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as e:
        return {"raw_id": raw_id, "error": f"JSON parse error: {e}", "source_uid": source_uid, "raw_response": content[:200]}

    ok, reason = validate(parsed, posting_text)
    if not ok:
        return {"raw_id": raw_id, "error": f"Validation: {reason}", "source_uid": source_uid, "parsed": parsed}

    published_date = to_iso_date(published)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Workplace type from structured source fields — never trust the LLM.
    if workplace in ("on_site", "onsite", "on-site", "in_office"):
        workplace_type = "onsite"
    elif workplace == "hybrid":
        workplace_type = "hybrid"
    elif workplace in ("remote",):
        workplace_type = "remote"
    elif remote is True:
        workplace_type = "remote"
    elif remote is False:
        workplace_type = "onsite"
    else:
        workplace_type = "unknown"

    eligible = parsed["sa_eligibility"] in ("explicit", "global")
    publishable = eligible and workplace_type == "remote"

    # §1b company mapping: lookup by the scraper's slugify; virtuhire fallback
    comp = raw_data.get("company") or {}
    cname = (comp.get("title") or "").strip()
    cslug = None
    if cname:
        cslug = company_slugify(cname) or "unknown"
        cid_row = db.execute("SELECT id, blocked FROM companies WHERE slug=?", (cslug,)).fetchone()
        if cid_row:
            cid = cid_row[0]
            if cid_row[1]:
                # Company is blocked (e.g. rand-paying / SA-domestic — Decision 3).
                # Never publish, no matter what the LLM decided on eligibility.
                publishable = False
        else:
            website = comp.get("website") or ""
            image = comp.get("image") or ""
            domain = re.sub(r"^https?://(www\.)?", "", website).rstrip("/") if website else None
            cur = db.execute(
                "INSERT INTO companies (slug, name, domain, kind, logo_path, created_at) "
                "VALUES (?,?,?,?,?,?)",
                (cslug, cname, domain, "employer", image, now_iso))
            cid = cur.lastrowid
    else:
        # VirtuHire payloads carry no company object
        cslug = "virtuhire"
        row = db.execute("SELECT id FROM companies WHERE slug='virtuhire'").fetchone()
        if row:
            cid = row[0]
        else:
            db.execute("INSERT INTO companies (slug, name, domain, kind, created_at) "
                       "VALUES (?,?,?,?,?)", ("virtuhire", "VirtuHire", "virtuhire.com", "agency", now_iso))
            db.commit()
            cid = db.execute("SELECT last_insert_rowid()").fetchone()[0]

    # §1c slug scheme with collision retry (uid lowercased — legacy rule
    # lowercased the entire slug, so live VirtuHire slugs have lowercase uids)
    base = legacy_slugify(f"{parsed['title']}-{cslug}")
    slug = f"{base}-{source_uid[:6].lower()}"
    for uid_len in (6, 12, 16):
        slug = f"{base}-{source_uid[:uid_len].lower()}"
        exists = db.execute("SELECT id FROM jobs WHERE slug=? AND raw_job_id != ?",
                            (slug, raw_id)).fetchone()
        if not exists:
            break

    job = {
        "raw_job_id": raw_id,
        "company_id": cid,
        "slug": slug,
        "title": parsed["title"],
        "description": parsed["description"],
        "summary": parsed.get("summary") or "",
        "specialty": parsed.get("specialty") or "General",
        "employment_type": parsed.get("employment_type"),
        "seniority": parsed.get("seniority"),
        "salary_min": parsed.get("salary_min"),
        "salary_max": parsed.get("salary_max"),
        "salary_currency": parsed.get("salary_currency"),
        "salary_period": parsed.get("salary_period"),
        "salary_note": parsed.get("salary_note"),
        "sa_eligibility": parsed["sa_eligibility"],
        "sa_evidence": parsed["sa_evidence"],
        "workplace_type": workplace_type,
        # The two-step Workable per-company detail endpoint (VirtuHire,
        # scrape_workable_company.py) carries no "url" key in its own JSON -
        # only the scraper-supplied raw_jobs.url column has the real apply
        # link. workable_search's payload DOES carry "url" inline. Prefer
        # the payload key when present, fall back to the DB column.
        "apply_url": raw_data.get("url") or raw_url or "",
        "posted_at": published_date,
        "first_seen_at": now_iso,
        "last_seen_at": now_iso,
        "is_published": 1 if publishable else 0,
        "skills": parsed.get("skills", []),
        "countries": parsed.get("countries", []),
        "usage": usage,
        "content_hash": content_hash,
    }
    return {"job": job, "error": None, "raw_id": raw_id, "source_uid": source_uid}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="virtuhire")
    ap.add_argument("--limit", type=int, default=0, help="0 = unlimited")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-prefilter-for", default="",
                    help="comma-separated company slugs whose rows bypass the §0a prefilter")
    args = ap.parse_args()

    if not API_KEY:
        print("FAIL: DEEPSEEK_API_KEY not set")
        sys.exit(1)

    db = sqlite3.connect(DB_PATH)

    try:
        db.execute("ALTER TABLE raw_jobs ADD COLUMN normalised_hash TEXT")
        db.commit()
    except sqlite3.OperationalError:
        pass

    raw_rows = db.execute(
        "SELECT id, source_uid, payload, content_hash, url FROM raw_jobs "
        "WHERE source=? AND (normalised_hash IS NULL OR normalised_hash != content_hash)",
        (args.source,)).fetchall()

    # §0a pre-filter for workable_search (see spec). Rows whose payload's
    # company slug is in --no-prefilter-for bypass the filter entirely.
    prefiltered = 0
    if args.source == "workable_search":
        bypass_slugs = {s.strip() for s in args.no_prefilter_for.split(",") if s.strip()}
        kept = []
        for r in raw_rows:
            try:
                comp_title = (json.loads(r[2]).get("company") or {}).get("title", "")
                cslug = company_slugify(comp_title)
            except Exception:
                cslug = ""
            if cslug in bypass_slugs or passes_prefilter(r[2]):
                kept.append(r)
            else:
                prefiltered += 1
        raw_rows = kept
        print(f"Prefilter: skipped {prefiltered} rows with no SA/worldwide wording"
              + (f" (bypass: {args.no_prefilter_for})" if bypass_slugs else ""))

    if args.limit:
        raw_rows = raw_rows[:args.limit]

    print(f"Normalising {len(raw_rows)} jobs (source={args.source}, new/changed) "
          f"{'DRY-RUN' if args.dry_run else ''}...")

    rejected = []
    succeeded = []
    created_companies = 0
    looked_up = 0
    collisions = 0
    usage_total = {"prompt_tokens": 0, "completion_tokens": 0,
                   "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 0}

    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(normalise_one, row, db): row for row in raw_rows}
        for i, future in enumerate(as_completed(futures)):
            result = future.result()
            if result.get("error"):
                rejected.append(result)
                if len(rejected) <= 5:
                    print(f"  REJECT: [{result['source_uid']}] {result['error'][:100]}")
            else:
                succeeded.append(result)
                u = result["job"].pop("usage", {})
                for k in usage_total:
                    usage_total[k] += u.get(k, 0)
                content_hash = result["job"].pop("content_hash", "")
                skills = result["job"].pop("skills", [])
                countries = result["job"].pop("countries", [])

                job = result["job"]
                raw_id = job["raw_job_id"]

                if args.dry_run:
                    continue

                db.execute("UPDATE raw_jobs SET normalised_hash=? WHERE id=?", (content_hash, raw_id))

                existing = db.execute(
                    "SELECT id FROM jobs WHERE raw_job_id=?", (job["raw_job_id"],)).fetchone()

                if existing:
                    jid = existing[0]
                    db.execute("""UPDATE jobs SET
                        title=?, description=?, summary=?, specialty=?,
                        employment_type=?, seniority=?, salary_min=?, salary_max=?,
                        salary_currency=?, salary_period=?, salary_note=?,
                        sa_eligibility=?, sa_evidence=?, workplace_type=?, apply_url=?,
                        posted_at=?, last_seen_at=?, is_published=?
                        WHERE id=?""", (
                        job["title"], job["description"], job["summary"], job["specialty"],
                        job["employment_type"], job["seniority"], job["salary_min"], job["salary_max"],
                        job["salary_currency"], job["salary_period"], job["salary_note"],
                        job["sa_eligibility"], job["sa_evidence"], job["workplace_type"], job["apply_url"],
                        job["posted_at"], job["last_seen_at"], job["is_published"], jid))
                    db.execute("DELETE FROM job_skills WHERE job_id=?", (jid,))
                    db.execute("DELETE FROM job_countries WHERE job_id=?", (jid,))
                else:
                    try:
                        db.execute("""INSERT INTO jobs (
                            raw_job_id, company_id, slug, title, description, summary, specialty,
                            employment_type, seniority, salary_min, salary_max,
                            salary_currency, salary_period, salary_note,
                            sa_eligibility, sa_evidence, workplace_type, apply_url,
                            posted_at, first_seen_at, last_seen_at, is_published
                        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
                            job["raw_job_id"], job["company_id"], job["slug"],
                            job["title"], job["description"], job["summary"], job["specialty"],
                            job["employment_type"], job["seniority"],
                            job["salary_min"], job["salary_max"],
                            job["salary_currency"], job["salary_period"], job["salary_note"],
                            job["sa_eligibility"], job["sa_evidence"], job["workplace_type"], job["apply_url"],
                            job["posted_at"], job["first_seen_at"], job["last_seen_at"],
                            job["is_published"]))
                    except sqlite3.IntegrityError:
                        # slug collision despite retry — unique source_uid full
                        collisions += 1
                        full_slug = legacy_slugify(f"{job['title']}-{job['company_id']}") + f"-{job['raw_job_id']}"
                        db.execute("""INSERT INTO jobs (
                            raw_job_id, company_id, slug, title, description, summary, specialty,
                            employment_type, seniority, salary_min, salary_max,
                            salary_currency, salary_period, salary_note,
                            sa_eligibility, sa_evidence, workplace_type, apply_url,
                            posted_at, first_seen_at, last_seen_at, is_published
                        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
                            job["raw_job_id"], job["company_id"], full_slug,
                            job["title"], job["description"], job["summary"], job["specialty"],
                            job["employment_type"], job["seniority"],
                            job["salary_min"], job["salary_max"],
                            job["salary_currency"], job["salary_period"], job["salary_note"],
                            job["sa_eligibility"], job["sa_evidence"], job["workplace_type"], job["apply_url"],
                            job["posted_at"], job["first_seen_at"], job["last_seen_at"],
                            job["is_published"]))
                    jid = db.execute("SELECT last_insert_rowid()").fetchone()[0]

                for skill in skills:
                    db.execute("INSERT OR IGNORE INTO job_skills (job_id, skill) VALUES (?,?)", (jid, skill))
                for country in countries:
                    db.execute("INSERT OR IGNORE INTO job_countries (job_id, country) VALUES (?,?)", (jid, country))

            if (i + 1) % 20 == 0:
                if not args.dry_run:
                    db.commit()
                print(f"  [{i+1}/{len(raw_rows)}] done, {len(succeeded)} ok, {len(rejected)} rejected")

    if not args.dry_run:
        db.commit()

    print(f"\n{'='*60}")
    print(f"NORMALISATION {'DRY-RUN ' if args.dry_run else ''}COMPLETE (source={args.source})")
    print(f"  Attempted: {len(raw_rows)}")
    print(f"  Succeeded: {len(succeeded)}")
    print(f"  Rejected:  {len(rejected)}")
    if prefiltered:
        print(f"  Prefiltered out: {prefiltered}")

    if rejected:
        reasons = {}
        for r in rejected:
            err = r["error"].split(":")[0].strip()
            reasons[err] = reasons.get(err, 0) + 1
        print("\n  Rejection breakdown:")
        for reason, count in sorted(reasons.items(), key=lambda x: -x[1]):
            print(f"    {reason}: {count}")
        verbatim = sum(1 for r in rejected if "Evidence not found" in r["error"])
        print(f"    (of which verbatim-quote check: {verbatim})")

    elig_dist = {}
    pub = 0
    for r in succeeded:
        j = r["job"]
        elig_dist[j["sa_eligibility"]] = elig_dist.get(j["sa_eligibility"], 0) + 1
        if j["is_published"]:
            pub += 1
    print("\n  Eligibility distribution (succeeded):")
    for k in ("explicit", "global", "unknown", "excluded"):
        if elig_dist.get(k):
            print(f"    {k}: {elig_dist[k]}")
    print(f"  Publishable (eligible AND remote): {pub}")

    hit = usage_total.get("prompt_cache_hit_tokens", 0)
    miss = usage_total.get("prompt_cache_miss_tokens", 0)
    ct = usage_total.get("completion_tokens", 0)
    cost = (hit / 1e6) * 0.0028 + (miss / 1e6) * 0.14 + (ct / 1e6) * 0.28
    print(f"\n  DeepSeek usage: in={hit+miss} (hit={hit} miss={miss}) out={ct}")
    print(f"  Cost: ${cost:.6f}")

    db.close()


if __name__ == "__main__":
    main()
