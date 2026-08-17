"""
Parse RemoWork job listings from web_extract markdown output.
Extracts structured job data from the saved page.
"""

import re, json, os

INPUT_FILE = r"C:\Users\DELL\AppData\Local\hermes\cache\web\remowork.life-18e6eb727b.md"
OUTPUT_FILE = r"C:\Users\DELL\OneDrive\Desktop\Microsite\Jobs Board\jobs_data.json"

with open(INPUT_FILE, 'r', encoding='utf-8') as f:
    content = f.read()

lines = content.split('\n')
total_lines = len(lines)
print(f"Total lines: {total_lines}")

jobs = []
i = 0

while i < total_lines:
    line = lines[i].strip()
    
    # Match job heading: ### [Title](URL)
    m = re.match(r'^###\s+\[([^\]]+)\]\(([^)]+)\)$', line)
    if m:
        title = m.group(1)
        job_url = m.group(2)
        i += 1
        
        # Skip blank lines
        while i < total_lines and not lines[i].strip():
            i += 1
        
        # Optional company logo image
        company = ''
        logo_url = ''
        if i < total_lines and lines[i].strip().startswith('!['):
            logo_url = re.search(r'\(([^)]+)\)', lines[i]).group(1) if '(' in lines[i] else ''
            i += 1
            while i < total_lines and not lines[i].strip():
                i += 1
        
        # Company name
        if i < total_lines:
            cm = re.match(r'\[([^\]]+)\]\(([^)]+)\)', lines[i].strip())
            if cm:
                company = cm.group(1)
                i += 1
        
        # Skip blanks
        while i < total_lines and not lines[i].strip():
            i += 1
        
        # Category + job type
        category = ''
        job_type = ''
        if i < total_lines:
            cl = lines[i].strip()
            # Find category name from link text
            cat_m = re.search(r'\[([^\]]+)\]\([^)]+\)', cl)
            if cat_m:
                category = cat_m.group(1)
            # Job type(s)
            remaining = re.sub(r'\[([^\]]+)\]\([^)]+\)', '', cl).strip()
            if remaining:
                job_type = remaining.replace('·', '/').strip().strip('/').strip()
            i += 1
        
        # Skip blanks
        while i < total_lines and not lines[i].strip():
            i += 1
        
        # Tags
        tags = []
        if i < total_lines:
            tl = lines[i].strip()
            # Extract all [tag](url) patterns
            tag_matches = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', tl)
            tags = [t[0] for t in tag_matches]
            # Remove the "+N" count from the last tag
            if tags:
                # The line may have "+Nmore" at the end
                last_part = tl.split('+')[-1] if '+' in tl else ''
                if last_part and last_part[0].isdigit():
                    # Remove the last few tags that are actually part of the "+N" suffix
                    pass
            i += 1
        
        # Skip blanks
        while i < total_lines and not lines[i].strip():
            i += 1
        
        # Location, salary, date (lines starting with '- ')
        location = ''
        salary = ''
        date_posted = ''
        while i < total_lines and lines[i].strip().startswith('- '):
            item = lines[i].strip()[2:]
            if '$' in item or 'R' in item or 'From' in item or 'Market' in item:
                salary = item
            elif re.match(r'\w{3} \d{1,2}, \d{4}', item):
                date_posted = item
            else:
                location = item
            i += 1
        
        # Skip blanks
        while i < total_lines and not lines[i].strip():
            i += 1
        
        # Description
        desc = ''
        if i < total_lines and lines[i].strip().startswith('About the Role'):
            desc = lines[i].strip()
            i += 1
        
        # Skip blanks + View Details / Apply Now
        while i < total_lines and not lines[i].strip():
            i += 1
        
        apply_url = ''
        if i < total_lines and 'Apply Now' in lines[i]:
            am = re.search(r'\[Apply Now\]\(([^)]+)\)', lines[i])
            if am:
                apply_url = am.group(1)
            i += 1
        
        # Determine if job is SA-accessible (global remote or Africa/SA listed)
        is_sa_accessible = any(term in location.lower() for term in 
            ['south africa', 'remote (global)', 'remote (sa)', 'africa', 
             'global', 'worldwide', 'anywhere'])
        
        if title and company:
            jobs.append({
                "title": title,
                "company": company,
                "logo": company[:2].upper(),
                "location": location if location else "Remote",
                "type": job_type if job_type else "Full-time",
                "salary": salary if salary else "Not disclosed",
                "category": "AI & Data Training",
                "tags": tags[:4],
                "posted": date_posted if date_posted else "Recently",
                "desc": desc.replace('About the Role ', '')[:200] if desc else title,
                "apply_url": apply_url if apply_url else job_url,
                "source": "remowork.life",
                "sa_accessible": is_sa_accessible,
            })
    else:
        i += 1

print(f"\nParsed {len(jobs)} jobs from RemoWork")
print(f"SA-accessible: {sum(1 for j in jobs if j['sa_accessible'])}")

# Print samples
for j in jobs[:5]:
    print(f"\n  {j['title']}")
    print(f"    {j['company']} | {j['location']} | {j['salary']}")
    print(f"    Type: {j['type']} | Tags: {j['tags']}")

# Save
os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
with open(OUTPUT_FILE + '.remowork', 'w', encoding='utf-8') as f:
    json.dump(jobs, f, indent=2, ensure_ascii=False)

print(f"\nSaved to {OUTPUT_FILE}.remowork")
