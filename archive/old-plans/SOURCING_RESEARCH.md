# SA Remote Jobs Board — Sourcing Research
## How big job boards get thousands of jobs — and how we can too

---

## The 4 Methods (from industry research)

### 1. XML/JSON Publisher Feeds (how Indeed got started)
Job aggregators like Jooble, Adzuna, Appcast, Talent.com publish structured feeds of millions of jobs. You sign up as an affiliate/publisher, integrate their XML/JSON feed, and instantly have thousands of listings. They pay YOU per click. No scraping needed.

### 2. Public ATS APIs (no auth, no permission needed)
Every company using Greenhouse, Lever, Ashby, Workday, Workable, or Recruitee exposes their jobs as public JSON. Exact endpoints:

| ATS | API Endpoint |
|-----|-------------|
| Greenhouse | `GET https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true` |
| Lever | `GET https://api.lever.co/v0/postings/{site}?mode=json` |
| Ashby | `GET https://api.ashbyhq.com/posting-api/job-board/{name}?includeCompensation=true` |
| Workable | `GET https://{company}.workable.com/api/v3/jobs` |

### 3. Paid Unified APIs (30+ sources, one endpoint)
Services that already aggregate from everywhere:
- **JobsPipe** — Free tier (100 credits/month), 30+ ATS sources, country-filterable JSON
- **LoopCV** — 30+ sources (Greenhouse, Lever, Indeed, LinkedIn, Glassdoor), paid API
- **Apify** — Multi-ATS scraper, pay per use

### 4. Web Scraping (what we've been doing — doesn't scale)
Works for small volume but brittle, legally risky, high maintenance. Good for filling gaps, not as primary source.

---

## Programs Available NOW (no waiting, no approval needed)

### ✅ Adzuna API — Free tier, immediate access
- **Signup:** https://developer.adzuna.com/signup
- **SA endpoint:** `GET https://api.adzuna.com/v1/api/jobs/za/search/1?app_id={ID}&app_key={KEY}&what=remote&results_per_page=50`
- **Cost:** Free tier, CPC revenue share for commercial use
- **What you get:** SA job listings with title, company, location, salary, description, apply URL
- **Status:** Need to register with email

### ✅ Jooble Affiliate — XML feed, CPC revenue  
- **Signup:** https://jooble.org/affiliate/ (fill form, they contact you)
- **Integration:** Custom XML feed, negotiate CPC rate
- **Coverage:** Global including South Africa
- **Status:** Need to submit form

### ✅ JobsPipe — Free tier, API access
- **Signup:** https://jobspipe.dev/signup
- **API:** `POST https://api.jobspipe.dev/v1/jobs/search` with country filter
- **Free tier:** 100 credits/month
- **What you get:** Normalized JSON from 30+ ATS sources (Greenhouse, Lever, Workday, etc.)
- **Status:** Can sign up immediately

### ✅ Lensa Connect — Highest CPC ($0.35 avg)
- **Signup:** https://lensa.com/insights/affiliate-program/
- **Integration:** API-based
- **Open to:** All sizes
- **Status:** Apply online

### ✅ Talent.com — Self-serve API
- **Signup:** https://www.talent.com/publishers
- **Integration:** Self-serve API + XML feeds
- **Status:** Apply online

---

## SA Companies We Can Pull From Right Now (ATS APIs)

Already tested and working:
- **INFUSE** (boards-api.greenhouse.io/v1/boards/infuse/jobs) — 345 jobs, 4 SA-specific
- **ALX Africa** (boards-api.greenhouse.io/v1/boards/alxafrica/jobs) — 9 jobs
- **5CA** (boards-api.greenhouse.io/v1/boards/5ca/jobs) — 11 jobs (APAC-focused)
- **Jumo** (boards-api.greenhouse.io/v1/boards/jumo/jobs) — 0 jobs (empty)

New SA companies discovered:
- **Charlie Health** (boards.greenhouse.io/charliehealth) — hiring SA therapists
- **Lokalise** (boards.greenhouse.io/lokalise) — fully remote, global
- **Airbnb** (boards.greenhouse.io/airbnb) — remote roles, some global

---

## The Path to 1000+ Jobs

### Phase 1: Feeds (instant volume)
1. Sign up for **Adzuna** free API → pull SA remote jobs (hundreds)
2. Apply to **Jooble** affiliate → get XML feed (thousands, filtered to SA)
3. Sign up for **JobsPipe** free tier → query SA with country filter

### Phase 2: ATS API Discovery (steady growth)
4. Systematically discover SA companies on Greenhouse/Lever/Ashby
5. Query each token, extract SA-accessible jobs
6. Automate the discovery process (search for board tokens)

### Phase 3: Revenue (once we have traffic)
7. Integrate CPC backfill (Jooble, Lensa) → earn per click
8. Add resume service affiliates (TopResume, Resumeble)
9. Employer paid postings (R349/post)

---

## Revenue Projection (for reference)
- Remote OK: $266/mo → $61,000/mo in 7 years (aggregation model)
- We Work Remotely: ~$6M/year
- Japan Dev (ultra-niche): $62,000 in a single month
- Lensa CPC: avg $0.35/click → $350/mo at 1,000 clicks/mo
- Jooble CPC: negotiable per-partner
