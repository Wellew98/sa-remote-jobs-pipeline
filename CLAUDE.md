# CLAUDE.md — THE ENTRY POINT
# Single handoff file. Updated 2026-08-12 (evening — after restructure + automation).
# Everything here was verified against data/jobs.db and the live site, not taken on trust.
# archive/ is DEAD. Do not read it, do not act on it.

## WHO YOU'RE WORKING FOR

Wellington. South African. Owns saremotejobs.co.za (registered via Regery, paid
with PayPal). GitHub: Wellew98. Email: info@redflamegas.co.za.

**Working style:**

- Hates AI slop, padding, emojis, thin data, and being told things are done when they are not.
- Demands research before building. Study the target first.
- Says STOP, you stop. No "one more thing."
- Will say "we're going in circles" when you over-plan. He is usually right. Bias toward building.
- He is the reviewer, not a developer. Do not send him into a terminal — he struggled with PowerShell env vars. Do the work yourself.
- Handles his own signups, API keys and referral codes. Never sign him up for anything.
- Reviews jobs on the live website, not in markdown files. He checks with his eyes — verify UI changes with a real browser screenshot before claiming done.

**Division of labour:** Claude plans, researches, makes judgement calls. Hermes
(separate agent, same folder) executes code. Wellington reviews.

## WHAT THIS PROJECT IS

**A curated directory of foreign companies that demonstrably hire South Africans
and pay in foreign currency — with their current openings underneath.**

Effectively a South-Africa-specific RemoWork.life / Remote4Africa. Don't
reinvent the wheel: copy the proven shape, make the content South African.

## VERIFIED STATE (2026-08-13 night — SUPPLY ENGINE SHIPPED)
# Every number below was checked against data/jobs.db and a live fetch of the
# site on 2026-08-13. Do not trust a summary; re-verify before acting.

**Live:** https://saremotejobs.co.za — 200. Mirror at sa-remote-jobs.pages.dev.
Repo `Wellew98/sa-remote-jobs`, branch `master`, Cloudflare Pages auto-deploys
from `site-output/` (which is its own git repo).

**Database:** `data/jobs.db` (SQLite, source of truth). **220 published jobs,
44 companies with published jobs** (123 company rows total, the rest have no
live roles). 965 job rows, 1,247 raw_jobs. `jobs_data.json` is legacy — do not
extend it.

Movement this session: 189 → 220 published, 14 → 44 companies.

**Site structure (URL map, all live):**

```
/                        Homepage: companies → recent jobs (30-day window) → guides → categories
/companies/              Directory (44 companies). PRIMARY BROWSE.
/companies/{slug}/       Company page + its jobs
/categories/{slug}/      8 fixed categories (9 published jobs still NULL)
/guides/                 Blog (2 posts live)
/guides/{slug}/
/jobs/{slug}/            Individual job pages — JobPosting JSON-LD on >300-char descriptions
/about/ /faq/ /contact/ /privacy/ /terms/ /disclaimer/
404.html · robots.txt · sitemap.xml (281 URLs) · _redirects
```

**Published mix (2026-08-13):** explicit 138 / global 82. Categories:
ai-data-training 46, software-it 31, admin-virtual-assistance 29,
finance-accounting 24, sales-business-development 23, marketing-content 23,
design-creative 18, customer-support 17, NULL 9.

**Biggest companies:** VirtuHire 82, Micro1 26, Mercor 16, Remote Raven 14,
ALX Africa 11.

**Gone:** `/jobs/` index (Wellington: firehose — redirects to `/categories/`),
all city pages, all SA-domestic employers, all Adzuna jobs (junk), 68
zero-job companies purged, Anchorage/Datadog/Lyft/Toptal/Charlie Health.

**Blog is live** (2 posts in `guides_content.py`): "Which AI Training
Platforms Actually Accept South Africans" and "What Remote Work Can South
Africans Actually Get in 2026". Both written from pipeline data + Tier A
research. Payment-rail articles (PayPal/Payoneer/Wise) deliberately NOT
written — they need Wellington's review first (he has lived experience).

