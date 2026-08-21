# PLAN — platform-category directory

Updated 2026-08-20. Read `CLAUDE.md` first for rules, state and the traps.

---

## HANDOFF — read this first (2026-08-21)

### Where things stand in one line
The approved redesign is **implemented in the generator and verified in a
browser, but NOT deployed**. saremotejobs.co.za still serves the old design.

### DO THIS FIRST — one build, then push
`site-output/` currently holds a build made with `--skip-links`. **Do not push
it.** The link gate is the whole reason a dead apply link never ships.

```
python scripts/build_site.py          # ~10 min, Workable is paced at 1 req/1.5s
```
Expect roughly: `Alive ~730 | Dead ~5 | Unreachable ~50`. Unreachable are
Workable URLs the host throttled; policy is keep-and-retry-next-run. Then:

```
cd site-output && git add -A && git commit && git push origin master
```
Cloudflare builds on push to `master`. Verify with a real fetch afterwards -
the homepage hero should read 3 stat rows and a "Start here" strip.

### What changed, and where to look
Two of ten page shapes were rebuilt to the canvas artboards:

| Page | Before | After |
|---|---|---|
| Homepage `build_home()` | 5,808px | 3,363px |
| Platform, many roles | 41,379px | 12,003px |
| Platform, no roles | — | sidebar added |

- **Homepage**: left-aligned hero + record card, "Start here" routing strip,
  `.ent-card` grid, entry-level as a **list**, recent postings as a **ledger**,
  guides in a split band. The old page ran seven identical centred sections and
  28 cards of equal weight, which routed nobody.
- **Platform page**: sticky sidebar (at-a-glance, sign-up, contents) so the
  page uses the full 1440 and the CTA never scrolls away. Entry-level roles in
  full, the rest behind a `<details>` fold - all 427 stay in the DOM and the
  sitemap, the fold is display only.
- **CSS** lives in `site-output/assets/style.css` under a marked
  `v3 (2026-08-21)` block. That file is hand-maintained and is **only** in the
  site-output repo - do not lose it.
- **Artboard sources** are in `design/*.dc.html` + `canvas.json`. Edit those and
  re-seed; never edit the published canvas HTML.

### NOT redesigned yet — the obvious next job
These still use the old card classes and look different from the two new pages:
`/companies/`, `/platforms/`, `/platforms/agencies/`, `/categories/*`, the job
pages, `/guides/`. The card sheet in the canvas already resolves six card
classes into three; only `.ent-card` has been applied so far. Doing
`/companies/` and `/categories/` next would make the site consistent.

### Also fixed this session
- **Every company has a real logo** (60 of 60, checked by eye). `fetch_logos.py`
  only guessed at favicons - Cherry Assistant showed a generic black triangle,
  three companies showed initials. There is now a curated `LOGO_OVERRIDES` map
  that wins outright, plus `--only slug,slug` and `--force` to bypass the 7-day
  freshness gate that meant a newly added company never got a logo at all.
- **22 truncated dates repaired.** `normalise_jobs.py` did `published[:10]`,
  correct for an ISO timestamp and destructive for anything else: "August 11,
  2026" was stored as "August 11," and rendered on the site *and in JSON-LD
  datePosted* as a broken date. All 22 recovered exactly from
  `raw_jobs.payload`; the parser is now `to_iso_date()`, which returns None
  rather than a guess.
- **Link checker no longer trusts a 429.** A throttled board could push a dead
  role past the gate - three 410 Gone roles were live. Now per-host pacing
  (`HOST_LIMITS`), backoff, and a still-throttled URL counts as unconfirmed
  rather than alive.
- **`scripts/shoot.py`** - screenshots every page shape at 1440 and 390 with
  Playwright and reports real horizontal overflow. Needs the Playwright
  interpreter, not the pipeline venv:
  `C:/Users/DELL/AppData/Local/Python/bin/python.exe scripts/shoot.py`
- `build_site.py --skip-links` for fast design iteration. Never deploy one.

### Two decisions waiting on Wellington
1. One Somewhere row parses as **USD 30,000-100,000/month** from a posting that
   reads `R30,000-R100,000+ USD per month` - rand symbols, USD label, and the
   normaliser believed the USD. Median is $1,500 and the 90th percentile
   $2,500, so this single row is the whole reason the raw range looks absurd.
   Correct the row, or leave it as the source states it?
2. Remote Raven's page cites a now-410 Workable posting as its eligibility
   evidence. Needs a live source URL.

### Still open from before
- Tier-C long tail (~130 employers) needs demoting and `noindex`.
- Eight platform categories are still empty. The homepage category band is
  written and stays hidden until a second category has members - no edit needed
  when they fill.
- Daily run is at 06:00 UTC, inside DeepSeek's peak window.
- The **code repo has no git remote**: everything but `site-output/` exists only
  on this machine.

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
