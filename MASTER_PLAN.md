# SA REMOTE JOBS — MASTER PLAN
**Last updated:** 2026-08-18  
**Status:** Automation shipped, supply engine working, strategic decisions locked  
**Owner:** Wellington (Reviewer), Claude (Architect), Hermes (Executor)

---

## EXECUTIVE SUMMARY

**What we're building:** A curated directory of foreign companies that demonstrably hire South Africans and pay in foreign currency, with verified job listings underneath.

**Current state (re-verified against data/jobs.db and the live site, 2026-08-18):**
- **234 published jobs, 48 companies with live jobs** (142 total company rows) — the 220/44 figure below and elsewhere in this doc was already one day stale when written; re-check before quoting either number again
- **Zero on-site or hybrid roles published** (cleaned)
- **Automation running:** daily scraping, normalisation, build to Cloudflare Pages
- **Architecture complete:** SQLite source of truth, DeepSeek v4-flash normalisation, link-health gates
- **Live site:** https://saremotejobs.co.za + mirror at sa-remote-jobs.pages.dev

**Why this matters:**
- The question nobody answers for South Africans: Will this company actually hire me? How does the money reach my account?
- Competitors (RemoWork, Remote4Africa) treat SA as a database filter, not a product
- We can go deep on one country; they cannot afford to go deep on 57

---

## PART 1: THE PRODUCT

### Core principle
**Companies lead. Jobs are the freshness layer.**

Job listings expire in weeks. "This company hires South Africans" stays true for years.

### What qualifies
**Three tiers. All require a clickable evidence URL.**

| Tier | Definition | Examples |
|---|---|---|
| **A — Proven** | Wellington's hand-curated list (`Remote hiring comps.md`), each company individually verified against its own primary sources in `COMPANIES_TIER_A.md` before being tagged Tier A. Not inferred from `kind`, job count, or what happens to already be live. | VirtuHire, RAY AI, Somewhere, Globaltize, Hire Hangar, Hire Overseas, Scalesource, Welo Data, Appen, TELUS Digital, Cherry Assistant, HireSava, Staff Scout, SupportYourApp |
| **B — Platform** | The `kind='platform'` companies — global AI-training/freelance platforms open to SA signups, kept visually separate from Tier A per Wellington's instruction | Micro1, Vetto, AfterQuery, Ethos, SME Careers, Turing, Braintrust, Mercor, RemoExperts |
| **C — Employers (default)** | Everything else — direct or Africa-facing employers with at least one live SA-eligible role, mostly arrived via `scrape_workable_search.py` keyword hits and not yet individually researched | Remote Raven, ALX Africa, INFUSE, 5CA, ISTA Personnel Solutions, and ~125 more |

**Hard rule:** No entry without a clickable evidence URL. No URL = no company.

**Operational rule (2026-08-19, `companies.tier` column, `scripts/backfill_tier.py`):**
Tier A is a closed, explicit slug list — not derived from `kind`. Existing
Tier A companies notably do NOT include Remote Raven or ALX Africa despite
being top-5-by-job-count: neither is on Wellington's curated list or in
`COMPANIES_TIER_A.md`, so both stay Tier C until individually researched.
Tier B = `kind='platform'` automatically. Tier C = everything else, default.
Adding a new Tier A company means researching it first (primary-source
fetch, verbatim evidence, real candidate application route — see
`COMPANIES_TIER_A.md`'s own method) and adding it to `backfill_tier.py`'s
`TIER_A` list — never by relabeling `kind`.

### What does NOT qualify
- South African employers (PNet, Careers24, Indeed ZA already serve them)
- Any job paid in rand only
- Any on-site or hybrid role (rules section, §RULES-3)

### Supply-sourcing priority — RESOLVED for the curated list, 2026-08-19

**The core finding, verbatim from `COMPANIES_TIER_A.md`'s 2026-08-11 research:**
*"The supply is not employers. It is intermediaries."* This has now been
acted on: every company on Wellington's hand-curated list
(`Remote hiring comps.md`) has been individually researched against primary
sources (see `COMPANIES_TIER_A.md` Round 4). Result: **15 companies verified
and added to Tier A** (VirtuHire, RAY AI, Somewhere, Globaltize, Hire
Hangar, Hire Overseas, Scalesource, Welo Data, Appen, TELUS Digital, Cherry
Assistant, HireSava, Staff Scout, SupportYourApp), **7 held back** pending
currency/eligibility confirmation or better fetch tooling (Aristo Sourcing,
Boldr, Crossover, ModSquad, Verita AI, Productive Playhouse, JobRack
proper), **12 rejected** (aggregators, no evidence found, or rand-only pay —
including a corrected mislabeling: the "Jobrack" board URL Wellington had
was actually ISTA Personnel Solutions, a separate company).

New scrapers were built for the ATS types this surfaced that the pipeline
didn't support before: `scrape_workable_company.py` (generic per-company
Workable board, generalises `scrape_virtuhire.py`), `scrape_ashby_company.py`
(new — Hire Hangar), `scrape_lever_company.py` (new — Welo Data, Appen).
Live and normalised as of 2026-08-19: Scalesource (+15 raw, 7 published),
Hire Overseas (30 raw, 14 published), Hire Hangar (72 raw, 11 published),
Welo Data (3 raw, 3 published). Appen currently has zero live SA postings
(the sampled ones from research had expired) — scraper is wired and will
pick up new ones automatically. Globaltize, TELUS Digital, Cherry
Assistant, HireSava, Staff Scout, SupportYourApp are company-profile-only
for now (no live board, blocked domain, bespoke platform, or no currently-open
SA req — see `COMPANIES_TIER_A.md` Round 4 for the per-company reason).