**Working:**

- 188 jobs, 0 dead links (link health gate HEAD-checks on every build, aborts <40)
- JobPosting JSON-LD gated at >300-char descriptions
- DeepSeek v4-flash normalisation, thinking disabled, ~$0.019/106 jobs
- 8-bucket category taxonomy (DeepSeek-classified, 9 NULL tolerated)
- Real company logos: `fetch_logos.py` downloads best-available logos at build
  time to `site-output/assets/logos/`. 11 high-res, 3 small-native (VirtuHire,
  Lionbridge, SME Careers — no better source exists). NEVER go back to Google
  favicon service at runtime: it returns 16px sources that upscale to blur.
- Cache-busting: CSS/JS linked as `style.css?v=<timestamp>` — Cloudflare caches
  assets aggressively; without this, UI fixes never reach browsers.
- Homepage "Latest Remote Jobs": 30-day window, round-robin across companies
  (max 12, one card per company per pass) — a single big scrape must not
  dominate the preview. Wellington demanded this explicitly.

## AUTOMATION (NEW)

**`update_pipeline.py`** — end-to-end: scrape_virtuhire → normalise (DeepSeek)
→ classify_categories → fetch_logos → build_site → git commit+push
site-output. Idempotent via content_hash + normalised_hash. Incremental:
skips unchanged raw_jobs, already-classified jobs, and fresh logos (<7 days).
Routine runs take ~2-3 min; first full run ~5 min.
Usage: `python update_pipeline.py [--skip-push]`

