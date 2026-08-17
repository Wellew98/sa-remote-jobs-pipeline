"""
Unified ATS Scraper — Greenhouse + Lever + RemoWork
Runs automatically, updates jobs_data.json
"""
import json, re, os, urllib.request, time, sys
from datetime import datetime

OUTPUT = r"C:\Users\DELL\OneDrive\Desktop\Microsite\Jobs Board\jobs_data.json"

# ═══════════════════════════════════════════
# SA LOCATION FILTER — fixed 2026-07-31
# ═══════════════════════════════════════════
# Must match one of these to be considered
SA_EXPLICIT = [
    'south africa','remote (sa)','remote (global)','global','worldwide',
    'anywhere','open to all locations','multiple locations',
    'johannesburg','cape town','durban','pretoria','port elizabeth',
    'east london','bloemfontein','stellenbosch','centurion','sandton',
    'midrand','randburg','somerset west','paarl','george','polokwane',
    'nelspruit','rustenburg','kimberley','marshalltown','gauteng',
    'western cape','kwazulu','ethekwini','mbombela','tshwane',
    'umhlanga','ballito','pietermaritzburg','kempton park','meyerton',
    'pinetown','mthatha','benoni','vereeniging','mossel bay',
    'eastern cape','free state','limpopo','mpumalanga','northern cape',
    'north west','ekurhuleni','midvaal','king sabata','emfuleni','eden',
]

# If location has "remote" AND any of these country markers → EXCLUDE (country-specific remote)
COUNTRY_LOCKED = [
    # US patterns
    'united states','remote - us','remote - usa','remote in the us',
    'remote, us','remote (us','us-remote','remote us', 'united states of america',
    # US cities (if they appear with remote, it's US-only)
    'san francisco','new york','chicago','seattle','austin','boston',
    'los angeles','denver','portland','miami','atlanta','dallas',
    'houston','phoenix','san diego','washington dc','philadelphia',
    'detroit','minneapolis','salt lake city','charlotte','raleigh',
    'nashville','tampa','orlando','pittsburgh','cincinnati',
    'kansas city','columbus','indianapolis','st louis','baltimore',
    'sacramento','san jose','irvine','palo alto','mountain view',
    'menlo park','cupertino','sunnyvale','santa clara','bellevue',
    'redmond','brooklyn','manhattan','queens','brooklyn',
    # Other countries
    'united kingdom','canada','australia','germany','france','spain',
    'italy','netherlands','sweden','norway','switzerland','belgium',
    'ireland','poland','portugal','austria','denmark','finland',
    'india','china','japan','south korea','taiwan','singapore',
    'hong kong','philippines','indonesia','vietnam','thailand',
    'malaysia','brazil','mexico','argentina','chile','colombia',
    'uae','united arab emirates','saudi arabia','qatar','kuwait',
    'israel','turkey','russia','ukraine','nigeria','kenya','egypt',
    'new zealand','pakistan','bangladesh','romania','hungary',
    'czech','slovakia','bulgaria','croatia','serbia','slovenia',
    'lithuania','latvia','estonia','iceland','luxembourg','malta',
    'cyprus','bahrain','oman','jordan','lebanon','morocco',
    'algeria','tunisia','macao','myanmar','laos','cambodia',
    'peru','morocco','ghana','ethiopia','uganda','tanzania',
]

def is_sa_locale(location):
    """SA-accessible: explicit SA location or global remote. 
    NOT: US-only, country-specific remote, or foreign cities."""
    loc = location.lower().strip()
    if not loc:
        return False
    
    # STEP 1: Check for explicit SA or global markers (always include)
    if any(c in loc for c in SA_EXPLICIT):
        # But if it also has a strong country-lock AND no SA marker, exclude
        has_sa = 'south africa' in loc or any(c in loc for c in [
            'johannesburg','cape town','durban','pretoria','port elizabeth',
            'east london','bloemfontein','stellenbosch','gauteng',
            'western cape','eastern cape','kwazulu','limpopo','mpumalanga',
            'free state','northern cape','north west','remote (sa)'
        ])
        if has_sa:
            return True  # Explicitly SA — always include
        
        # Check if this is a country-specific non-SA listing
        for locked in COUNTRY_LOCKED:
            if locked in loc:
                return False  # Country-locked remote job
        
        # Passed all checks — it's a genuine global/remote role
        return True
    
    return False