**Still open, not part of this pass:** the 7 held-back leads need a
headless-browser follow-up (TELUS Digital's own domain 403s every fetch;
Aristo Sourcing's and Crossover's boards are JS-rendered; JobRack proper at
jobrack.eu is Cloudflare-blocked; Verita AI's apply page is a client-side
SPA) or a currency check per posting (Aristo Sourcing, Boldr) before they
can be added. Assist World's original verdict stands unchanged — still no
confirmed candidate application route, still not published.

---

## PART 2: ARCHITECTURE

### Data flow
```
Scrape  →  raw_jobs (SQLite)  →  DeepSeek normalise  →  jobs (SQLite)
    →  link-health gate  →  build_site.py  →  static HTML  →  Cloudflare Pages
```

### Database (SQLite)
- **companies:** id, slug, name, domain, kind, referral_url, logo_path, description, sa_accepted, payment_methods, tier, created_at, updated_at
- **raw_jobs:** source, source_uid, content_hash, payload (full), scraped_at
- **jobs:** raw_job_id, company_id, slug, title, description, specialty_id, employment_type, seniority, salary (min/max/currency/period/note), salary_zar (computed), **sa_eligibility**, **sa_evidence**, apply_url, link_status, link_checked_at, posted_at, first_seen_at, last_seen_at, is_published
- **specialties:** domain, name, slug (8 domains, ~30 specialties, 5+ jobs per category page)
- **job_countries:** job_id, country (populated from explicit lists only)
- **job_skills:** job_id, skill

### SA Eligibility field (the critical one)
| Value | Meaning | Publish? | Badge |
|---|---|---|---|
| `explicit` | Text names South Africa or Africa in eligible locations | **Yes** | "Open to South Africa" |
| `global` | Text says worldwide/global remote with no country restriction | **Yes** | "Global remote — confirm eligibility" |
| `unknown` | Cannot determine from the text | **No** | — |
| `excluded` | Restricts to regions excluding SA (US-only, EU-only, etc.) | **No** | — |

**Rules for this field:**
1. Default to `unknown`, never `global` (absence of restriction ≠ eligibility)
2. Always return verbatim quote from source in `sa_evidence` — no quote, no publish
3. Title text counts as restriction (e.g., "100% Remote EU" = excluded)
4. Store all countries from explicit lists; never infer membership

