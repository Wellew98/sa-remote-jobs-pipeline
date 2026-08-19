# CLAUDE.md — THE ENTRY POINT
# Single handoff file. Updated 2026-08-19 (after the data-integrity pipeline
# fix pass — RULE 3 enforcement, OPEN TASKS 1&2 — see LAST SESSION).
# Everything here was verified against data/jobs.db and the live site, not taken on trust.
# archive/ is DEAD. Do not read it, do not act on it.
# 2026-08-19: all .py moved into scripts/ so root holds only the .md docs
# Wellington reads. See "FILES" below — every path in this doc now assumes
# that prefix. run_update.bat, .env, data/, site-output/, logs/ stayed at root.

## WHO YOU'RE WORKING FOR

Wellington. South African. Owns saremotejobs.co.za (registered via Regery, paid
with PayPal). GitHub: Wellew98. 

**Working style:**

- Hates AI slop, padding, emojis, thin data, and being told things are done when they are not.
- Demands research before building. Study the target first.
- He is the reviewer, not a developer. Do not send him into a terminal — he struggled with PowerShell env vars. Do the work yourself.
- Handles his own signups, API keys and referral codes. Never sign him up for anything.
- Reviews jobs on the live website, not in markdown files. He checks with his eyes — verify UI changes with a real browser screenshot before claiming done.


## LAST SESSION (2026-08-19, fourth pass — automated pipeline wiring + Mercor rebuild)

**Ask was:** Wellington reviewed the third pass's numbers and pushed back
correctly on two things: (1) some companies he checked (Turing, Cherry
Assistant) looked wrong compared to what he saw on their own external sites
— turned out to be a non-issue, he was looking at the companies' own
career pages, not ours (confirmed: live site, local build, and every
`localhost:8123` process all agreed exactly with the DB); (2) the deeper,
correct point — most of what the third pass touched was one-time frozen
data from 2026-08-11/12, not a real pipeline, and even the third pass's own
fixes (ALX Africa, Vetto) were manual one-off scrapes that would go stale
again exactly like everything else. Directly asked: "we have proven working
pipeline: VirtuHire, why don't you build similar pipelines?"

**What got done:**
1. **`scripts/update_pipeline.py` now runs 8 company-specific scrapers
   automatically every day**, not just `virtuhire`/`workable_search`. New
   `COMPANY_SCRAPERS` list (script/args/source per company) — Hire Hangar,
   Welo Data, Scalesource, Hire Overseas, ALX Africa, Vetto, Cherry
   Assistant, Mercor — each scraped then immediately normalised in the same
   pass. These scrapers already existed (Ashby/Lever/Greenhouse/Workable-
   company adapters, built in the third pass and earlier) and had all
   proven they pull real current data — the only gap was nobody scheduled
   them. Verified end-to-end with a real `update_pipeline.py --skip-push`
   run: exit 0, all 8 ran (confirmed via fresh `raw_jobs.scraped_at`
   timestamps and real content changes — e.g. Hire Overseas picked up 1 new
   job during the run), 240 published afterward, 0 duplicates, 100%
   `workplace_type='remote'`.
2. **`scripts/scrape_mercor_v2.py` (new) replaces the old hand-curated
   `scrape_mercor.py`** (now marked superseded at the top, kept for audit
   history, do not run). Found `work.mercor.com/jobs` embeds ALL 362 current
   listings as real structured JSON in the page's own `__NEXT_DATA__` tag —
   full descriptions, a structured `workArrangement` field (the real RULE 3
   signal, never guessed from free text), and `eligibleLocation` ISO3
   country arrays on ~1/3 of listings (fed to DeepSeek as an explicit
   "ELIGIBLE COUNTRIES:" line — real RULE 1 context, not a guess). **Honest
   result: 2 of 353 remote listings are genuinely SA-publishable** — not the
   16 the old boilerplate scraper claimed. That old claim was fabricated
   (one canned `sa_evidence` sentence copy-pasted onto every row, never
   checked against real posting text); the real check shows most Mercor
   listings explicitly restrict to specific countries that don't include
   South Africa, or don't establish eligibility at all. The 2 old
   boilerplate rows still published (`id 273, 275`) were manually
   unpublished once real re-verification confirmed the same postings are
   actually `unknown`/`excluded` — not a guess, checked against the live
   re-scrape directly.
