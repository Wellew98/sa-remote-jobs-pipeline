# RemoWork Clone — Detailed Build Plan
# Researched: 2026-07-31

---

## 1. REMOWORK'S ACTUAL TECH STACK (reverse-engineered)

| Layer | Technology |
|-------|-----------|
| **Server** | Node.js + Express.js |
| **Templating** | EJS (Embedded JavaScript) |
| **CSS** | Custom CSS (no framework detected, but Tailwind-like utilities) |
| **JavaScript** | Vanilla JS, modular per-page |
| **Fonts** | Inter, Inter Tight, Instrument Serif (Google Fonts) |
| **Deployment** | Vercel |
| **Database** | PostgreSQL (inferred from scale — 11K+ jobs, 311 companies, user accounts) |
| **Auth** | Custom (login/signup with email, Google OAuth) |
| **Search** | Server-side, likely PostgreSQL full-text search |
| **Caching** | Aggressive cache-busting via version timestamps on all assets |

**Key observation:** This is a traditional server-rendered multi-page app (MPA), not a single-page app. Every page is rendered on the server. This is simpler than Next.js for our use case.

---

## 2. RECOMMENDED TECH STACK FOR OUR CLONE

Given we're building for SA market with fewer resources:

### Option A: Express + EJS (exact clone) — Pros: same architecture, simple. Cons: more boilerplate
### Option B: Next.js + SQLite — Pros: faster dev, built-in routing, static + dynamic. Cons: overkill
### ✅ Option C: Static HTML + JSON (current approach, improved) — Pros: fastest, free hosting, no server. Cons: no user accounts, no search

**Recommendation:** Start with Option C (static), graduate to Option A/B when traffic justifies it. RemoWork started simple too — their v2 CSS suggests they iterated.

---

## 3. WHAT WE NEED TO BUILD (MVP — Option C)

### Data Layer
```
jobs.json → build script → static HTML pages
```

### Pages to generate:
| Page | Content |
|------|---------|
| `index.html` | Hero with search, category links, featured jobs, stats |
| `jobs.html` | Full job listing table with filters (category, location, type) |
| `job/{slug}.html` | Individual job detail page |
| `companies.html` | Company directory (grid of company cards) |
| `company/{slug}.html` | Company profile with description + their jobs |
| `categories.html` | All categories with counts |
| `category/{slug}.html` | Jobs filtered by category |
| `location/{slug}.html` | Jobs filtered by location |
| `about.html` | About page |
| `blog.html` | Blog listing |
| `blog/{slug}.html` | Individual blog post |
| `faq.html` | FAQ |
| `privacy.html`, `terms.html` | Legal pages |

### Features (client-side JS):
- Search/filter (in-memory filtering on jobs.html)
- Dark mode toggle (like RemoWork)
- Scroll animations (like RemoWork)
- Save/bookmark jobs (localStorage)

### Data Schema (jobs.json):
```json
{
  "job": {
    "id": "unique-slug",
    "title": "Job Title",
    "company": "Company Name",
    "company_slug": "company-name",
    "company_logo": "/img/company-name.png",
    "category": "AI & Data Training",
    "location": "Remote (Global)",
    "location_type": "global", 
    "type": "Contract",
    "pay": "$40-120/hr",
    "pay_zar": "R720-2160/hr",
    "posted": "2026-07-31",
    "description": "Full job description...",
    "skills": ["Python", "AI"],
    "apply_url": "https://platform.com/job/123?ref=YOURCODE",
    "source": "micro1.ai",
    "verified": true
  }
}
```

---

## 4. JOB SOURCING STRATEGY (what we can actually do)

### Tier 1: Platforms Wellington has affiliate accounts with
| Platform | Public Job Page | Scrapable? | Referral Code | 
|----------|----------------|------------|---------------|
| Micro1 | micro1.ai/experts/opportunities | ✅ Yes (285 roles) | 8031ecbc-... |
| Mercor | ? | Need to check | ? |
| AfterQuery | ? | Need to check | ? |
| SME Careers | ? | Need to check | ? |
| Turing | ? | Need to check | ? |
| Braintrust | ? | Need to check | ? |
| RemoExperts | ? | Need to check | ? |
| Vetto | ? | Need to check | ? |
| Ethos | ? | Need to check | ? |

### Tier 2: Platforms from RemoWork's directory we could join
Alignerr, Mindrift, Outlier, Prolific, Toloka, DataAnnotation.tech, Welocalize — all have public job/career pages.

### Tier 3: Aggregator feeds
- Jobgether (Lever API — 4,756 jobs but generic descriptions, company shows as "jobgether")
- Adzuna API (SA jobs but quality issues)

### Sourcing process per platform:
1. Find public job/career page URL
2. Check if it's accessible without login
3. Extract job data (title, description, pay, location, apply URL)
4. Attach Wellington's referral code to apply URL
5. Write scraper script
6. Run daily via cron

---

## 5. SOURCES FROM THE INTERNET

### Open-source job board projects to study:
- `github.com/lukasz-madon/awesome-remote-job` — massive curated list of remote job resources
- `github.com/remoteintech/remote-jobs` — list of remote-friendly companies
- `github.com/andrerpena/remoted` — source code for remoted.io (Express + EJS job board)
- `github.com/timqian/open-source-jobs` — open source job listing format

### Job sourcing APIs:
- Lever API: `api.lever.co/v0/postings/{company}?mode=json` (public, no auth)
- Greenhouse API: `boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true` (public, no auth)
- Ashby API: `api.ashbyhq.com/posting-api/job-board/{name}` (public, no auth)

### Design inspiration:
- RemoWork.life — the actual reference site
- RemoteOK.com — similar aggregator, simpler design
- WeWorkRemotely.com — the gold standard for remote job boards

---

## 6. BUILD PLAN (in order)

### Week 1: Data Foundation
1. Audit all 9 affiliate platforms — which have public job pages?
2. Build scraper for each working platform
3. Create clean jobs.json with real data
4. Write company profiles (markdown, one per platform)

### Week 2: Site Build
1. Design system (dark theme, green accent, Inter font)
2. Build page templates (EJS or static HTML)
3. Build script that generates all pages from jobs.json
4. Deploy to Cloudflare Pages (free)

### Week 3: Polish
1. Search/filter functionality
2. Dark mode toggle
3. SEO (meta tags, sitemap, schema)
4. Analytics

### Week 4+: Growth
1. Join 5-10 more affiliate platforms
2. Add blog content for SEO
3. Email capture / newsletter
4. If traffic is good → upgrade to Express + database
