# PLAN — platform-category directory

Updated 2026-08-25. Read `CLAUDE.md` first for rules, state and the traps.

**Two plans live in this file.** The platform-directory work is below;
the traffic roadmap is at **ORGANIC TRAFFIC** (phases 0-7, counts verified
against the DB). Phases 1 and 2 shipped 2026-08-25; **Phase 0 is Wellington
signing up for Search Console and blocks judging any of it.**

**Wellington 2026-08-25: content and the blog are the lever.** The sequencing
table in that section is ordered on that basis, and the `marketing-skills`
plugin is installed to serve it. Drafting `.agents/product-marketing.md`
unblocks every content skill and is the first item after measurement.

---

## HANDOFF — 2026-08-29 (company freshness + the dead-link gate)

Wellington asked which listed companies actually refresh daily, and reported
dead apply links on "companies we never looked at recently". Both were answered
against the bot's own snapshot (`origin/main` `974b5e5`), not the stale local DB.

**The answer, measured.** 889 published jobs, 74 companies with listings.
Only **10 companies had a dedicated daily scraper** (731 jobs, 82%). **61
companies (152 jobs) had none** — they appeared only while a posting happened to
match one of `scrape_workable_search.py`'s five fixed queries; 25 of them had not
been re-confirmed that day, three not since 08-13. **3 companies were frozen
entirely** since 08-11 (INFUSE, Lionbridge, 5CA — legacy rows whose `source`
matched no scraper). 343 further company records have no jobs at all.

**Why dead links rendered.** 51 published jobs had NEVER had a link verdict.
Probing all 51 by hand: 28 alive, 3 confirmed 410, **20 throttled**. Workable
rate-limits, a 429 is correctly not a verdict, so those jobs never earned a dead
strike and never retired — dead forever. Five confirmed-dead published jobs
found in an afternoon (Chemin, Cloudlinux x2, ReWorks, TydeCo). Root cause: the
gate checked all ~890 links nightly, tripped the limit early, and ran blind.

**What shipped.**
1. `scrape_workable_companies.py` — per-company daily refresh for the 61.
   Queries the same index BY COMPANY (verified: `?query=Pavago` returns Pavago's
   board), keeping `source`/`source_uid` identical so no URL moves.
   **Cloudlinux excluded (Wellington).** `worth_storing()` gates DISCOVERY only —
   unfiltered this measured ~1,280 new LLM calls against a 250/night cap.
2. `select_links_to_check()` in `build_site.py` — budgeted, backlog-first link
   verification with a per-host cap. First real run: **15 dead verdicts, from a
   baseline of zero.**
