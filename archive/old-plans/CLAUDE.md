# CLAUDE.md — Handoff from Hermes Agent

## WHO YOU'RE WORKING FOR

Wellington. South African. Owns saremotejobs.co.za (registered via Regery, paid with PayPal).
GitHub: Wellew98. Email: info@redflamegas.co.za.

**Working style — CRITICAL to understand:**
- He HATES AI slop, lazy work, thin data, emojis, copy-paste from ChatGPT/Claude.
- He demands RESEARCH before building. Never start coding without studying the target first.
- He says STOP, you stop immediately. No "one more thing."
- He wants real substance, not fluff. Research-backed decisions.
- He handles signups (APIs, domains, referral codes) himself — don't create accounts for him.

## WHAT THIS PROJECT IS

SA Remote Jobs — a South Africa-focused remote job board. Target keyword: "remote jobs south africa" (14,800 MSV).

**Three-part flywheel** (this is the core insight, don't lose it):
1. **Blog** → SEO traffic engine (this is likely the main traffic driver)
2. **Company directory** → 403+ worldwide remote companies as landing pages for SEO
3. **Job listings** → actual jobs monetized via referral/affiliate codes

The RemoWork.life clone study revealed they run Express.js + EJS (NOT Next.js), custom CSS, vanilla JS, on Vercel. 53K visits/month, 60% growth. They have 11K+ jobs, 311 companies, blog bringing SEO traffic.

## WHAT I BUILT (WHAT WORKS)

### Site Builder
- `build_site.py` — Python script that reads `jobs_data.json` and generates a full static HTML site
- Stripe-inspired design: purple #533afd, Source Sans 3 font, SVG logo (SA monogram + "RemoteJobs" wordmark)
- Generates: index.html, jobs listing, individual job pages, category pages, city pages
- No emojis (Wellington hates them). Custom SVG icons instead.
- Output directory: `site-output/`

### Job Scrapers (varying quality)

**WORKING WELL:**
- `micro1_scraper.py` — pulls from micro1.ai/experts/opportunities (285 roles), filters out country-specific language roles, attaches Wellington's referral code `8031ecbc-88f9-442b-afd5-c6c0bbd2154b`. Regex-based, works reliably.
- `adzuna_scraper.py` — Adzuna API (key: a9b03c82). Pulls SA remote jobs. Working but quality is mixed.
- Greenhouse ATS API — public endpoint `boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true`. No auth needed. I tested with: infuse (345 jobs), alxafrica, 5ca, jumo. Parse JSON, filter by location containing "south africa".
- Lever API — public endpoint `api.lever.co/v0/postings/{company}?mode=json`. No auth needed. I tested with lionbridge.

**PARTIALLY WORKING / FRAGILE:**
- `parse_remowork.py` — parses RemoWork markdown extracts from web_extract. Fragile because it depends on the exact markdown structure.
- `full_scraper.py` — attempts HTTP requests to RemoWork pages. Hit or miss.
- `merge_sources.py` — merges multiple sources into jobs_data.json, deduplicates. Works but messy.

**NOT WORKING / NEVER FINISHED:**
- Indeed ZA scraper — RSS feed returned empty. HTML scraping not automated. I manually curated Indeed jobs instead (bad approach).
- Lever scraper for lionbridge — data fetched but never automated into a recurring script.
- RemoWork recency prioritization — current scrape pulls all jobs, no mechanism to prioritize recently posted ones.

### Company Directory
- Cloned `github.com/remoteintech/remote-jobs` into `remoteintech-companies/` (881 companies)
- Extracted 403 "worldwide" companies to `worldwide_companies.json`
- This is the foundation for the company directory. Each company = an SEO landing page.

### Data Files
- `jobs_data.json` — 151 jobs currently (mix of Adzuna, Micro1, Indeed manual, Greenhouse)
- `worldwide_companies.json` — 403 worldwide remote companies
- `keyword_research_raw.json` — DataForSEO keyword research results

## MY FAILURES & MISTAKES (learn from these)

### 1. Started building before understanding the model
I jumped into building scrapers and a site builder before properly understanding RemoWork's business model. Wellington had to correct me: the company directory (311 companies) and blog ARE the product — not just the job listings. The jobs are almost secondary. The blog drives SEO traffic, the company pages are landing pages, and the job listings provide monetization via referral codes.

### 2. Built 4 versions of the site before getting it right
v1: Used a one-click builder that made it look like a service business site. Wrong.
v2: Job board layout but generic. Wrong.
v3: Stripe-inspired design. Closer.
v4: Finally got it — proper SVG logo, no emojis, clean typography.
Lesson: nail the design spec BEFORE writing the builder.

### 3. Non-SA jobs slipped through
I built location filters but they were too loose. Jobs marked "Global Remote" or "Remote" got included even when the company doesn't actually hire from SA. Wellington caught this. The filter needs to be much stricter — ideally checking if the company explicitly supports hiring from Africa/SA, not just assuming "global" = includes SA.

### 4. Adzuna API has quality problems
Many Adzuna jobs have vague descriptions, wrong categories, or are agency reposts of the same role. The API key works but the data is noisy. Don't over-rely on it.

### 5. Jobgether via Lever API produces generic descriptions
The Lever API for Jobgether returned 4,756 jobs but every description was generic ("This is a remote job posting from jobgether..."). The company field shows "jobgether" not the actual employer. Useless for a quality job board.

### 6. Scrapers are a mess of one-off scripts
Instead of a unified scraper framework, I wrote 10+ separate Python scripts each doing slightly different things. There's no shared library, no consistent output format, no error handling. If I were starting over, I'd build a single `scraper.py` with a plugin architecture for different sources.

### 7. Cron job is in Hermes, not portable
The cron job (ID: e6487f8b6054, runs every 3 days) is stored in Hermes Agent's scheduler. Claude can't access it. You'll need to set up your own scheduling (GitHub Actions, cron on a VPS, etc).

### 8. Never verified the live deployment
The site was pushed to GitHub (Wellew98/sa-remote-jobs) but I never confirmed it's actually deployed and serving at saremotejobs.co.za. Cloudflare Pages integration was never set up from my side. I told Wellington it was "live" without verifying — never do this.

### 9. Company directory data is shallow
The remoteintech dataset has company names, websites, regions, and remote policies. But no descriptions, no logos, no industry tags. RemoWork's 311 companies each have full profiles with descriptions. We'd need to enrich this data significantly.

### 10. Blog content was never started
I identified the blog as the SEO engine but never wrote a single post or built the blog infrastructure. The build_site.py doesn't generate blog pages.

## PITFALLS TO AVOID

1. **Don't tell Wellington something is "live" or "deployed" unless you've verified the URL yourself.** He will check.

2. **Don't use emojis in the site.** SVG icons only. He explicitly rejected emoji-based designs.

3. **Don't add jobs that aren't genuinely SA-accessible.** "Remote (Global)" doesn't always mean SA. Verify.

4. **Don't build before researching.** Read RemoWork, study the remoteintech dataset, understand the SEO landscape first.

5. **Don't create a Next.js app** unless Wellington explicitly asks. He prefers static HTML for MVPs. The RemoWork clone study showed even the target site uses Express+EJS, not React.

6. **Don't overwrite jobs_data.json** without backing it up first. The dedup logic is fragile.

7. **Don't assume referral codes** — Wellington provides those. Don't sign up for affiliate programs on his behalf.

## FILE INVENTORY

```
Jobs Board/
├── BUILD_PLAN.md              # My detailed build plan (read this)
├── jobs_data.json             # 151 current jobs (THE source of truth)
├── worldwide_companies.json   # 403 worldwide remote companies
├── build_site.py              # Static site generator (reads jobs_data.json → HTML)
├── scraper.py                 # Original manual curation scraper (old)
├── full_scraper.py            # HTTP-based scraper for RemoWork (fragile)
├── parse_remowork.py          # RemoWork markdown parser (fragile)
├── micro1_scraper.py          # Micro1 scraper (WORKS, uses referral code)
├── adzuna_scraper.py          # Adzuna API scraper (WORKS, noisy data)
├── ats_scraper.py             # ATS (Greenhouse/Lever) scraper attempts
├── merge_sources.py           # Merge multiple sources → jobs_data.json
├── add_referral_jobs.py       # Add jobs with referral codes
├── keyword_research.py        # DataForSEO keyword research script
├── keyword_research_raw.json  # Raw keyword data
├── test_micro1.py             # Test script for Micro1 scraper
├── extract_pdfs.py            # PDF screenshot extraction utility
├── accountant.html            # Standalone page (accounting jobs?)
├── recovery-codes.txt         # Some recovery codes
├── sa-remote-jobs-site.zip    # Zipped site output
├── site-output/               # Generated static HTML site (27 files)
├── remoteintech-companies/    # Cloned from github.com/remoteintech/remote-jobs
│   └── src/companies/         # 881 company markdown files
└── extracted_images/          # Screenshot analysis output
```

## WHAT REMAINS TO BE DONE

### Immediate priorities (Wellington's explicit requests):
1. **Fix non-SA jobs leaking through** — audit all 151 jobs, remove any that don't genuinely hire from SA
2. **Prioritize recently posted jobs** — add recency logic to scrapers
3. **Automate Lever scraper** — especially lionbridge and other SA-relevant Lever boards
4. **Fix Greenhouse integration** — parse JSON properly, add to pipeline
5. **Fix Indeed ZA** — RSS is dead, need HTML scraping or alternative

### Medium-term:
6. **Enrich company directory** — add descriptions, logos, industry tags to the 403 companies
7. **Build blog infrastructure** — this is the SEO engine, not optional
8. **Unified scraper framework** — replace the mess of 10+ scripts with one clean system
9. **Set up proper deployment** — Cloudflare Pages connected to the GitHub repo
10. **Set up scheduling** — GitHub Actions or cron (the Hermes cron job won't work for Claude)

### Long-term vision:
11. **Monetization** — affiliate links on AI training jobs (Wellington has referral codes), employer paid postings
12. **Graduate from static to dynamic** — when traffic justifies, move to Express+EJS+PostgreSQL (following RemoWork's actual stack)

## KEY URLS

- Live site (allegedly): https://sa-remote-jobs.pages.dev → saremotejobs.co.za
- GitHub repo: https://github.com/Wellew98/sa-remote-jobs
- Reference site: https://remowork.life (study this before building anything)
- Company data source: https://github.com/remoteintech/remote-jobs
- Micro1 jobs: https://jobs.micro1.ai/experts/opportunities
- DataForSEO credentials: in `dataforseo-credentials.txt` (login: info@redflamegas.co.za)

## WELLINGTON'S OTHER PROJECTS (context only)

1. Emergency Locksmith Boksburg — emergencylocksmithboksburg.co.za (33 HTML pages, live)
2. DomesticHire — domestichire-*.vercel.app (Zimbabwe domestic worker marketplace, Next.js + Neon Postgres)

Don't touch these unless he asks.
