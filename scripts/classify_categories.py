"""
Classify all published jobs into 8 fixed category buckets via DeepSeek.
One pass, thinking disabled, JSON output. Cost: under $0.02.
"""
import json, sqlite3, os, re, time
from urllib.request import Request, urlopen

API_KEY = os.environ.get("DEEPSEEK_API_KEY")
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "jobs.db")

CATEGORIES = [
    "ai-data-training",
    "admin-virtual-assistance",
    "customer-support",
    "sales-business-development",
    "marketing-content",
    "finance-accounting",
    "software-it",
    "design-creative",
]

SYSTEM = """You classify remote job postings into exactly one category. Return ONLY valid JSON with a single key "category".

You are looking at remote work a South African person can do for a foreign company, earning foreign currency.

CATEGORIES (choose exactly one):
- ai-data-training: AI training, data annotation, model evaluation, RLHF, prompt engineering, AI safety testing, data labeling
- admin-virtual-assistance: Virtual assistant, executive assistant, admin, data entry, operations support, project coordination, recruitment
- customer-support: Customer service, support agent, call center, client success, help desk, community management
- sales-business-development: Sales, business development, account executive, lead generation, SDR/BDR, partnerships, deal origination
- marketing-content: Marketing, content writing, SEO, social media, PPC/ads, copywriting, growth marketing, email marketing
- finance-accounting: Accounting, bookkeeping, finance, FP&A, audit, tax, payroll, corporate finance, treasury
- software-it: Software engineering, development, DevOps, IT, QA, data engineering, cybersecurity, cloud, API, database
- design-creative: Graphic design, UI/UX, video editing, creative direction, brand design, motion graphics, artworking

RULES:
1. Pick the SINGLE best fit. If a job straddles two, pick the one its core function aligns with.
2. If none clearly fits, return {"category": null} — never invent a category.
3. Return ONLY the JSON object, no markdown, no commentary."""

def call_deepseek(text):
    payload = {
        "model": "deepseek-v4-flash",
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": text},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0,
        "stream": False,
        "thinking": {"type": "disabled"},
    }
    req = Request(
        "https://api.deepseek.com/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return json.loads(data["choices"][0]["message"]["content"])

def classify_job(job_row):
    jid, title, desc, specialty, company = job_row
    text = f"TITLE: {title}\nSPECIALTY: {specialty or 'Not specified'}\nCOMPANY: {company}\nDESCRIPTION: {desc[:800]}"
    try:
        result = call_deepseek(text)
        cat = result.get("category")
        if cat and cat in CATEGORIES:
            return (jid, cat)
        return (jid, None)
    except Exception as e:
        print(f"  Error #{jid}: {e}")
        return (jid, "ERROR")

def main():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row

    jobs = db.execute("""
        SELECT j.id, j.title, j.description, j.specialty, c.name as company_name
        FROM jobs j JOIN companies c ON j.company_id = c.id
        WHERE j.is_published = 1 AND (j.category IS NULL OR j.category = '')
    """).fetchall()

    print(f"Classifying {len(jobs)} jobs...")

    from concurrent.futures import ThreadPoolExecutor, as_completed
    results = {}
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(classify_job, (j["id"], j["title"], j["description"], j["specialty"], j["company_name"])): j for j in jobs}
        for i, future in enumerate(as_completed(futures)):
            jid, cat = future.result()
            if cat != "ERROR":
                results[jid] = cat
            if (i + 1) % 20 == 0:
                print(f"  [{i+1}/{len(jobs)}]")

    # Update DB
    for jid, cat in results.items():
        db.execute("UPDATE jobs SET category=? WHERE id=?", (cat, jid))
    db.commit()

    # Report
    dist = {}
    null_count = 0
    for jid, cat in results.items():
        if cat:
            dist[cat] = dist.get(cat, 0) + 1
        else:
            null_count += 1

    # Also handle errors
    errors = [j for j in jobs if j["id"] not in results]
    print(f"\n--- CLASSIFICATION DONE ---")
    print(f"Classified: {len(results)}")
    print(f"Errors: {len(errors)}")
    print(f"NULL (no fit): {null_count}")
    print(f"Distribution:")
    for slug in CATEGORIES:
        label = slug.replace("-", " ").title()
        print(f"  {label:30s} {dist.get(slug, 0)}")

    # Acceptance
    null_in_db = db.execute("SELECT COUNT(*) FROM jobs WHERE is_published=1 AND category IS NULL").fetchone()[0]
    bad = db.execute("SELECT COUNT(*) FROM jobs WHERE is_published=1 AND category NOT IN ({})".format(','.join(['?' for _ in CATEGORIES])), CATEGORIES).fetchone()[0]
    print(f"\nNULL in DB: {null_in_db} (target <10)")
    print(f"Invalid categories: {bad} (target 0)")

    db.close()

if __name__ == "__main__":
    main()
