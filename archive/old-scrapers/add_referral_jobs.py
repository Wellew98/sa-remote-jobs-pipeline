import json

with open('jobs_data.json') as f:
    d = json.load(f)

referral_jobs = [
    {'title':'AI Training Generalist','company':'Mercor','logo':'ME','location':'South Africa','type':'Contract','salary':'$30-$60/hr','category':'AI & Data Training','tags':['AI','Training'],'posted':'2026-07-31','desc':'Train frontier AI models. Review AI outputs for accuracy. Flexible remote.','apply_url':'https://t.mercor.com/238bY','source':'mercor.com (referral)','sa_accessible':True},
    {'title':'Software Engineering Reviewer','company':'Mercor','logo':'ME','location':'South Africa','type':'Contract','salary':'$40-$80/hr','category':'IT & Development','tags':['QA','Browser'],'posted':'2026-07-31','desc':'Validate browser-based AI evaluation workflows. Playwright/Selenium.','apply_url':'https://t.mercor.com/238bY','source':'mercor.com (referral)','sa_accessible':True},
    {'title':'AI Response Rater / Evaluator','company':'Mercor','logo':'ME','location':'South Africa','type':'Contract','salary':'$25-$50/hr','category':'AI & Data Training','tags':['LLM','RLHF'],'posted':'2026-07-31','desc':'Rate AI responses. Help improve LLMs through human feedback.','apply_url':'https://t.mercor.com/238bY','source':'mercor.com (referral)','sa_accessible':True},
    {'title':'AI Training Specialist','company':'Micro1','logo':'M1','location':'South Africa','type':'Contract','salary':'$20-$120/hr','category':'AI & Data Training','tags':['AI','Expert'],'posted':'2026-07-31','desc':'AI-powered platform connecting experts with AI training projects.','apply_url':'https://refer.micro1.ai/referral/jobs?referralCode=8031ecbc-88f9-442b-afd5-c6c0bbd2154b','source':'micro1.ai (referral)','sa_accessible':True},
    {'title':'AI Training & Consultation','company':'Ethos','logo':'ET','location':'South Africa','type':'Contract','salary':'$50-$200/hr','category':'AI & Data Training','tags':['AI','Consulting'],'posted':'2026-07-31','desc':'Paid AI consultations. Share expertise through AI training projects.','apply_url':'https://agent.askethos.com/refer/lv98d223gpfx','source':'askethos.com (referral)','sa_accessible':True},
    {'title':'Coding & Data Expert','company':'Vetto','logo':'VT','location':'South Africa','type':'Contract','salary':'$40-$60/hr','category':'AI & Data Training','tags':['Python','SQL'],'posted':'2026-07-31','desc':'Review technical scenarios for AI training. Python/SQL expertise.','apply_url':'https://work.vetto.ai/opportunities?referral=gSONIOFh','source':'vetto.ai (referral)','sa_accessible':True},
    {'title':'QA Expert - AI Evaluation','company':'Vetto','logo':'VT','location':'South Africa','type':'Contract','salary':'$50/hr','category':'AI & Data Training','tags':['QA','AI'],'posted':'2026-07-31','desc':'Evaluate and test AI outputs. Flexible remote work.','apply_url':'https://work.vetto.ai/opportunities?referral=gSONIOFh','source':'vetto.ai (referral)','sa_accessible':True},
    {'title':'General AI Data Annotator','company':'AfterQuery','logo':'AQ','location':'South Africa','type':'Contract','salary':'$25-$60/hr','category':'AI & Data Training','tags':['AI','Annotation'],'posted':'2026-07-31','desc':'Remote AI training role. Trusted by Google, Meta, Amazon.','apply_url':'https://experts.afterquery.com/apply?ref=JODYcTrywkdToxJjwkfh757cQP82','source':'afterquery.com (referral)','sa_accessible':True},
    {'title':'Content Writer - AI Evaluation','company':'AfterQuery','logo':'AQ','location':'South Africa','type':'Contract','salary':'$35-$50/hr','category':'Marketing & Sales','tags':['Writing','AI'],'posted':'2026-07-31','desc':'Create evaluation scenarios for AI systems.','apply_url':'https://experts.afterquery.com/apply?ref=JODYcTrywkdToxJjwkfh757cQP82','source':'afterquery.com (referral)','sa_accessible':True},
    {'title':'Subject Matter Expert','company':'SME Careers','logo':'SM','location':'South Africa','type':'Contract','salary':'$20-$100/hr','category':'AI & Data Training','tags':['Expert','AI'],'posted':'2026-07-31','desc':'SuperAnnotate expert network. Train AI in your domain.','apply_url':'https://sme.careers/apply?referral=55d78f67c2c9','source':'sme.careers (referral)','sa_accessible':True},
    {'title':'Senior Software Engineer','company':'Turing','logo':'TU','location':'South Africa','type':'Full-time','salary':'$80-$150K/yr','category':'IT & Development','tags':['Remote','US Co'],'posted':'2026-07-31','desc':'Work remotely for top US tech companies. Long-term roles.','apply_url':'https://work.turing.com','source':'turing.com (referral)','sa_accessible':True},
    {'title':'AI/ML Engineer','company':'Braintrust','logo':'BT','location':'South Africa','type':'Contract','salary':'$80-$200K/yr','category':'IT & Development','tags':['AI','ML'],'posted':'2026-07-31','desc':'Elite AI projects. Zero platform fees - keep 100% of earnings.','apply_url':'https://app.usebraintrust.com/r/welly7/','source':'braintrust.com (referral)','sa_accessible':True},
    {'title':'AI Trainer - Image/Video','company':'RemoExperts','logo':'RX','location':'South Africa','type':'Contract','salary':'$25-$45/hr','category':'AI & Data Training','tags':['Image','Video'],'posted':'2026-07-31','desc':'Train AI models with image/video annotation. Flexible schedule.','apply_url':'https://portal.rex.zone/login?inviteCode=NjljM2U0ZDFiZGU3YWY3ODI3MmY3OWNi','source':'rex.zone (referral)','sa_accessible':True},
    {'title':'LLM Evaluator','company':'RemoExperts','logo':'RX','location':'South Africa','type':'Contract','salary':'$25-$45/hr','category':'AI & Data Training','tags':['LLM','Evaluation'],'posted':'2026-07-31','desc':'Evaluate AI model outputs. Improve LLMs through structured feedback.','apply_url':'https://portal.rex.zone/login?inviteCode=NjljM2U0ZDFiZGU3YWY3ODI3MmY3OWNi','source':'rex.zone (referral)','sa_accessible':True},
]

existing = set((j['title'].lower()[:40], j['company'].lower()) for j in d['jobs'])
added = 0
for j in referral_jobs:
    if (j['title'].lower()[:40], j['company'].lower()) not in existing:
        d['jobs'].append(j)
        added += 1

d['job_count'] = len(d['jobs'])
cats = {}
for j in d['jobs']:
    cats[j['category']] = cats.get(j['category'], 0) + 1
d['categories'] = [{'name':k,'slug':k.lower().replace(' & ','-').replace(' ','-'),'count':v} for k,v in sorted(cats.items())]

with open('jobs_data.json', 'w') as f:
    json.dump(d, f, indent=2, ensure_ascii=False)

print(f'Added {added} referral jobs. Total: {d["job_count"]}')
for k,v in sorted(cats.items(), key=lambda x:-x[1]):
    print(f'  {k}: {v}')
