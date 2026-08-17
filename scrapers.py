"""
Sprint 2 — Unified Scraper Framework
All scrapers write to raw_jobs table. One shared interface.

Each scraper is a function: scrape_<platform>(content: str) -> list[dict]
Where content is the raw page text (from web_extract or similar).
Each dict must have: title, company, location, type, salary, desc, apply_url, source
"""
import json, sqlite3, hashlib, re, os
from datetime import datetime

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "jobs.db")

# ── Referral codes (Wellington's) ──
REFERRALS = {
    "micro1": "8031ecbc-88f9-442b-afd5-c6c0bbd2154b",
    "mercor": "238bY",                        # https://t.mercor.com/238bY — DEAD 404, needs regeneration
    "ethos": "lv98d223gpfx",                  # https://agent.askethos.com/refer/lv98d223gpfx
    "vetto": "gSONIOFh",                      # https://work.vetto.ai/opportunities?referral=gSONIOFh
    "afterquery": "JODYcTrywkdToxJjwkfh757cQP82",  # https://experts.afterquery.com/apply?ref=...
    "sme": "55d78f67c2c9",                    # https://sme.careers/apply?referral=55d78f67c2c9
    "turing": "",                              # https://work.turing.com (no code in URL)
    "braintrust": "welly7",                   # https://app.usebraintrust.com/r/welly7/
    "remoexperts": "NjljM2U0ZDFiZGU3YWY3ODI3MmY3OWNi",  # https://portal.rex.zone/login?inviteCode=...
}

# Platform job page URLs (public, no login required)
PLATFORM_URLS = {
    "micro1": "https://www.micro1.ai/experts/opportunities",
    "mercor": "https://mercor.com/jobs",       # Verify if still public
    "ethos": "https://agent.askethos.com/",
    "vetto": "https://work.vetto.ai/opportunities",
    "afterquery": "https://experts.afterquery.com/apply",
    "sme": "https://sme.careers/apply",
    "turing": "https://www.turing.com/jobs",
    "braintrust": "https://www.usebraintrust.com/jobs",
    "remoexperts": "https://portal.rex.zone/",
}

# ── Shared: write a raw job to the database ──
def write_raw_job(source, source_uid, payload_dict):
    """Write one scraped job into raw_jobs. Returns raw_job_id or None if duplicate."""
    conn = sqlite3.connect(DB)
    payload = json.dumps(payload_dict, ensure_ascii=False)
    content_hash = hashlib.md5(payload.encode()).hexdigest()
    now = datetime.now().isoformat()
    
    try:
        conn.execute(
            "INSERT OR IGNORE INTO raw_jobs (source, source_uid, content_hash, payload, scraped_at) VALUES (?, ?, ?, ?, ?)",
            (source, source_uid, content_hash, payload, now)
        )
        conn.commit()
        row = conn.execute(
            "SELECT id FROM raw_jobs WHERE source = ? AND source_uid = ?",
            (source, source_uid)
        ).fetchone()
        conn.close()
        return row[0] if row else None
    except Exception as e:
        conn.close()
        print(f"  [err] write_raw_job: {e}")
        return None

def count_raw_jobs(source=None):
    """Count raw jobs, optionally filtered by source."""
    conn = sqlite3.connect(DB)
    if source:
        n = conn.execute("SELECT count(*) FROM raw_jobs WHERE source = ?", (source,)).fetchone()[0]
    else:
        n = conn.execute("SELECT count(*) FROM raw_jobs").fetchone()[0]
    conn.close()
    return n

# ═══════════════════════════════════════════
# MICRO1 SCRAPER (port of existing working code)
# ═══════════════════════════════════════════

SKIP_LANGS = ['portuguese','dutch','mandarin','italian','german','arabic','czech',
    'danish','finnish','french','hindi','hungarian','indonesian','japanese','korean',
    'norwegian','polish','russian','spanish','swedish','thai','turkish','ukrainian',
    'vietnamese','telugu','tamil','cantonese','scottish','irish','lithuanian',
    'tagalog','hebrew','greek','romanian','bulgarian','croatian','serbian']

