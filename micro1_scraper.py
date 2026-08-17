"""Micro1 scraper v2 — simpler regex that works."""
import re, json, sys, os

YOUR_CODE = '8031ecbc-88f9-442b-afd5-c6c0bbd2154b'
OUTPUT = r'C:\Users\DELL\OneDrive\Desktop\Microsite\Jobs Board\jobs_data.json'
CACHE_DIR = r'C:\Users\DELL\AppData\Local\hermes\cache\web'

# Country-specific language roles to skip
SKIP_LANGS = ['portuguese','dutch','mandarin','italian','german','arabic','czech',
    'danish','finnish','french','hindi','hungarian','indonesian','japanese','korean',
    'norwegian','polish','russian','spanish','swedish','thai','turkish','ukrainian',
    'vietnamese','telugu','tamil','cantonese','scottish','irish','lithuanian',
    'tagalog','hebrew','greek','romanian','bulgarian','croatian','serbian']

def get_content():
    if len(sys.argv) > 1:
        with open(sys.argv[1], 'r', encoding='utf-8') as f:
            return f.read()
    for fname in os.listdir(CACHE_DIR):
        if 'micro1' in fname.lower():
            with open(os.path.join(CACHE_DIR, fname), 'r', encoding='utf-8') as f:
                return f.read()
    raise FileNotFoundError('No Micro1 data found. Pass file as argument.')

content = get_content()

# Pattern: [Date...\n\n**Title**\n\n...Pay: $X/h](URL)
pattern = r'\[([A-Z][a-z]{2} \d{1,2}, \d{4}).*?\*\*(.+?)\*\*.*?Pay:?\s*(.+?)\]\(https://jobs\.micro1\.ai/post/([a-f0-9-]+)'
matches = re.findall(pattern, content, re.DOTALL)

print(f'Found {len(matches)} jobs (total on page: 285)')

jobs = []
for date, title, pay, uuid in matches:
    title = title.strip()
    if any(lang in title.lower() for lang in SKIP_LANGS):
        continue
    jobs.append({
        'title': title[:100], 'company': 'Micro1', 'logo': 'M1',
        'location': 'Remote (Global)', 'type': 'Contract',
        'salary': pay.strip(), 'category': 'AI & Data Training',
        'tags': [], 'posted': date,
        'desc': f'Micro1 AI training role. {pay.strip()}.',
        'apply_url': f'https://jobs.micro1.ai/post/{uuid}?referralCode={YOUR_CODE}',
        'source': 'micro1.ai (referral)', 'sa_accessible': True,
    })

print(f'SA-relevant (filtered): {len(jobs)}')
for j in jobs[:5]:
    print(f'  {j["title"]} | {j["salary"]}')

# Merge
with open(OUTPUT, 'r', encoding='utf-8') as f:
    data = json.load(f)
existing = set((j['title'].lower()[:50], j['company'].lower()) for j in data['jobs'])
added = 0
for j in jobs:
    if (j['title'].lower()[:50], j['company'].lower()) not in existing:
        data['jobs'].append(j)
        existing.add((j['title'].lower()[:50], j['company'].lower()))
        added += 1
data['job_count'] = len(data['jobs'])
with open(OUTPUT, 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
print(f'Added {added} new. Total site jobs: {data["job_count"]}')