3. INFUSE, 5CA and Lionbridge adopted into `COMPANY_SCRAPERS`, with
   `migrate_legacy_sources.py` re-pointing their 6 legacy rows first so the new
   adapters adopt them instead of duplicating them. Lionbridge needed
   `--base-url` support (it is on Lever's EU instance).

**Two bugs found only by running it** — both silently discarded a whole run's
findings, and both are in CLAUDE.md's traps list now: a unicode job title
crashing an ASCII print between the check and the write, and a site-wide "min 40
survivors" floor left inside a function that no longer saw the whole site.

**Not done:** the 61 companies still have no scraper of their own (the search
index is the refresh path, which is enough for freshness); Tier-4's 343 platform
pages are unchanged.

---

## HANDOFF — read this first (2026-08-25)

### Where things stand in one line
**The nightly pipeline now completes.** It never had before — both GitHub
Actions runs since the secrets were added were cancelled at exactly 90 minutes,
and the Windows task had 1 success in 12 attempts. Run `32750399297` finished
`success` in 47m25s, deployed, and saved its cache. The live site is correct and
verified by fetch.

### READ THIS BEFORE YOU BUILD OR PUSH ANYTHING
**The bot now owns the deploy.** It scrapes, builds and pushes `site-output/`
on its own. `site-output/` was resynced at the end of this session (head
`48e86e25`), but **`data/jobs.db` on this machine is still behind** — it holds
821 published against the bot's 836.

Do not build from the local DB and push: you would revert 15 jobs. Either let
the next scheduled run own it, or pull the `jobs-db-<run_id>` artifact from the
Actions run first. Check with
`curl -s https://saremotejobs.co.za/sitemap.xml | grep -c /jobs/` against your
local count before you touch anything.

**Also: `site-output/assets/style.css` lives in the SITE repo, not the pipeline
repo.** Editing it locally and pushing only the pipeline repo ships markup with
no CSS behind it — exactly what happened to the age flag this session, which
went live as unstyled text until it was pushed separately.

### The state, in numbers
| | |
|---|---|
| Published live (sitemap) | **836** |
| Companies with the platform content floor | 14 |
| Platform pages answering "how the money reaches you" | **14 / 14** (was 9) |
| Populated platform categories | 8 / 9 (only Support Platforms empty) |
| Last successful Actions run | `32750399297`, 47m25s, cache saved |

### Repos
| Repo | Holds | Visibility | Head |
|---|---|---|---|
| `Wellew98/sa-remote-jobs` | `site-output/`, deploys via Cloudflare | public | `48e86e25` |
| `Wellew98/sa-remote-jobs-pipeline` | code + `data/curated.sql` | **private** | `cbf458b` |

### What shipped 2026-08-25 (the pipeline session)

**The question was "does the data pipeline work". It did not. Now it does.**

The failure was a deadlock nobody could see:
1. `actions/cache` missed, so the DB was rebuilt from `curated.sql`
2. `dump_db.py` excluded `raw_jobs` entirely, so a rebuilt DB had no
   `content_hash` history and **every scraped row looked new**
3. The run queued 837 normalisations at ~5.8s each and ran out of clock
4. `actions/cache` **only saves on a job that finishes**, so the cancellation
   guaranteed the next run started cold too. It could never converge.

Every night it spent Gemini quota on ~800 normalisations and threw them away.

Fixes, all pushed:
- **`dump_db.py` dumps `raw_jobs` identity + hash columns**, payload empty —
  but **only rows where `normalised_hash = content_hash`**. See the trap below;
  the first cut of this dumped everything and broke ALX Africa.
- **`timeout-minutes` 90 → 330.** Drop to ~120 once a warm-cache run is timed.
- **`NORMALISE_LIMIT`** (250 in CI) caps LLM normalisation per source, reusing
  the `--limit` flag `normalise_jobs.py` already had.
- **`run()` streams**, and children inherit `PYTHONUNBUFFERED=1`. Both halves
  are needed — see the trap below.
- **`scrape_greenhouse_company.py` fixed**: `import pipeline_guard as G` had
  been pasted into the middle of a sentence in the module docstring, so it
  never executed and every run since 08-22 died at `G.mark_seen()` with
  `NameError` after a clean fetch. ALX Africa silently stopped being ingested
  and the pipeline still reported healthy.
- **Windows task `SAJobsUpdate` reconfigured** — `StartWhenAvailable` on, both
  battery restrictions off, 2 retries. It is now the backup, not the primary.

**Result:** 142 normalisations instead of 837; finished in 47m against a 90m
wall; `Cache saved with key: jobs-db-32750399297`.

**The guard was exercised for real and held.** `workable_search` was
429-throttled to a zero fetch on the local run. It was marked `degraded`,
unpublished **0** of its 93 jobs, and `expire_jobs` then skipped it too — two
independent defences on the failure that would otherwise empty the site.

### Also shipped: the editorial audit (was CLAUDE.md item 0 — now DONE)

An audit of all 220 companies and 2,486 job rows found the *data* largely sound
and the *hand-written copy* lying.

- **The AI-training guide asserted South African eligibility for seven
  platforms with no evidence in the DB at all** — Braintrust, Turing, Ethos,
  SME Careers, RemoExperts, Vetto, Lionbridge: zero published jobs, no
  `sa_quote`, `sa_accepted` NULL. It quoted **"$50–$200 per hour" for micro1**
  as "observed rates in our current data" when micro1 has 26 rows and **not one
  carries any salary figure**. It contradicted our own platform pages: it said
  Mercor accepts South Africans while `/companies/mercor/` says "Mercor does not
  name South Africa, and we will not pretend otherwise." Both posts rebuilt from
  the four floored AI-training records; Prolific now named as the platform that
  says no. **Verified gone from the live site by fetch.**
- **Every job page misstated its own verification date.** The footnote
  interpolated `posted_at` into "when we checked it on …", so a role re-scraped
  on 08-22 told the reader "we checked it on 2024-09-27" and the 192 rows with
  no `posted_at` read "on publication". Now uses `last_seen_at`. Live page now
  reads **"when we last checked it on 2026-08-24"**.
- **One fabricated salary killed.** `SU - Sales Manager` published
  **USD 30,000–100,000/month** from a source note reading "R30,000-R100,000+".
  Nulled; the board's USD monthly max dropped from $65,000 to $8,500.
- **Age flags live.** 178 published rows are over 180 days old, oldest
  2024-08-06. Their sources still list them so `expire_jobs` correctly leaves
  them, but a bare date is not a warning. Live page reads
  **"Posted 2024-09-27 · over a year old"**.
- **`payment_methods` filled on the five platform pages that had none** —
  assist-world, somewhere, arc-dev, telus-digital, superprof. All 14 now answer
  "how the money reaches you".
- **Cherry Assistant's 19 composed "Eligible locations: X" strings** stopped
  rendering as pull-quotes nobody wrote (`basis_for()` no longer counts a
  `requirementsSection` we composed as body text).
- **`SU -` resolved** (was open item 10). Somewhere's own API field is
  `isSourcingUnit: true` — **SU = Sourcing Unit**. 470 of their 1,735 listings,
  mapping to 470 of 471 `SU -` titles. These are talent-pool entries, not client
  vacancies. 88 are published on our site as jobs. **Wellington has not yet
  decided what to do with them** — see NEXT SESSION.

### What did NOT get done
- **VirtuHire "fails" in CI — DIAGNOSED 2026-08-26, not IP blocking.** The old
  note here blamed `JSONDecodeError` on IP-based blocking of GitHub's range.
  Wrong. The log shows the fetch succeeds (`Total in raw_jobs: 118`), the
  acceptance test passes (`PASS: Median description >= 800`), and only then the
  crash: a debug `--- SAMPLE PAYLOADS ---` block doing `json.loads(payload)` on
  an empty payload. Empty payloads are expected in CI because the cache-chain DB
  was written by `dump_db.py`, which stores `payload=''` for rows where
  `normalised_hash = content_hash`. Locally the payloads are real, so it never
  reproduced there. Fixed 2026-08-26 by guarding the block.
- The 88 Sourcing Unit listings are still published as ordinary jobs.
- 31 published jobs have never had a link verdict; 4 sit on a dead-link streak.
- 558 of 830 published jobs still carry no pay figure at all.

### Previous session, 2026-08-24 (context — the UI/platform-pages pass)

**Six new platform categories populated**, each with a genuine verbatim
eligibility quote, not an inference:
- **Testing** — Respondent, Testbirds
- **Microtask** — Appen, TELUS Digital (both reclassified from job-scrape
  companies to platforms)
- **Transcription & Writing** — Way With Words (registrations currently
  closed — see `intake_open` below)
- **Developer Platforms** — Arc.dev
- **Tutoring** — Superprof (found via a support-team reply on their own SA
  blog: *"you can only register as a tutor on our platform when you have
  reached the legal working age in South Africa"*)
- **Freelance Marketplaces** — Upwork (their own eligibility article names a
  short exclusion list — Iran, North Korea, Cuba, Crimea/Luhansk/Donetsk,
  Russia, Belarus — South Africa is not on it, and they separately publish a
  South-Africa-specific VAT guide for freelancers)

**Support Platforms stays empty on purpose.** ModSquad, SupportNinja,
Working Solutions, TTEC, Concentrix, Foundever were all checked; three are
confirmed exclusions (Rule 3, on-site BPO), the rest never produced a
verbatim quote. An empty shelf beats a guess.

**The `/ai-training/` vs `/categories/ai-data-training/` duplicate is gone.**
The old job-category page (nine scraped rows from Lionbridge/Volga/Welo Data,
none of them the actual platforms) now 301s to `/ai-training/`, whose four
platform cards lead with those same nine jobs folded in underneath.

**`intake_open` column added** (`companies.intake_open`, via
`migrate_db.py`). `sa_accepted=0` already covered the permanent "no"
(Prolific). Way With Words needed a different flag: eligible, real pay, real
payout rail, but its own site currently says registrations are suspended.
Screenshotting the company page after the first pass caught the sidebar CTA
still saying "Sign up on Way With Words" — a second look found the same
uncorrected "Sign-up open" claim in **four more places**: the company page's
own "Open roles" empty state, and three separate card-rendering functions
(`ent_card`, `platform_card`, `company_card`, `company_card_featured`) used
across the homepage, every category page, `/agencies/`, and `/companies/`.
All five now check `intake_open` and print something true.

**"0 jobs" / "0 roles" / "Open Roles (0)" eliminated sitewide**, in stages,
each caught by the next round of Wellington actually clicking through:
1. Card text ("0 jobs") on zero-job companies → kind-aware ("Sign-up open"
   for a platform, "No live roles" for an agency/board).
2. Category hub and homepage cards dropped "· 0 roles" when a category's
   platforms have nothing live, while keeping real counts elsewhere
   (Agencies still reads "12 platforms · 734 roles").
3. Fixing #2 exposed a real miscount: the homepage's AI Training role total
   only summed the four platforms' own `job_count` (always 0), missing the 9
   roles absorbed from Lionbridge/Volga/Welo Data. Now matches the hub.
4. The worst one, found last: individual pages for companies **without** the
   full platform floor (Braintrust, Ethos, SME Careers, Turing, Globaltize,
   HireSava, Staff Scout, SupportYourApp, 360dialog-gmbh) render through
   `build_company_page()`'s older pre-floor template — a *different function*
   than `build_platform_page()` — which the card-text fix never touched. It
   printed a literal "Open Roles (0)" heading over a completely empty,
   unexplained box. Now says what's true for each.

**`/platforms/` and `/categories/` cards resized**, also in stages. First
pass matched grid column count/width to the homepage's "checked by hand"
cards — visually still wrong, because a cat-card had a heading and one line
against an ent-card's logo + badges + description + footer. Second pass gave
every card its actual category description (already written, in
`PLATFORM_CATEGORIES`, previously unused on the card itself) plus a new
`CATEGORY_BLURBS` dict for the 8 job categories on `/categories/`. Cards now
measure ~170-180px tall against the ent-card's ~265px — closer, not
identical, since a category card has no logo/stamp to fill that space with.

**Every category page's back-link now points to `/platforms/`** ("← All
platforms"), not `/companies/` — was wrong on all 8 category pages via one
shared function (`build_platform_category_page()`).

**Logos fetched for the 7 newest platforms** (Prolific, Respondent,
Testbirds, Way With Words, Arc.dev, Superprof, Upwork) — eyeballed each
against the real brand mark, not just "an image loaded". `fetch_logos.py`'s
routine sweep only covers tier-A or job-having companies; a new zero-job
tier-B platform needs `--only <slug>` or it silently renders initials.

**Two pipeline bugs fixed:**
- `normalise_jobs.py`'s UPDATE path set `is_published` unconditionally on a
  re-scrape, ignoring `retired_reason` — found while restoring 9 AI-training
  jobs that had been wrongly unpublished this session (a user correction:
  "platform listings" means platforms with dedicated pages, not ordinary
  employer job postings like Volga Partners). Now `retired_reason` rows stay
  unpublished regardless of what the fresh scrape says.
- `backfill_platforms.py` was UPDATE-only and silently skipped any platform
  with no existing company row. Added insert-if-missing, mirroring the
  pattern already used in `backfill_tier.py`.

### What 2026-08-24 did not finish (carried forward)
Same three items plan.md has flagged since 08-21, still genuinely open:
homepage category order, the remaining un-floored platforms, and the
fabricated-figures guide bug (CLAUDE.md item 0 — still the single highest
priority, a live Rule 6 breach, untouched this session).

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
7. Sign-up CTA, with the line that we are not the employer and never charge —
   three states now: open, closed-but-eligible (`intake_open=0`), or
   permanently excluded (`sa_accepted=0`)
8. Open roles — entry-level first; **a zero-job state that reads as finished, not broken**

Live examples to copy: `/companies/way-with-words/` (closed-intake — the
three-state CTA test), `/companies/superprof/` (verbatim-quote-from-a-blog-
comment — the thinnest evidence that still cleared Rule 1), `/companies/
somewhere/` (427 jobs, the volume test).

---

## Categories

| # | Category | Status |
|---|---|---|
| 1 | **Agencies & Talent** | Supply done. 9 of 12 have the content floor (Somewhere, Assist World, VirtuHire, Hire Hangar, Cherry Assistant, Hire Overseas, Remote Raven, RAY AI, Globaltize — all added 2026-08-27). |
| 2 | **AI Training** | 5 platforms floored (added SME Careers, Toloka/Mindrift 2026-08-27). 9 roles absorbed from the job-category merge. |
| 3 | **Testing** | 3 platforms floored: Respondent, Testbirds, **UserTesting** (added 2026-08-27). |
| 4 | **Microtask** | 3 platforms floored: Appen, TELUS Digital, **Toloka/Mindrift**. Clickworker checked 2026-08-27 and did NOT clear — only a generic "136 countries" claim, no SA-specific quote. |
| 5 | **Transcription & Writing** | 2 platforms floored: Way With Words, **TranscribeMe** (a named SA contributor testimonial on their own site). Rev, GoTranscript, Scribie checked 2026-08-27 and did NOT clear — see notes below. |
| 6 | **Tutoring** | 6 platforms floored: Superprof, **Preply, italki, Cambly, AmazingTalker, Verbling** — all cleared 2026-08-27 via the same method: a real, named, currently-listed South African tutor on the platform's own site. |
| 7 | **Support Platforms** | **0 rows.** ModSquad, SupportNinja unclear; Working Solutions, TTEC, Concentrix excluded (Rule 3); Foundever softest exclusion. Genuinely nothing ready. Untouched 2026-08-27. |
| 8 | **Freelance Marketplaces** | 3 platforms floored: Upwork, **Contra, Malt** (added 2026-08-27). Fiverr checked again and still did not clear — see notes below. |
| 9 | **Developer Platforms** | 2 platforms floored: Arc.dev, **Toptal** (added 2026-08-27, same "named SA developers on their own site" method). Lemon.io, Proxify, Gun.io still unresearched/inconclusive — see notes below. |
| — | Companies Hiring Directly | ~130 unresearched employers, still to be demoted + `noindex` (unchanged since 08-21). |

**2026-08-27 research method, for next time:** the thing that moved 11 platforms from "likely/unclear" to
floored in one pass was giving up on eligibility *policy* pages (FAQs are frequently vague — "join from
anywhere", "150+ countries" — deliberately so) and instead searching the platform's own site for a real,
named, currently-active South African contributor: a tutor profile, a developer resume, a freelancer hire
page. Every tutoring and developer platform that cleared, cleared this way. Structured data (a country
filter, an open/blocked table, an exclusion list) is the other thing that works when it exists (Toloka,
Malt, UserTesting's client-facing country list) — it beats a marketing quote every time.

**What did NOT clear this pass, and why (do not re-research without new evidence):**
- **Clickworker** — only "136 countries" (unrestrictive, un-checkable); its own signup form's country
  dropdown lists ~727 near-universal options with no filtering, so it isn't a meaningful gate either.
- **Rev** — third-party sources agree South Africa is on Rev's list, but the one Rev help-centre article
  that would confirm it first-party (`Accepted-Freelancer-Locations`) now 404s. Re-attempt only if that
  page resurfaces or a fresh first-party source appears — do not cite the secondary paraphrase as Rev's
  own words.
- **GoTranscript, Scribie** — no SA-specific claim of any kind, not even a broad "worldwide" one for
  Scribie.
- **Fiverr** — still nothing first-party (the exact gap CLAUDE.md already recorded); the signup form is
  behind a bot-check wall.
- **Lemon.io** — the one worth flagging specially: two independent secondary sources both describe the
  same region list with Africa absent, one saying outright "most African countries, including South
  Africa, are currently not accepted." Lemon.io's own pages neither confirm nor deny it. Leaning excluded,
  not confirmed — one more direct attempt at their FAQ/signup form is worth it before calling this either
  way.
- **Proxify, Gun.io** — genuinely thin, no claim in either direction, no named-contributor evidence
  (unlike Toptal/Arc.dev, their talent isn't publicly/individually indexed).

Platform names still listed as "unresearched" above are **research targets,
not verified entries.** Each needs a primary fetch of the platform's own site
producing a verbatim eligibility quote before it can be published — a
secondary source repeating a claim is not enough (see Upwork's own VAT guide
vs. the third-party blogs that "confirmed" Fiverr without ever quoting Fiverr
itself, which is why Fiverr is still not listed).

---

## Agencies & Talent — where it stands

**Updated 2026-08-27 — eight of these moved to "done" this session** (see
CLAUDE.md STATE for the sourced quote behind each). Every board was
re-fetched live on 2026-08-27, not carried over from the 08-19/08-21 counts —
Scalesource is exactly why that mattered: its old count said 15 SA postings,
its live board that day had zero.

| Agency | Jobs (2026-08-27, live) | Content floor | Source |
|---|---|---|---|
| Somewhere | ~430 | **done** | `scrape_somewhere.py` (tRPC) |
| Assist World | ~96 | **done** | `scrape_lever_company.py` |
| HireSava | 0 | no (page-only, pre-floor template) | no board — page only |
| VirtuHire | 124 total, 10/10 sampled = SA | **done** | Workable |
| Hire Hangar | 105 total, 47 = SA | **done** | Ashby |
| Cherry Assistant | live, ZAR-denominated SA roles confirmed | **done** | `scrape_cherryassistant.py` |
| Hire Overseas | 70 total, 3/10 sampled = SA | **done** | Workable |
| Remote Raven | 6 published, 2 confirmed alive | **done** | workable_search |
| RAY AI | 6 (was mis-slugged, see STATE) | **done** | `scrape_teamtailor_company.py` |
| Globaltize | 0 (board empty) | **done** — candidate-facing "Regions we recruit from: ... South Africa" | Workable board exists, empty |
| **Scalesource** | **0 SA of 25 total today** | **REFUSED 2026-08-27** — board turned over from the 08-19 count, no longer names SA anywhere | Workable |
| SupportYourApp | 0 SA found (careers copy + live board search) | **REFUSED 2026-08-27** (re-checked) | Workable board has ~425 roles, 0 named SA today |
| Staff Scout | 0 (own site never names SA; only Glassdoor mirrors do) | **REFUSED 2026-08-27** (re-checked) | 403s everything — page only |

---

## NEXT SESSION — do these in order

### 0. FIRST: resync local state, then watch the 11:00 UTC run
Local `site-output/` is a commit behind the bot and local `jobs.db` is ~15 jobs
behind. `cd site-output && git pull` before touching anything. Then check the
scheduled run: `gh run list --workflow daily`. Success criteria — **restores
from cache** ("Database restored from cache", not "Cache miss"), small
normalise counts, and VirtuHire either recovers or confirms IP blocking. If the
warm-cache run is quick, drop `timeout-minutes` from 330 to ~120.

### 1. ~~The fabricated-figures guide bug~~ — DONE 2026-08-25
Both guides rebuilt from the floored platform records, verified gone from the
live site by fetch. See the handoff above. **Do not re-open; do check any NEW
prose against the DB before publishing it.** The rule that came out of it is in
`guides_content.py`'s docstring: a platform may be named as accepting South
Africans only if `companies.sa_quote` holds a verbatim published statement.

### 1b. Decide what to do with the 88 Sourcing Unit listings
`SU -` means **Sourcing Unit** — Somewhere's own `isSourcingUnit: true` field.
These are talent-pool entries, not client vacancies, and 88 are published as
ordinary jobs (10.6% of the board), including "SU - Chief Executive Officer".
Wellington asked to investigate before acting; the investigation is done and
the flag is machine-readable, so this is now purely his call: unpublish, label,
or leave. **Do not act without asking.**

### 2. Homepage — Browse by Category to the top
Still second-to-last in `build_home()`. Wellington asked for it at the top,
sliced by platform category, AI Training as its own section. This session
only fixed the role-count math inside that section (it was silently showing
0 instead of 9 for AI Training) — the position itself is unmoved.

### 3. ~~Finish the content floor for the remaining un-floored platform-kind companies~~
**DONE across three sessions.** Braintrust, Turing, RemoExperts (08-26); SME
Careers (08-27, via its own jobs API, not the Indeed snippets that blocked it
before). Ethos and Vetto stayed refused both times they were checked — treat
that as settled, not merely unattempted.

**Do not shortcut this by setting `platform_category` directly** without the
floor fields — the validate() gate in `backfill_platforms.py` refuses a thin
entry, but nothing stops someone editing the DB directly and producing the
exact "Evidence pending verification, no sign-up button" page Prolific hit
in the 08-22 session.

### 4. The ~24 "likely"/"unclear" platforms from the 08-23 research pass
Full list by category above. Each needs one more primary-source attempt —
several already have a plausible secondary source (news mentions, third-party
guides) but no direct quote from the platform's own site, which is what Rule
1 actually requires. Upwork and Superprof both cleared this bar this session;
the method that worked was fetching the platform's own help-center/support
articles directly (via `r.jina.ai/<url>` proxy when a direct fetch 403s),
not trusting a search-engine synthesis of what the platform "probably" says.

### 5. Tier-C long tail
~130 unresearched employers. Demote off the main browse, `noindex` pages with
fewer than ~3 jobs, drop them from the sitemap. Pages stay live so apply
links keep working. Nothing gets unpublished. Unchanged since 08-21.

### 6. ~~Ten agencies still lack the content floor~~
**DONE 2026-08-27 for seven of ten** — VirtuHire, Hire Hangar, Cherry
Assistant, Hire Overseas, Remote Raven, RAY AI, Globaltize. **Three refused
on fresh evidence, not skipped:** Scalesource's board turned over to zero SA
postings since the 08-19 count; SupportYourApp and Staff Scout still have no
first-party SA evidence. See the Agencies table above and CLAUDE.md STATE.

---

## ORGANIC TRAFFIC — the plan (written 2026-08-25)

Session goal was traffic. This is the whole roadmap, phase 0 to 7, with the
inventory counts checked against the DB rather than guessed. **Phases 1 and 2
were largely built the same day** — marked DONE below. Everything unmarked is
open.

### Ground truth, verified against `data/jobs.db` (local: 821 published, bot: 836)

There is **no `validThrough`, `expires_at`, `job_location` or `apply_deadline`
column.** Any expiry date is derived, which makes it a Rule 6 decision.

| Field | Non-null of 821 | Note |
|---|---|---|
| `workplace_type` | 821, all `remote` | Rule 3 guarantees it |
| `source`, `source_uid` | 821 | usable as schema `identifier` |
| `sa_evidence`, `evidence_basis`, `summary` | 821 | `location_field` 502 / `quote` 319 |
| `first_seen_at`, `last_seen_at` | 821, NOT NULL | |
| `category` | 814 | 8 slugs |
| `specialty` | 815 | free text, **2,911 distinct — unusable until normalised** |
| `seniority` | 763 | Entry 132 |
| `employment_type` | 726 | Full-time 525, Contract 110, Part-time 83, Freelance 8 |
| `posted_at` | **627** | 194 undated |
| `salary_min` | 263 | period: `mo` 258 / `hr` 8 / `yr` 5 |
| `salary_zar_min` | **0** | column exists, never populated |
| `job_countries` >=1 row | 772 | South Africa on 766; **0 of the 22 `global` rows** |
| company `domain` | 220/220 | bare host, e.g. `ethos.com` |
| company `logo_path` | 173/220 | 164 files on disk |

**Supply is concentrated:** 821 jobs from 52 companies; 8 companies hold 719
(Somewhere 425, Assist World 98, VirtuHire 83, Hire Hangar 69, Cherry Assistant
22, Pavago 17, Hire Overseas 11, ReWorks 9). The other 44 average 1.9 each.

**All 14 floored companies carry `sa_quote` + `pay_note` + `payment_methods` +
`difficulty` + `signup_url`** (checked row by row); 6 also have `intake_note`.
A 15th, `hiresava`, has an `sa_quote` but no `platform_category`, so it renders
the pre-floor template.

**Internal link graph, computed from the 1,743 built HTML files:**

| Target | In-links |
|---|---|
| `/categories/{slug}/` | 51-98 (median 98) |
| `/ai-training/`, `/agencies/` | 15, 14 |
| `/testing/`, `/microtask/` | 4 each |
| `/tutoring/`, `/transcription/`, `/freelance-marketplaces/`, `/developer-platforms/` | 3 each |
| `/guides/{slug}/` | 3 and 2 |
| `/companies/{slug}/` | median 2, min 1 |
| `/privacy/`, `/terms/`, `/disclaimer/`, `/contact/` | **0** |

The eight platform-category pages carry the site's entire thesis and have 3-15
in-links each. No job, company, category or platform page links to a guide.
`/privacy/`, `/terms/`, `/disclaimer/`, `/contact/` are built and live but
unreachable from any page; `/contact/` is nevertheless in the sitemap.

---

### Phase 0 — Measurement — **DONE 2026-08-25 (Wellington)**

GSC verified as a **Domain** property (DNS TXT
`google-site-verification=GG85E4glnosqHNsWuSO0HbkO3DVzIVLPwywEa6s6ueA`),
sitemap submitted, and Cloudflare Web Analytics live and collecting.

**DAY-0 BASELINE — last 24h, bots excluded, 2026-08-25:**

| Metric | Value |
|---|---|
| Visits | **4** |
| Page views | 128 |
| Pages per visit | 32 |
| Page load time | 431 ms |
| LCP P50 / P75 / P90 / P99 | 412 / 532 / 788 / 1,820 ms |
| LCP rated Good | **100%** |
| Top URLs | `/`, `/platforms/`, `/categories/`, `/companies/virtuh...`, `/about/` |

**Read this honestly: 4 visits at 32 pages each is Wellington browsing his own
site, not traffic.** That is the point — it is a true zero, recorded before
anything shipped, so Phase 1 has something to be measured against. Re-read at
day 14 and day 42.

**Two things the baseline already tells us:**

1. **No `/jobs/` page appears in the top URLs.** Job pages are 839 of ~940 URLs
   — 89% of the site — and are getting no views at all. Everything landing is
   hitting nav pages. That is exactly what Google Jobs (Phase 1) and internal
   linking (5.2) exist to change, and it is the number to watch.
2. **LCP is already excellent — 100% Good, P75 at 532 ms.** This **demotes
   Phase 2.4's font-weight reduction** from a real item to a nice-to-have. Ten
   font files across three families sounds wasteful, but the measurement says it
   is costing nothing. Do not spend a session on it. The `preconnect` that
   shipped was worth it; the diet is not.

**Still open in Phase 0:** read the GSC **indexed count** and the **Job postings**
enhancement report and record both — neither is visible from outside an
authenticated session. Do it AFTER the nightly run deploys the Phase 1 markup,
not before, or the verdict is on markup that has already been replaced.

**Unverified:** whether CF Web Analytics breaks out 821 distinct `/go/` paths or
truncates path cardinality. The `/go/` interstitials are the apply-click
conversion metric; check after a week of data before building on them.

How it was done, kept for reference:

- **0.1 Google Search Console** — added as a **Domain** property (DNS TXT at
  Cloudflare), not URL-prefix. Domain type is what unlocks the **Job postings**
  enhancement report, the only feedback loop that shows whether Phase 1 landed.
  Submit `sitemap.xml`, then URL-inspect three job pages for an authoritative
  structured-data verdict.
- **0.2 Bing Webmaster Tools** — import from GSC, one click. Feeds Copilot and
  DuckDuckGo.
- **0.3 Cloudflare Web Analytics** — Pages > sa-remote-jobs > Settings > Web
  Analytics > Enable. **Leave `CF_ANALYTICS_TOKEN` unset** or every pageview is
  counted twice (`build_site.py:127-134`).
- **0.4 Do NOT add GA4.** Cookie consent and POPIA obligations for a metric
  Cloudflare already gives.
- **0.5 Freeze the baseline:** at 08-25 it is 939 sitemap URLs, 836 job pages,
  0 valid JobPostings, 0 in GSC. Record impressions, clicks and "Job postings —
  valid items" at day 0, 14, 42.

**Unverified:** whether CF Web Analytics breaks out 821 distinct `/go/` paths or
truncates path cardinality. The `/go/` interstitials are already the
apply-click conversion metric; check after a week of data before building
anything on top of them.

---

### Phase 1 — JobPosting structured data — **DONE 2026-08-25** (`3f6cecf`, `5e92543`)

Before this, **no job page satisfied Google's required-property set**, so the
site was never in the Google Jobs auction at all. That box sits above organic
results and is entered on structured-data validity and freshness rather than
domain authority — the one surface where 821 evidence-carrying listings can
out-compete Indeed and PNet.

Shipped, all inside `job_ld_json()`:

- **1.1** `esc()` removed from inside the JSON (155 titles shipped a literal
  `&amp;`). Output now escapes `<` so a `</script>` in a scraped description
  cannot end the tag early.
- **1.2** `datePosted` falls back to `first_seen_at`. Empty dates 193 -> 0.
- **1.3** `jobLocation` deleted (it was `fmt_loc(sa_evidence)` — evidence
  quotes, not addresses). `jobLocationType: TELECOMMUTE` on all 809.
  `applicantLocationRequirements` sourced from `job_countries`, emitted on 760.
  **Implemented as South Africa only, not the full country array** — 198
  distinct free-text values on published rows include `LATAM` (37) and
  `Latin America` (45), which are not countries. The ISO-3166 allowlist that
  would let the full list ship is still open, and is a normalisation job.
- **1.4** `employmentType` mapped to the enum; unmapped omits the key.
  **Still open:** move the map beside `TYPE_SYNONYMS` in `normalise_jobs.py` so
  both files share one vocabulary.
- **1.5** `baseSalary` now clears `pay_is_plausible()` — the same gate the
  visible page uses. It did not before, and one live listing paying **$15-$27
  per completed task** was telling Google **$15-$27 per month**. Currency is
  never assumed and `unitText` is never defaulted.
- **1.6, 1.7** `hiringOrganization.url` / `.logo` / `.sameAs`, and `identifier`
  from `source` + `source_uid` so Google can de-duplicate against the source
  board instead of collapsing us.
- **1.8** `validThrough` = `last_seen_at + expire_jobs.MAX_AGE_DAYS`, imported
  so the two cannot drift. **Clamped:** if the window has already closed on a
  still-published job, the field is omitted — that state means
  `degraded_sources()` skipped the row, so we do not know the expiry, and a
  past date would tell Google the job is dead while the page still shows it.
  The count prints at the end of every build grouped by source, so a degraded
  scraper announces itself instead of quietly shrinking the Jobs footprint.
- **1.9** `directApply: false` — applications happen on the employer's site.

**Still open from Phase 1:** the `len(desc) < 300` gate is correct and stays,
but the 12 affected slugs should print in the build summary next to
`IMPLAUSIBLE_PAY` (1.10). A silent gate is a bad diagnostic. Also worth a
regression test asserting *every `baseSalary` in the built output corresponds
to a page that renders a pay figure* — that divergence is invisible to
screenshots, which is this site's normal verification method.

**Do not judge before day 42.** Google typically takes 2-6 weeks to surface a
new job board, and indexing 836 pages on a zero-authority domain is itself the
constraint.

---

### Phase 2 — `page()` head — **DONE 2026-08-25** (`3f6cecf`, site repo `4ef68d7a`)

- **2.1** Open Graph + Twitter Card on all 921 pages. **WhatsApp is the
  constraint, not Facebook** — it is how this audience actually passes jobs
  around, it needs an absolute `og:image` URL, and it silently drops images
  much over ~300 KB. Tags reuse `page()`'s raw title/desc and escape once; the
  already-escaped versions would reproduce the `&amp;amp;` bug.
- **2.2** One static 1200x630 card at `/assets/og-default.jpg`, **52 KB JPEG**
  (the PNG was 418 KB and would have killed the preview). Carries no job
  counts — these get cached for a long time and a stale figure on an image
  nobody can re-render is exactly the drift Rule 6 exists to prevent.
- **2.3** Full favicon set. `/favicon.ico` was a live 404. Generated from
  `LOGO_SVG` by `scripts/make_brand_assets.py` (dev tool, Playwright
  interpreter, not in the pipeline).
- **2.4** `preconnect` for both font origins. **Still open:** ten font files
  across three families is too many — audit `style.css` for which weights are
  actually used and drop the rest.
- **2.5 Still open:** no `_headers` in `site-output/`. Immutable caching for
  `/assets/*` (already cache-busted with `?v={BUILD_TS}`), plus
  `X-Frame-Options` and `Permissions-Policy`.
- **2.6 Deliberately skipped:** no `hreflang` (single language, single market —
  noise). `page()` now takes a `robots=` argument but it is applied to nothing;
  the tier-C `noindex` is its own item.
- **2.7 Also open:** `og:image:alt`.

---

### Phase 3 — Sitemap. About an hour, not started.

`build_sitemap()` stamps all 939 URLs with the same `datetime.now()` every
night. A sitemap claiming every page changed last night, every night, is one
Google learns to ignore — and it throws away the one genuine freshness signal a
job board has.

Per-URL `lastmod`, all from data on hand: job pages -> `last_seen_at`; company
pages -> `MAX(last_seen_at)` of their published jobs, falling back to
`updated_at` / `verified_at` for the 20 with none; category and
platform-category pages -> `MAX(last_seen_at)` of members; guides -> the
`date` in `guides_content.POSTS`; static pages -> a constant, or omit.

Also: **drop `/contact/` from the sitemap** until it has content (a 3 KB stub
with zero in-links submitted for indexing is a thin-content signal for
nothing), same for `/faq/` unless 6.6 fills it. And in `build_redirects()`, the
eight doorway rules point at `/jobs/`, which itself redirects to `/categories/`
— a 301 -> 301 chain. Point them straight at `/categories/`.

---

### Phase 4 — Schema beyond JobPosting. Not started, except 4.5.

- **4.1 `FAQPage` on the 14 platform pages — highest value here, and it needs
  no new prose.** `build_platform_page()` already renders four literal
  questions as `<h2>`s: *"Can a South African join?"*, *"What it pays"*, *"How
  the money reaches you"*, *"How hard is it to get in?"* The answers are
  `sa_quote`, `pay_note`, `payment_methods`, `intake_note`/`difficulty` — and
  all 14 floored companies have all five fields. **Safe under the verbatim rule
  by construction:** build it from the identical variables in the identical
  function, never re-query, and the markup cannot say anything the page does
  not. Intent match is exact — "does Upwork accept South Africans", "how does
  Superprof pay you in South Africa". Judge it on platform-page impressions,
  not on whether rich results display; Google has narrowed FAQ display to
  authoritative sites.
- **4.2 `Organization` + `WebSite` on the homepage.** The precondition for
  "SA Remote Jobs" ever resolving as a brand entity. **Skip `SearchAction`** —
  there is no on-site search and claiming one is a fabrication of its own kind.
- **4.3 `BreadcrumbList`** on job, company and category pages. Google renders
  breadcrumbs in place of the URL on mobile, a real CTR gain on a path like
  `/jobs/senior-executive-assistant-somewhere-a3f2/`. **Ship the JSON-LD before
  the visible markup** — JSON-LD needs no CSS, so it skips the cross-repo dance
  entirely, and Google accepts it without a visible trail.
- **4.4 `ItemList`** on `/categories/{slug}/`, `/companies/` and the eight
  platform-category pages. Cheap, marginal, same pass as 4.3.
- **4.5 `BlogPosting` on the guides — DONE 2026-08-25**, along with the
  `esc(post['title'])` double-escape in `build_guide_page()` that was latent
  until a guide title contained an `&`.

---

### Phase 5 — Internal linking. Free PageRank currently thrown away. Not started.

- **5.1 Homepage -> the 7 individual `/categories/{slug}/` pages.** It links to
  `/categories/` and the platform-category pages, but to zero job-category
  pages. **This is the same edit as "Browse by Category at the top, sliced by
  platform category"** already open above — do both in one pass.
- **5.2 Job page -> guides. The single largest link-equity redistribution
  available, and about a dozen lines.** 821 pages link to a guide zero times.
  Link the AI-training guide from `ai-data-training` roles and the "what can
  South Africans actually get" guide from everything else. It also fixes a
  reader problem: someone on their first remote-job search lands on a listing
  with nowhere to learn how any of it works.
- **5.3 Company/platform page -> its jobs' categories.** Somewhere spans 8
  categories at 22-115 jobs each.
- **5.4 Category page -> populated platform-category pages.** This is what
  lifts those eight off 3-15 in-links. Link only populated ones —
  `/support-platforms/` is deliberately empty under Rule 1.
- **5.5 Footer -> `/privacy/`, `/terms/`, `/disclaimer/`, `/contact/`.** Zero
  in-links today. Beyond crawlability, visible policy and contact links are an
  E-E-A-T signal, and *"is this site legitimate or another remote-work scam"*
  is the exact question this audience is asking. Cheap trust.
- **5.6 Visible breadcrumbs** — after 4.3, and only once the CSS is in the site
  repo.
- **5.7 "Similar {category} roles"** from other companies. "More from
  {company}" already exists, but Somewhere holds 425 of 821 jobs, so
  company-siblings alone keeps half the site linking only to itself.

---

### Phase 6 — Content and programmatic SEO that cannot breach the verbatim rule.

**The safety principle.** The verbatim rule binds claims about *a named
platform's stance on South Africans*. It does not bind (a) counts computed from
the DB at build time, (b) a job's own attributes, (c) generic descriptions of
what a role type involves — `CATEGORY_BLURBS` is already exactly this pattern
and its comment says why. **Every template below stays inside (a), (b), (c),
and none names a platform's SA stance in generated prose.**

The structural protection: a generated page renders counts and listings, and
quotes `sa_quote`/`sa_evidence` only through the helpers that read straight
from the DB. **A programmatic page must never contain a hand-written sentence
about a specific platform.** That is what went wrong in the guides, and a
template that can only interpolate DB values cannot repeat it.

- **6.1 `/categories/{slug}/entry-level/` — the best intent match on the site**,
  given the stated ideal user. Inventory: admin-VA 46, sales-BD 44,
  customer-support 12, marketing 8, finance 8, design 5. **Six pages clearing a
  >=5 gate.** software-IT has 2 and ai-data-training 4 — they must NOT get a
  page. Enforce the minimum in code, as `build_categories_index()` already does
  with `>= 3`, and let a page vanish when it drops below. **That gate is what
  keeps this from being doorway pages.**
- **6.2 `/categories/{slug}/with-pay/`** — admin 69, sales 60, marketing 43,
  software-IT 30, finance 30, support 12, design 11. Seven pages. 558 of 821
  postings publish no figure, so a page showing only those that do is a real
  service, not a slice for its own sake.
- **6.3 `/categories/{slug}/part-time/`** — admin-VA 43, marketing 11, finance
  9, sales 9, design 5. Five pages. Students and second-income seekers.
- **6.4 Skill/tool pages — curated allowlist of ~15-20, never auto-generated.**
  76 skills clear 20 jobs but the head terms are worthless as queries
  (`communication` 261, `attention to detail` 65). The searchable ones are
  tools: Excel 86 combined, HubSpot 79, SEO 46, Canva 44, cold calling 43,
  video editing 37, Salesforce 36, appointment setting 34, Python 32.
  **`job_skills` needs case-folding and deduping first** — that is a
  prerequisite in `normalise_jobs.py`, not an afterthought.
- **Do NOT build `/specialty/` pages** — 2,911 distinct free-text values with
  `Sales` / `Sales and Business Development` / `Sales Development` as three
  separate strings. Normalisation project first.
- **6.5 Do NOT build company x category pages.** 20 combos clear 8 jobs but 8
  are Somewhere, and they would near-duplicate both the company page and the
  category page.
- **6.6 Fill `/faq/`** (currently a 3 KB stub, in the sitemap). Answer from the
  DB: how many platforms are verified and what "verified" means here, whether
  the site charges (no), whether it is the employer (no), how eligibility is
  decided, how often listings are re-checked (21 days), what "over a year old"
  means on a listing. Every answer traces to a rule or number that exists. Then
  mark it up with `FAQPage`. Same for the other stubs.
- **6.7 Guides — highest ceiling, needs the most discipline.** Two posts is not
  a content programme, but `guides_content.py`'s docstring records what happens
  when this is done carelessly. **The fix is structural: counts and figures in
  guide bodies must be computed at build time, not typed.** Today's guide says
  "830 listings"; the DB says 821 local / 836 live. **It is already drifting
  again.** Give `POSTS` a token-substitution pass so `{{total_published}}`,
  `{{category_count:admin-virtual-assistance}}` render from the DB — that turns
  a known weakness into a structural guarantee and makes new guides cheap and
  safe.
  Safe topics, in intent order: how to tell a remote-work scam from a real
  listing; what "remote" actually means on a job ad and why it usually excludes
  South Africans; how to read an eligible-countries field; entry-level work
  with no experience; what remote pay actually looks like on this board (all
  figures computed). **Payment-rail articles stay absent** — they need
  Wellington's review.

---

### Phase 7 — Off-site distribution.

Organic search on a young domain with no backlinks is slow no matter how good
1-6 are. The fastest realistic traffic is not search; it is the sharing
behaviour Phase 2 exists to serve.

- **7.1 WhatsApp-first sharing.** Now that OG is fixed, add a share button on
  job and platform pages (`https://wa.me/?text=...`). Highest-leverage off-site
  item.
- **7.2 Facebook Groups.** SA job-seeking groups are large and active in a way
  LinkedIn is not for entry-level. Post value, not links: "12 admin roles this
  week that name South Africa in the posting", link once. **Wellington's own
  account — never sign him up for anything.**
- **7.3 A weekly digest — do NOT build unasked.** Every ingredient exists, but
  no email lists until there is real traffic.
- **7.4 The AI-crawler finding — CORRECTED 2026-08-25.** Cloudflare prepends a
  managed block to `robots.txt` that is not in either repo. It blocks the
  **training** crawlers only: `GPTBot`, `ClaudeBot`, `CCBot`, `Google-Extended`,
  `Applebot-Extended`, `Amazonbot`, `Bytespider`, `meta-externalagent`. The
  **citation** agents are all allowed — `OAI-SearchBot`, `ChatGPT-User`,
  `PerplexityBot`, `Claude-SearchBot`, `Claude-User`, plus `Googlebot` and
  `Bingbot`. An earlier draft of this plan said the block "closes off ChatGPT /
  Claude / Perplexity citation entirely"; **that was wrong.** A chatbot asked
  "which platforms accept South Africans" can already fetch and quote the site.
  What is refused is training use, stated as an explicit rights reservation
  (`search=yes, ai-train=no, use=reference`). **That is the right setting;
  nothing to change.** Worth knowing it is a dashboard toggle — if it is ever
  switched off the reservation disappears with no commit anywhere to show it.
- **7.5 Do not buy links, swap directories, or spin up satellite sites.** A
  site whose whole value proposition is "we do not fabricate" cannot afford a
  link profile that looks bought.
- **7.6 Digital PR, later.** The linkable asset here is the honest negative
  finding — *"of 821 remote listings open to South Africans, 558 publish no pay
  figure at all"*, or *"Prolific, the platform every list recommends, does not
  accept South African residents"*. Checkable, publishable, the sort of thing a
  South African careers publication would cite. Needs 6.7 first so the numbers
  are computed and can be stood behind.

---

### Sequencing from here — content/blog is the lever (Wellington, 2026-08-25)

**Wellington's call: content and the blog are the lever.** The original draft of
this plan ranked Phase 6 fifth of six as a "multi-session compounding asset".
That ranking is superseded. Content moves up; the remaining technical items are
cheap and stay ahead of it only because they are hours, not sessions.

| # | Item | Effort | Leverage |
|---|---|---|---|
| ~~0~~ | ~~GSC + Bing + CF Analytics~~ | 1 hr, Wellington | **DONE 2026-08-25** (GSC/CF Analytics; Bing still open — runbook 0.2) |
| ~~P~~ | ~~`.agents/product-marketing.md`~~ | ~1 hr | **DONE 2026-08-25** |
| ~~3~~ | ~~Per-URL `lastmod` + redirect chain~~ | 1 hr | **DONE 2026-08-25 (this session).** Verified: companies whose newest job dates to 08-11/08-13 now show that in the sitemap instead of the build date; 8 doorway-page 301-into-301 chains found and fixed. `/contact/` also dropped from the sitemap (0 in-links). |
| ~~5.2~~ | ~~Job page -> guides (821 in-links to 2 pages)~~ | ~1 hr | **DONE 2026-08-25 (this session).** All 839 job pages now carry a "Worth reading first" card; a floored `platform_category` company's jobs would additionally link the matching guide (none currently do — the 4 ai-training-floored companies all sit at 0 published jobs). |
| ~~**6.7**~~ | ~~**Guides: token-substitution**~~, then a real posting cadence | **multi-session, the main line of work** | **Token-substitution part DONE 2026-08-25 (this session).** `remote-jobs-south-africans-can-get-2026` now computes every board-wide number (totals, per-category, per-company, USD/ZAR pay percentiles) from the live DB at build time via `compute_guide_tokens()`/`guide_posts_rendered()` in build_site.py — an unresolved `{{token}}` fails the build rather than shipping brace text. **Still open: the actual posting cadence** — this session fixed the one guide that was drifting, it did not write a new one. See 6.8. |
| 6.8 | Write the next guide(s) | ~a session each | **Draft written 2026-08-26, deliberately UNWIRED** - `drafts/guide-3-spotting-remote-work-scams.md` (scam-spotting, 6.7's top-ranked safe topic). Imported by nothing; names only Prolific, which carries a verbatim `sa_quote`. Every board figure is a placeholder resolved by `compute_guide_tokens()`. **Needs Wellington's read before it is added to `POSTS`** - strip its reviewer header when wiring. |
| ~~6.1-6.3~~ | ~~Programmatic category slices~~ | ~a session | **DONE 2026-08-26.** 18 pages built behind a `>= 5` inventory gate enforced in code (`_slice_eligible_cats()` / `category_slice_inventory()`), so a page vanishes when supply drops - that gate is what keeps these from being doorway pages. `ABSORBED_JOB_CATS` excluded, so nothing is built under `ai-data-training`. Every parent category links its own slices via `category_slice_link()`, which returns `None` below the gate: nothing on the site can link a slice that will not be built. |
| ~~4~~ | ~~FAQPage, Organization, breadcrumb JSON-LD~~ | ~half a day | **DONE 2026-08-26/27.** `FAQPage` on all 17 floored platform pages, built from the same variables the page renders and only for blocks that actually render. `Organization` + `WebSite` on the homepage; **no `SearchAction`** - there is no on-site search and claiming one is its own fabrication. `BreadcrumbList` on every job, company, category and slice page; `ItemList` on the list-shaped pages. **Breadcrumbs and chips initially reached the floored builder only** (17/73 company pages) - see the CLAUDE.md hard-won entry on two page builders. |
| ~~5.1, 5.3-5.5~~ | ~~Rest of internal linking~~ | ~half a day | **DONE 2026-08-26/27.** 5.1 homepage -> all 7 job-category pages (was zero). 5.3 category chips on all 18 companies whose roles span 2+ categories, via the shared `category_chip_links()`. 5.4 category -> populated platform-category pages only (`/support-platforms/` is deliberately empty and has no page). 5.5 footer -> `/privacy/`, `/terms/`, `/disclaimer/`, `/contact/`, all four previously at zero in-links. **`/contact/` now has an in-link, which was the stated reason it was dropped from the sitemap on 08-25 - re-adding it is a live judgement call, not an oversight.** |
| ~~7.1~~ | ~~WhatsApp share button~~ | ~1 hr | **DONE 2026-08-26.** `wa.me` share on all 731 job pages and 17 platform pages via `whatsapp_share_link()`. Its `.wa-share` CSS lives in the SITE repo and had to be committed there separately - it sat uncommitted on a branch with no commits and was one `git checkout -- .` from being lost. |
| 7.2 | Facebook groups | ongoing, Wellington | Where the content actually gets read |

### The 2026-08-26/27 batch (hermes, then a review pass)

On branches `hermes/batch-2026-08-26` (pipeline) and
`hermes/css-batch-2026-08-26` (site). **Not merged** - see the note at the
end of this section.

**Pipeline hygiene.** CI `timeout-minutes` 330 -> 120, its precondition
finally evidenced (two consecutive warm-cache runs, 35m08s and 37m45s).
VirtuHire fixed - and **the recorded diagnosis was wrong**: plan.md said
IP-blocking of GitHub's range, but the log shows the fetch succeeding (118
rows) and the acceptance test passing, then a crash in a debug
`--- SAMPLE PAYLOADS ---` block doing `json.loads('')` on a settled row that
`dump_db.py` writes with an empty payload. Guarded, not deleted. The
"move off DeepSeek's peak window" item was closed as obsolete twice over -
DeepSeek is gated behind `allow_paid` and the cron is already outside that
window.

**The Windows backup task was disabled**, and the evidence was worse than
the record. `SAJobsUpdate` ran daily with no `--skip-push` and no `git pull`;
on 08-25 it built from the stale local DB and committed
`961 files changed, 4719 insertions, 6752 deletions`, deleting hundreds of
job and company pages, then failed at the push **only because DNS could not
resolve github.com**. Root cause of its constant dying: it was registered
`LogonType: Interactive`, so any session disturbance killed it
(`0xC000013A`) - 14 scheduled starts, one clean exit. The 08-25
reconfiguration fixed the battery flags and never touched the logon type.

**Observability.** `scripts/smoke_test.py` added and wired into `daily.yml`:
key pages 200, and a guard on the job count dropping more than ~20% against
the build that just ran. It sends a browser UA and a real `Accept` header,
and separates a network failure from a real 404 - all three are documented
traps. A registry self-check now runs at `update_pipeline.py` import: every
`scripts/scrape_*.py` must be scheduled or explicitly `RETIRED`. A table
would not have helped - the failure mode is forgetting an entry, and you
would equally forget a row.

**Tier 4 - the floor went 14 -> 17.** Braintrust (South Africa named in
their own supported-countries payout list) and Turing (their own SA
recruiting page addresses engineers "based in South Africa"; pay honestly
recorded as *Not published*, since they decline to state rates). RemoExperts
was added on rex.zone's per-posting `Available in: All Countries` field,
confirmed by Wellington against a dated screenshot on 2026-08-27; its
`sa_quote` was **reordered on 08-27 to lead with that affirmative evidence**
rather than opening on the caveat that they never name South Africa. The
caveat is still there, at the end - the facts did not change, the order did.
**Ethos, SME Careers and Vetto were checked and refused**; reasons in
CLAUDE.md's STATE section so nobody re-runs that research.

**What the review pass had to fix afterwards.** The batch shipped
breadcrumbs and category chips into `build_platform_page()` only, leaving
**17 of 73** company pages with a `BreadcrumbList` and **2 of 18**
qualifying companies with chips. Both are now behind shared helpers
(`company_crumbs()`, `category_chip_links()`) that both page builders call.
A latent bug went with them: the chip filter tested `in CATEGORY_LABELS`
while its own comment claimed absorbed categories were excluded, so a
company with `ai-data-training` roles spanning 2+ categories would have
linked a URL that 301s. It never fired; it would have.

**Also done 2026-08-25 (this session), not in the original table:** the
Phase 1 leftovers plan.md had flagged as still open — **1.10** (the 13
jobs that get no JobPosting markup at all now print in the build summary,
same shape as `IMPLAUSIBLE_PAY`) and **1.r** (build now fails outright if a
job's JSON-LD ever carries a `baseSalary` its own page does not render a
figure for — verified it does not currently fire). Also **2.5** (`_headers`
file for Cloudflare Pages — security headers plus immutable caching on the
cache-busted CSS/JS) and **2.7** (`og:image:alt`/`twitter:image:alt`,
describing the actual card rather than a generic label). **1.4b** (move
`EMPLOYMENT_TYPE_MAP` into `normalise_jobs.py`) is still open — it touches
the LLM normalisation path and this session had no `.env`/API key to run
and verify it against, so it was left rather than shipped unverified
(Rule 4/9).

**1.4b resolved 2026-08-27, verified against a live run, not just code
review.** `normalise_jobs.py` already had the mechanism this item asked for
(`ALLOWED_TYPES` + `TYPE_SYNONYMS` in `validate()`, canonicalising to exactly
`Full-time|Part-time|Contract|Freelance|Internship|None`) — it just predates
the one legacy row still in `jobs` (`"Freelance / Independent Contractor"`,
job 69, from before that canonicalisation existed). Ran
`normalise_jobs.py --source virtuhire` for real (10 pending rows, free tier,
$0 charged) and confirmed every fresh `employment_type` came back inside the
allowed set with zero drift. Fixed the one legacy row directly
(`UPDATE jobs SET employment_type='Freelance' WHERE id=69`). `build_site.py`'s
own `EMPLOYMENT_TYPE_MAP` (the schema.org JSON-LD mapping, a separate concern
one stage later) was left alone — it still carries lowercase/spacing variants
that can now never be hit for real, which is dead-code clutter, not a bug;
simplifying it is optional cleanup, not correctness work.

Pushed to `claude/resume-from-repo-r4kduo` on both repos, not merged to
main/master — this session ran without laptop access and could not do the
usual "let the bot build and push" verification against a live-scraped DB,
so it stopped at reviewable commits rather than deploying. See the commit
messages for exactly what was verified locally (restored `jobs.db` from
`curated.sql`, built with `--skip-links`, screenshotted with Playwright) and
what still needs the next full pipeline run to confirm end-to-end.

---

### The skill pack, and what it is for

`marketing-skills@marketingskills` v2.11.0 (Corey Haines), 50 skills, installed
user-scope 2026-08-25. **Skills load at session start — restart before use.**

**Every content skill reads `.agents/product-marketing.md` first** and only asks
about what is missing. Without that file each one re-interrogates Wellington
about audience, voice and positioning that CLAUDE.md and this file already
answer. **It is a prerequisite, not an optional extra** — hence item P above.

The `product-marketing` skill writes 12 sections; nearly all are already
recorded and can be drafted rather than asked:

| Section | Already answered in |
|---|---|
| Product overview | CLAUDE.md "WHAT THIS IS" |
| Target audience | "entry-level South African, first remote job" |
| Competitive landscape | paidproperly.co.za (model), hirezar.co.za (anti-model), Indeed / PNet / Careers24 |
| Differentiation | every posting carries verbatim eligibility evidence; platform-led, not job-led |
| Objections / anti-personas | *"is this another remote-work scam"* — the question this audience is actually asking |
| Brand voice | no emojis, no padding, no fabrication; "Not published" is a valid answer |
| Proof points | 836 published, every apply link checked, 14 platforms with a full content floor |
| Goals | traffic first; monetisation deferred; referral links on all outbound |

**Genuinely not recorded anywhere and worth asking him:** customer language (how
South African jobseekers actually phrase this — "remote work from home South
Africa"? "online jobs no experience"?), and whether he wants a personal byline
on guides or the site as author.

**The content skills, in the order they get used:**

- **`content-strategy`** — topic coverage and what to write next.
- **`copywriting`** — new guides, and the page copy that is still templated
  (`/faq/`, `/contact/`, the category blurbs).
- **`copy-editing`** — its "Seven Sweeps" is an editing pass over EXISTING copy,
  which is the right tool for the two live guides. Note the first sweep is
  clarity, not accuracy — **it does not check facts, so it does not replace the
  verbatim-quote check.** Run the DB check first, then the sweeps.
- **`social`** — repurposing each guide into posts. Its platform table
  recommends LinkedIn/Twitter/Instagram/TikTok cadences that are wrong for this
  audience; **the channels here are WhatsApp and Facebook groups** (7.1, 7.2).
  Take its repurposing frameworks, not its platform defaults.
- **`programmatic-seo`** for 6.1-6.3, **`schema`** for Phase 4, **`seo-audit`**
  and **`ai-seo`** for a second pass once GSC has data.

**The trap to hold on to.** These skills are generic SaaS marketing playbooks
and they will happily generate confident prose about a platform. `guides_content.py`'s
docstring exists because that already happened here once: a live guide named
seven platforms as SA-eligible with no evidence in the DB, and invented micro1's
"$50-$200 per hour". **A skill's output is a draft, not a fact. Every platform
claim goes back through `companies.sa_quote` before it ships.**

**Non-negotiable process, every phase:** build locally to inspect; **let the
bot build and push** (local `jobs.db` is behind — check
`curl -s https://saremotejobs.co.za/sitemap.xml | grep -c /jobs/` against the
local count first); **CSS to the site repo BEFORE markup goes to the pipeline
repo**; ASCII-only in `print()`; no emojis in any generated page; screenshot a
real rendered page before claiming anything is done.

### Not verified — treat as open questions

- **Whether any job page passes Google's Rich Results Test.** The Phase 1 work
  was assessed against Google's documented required-property set, not their
  validator. Phase 0.1 makes it authoritative.
- **Whether the site is indexed at all today**, and at what volume.
- **Whether CF Web Analytics reports 821 distinct `/go/` paths** or truncates.
- **Actual search volume** for any Phase 6 template. Inventory counts are from
  the DB; the intent judgements are reasoning, not keyword data.
- **Every number here is the local 821-job snapshot**, against the bot's 836.
  Directionally identical, but **any figure that ships into page copy must be
  computed at build time, never transcribed from this document.**

---

## Small open items

- **The rasterised icons have opaque white corners.** `favicon.ico`,
  `apple-touch-icon.png`, `assets/icon-192.png` and `icon-512.png` all carry
  `(255,255,255,255)` at their corners, because `make_brand_assets.py` screenshots
  without `omit_background=True` and Playwright's default page background is white.
  `icon.svg` is fine (written from source, never rasterised) and is currently
  masking the problem in browser tabs - but **the ICO is what Google results,
  bookmarks, history and Windows shortcuts use.** Fix needs care: apple-touch-icon
  must stay OPAQUE (iOS masks it; transparent renders black on some versions) and
  should be full-bleed brand purple, and the OG card must keep its background
  because JPEG has no alpha. Offered to Wellington 2026-08-27, not yet done.
- **`/contact/` is now linked from the footer** (item 5.5), which removes the
  stated reason it was dropped from the sitemap on 08-25 (zero in-links).
  Re-adding it is a live judgement call - deliberately not taken.
- ~~Move the daily run out of DeepSeek's peak window (06:00-10:00 UTC)~~
  **CLOSED 2026-08-26 as obsolete.** DeepSeek is `"paid": True` and unreachable
  without `allow_paid` (`scripts/llm_provider.py`); all inference is free-tier
  Gemini, and the cron has been `0 11 * * *` (outside the window) throughout.
  There was never anything to move.
- 26 published jobs have `category` NULL (target was under 10). Unchanged.
- ~~Task Scheduler reliability~~ **CLOSED 2026-08-26 — the `SAJobsUpdate` backup
  task was disabled** (see CLAUDE.md open item 7 for why). No second writer exists now.
- `update_pipeline.py` pushes `site-output/` nightly but never commits the code
  repo, so `data/curated.sql` regenerates each run (step 4b) and sits
  uncommitted. This session's commits were all manual. Wellington has not
  decided whether an unattended job should push to his repo.
- ~~88 titles carry an `SU - ` prefix.~~ **CLOSED 2026-08-26 - all 90 retired.** See CLAUDE.md open item 10 for the method and the trap (never re-scrape Somewhere with a changed adapter to persist the flag).
- Remote Raven: three of its apply links died in a past gate, and its page
  still cites a 410 posting as eligibility evidence. Unchanged since 08-21 —
  a pattern now, not a one-off.
- Assist World's ~96 jobs have no pay figures at all; none of their postings state one.
- 92 orphan jobs (company_id pointing at deleted companies). Pre-existing, none published, unchanged.

---

## Done before this session (for context, not to redo)

**2026-08-20:** 240 → 788 published jobs. Salary coverage 24 → 266.
Entry-level 34 → 138. Somewhere solved (jobs behind a tRPC API), Assist World
added, Cherry Assistant and RAY AI scrapers built, content floor built and
approved on three pages. Rule change: rand-only pay allowed.

**2026-08-21:** Job pages and category pages rebuilt (v3 classes). All 13
agencies listed (up from 3). `/platforms/agencies/` → `/agencies/`. Redirect
302-vs-301 bug fixed sitewide. `dump_db.py` restored after going missing in a
cleanup. 252 titles had requisition IDs stripped from the H1/title/JSON-LD.

**2026-08-22:** 6 companies reached the content floor (up from 3): Assist
World, Somewhere, Micro1, Mercor, AfterQuery, Prolific — the first
`sa_accepted=0` listing. 39 platform job-listings retired
(`retired_reason='platform_listing'`), 35 of them citing a label our own
importer wrote (`Remote (Global)`). Referral-links rule reversed by
Wellington — now wanted on every outbound link, AfterQuery's live.
`llm_provider.py` moved to free-tier Gemini with 5-model fallback; Cerebras
confirmed billing real credit despite its "free tier" and gated behind
`--allow-paid`.
