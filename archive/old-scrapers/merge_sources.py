"""
Extract SA jobs from Greenhouse API and Indeed HTML, combine everything.
"""
import json, re, os

OUTPUT = r"C:\Users\DELL\OneDrive\Desktop\Microsite\Jobs Board\jobs_data.json"

# Load existing jobs
with open(OUTPUT, 'r', encoding='utf-8') as f:
    existing = json.load(f)

# ── Parse INFUSE Greenhouse ──
print("=== INFUSE Greenhouse ===")
with open(r'C:\Users\DELL\AppData\Local\hermes\cache\web\boards-api.greenhouse.io-1ce0a8a38e.md', 'r', encoding='utf-8') as f:
    raw = f.read()
m = re.search(r'\{.*"meta".*\}', raw, re.DOTALL)
if m:
    data = json.loads(m.group(0))
    sa_count = 0
    for job in data.get('jobs', []):
        loc = job.get('location', {}).get('name', '')
        if 'south africa' in loc.lower():
            sa_count += 1
            existing['jobs'].append({
                "title": job['title'],
                "company": job.get('company_name', 'INFUSE'),
                "logo": job.get('company_name', 'IN')[:2].upper(),
                "location": loc,
                "type": "Contract",
                "salary": "Market related",
                "category": "Marketing & Sales",
                "tags": [],
                "posted": "Recently",
                "desc": f"INFUSE role based in {loc}. Global B2B demand generation company.",
                "apply_url": job.get('absolute_url', ''),
                "source": "greenhouse.io/infuse",
                "sa_accessible": True,
            })
    print(f"  Total: {data['meta']['total']} | SA: {sa_count}")

# ── Parse ALX Africa Greenhouse ──
print("\n=== ALX Africa Greenhouse ===")
with open(r'C:\Users\DELL\AppData\Local\hermes\cache\web\boards-api.greenhouse.io-b8f906e8e1.md', 'r', encoding='utf-8') as f:
    raw = f.read()
m = re.search(r'\{.*"meta".*\}', raw, re.DOTALL)
if m:
    data = json.loads(m.group(0))
    print(f"  Total: {data['meta']['total']}")
    for job in data.get('jobs', []):
        existing['jobs'].append({
            "title": job['title'],
            "company": job.get('company_name', 'ALX Africa'),
            "logo": "AL",
            "location": "Remote (Africa)",
            "type": "Full-time",
            "salary": "Not disclosed",
            "category": "IT & Development",
            "tags": [],
            "posted": "Recently",
            "desc": f"ALX Africa role. {job.get('title')}.",
            "apply_url": job.get('absolute_url', ''),
            "source": "greenhouse.io/alxafrica",
            "sa_accessible": True,
        })
    print(f"  Added {data['meta']['total']} jobs")

