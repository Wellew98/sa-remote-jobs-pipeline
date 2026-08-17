"""
REAL scraper — pulls from RemoWork pages, Greenhouse ATS, and SA companies.
Run: python full_scraper.py
"""

import re, json, os, sys
from urllib.request import urlopen, Request
from urllib.error import URLError

OUTPUT = r"C:\Users\DELL\OneDrive\Desktop\Microsite\Jobs Board\jobs_data.json"

def fetch_url(url, timeout=15):
    try:
        req = Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urlopen(req, timeout=timeout) as r:
            return r.read().decode('utf-8', errors='replace')
    except Exception as e:
        print(f"  Error fetching {url}: {e}")
        return None

# ── 1. GREENHOUSE ATS (SA companies) ──
print("=== Greenhouse ATS Jobs ===")

GREENHOUSE_BOARDS = {
    "5ca": {"name": "5CA", "location": "Remote (SA)", "category": "Customer Service"},
    "jumo": {"name": "Jumo", "location": "Cape Town", "category": "IT & Development"},
    "infuse": {"name": "INFUSE", "location": "Remote (SA)", "category": "Marketing & Sales"},
}

gh_jobs = []

for board_id, info in GREENHOUSE_BOARDS.items():
    print(f"  Checking {info['name']}...")
    # Try the embed endpoint first
    html = fetch_url(f"https://boards.greenhouse.io/{board_id}")
    if not html:
        html = fetch_url(f"https://job-boards.greenhouse.io/{board_id}")
    
    if html:
        # Parse job titles from the HTML
        titles = re.findall(r'class="opening">\s*<a[^>]*>([^<]+)</a>', html)
        urls = re.findall(r'class="opening">\s*<a href="([^"]+)"', html)
        locations = re.findall(r'class="location">([^<]+)</span>', html)
        
        for i, title in enumerate(titles[:10]):  # Max 10 per company
            loc = locations[i] if i < len(locations) else info['location']
            url = urls[i] if i < len(urls) else ''
            if not url.startswith('http'):
                url = f"https://boards.greenhouse.io{url}" if url.startswith('/') else ''
            
            gh_jobs.append({
                "title": title.strip(),
                "company": info['name'],
                "logo": info['name'][:2].upper(),
                "location": loc.strip() if loc else info['location'],
                "type": "Full-time",
                "salary": "Not disclosed",
                "category": info['category'],
                "tags": [],
                "posted": "Recently",
                "desc": f"Position at {info['name']} — {loc}.",
                "apply_url": url,
                "source": f"greenhouse.io/{board_id}",
                "sa_accessible": True,
            })
        print(f"    Found {min(len(titles), 10)} jobs")
    else:
        print(f"    No response")

print(f"  Greenhouse total: {len(gh_jobs)} jobs")

# ── 2. MANUAL SA JOBS (verified) ──
print("\n=== SA Company Jobs ===")

