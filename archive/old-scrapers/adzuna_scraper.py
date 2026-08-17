"""
Adzuna ZA scraper — pulls SA remote jobs from Adzuna API
Merges with existing job data and rebuilds site.
"""
import json, urllib.request, urllib.parse, time, os, sys

APP_ID = "a9b03c82"
APP_KEY = "6ad53e0972041791ec3303c3b393883f"
OUTPUT = r"C:\Users\DELL\OneDrive\Desktop\Microsite\Jobs Board\jobs_data.json"
PAGES = 6  # Pull 6 pages × 50 = 300 jobs
PER_PAGE = 50

def fetch_page(page, what="remote"):
    url = f"https://api.adzuna.com/v1/api/jobs/za/search/{page}?app_id={APP_ID}&app_key={APP_KEY}&results_per_page={PER_PAGE}&what={what}&content-type=application/json"
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.loads(r.read())
    except Exception as e:
        print(f"  Error page {page}: {e}")
        return None

def map_category(adzuna_cat):
    """Map Adzuna category labels to our categories."""
    cat = (adzuna_cat or "").lower()
    if any(t in cat for t in ['it','software','developer','engineering','devops','data']):
        return "IT & Development"
    if any(t in cat for t in ['marketing','sales','pr','advertising']):
        return "Marketing & Sales"
    if any(t in cat for t in ['customer','support','service']):
        return "Customer Service"
    if any(t in cat for t in ['admin','data entry','clerical','virtual']):
        return "Data Entry & Admin"
    if any(t in cat for t in ['design','creative','graphic','ux','ui']):
        return "Design & Creative"
    if any(t in cat for t in ['finance','accounting','bookkeep','payroll','audit']):
        return "Finance & Accounting"
    return "IT & Development"  # Default for unclassified

print("=== Adzuna ZA Scraper ===\n")

all_jobs = []
total_count = 0

for page in range(1, PAGES + 1):
    print(f"Fetching page {page}/{PAGES}...", end=" ")
    data = fetch_page(page)
    if not data:
        print("FAILED")
        continue
    
    count = data.get("count", 0)
    results = data.get("results", [])
    total_count = count
    print(f"{len(results)} results (total: {count})")
    
    for j in results:
        company = j.get("company", {}).get("display_name", "Unknown")
        loc = j.get("location", {}).get("display_name", "South Africa")
        cat = j.get("category", {}).get("label", "")
        salary = ""
        if j.get("salary_min"):
            salary = f"R{int(j['salary_min']):,}"
            if j.get("salary_max") and j["salary_max"] != j["salary_min"]:
                salary += f" – R{int(j['salary_max']):,}"
        if not salary and j.get("salary_is_predicted"):
            salary = f"Est. R{int(j['salary_is_predicted']):,}"
        
        # Determine SA city
        city = "Remote (Anywhere)"
        loc_lower = loc.lower()
        for c in ["Cape Town","Johannesburg","Durban","Pretoria","Port Elizabeth",
                   "East London","Bloemfontein","Stellenbosch","Centurion","Sandton",
                   "Midrand","Randburg","Somerset West","Paarl","George","Polokwane",
                   "Nelspruit","Rustenburg","Kimberley","Marshalltown"]:
            if c.lower() in loc_lower:
                city = c
                break
        
        our_cat = map_category(cat)
        
        all_jobs.append({
            "title": j.get("title", "Untitled")[:100],
            "company": company,
            "logo": company[:2].upper(),
            "location": loc,
            "type": j.get("contract_type", "Full-time") or "Full-time",
            "salary": salary or "Not disclosed",
            "salary_zar": salary or "Not disclosed",
            "category": our_cat,
            "tags": [],
            "posted": j.get("created", "")[:10],
            "desc": (j.get("description", "") or "")[:200].strip(),
            "apply_url": j.get("redirect_url", ""),
            "source": "adzuna.co.za",
            "sa_accessible": True,
        })
    
    time.sleep(0.5)  # Be nice to the API

print(f"\nPulled {len(all_jobs)} jobs from Adzuna")

# ── Load existing jobs ──
with open(OUTPUT, 'r', encoding='utf-8') as f:
    existing = json.load(f)

# ── Merge (Adzuna first, then existing as fallback) ──
seen = set()
merged = []

# Adzuna jobs first (freshest)
for j in all_jobs:
    key = (j['title'].lower().strip()[:50], j['company'].lower().strip())
    if key not in seen:
        seen.add(key)
        merged.append(j)

# Existing jobs (deduplicated)
added_existing = 0
for j in existing['jobs']:
    key = (j['title'].lower().strip()[:50], j['company'].lower().strip())
    if key not in seen:
        seen.add(key)
        merged.append(j)
        added_existing += 1

print(f"Added {added_existing} from existing sources")
print(f"Total merged: {len(merged)} jobs")

# ── Stats ──
cats = {}
cities = {}
for j in merged:
    cats[j['category']] = cats.get(j['category'], 0) + 1
    for city in ['Cape Town','Johannesburg','Durban','Pretoria','Port Elizabeth',
                  'East London','Bloemfontein','Stellenbosch']:
        if city.lower() in j['location'].lower():
            cities[city] = cities.get(city, 0) + 1
            break
    else:
        if any(t in j['location'].lower() for t in ['remote','south africa','global']):
            cities['Remote (Anywhere)'] = cities.get('Remote (Anywhere)', 0) + 1

print(f"\n=== FINAL STATS ===")
for k,v in sorted(cats.items(), key=lambda x:-x[1]):
    print(f"  {k}: {v}")
for k,v in sorted(cities.items(), key=lambda x:-x[1]):
    print(f"  {k}: {v}")

# ── Save ──
existing['jobs'] = merged
existing['job_count'] = len(merged)
existing['categories'] = [{'name':k,'slug':k.lower().replace(' & ','-').replace(' ','-'),'count':v} for k,v in sorted(cats.items())]
existing['cities'] = [{'name':k,'slug':k.lower().replace(' ','-').replace('(','').replace(')',''),'count':v} for k,v in sorted(cities.items(), key=lambda x:-x[1])]

with open(OUTPUT, 'w', encoding='utf-8') as f:
    json.dump(existing, f, indent=2, ensure_ascii=False)

print(f"\nSaved {len(merged)} jobs to {OUTPUT}")