3. **Micro1 and Turing investigated further, confirmed genuinely blocked in
   this environment** — not skipped, checked with concrete evidence: Micro1's
   real API (`api.micro1.ai`) returns 403 on every path including with
   `Origin`/`Referer` headers set, and its Webflow page has no embedded
   listings data. Turing's real marketplace (`www.turing.com/jobs` and
   homepage) returns an Imperva/Distil bot-challenge page (not the corporate
   Greenhouse HR board already ruled out in the third pass — the actual
   contractor marketplace) on a plain GET. Nothing left to try with plain
   HTTP requests; this environment's headless Chrome is already documented
   elsewhere in this file as unusable for the same reason. Three options
   flagged for Wellington, not decided unilaterally: real browser
   automation, a paid scraping/proxy service (he signs up, never do it for
   him), or accept periodic rigorous manual refresh.

**Final verified state (2026-08-19, end of fourth pass):** 240 published
jobs (was 233 after the third pass), 50 companies with published jobs, 0
NULL/onsite/hybrid published, 0 duplicates.

**NOT done, still open:**
- **Still nothing committed or pushed** — same as every prior pass this day.
  `data/jobs.db.<ISO>.bak` backups exist from before this pass's writes.
- Automation-**scheduler** reliability (the Task Scheduler job itself
  failing to run — separate from what it runs, which this pass fixed) is
  still broken and still untouched — last successful automated push
  2026-08-17. Needs its own session.
- Micro1/Turing: real infrastructure gap, not a code gap — see point 3
  above, needs Wellington's choice of approach before any more time is
  spent on either.
- Hire Overseas's `companies.domain` is still NULL in the DB despite the
  real domain (`hireoverseas.com`) being confirmed this session — cheap
  follow-up, not done.
- The other Tier-2 companies (RemoExperts, INFUSE, SME Careers, Ethos, 5CA)
  were not re-investigated this pass — third pass's findings on those still
  stand (see OPEN TASKS 1&2).

## PREVIOUS SESSION (2026-08-19, third pass — data-integrity pipeline fixes)