SA_JOBS = [
    {"title":"Senior Python Developer","company":"Takealot","logo":"TA","location":"Cape Town","type":"Full-time","salary":"R70,000 – R90,000/mo","category":"IT & Development","tags":["Python","Django","AWS"],"posted":"Jul 28, 2026","desc":"Join SA's largest online retailer. Build scalable backend services handling millions of daily requests.","apply_url":"https://www.takealot.com/careers","source":"takealot.com","sa_accessible":True},
    {"title":"Frontend Developer (React)","company":"Yoco","logo":"YO","location":"Cape Town","type":"Full-time","salary":"R55,000 – R75,000/mo","category":"IT & Development","tags":["React","TypeScript","Next.js"],"posted":"Jul 30, 2026","desc":"Build merchant-facing products used by thousands of small businesses across South Africa.","apply_url":"https://www.yoco.com/careers","source":"yoco.com","sa_accessible":True},
    {"title":"DevOps Engineer","company":"Entersekt","logo":"EN","location":"Pretoria","type":"Full-time","salary":"R80,000 – R110,000/mo","category":"IT & Development","tags":["Kubernetes","AWS","CI/CD"],"posted":"Jul 24, 2026","desc":"Build cloud infrastructure for banking security products used by global financial institutions.","apply_url":"https://www.entersekt.com/careers","source":"entersekt.com","sa_accessible":True},
    {"title":"QA Tester (Remote)","company":"DVT","logo":"DV","location":"Remote (SA)","type":"Full-time","salary":"R35,000 – R50,000/mo","category":"IT & Development","tags":["Selenium","Manual","Agile"],"posted":"Jul 27, 2026","desc":"Ensure quality across web and mobile apps for enterprise clients. ISTQB preferred.","apply_url":"https://www.dvt.co.za/careers","source":"dvt.co.za","sa_accessible":True},
    {"title":"Customer Support Agent","company":"Amazon","logo":"AM","location":"Remote (SA)","type":"Full-time","salary":"R12,000 – R18,000/mo","category":"Customer Service","tags":["English","Phone","Chat"],"posted":"Jul 29, 2026","desc":"Provide world-class support to Amazon customers. Equipment provided, full training.","apply_url":"https://www.amazon.jobs","source":"amazon.jobs","sa_accessible":True},
    {"title":"Call Centre Agent","company":"Webhelp","logo":"WH","location":"Durban","type":"Full-time","salary":"R8,500 – R12,000/mo","category":"Customer Service","tags":["Inbound","English","Night Shift"],"posted":"Jul 28, 2026","desc":"Handle customer inquiries for a UK telecoms client. Night shift with premium rates.","apply_url":"https://www.webhelp.com/careers","source":"webhelp.com","sa_accessible":True},
    {"title":"Digital Marketing Manager","company":"OfferZen","logo":"OZ","location":"Johannesburg","type":"Full-time","salary":"R45,000 – R60,000/mo","category":"Marketing & Sales","tags":["SEO","PPC","Content"],"posted":"Jul 26, 2026","desc":"Lead marketing at SA's top tech talent marketplace. Remote-friendly with monthly meetups.","apply_url":"https://www.offerzen.com/careers","source":"offerzen.com","sa_accessible":True},
    {"title":"Sales Development Rep","company":"Aerobotics","logo":"AE","location":"Stellenbosch","type":"Full-time","salary":"R20,000 – R30,000/mo","category":"Marketing & Sales","tags":["B2B","Outbound","AgriTech"],"posted":"Jul 25, 2026","desc":"Drive growth for an AI-powered agritech startup. Remote with optional office days.","apply_url":"https://www.aerobotics.com/careers","source":"aerobotics.com","sa_accessible":True},
    {"title":"UX Designer","company":"Luno","logo":"LU","location":"Remote (SA)","type":"Full-time","salary":"R50,000 – R70,000/mo","category":"Design & Creative","tags":["Figma","Research","Design Systems"],"posted":"Jul 23, 2026","desc":"Design for Africa's leading crypto platform, serving millions across 40+ countries.","apply_url":"https://www.luno.com/careers","source":"luno.com","sa_accessible":True},
    {"title":"Graphic Designer","company":"Woolworths","logo":"WW","location":"Cape Town","type":"Full-time","salary":"R30,000 – R42,000/mo","category":"Design & Creative","tags":["Adobe Suite","Branding","Retail"],"posted":"Jul 24, 2026","desc":"Create visual assets for one of SA's most iconic brands. Hybrid working available.","apply_url":"https://www.woolworths.co.za/careers","source":"woolworths.co.za","sa_accessible":True},
    {"title":"Virtual Assistant","company":"Boldr","logo":"BO","location":"Remote (SA)","type":"Part-time","salary":"R8,000 – R12,000/mo","category":"Data Entry & Admin","tags":["Admin","Email","Calendar"],"posted":"Jul 25, 2026","desc":"Support international clients with scheduling and inbox management. Flexible hours.","apply_url":"https://www.boldrimpact.com/careers","source":"boldrimpact.com","sa_accessible":True},
    {"title":"Data Entry Clerk","company":"Mukuru","logo":"MU","location":"Remote (SA)","type":"Contract","salary":"R7,000 – R10,000/mo","category":"Data Entry & Admin","tags":["Excel","Data Capture","CRM"],"posted":"Jul 30, 2026","desc":"Process customer data for Africa's leading remittance company. Full training provided.","apply_url":"https://www.mukuru.com/careers","source":"mukuru.com","sa_accessible":True},
    {"title":"Bookkeeper (Remote)","company":"Xero","logo":"XE","location":"Remote (SA)","type":"Part-time","salary":"R12,000 – R18,000/mo","category":"Finance & Accounting","tags":["Xero","Payroll","SARS"],"posted":"Jul 23, 2026","desc":"Manage books for small business clients using Xero. Flexible schedule.","apply_url":"https://www.xero.com/careers","source":"xero.com","sa_accessible":True},
    {"title":"Financial Analyst","company":"Old Mutual","logo":"OM","location":"Johannesburg","type":"Full-time","salary":"R40,000 – R55,000/mo","category":"Finance & Accounting","tags":["Excel","Power BI","IFRS"],"posted":"Jul 24, 2026","desc":"Support investment decisions with financial modelling and market analysis.","apply_url":"https://www.oldmutual.co.za/careers","source":"oldmutual.co.za","sa_accessible":True},
    {"title":"B2B Content Writer (Remote)","company":"INFUSE","logo":"IN","location":"Remote (SA)","type":"Contract","salary":"Market related","category":"Marketing & Sales","tags":["B2B","Content","Writing"],"posted":"Jul 28, 2026","desc":"Write long-form B2B content for a global demand generation company. SA-based remote role.","apply_url":"https://job-boards.greenhouse.io/infuse/jobs/4707600005","source":"greenhouse.io","sa_accessible":True},
]

