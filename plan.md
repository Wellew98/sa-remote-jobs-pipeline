# PLAN — platform-category directory

Updated 2026-08-20. Read `CLAUDE.md` first for rules, state and the traps.

---

## RESUME HERE — design session, 2026-08-20 (paused mid-task)

**Nothing is pushed. saremotejobs.co.za still serves the 2026-08-19 build.**
Both repos are committed locally only.

### The one thing left to finish
`scripts/build_site.py` now paces link checks per host. Workable answers **429**
to a fast sweep, and the old checker read 429 as "alive" — it published three
roles that were already **410 Gone**. Backoff plus pacing is in and working;
the last *completed* build (2 concurrent / 0.6s) caught 1 dead link but left 71
Workable URLs unconfirmed, two of which are known 410s.

`HOST_LIMITS` is now set to **1 concurrent / 1.5s** for Workable with 4 retries.
**That setting has never completed a build** — the run was stopped. It should
take roughly 2 extra minutes for the 181 Workable URLs.

```
python scripts/build_site.py        # expect: Dead 3+, Unreachable near 0
```
If Workable still throttles at 1.5s, raise the gap rather than accepting 429s.
Then commit `site-output/` and push to deploy — Cloudflare builds on push to
`master`.

### What is already fixed and verified this session
- **120 job cards were rendered off-page and clipped away** on `/companies/somewhere/`.
  `.job-grid{repeat(3,1fr)}` — a `1fr` track will not shrink below its content's
  min-content width, so one long description widened all three columns to 538px
  inside a 772px container and `overflow-x:hidden` binned the third column.
  Every fixed-count grid now uses `minmax(0,1fr)`. Re-measured across 88 pages
  at 1440 and 390: **0 clipped, 0 overflow**.
- **A pay range that was true of nothing.** The Somewhere page published
  "ZAR 80 - 100,000 per month": the 80 was a USD *hourly* rate, the 100,000 a
  USD monthly one, and the ZAR came from whichever row sorted first. Figures are
  now grouped by currency *and* period, a researched `pay_note` wins over any
  computed range, and the fallback quotes a 10th-90th percentile band so one
  mis-parsed row cannot wreck it.
- **`scripts/shoot.py`** — new dev tool. Serves `site-output/` and screenshots
  every page shape at 1440 and 390 with Playwright, reporting real horizontal
  overflow. Needs the Playwright interpreter, not the pipeline venv:
  `C:/Users/DELL/AppData/Local/Python/bin/python.exe scripts/shoot.py`

### Known data bug, needs Wellington's call
One Somewhere row parses as **USD 30,000-100,000/month**. The posting reads
`R30,000-R100,000+ USD per month` — rand symbols, USD label — and the normaliser
believed the USD. Median across the 210 USD monthly roles is $2,500 and the 90th
percentile is $5,000. Fix the row, or leave it as the source states it?

### Design work, approved and mocked but NOT implemented
Mockups: https://claude.ai/code/artifact/2bf7d3b1-4cda-4076-bd29-44c06ae40e73
Audit:   https://claude.ai/code/artifact/d23e488f-f9d1-49ae-94e4-33785ba875dc
Artboard sources are in `design/` — edit those and re-seed, never the built HTML.

Decisions Wellington made: entry-level roles in full with the rest collapsed;
Verified Companies keeps the top of the homepage until a second platform
category has members; evolve the v2 identity rather than replace it.

Implementation order still to do:
1. Extract ~30 inline `style="..."` attributes out of `build_home()` and
   `build_platform_page()` into `style.css` — nothing else in the visual pass is
   editable until this is done.
2. Homepage restructure, 3. platform template with the sticky sidebar and the
   fold, 4. type/spacing/card pass, 5. mobile.

---

## The product

A directory of **platforms a South African can join**, grouped by category.
Each platform page stands on its own whether or not it has jobs open. Jobs sit
underneath their platform.


Rendered order on a platform page:
1. Name, badges (Verified / kind / difficulty), domain
2. What it is — plain description
3. **Can a South African join?** — verbatim quote in a callout, plus the source URLs checked
4. **What it pays** — real figures where published, honest "Not published" where not, plus observed ranges from our own listings kept visually separate
5. **How the money reaches you** — only when the platform states it
6. **How hard is it to get in?** — easy / medium / hard
7. Sign-up CTA, with the line that we are not the employer and never charge
8. Open roles — entry-level first; **a zero-job state that reads as finished, not broken**

Live examples to copy: `/companies/hiresava/` (zero jobs — the shape test),
`/companies/somewhere/` (427), `/companies/assist-world/` (94).

---

## Categories

