# SA Remote Jobs — Project Master Doc
# Last updated: 2026-07-31 21:00 (end of day 1)

## Goal
Clone RemoWork.life for South Africans — a curated directory of remote job platforms with real, current listings and Wellington's referral links.

## What RemoWork actually is (confirmed by studying the site)
- Directory of 311 remote-work platforms/companies across 7 categories: AI Training, Services, Microtasks, Research, Survey, Tutoring, Writing
- Most platforms are AI training / data annotation companies
- Each company has: logo, description, job count, star rating, work type
- Job detail pages have: full JD, company, category, type, location, pay, posted date
- "Apply" links redirect through `/apply-out` tracker → external platform URL with referral code
- Site is full-stack Next.js app with user accounts, AI matching, search, blog, 13 AI tools
- Monetized via affiliate/referral links + employer paid listings
- Company profiles are manually written (detailed descriptions, funding info, hiring processes)

## Wellington's existing affiliate/referral accounts
- Micro1 (referral code: 8031ecbc-88f9-442b-afd5-c6c0bbd2154b)
- Mercor
- AfterQuery
- SME Careers
- Turing
- Braintrust
- RemoExperts
- Vetto
- Ethos (Ask Ethos)

## What we BUILT today (the failed approach)
### The site
- Static HTML at saremotejobs.co.za (Cloudflare Pages via github.com/Wellew98/sa-remote-jobs)
- Built from jobs_data.json by build_site.py
- 35 HTML pages, 875 jobs at peak, now ~109 after cleaning

### The scrapers
1. **Adzuna API** — integrated, pulls SA jobs. PROBLEM: 131 jobs but many have "Est. R0" salaries, scam listings, recruiter bait
2. **Greenhouse ATS** — boards-api.greenhouse.io endpoint works. PROBLEM: US-only jobs slip through filter (Remote-USA, SF/NYC locations). Only useful for SA-specific companies (ALX Africa, INFUSE, 5CA)
3. **Lever ATS** — api.lever.co endpoint works. PROBLEM: Jobgether is the only high-volume source but jobs show company as "jobgether" with generic descriptions. Other Lever companies 404. Only ~10 working companies found out of 50+ tested.
4. **Micro1 scraper** — WORKS. web_extract pulls micro1.ai/experts/opportunities, regex extracts 285 roles, filters language-specific ones, attaches referral code. 12 SA-relevant jobs produced.

### The cron job
- ID: e6487f8b6054, runs every 3 days, builds site and pushes to git

## Why today failed (root causes)
1. **The filter is unreliable.** "Remote" keyword catches US-only jobs. Too many edge cases.
2. **ATS scraping doesn't scale.** Most Lever/Greehouse companies don't have public APIs or 404. The ones that work give US-only jobs.
3. **Adzuna quality is poor.** R0 salary estimates, scam listings, lead-gen bait.
4. **Jobgether is misleading.** Jobs aggregated from multiple sources, company shows as "jobgether", descriptions are generic.
5. **We kept going back to fix scrapers instead of following the SOURCING_RESEARCH plan.**

## What ACTUALLY works (proven today)
1. **Micro1 pattern:** web_extract on platform career page → regex parse → filter → attach referral code. Clean, real jobs with real pay.
2. **RemoWork confirms this approach:** they pull from platforms' public job pages and redirect through their tracker.

## The SOURCING_RESEARCH plan (written this morning, not followed)
- Phase 1: Sign up for API feeds (Adzuna ✓, Jooble ✗, JobsPipe ✗)
- Phase 2: Systematic ATS discovery (partially done, unreliable)
- Phase 3: Revenue via CPC backfill + employer postings

## Key facts about RemoWork's data sources (from browsing the live site)
- Apply links go to external platforms with referral codes
- Example: Micro1 job → redirects to jobs.micro1.ai/post/{id}?referralCode=57c8b9e3-...
- This proves they scrape public platform pages and add their own referral codes
- Many companies on their directory show 0 jobs — they list platforms even without current openings
- Real volume comes from maybe 20-30 platforms that have many listings

## Open questions Wellington needs to answer
- Which of his affiliate platforms actually have public job/career pages?
- Should we focus only on the 9 platforms he already has accounts with, or expand?
- Static HTML or proper Next.js app?
- SA-only or global remote with SA filter?
