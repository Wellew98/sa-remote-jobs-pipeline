"""Parse Micro1 opportunities page and output jobs with referral links."""
import re, json

# Read from the web_extract output
content = open(r'C:\Users\DELL\AppData\Local\hermes\cache\web\www.micro1.ai-448245a236.md', 'r', encoding='utf-8').read()

# Parse: [date\n\n**Title**\n\n...\n\nPay: $X-Y/h](URL)
pattern = r'\[([^\]]+?)\n\n\*\*([^*]+)\*\*\n\n([^\[]+?)\n\nPay: ([^\]]+)\]\(https://jobs\.micro1\.ai/post/([^?]+)'
matches = re.findall(pattern, content)

YOUR_CODE = '8031ecbc-88f9-442b-afd5-c6c0bbd2154b'
print(f'Found {len(matches)} jobs\n')
for i, (date, title, skills_raw, pay, uuid) in enumerate(matches[:8]):
    title = title.strip()
    skills = [s.strip() for s in skills_raw.replace('Required skills','').split('\n') if s.strip()]
    skills_clean = [s for s in skills if len(s) > 2 and s != 'Required']
    print(f'{i+1}. {title}')
    print(f'   Date: {date.strip()}')
    print(f'   Pay: {pay.strip()}')
    print(f'   Apply: https://jobs.micro1.ai/post/{uuid}?referralCode={YOUR_CODE}')
    print()