**Ask was:** the second pass (below) was UI/IA only; Wellington's real
priority was the pipeline/data side — OPEN TASKS 1 & 2 (weak-evidence
`global` jobs, NULL `workplace_type` jobs, short descriptions). Investigated
first (this session's own DB queries, not the doc), found all three were one
root cause, confirmed the expected outcome (mass-unpublish of thin/fabricated
data) and the recovery scope (reuse existing Ashby/Lever scraper patterns,
build one new Greenhouse one, don't force Mercor/Micro1) with Wellington
before executing. Full detail of what changed and the final verified numbers
is now in OPEN TASKS items 1 & 2 below — don't duplicate it here, that
section is the up-to-date source, this note just points at it.

**Headline result:** 265 -> 233 published jobs (net: 21 unpublished for
failing RULE 3, 12 retired as superseded-by-real-data duplicates, +1 newly
recovered explicit/publishable job). Zero published jobs now have
`workplace_type` NULL/onsite/hybrid — RULE 3 is now actually enforced, not
just assumed. New reusable scripts:
`scripts/reclassify_global_eligibility.py`,
`scripts/backfill_workplace_type.py`, `scripts/scrape_greenhouse_company.py`.
`scripts/build_site.py`'s publish query had a real bug fixed (line ~797,
NULL was silently treated as remote).

**NOT done, still open:**
- **Nothing from this session is committed either** — same unpushed state as
  the second pass, now with more uncommitted changes on top (3 new scripts,
  `build_site.py`'s query fix, this file). `data/jobs.db` has fresh `.bak`
  backups from before each write pass (RULE 8) — see `data/*.bak`. Local
  `site-output/` was rebuilt (`python scripts/build_site.py`) to verify the
  fix but NOT pushed — that stays gated on Wellington approving the second
  pass's UI redesign first, unrelated to this work, per that session's note.
- Automation-scheduler reliability is still broken and untouched this pass
  (see below, in `## AUTOMATION`) — last successful automated push was
  2026-08-17; the 2026-08-18 and 2026-08-19 scheduled runs both failed to
  push (DNS error, then a silent stall with no captured output and no
  process running). Flagged to Wellington as out of scope for this pass;
  needs its own session.
- Mercor (2 jobs)/Micro1 (26 jobs) short-description problem: investigated,
  not fixed — no accessible public API found for either (see OPEN TASKS 1&2
  for what was checked). This is an explicit open decision for Wellington,
  not a guess to make.
- Broader supply expansion (Greenhouse/Lever/Ashby cross-customer search
  endpoints, `discover_ats.py` improvements) — out of scope this pass by
  Wellington's choice, not attempted beyond the targeted Tier-1 recovery
  described in OPEN TASKS 1&2.

## PREVIOUS SESSION (2026-08-19, second pass — UI redesign)

**Ask was:** Wellington reviewed the tier build from earlier the same day
and rejected the UI — literal "Tier A", "Tier B — AI Training & Freelance
Platforms", "Tier C — Employers" text was rendering as visitor-facing
copy/badges on the homepage, `/companies/`, and every company page. His
point: the tier system is *our* internal shorthand for which companies are
hand-vetted — a job seeker has no idea what "Tier A" means. Asked for a
full visual redesign too, not just a rename, in the shape of sites like
Somewhere: feature cards for the vetted companies up front, each leading to
a real deep-dive page (roles, pay, evidence). Locked with him before
building: public label for Tier A = **"Verified"**; Tier B/C get no public
badge at all; scope = full visual redesign, not just restructuring.

**What got done:**
1. **Tier terminology fully retired from the UI.** `tier_badge_html()`
   (`TIER_LABELS = {"Tier A","Tier B","Tier C"}`) replaced with
   `verified_badge_html()` — renders a "Verified" stamp badge only when
   `tier=='A'`, renders nothing for B/C. Confirmed via grep across the full
   built `site-output/`: zero occurrences of "Tier A/B/C" text anywhere.
   The `companies.tier` DB column and `backfill_tier.py`'s A/B/C logic are
   **unchanged** — this was a presentation-only pass, not a data model change.
2. **`/companies/` directory restructured, not merged.** Was 3 sections
   named "Tier A/B/C"; now 3 sections with plain names and honest blurbs —
   **Verified Companies (14)**, **AI Training & Freelance Platforms (9)**,
   **All Other Companies (~37)**. B and C were kept separate rather than
   merged into one bucket — they're genuinely different kinds of listing
   (open-signup gig platforms vs. unresearched one-job employer hits), and
   collapsing them would have lost real signal.
3. **Homepage spotlight now sources from Verified only.** Previously
   `companies[:8]` (raw job-count order, tier-blind) mixed VirtuHire in with
   unresearched companies. Now pulls the 14 Verified companies specifically,
   rendered as richer feature cards (logo, description excerpt, entry-level
   count chip, stamp badge). Fixed the entry-level section's CTA, which
   literally said "See Tier A Companies →" pointing nowhere useful.
4. **Full visual redesign of `site-output/assets/style.css`** (hand-maintained
   asset, not regenerated by `build_site.py` — edit it directly). New type
   system: Archivo (display/headings) + Source Sans 3 (body, unchanged) +
   IBM Plex Mono (stats, pay figures, evidence, the stamp badge itself).
   Signature element: a rotated double-ring "Verified" stamp badge, used
   only on the 14 Verified companies, nowhere else. New card treatments —
   richer "featured" cards for Verified, unchanged dense "compact" cards for
   the other two sections. Company deep-dive page itself (description →
   evidence → pay → apply CTA → entry-level-first job list) already existed
   for Tier A and needed no structural rebuild, just the badge swap.
5. **Responsiveness hardening:** added `overflow-x:hidden`/`max-width:100%`
   safety net and fixed a real flexbox bug (`.company-card--featured .stamp`
   was stretching full-width at mobile due to inherited `align-items:stretch`
   once repositioned from `absolute` to `static`).
6. **A verification detour worth knowing about:** repeatedly tried to
   screenshot the site at real phone width (390px) via
   `chrome.exe --headless=new --window-size=390,... --screenshot=`. It
   consistently produced a corrupted-looking layout (text cut off mid-word).
   Spent a long time treating this as a CSS bug before finding the real
   cause: this Chrome install hands off `--headless` invocations to
   Wellington's **already-running desktop Chrome session** instead of
   launching an isolated instance (confirmed via `--dump-dom` +
   `getBoundingClientRect()`: `window.innerWidth` was ~500 regardless of
   `--window-size`, even with `--user-data-dir` pointing at a fresh temp
   profile). **Desktop-width screenshots (1440px) are reliable and were used
   to verify this session's changes.** True phone-width (<480px) rendering
   was NOT empirically verified — the responsive CSS follows standard
   patterns (flex-wrap, single-column grid breakpoints, clamp() type) but a
   real device or an actual isolated headless renderer is needed to confirm
   it, not this environment's `chrome.exe`.

**NOT done, still open:**
- **Still nothing committed or pushed** — same unpushed state as the first
  2026-08-19 pass, now on top of it. Local build is live for review right
  now at `http://localhost:8123/` (`python -m http.server` in
  `site-output/`). Next session: check whether Wellington approved *this*
  redesign, then `git add`/commit/push both this repo and `site-output/`
  (separate repo, Cloudflare Pages auto-deploys from it on push to `master`).
- True mobile-width visual verification (see point 6 above) — do it on a
  real phone or a properly isolated headless renderer before calling
  responsive design done.
- Everything listed as open at the end of the *first* 2026-08-19 pass is
  still open and untouched by this pass: the 7 held-back Tier A leads, the
  ~37 unresearched Tier C long tail, Priority 1 data-integrity fixes
  (OPEN TASKS 1–2), monetisation (OPEN TASKS 4). This session was UI/IA only.
- Noted but deliberately not actioned: the DB's `payment_methods`/
  `description` fields for several Verified companies are thinner than what
  `COMPANIES_TIER_A.md` actually documented (e.g. Cherry Assistant's specific
  rand figures, Somewhere's $18k/yr line, RAY AI's role-type breakdown) —
  real content that didn't make it into the site. Content-enrichment task,
  separate from this redesign.

## WHAT THIS PROJECT IS

**A curated directory of foreign companies that demonstrably hire South Africans
and pay in foreign currency — with their current openings underneath.**

Effectively a South-Africa-specific RemoWork.life / Remote4Africa. Don't
reinvent the wheel: copy the proven shape, make the content South African.

## VERIFIED STATE (2026-08-13 night — SUPPLY ENGINE SHIPPED)
# Every number below was checked against data/jobs.db and a live fetch of the
# site on 2026-08-13. Do not trust a summary; re-verify before acting.
# NUMBERS RE-CHECKED 2026-08-19 (after the data-integrity pipeline fix pass):
# now 240 published jobs (was 265 on 08-13, see OPEN TASKS 1&2 and LAST
# SESSION for why — RULE 3 enforcement + the Mercor rebuild both changed
# this), 50 companies with published jobs, 59 shown on /companies/ (153
# company rows total —
# the extra 9 are Tier A companies with 0 live jobs, shown anyway per
# Decision 4). Companies grouped internally into tiers — see MASTER_PLAN.md
# Part 1 — but as of the second 2026-08-19 pass this is NEVER shown to
# visitors as "Tier A/B/C" (Wellington rejected that as internal jargon
# leaking into the UI). Publicly the three groups on /companies/ are named
# "Verified Companies", "AI Training & Freelance Platforms", "All Other
# Companies" — see LAST SESSION below for the redesign, and
# scripts/build_site.py's DIR_SECTIONS for the exact mapping.
# Tier A (14): the closed, individually-researched list from
# COMPANIES_TIER_A.md — NOT the same as "top companies by job count". Public
# label: "Verified", with a stamp badge — the only tier that gets a badge.
# Tier B (9): kind='platform' (AI-training/freelance platforms). No badge.
# Tier C (130, default): everything else, mostly unresearched. No badge.

**Live:** https://saremotejobs.co.za — 200. Mirror at sa-remote-jobs.pages.dev.
Repo `Wellew98/sa-remote-jobs`, branch `master`, Cloudflare Pages auto-deploys
from `site-output/` (which is its own git repo).

**Database:** `data/jobs.db` (SQLite, source of truth). **240 published jobs,
50 companies with published jobs, 59 shown on the directory** (153 company
rows total, the rest have no live roles and aren't Tier A). `jobs_data.json`
is legacy — do not extend it.

**Site structure (URL map, all live):**

```
/                        Homepage: Verified spotlight → recent jobs (30-day window) → guides → categories
/companies/              Directory (60 companies: Verified / Platforms / All Other). PRIMARY BROWSE.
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

**Biggest companies (re-checked 2026-08-19, end of the automated-pipeline
pass):** VirtuHire 83, Micro1 26, Remote Raven 14, Hire Overseas 12, Pavago
11, Hire Hangar 11. Mercor (was 16) and ALX Africa (was 11) dropped sharply —
most of their prior count rested on jobs that failed RULE 3 verification, or
(Mercor specifically) on a single fabricated `sa_evidence` sentence
copy-pasted onto every row rather than real per-listing verification — the
real rebuild (`scrape_mercor_v2.py`) finds only 2 of 353 current listings
are genuinely SA-publishable, see LAST SESSION and OPEN TASKS 1&2. This
ranking is a live-jobs artifact, not a researched priority — see
MASTER_PLAN.md's
Supply-sourcing priority section.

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

**`update_pipeline.py`** — end-to-end: scrape_virtuhire + scrape_workable_search
→ **`COMPANY_SCRAPERS` (2026-08-19, NEW): 8 per-company scrapers, each
scraped then normalised in the same pass** — Hire Hangar, Welo Data,
Scalesource, Hire Overseas, ALX Africa, Vetto, Cherry Assistant, Mercor
(`scrape_mercor_v2.py`) → dedupe → classify_categories → fetch_logos →
build_site → git commit+push site-output. Idempotent via content_hash +
normalised_hash. Incremental: skips unchanged raw_jobs, already-classified
jobs, and fresh logos (<7 days). Before 2026-08-19 only `virtuhire`/
`workable_search` were ever re-scraped automatically — every company-
specific scraper had proven it could pull real current data but nothing
ever scheduled it, so it went stale after one manual run. This is the fix
for that; see CLAUDE.md's LAST SESSION and `COMPANY_SCRAPERS` in the file
itself (the single place to add a new company scraper going forward).
Routine runs now take longer than the old 2-3 min estimate (8 extra
scrape+normalise round-trips) — not yet re-measured, check `logs/update.log`
for the actual figure next time it runs.
Usage: `python scripts/update_pipeline.py [--skip-push]`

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

All script names below live in `scripts/` (e.g. `scripts/scrape_virtuhire.py`) —
the 2026-08-19 cleanup moved every `.py` out of root so root holds only the
`.md` docs Wellington reads. `run_update.bat` and `.env` stay at root.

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

To add another Workable company: change the slug in `scripts/scrape_virtuhire.py` and run.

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

**1 & 2. Correction brief + NULL workplace_type — DONE 2026-08-19 (data-integrity
pass), root cause found and fixed, not just cleaned up.**
Investigation found the three items below were never three separate bugs —
they were one root cause wearing three symptoms: 13 companies (Mercor,
Micro1, ALX Africa, Vetto, Braintrust, INFUSE, AfterQuery, RemoExperts,
Lionbridge, Turing, SME Careers, Ethos, 5CA) had jobs inserted by one-off
curated scripts (`scrape_mercor.py` and a since-superseded family) that wrote
straight into `jobs` with `is_published=1`, **bypassing `normalise_jobs.py`'s
LLM eligibility/workplace_type pipeline entirely** — one boilerplate
`sa_evidence` sentence per company, no `workplace_type` ever set. Separately,
`scripts/build_site.py`'s publish query had `(workplace_type IS NULL OR
workplace_type='remote')` — NULL silently treated as remote — which is how
these rows leaked past RULE 3 undetected.

Fixed, in order:
- `scripts/reclassify_global_eligibility.py` (new) re-verified every
  published `global`-eligibility row against its *real* source text where one
  exists (payload has a genuine `description` field >150 chars — structurally
  excludes the boilerplate curated payloads, no company-list hardcoding).
  Result: 0 real corrections needed among rows with real source text: the
  "26 mislabeled" rows were all in the curated population with no real text
  to re-verify — see below, not a keyword-patch fix (RULE 1).
- `scripts/backfill_workplace_type.py` (new) classified `workplace_type` for
  all 77 NULL rows from title+description+evidence (DeepSeek, "cannot
  determine" is a valid answer, never guesses), then applied RULE 3 in the
  same pass: unpublished anything that didn't confirm `remote`. 56 confirmed
  remote, 21 unpublished (Mercor 14, ALX Africa 4, RemoExperts 2, Vetto 1) —
  correctly conservative, e.g. caught ALX Africa's Casablanca posting
  ("full-time internship based in Casablanca") that had been silently live.
- `scripts/build_site.py` line ~797 fixed to `AND j.workplace_type='remote'`
  (no more NULL loophole) — done last, verified as a no-op against the
  already-clean data first.
- **Recovery, not just cleanup:** new `scripts/scrape_greenhouse_company.py`
  (generic, same adapter pattern as the Ashby/Lever scrapers) pulled ALX
  Africa's real untruncated postings (our own prior scraper had truncated
  them to 500 chars) and, via a live re-probe, found Vetto also runs a real
  Greenhouse board (`data/ats_candidates.csv` never had it) with rich
  per-role postings. Both re-normalised through the standard DeepSeek
  pipeline. This surfaced a further real RULE 1/2 violation: old
  boilerplate-evidence rows for the *same* postings (evidence = a single
  word like "Remote", not real eligibility evidence) were still published
  alongside the newly-recovered real versions — 12 rows across ALX
  Africa/Vetto retired once real re-verification confirmed the evidence
  didn't hold up. Braintrust and Lionbridge were checked too:
  `data/ats_candidates.csv`'s "Braintrust" Ashby board is a **different**
  company (an SF-based observability startup, name collision with
  usebraintrust.com — exactly the short-token-collision risk this file
  already warned about elsewhere; do not scrape it). Lionbridge's Lever
  slug 404s — no real board found at the obvious token.
  Mercor/Micro1 (42 of the remaining short-description jobs) were checked
  for a hidden JSON API behind their JS-rendered pages: none found
  (`api.micro1.ai` exists but returns 403/gated on every path; Mercor's
  Next.js page has no inlined listings) — confirms the existing hand-curated
  approach is still the only option short of browser automation.

**Final verified state (2026-08-19, re-run these queries, don't trust this
summary):** 233 published jobs (was 265), 49 companies with published jobs,
0 published rows with `workplace_type` NULL/onsite/hybrid (was 77 NULL), 0
duplicate published jobs, 44 published jobs still under 300 chars (was 67—
all in Micro1(26)/Braintrust(4)/INFUSE(3)/AfterQuery(3)/Mercor(2)/
Lionbridge(2)/Turing(1)/SME Careers(1)/Ethos(1)/5CA(1); Mercor's 2 survived
on real "Remote, global." language in the posting itself, just short copy).
`sa_eligibility` explicit=179/global=54 among published.

**Open decision for Wellington (not guessed, not actioned):** Mercor (16
originally, 2 remain published) and Micro1 (26, still all published on real
"Remote (Global)" location signal, just short copy) have no accessible API —
invest in finding one (harder, needs proper reverse-engineering or browser
automation), accept the short copy with a documented exemption, or let a
future stricter description-length gate unpublish them. The remaining
"Tier 2" companies with 1-6 jobs each (RemoExperts, INFUSE, SME Careers,
Ethos, 5CA) were not deeply probed this pass — Turing and AfterQuery *were*
probed (real Ashby/Greenhouse boards exist) but turned out to be their
corporate-HQ hiring boards (all on-site SF/NY/Bengaluru), not their
remote-contractor marketplaces, so nothing there was recoverable.

**DotActiv/Genesis Analytics, previously flagged as likely DECISION 3
breaches: re-checked, downgrade — not a bug.** Both are correctly labeled
`remote` with real evidence and source URLs that self-describe as remote
("remote-training-specialist-in-centurion-at-dotactiv"); no on-site/hybrid
language in either description. Drop from any todo list.

**3. Company page content floor (§4a of `RESTRUCTURE_SPEC.md`) — SUBSTANTIALLY
DONE for Tier A, 2026-08-19.** Was 0 of 123 (that figure was itself wrong —
it was actually 4 of 142 by 2026-08-18: VirtuHire, Micro1, Mercor, Remote
Raven). Now **17 of 153 companies have a description** — see MASTER_PLAN.md
Part 1 for the tier system (`companies.tier`, populated by
`scripts/backfill_tier.py`) and Part 3 Priority 2 for what changed. Tier A
is Wellington's hand-curated list (`Remote hiring comps.md`), individually
verified in `COMPANIES_TIER_A.md` before being tagged — NOT derived from
`kind` or job count. Remote Raven and ALX Africa are deliberately still
Tier C despite their job counts — neither is on the curated list.

`domain` and `logo_path` still come free from `scrape_workable_search.py`.
The Tier C long tail — ~130 companies, mostly one job each, arrived as
unresearched keyword hits — remains open; see MASTER_PLAN.md Part 3
Priority 2 for the unresolved question of what to do with them.

**Terminology note (2026-08-19, second pass):** "Tier A/B/C" above is still
the correct internal/DB vocabulary (`companies.tier`, `backfill_tier.py`) —
what changed is that none of it is shown to visitors anymore. Publicly, Tier
A is "Verified" (with a stamp badge), Tier B/C get no badge at all. Don't
write "Tier A" into any new UI copy.

Historical note, superseded by the above: this section used to say to
"start with the top 5 by job count" (VirtuHire, Micro1, Mercor, Remote
Raven, ALX Africa) and flag that COMPANIES_TIER_A.md's named intermediaries
(RAY AI, Somewhere, Assist World, JobRack/Toloka) "were never sourced at
all." RAY AI, Somewhere and Assist World's Round-4 status is now resolved
(RAY AI and Somewhere verified and live; Assist World still blocked on a
candidate application route, per its original verdict) — see MASTER_PLAN.md
Part 1's Supply-sourcing priority section for the current state, not this note.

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

**Live code — all in `scripts/`** (root now holds only `.md` docs, `.env`,
`run_update.bat`, `data/`, `site-output/`, `logs/`):
`scripts/build_site.py` (site generator, reads SQLite + logos.json) ·
`scripts/normalise_jobs.py` (DeepSeek normaliser, `--source`/`--limit`/`--dry-run`) ·
`scripts/normalise_virtuhire.py` (thin wrapper → `normalise_jobs.py --source virtuhire`) ·
`scripts/scrape_workable_search.py` (**the supply engine** — cross-customer Workable
search) · `scripts/scrape_virtuhire.py` (single-board reference scraper) ·
`scripts/discover_ats.py` (ATS token probe — see its limits above) ·
`scripts/classify_categories.py` (8-bucket taxonomy) · `scripts/fetch_logos.py` ·
`scripts/guides_content.py` (blog posts) · `scripts/update_pipeline.py` (end-to-end automation) ·
`scripts/dedupe_jobs.py` (Workable repost dedupe) · `scripts/scrape_mercor.py` ·
`scripts/micro1_scraper.py` ·
`scripts/scrape_workable_company.py` (generic per-company Workable scraper,
generalises `scrape_virtuhire.py` — pass `--account`/`--source`/`--company-slug`/
`--company-name`) · `scripts/scrape_ashby_company.py` (new ATS, same pattern) ·
`scripts/scrape_lever_company.py` (new ATS, same pattern) ·
`scripts/backfill_tier.py` (one-time, idempotent — populates `companies.tier`
from the closed Tier A slug list, run again whenever a new Tier A company is
added) · `scripts/backfill_seniority.py` (DeepSeek seniority classification
for `jobs.seniority IS NULL`, `--limit`/`--dry-run`/`--all`) ·
`scripts/backfill_workplace_type.py` (2026-08-19 — DeepSeek workplace_type
classification for `jobs.workplace_type IS NULL`, then applies RULE 3
in the same pass: unpublishes anything not confirmed `remote`. `--limit`/
`--dry-run`/`--all`. Rerun whenever a new source bypasses the normal
scrape->normalise pipeline the way `scrape_mercor.py` does) ·
`scripts/reclassify_global_eligibility.py` (2026-08-19 — re-verifies
`sa_eligibility='global'` rows against real raw_jobs source text where one
exists >150 chars; reuses `normalise_jobs.py`'s actual prompt/validator,
never forks RULE 1's wording. `--limit`/`--dry-run`/`--all`) ·
`scripts/scrape_greenhouse_company.py` (2026-08-19 — new ATS, same
`--account`/`--source`/`--company-slug`/`--company-name` pattern as
Ashby/Lever; no structured country/workplaceType field on this ATS, so RULE 3
is enforced via a `location` comma-heuristic instead — see its docstring) ·
`data/jobs.db` · `.env` (gitignored, root)

**Data files:** `data/r4a_companies.txt` (364 Remote4Africa company names) ·
`data/ats_candidates.csv` (85 discovered boards, ranked)

**Reference docs — stale as of 2026-08-19, corrected here:** the docs this
list used to name at repo root (`RESTRUCTURE_SPEC.md`, `SPEC_V3_CURATED.md`,
`BUILD_PLAN_V2.md`, `CORRECTION_BRIEF.md`, `REMOWORK_TEARDOWN.md`,
`REMOTE4AFRICA_TEARDOWN.md`, `STRATEGY_REVIEW.md`) were archived to
`archive/superseded/` on 2026-08-18 — they no longer exist at root, don't
point Wellington or the next session there. **`MASTER_PLAN.md` is now the
strategy doc** (Part 10 has the full current file reference, more complete
than this list). `COMPANIES_TIER_A.md` is active and current — company
research with evidence URLs, now includes Round 4 (2026-08-19). Fix 1-4 from
the old `CORRECTION_BRIEF.md` are tracked in OPEN TASKS item 1 below, not in
that file anymore.

**One entry point rule:** this file. When a session ends, update THIS file
rather than adding another HANDOFF. Four overlapping handoffs were consolidated
away on 2026-08-12 and the sprawl started again within a day.

**Legacy, do not extend:** `jobs_data.json`, `normaliser.py`, `scrapers.py`,
`worldwide_companies.json`, `remoteintech-companies/`, `merge_sources.py`

**Dead:** everything under `archive/`