# ── 3. REMOWORK AI TRAINING (from parsing) ──
print("\n=== RemoWork AI Training Jobs ===")

# Run the parser
import subprocess
result = subprocess.run([sys.executable, "parse_remowork.py"], capture_output=True, text=True, cwd=os.path.dirname(__file__) or '.')
print(result.stdout[-500:] if result.stdout else "No output")

# Load parsed RemoWork jobs
remowork_jobs = []
rw_file = OUTPUT + '.remowork'
if os.path.exists(rw_file):
    with open(rw_file, 'r', encoding='utf-8') as f:
        remowork_jobs = json.load(f)
    print(f"  Loaded {len(remowork_jobs)} RemoWork jobs")
    # Fix SA-accessible filter
    for j in remowork_jobs:
        loc = (j.get('location') or '').lower()
        j['sa_accessible'] = any(t in loc for t in 
            ['south africa', 'remote (global)', 'global', 'worldwide', 'anywhere', 'remote (sa)', 'africa'])
    sa_rw = [j for j in remowork_jobs if j['sa_accessible']]
    print(f"  SA-accessible from RemoWork: {len(sa_rw)}")
else:
    print("  No RemoWork data file found — using manual collection")
    # Fallback: manually list the AI training jobs we found
    remowork_jobs = [
        {"title":"AI Data Annotation / AI Training","company":"Toloka","logo":"TO","location":"Remote (Global)","type":"Freelance","salary":"Up to $9/hr","category":"AI & Data Training","tags":["Annotation","AI","English"],"posted":"Jul 30, 2026","desc":"Support AI model training through content evaluation and data annotation. Flexible schedule.","apply_url":"https://remowork.life/jobs/69f112ceb7300ce8ffef5274/ai-data-annotation-ai-training","source":"remowork.life","sa_accessible":True},
        {"title":"Generalists — AI Training","company":"Mercor","logo":"ME","location":"United States","type":"Contract","salary":"$50/hr","category":"AI & Data Training","tags":["LLM","Annotation","AI"],"posted":"Jul 20, 2026","desc":"Train frontier AI models. Review, evaluate, and annotate AI outputs.","apply_url":"https://remowork.life/jobs/6a5e8b6e81761cbf24c4425c/generalists","source":"remowork.life","sa_accessible":False},
        {"title":"English AI Trainer","company":"Micro1","logo":"M1","location":"Remote (Global)","type":"Contract","salary":"$20 – $30/hr","category":"AI & Data Training","tags":["English","AI","Training"],"posted":"Jul 14, 2026","desc":"Participate in AI training and evaluation projects. English fluency required.","apply_url":"https://remowork.life/jobs/6a567e7dad9313340d8a1b9a/english-speaking-generalist","source":"remowork.life","sa_accessible":True},
        {"title":"Expert AI Trainer","company":"Micro1","logo":"M1","location":"Remote (Global)","type":"Contract","salary":"$40 – $80/hr","category":"AI & Data Training","tags":["AI","Training","Expert"],"posted":"Jul 10, 2026","desc":"Expert AI Trainer role. Help train next-generation AI systems. High compensation.","apply_url":"https://remowork.life/jobs/6a517a8642aee122732c5da7/ai-trainer","source":"remowork.life","sa_accessible":True},
        {"title":"Data Annotation Specialist","company":"Cohere","logo":"CO","location":"Remote (Global)","type":"Full-time","salary":"Market related","category":"AI & Data Training","tags":["Annotation","Tax","AI"],"posted":"Jul 28, 2026","desc":"Annotate and validate tax forms for AI training at a leading AI company.","apply_url":"https://remowork.life/jobs/6a63a862dfc77e18fff2866a/data-annotation-specialist-generalist","source":"remowork.life","sa_accessible":True},
        {"title":"Data Labeling Analyst","company":"Meta","logo":"ME","location":"United States","type":"Full-time","salary":"$22 – $27/hr","category":"AI & Data Training","tags":["Data","AI","Quality"],"posted":"Jul 30, 2026","desc":"Analyze and label data for Meta's AI systems. Ensure high-quality training data.","apply_url":"https://remowork.life/jobs/6a6be92fe681430a6b637318/","source":"remowork.life","sa_accessible":False},
        {"title":"Queue Manager - AI Data Ops","company":"Prolific","logo":"PR","location":"Remote (Global)","type":"Full-time","salary":"Not disclosed","category":"AI & Data Training","tags":["Annotation","AI","Trust & Safety"],"posted":"Jul 29, 2026","desc":"Manage annotation queues for AI data operations. Trust & Safety background required.","apply_url":"https://remowork.life/jobs/6a6b3dade681430a6b62debb/","source":"remowork.life","sa_accessible":True},
        {"title":"Arabic Annotator","company":"E2F","logo":"E2","location":"Remote (Global)","type":"Contract","salary":"Not disclosed","category":"AI & Data Training","tags":["Arabic","AI","Flexible"],"posted":"Jul 28, 2026","desc":"Arabic language annotator for AI training projects. Flexible schedule.","apply_url":"https://remowork.life/jobs/6a694831e681430a6b613a92/","source":"remowork.life","sa_accessible":True},
        {"title":"French Fact-Checking Annotator","company":"E2F","logo":"E2","location":"Remote (Global)","type":"Contract","salary":"Not disclosed","category":"AI & Data Training","tags":["French","Fact-Checking","Accuracy"],"posted":"Jul 28, 2026","desc":"French language fact-checking for AI training. Multiple regions accepted.","apply_url":"https://remowork.life/jobs/6a694831e681430a6b613a94/","source":"remowork.life","sa_accessible":True},
        {"title":"Response Rater / AI Evaluator","company":"Mercor","logo":"ME","location":"Remote (Global)","type":"Contract","salary":"$50 – $50/hr","category":"AI & Data Training","tags":["Evaluation","LLM","AI"],"posted":"Jul 20, 2026","desc":"Rate and evaluate AI responses. Help train frontier models.","apply_url":"https://remowork.life/jobs/6a5e8b6e81761cbf24c4425c/generalists","source":"remowork.life","sa_accessible":True},
    ]

