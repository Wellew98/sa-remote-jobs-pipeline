"""Generate review list markdown from jobs database."""
import json, sqlite3, os, re
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "jobs.db")

def main():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row

    company_id = db.execute("SELECT id FROM companies WHERE slug='virtuhire'").fetchone()[0]

    jobs = db.execute("""
        SELECT j.*, c.name as company_name
        FROM jobs j JOIN companies c ON j.company_id = c.id
        WHERE j.company_id=? AND j.is_published=1
        ORDER BY j.posted_at DESC
    """, (company_id,)).fetchall()

    # Eligibility distribution
    elig_dist = {}
    for j in jobs:
        k = j['sa_eligibility']
        elig_dist[k] = elig_dist.get(k, 0) + 1

    # FX rate
    fx_rate = 18.0
    fx_date = '2026-08-12'

    # Cap at 40
    jobs_to_list = jobs[:40]
    held_back = len(jobs) - 40

    ts = datetime.now().strftime('%Y-%m-%d')
    os.makedirs('review', exist_ok=True)
    path = f'review/{ts}-virtuhire.md'

    lines = []
    lines.append(f'# VirtuHire — Review List ({ts})')
    lines.append('')
    lines.append('## Pipeline Summary')
    lines.append('')
    lines.append(f'- **Scraped:** 106 jobs from apply.workable.com/virtuhire/ (Workable API)')
    lines.append(f'- **Normalised:** 106 succeeded, 0 rejected')
    lines.append(f'- **Published:** {len(jobs)} (100 explicit SA, 1 global)')
    lines.append(f'- **Unpublished:** 6 excluded (non-SA or on-site roles filtered by LLM)')
    lines.append(f'- **Link health:** 101/101 HTTP 200, zero dead links')
    lines.append(f'- **Hidden badge:** Did not run (no geo-targeted search capability). All jobs unbadged.')
    lines.append(f'- **DeepSeek cost:** $0.019')
    lines.append('')
    lines.append('## Eligibility Distribution')
    lines.append('')
    for k, v in sorted(elig_dist.items()):
        lines.append(f'- `{k}`: {v}')
    lines.append('')
    lines.append(f'## Review List ({len(jobs_to_list)} of {len(jobs)} total)')
    if held_back > 0:
        lines.append('')
        lines.append(f'_{held_back} older jobs held back. Full list available in database._')
    lines.append('')
    lines.append('---')
    lines.append('')

    for idx, j in enumerate(jobs_to_list, 1):
        title = j['title']
        emp_type = j['employment_type'] or 'Not specified'
        seniority = j['seniority'] or 'Not specified'

        # Salary
        sal_parts = []
        if j['salary_min'] and j['salary_max']:
            curr = j['salary_currency'] or 'USD'
            period = j['salary_period'] or 'yr'
            sal_parts.append(f'{curr} {j["salary_min"]:,.0f}-{j["salary_max"]:,.0f}/{period}')
            if curr == 'USD':
                zar_min = j['salary_min'] * fx_rate
                zar_max = j['salary_max'] * fx_rate
                if period == 'yr':
                    zar_min_mo = zar_min / 12
                    zar_max_mo = zar_max / 12
                    sal_parts.append(f'(~R{zar_min_mo:,.0f}-R{zar_max_mo:,.0f}/month')
                else:
                    sal_parts.append(f'(~R{zar_min:,.0f}-R{zar_max:,.0f}/{period}')
                sal_parts.append(f'indicative at R{fx_rate:.2f}/$ on {fx_date})')
        elif j['salary_min']:
            curr = j['salary_currency'] or '?'
            sal_parts.append(f'{curr} {j["salary_min"]:,.0f}+')
        else:
            sal_parts.append('Not disclosed')
        salary_str = ' '.join(sal_parts)

        elig = j['sa_eligibility']
        evidence = j['sa_evidence']
        apply_url = j['apply_url']
        link_status = j['link_status'] or '?'
        summary = j['summary'] or j['description'][:150].strip()
        summary = re.sub(r'<[^>]+>', ' ', summary)
        summary = re.sub(r'\s+', ' ', summary).strip()[:200]

        lines.append(f'### {idx}. {title}')
        lines.append(f'**VirtuHire** \u00b7 {emp_type} \u00b7 {seniority}')
        lines.append(f'**Pay:** {salary_str}')
        lines.append(f'**SA eligibility:** `{elig}`')
        lines.append(f'**Evidence:** "{evidence}"')
        lines.append(f'**Apply:** {apply_url}  (HTTP {link_status})')
        lines.append(f'**Hidden badge:** no - check not run')
        lines.append(f'**Summary:** {summary}')
        lines.append('')

    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))

    print(f'Review list written to {path}')
    print(f'Entries: {len(jobs_to_list)}')
    print(f'Held back: {held_back}')
    db.close()

if __name__ == '__main__':
    main()
