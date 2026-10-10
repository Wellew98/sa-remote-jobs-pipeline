"""
normalise_jobs.py — source-generalised LLM normaliser.
Reads raw_jobs for any source, calls an LLM via llm_provider, validates, inserts
into jobs.

2026-08-22: no longer DeepSeek-specific. Provider order, pacing, fallback and
pricing live in llm_provider.py; the free tiers (Cerebras, then Gemini) are
tried first and a PAID provider is unreachable without --allow-paid. The model
is also no longer asked to echo the job description back - build_description()
assembles it from the stored payload, which is free, deterministic and actually
the employer's own words.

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
import html as _html
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from concurrent.futures import ThreadPoolExecutor, as_completed

from scrape_workable_search import slugify as company_slugify  # never drift
import llm_provider

# Provider choice, pacing, fallback and pricing all live in llm_provider.py.
# This module no longer knows or cares which service answers - it only knows the
# free tiers are tried first and that nothing paid runs without --allow-paid.
llm_provider.load_env()

# Default off, and main() only ever sets it from an explicit --allow-paid.
# Module-level so a direct import of normalise_one() cannot NameError, and so
# the safe value is the one you get by doing nothing.
ALLOW_PAID = False

# Set by main() from --source; read inside worker threads.
SOURCE_NAME = [""]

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
  "countries": [string],          // where an applicant may LIVE - see rule 5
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
5. "countries" is WHERE AN APPLICANT MAY BE LOCATED, and may ONLY contain
   countries the posting explicitly names as open. Never infer. Empty array if
   none are named. It is NOT a list of every country the posting mentions:
   - EXCLUDE any country named as ineligible, restricted or sanctioned. A
     payments or compliance notice listing countries that CANNOT be paid or
     hired ("we are unable to onboard contractors in Iran, Cuba, North Korea")
     is the opposite of eligibility. Do not copy that list in.
   - EXCLUDE the employer's own office, headquarters or place of incorporation
     when the posting does not say an applicant may live there.
   - EXCLUDE a country named only as the market served, the client's location,
     or a time zone to overlap with. Rule 7 applies here too.
   Use the country's ordinary English name ("South Africa", "United States").
   Do not return a region ("LATAM", "EMEA", "Europe") - if the posting only
   names a region, leave the array empty and let sa_evidence carry the quote.
6. "summary" is 1-2 sentences in your own words. Everything else you return
   must come from the posting.
7. A TIME ZONE OR WORKING-HOURS REQUIREMENT IS NOT A LOCATION RESTRICTION.
   "Time Zone: US Time Zones (EST-PST)", "must work UK hours", "4 hours of
   overlap with PST" all describe WHEN someone works, not WHERE they may live.
   A South African can work US hours. Only a requirement about where the person
   RESIDES or is AUTHORISED TO WORK can make a role "excluded".
   Rule 4 is about a named work LOCATION. Do not apply it to a clock."""

ALLOWED_ELIGIBILITY = {"explicit", "global", "unknown", "excluded"}
ALLOWED_TYPES = {"Full-time", "Part-time", "Contract", "Freelance", "Internship"}
ALLOWED_SENIORITY = {"Entry", "Mid", "Senior", "Lead", "Executive"}
ALLOWED_CURRENCIES = {"USD", "ZAR", "EUR", "GBP"}
ALLOWED_PERIODS = {"hr", "mo", "yr"}

# Real labels models return that mean one of ours. "Director" alone was
# rejecting whole jobs: a genuine, SA-eligible, remote role thrown away over a
# seniority word. These fields are descriptive - they colour a card and drive a
# filter. Only sa_eligibility and sa_evidence decide whether we publish, so an
# unmappable value here now becomes NULL and the job survives. See RULE 2: the
# things worth rejecting a job over are the things that prove eligibility.
SENIORITY_SYNONYMS = {
    "director": "Executive", "vp": "Executive", "vice president": "Executive",
    "c-level": "Executive", "chief": "Executive", "head": "Lead",
    "principal": "Lead", "staff": "Senior", "sr": "Senior",
    "junior": "Entry", "jr": "Entry", "intern": "Entry", "internship": "Entry",
    "graduate": "Entry", "entry-level": "Entry", "associate": "Entry",
    "mid-level": "Mid", "intermediate": "Mid", "manager": "Mid",
}
TYPE_SYNONYMS = {
    "full time": "Full-time", "fulltime": "Full-time", "permanent": "Full-time",
    "part time": "Part-time", "parttime": "Part-time",
    "contractor": "Contract", "temporary": "Contract", "temp": "Contract",
    "self-employed": "Freelance", "intern": "Internship",
}