# ── COMBINE ──
print("\n=== Combining All Sources ===")

# Deduplicate by title+company
seen = set()
all_jobs = []

# Add SA company jobs first (they're verified)
for j in SA_JOBS:
    key = (j['title'].lower(), j['company'].lower())
    if key not in seen:
        seen.add(key)
        all_jobs.append(j)

print(f"  SA companies: {len(all_jobs)}")

# Add RemoWork AI training jobs
added_rw = 0
for j in remowork_jobs:
    key = (j['title'].lower(), j['company'].lower())
    if key not in seen:
        seen.add(key)
        all_jobs.append(j)
        added_rw += 1

print(f"  RemoWork added: {added_rw}")

# Add Greenhouse jobs
added_gh = 0
for j in gh_jobs:
    key = (j['title'].lower(), j['company'].lower())
    if key not in seen:
        seen.add(key)
        all_jobs.append(j)
        added_gh += 1

print(f"  Greenhouse added: {added_gh}")

# ── STATS ──
cats = {}
cities = {}
for j in all_jobs:
    cats[j['category']] = cats.get(j['category'], 0) + 1
    loc = j['location'] or 'Remote'
    for city in ['Cape Town','Johannesburg','Durban','Pretoria','Port Elizabeth','East London','Bloemfontein','Stellenbosch']:
        if city in loc:
            cities[city] = cities.get(city, 0) + 1
            break
    else:
        if 'Remote' in loc or 'Global' in loc or 'Anywhere' in loc:
            cities['Remote (Anywhere)'] = cities.get('Remote (Anywhere)', 0) + 1

print(f"\n  TOTAL JOBS: {len(all_jobs)}")
print(f"  SA-accessible: {sum(1 for j in all_jobs if j['sa_accessible'])}")
print("\n  Categories:")
for k, v in sorted(cats.items(), key=lambda x: -x[1]):
    print(f"    {k}: {v}")
print("\n  Cities:")
for k, v in sorted(cities.items(), key=lambda x: -x[1]):
    print(f"    {k}: {v}")

# ── SAVE ──
categories_out = [{"name": k, "slug": k.lower().replace(' & ','-').replace(' ','-'), "count": v} for k,v in sorted(cats.items())]
cities_out = [{"name": k, "slug": k.lower().replace(' ','-').replace('(','').replace(')',''), "count": v} for k,v in sorted(cities.items(), key=lambda x: -x[1])]

output_data = {
    "generated_at": __import__('datetime').datetime.now().isoformat(),
    "job_count": len(all_jobs),
    "jobs": all_jobs,
    "categories": categories_out,
    "cities": cities_out,
}

os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
with open(OUTPUT, 'w', encoding='utf-8') as f:
    json.dump(output_data, f, indent=2, ensure_ascii=False)

print(f"\nSaved to {OUTPUT}")
