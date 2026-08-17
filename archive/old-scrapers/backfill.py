"""
Sprint 1 — Backfill 69 survivor jobs from jobs_data.json into SQLite.
Run: python backfill.py
"""
import json, sqlite3, hashlib, re
from datetime import datetime

JOBS_FILE = r"C:\Users\DELL\OneDrive\Desktop\Microsite\Jobs Board\jobs_data.json"
DB = r"C:\Users\DELL\OneDrive\Desktop\Microsite\Jobs Board\data\jobs.db"

with open(JOBS_FILE, 'r', encoding='utf-8') as f:
    data = json.load(f)

conn = sqlite3.connect(DB)
conn.execute("PRAGMA foreign_keys=ON")

def slugify(s):
    s = s.lower().strip()
    s = re.sub(r'[^a-z0-9]+', '-', s)
    return s.strip('-')[:80]

now = datetime.now().isoformat()

companies_added = 0
jobs_added = 0

for j in data['jobs']:
    # --- Company ---
    company_name = j.get('company', 'Unknown').strip()
    company_slug = slugify(company_name)
    
    existing = conn.execute("SELECT id FROM companies WHERE slug = ?", (company_slug,)).fetchone()
    if not existing:
        # Determine kind
        src = j.get('source', '').lower()
        if any(p in src for p in ['referral', 'micro1', 'mercor', 'afterquery', 'vetto', 'rex', 'sme', 'turing', 'braintrust', 'ethos']):
            kind = 'platform'
        elif any(p in src for p in ['adzuna']):
            kind = 'agency'
        else:
            kind = 'employer'
        
        conn.execute(
            "INSERT INTO companies (slug, name, kind, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (company_slug, company_name, kind, now, now)
        )
        companies_added += 1
    
    company_id = conn.execute("SELECT id FROM companies WHERE slug = ?", (company_slug,)).fetchone()[0]
    
    # --- Raw job ---
    source = j.get('source', 'unknown')
    source_uid = hashlib.md5(j.get('apply_url', '').encode()).hexdigest()[:16]
    payload = json.dumps(j, ensure_ascii=False)
    content_hash = hashlib.md5(payload.encode()).hexdigest()
    
    conn.execute(
        "INSERT OR IGNORE INTO raw_jobs (source, source_uid, content_hash, payload, scraped_at) VALUES (?, ?, ?, ?, ?)",
        (source, source_uid, content_hash, payload, now)
    )
    raw_id = conn.execute("SELECT id FROM raw_jobs WHERE source = ? AND source_uid = ?",
                          (source, source_uid)).fetchone()[0]
    
    # --- Job ---
    title = j.get('title', '')[:200]
    job_slug = slugify(f"{title}-{company_slug}")[:80]
    
    # SA eligibility — default to 'global' (will be refined by LLM normaliser)
    sa_eligibility = 'global'
    sa_evidence = j.get('location', '')
    
    desc = j.get('desc', '') or ''
    apply_url = j.get('apply_url', '')
    posted = j.get('posted', '')
    emp_type = j.get('type', '')
    salary_text = j.get('salary', '')
    
    # Parse salary if possible
    sal_min, sal_max, sal_curr, sal_period = None, None, None, None
    sal_match = re.search(r'R\s*([\d,]+)\s*[-–]\s*R?\s*([\d,]+)', salary_text)
    if sal_match:
        sal_min = float(sal_match.group(1).replace(',', ''))
        sal_max = float(sal_match.group(2).replace(',', ''))
        sal_curr = 'ZAR'
        sal_period = 'mo' if '/mo' in salary_text.lower() or 'month' in salary_text.lower() else 'yr'
    else:
        sal_match = re.search(r'\$([\d,]+)\s*[-–]\s*\$?([\d,]+)', salary_text)
        if sal_match:
            sal_min = float(sal_match.group(1).replace(',', ''))
            sal_max = float(sal_match.group(2).replace(',', ''))
            sal_curr = 'USD'
            sal_period = 'hr' if '/hr' in salary_text.lower() or '/h' in salary_text.lower() else 'yr'
    
    posted_at = posted if re.match(r'^\d{4}-\d{2}-\d{2}', posted) else None
    
    conn.execute("""
        INSERT OR IGNORE INTO jobs 
        (raw_job_id, company_id, slug, title, description, summary,
         employment_type, salary_min, salary_max, salary_currency, salary_period,
         salary_note, sa_eligibility, sa_evidence, apply_url,
         posted_at, first_seen_at, last_seen_at, is_published)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
    """, (
        raw_id, company_id, job_slug, title, desc[:500], desc[:200],
        emp_type, sal_min, sal_max, sal_curr, sal_period,
        salary_text, sa_eligibility, sa_evidence, apply_url,
        posted_at, now, now
    ))
    jobs_added += 1

conn.commit()

print(f"Companies: {companies_added} new (total: {conn.execute('SELECT count(*) FROM companies').fetchone()[0]})")
print(f"Jobs backfilled: {jobs_added}")
print(f"Published: {conn.execute('SELECT count(*) FROM jobs WHERE is_published=1').fetchone()[0]}")

# Summary
for row in conn.execute("SELECT sa_eligibility, count(*) FROM jobs GROUP BY sa_eligibility").fetchall():
    print(f"  sa_eligibility={row[0]}: {row[1]}")

conn.close()
