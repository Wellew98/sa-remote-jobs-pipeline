"""
Quick-pump: take raw_jobs not yet in the jobs table and create basic job entries.
No LLM needed — uses the scraped payload directly.
"""
import json, sqlite3, hashlib, re
from datetime import datetime

DB = r"C:\Users\DELL\OneDrive\Desktop\Microsite\Jobs Board\data\jobs.db"

conn = sqlite3.connect(DB)
conn.execute("PRAGMA foreign_keys=ON")

# Get raw_jobs that don't have a matching jobs entry
rows = conn.execute("""
    SELECT r.id, r.source, r.source_uid, r.payload 
    FROM raw_jobs r 
    LEFT JOIN jobs j ON j.raw_job_id = r.id 
    WHERE j.id IS NULL
""").fetchall()

print(f"Unprocessed raw_jobs: {len(rows)}")

added = 0
for raw_id, source, source_uid, payload_str in rows:
    try:
        p = json.loads(payload_str)
    except:
        continue
    
    title = p.get('title', 'Unknown')[:200]
    company = p.get('company', 'Unknown')
    company_slug = re.sub(r'[^a-z0-9]+', '-', company.lower().strip()).strip('-')[:80]
    desc = p.get('desc', '')[:500]
    apply_url = p.get('apply_url', '')
    loc = p.get('location', '')
    sa_acc = p.get('sa_accessible', False)
    
    # Determine sa_eligibility from location
    loc_lower = loc.lower()
    if 'south africa' in loc_lower or 'cape town' in loc_lower or 'johannesburg' in loc_lower:
        sa_elig = 'explicit'
        sa_ev = loc
    elif 'africa' in loc_lower or 'remote' in loc_lower:
        sa_elig = 'global'
        sa_ev = loc
    else:
        sa_elig = 'global'
        sa_ev = loc
    
    # Company — insert or get
    existing = conn.execute("SELECT id FROM companies WHERE slug = ?", (company_slug,)).fetchone()
    if not existing:
        conn.execute(
            "INSERT INTO companies (slug, name, kind, created_at, updated_at) VALUES (?, ?, 'employer', datetime('now'), datetime('now'))",
            (company_slug, company)
        )
        company_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    else:
        company_id = existing[0]
    
    # Job slug — include hash for uniqueness
    title_slug = re.sub(r'[^a-z0-9]+', '-', title.lower().strip())[:40]
    src_slug = re.sub(r'[^a-z0-9]+', '-', source.lower().strip())[:15]
    uid_short = source_uid[:6]
    job_slug = f"{title_slug}-{src_slug}-{uid_short}"[:80]
    
    now = datetime.now().isoformat()
    
    # Upsert
    existing_job = conn.execute("SELECT id FROM jobs WHERE raw_job_id = ?", (raw_id,)).fetchone()
    if not existing_job:
        conn.execute("""
            INSERT INTO jobs (raw_job_id, company_id, slug, title, description, 
                summary, employment_type, sa_eligibility, sa_evidence, apply_url,
                posted_at, first_seen_at, last_seen_at, is_published)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """, (
            raw_id, company_id, job_slug, title, desc, desc[:200],
            p.get('type', 'Full-time'), sa_elig, sa_ev, apply_url,
            p.get('date_posted', now)[:10], now, now
        ))
        added += 1

conn.commit()

print(f"Added {added} new jobs")
print(f"Total jobs: {conn.execute('SELECT count(*) FROM jobs').fetchone()[0]}")
print(f"Published: {conn.execute('SELECT count(*) FROM jobs WHERE is_published=1').fetchone()[0]}")
print(f"By sa_eligibility:")
for row in conn.execute("SELECT sa_eligibility, count(*) FROM jobs GROUP BY sa_eligibility").fetchall():
    print(f"  {row[0]}: {row[1]}")
conn.close()