**Scheduler: Windows Task Scheduler** (NOT Hermes cron — its ~120s script
limit can't fit the pipeline). Task `SAJobsUpdate` runs
`run_update.bat` daily at 08:00, logs to `logs/update.log`.
Runs whenever the PC is on; if the PC is off at 8am, the missed run is not
recovered (schtasks has no catch-up) — check the log/git history to see what
actually ran. Hermes does NOT need to be open.

**DeepSeek key:** in `.env` (gitignored) as DEEPSEEK_API_KEY. update_pipeline.py
loads .env itself; no exported env needed.

**Unicode pitfall (already burned):** Windows console is cp1252 — any `✓`/`✗`
in print() crashes scripts run by Task Scheduler. All pipeline scripts are
ASCII-only in prints now, and run_update.bat sets PYTHONUTF8=1. Don't
re-introduce unicode chars in print statements.

**Git history is the audit trail:** Auto-update commits in site-output show
what the scheduler actually did. The 08:00 run on 2026-08-13 crashed on the
unicode bug and pushed nothing — verify with `git log`, not assumptions.

## PIPELINE

```
scrape_virtuhire.py → raw_jobs (SQLite) → normalise_virtuhire.py (DeepSeek) → jobs (SQLite)
       → classify_categories.py → fetch_logos.py → build_site.py → site-output/ → git push → Cloudflare
```

**Workable boards (the reference pattern, `scrape_virtuhire.py`):**

1. `apply.workable.com/api/v1/widget/accounts/{company}` for listings
2. `apply.workable.com/api/v1/accounts/{company}/jobs/{shortcode}` per job for the full description
3. Store the complete payload in `raw_jobs`
4. Run `normalise_virtuhire.py`
5. Every `sa_evidence` quote must appear verbatim in the source text

To add another Workable company: change the slug in `scrape_virtuhire.py` and run.

**DeepSeek normalisation:**

- Model `deepseek-v4-flash` at `api.deepseek.com/chat/completions`
- CRITICAL: `"thinking": {"type": "disabled"}` — v4 defaults to thinking, 90% of tokens wasted
- `"response_format": {"type": "json_object"}`
- Static system prompt hits the prompt cache. ~R0.74 per 163 jobs — never skip it to save money.

**Known data quirks:**

- **Workable search API returns the same job under multiple IDs** (reposts per
  region/team). 111 duplicate rows (same company + same normalised title) were
  unpublished on 2026-08-13 — the 20x "B2B Advertising Sales and Account
  Manager" from one company was the worst. Dedupe must run after every
  workable_search normalisation or the duplicates come back.
- Greenhouse descriptions are stored double-encoded (entities inside entities).
  `build_site.py` unescapes+strips tags twice. If you touch description
  rendering, keep that or cards show `&lt;div class="content-intro"&gt;` garbage.
- Mercor shortlink `t.mercor.com/xBfhK` HEAD-returns 404 (JS redirect). Use the
  direct URL in the DB: `work.mercor.com/?referralCode=8f563416-2185-3721-d5f2-b427ce4092fb`
- **`jobs.workable.com/view/...` 404s on HEAD but serves GET.** The link-health
  checker now falls back to GET on HEAD 404/410/405/501. Do not regress to
  HEAD-only or every Workable-search job page silently drops.
- The link-health gate treats real 404/410 as dead, 403/conn-errors as alive-but-flagged.

**Normalisation is now source-generalised:** `normalise_jobs.py` takes
`--source`/`--limit`/`--dry-run`; `normalise_virtuhire.py` is a thin wrapper.
Per-job company lookup uses `scrape_workable_search.slugify` imported directly —
if you change that slugify, company lookups break silently. Job slugs use the
legacy rule (lowercased uid) so live VirtuHire URLs stay byte-identical.
`workable_search` runs apply the §0a prefilter (skip rows with no SA/worldwide
wording — they can only normalise to `unknown`).

**Referral links in the DB:**

| Platform | URL |
|---|---|
| Mercor | `https://work.mercor.com/?referralCode=8f563416-2185-3721-d5f2-b427ce4092fb` |
| Micro1 | `https://jobs.micro1.ai/post/{uuid}?referralCode=8031ecbc-88f9-442b-afd5-c6c0bbd2154b` |
| Vetto | `https://work.vetto.ai/opportunities?referral=gSONIOFh` |
| SME Careers | `https://sme.careers/apply?referral=55d78f67c2c9` |

AfterQuery, Turing, Braintrust, Ethos, RemoExperts — codes confirmed active, not yet in the DB.

## SUPPLY DISCOVERY — HOW WE FIND COMPANIES NOW

Three routes, learned the hard way on 2026-08-13. Use them in this order.

**1. `scrape_workable_search.py` — THE GOOD ONE. Start here.**
Workable publishes a PUBLIC search across ALL its customers. One endpoint beats
every per-company approach:

```
https://jobs.workable.com/api/v1/jobs?query=south+africa
```

- **Cursor pagination via `&pageToken=<nextPageToken>`.** `&page=`, `&offset=`,
  `&per_page=`, `&size=`, `&from=` are ALL silently ignored (identical 20 rows
  every time); `&limit=` returns HTTP 400. Get this wrong and it caps at 20 rows
  per query while looking like it works. This cost an hour — do not rediscover it.
- Returns the FULL description inline, so no per-job second fetch (unlike
  `scrape_virtuhire.py`, which needs two calls per job).
- Payload carries `workplace` (remote/hybrid/on_site), `company.title`,
  `company.website`, `company.image`, `location.*`, `url`.
- **RULE 3 is enforced at scrape time** — on_site and hybrid are dropped before
  they touch the DB. This is what finally fixed the 18 on-site jobs class.
- Side benefit: it populates `companies.domain` and `companies.logo_path`, which
  were 0/50 before. Now 123/123 domains, 102 logos — for free, as a by-product.

Result: 1,729 unique seen → 770 on-site/hybrid dropped → 959 remote stored →
674 normalised → 61 published. ~6% publish yield, cost about R3.

**2. `discover_ats.py` — the weaker one. Know its limits before using it.**
Probes a list of company names against Workable/Greenhouse/Lever/Ashby/
Recruitee/SmartRecruiters by guessing tokens from slugs.
364 companies probed → 85 boards found (23%) → `data/ats_candidates.csv`.

**Its flaw is structural: it guesses tokens instead of searching an index.**
77% miss rate is mostly guessing failure, not absence of a board. RemotePass and
Remote Raven both came back empty here and were later found by route 1.
- **Never re-enable the first-token-only slug variant.** `arch-retail-systems`
  matched Ashby token `arch` — a San Francisco HVAC-AI startup, all roles
  on-site in SF. Short tokens collide across unrelated companies.
- `sa_mentions` in that CSV is keyword counting. Prioritisation only, never
  eligibility.

**3. Remote4Africa as a lead list.** `data/r4a_companies.txt` holds 364 company
names scraped from their public `/companies` sitemap.
**Their company pages paywall the job list** ("Subscribe to view open
positions") and their SA job feed anonymises most employers as "Human Resource
Services Company". So R4A gives NAMES ONLY — never job data. That is fine: job
data must come from the employer's own board anyway to satisfy RULE 1.

**Untried, ranked by likely yield:** Greenhouse/Lever/Ashby may have similar
cross-customer search endpoints — worth 30 minutes to check, since route 1
proved the pattern. Then domain-first ATS detection (resolve the real company
website, read `/careers`, see which ATS it links to) to fix route 2's 77% miss.
Then Himalayas and Jobicy public job APIs.

## OPEN TASKS
# Ordered. 1 and 2 are cheap and remove live problems; 3 is the real strategic
# gap; 4 is the one that decides whether any of this is a business.

**1. Correction brief (`CORRECTION_BRIEF.md`) — Fix 1 DONE, Fix 2-4 OPEN.**
Verified against the DB on 2026-08-13:
- FIX 1 **DONE**: 0 on-site jobs published. `workplace_type` column exists,
  normaliser guard sets `publishable = eligible AND workplace_type=='remote'`.
- Fix 2 **OPEN**: 59 published `global` jobs rest on ≤3 words of evidence;
  26 with "South Africa" in evidence are `global` and should be `explicit`.
- Fix 3 **OPEN**: verbatim-quote check still advisory, not blocking.
- Fix 4 **OPEN and now worse by comparison**: **67 published jobs have
  descriptions under 300 chars.** Micro1 33-35, AfterQuery 47, SME Careers 54,
  Mercor 56, Turing 57, Ethos 68, Lionbridge 77, Vetto 87. You cannot establish
  SA eligibility from 35 characters. These now sit beside workable_search jobs
  averaging ~2,900 chars. Re-scrape at source or unpublish — do not re-normalise.

**2. 77 published jobs have `workplace_type = NULL`.** The on-site guard has
never run against them (micro1 26, mercor 16, ALX 11, vetto, braintrust,
afterquery). None currently show on-site wording, so nothing is live in
violation — but RULE 3 is only enforced on newly-normalised rows. The moment one
of those sources posts an office role it publishes. Backfill or re-normalise.

Also spotted, likely DECISION 3 breaches, 2 jobs: **DotActiv** (Training
Specialist, evidence "Centurion, South Africa") and **Genesis Analytics** (PFM
Consultant, Johannesburg). SA consultancies, almost certainly rand.

**3. Company page content floor (§4a of `RESTRUCTURE_SPEC.md`) — THE BIG GAP.**
**0 of 123 companies have a description.** Company pages are a name, a kind
badge, a domain and a job list. The four required elements — what-they-are,
SA evidence with a source URL, how the money works, apply route — are absent
everywhere, including VirtuHire, which has verified research sitting unused in
`COMPANIES_TIER_A.md`.

This is the part that does not rot when jobs expire, and it is the whole
differentiator. `domain` and `logo_path` now come free from the scraper; the
remaining four fields need research, and that is Claude's job, not Hermes'.
Start with the top 5 by job count: VirtuHire 82, Micro1 26, Mercor 16,
Remote Raven 14, ALX Africa 11 — that covers 149 of 220 published jobs.

**4. Monetisation still unverified — the biggest unexamined risk.**
Unchanged since `STRATEGY_REVIEW.md` was written. We have built a lot of machine
and confirmed zero revenue. Two questions, one day of Wellington's time:
what do the nine platform referral programmes actually pay, and what do
VirtuHire / Somewhere / RAY AI pay for a placed candidate? Wellington sends
those emails; never sign him up for anything.

**5. Payment-rail guides** (PayPal/Payoneer/Wise for SA) — write only with
Wellington's review; every claim against primary sources. Never from memory.

**6. Blog cadence** — 2 posts is a start, not a blog. New posts go in
`guides_content.py` POSTS list; build regenerates pages + sitemap + homepage.

## DECISIONS MADE — DO NOT RELITIGATE

1. SQLite source of truth, static HTML, Cloudflare Pages. No server.
2. Curated, not volume. Volume is unwinnable — Indeed ZA alone lists 1,000+.
3. No SA-domestic employers. They pay in rand and are on PNet already.
4. Companies lead, jobs underneath. Jobs expire; "this company hires South Africans" stays true for years.
5. Free, not paywalled. Remote4Africa charges ~R71/month and hides employer names.
6. Four-state SA eligibility with a verbatim evidence quote. Never keyword matching.
7. DeepSeek v4-flash for normalisation.
8. **No `/jobs/` firehose page.** Replaced by company pages + categories + a
   30-day homepage preview. Do not rebuild it.
9. Homepage recent jobs = round-robin company diversity, not raw date sort.
10. Directory URLs with trailing slashes. Cloudflare serves index.html per dir.

**Rejected:** cloning RemoWork at 12,000 jobs, a Next.js app, ATS firehose scraping.

## RULES

1. Never determine SA eligibility with keyword matching. Only an LLM may set that field, and only with a verbatim quote from the source.
2. Never publish a job whose eligibility is `unknown` or `excluded`, or whose `sa_evidence` is empty.
3. Never publish an on-site or hybrid role.
4. No stubs that let the pipeline continue. If you can't implement it, stop and report.
5. Never claim anything is live without fetching the URL yourself.
6. Never invent a fact, figure or company. Wellington checks.
7. No emojis on the site.
8. Back up `data/jobs.db` to `data/jobs.db.<ISO>.bak` before touching it.
9. Verify Hermes' work against the database and the live site, not his summary.
10. Verify UI/graphics with a real browser screenshot before reporting done.
11. When Wellington says stop, stop.

## FILES

**Live code:** `build_site.py` (site generator, reads SQLite + logos.json) ·
`normalise_jobs.py` (DeepSeek normaliser, `--source`/`--limit`/`--dry-run`) ·
`normalise_virtuhire.py` (thin wrapper → `normalise_jobs.py --source virtuhire`) ·
`scrape_workable_search.py` (**the supply engine** — cross-customer Workable
search) · `scrape_virtuhire.py` (single-board reference scraper) ·
`discover_ats.py` (ATS token probe — see its limits above) ·
`classify_categories.py` (8-bucket taxonomy) · `fetch_logos.py` ·
`guides_content.py` (blog posts) · `update_pipeline.py` (end-to-end automation) ·
`scrape_mercor.py` · `micro1_scraper.py` · `gen_review_list.py` ·
`data/jobs.db` · `.env` (gitignored)

**Data files:** `data/r4a_companies.txt` (364 Remote4Africa company names) ·
`data/ats_candidates.csv` (85 discovered boards, ranked)

**Reference docs:** `RESTRUCTURE_SPEC.md` (EXECUTED) · `SPEC_V3_CURATED.md`
(strategy) · `BUILD_PLAN_V2.md` (architecture) · `COMPANIES_TIER_A.md`
(company research with evidence URLs — **unused, and task 3 needs it**) ·
`CORRECTION_BRIEF.md` (Fix 1 done, Fixes 2-4 open) ·
`REMOWORK_TEARDOWN.md` · `REMOTE4AFRICA_TEARDOWN.md` · `STRATEGY_REVIEW.md`
(the monetisation question — still unanswered)

**One entry point rule:** this file. When a session ends, update THIS file
rather than adding another HANDOFF. Four overlapping handoffs were consolidated
away on 2026-08-12 and the sprawl started again within a day.

**Legacy, do not extend:** `jobs_data.json`, `normaliser.py`, `scrapers.py`,
`worldwide_companies.json`, `remoteintech-companies/`, `merge_sources.py`

**Dead:** everything under `archive/`
