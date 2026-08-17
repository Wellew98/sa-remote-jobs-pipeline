"""
Sprint 1 — LLM Normaliser
Takes a raw job posting and extracts structured data.
Uses the 4-state SA eligibility system.

The normaliser is called at scrape time (one LLM call per new/changed job).
Content-hash check prevents re-normalising unchanged jobs.
"""
import json, sqlite3, hashlib, re, os
from datetime import datetime

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "jobs.db")

# The LLM call — plug in your provider here
def call_llm(prompt, job_json):
    """Call an LLM to extract structured data from a job posting."""
    full_prompt = prompt + "\n\nJOB POSTING:\n" + job_json[:4000]
    
    # For now, use web_extract-like approach. In production, this would use
    # Claude/GPT API directly. The hermes_tools approach:
    try:
        from hermes_tools import terminal
        import tempfile
        # Write prompt to temp file, read back
        # This is a placeholder — in real use, call the API
        pass
    except ImportError:
        pass
    
    # Placeholder — actual implementation depends on available LLM API
    # This is the prompt and response format specification
    return None

NORMALISE_PROMPT = """You are a job posting normaliser. Extract structured data from this job posting.
Return ONLY valid JSON. No explanation, no markdown.

{
  "title": "cleaned job title (max 100 chars)",
  "company": "company name",
  "description": "full cleaned description",
  "summary": "1-2 sentence summary for job cards",
  "employment_type": "Full-time|Part-time|Contract|Freelance|Internship",
  "seniority": "Entry|Mid|Senior|Lead|Executive|null",
  "location": "stated location",
  "salary_min": number or null,
  "salary_max": number or null,
  "salary_currency": "USD|ZAR|EUR|null",
  "salary_period": "hr|mo|yr|null",
  "salary_note": "any salary context or null",
  "skills": ["skill1", "skill2", ...],
  "countries": ["country1", ...] or [],
  "specialty_slug": one of: executive-assistant, administration, project-management, customer-support, ai-data-training, transcription-audio, bilingual-llm-translation, ai-engineering, marketing-growth, sales-business-development, content-writing, finance-accounting, software-engineering, data-engineering, design-creative,
  "sa_eligibility": "explicit|global|unknown|excluded",
  "sa_evidence": "quote from the text that justifies the eligibility call, or empty string"
}

SA ELIGIBILITY RULES — READ CAREFULLY:
- "explicit": text names South Africa or Africa in eligible locations
- "global": text says worldwide/global remote with NO country restriction found
- "unknown": cannot determine from the text — DEFAULT TO THIS
- "excluded": text restricts to regions that exclude SA (US-only, EU-only, etc.)
- Default to "unknown", never "global". Absence of a restriction is NOT evidence of eligibility.
- Title text counts. "100% Remote EU" in the title forces "excluded".
- REQUIRE EVIDENCE. The "sa_evidence" field MUST contain the quoted span from the source text.
- No quote, no publication. If you cannot find evidence, return "unknown"."""

def normalise_job(raw_job_id, conn, llm_caller=None):
    """Normalise one raw job. llm_caller(prompt, payload) -> dict."""
    if llm_caller is None:
        print(f"  [skip] raw_job {raw_job_id}: no LLM caller provided")
        return None
    
    row = conn.execute("SELECT id, source, source_uid, content_hash, payload FROM raw_jobs WHERE id = ?", 
                       (raw_job_id,)).fetchone()
    if not row:
        return None
    
    raw_id, source, source_uid, content_hash, payload = row
    
    # Check if already normalised and unchanged
    existing = conn.execute(
        "SELECT id, content_hash FROM jobs j JOIN raw_jobs r ON j.raw_job_id = r.id WHERE r.id = ?",
        (raw_id,)).fetchone()
    if existing and existing[1] == content_hash:
        return None  # Unchanged, skip
    
    try:
        result = llm_caller(NORMALISE_PROMPT, payload)
        if not result:
            return None
        
        # Validate required fields
        sa_elig = result.get('sa_eligibility', 'unknown')
        sa_ev = result.get('sa_evidence', '')
        
        if sa_elig not in ('explicit', 'global', 'unknown', 'excluded'):
            print(f"  [reject] raw_job {raw_id}: invalid sa_eligibility '{sa_elig}'")
            return None
        
        if sa_elig in ('explicit', 'global') and not sa_ev:
            print(f"  [reject] raw_job {raw_id}: {sa_elig} but no sa_evidence")
            return None
        
        if sa_elig in ('unknown', 'excluded'):
            # Don't publish these
            result['is_published'] = 0
        else:
            result['is_published'] = 1
        
        result['raw_job_id'] = raw_id
        result['content_hash'] = content_hash
        return result
        
    except Exception as e:
        print(f"  [error] raw_job {raw_id}: {e}")
        return None

