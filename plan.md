# PLAN — platform-category directory

Updated 2026-08-24. Read `CLAUDE.md` first for rules, state and the traps.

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
- **VirtuHire fails in CI** with `JSONDecodeError` (non-JSON response) while
  working fine locally the same hour. Looks like IP-based blocking of GitHub's
  range, **not proven**.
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
| 1 | **Agencies & Talent** | Supply done. 2 of 12 have the content floor (Somewhere, Assist World). |
| 2 | **AI Training** | 4 platforms, all floored. 9 roles absorbed from the job-category merge. |
| 3 | **Testing** | 2 platforms, floored: Respondent, Testbirds. UserTesting still unresearched. |
| 4 | **Microtask** | 2 platforms, floored: Appen, TELUS Digital. Clickworker, Toloka still unresearched. |
| 5 | **Transcription & Writing** | 1 platform, floored: Way With Words (registrations closed). Rev, TranscribeMe, GoTranscript, Scribie still unresearched. |
| 6 | **Tutoring** | 1 platform, floored: Superprof. Preply, italki, Cambly, AmazingTalker, Verbling stayed "likely" not "confirmed" — need a primary fetch before they can go up. |
| 7 | **Support Platforms** | **0 rows.** ModSquad, SupportNinja unclear; Working Solutions, TTEC, Concentrix excluded (Rule 3); Foundever softest exclusion. Genuinely nothing ready. |
| 8 | **Freelance Marketplaces** | 1 platform, floored: Upwork. Fiverr, Contra, Malt stayed "likely"/"unclear". |
| 9 | **Developer Platforms** | 1 platform, floored: Arc.dev. Toptal, Lemon.io, Proxify, Gun.io still unresearched. |
| — | Companies Hiring Directly | ~130 unresearched employers, still to be demoted + `noindex` (unchanged since 08-21). |

Platform names still listed as "unresearched" above are **research targets,
not verified entries.** Each needs a primary fetch of the platform's own site
producing a verbatim eligibility quote before it can be published — a
secondary source repeating a claim is not enough (see Upwork's own VAT guide
vs. the third-party blogs that "confirmed" Fiverr without ever quoting Fiverr
itself, which is why Fiverr is still not listed).

---

## Agencies & Talent — where it stands

Unchanged since 08-21 except platform_category confirmed at exactly 2, not 3
as previously recorded (HireSava does not have the floor — it renders the
pre-floor template, `kind='board'`, zero jobs, page-only).

| Agency | Jobs | Content floor | Source |
|---|---|---|---|
| Somewhere | ~430 | **done** | `scrape_somewhere.py` (tRPC) |
| Assist World | ~96 | **done** | `scrape_lever_company.py` |
| HireSava | 0 | no (page-only, pre-floor template) | no board — page only |
| VirtuHire | 83 | no | Workable |
| Hire Hangar | 75 | no | Ashby |
| Cherry Assistant | 22 | no | `scrape_cherryassistant.py` |
| Hire Overseas | 11 | no | Workable |
| Remote Raven | 6 | no | workable_search |
| Scalesource | 6 | no | Workable |
| RAY AI | 5 | no | `scrape_teamtailor_company.py` |
| Globaltize | 0 | no | Workable board exists, empty today |
| SupportYourApp | 0 | no | Workable board has ~425 roles, only ~3 SA |
| Staff Scout | 0 | no | 403s everything — page only |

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

### 3. Finish the content floor for the remaining un-floored platform-kind companies
Confirmed still lacking it as of 08-24: **Braintrust, Turing, Ethos, SME
Careers** (each still renders the plain pre-floor template — verified by
loading the page, not just checking the DB). Vetto and RemoExperts unchecked
this session. Same process as before: research against the platform's own
site, verbatim quote + source URL, real pay or honest "not published",
payment rail only if stated, difficulty from the real evidence, signup URL.
Add to `PLATFORMS` in `backfill_platforms.py` (now insert-or-update — no
longer needs an existing company row first), run it, rebuild with the real
link gate, screenshot before claiming done.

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

### 6. Ten agencies still lack the content floor
VirtuHire (83 jobs), Hire Hangar (75), Cherry Assistant (22), Hire Overseas
(11), Remote Raven (6), Scalesource (6), RAY AI (5), Globaltize, SupportYourApp,
Staff Scout (all 0). Same process as #3.

---

## Small open items

- **Move the daily run out of DeepSeek's peak window** (06:00–10:00 UTC). Unchanged since 08-21, no code change needed.
- 26 published jobs have `category` NULL (target was under 10). Unchanged.
- Task Scheduler reliability — broken before 08-21, still untouched.
- `update_pipeline.py` pushes `site-output/` nightly but never commits the code
  repo, so `data/curated.sql` regenerates each run (step 4b) and sits
  uncommitted. This session's commits were all manual. Wellington has not
  decided whether an unattended job should push to his repo.
- 88 titles carry an `SU - ` prefix. Not stripped, because `BDR - ` and
  `CFO - ` are in the same column and are real titles. Needs someone who knows
  what SU stands for.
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