| # | Category | Status |
|---|---|---|
| 1 | **Agencies & Talent** | **Supply done. 3 of 13 have the content floor.** |
| 2 | AI Training | 9 rows, 7 are empty shells |
| 3 | Testing | **0 rows** — UserTesting, Respondent, Testbirds, Prolific |
| 4 | Microtask | **0 rows** — Clickworker, Toloka, Appen, TELUS Digital |
| 5 | Transcription & Writing | 0 — Rev, TranscribeMe, GoTranscript, Scribie, Way With Words |
| 6 | Teaching & Tutoring | 0 — Preply, italki, Cambly, AmazingTalker, Verbling, Superprof |
| 7 | Customer Support | 0 — ModSquad, SupportNinja, Working Solutions, TTEC, Concentrix, Foundever |
| 8 | Freelance Marketplaces | 0 — Upwork, Fiverr, Contra, Malt |
| 9 | Developer Platforms | 0 — Toptal, Lemon.io, Proxify, Arc.dev, Gun.io |
| 10 | Companies Hiring Directly | ~130 unresearched employers, to be demoted + `noindex` |

Categories 1–4 were named by Wellington. 5–9 are my recommendation and can be
cut. Deliberately excluded, overrule if you disagree: **Crypto & Web3**
(scam-adjacent for beginners), **SaaS careers pages** (employers, not
platforms), **print-on-demand & stock** (passive income, not work).

Platform names above are **research targets, not verified entries.** Each gets
checked against its own site. Failures are recorded as rejected, not published thin.

---

## Agencies & Talent — where it stands

| Agency | Jobs | Content floor | Source |
|---|---|---|---|
| Somewhere | 427 | **done** | `scrape_somewhere.py` (tRPC) |
| Assist World | 94 | **done** | `scrape_lever_company.py` |
| HireSava | 0 | **done** | no board — page only |
| VirtuHire | 83 | no | Workable |
| Cherry Assistant | 21 | no | `scrape_cherryassistant.py` |
| Remote Raven | 14 | no | workable_search |
| Hire Overseas | 12 | no | Workable |
| Hire Hangar | 11 | no | Ashby |
| Scalesource | 7 | no | Workable |
| RAY AI | 6 | no | `scrape_teamtailor_company.py` |
| Globaltize | 0 | no | Workable board exists, empty today |
| SupportYourApp | 0 | no | Workable board has 425 roles, only ~3 SA |
| Staff Scout | 0 | no | 403s everything — page only |

---

## NEXT SESSION — do these in order

### 1. Commit. Before anything else.
Nothing from this session is committed in either repo. `main` carries three
modified scripts, four new scrapers, `backfill_platforms.py`, a schema change,
`plan.md`, a rewritten `CLAUDE.md`, and 36 deleted `archive/` files.
`site-output/` has a full rebuild. **Ask Wellington before pushing** — the live
site is deliberately still on the old build.

### 2. Finish the content floor for the remaining ten agencies
Add entries to `PLATFORMS` in `scripts/backfill_platforms.py`. It validates the
floor and refuses to write if a field is missing, so a thin entry cannot slip in.
Research each against its own site: eligibility quote + source URL, real pay or
an honest "not published", payment rail only if stated, difficulty grounded in
the real seniority mix (`select seniority, count(*) ... group by 1`), signup URL.

Then `python scripts/backfill_platforms.py` and rebuild.

### 3. Homepage — Browse by Category to the top
Currently second-to-last in `build_home()` (`scripts/build_site.py`). Wellington
asked for it at the top, sliced by **platform category**, with **AI Training as
its own section**. Then: platforms, verified companies, entry-level roles,
latest jobs, guides. No all-jobs list, ever.

### 4. Tier-C long tail
~130 unresearched employers. Demote off the main browse, `noindex` pages with
fewer than ~3 jobs, drop them from the sitemap. Pages stay live so apply links
keep working. Nothing gets unpublished.

### 5. Then the empty categories
Testing and Microtask first — the most entry-level, and we have none of them.
These platforms have **no job boards at all**; you sign up and start. That is
research and writing, not scraping, and it is the bulk of the remaining work.

---

## Small open items

- **Move the daily run out of DeepSeek's peak window** (06:00–10:00 UTC). It is at 08:00 SAST = 06:00 UTC. Midday halves the bill, no code change.
- SupportYourApp and Globaltize: existing Workable scraper, never pointed at them. Low yield (~3 jobs) but nearly free.
- 26 published jobs have `category` NULL (target was under 10).
- Task Scheduler reliability — broken before this session, untouched.
- Assist World's 94 jobs have no pay figures at all; none of their postings state one.

---

## Done 2026-08-20 (for context, not to redo)

240 → 788 published jobs. Salary coverage 24 → 266. Entry-level 34 → 138.

Somewhere solved (jobs are behind a tRPC API, not on their website), Assist
World added, Cherry Assistant and RAY AI scrapers built, schema extended,
content floor built and approved on three pages, all four new sources
registered in `COMPANY_SCRAPERS`.

Bugs fixed: DNS failure wiping every link and aborting the build; Lever's empty
`descriptionPlain`; `employment_type` rejected on letter casing; a stale
Cherry Assistant pipeline entry that would have unpublished all 21 of its jobs
on the next run.

Rule change: rand-only pay is allowed. Remote Recruitment stays blocked for
being scammy, which is the real reason and is now recorded correctly.