SA_INCLUDE = SA_EXPLICIT  # backward compat
SA_EXCLUDE = COUNTRY_LOCKED  # backward compat
GREENHOUSE_TOKENS = {
    # SA / Africa companies
    "infuse": "Marketing & Sales",
    "alxafrica": "IT & Development",
    "5ca": "Customer Service",
    "charliehealth": "Customer Service",
    # Remote-first / global companies (verified working 2026-07-31)
    "remotecom": "IT & Development",    # 215 jobs, 89 SA
    "wikimedia": "IT & Development",     # 16 jobs, 16 SA
    "cloudflare": "IT & Development",    # 286 jobs, 3 SA
    "twilio": "IT & Development",        # 182 jobs, 92 SA
    "datadog": "IT & Development",       # 426 jobs, 35 SA
    "instacart": "IT & Development",     # 122 jobs, 3 SA
    "chime": "Finance & Accounting",     # 66 jobs, 6 SA
    "affirm": "Finance & Accounting",    # 179 jobs, 88 SA
    "stripe": "Finance & Accounting",    # 551 jobs, 89 SA
    "airbnb": "IT & Development",        # 184 jobs, 23 SA
    "dropbox": "IT & Development",       # 31 jobs, 14 SA
    "coinbase": "Finance & Accounting",  # 160 jobs, 109 SA
    "robinhood": "Finance & Accounting", # 130 jobs, 0 SA (US only)
    "figma": "Design & Creative",        # 177 jobs, 0 SA (US only)
    "mongodb": "IT & Development",       # 398 jobs, 0 SA (country-specific)
    "lyft": "IT & Development",          # 161 jobs, 1 SA
    "vercel": "IT & Development",        # 81 jobs, 0 SA
    "postman": "IT & Development",       # 110 jobs, 3 SA
    "gitlab": "IT & Development",        # 182 jobs, 48 SA
}

# ═══════════════════════════════════════════
# LEVER COMPANIES (use jobs.lever.co/{name})
# ═══════════════════════════════════════════
# ═══════════════════════════════════════════
# LEVER COMPANIES — (company, instance) pairs
# "default" = api.lever.co, "eu" = api.eu.lever.co
# ═══════════════════════════════════════════
LEVER_COMPANIES = [
    # Verified working (2026-07-31)
    ("jobgether", "default"),     # 4,756 jobs — meta-aggregator
    ("gohighlevel", "default"),   # 81 jobs
    ("anchorage", "default"),     # 45 jobs
    ("smarsh", "default"),        # 41 jobs
    ("olo", "default"),           # 9 jobs
    ("restaurant365", "default"), # 14 jobs
    ("theathletic", "default"),   # 15 jobs
    ("lionbridge", "eu"),         # 44 jobs
    ("toptal", "default"),        # 22 jobs
]

def fetch_json(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read())
    except Exception as e:
        print(f"  Error: {e}")
        return None

def map_category(title, default="IT & Development"):
    t = title.lower()
    if any(w in t for w in ['developer','engineer','devops','python','react','java','node','fullstack','frontend','backend','architect','security','cyber','cloud','sre','qa','test','data scien','ml ','ai ','machine','bioinformatic','platform','system admin','dotnet','c#','.net']):
        return "IT & Development"
    if any(w in t for w in ['marketing','seo','content','copywriter','social media','brand','growth','creative','scriptwriter','editor']):
        return "Marketing & Sales"
    if any(w in t for w in ['customer','support','success','account manager']):
        return "Customer Service"
    if any(w in t for w in ['design','ux','ui','graphic','video','visual','product designer']):
        return "Design & Creative"
    if any(w in t for w in ['finance','accounting','bookkeep','payroll','accounts receivable','audit']):
        return "Finance & Accounting"
    if any(w in t for w in ['admin','virtual assistant','data entry','coordinator','operations','paralegal','recruiter','talent','hr','sourcer']):
        return "Data Entry & Admin"
    if any(w in t for w in ['ai','annotation','transcri','language','linguistic','voice record']):
        return "AI & Data Training"
    if any(w in t for w in ['sales','business dev','partnership','account exec','sdr','bdr']):
        return "Marketing & Sales"
    return default

