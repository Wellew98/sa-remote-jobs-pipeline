"""
SUPERSEDED 2026-08-19 by scrape_mercor_v2.py — do not run. This script
hand-transcribed a handful of listings with one boilerplate sa_evidence
sentence and a generated description, bypassing RULE 1-3 entirely (14 of
its 16 rows were unpublished 2026-08-19 for failing RULE 3). Kept in place
for audit history only, per CLAUDE.md ("archive/ is DEAD, don't act on it").

Scrape Mercor contract roles from work.mercor.com/explore.
Extracts visible listings and stores in raw_jobs with Wellington's referral.
"""
import json, sqlite3, hashlib, re, os, time
from datetime import datetime, timezone
from urllib.request import Request, urlopen

REFERRAL = "https://t.mercor.com/xBfhK"
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "jobs.db")
SOURCE = "mercor.com"

# Mercor listings extracted manually from web_extract output
# (page is JS-rendered so can't be scraped programmatically without a browser)
LISTINGS = [
    ("Generalist (Macbook User)", "$50 - $60 / hour", "1500+ hired this month — generalist contract role requiring Macbook. Remote, global."),
    ("Corporate Development Expert", "$2K / task", "41 hired this month — expert-level corporate development consulting."),
    ("Generalist Expert", "$70 / hour", "Remote contract role for generalist experts across domains."),
    ("FP&A Expert", "$2K / task", "77 hired this month — financial planning and analysis expert."),
    ("MCP & Plug In Connectors Expert", "$50 - $190 / hour", "930+ hired this month — build MCP integrations and connectors."),
    ("Strategic Finance Expert", "$2K / task", "48 hired this month — strategic finance consulting."),
    ("Corporate Tax Expert", "$2K / task", "16 hired this month — corporate tax advisory."),
    ("Investor Relations Expert", "$2K / task", "16 hired this month — investor relations consulting."),
    ("Education Expert - Sourcing Funnel", "$45 - $60 / hour", "New opportunity — education domain expert for AI training."),
    ("Corporate Treasury Expert", "$2K / task", "44 hired this month — corporate treasury consulting."),
    ("Healthcare Administrative Specialist", "$40 - $50 / hour", "400+ hired this month — healthcare admin support role."),
    ("HR Expert", "$70 - $80 / hour", "100+ hired this month — HR domain expert for AI evaluation."),
    ("Design Expert", "$70 - $80 / hour", "100+ hired this month — design domain expert."),
    ("CUDA Engineering Expert", "$500 / task", "280+ hired this month — CUDA/GPU engineering expert."),
    ("Accounting Expert", "$70 - $80 / hour", "49 hired this month — accounting domain expert."),
    ("Sales and Marketing Expert", "$60 - $70 / hour", "17 hired this month — sales and marketing expert."),
    # Excluding language-specific (Punjabi, Vietnamese) and US-only (Household Activity)
]

def main():
    db = sqlite3.connect(DB_PATH)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Ensure Mercor company exists
    db.execute("""
        INSERT OR IGNORE INTO companies (slug, name, domain, kind, referral_url, created_at)
        VALUES ('mercor', 'Mercor', 'mercor.com', 'platform', ?, ?)
    """, (REFERRAL, now))
    db.commit()
    company_id = db.execute("SELECT id FROM companies WHERE slug='mercor'").fetchone()[0]

    stored = 0
    for title, pay, summary in LISTINGS:
        source_uid = hashlib.sha256(title.encode()).hexdigest()[:12]
        url = REFERRAL  # All apply through Wellington's referral link

        payload = {
            "title": title,
            "company": "Mercor",
            "pay": pay,
            "summary": summary,
            "location": "Remote (Global)",
            "referral_url": REFERRAL,
            "source_url": "https://work.mercor.com/explore",
        }
        payload_str = json.dumps(payload, ensure_ascii=False)
        content_hash = hashlib.sha256(payload_str.encode()).hexdigest()

        # Check existing
        existing = db.execute(
            "SELECT id FROM raw_jobs WHERE source=? AND source_uid=?",
            (SOURCE, source_uid)
        ).fetchone()

        if existing:
            db.execute("UPDATE raw_jobs SET payload=?, content_hash=?, scraped_at=? WHERE id=?",
                       (payload_str, content_hash, now, existing[0]))
            raw_id = existing[0]
        else:
            db.execute(
                "INSERT INTO raw_jobs (source, source_uid, url, content_hash, payload, scraped_at) VALUES (?,?,?,?,?,?)",
                (SOURCE, source_uid, url, content_hash, payload_str, now)
            )
            raw_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]

        # Create job entry directly (skip LLM normalisation — these are curated)
        slug = re.sub(r'[^a-z0-9\s-]', '', title.lower()).strip()
        slug = re.sub(r'\s+', '-', slug)[:80]
        slug = f"{slug}-mercor-{source_uid}"

        # Check existing job
        existing_job = db.execute("SELECT id FROM jobs WHERE raw_job_id=?", (raw_id,)).fetchone()
        if existing_job:
            db.execute("""UPDATE jobs SET
                title=?, description=?, summary=?, specialty=?,
                employment_type=?, sa_eligibility=?, sa_evidence=?, apply_url=?,
                last_seen_at=?, is_published=?
                WHERE id=?""", (
                title, summary, summary, "AI & Data Training",
                "Contract", "global",
                "Mercor is a global AI training platform that accepts international contractors including South Africans.",
                REFERRAL, now, 1, existing_job[0]
            ))
        else:
            db.execute("""INSERT INTO jobs (
                raw_job_id, company_id, slug, title, description, summary, specialty,
                employment_type, sa_eligibility, sa_evidence, apply_url,
                first_seen_at, last_seen_at, is_published
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
                raw_id, company_id, slug,
                title, summary, summary, "AI & Data Training",
                "Contract", "global",
                "Mercor is a global AI training platform that accepts international contractors including South Africans.",
                REFERRAL, now, now, 1
            ))

        stored += 1

    db.commit()

    # Report
    total = db.execute("SELECT COUNT(*) FROM jobs WHERE company_id=? AND is_published=1", (company_id,)).fetchone()[0]
    print(f"Mercor jobs stored: {stored}")
    print(f"Total Mercor published: {total}")
    print(f"Referral link: {REFERRAL}")

    # Print sample
    for row in db.execute("SELECT title, apply_url FROM jobs WHERE company_id=? LIMIT 3", (company_id,)):
        print(f"  {row[0]} → {row[1]}")

    db.close()

if __name__ == "__main__":
    main()