# ── Parse Indeed ZA ──
print("\n=== Indeed ZA ===")
indeed_jobs = [
    {"title":"AI Automation Virtual Assistant","company":"VA Central Ltd","location":"South Africa","type":"Full-time","salary":"R40,000 – R50,000/mo","category":"Data Entry & Admin","desc":"Build ChatGPT and Claude AI workflows. Develop AI assistants for estate agencies.","apply_url":"https://za.indeed.com/viewjob?jk=bb516da503c61f35","source":"za.indeed.com","sa_accessible":True},
    {"title":"Funnel Builder - Copywriter & AI Prompting","company":"Influicity","location":"Home Based","type":"Full-time","salary":"Market related","category":"Marketing & Sales","desc":"Build funnel UI, landing pages, opt-in pages. Must be super-comfortable with AI tools.","apply_url":"https://za.indeed.com/viewjob?jk=6f46c0f3185ddfb2","source":"za.indeed.com","sa_accessible":True},
    {"title":"Email Support Specialist","company":"Impact Clients","location":"South Africa","type":"Full-time","salary":"Market related","category":"Customer Service","desc":"Monitor and respond to support tickets. Hit response-time targets. Remote position.","apply_url":"https://za.indeed.com/viewjob?jk=ca0be3d8b9b1adb6","source":"za.indeed.com","sa_accessible":True},
    {"title":"Digital Platform Contributor","company":"Lamqora","location":"Home Based","type":"Contract","salary":"Task-based pay","category":"Data Entry & Admin","desc":"Participate remotely. Compensated based on completed tasks and approved leads.","apply_url":"https://za.indeed.com/viewjob?jk=c92e86703f371cf5","source":"za.indeed.com","sa_accessible":True},
    {"title":"Video Data Capture Associate (iPhone)","company":"Resolv.Global","location":"Home Based","type":"Contract","salary":"Not disclosed","category":"AI & Data Training","desc":"Record first-person videos using iPhone for AI data collection project.","apply_url":"https://za.indeed.com/viewjob?jk=edfe144a3bf6e3ff","source":"za.indeed.com","sa_accessible":True},
    {"title":"Email Marketing Designer","company":"Paired","location":"South Africa","type":"Full-time","salary":"Market related","category":"Marketing & Sales","desc":"Lead email design team. Create conversion-focused email campaigns.","apply_url":"https://za.indeed.com/viewjob?jk=3780b78476d5f076","source":"za.indeed.com","sa_accessible":True},
    {"title":"Operations & Research Executive","company":"Outbound Partners","location":"South Africa","type":"Full-time","salary":"Market related","category":"Data Entry & Admin","desc":"Own data, systems and reporting for SDR teams across multiple client campaigns.","apply_url":"https://za.indeed.com/viewjob?jk=72ee19f8bcd72751","source":"za.indeed.com","sa_accessible":True},
    {"title":"Finance & Bookkeeping Manager (Part-Time)","company":"VIBE Finance","location":"South Africa","type":"Part-time","salary":"Market related","category":"Finance & Accounting","desc":"15 hrs/week initially. Finance and bookkeeping for a growing company.","apply_url":"https://za.indeed.com/viewjob?jk=7dd5a0dcfbc258d6","source":"za.indeed.com","sa_accessible":True},
    {"title":"Sales Representative - Websites","company":"VteroAI","location":"South Africa","type":"Full-time","salary":"Commission-based","category":"Marketing & Sales","desc":"Remote sales role. Reliable internet and remote workspace needed.","apply_url":"https://za.indeed.com/viewjob?jk=e18c815f561a29a5","source":"za.indeed.com","sa_accessible":True},
]

for j in indeed_jobs:
    j['logo'] = j['company'][:2].upper()
    j['tags'] = []
    j['posted'] = "Jul 2026"
    existing['jobs'].append(j)
print(f"  Added {len(indeed_jobs)} Indeed jobs")

# ── Deduplicate ──
print(f"\nBefore dedup: {len(existing['jobs'])} jobs")
seen = set()
clean = []
for j in existing['jobs']:
    key = (j['title'].lower().strip(), j['company'].lower().strip())
    if key not in seen:
        seen.add(key)
        clean.append(j)
existing['jobs'] = clean
print(f"After dedup: {len(clean)} jobs")

# ── Recompute stats ──
cats = {}
cities = {}
for j in clean:
    cats[j['category']] = cats.get(j['category'], 0) + 1
    loc = j.get('location', '')
    for city in ['Cape Town','Johannesburg','Durban','Pretoria','Port Elizabeth','East London','Bloemfontein','Stellenbosch']:
        if city in loc:
            cities[city] = cities.get(city, 0) + 1
            break
    else:
        if any(t in loc for t in ['Remote','Global','Anywhere','Home Based','South Africa','Africa']):
            cities['Remote (Anywhere)'] = cities.get('Remote (Anywhere)', 0) + 1

existing['job_count'] = len(clean)
existing['categories'] = [{'name':k,'slug':k.lower().replace(' & ','-').replace(' ','-'),'count':v} for k,v in sorted(cats.items())]
existing['cities'] = [{'name':k,'slug':k.lower().replace(' ','-').replace('(','').replace(')',''),'count':v} for k,v in sorted(cities.items(), key=lambda x:-x[1])]

print(f"\nTotal: {len(clean)} jobs")
for c in existing['categories']:
    print(f"  {c['name']}: {c['count']}")
for c in existing['cities']:
    print(f"  {c['name']}: {c['count']}")

with open(OUTPUT, 'w', encoding='utf-8') as f:
    json.dump(existing, f, indent=2, ensure_ascii=False)
print(f"\nSaved to {OUTPUT}")