# "description" is deliberately NOT here. It used to be: the model was told to
# copy the posting back in full, which was ~800 of ~900 output tokens per job -
# the dearest tokens there are - to reproduce text already sitting in
# raw_jobs.payload. Worse, it did not reproduce it faithfully: measured across
# all 788 published rows, 37 (mostly VirtuHire) are the model's paraphrase
# rather than the employer's words, despite the prompt saying "do not shorten".
# build_description() below assembles it from the payload instead: free,
# deterministic, and actually the source text. See CLAUDE.md Rule 6.
REQUIRED_KEYS = [
    "title", "company", "summary", "specialty",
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


# How many DETERMINISTIC failures a row may collect against one version of its
# content before it is parked - still pending, but no longer handed to the
# model. See migrate_db.py for the measurement that made this necessary.
MAX_NORMALISE_ATTEMPTS = 3

# normalise_attempts = -1 marks the prefilter's own park: the row was never
# worth a call, so it has no failure count and must not be reported as one.
PREFILTER_PARK = -1

# A failure that says nothing about the ROW. Free-tier Gemini is metered per
# model per day, so a night that exhausts every bucket would otherwise park
# hundreds of perfectly good rows for ever - a self-inflicted version of the
# 08-22->08-24 deadlock. These never count towards parking.
TRANSIENT_ERROR_PREFIXES = ("LLMUnavailable:", "Request error:")


def is_transient_error(err):
    """True when the call never produced usable output (quota, network)."""
    return (err or "").startswith(TRANSIENT_ERROR_PREFIXES)


def passes_prefilter(payload):
    """§0a: skip rows with no SA reference and no worldwide wording."""
    text = (payload or "").lower()
    if any(t in text for t in SA_TERMS):
        return True
    if any(t in text for t in GLOBAL_TERMS):
        return True
    return False


def build_description(raw_data):
    """Assemble the job description from the payload the scraper already stored.

    This is what the model used to be paid to echo back. The fields are the same
    ones fed to it as DESCRIPTION / REQUIREMENTS, in the same order, so a
    re-normalised row reads as it did before - only now it is the employer's own
    text rather than a model's copy of it.

    Existing rows are NOT rewritten. A row's description is only rebuilt when its
    source posting actually changes and it re-normalises, at which point the new
    text is the current truth anyway.
    """
    parts = [
        (raw_data.get("description") or "").strip(),
        (raw_data.get("requirementsSection")
         or raw_data.get("requirements") or "").strip(),
        (raw_data.get("benefitsSection") or raw_data.get("benefits") or "").strip(),
    ]
    return "\n\n".join(p for p in parts if p and p != "<p></p>")


def call_model(payload_text, allow_paid=False):
    """One normalisation call. Returns (content, meta_dict, error_string).

    Routed through llm_provider so the free tiers (Cerebras, then Gemini) are
    tried in order and a paid provider is unreachable without allow_paid. The
    old body of this function spoke to DeepSeek directly and hard-coded prices
    that were four times out of date.
    """
    try:
        content, meta = llm_provider.complete(
            SYSTEM_PROMPT, payload_text, temperature=0, allow_paid=allow_paid)
        return content, meta, None
    except llm_provider.LLMUnavailable as e:
        return None, None, "LLMUnavailable: %s" % e
    except Exception as e:
        return None, None, "Request error: %s" % e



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


# Typographic variants that mean the same character. A model quoting a posting
# faithfully still renders "&amp;" as "&" and may straighten a curly quote - the
# substring check used to reject those as fabrications and silently cost us the
# job. Normalising BOTH sides does not weaken RULE 2: the quote must still be
# present in the source. It only stops encoding and typography from deciding it.
_PUNCT_FOLD = {
    0x2014: "-", 0x2013: "-", 0x2012: "-", 0x2010: "-", 0x2011: "-",  # dashes
    0x2018: "'", 0x2019: "'", 0x201A: "'", 0x201B: "'",               # single quotes
    0x201C: '"', 0x201D: '"', 0x201E: '"', 0x201F: '"',               # double quotes
    0x00A0: " ", 0x2009: " ", 0x202F: " ", 0x200B: "",                # spaces
    0x2026: "...",
}


def quote_norm(text):
    """Fold a string to the form the verbatim check compares on."""
    text = re.sub(r'<[^>]+>', ' ', text or "")
    text = _html.unescape(text)
    text = text.translate(_PUNCT_FOLD)
    return re.sub(r'\s+', ' ', text.lower()).strip()


# A requirementsSection that is nothing but this line was composed by us, not
# by the employer. scrape_cherryassistant.py writes "Eligible locations: {x}"
# into that field on purpose, so the model reads Cherry Assistant's structured
# eligibility field instead of inferring from the client-timezone copy in the
# body (see that scraper's header - a job whose body says "Americas" is
# eligible in South Africa). Good evidence, but our sentence.
COMPOSED_REQS_RE = re.compile(r'^\s*eligible locations\s*:', re.IGNORECASE)


def body_text(raw_data):
    """Everything a human would call 'the posting', excluding anything we wrote.

    Excludes our own LOCATION: header by never reading it, and excludes a
    requirementsSection we composed. Counting that composed line as body text
    made basis_for() return 'quote' for all 20 published Cherry Assistant
    rows, so their job pages rendered a string nobody wrote inside quotation
    marks - the exact dishonesty backfill_evidence_basis.py exists to end.
    """
    parts = []
    for k in ("description", "requirementsSection", "requirements",
              "benefitsSection", "benefits", "title"):
        v = str(raw_data.get(k) or "")
        if k == "requirementsSection" and COMPOSED_REQS_RE.match(v):
            continue
        parts.append(v)
    return " ".join(parts)


def basis_for(evidence, raw_data):
    """How eligibility was proved: a sentence, or the board's location field.

    build_posting_text() prepends a LOCATION: header we construct ourselves, so
    the verbatim check passes on strings nobody wrote. Both are acceptable
    evidence - only the wording on the page differs - but build_site.py has to
    know which it is holding, and it defaults a NULL to 'quote'. Leaving this
    unset therefore renders a structured location field as a pull-quote, which
    is the exact dishonesty backfill_evidence_basis.py was written to end.
    """
    if not (evidence or "").strip():
        return None
    return "quote" if quote_norm(evidence) in quote_norm(body_text(raw_data))         else "location_field"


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
        if quote_norm(evidence) not in quote_norm(source_text):
            return False, f"Evidence not found in source: \"{evidence[:80]}...\""

    # Casing-only drift ("Part-Time" vs "Part-time") is the model formatting a
    # label, not misreading the posting - canonicalise it in place rather than
    # throwing away an otherwise valid job. Anything that still doesn't match a
    # known value is a real disagreement and is rejected as before.
    for field, allowed, synonyms in (
            ("employment_type", ALLOWED_TYPES, TYPE_SYNONYMS),
            ("seniority", ALLOWED_SENIORITY, SENIORITY_SYNONYMS),
            ("salary_currency", ALLOWED_CURRENCIES, {}),
            ("salary_period", ALLOWED_PERIODS, {})):
        value = parsed.get(field)
        if not value:
            continue
        if value in allowed:
            continue
        raw = str(value).strip().lower()
        canonical = next((a for a in allowed if a.lower() == raw), None)
        if canonical is None:
            canonical = synonyms.get(raw)
        if canonical is None:
            # Unmappable descriptive value: drop the FIELD, keep the JOB.
            # This used to `return False` and discard a publishable role.
            parsed[field] = None
            continue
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


def build_posting_text(raw_data):
    """The exact text the model is shown. Extracted from _normalise_one so
    llm_bakeoff.py can compare providers on identical input - a bake-off that
    builds its own prompt measures the prompt, not the model."""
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

    return f"""TITLE: {title}
DEPARTMENT: {', '.join(dept) if dept else 'Not specified'}
LOCATION: {city}, {country} ({'Remote' if remote else workplace or 'Not specified'})
EMPLOYMENT TYPE: {emp_type or 'Not specified'}
PUBLISHED: {published}

DESCRIPTION:
{desc}

REQUIREMENTS:
{reqs}"""


def _normalise_one(row, db):
    raw_id, source_uid, payload, content_hash, raw_url = row
    # One unreadable payload used to raise straight out of the worker thread,
    # through future.result(), and abort the whole source's pass - 2 pending
    # ALX Africa rows took down that source's entire normalise step on
    # 2026-08-24. Reject the row, keep the source running. An empty payload
    # means the row came from a dump_db restore and the scraper has not yet
    # refilled it; it will be picked up on the next run.
    try:
        raw_data = json.loads(payload) if payload else None
    except ValueError as e:
        raw_data = None
        payload_err = str(e)
    else:
        payload_err = None
    if raw_data is None:
        return {"raw_id": raw_id, "source_uid": source_uid,
                "error": "unreadable payload (%s) - scraper will refill it"
                         % (payload_err or "empty")}

    remote = raw_data.get("remote", None)
    workplace = str(raw_data.get("workplace", "")).lower()
    published = raw_data.get("published") or raw_data.get("publishedOn", "")

    posting_text = build_posting_text(raw_data)

    content, meta, error = call_model(posting_text, allow_paid=ALLOW_PAID)
    if error:
        return {"raw_id": raw_id, "error": error, "source_uid": source_uid}

    try:
        # extract_json, not json.loads: Gemma ignores response_format and
        # prefixes every reply with a <thought> block. The object still has to
        # parse and still has to survive validate() - only the wrapper is
        # forgiven.
        parsed = llm_provider.extract_json(content)
    except (json.JSONDecodeError, ValueError) as e:
        return {"raw_id": raw_id, "error": f"JSON parse error: {e}",
                "source_uid": source_uid, "raw_response": content[:200]}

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
        # Provenance ON the curated row. Without these two, a job inserted after
        # 2026-08-22 has no source: mark_seen() cannot match it, so last_seen_at
        # never advances, so expire_jobs.py retires it at 21 days while it is
        # still live on the board. The backfill fixed history; this fixes future.
        "source": SOURCE_NAME[0],
        "source_uid": source_uid,
        "company_id": cid,
        "slug": slug,
        "title": parsed["title"],
        "description": build_description(raw_data),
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
        "evidence_basis": basis_for(parsed["sa_evidence"], raw_data),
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
        "meta": meta,
        "content_hash": content_hash,
    }
    return {"job": job, "error": None, "raw_id": raw_id, "source_uid": source_uid}