### Link health (gate on every build)
- HEAD check (20-way pool, 12s timeout, Mozilla user-agent)
- 404/410 → unpublish permanently
- 403/connection error → keep published, record status
- Not seen in 30 days → unpublish (age out, don't re-date)
- **Build aborts if published count drops below 40** (prevent silent board wipe)

### Page types (all gated at 5+ published jobs per category)
- `/` — latest published, round-robin company diversity
- `/companies/` — directory (PRIMARY BROWSE)
- `/companies/{slug}` — company profile + its jobs
- `/jobs/` — all published, paginated at 50
- `/jobs/{slug}` — individual job (JobPosting JSON-LD if description > 300 chars)
- `/categories/{slug}` — 8 fixed categories
- `/guides/{slug}` — blog posts

**Deleted URL types (no rebuild):**
- `/jobs/` index — redirects to `/categories/`
- All city pages — jobs are remote, city irrelevant

---

## PART 3: CURRENT OPEN TASKS

### Priority 1: Fix data integrity (Fix 1 DONE, Fix 2–4 OPEN)

**Fix 1 — DONE:** Zero on-site jobs published (workplace_type guard enforced)

**Fix 2 — OPEN:** 59 published `global` jobs rest on ≤3 words of SA evidence; 26 with "South Africa" in text should be `explicit`, not `global`
- Action: re-classify these jobs

**Fix 3 — OPEN:** `sa_evidence` verbatim-quote check is advisory, not blocking
- Action: enforce blocking on normalisation (reject any job without quoted evidence)

**Fix 4 — OPEN:** 67 published jobs have descriptions under 300 chars (Micro1 33-35, AfterQuery 47, SME 54, etc.)
- Issue: cannot establish SA eligibility from 35 characters
- Action: re-scrape at source (Micro1, AfterQuery etc.) with full descriptions, or unpublish

**Fix 5 — OPEN:** 77 published jobs have `workplace_type = NULL` (Micro1 26, Mercor 16, ALX 11, others)
- Issue: on-site guard has never run against them
- Action: backfill or re-normalise

### Priority 2: Missing company metadata — SUBSTANTIALLY PROGRESSED 2026-08-19

**Was:** 0 of 142 companies had descriptions. **Now:** 18 do — the 4 already
written (VirtuHire, Micro1, Mercor, Remote Raven) plus the 14 new/enriched
Tier A companies from this pass (RAY AI, Somewhere, Globaltize, Hire Hangar,
Hire Overseas, Scalesource, Welo Data, Appen, TELUS Digital, Cherry
Assistant, HireSava, Staff Scout, SupportYourApp, VirtuHire re-confirmed).
Each carries the four required elements (what they are, SA evidence with
source URL, payment mechanism where evidenced, apply route) — see
`scripts/backfill_tier.py`'s `TIER_A` list for the exact text, sourced from
`COMPANIES_TIER_A.md` Round 4.

**Companies directory is now grouped by tier** (`/companies/` — Tier A /
Tier B / Tier C sections, `scripts/build_site.py`'s `build_companies_index`),
not a flat job-count sort. Tier A pages surface entry-level
(`seniority='Entry'`) roles in their own subsection above the rest.

**Still open — the unresearched Tier C long tail.** ~130 companies remain
Tier C, including Remote Raven and ALX Africa (top-5 by job count, but
deliberately NOT promoted to Tier A — neither is on Wellington's curated
list or in `COMPANIES_TIER_A.md`, so both need their own research pass
first, same standard as everything else). Weekday AI, HireHawk, Anavah
Talent, D2B, SenseOn, Circit Limited, DotActiv, and dozens more arrived
purely as `scrape_workable_search.py` keyword hits — one job each, zero
description. Still unresolved: leave them as bare Tier C listings
indefinitely, set a minimum-job-count bar for a researched page, or
something else. Wellington's call.

### Priority 3: The monetisation question (UNVERIFIED — BIGGEST RISK)

**The honest fact:** We have built a machine and verified zero revenue.

**Two paths to test (Wellington owns this):**

| Path | Question | Urgency | Expected value |
|---|---|---|---|
| **Path A — Platform referral links** | What do the 9 affiliate programmes (Micro1, Mercor, Vetto, AfterQuery, Ethos, Turing, Braintrust, SME Careers, RemoExperts) actually pay? | 2 hours to read terms | Low (many pay $0–$10/activation, with low activation rates) |
| **Path B — Agency candidate referral (unexplored)** | What will VirtuHire, Somewhere, RAY AI, Assist World pay for a placed candidate? | 1 day (Wellington emails 3 companies) | **HIGH** (placement fees >> referral-link income) |

**Status:** Path B never tested. Path A unchecked. This single answer decides whether the business works.

**Action:** Wellington calls/emails three agencies for candidate-referral rates before any other code change.

### Priority 4: Content pillar (zero articles; 2 live)

**Completed:**
- "Which AI Training Platforms Actually Accept South Africans" (pipeline data + Tier A research)
- "What Remote Work Can South Africans Actually Get in 2026" (pipeline data + Tier A research)

**Blocked from publishing:** Payment-rail articles (PayPal/Payoneer/Wise for SA) — these need Wellington's review (he has lived experience; we don't)

**Still needed:**
- "How South Africans actually get paid by international remote platforms" (pillar page)
- "What does a $15/hr AI training job actually pay you in rand, after fees?" (calculated)
- Other SA-specific guides (SARS on foreign income, tax withholds, common scams, etc.)

**Rule:** Never invent facts or figures. Cite primary sources. Wellington reviews before publish.

---

## PART 4: PIPELINE STATUS

### Supply discovery (3 routes, in order of yield)

1. **Workable public search (THE GOOD ONE)**
   - Endpoint: `https://jobs.workable.com/api/v1/jobs?query=south+africa`
   - Cursor-paginated (use `pageToken`, not `page`/`offset`/`limit`)
   - Returns full description inline, no per-job fetch needed
   - Feeds `companies.domain` and `companies.logo_path` automatically
   - Last run: 1,729 unique → 770 on-site/hybrid dropped → 959 remote stored → 674 normalised → 61 published

2. **Per-company boards (Workable, Greenhouse, Lever, Ashby, Recruitee, Teamtailor, Personio, SmartRecruiters)**
   - Reference: `scrape_virtuhire.py` (Workable example)
   - Full payloads stored in `raw_jobs`, not summaries
   - DeepSeek normalisation reads complete descriptions

3. **Remote4Africa company list (names only, no job data)**
   - `data/r4a_companies.txt` has 364 company names
   - Their job feed paywalls (anonymises as "Human Resource Services Company")
   - Use only as lead source; verify jobs from the employer's own board

### Automation (production-ready)

**Pipeline:** `update_pipeline.py` → end-to-end daily run
- Scrape → normalise (DeepSeek v4-flash) → classify → fetch logos → build → git commit+push
- Idempotent via content_hash (skips unchanged raw_jobs)
- Incremental: skips already-classified jobs, fresh logos < 7 days old
- Typical run: 2–3 min; first full run: ~5 min
- Cost: ~R0.74 per 163 jobs

**Scheduler:** Windows Task Scheduler (not cron — fits full pipeline, not 120s limit)
- Task: `SAJobsUpdate`
- Schedule: Daily at 08:00
- Logs: `logs/update.log`
- Git history is the audit trail

**DeepSeek config (in `.env`, gitignored):**
- Model: `deepseek-v4-flash`
- Endpoint: `api.deepseek.com/chat/completions`
- CRITICAL: `"thinking": {"type": "disabled"}` (v4 defaults to thinking, wastes 90% of tokens)
- JSON mode: `"response_format": {"type": "json_object"}`
- Caching: Static system prompt hits prompt cache

---

## PART 5: DECISIONS (DO NOT RELITIGATE)

1. SQLite source of truth, static HTML, Cloudflare Pages (no server needed)
2. Curated, not volume (we can't win on volume, we win on depth)
3. No SA-domestic employers (they're on PNet already)
4. Companies lead, jobs underneath (companies don't expire, jobs do)
5. Free, not paywalled (Remote4Africa proves market exists, but free is our wedge)
6. Four-state SA eligibility with verbatim evidence quote (never keyword matching)
7. DeepSeek v4-flash for normalisation (cost-effective, accurate on SA evidence)
8. **No `/jobs/` firehose index.** Replaced by company pages + categories + 30-day homepage preview
9. Homepage recent jobs = round-robin company diversity (not raw date sort)
10. Directory URLs with trailing slashes (Cloudflare serves index.html per dir)
11. Rejected: cloning RemoWork at 12K jobs, Next.js app, ATS board scraping

---

## PART 6: STANDING RULES

1. Never determine SA eligibility with keyword matching. LLM only, with verbatim quote.
2. Never publish `sa_eligibility` of `unknown` or `excluded`.
3. Never publish an on-site or hybrid role.
4. No stubs that let pipeline continue. Stop and report if unfinished.
5. Never claim anything is live without fetching it yourself.
6. Never invent a fact, figure, company or landmark.
7. No emojis on the site.
8. Back up `data/jobs.db` to `data/jobs.db.<ISO>.bak` before touching it.
9. Verify code against live database + live site, not summaries.
10. Verify UI/graphics with real browser screenshot before done.
11. When Wellington says stop, stop.

---

## PART 7: WHO DOES WHAT

| Task | Owner | Notes |
|---|---|---|
| Review monetisation answers (Path B) | Wellington | 1 day, highest value |
| Approve company descriptions, payment rails, SA evidence | Wellington | Final gate before publish |
| Company research + description writing | Claude | Tier A first (VirtuHire, Micro1, Mercor, Remote Raven, ALX) |
| Code implementation (scrapers, normalisation, builders) | Hermes | All technical work |
| Reviewer/final sign-off | Wellington | All major changes |

---

## PART 8: SUCCESS METRICS

### 3 months
- 40–80 verified jobs live, zero dead links, zero on-site
- 10–15 company pages with real evidence
- 5 payment/tax articles published
- Referral terms for all 9 platforms documented
- Answers from 3+ agencies on candidate-referral fees
- **First rand earned** (any amount — proves a channel exists)

### 12 months
- 3,000–8,000 monthly visitors (organic on SA queries)
- Rank for "does [platform] pay south africans" questions
- R5,000–R15,000/month across two channels
- Reddit presence without getting banned
- A defensible reason people return (not search again)

### 3 years (ambitious)
- Default place a South African looks for international remote work
- Agencies paying for candidate flow as routine channel
- R50,000+/month
- Company dataset is the asset (not job listings)

---

## PART 9: KNOWN FAILURE MODES

1. **Abandonment.** This board has rotted twice in 6 weeks. It dies from neglect, not competition.
2. **Referral programmes pay nothing.** Path A collapses; Path B becomes mandatory.
3. **Content never gets written.** Tech is solved. Moat is entirely in content nobody else will write, and it takes sustained effort.
4. **Remote4Africa adds SA depth.** They could, cheaply. Our lead is only as deep as what we publish.

---

## PART 10: FILES REFERENCE

### Live production code
- `update_pipeline.py` — daily end-to-end run
- `scrape_workable_search.py` — Workable public search (supply engine)
- `normalise_jobs.py` — DeepSeek normaliser (source-generic, `--source`/`--limit`/`--dry-run`)
- `classify_categories.py` — 8-bucket taxonomy
- `fetch_logos.py` — automatic logo fetching
- `build_site.py` — static site generator
- `guides_content.py` — blog posts (POSTS list)
- `.env` — DeepSeek API key (gitignored)

### Data files
- `data/jobs.db` — SQLite source of truth
- `data/r4a_companies.txt` — 364 Remote4Africa company names (lead source)
- `data/ats_candidates.csv` — 85 discovered boards (reference)

### Reference (read for context, not active)
- **`Remote hiring comps.md` — Wellington's own hand-curated priority list of companies to pursue. Primary source, at repo root, not archive material.**
- `COMPANIES_TIER_A.md` — **the supply-sourcing priority list**: Claude's research verifying/writing up a subset of names from `Remote hiring comps.md` (RAY AI, Somewhere, Assist World) plus VirtuHire and further leads found independently. Not just company-page content input — see Part 1's Supply-sourcing priority section.
- `REMOWORK_TEARDOWN.md` — RemoWork competitive analysis
- `REMOTE4AFRICA_TEARDOWN.md` — Remote4Africa competitive analysis
- `CLAUDE.md` — current verified state (updated manually)

### Legacy/superseded (do not edit, archive when convenient)
- `BUILD_PLAN.md`, `HERMES_BRIEF.md`, `PROJECT.md` (archive/)
- `RESTRUCTURE_SPEC.md` (executed, kept for context on URL architecture)
- `BUILD_PLAN_V2.md` (superseded by this doc)
- `SPEC_V3_CURATED.md` (superseded by this doc)
- `STRATEGY_REVIEW.md` (superseded by this doc)
- Everything in `archive/` (old plans, research inputs)
- `jobs_data.json`, `normaliser.py`, `scrapers.py`, `worldwide_companies.json` (legacy)

---

## NEXT IMMEDIATE STEPS

**This week (by priority):**

1. **Wellington:** Email 3 agencies (VirtuHire, Somewhere, RAY AI) asking what they pay for a placed candidate referral. This one answer decides the business model.
2. **Wellington:** Read the 9 platform referral programme terms (2 hours). Document what they pay.
3. **Claude:** Two distinct threads, don't conflate them — (a) write descriptions/evidence/payment methods for the top 5 *currently live* companies by job count (VirtuHire, Micro1, Mercor, Remote Raven, ALX Africa — none of these except VirtuHire are the TIER_A "intermediary" companies); (b) separately, research and source the actual TIER_A leads that were never added (RAY AI, Somewhere, Assist World, JobRack/Toloka).
4. **Hermes:** Fix Issues Fix 2–5 (re-classify global jobs, enforce evidence quotes, re-scrape thin descriptions, backfill workplace_type).
5. **Hermes:** Write company page templates + integrate into build pipeline.

**Once monetisation is confirmed, expand to:**
- Full company directory metadata
- Rest of supply discovery (Tier B expansion, discovery_ats.py improvements)
- Payment-rail content (with Wellington's review)
- Ad serving infrastructure (Priority 3 opens later)

---

## CHANGE LOG

| Date | Change | Reason |
|---|---|---|
| 2026-08-18 | Master plan created, consolidated 7 planning docs into 1 | Eliminate redundancy, provide single source of truth |
| 2026-08-18 | Corrected job/company counts (220/44 → 234/48); added a Supply-sourcing priority section restating COMPANIES_TIER_A.md's actual finding ("the supply is not employers, it is intermediaries") and its 4 unactioned verified leads (RAY AI, Somewhere, Assist World, JobRack/Toloka); flagged the 48 live companies as mostly unresearched `scrape_workable_search.py` keyword hits, not the researched target list this doc previously implied | Wellington noticed the live site didn't match this doc — on inspection the mismatch was strategic, not just stale numbers: TIER_A's actual conclusion had never been acted on or even correctly restated here |
| 2026-08-19 | Implemented tiering end-to-end: `companies.tier` column added, populated as a closed Tier A slug list (not derived from `kind`) per Wellington's correction that Tier A must be *his* curated list, individually researched. Researched all 30 previously-unresearched companies from `Remote hiring comps.md` against primary sources (`COMPANIES_TIER_A.md` Round 4) — 15 verified into Tier A, 7 held back, 12 rejected. Built 2 new ATS scrapers (Ashby, Lever) plus a generalised per-company Workable scraper; scraped and normalised 4 new sources (Scalesource re-run, Hire Overseas, Hire Hangar, Welo Data) adding 35 newly published jobs. Backfilled `jobs.seniority` for 109 previously-NULL published jobs via DeepSeek. `/companies/` now groups by tier (Tier A/B/C sections); Tier A company pages surface entry-level roles in their own subsection; homepage gained an additive "Entry-Level Roles at Verified Agencies" section | Wellington: "the companies must be grouped into the tiers we agreed... focusing more on entry level jobs in tier A" — corrected mid-implementation that Tier A means his curated list, researched company-by-company, not inferred from what's already live |
| 2026-08-19 (2nd pass) | Retired "Tier A/B/C" as visitor-facing text — Wellington reviewed the above build and rejected it: the tier system is internal shorthand, not something a job seeker should see. `companies.tier`/`backfill_tier.py` internal logic unchanged; only presentation changed. Public labels: Tier A → "Verified" (stamp badge, the only tier with a badge), Tier B → "AI Training & Freelance Platforms" (no badge), Tier C → "All Other Companies" (no badge) — kept as 3 separate sections on `/companies/`, not merged, since B and C are genuinely different listing types. Homepage spotlight now sources from Verified only (previously tier-blind job-count order). Full visual redesign of `site-output/assets/style.css` alongside the rename, per Wellington's request — new Archivo/Source Sans 3/IBM Plex Mono type system, a signature "Verified" stamp badge, featured vs. compact card treatments | Wellington, on reviewing the local build: pointed out "Tier A/B/C" was leaking into the UI as literal jargon and asked for the company-browsing UI to be redesigned around a small vetted spotlight (Somewhere-style) leading to deep-dive pages, which mostly already existed for Tier A and just needed the badge/copy fixed |

**Open, unresolved by this pass:** this doc is itself a second entry-point-shaped document sitting alongside `CLAUDE.md`, which explicitly warns against exactly that ("Four overlapping handoffs were consolidated away... the sprawl started again within a day"). Whether `MASTER_PLAN.md` (strategy) and `CLAUDE.md` (tactical state) should stay split like this, or get merged back into one file, is Wellington's call — not decided here.