def update_job(normalised, conn):
    """Upsert a normalised job into the jobs table."""
    now = datetime.now().isoformat()
    
    # Look up company
    company_slug = re.sub(r'[^a-z0-9]+', '-', normalised.get('company', 'unknown').lower().strip()).strip('-')[:80]
    company = conn.execute("SELECT id FROM companies WHERE slug = ?", (company_slug,)).fetchone()
    if not company:
        conn.execute(
            "INSERT INTO companies (slug, name, kind, created_at, updated_at) VALUES (?, ?, 'employer', ?, ?)",
            (company_slug, normalised.get('company', 'Unknown'), now, now)
        )
        company_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    else:
        company_id = company[0]
    
    # Look up specialty
    spec_slug = normalised.get('specialty_slug', '')
    spec = conn.execute("SELECT id FROM specialties WHERE slug = ?", (spec_slug,)).fetchone()
    specialty_id = spec[0] if spec else None
    
    # Job slug
    title_slug = re.sub(r'[^a-z0-9]+', '-', normalised.get('title', 'job').lower().strip())[:60]
    job_slug = f"{title_slug}-{company_slug}"[:80]
    
    # Upsert jobs
    existing = conn.execute(
        "SELECT id FROM jobs WHERE raw_job_id = ?", 
        (normalised['raw_job_id'],)).fetchone()
    
    fields = {
        'company_id': company_id,
        'slug': job_slug,
        'title': normalised.get('title', '')[:200],
        'description': normalised.get('description', '')[:2000],
        'summary': normalised.get('summary', '')[:300],
        'specialty_id': specialty_id,
        'employment_type': normalised.get('employment_type', ''),
        'seniority': normalised.get('seniority', ''),
        'salary_min': normalised.get('salary_min'),
        'salary_max': normalised.get('salary_max'),
        'salary_currency': normalised.get('salary_currency'),
        'salary_period': normalised.get('salary_period'),
        'salary_note': normalised.get('salary_note', ''),
        'sa_eligibility': normalised.get('sa_eligibility', 'unknown'),
        'sa_evidence': normalised.get('sa_evidence', ''),
        'apply_url': normalised.get('apply_url', ''),
        'posted_at': normalised.get('posted_at'),
        'is_published': normalised.get('is_published', 0),
    }
    
    if existing:
        fields['last_seen_at'] = now
        set_clause = ', '.join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [existing[0]]
        conn.execute(f"UPDATE jobs SET {set_clause} WHERE id = ?", values)
        job_id = existing[0]
    else:
        fields['first_seen_at'] = now
        fields['last_seen_at'] = now
        fields['raw_job_id'] = normalised['raw_job_id']
        cols = ', '.join(fields.keys())
        placeholders = ', '.join('?' * len(fields))
        conn.execute(f"INSERT INTO jobs ({cols}) VALUES ({placeholders})", list(fields.values()))
        job_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    
    # Skills
    conn.execute("DELETE FROM job_skills WHERE job_id = ?", (job_id,))
    for skill in normalised.get('skills', [])[:15]:
        conn.execute("INSERT OR IGNORE INTO job_skills (job_id, skill) VALUES (?, ?)", (job_id, skill))
    
    # Countries
    conn.execute("DELETE FROM job_countries WHERE job_id = ?", (job_id,))
    for country in normalised.get('countries', [])[:30]:
        conn.execute("INSERT OR IGNORE INTO job_countries (job_id, country) VALUES (?, ?)", (job_id, country))
    
    conn.commit()
    return job_id

print("normaliser module loaded.")
print(f"NORMALISE_PROMPT length: {len(NORMALISE_PROMPT)} chars")
print("Functions: normalise_job(), update_job()")
