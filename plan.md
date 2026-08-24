# PLAN — platform-category directory

Updated 2026-08-24. Read `CLAUDE.md` first for rules, state and the traps.

---

## HANDOFF — read this first (2026-08-24)

### Where things stand in one line
**Deployed and verified live.** saremotejobs.co.za serves the current build.
8 of the 9 named platform categories are now populated; only Support
Platforms is still an empty, honestly-labelled shelf. Both repos are pushed
and clean.

### The state, in numbers
| | |
|---|---|
| Published in DB / live on site | 830 / 830 (match — every push this session used the real link gate) |
| Companies (unblocked) / with pages | 219 / 73 |
| Companies with the platform content floor | **14**, up from 6 |
| Entry-level | 133 |
| With a real pay figure | 267 |
| Populated platform categories | **8 / 9** (only Support Platforms empty) |

### Repos
| Repo | Holds | Visibility | Head |
|---|---|---|---|
| `Wellew98/sa-remote-jobs` | `site-output/`, deploys via Cloudflare | public | `3faec50a` |
| `Wellew98/sa-remote-jobs-pipeline` | code + `data/curated.sql` | **private** | `e623e6b` |

### What shipped this session (2026-08-24, continuing from 08-22's deploy)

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

### What did NOT get done — carried forward, see NEXT SESSION below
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

### 1. The fabricated-figures guide bug (CLAUDE.md item 0 — highest priority)
`guides_content.py`, post `ai-training-platforms-that-accept-south-africans`,
says micro1 pays "$50–$200 per hour" (invented, from corrupted salary
strings) and claims five platforms "all accept South African applicants"
with nothing behind it. Every fact needed to fix it now exists on the four
AI-training platform pages, plus needs Prolific corrected to reflect the
`sa_accepted=0` listing. **This is a live Rule 6 breach and has been the top
priority since before this session — still untouched.**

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