# Every field that makes up what a reader sees on a job page. A stored row
# whose normalised values still match all of these did not change, however
# many times it has been re-processed - and jobs.content_changed_at is only
# stamped when one of them differs.
#
# Trusting the queue instead would not be enough. The pending SELECT filters
# on `normalised_hash IS NULL OR normalised_hash != content_hash`, so in the
# steady state a row only reaches the write path because its payload changed -
# but fix_ray_ai_source_uid.py clears normalised_hash deliberately to make the
# model re-decide, and any payload jitter that moves content_hash without
# changing anything visible would otherwise stamp today's date on a page that
# did not change. That is the exact bug content_changed_at exists to end (a
# sitemap where 1,228 of 1,275 URLs claimed to have changed last night), so
# the check is on the values themselves.
#
# last_seen_at, slug and the hash columns are deliberately absent: liveness,
# identity and bookkeeping are not content. is_published is LAST because the
# comparison substitutes the effective value the UPDATE will really write.
CONTENT_COLS = [
    "title", "description", "summary", "specialty",
    "employment_type", "seniority",
    "salary_min", "salary_max", "salary_currency", "salary_period",
    "salary_note",
    "sa_eligibility", "sa_evidence", "evidence_basis",
    "workplace_type", "apply_url", "posted_at",
    "is_published",
]


