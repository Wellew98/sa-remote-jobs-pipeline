"""
Classify all published jobs into 8 fixed category buckets.

2026-08-22: routed through llm_provider like the normaliser. It used to call
DeepSeek directly with its own hard-coded endpoint, so after the move to free
inference this file would have quietly kept spending DeepSeek credit on every
nightly run - the one place still holding the old wiring.
"""
import json, sqlite3, os, re, time

import llm_provider

llm_provider.load_env()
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

def call_model(text):
    """Free providers only. A category is a nice-to-have; it is never worth
    reaching for paid credit to fill one in."""
    content, _meta = llm_provider.complete(SYSTEM, text, temperature=0,
                                          allow_paid=False, timeout=60)
    return llm_provider.extract_json(content)

def classify_job(job_row):
    jid, title, desc, specialty, company = job_row
    text = f"TITLE: {title}\nSPECIALTY: {specialty or 'Not specified'}\nCOMPANY: {company}\nDESCRIPTION: {desc[:800]}"
    try:
        result = call_model(text)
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

    # llm_provider's default budget is a flat 400 calls per process - a blast
    # radius, not a rate limit. This stage never set one, so on 2026-08-29 it
    # was handed 152 jobs, spent 400 calls reaching about 100 of them and
    # abandoned the other 50 with "call budget reached". Published jobs with no
    # category went 26 -> 62 against this script's own target of <10, and an
    # uncategorised job is missing from the category page AND its entry-level /
    # part-time / with-pay slices - which are the pages that rank.
    # A call is not one request: llm_provider falls back across five models and
    # each 429 rollover spends another. The measured cost was ~4 calls per job,
    # so budget by the actual workload rather than a constant, and never below
    # the old floor.
    budget = max(400, len(jobs) * 6 + 50)
    llm_provider.set_call_budget(budget)
    print(f"Classifying {len(jobs)} jobs... (call budget {budget})")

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
    # Distinguish "the model could not classify these" from "we stopped asking".
    # Both used to print as a bare error count, so a truncated pass was
    # indistinguishable from a genuinely hard batch.
    spent = llm_provider.calls_made()
    if spent >= budget:
        print(f"WARNING: the {budget}-call budget was EXHAUSTED ({spent} spent). "
              f"{len(errors)} job(s) were never asked about and stay uncategorised - "
              f"they are missing from their category page and its slices. This is a "
              f"budget/quota problem, not a classification problem.")
    else:
        print(f"Calls spent: {spent} of {budget}")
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
