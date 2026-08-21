# PLAN — platform-category directory

Updated 2026-08-21. Read `CLAUDE.md` first for rules, state and the traps.

---

## HANDOFF — read this first (2026-08-21, evening)

### Where things stand in one line
**Deployed and verified live.** saremotejobs.co.za serves the current build,
both repos have remotes and are clean, and the database has an offsite copy
for the first time.

### The state, in numbers
| | |
|---|---|
| Published in DB / live on site | 788 / **777** |
| Companies (unblocked) / with pages | 168 / 60 |
| Entry-level | 138 |
| With a real pay figure | 266 |
| Agencies listed at `/agencies/` | **13** (3 have the content floor) |

777 vs 788 is not a bug: the link gate filters at build time and does not
write `link_status` back, so 11 jobs with dead apply links stayed published
in the DB and simply did not render. They are re-checked next run.

### Repos — the "only on this machine" risk is closed
| Repo | Holds | Visibility | Head |
|---|---|---|---|
| `Wellew98/sa-remote-jobs` | `site-output/`, deploys via Cloudflare | public | `8270139c` |
| `Wellew98/sa-remote-jobs-pipeline` | code + `data/curated.sql` | **private** | `9e6c6ca` |

Private because `curated.sql` is the entire curated database. The asset is the
data, not the code. Think about that dump before ever making it public.

### What shipped this session
- **Job pages rebuilt.** 4,829px → 1,862px. Leads with the stored `summary`
  (present on 787 of 788 rows and never rendered before); the scraped posting
  folds away but stays whole in the DOM and in the JSON-LD. Eligibility is a
  quoted callout, not a coloured pill. Pay prints the parsed figure above the
  posting's own sentence so the parse is auditable. Apply is in a sticky
  sidebar. 765 of 788 gained a "More from {company}" block.
- **Category pages rebuilt.** Entry-level in full as rows, the rest as a
  ledger with pay. Three of eight categories have no entry-level roles, so
  that band drops out rather than rendering hollow.
- **`/platforms/agencies/` → `/agencies/`**, both old URLs 301'd. The hub is
  gated, not deleted, and returns automatically once a second category has
  members — `/agencies/` will not move again when it does.
- **All 13 agencies listed**, up from 3.
- **Platform-page roles span full width and render 3-up.** Somewhere:
  11,822px → 8,502px.
- **Back links on every company page**, routed by category so an employer
  never reads "back to Agencies".

### Corrections that were not design work
- 252 titles carried source requisition IDs into the H1, `<title>` and
  JSON-LD. `clean_title()` strips digit runs of 5+; 1- and 4-digit ones are
  left alone so "Support Analyst - 2024" survives.
- One published salary was wrong: Turing stored `USD 80-150/yr` where the note
  read `$80-$150K/yr`. Corrected. `fmt_pay()` now refuses to print a figure
  whose magnitude is impossible for its period and reports it at build time.
- Page titles were double-escaped sitewide; 60 platform pages showed a literal
  `&mdash;`.
- **All 813 redirects were 302, not 301** — Cloudflare's default for an
  unqualified rule, despite the docstring. Only visible against the deployed
  site.
- `scripts/dump_db.py` had stopped existing: the 2026-08-20 cleanup moved
  scripts into `scripts/` without re-pointing its DB path, then deleted it.
  The text copy of the curated layer had been frozen since 17 August and its
  `schema.sql` predated the schema change, so a restore would have produced a
  database the build could not read. Restored, wired in as pipeline step 4b,
  restore path tested.

### Two decisions waiting on Wellington
1. One Somewhere row parses as **USD 30,000-100,000/month** from a posting
   that reads `R30,000-R100,000+ USD per month`. Correct the row, or leave it
   as the source states it?
2. Remote Raven cites a now-410 posting as its eligibility evidence, and three
   of its apply links died in this build's gate. Needs a live source, or a
   harder look at whether it belongs.

### NOT redesigned yet — the obvious next job
`/companies/`, `/agencies/` itself, `/categories/` (the index), the guides, and
`build_company_page` generally still use the pre-v3 classes. `/companies/` is
the biggest: it still uses `.company-card--featured`, whose absolutely
positioned stamp forces `padding-right:76px` on the name and leaves every row
ragged — the exact bug `.ent-card` was built to fix.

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

### 1. Finish the content floor for the remaining ten agencies
Add entries to `PLATFORMS` in `scripts/backfill_platforms.py`. It validates the
floor and refuses to write if a field is missing, so a thin entry cannot slip in.
Research each against its own site: eligibility quote + source URL, real pay or
an honest "not published", payment rail only if stated, difficulty grounded in
the real seniority mix (`select seniority, count(*) ... group by 1`), signup URL.

Then `python scripts/backfill_platforms.py` and rebuild.

**Do not shortcut this by setting `platform_category` directly.** That column
doubles as the switch that hands a company the full platform template, so
setting it without the floor produces a page reading "Evidence pending
verification" with no sign-up button. Being listed at `/agencies/` is already
handled separately — `in_platform_category()` selects on `kind`.

### 2. Homepage — Browse by Category to the top
Currently second-to-last in `build_home()` (`scripts/build_site.py`), and
currently *invisible* — the band only renders once a second platform category
has members, so this reads as fixed when it is not. Wellington
asked for it at the top, sliced by **platform category**, with **AI Training as
its own section**. Then: platforms, verified companies, entry-level roles,
latest jobs, guides. No all-jobs list, ever.

### 3. Tier-C long tail
~130 unresearched employers. Demote off the main browse, `noindex` pages with
fewer than ~3 jobs, drop them from the sitemap. Pages stay live so apply links
keep working. Nothing gets unpublished.

### 4. Then the empty categories
Testing and Microtask first — the most entry-level, and we have none of them.
These platforms have **no job boards at all**; you sign up and start. That is
research and writing, not scraping, and it is the bulk of the remaining work.

---

## Small open items

- **Move the daily run out of DeepSeek's peak window** (06:00–10:00 UTC). It is at 08:00 SAST = 06:00 UTC. Midday halves the bill, no code change.
- SupportYourApp and Globaltize: existing Workable scraper, never pointed at them. Low yield (~3 jobs) but nearly free.
- 26 published jobs have `category` NULL (target was under 10).
- Task Scheduler reliability — broken before this session, untouched.
- `update_pipeline.py` pushes `site-output/` nightly but never commits the code
  repo, so `data/curated.sql` regenerates each run (step 4b) and then sits
  uncommitted. Wellington has not decided whether an unattended job should
  push to his repo.
- 88 titles carry an `SU - ` prefix. Not stripped, because `BDR - ` and
  `CFO - ` are in the same column and are real titles. Needs someone who knows
  what SU stands for.
- Every job card repeats the company name, including on that company's own
  page — 94 cards reading "Assist World" under Assist World's own heading.
  That slot could carry pay instead.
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