CONTENT_SELECT = "SELECT id, %s, retired_reason FROM jobs" % ", ".join(CONTENT_COLS)


def content_stamp_for(existing, job, stamp):
    """The value to write to jobs.content_changed_at, or None to leave it.

    `existing` is one row of CONTENT_SELECT: (id, *CONTENT_COLS, retired_reason).
    Returns `stamp` only when a stored content value differs from the one about
    to be written - so re-processing a row that did not change (a cleared
    normalised_hash, payload jitter that moved content_hash without changing
    anything a reader sees) leaves the date where it is.
    """
    # is_published is forced to 0 for a hand-retired row by the CASE in the
    # UPDATE. Compare the value that will actually be written, or every such
    # row reads as "changed" on every pass, for ever.
    effective_pub = 0 if existing[-1] is not None else job["is_published"]
    new_vals = [job[c] for c in CONTENT_COLS[:-1]] + [effective_pub]
    return stamp if list(existing[1:-1]) != new_vals else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="virtuhire")
    ap.add_argument("--limit", type=int, default=0, help="0 = unlimited")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--raw-ids", default="",
                    help="comma-separated raw_jobs.id to re-read, ignoring every "
                         "other pending row for this source. For targeted repairs: "
                         "a source can have hundreds of legitimately-pending rows "
                         "that a fix has no business spending quota on.")
    ap.add_argument("--no-prefilter-for", default="",
                    help="comma-separated company slugs whose rows bypass the §0a prefilter")
    ap.add_argument("--max-attempts", type=int, default=MAX_NORMALISE_ATTEMPTS,
                    help="park a row after this many DETERMINISTIC failures against "
                         "the same content. Quota and network errors never count.")
    ap.add_argument("--retry-parked", action="store_true",
                    help="ignore parking for this run. Use after changing the prompt, "
                         "the validator or the prefilter - a parked row is not "
                         "reconsidered on its own unless the posting itself changes.")
    ap.add_argument("--allow-paid", action="store_true",
                    help="permit a PAID provider (DeepSeek). Off by default: the free "
                         "tiers are the budget, and a nightly run must never spend money.")
    args = ap.parse_args()

    global ALLOW_PAID
    ALLOW_PAID = args.allow_paid
    SOURCE_NAME[0] = args.source

    usable = llm_provider.available(allow_paid=args.allow_paid)
    if not usable:
        print("FAIL: no usable LLM provider. Add CEREBRAS_API_KEY / GEMINI_API_KEY "
              "to .env, or pass --allow-paid to fall back to DeepSeek.")
        sys.exit(1)
    print("Providers (in order): %s%s" % (
        ", ".join(p["name"] for p in usable),
        "" if args.allow_paid else "   [free tiers only]"))

    db = sqlite3.connect(DB_PATH)

    try:
        db.execute("ALTER TABLE raw_jobs ADD COLUMN normalised_hash TEXT")
        db.commit()
    except sqlite3.OperationalError:
        pass

    # Same insurance for the attempt columns migrate_db.py adds. The pipeline
    # always migrates first, but this file is also run by hand against older
    # databases, and the SELECT below names all three unconditionally.
    for ddl in ("ALTER TABLE raw_jobs ADD COLUMN normalise_attempts INTEGER NOT NULL DEFAULT 0",
                "ALTER TABLE raw_jobs ADD COLUMN normalise_attempt_hash TEXT",
                "ALTER TABLE raw_jobs ADD COLUMN normalise_last_error TEXT"):
        try:
            db.execute(ddl)
            db.commit()
        except sqlite3.OperationalError:
            pass

    # The two trailing columns are for the park filter below and are stripped
    # again before dispatch - _normalise_one() unpacks exactly five.
    #
    # ORDER BY is the half of the fix that costs nothing: without it SQLite
    # answered "WHERE source=?" from the UNIQUE(source, source_uid) index, so
    # rows arrived in source_uid order and `raw_rows[:limit]` took the same
    # front slice every night. Rows that always fail sat in that slice for
    # ever. Fewest attempts first means new work is never starved by them, and
    # id ASC inside a tier makes the queue FIFO instead of UUID-arbitrary.
    raw_rows = db.execute(
        "SELECT id, source_uid, payload, content_hash, url, "
        "       COALESCE(normalise_attempts, 0), normalise_attempt_hash "
        "FROM raw_jobs "
        "WHERE source=? AND (normalised_hash IS NULL OR normalised_hash != content_hash) "
        # PREFILTER_PARK is -1 and would otherwise sort to the FRONT. The park
        # filter below drops those rows either way, but the ORDER BY has to say
        # what it means: the day someone moves --limit into this query, a
        # literal "attempts ASC" would hand the model 450 rows it must not send.
        "ORDER BY CASE WHEN normalise_attempts < 0 THEN 999 "
        "              ELSE COALESCE(normalise_attempts, 0) END ASC, id ASC",
        (args.source,)).fetchall()

    # --raw-ids narrows to an explicit set BEFORE the prefilter, so a targeted
    # repair costs exactly the calls it needs. Reported, never silent: asking
    # for ids that are not pending should say so rather than quietly do less.
    if args.raw_ids:
        wanted = {int(x) for x in args.raw_ids.replace(",", " ").split() if x.strip()}
        before = len(raw_rows)
        raw_rows = [r for r in raw_rows if r[0] in wanted]
        missing = wanted - {r[0] for r in raw_rows}
        print("--raw-ids: %d of %d pending row(s) selected" % (len(raw_rows), before))
        if missing:
            print("  NOT pending (unchanged since last normalise, or wrong source): %s"
                  % ", ".join(str(i) for i in sorted(missing)))

    # Parked rows: already decided against THIS exact content, so sending them
    # again buys nothing and costs a call. They stay pending because nothing
    # about them is settled - they are simply no longer in the queue. Both
    # --raw-ids and --retry-parked bypass this, so a deliberate repair or a
    # reconsidered prefilter is never blocked by a park.
    parked_failed = parked_prefiltered = 0
    if args.retry_parked:
        print("--retry-parked: parking ignored; every pending row is in scope")
    elif not args.raw_ids:
        kept = []
        for r in raw_rows:
            attempts, attempt_hash = r[5], r[6]
            same_content = attempt_hash is not None and attempt_hash == r[3]
            if not same_content:
                kept.append(r)              # never tried, or the posting changed
            elif attempts == PREFILTER_PARK:
                parked_prefiltered += 1
            elif attempts >= args.max_attempts:
                parked_failed += 1
            else:
                kept.append(r)              # tried, failed, still has attempts left
        raw_rows = kept

    # §0a pre-filter for workable_search (see spec). Rows whose payload's
    # company slug is in --no-prefilter-for bypass the filter entirely.
    #
    # The decision is now RECORDED rather than re-derived every night: a
    # prefiltered row is parked with attempts = PREFILTER_PARK against its
    # current content_hash. It never cost a call and never will, but until
    # 08-31 it also never settled, so all 1,166 of them counted towards
    # "raw_jobs pending" for ever and made that number unreadable. Parking
    # them means the pending count can actually reach zero. A posting later
    # edited to mention South Africa changes its content_hash, which retires
    # the park automatically.
    prefiltered = 0
    if args.source == "workable_search":
        bypass_slugs = {s.strip() for s in args.no_prefilter_for.split(",") if s.strip()}
        kept = []
        prefilter_parks = []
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
                prefilter_parks.append((PREFILTER_PARK, r[3],
                                     "prefiltered: no SA/worldwide wording", r[0]))
        raw_rows = kept
        if prefilter_parks and not args.dry_run and not args.retry_parked:
            db.executemany(
                "UPDATE raw_jobs SET normalise_attempts=?, normalise_attempt_hash=?, "
                "normalise_last_error=? WHERE id=?", prefilter_parks)
            db.commit()
        print(f"Prefilter: skipped {prefiltered} rows with no SA/worldwide wording"
              + (f" (bypass: {args.no_prefilter_for})" if bypass_slugs else ""))

    if parked_failed or parked_prefiltered:
        print("Parked (not sent to the model): %d prefiltered, %d failed %d+ times"
              % (parked_prefiltered, parked_failed, args.max_attempts))
        print("  --retry-parked reconsiders them; an edited posting unparks itself")

    # Keyed by raw id, for recording a failure on the right row after the
    # pool drains: the content it failed on, and what it had already collected.
    hash_by_id = {r[0]: r[3] for r in raw_rows}
    attempts_by_id = {r[0]: (r[5], r[6]) for r in raw_rows}
    # Back to the five-column rows _normalise_one() expects.
    raw_rows = [r[:5] for r in raw_rows]

    if args.limit:
        raw_rows = raw_rows[:args.limit]

    print(f"Normalising {len(raw_rows)} jobs (source={args.source}, new/changed) "
          f"{'DRY-RUN' if args.dry_run else ''}...")

    rejected = []
    succeeded = []
    transient_failures = 0      # quota/network - never counted towards parking
    newly_parked = 0            # rows that hit --max-attempts on this run
    failure_updates = []        # (raw_id, error), written in one batch at the end
    created_companies = 0
    looked_up = 0
    collisions = 0
    usage_total = {"prompt_tokens": 0, "completion_tokens": 0,
                   "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 0}
    cost_total = [0.0]          # list so the closure above can mutate it
    served_by = {}
    cost_by_provider = {}   # provider name -> summed cost_usd, for the split below
    truncated = []

    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(normalise_one, row, db): row for row in raw_rows}
        for i, future in enumerate(as_completed(futures)):
            result = future.result()
            if result.get("error"):
                rejected.append(result)
                if len(rejected) <= 5:
                    print(f"  REJECT: [{result['source_uid']}] {result['error'][:100]}")
                # Queue the failure to be recorded ON THE ROW once the pool
                # has drained. Without a record a reject is invisible
                # tomorrow: normalised_hash is stamped only on success, so a
                # row that always fails looks exactly like one nobody has
                # tried, and gets re-sent for ever.
                #
                # Deliberately NOT written here. An UPDATE on this connection
                # inside the as_completed loop opens a write transaction that
                # is held while worker threads are still writing companies on
                # their own connections, and SQLite answers "database is
                # locked" - which takes down the whole source's pass. Caught
                # by the harness on the first run of this change.
                #
                # A transient error is not the row's fault and must never
                # accumulate - see is_transient_error.
                rid = result.get("raw_id")
                if is_transient_error(result["error"]):
                    transient_failures += 1
                elif rid is not None:
                    failure_updates.append((rid, result["error"][:300]))
            else:
                succeeded.append(result)
                m = result["job"].pop("meta", None) or {}
                u = m.get("usage", {}) or {}
                for k in usage_total:
                    usage_total[k] += u.get(k, 0)
                cost_total[0] += m.get("cost_usd", 0.0)
                if m.get("provider"):
                    cost_by_provider[m["provider"]] = (
                        cost_by_provider.get(m["provider"], 0.0) + m.get("cost_usd", 0.0))
                if m.get("provider"):
                    served_by[m["provider"]] = served_by.get(m["provider"], 0) + 1
                if m.get("truncated_chars"):
                    truncated.append((result["source_uid"], m["truncated_chars"]))
                content_hash = result["job"].pop("content_hash", "")
                skills = result["job"].pop("skills", [])
                countries = result["job"].pop("countries", [])

                job = result["job"]
                raw_id = job["raw_job_id"]

                if args.dry_run:
                    continue

                # Clearing the attempt record on success matters for the
                # requeue paths (fix_ray_ai_source_uid.py clears
                # normalised_hash to make the model re-decide): a row that
                # once failed twice must not carry those two attempts into a
                # future life as a fresh row.
                db.execute("UPDATE raw_jobs SET normalised_hash=?, normalise_attempts=0, "
                           "normalise_attempt_hash=NULL, normalise_last_error=NULL "
                           "WHERE id=?", (content_hash, raw_id))

                # (source, source_uid) is the real identity of a posting.
                # raw_job_id is a local autoincrement that changes whenever the
                # database is rebuilt from data/curated.sql - which is exactly
                # how GitHub Actions cold-starts. Matching on it alone would
                # duplicate every job on the first cloud run.
                # The content columns come back with the id so the write
                # below can tell a real change from a re-processed row.
                existing = db.execute(
                    CONTENT_SELECT + " WHERE source=? AND source_uid=?",
                    (job["source"], job["source_uid"])).fetchone() or db.execute(
                    CONTENT_SELECT + " WHERE raw_job_id=?", (job["raw_job_id"],)).fetchone()

                if existing:
                    jid = existing[0]
                    # None leaves the stored date alone (COALESCE below).
                    content_stamp = content_stamp_for(existing, job,
                                                      job["last_seen_at"])
                    db.execute("""UPDATE jobs SET
                        title=?, description=?, summary=?, specialty=?,
                        employment_type=?, seniority=?, salary_min=?, salary_max=?,
                        salary_currency=?, salary_period=?, salary_note=?,
                        sa_eligibility=?, sa_evidence=?, evidence_basis=?,
                        workplace_type=?, apply_url=?,
                        -- The board may stop publishing a date (Somewhere's
                        -- `created_on` vanished 2026-09-16). NULL keeps the
                        -- existing date instead of wiping 600+ posted_at
                        -- values on the re-normalise wave - same pattern as
                        -- content_changed_at below.
                        posted_at=COALESCE(?, posted_at), last_seen_at=?,
                        -- Only moves when one of CONTENT_COLS differs from
                        -- what is stored. NULL leaves the existing date in
                        -- place, which is what makes the sitemap's lastmod a
                        -- real signal instead of a nightly "everything
                        -- changed" that Google learns to ignore.
                        content_changed_at=COALESCE(?, content_changed_at),
                        -- A deliberately retired row must never come back to life.
                        -- This UPDATE used to set is_published straight from the
                        -- freshly-computed value, so a re-scrape republished anything
                        -- retired by hand: the 39 platform listings retired 2026-08-22
                        -- and the 9 AI-training listings retired 2026-08-23 would all
                        -- have returned on the next run. retired_reason is the record
                        -- of a human decision; clear it to undo one.
                        is_published=CASE WHEN retired_reason IS NOT NULL THEN 0 ELSE ? END,
                        source=?, source_uid=?
                        WHERE id=?""", (
                        job["title"], job["description"], job["summary"], job["specialty"],
                        job["employment_type"], job["seniority"], job["salary_min"], job["salary_max"],
                        job["salary_currency"], job["salary_period"], job["salary_note"],
                        job["sa_eligibility"], job["sa_evidence"], job["evidence_basis"],
                        job["workplace_type"], job["apply_url"],
                        job["posted_at"], job["last_seen_at"], content_stamp,
                        job["is_published"],
                        job["source"], job["source_uid"], jid))
                    db.execute("DELETE FROM job_skills WHERE job_id=?", (jid,))
                    db.execute("DELETE FROM job_countries WHERE job_id=?", (jid,))
                else:
                    try:
                        db.execute("""INSERT INTO jobs (
                            raw_job_id, company_id, slug, title, description, summary, specialty,
                            employment_type, seniority, salary_min, salary_max,
                            salary_currency, salary_period, salary_note,
                            sa_eligibility, sa_evidence, evidence_basis,
                            workplace_type, apply_url,
                            posted_at, first_seen_at, last_seen_at, is_published,
                            source, source_uid, content_changed_at
                        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
                            job["raw_job_id"], job["company_id"], job["slug"],
                            job["title"], job["description"], job["summary"], job["specialty"],
                            job["employment_type"], job["seniority"],
                            job["salary_min"], job["salary_max"],
                            job["salary_currency"], job["salary_period"], job["salary_note"],
                            job["sa_eligibility"], job["sa_evidence"], job["evidence_basis"],
                            job["workplace_type"], job["apply_url"],
                            job["posted_at"], job["first_seen_at"], job["last_seen_at"],
                            job["is_published"], job["source"], job["source_uid"],
                            # A new row IS a content change: the page did not
                            # exist before this run.
                            job["first_seen_at"]))
                    except sqlite3.IntegrityError:
                        # slug collision despite retry — unique source_uid full
                        collisions += 1
                        full_slug = legacy_slugify(f"{job['title']}-{job['company_id']}") + f"-{job['raw_job_id']}"
                        db.execute("""INSERT INTO jobs (
                            raw_job_id, company_id, slug, title, description, summary, specialty,
                            employment_type, seniority, salary_min, salary_max,
                            salary_currency, salary_period, salary_note,
                            sa_eligibility, sa_evidence, evidence_basis,
                            workplace_type, apply_url,
                            posted_at, first_seen_at, last_seen_at, is_published,
                            source, source_uid, content_changed_at
                        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
                            job["raw_job_id"], job["company_id"], full_slug,
                            job["title"], job["description"], job["summary"], job["specialty"],
                            job["employment_type"], job["seniority"],
                            job["salary_min"], job["salary_max"],
                            job["salary_currency"], job["salary_period"], job["salary_note"],
                            job["sa_eligibility"], job["sa_evidence"], job["evidence_basis"],
                            job["workplace_type"], job["apply_url"],
                            job["posted_at"], job["first_seen_at"], job["last_seen_at"],
                            job["is_published"], job["source"], job["source_uid"],
                            # A new row IS a content change: the page did not
                            # exist before this run.
                            job["first_seen_at"]))
                    jid = db.execute("SELECT last_insert_rowid()").fetchone()[0]

                for skill in skills:
                    db.execute("INSERT OR IGNORE INTO job_skills (job_id, skill) VALUES (?,?)", (jid, skill))
                for country in countries:
                    db.execute("INSERT OR IGNORE INTO job_countries (job_id, country) VALUES (?,?)", (jid, country))

            if (i + 1) % 20 == 0:
                if not args.dry_run:
                    db.commit()
                print(f"  [{i+1}/{len(raw_rows)}] done, {len(succeeded)} ok, {len(rejected)} rejected")

    # One batch, after every worker is done, so this never contends with
    # a worker's own write. Attempts are counted against the content that
    # failed, so an edited posting starts clean and no scraper needs to
    # know parking exists.
    if failure_updates and not args.dry_run:
        batch = []
        for rid, err in failure_updates:
            chash = hash_by_id.get(rid) or ""
            prev_n, prev_hash = attempts_by_id.get(rid, (0, None))
            n = prev_n + 1 if (prev_hash == chash and prev_n > 0) else 1
            if n >= args.max_attempts:
                newly_parked += 1
            batch.append((n, chash, err, rid))
        db.executemany(
            "UPDATE raw_jobs SET normalise_attempts=?, normalise_attempt_hash=?, "
            "normalise_last_error=? WHERE id=?", batch)

    if not args.dry_run:
        db.commit()

    print(f"\n{'='*60}")
    print(f"NORMALISATION {'DRY-RUN ' if args.dry_run else ''}COMPLETE (source={args.source})")
    print(f"  Attempted: {len(raw_rows)}")
    print(f"  Succeeded: {len(succeeded)}")
    print(f"  Rejected:  {len(rejected)}")
    if transient_failures:
        print(f"    of which transient (quota/network, not counted): {transient_failures}")
    if newly_parked:
        print(f"  Newly parked (failed {args.max_attempts}x on this content): {newly_parked}")
    if prefiltered:
        print(f"  Prefiltered out: {prefiltered}  (newly parked; no call spent)")
    if parked_prefiltered or parked_failed:
        print(f"  Already parked, skipped before dispatch: "
              f"{parked_prefiltered} prefiltered + {parked_failed} failed")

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
    # Cost comes from llm_provider's per-provider price table, summed per call.
    # It used to be computed here from 0.0028/0.14/0.28 - DeepSeek's OLD prices -
    # which understated every figure this pipeline ever printed by about 4x,
    # including the "459 jobs for $0.18" line in CLAUDE.md.
    total_in = (hit + miss) or usage_total.get("prompt_tokens", 0)
    print("\n  Tokens: in=%d (hit=%d miss=%d) out=%d" % (total_in, hit, miss, ct))
    if served_by:
        print("  Served by: %s" % ", ".join(
            "%s x%d" % (k, v) for k, v in sorted(served_by.items(), key=lambda x: -x[1])))
    # A single "Cost:" number cannot be read safely, and this line has now been
    # wrong in BOTH directions. It once priced Cerebras at zero, so a real charge
    # printed as "free" - that is how $0.02 was spent unnoticed. Pricing every
    # provider properly then made the opposite error: a Gemini free-tier run
    # printed "Cost: $0.041885", which is the LIST price of tokens nobody was
    # billed for. Charged and notional are different facts, so they get
    # different lines and the free tiers are named.
    paid_names = {p["name"] for p in llm_provider.PROVIDERS if p.get("paid")}
    charged = sum(v for k, v in cost_by_provider.items() if k in paid_names)
    notional = sum(v for k, v in cost_by_provider.items() if k not in paid_names)
    print("  Cost charged:  $%.6f%s" % (
        charged, "   (nothing billable ran)" if charged == 0 else
                 "   <- REAL MONEY, paid provider"))
    if notional:
        free_used = sorted(k for k in cost_by_provider if k not in paid_names)
        print("  Not charged:   $%.6f at list price, on the free tier of %s"
              % (notional, ", ".join(free_used)))
    if truncated:
        print("  TRUNCATED to fit context: %d row(s)" % len(truncated))
        for uid, n in truncated[:5]:
            print("    %s: dropped %d chars" % (uid, n))

    db.close()


if __name__ == "__main__":
    main()