def scrape_greenhouse():
    """Pull jobs from Greenhouse API."""
    print("\n=== Greenhouse ATS ===")
    jobs = []
    for token, default_cat in GREENHOUSE_TOKENS.items():
        url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"
        data = fetch_json(url)
        if not data:
            continue
        total = data.get("meta", {}).get("total", 0)
        job_list = data.get("jobs", [])
        sa_count = 0
        for j in job_list:
            loc = j.get("location", {}).get("name", "")
            if not is_sa_locale(loc):
                continue
            sa_count += 1
            jobs.append({
                "title": j["title"][:100],
                "company": j.get("company_name", token),
                "logo": j.get("company_name", token)[:2].upper(),
                "location": loc,
                "type": "Full-time",
                "salary": "Not disclosed",
                "category": map_category(j["title"], default_cat),
                "tags": [],
                "posted": str(j.get("updated_at", ""))[:10],
                "desc": j.get("content", "")[:200].replace("\\u0026lt;","<").replace("\\u0026gt;",">").replace("\\u0026amp;","&"),
                "apply_url": j.get("absolute_url", ""),
                "source": f"greenhouse.io/{token}",
                "sa_accessible": True,
            })
        print(f"  {token}: {total} total, {sa_count} SA-accessible")
    return jobs

def scrape_lever():
    """Pull jobs from Lever JSON API."""
    print("\n=== Lever ATS ===")
    jobs = []
    for company, instance in LEVER_COMPANIES:
        try:
            api_host = "api.lever.co" if instance == "default" else f"api.{instance}.lever.co"
            url = f"https://{api_host}/v0/postings/{company}?mode=json"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=20) as r:
                data = json.loads(r.read())
            
            print(f"  {company}: {len(data)} total jobs")
            
            # Filter for SA-accessible jobs
            sa_count = 0
            for j in data:
                cats = j.get('categories', {})
                loc = cats.get('location', '')
                if not is_sa_locale(loc):
                    continue
                
                # Prioritize recently posted
                sa_count += 1
                jobs.append({
                    "title": j.get('text', '')[:100],
                    "company": company,
                    "logo": company[:2].upper(),
                    "location": cats.get('location', 'Remote'),
                    "type": cats.get('commitment', 'Full-time') or 'Full-time',
                    "salary": "Not disclosed",
                    "category": map_category(j.get('text', ''), cats.get('team', 'General')),
                    "tags": [],
                    "posted": str(j.get('createdAt', ''))[:10],
                    "desc": cats.get('team', '') + ' role.' if cats.get('team') else '',
                    "apply_url": j.get('hostedUrl', ''),
                    "source": f"lever.co/{company}",
                    "sa_accessible": True,
                })
            
            print(f"    SA-accessible: {sa_count}")
        except Exception as e:
            print(f"  {company}: Error - {e}")
    
    return jobs

def main():
    print(f"=== ATS Scraper — {datetime.now().strftime('%Y-%m-%d %H:%M')} ===\n")
    
    # Load existing
    with open(OUTPUT, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    existing_keys = set((j['title'].lower()[:50], j['company'].lower()) for j in data['jobs'])
    
    # Scrape sources
    all_new = []
    all_new.extend(scrape_greenhouse())
    all_new.extend(scrape_lever())
    
    # Merge
    added = 0
    for j in all_new:
        key = (j['title'].lower()[:50], j['company'].lower())
        if key not in existing_keys:
            data['jobs'].append(j)
            existing_keys.add(key)
            added += 1
    
    # Clean descriptions (remove HTML tags)
    for j in data['jobs']:
        if j.get('desc'):
            j['desc'] = re.sub(r'<[^>]+>', ' ', j['desc'])[:200].strip()
    
    # Stats
    cats = {}
    for j in data['jobs']:
        cats[j['category']] = cats.get(j['category'], 0) + 1
    
    data['job_count'] = len(data['jobs'])
    data['categories'] = [{'name':k,'slug':k.lower().replace(' & ','-').replace(' ','-'),'count':v} for k,v in sorted(cats.items())]
    
    with open(OUTPUT, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"\n=== DONE ===")
    print(f"Added {added} new jobs. Total: {data['job_count']}")
    for k,v in sorted(cats.items(), key=lambda x:-x[1]):
        print(f"  {k}: {v}")

if __name__ == "__main__":
    main()