def scrape_micro1(content):
    """Parse Micro1 opportunities page markdown. Returns list of job dicts."""
    pattern = r'\[([A-Z][a-z]{2} \d{1,2}, \d{4}).*?\*\*(.+?)\*\*.*?Pay:?\s*(.+?)\]\(https://jobs\.micro1\.ai/post/([a-f0-9-]+)'
    matches = re.findall(pattern, content, re.DOTALL)
    
    jobs = []
    for date, title, pay, uuid in matches:
        title = title.strip()
        if any(lang in title.lower() for lang in SKIP_LANGS):
            continue
        code = REFERRALS.get("micro1", "")
        jobs.append({
            "title": title[:100],
            "company": "Micro1",
            "location": "Remote (Global)",
            "type": "Contract",
            "salary": pay.strip(),
            "category": "AI & Data Training",
            "desc": f"Micro1 AI training role. {pay.strip()}.",
            "apply_url": f"https://jobs.micro1.ai/post/{uuid}?referralCode={code}" if code else f"https://jobs.micro1.ai/post/{uuid}",
            "source": "micro1.ai",
            "date_posted": date,
            "sa_accessible": True,
        })
    return jobs

# ═══════════════════════════════════════════
# GREENHOUSE ATS SCRAPER (public API, no auth)
# ═══════════════════════════════════════════

def scrape_greenhouse(content, board_name):
    """Parse Greenhouse JSON API response. content is raw JSON text."""
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        # Try to extract JSON from markdown-wrapped response
        m = re.search(r'\{.*"meta".*\}', content, re.DOTALL)
        if not m:
            return []
        data = json.loads(m.group(0))
    
    jobs = []
    for job in data.get("jobs", []):
        loc = job.get("location", {}).get("name", "")
        title = job.get("title", "")
        jobs.append({
            "title": title[:200],
            "company": job.get("company_name", board_name),
            "location": loc,
            "type": "Full-time",
            "salary": "Not disclosed",
            "category": "IT & Development",
            "desc": f"{job.get('company_name', board_name)} role based in {loc}.",
            "apply_url": job.get("absolute_url", ""),
            "source": f"greenhouse.io/{board_name}",
            "date_posted": datetime.now().strftime("%Y-%m-%d"),
            "sa_accessible": "south africa" in loc.lower(),
        })
    return jobs

# ═══════════════════════════════════════════
# LEVER ATS SCRAPER (public API, no auth)
# ═══════════════════════════════════════════

def scrape_lever(content, company_name):
    """Parse Lever JSON API response. content is raw JSON text."""
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        m = re.search(r'\[.*\]', content, re.DOTALL)
        if not m:
            return []
        data = json.loads(m.group(0))
    
    jobs = []
    for posting in (data if isinstance(data, list) else [data]):
        cats = posting.get("categories", {})
        loc = cats.get("location", "") if isinstance(cats, dict) else ""
        title = posting.get("text", "")
        jobs.append({
            "title": title[:200],
            "company": company_name,
            "location": loc,
            "type": cats.get("commitment", "Full-time") if isinstance(cats, dict) else "Full-time",
            "salary": "Not disclosed",
            "category": "IT & Development",
            "desc": posting.get("descriptionPlain", f"{company_name} role. {title}.")[:500],
            "apply_url": posting.get("hostedUrl", posting.get("applyUrl", "")),
            "source": f"lever.co/{company_name}",
            "date_posted": posting.get("createdAt", "")[:10],
            "sa_accessible": "south africa" in str(cats).lower() or "global" in str(cats).lower(),
        })
    return jobs

# ═══════════════════════════════════════════
# BATCH IMPORT: Scrape and write to raw_jobs
# ═══════════════════════════════════════════

def import_from_scraper(scraper_fn, content, source_name, extra_arg=None):
    """Run a scraper and write all its jobs to raw_jobs."""
    if extra_arg:
        jobs = scraper_fn(content, extra_arg)
    else:
        jobs = scraper_fn(content)
    
    added = 0
    skipped = 0
    for j in jobs:
        uid = hashlib.md5((j["title"] + j.get("apply_url", "")).encode()).hexdigest()[:16]
        result = write_raw_job(source_name, uid, j)
        if result:
            added += 1
        else:
            skipped += 1
    
    return added, skipped

# ── CLI ──
if __name__ == "__main__":
    print(f"Database: {DB}")
    print(f"Raw jobs: {count_raw_jobs()}")
    print("Scrapers available: scrape_micro1, scrape_greenhouse, scrape_lever")
    print("Use import_from_scraper() to run a scraper and write to DB.")
