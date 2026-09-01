# CLAUDE.md — entry point

Written 2026-08-20. **Keep this file short.** It was deleted once because the
previous version sprawled to 300+ lines and confused more than it helped. If
something belongs in a plan, it goes in `plan.md`, not here.

Two docs, that is all: **this file** (who, what, rules, where things are) and
**`plan.md`** (the plan and its progress).

## WHICH DOC TO FOLLOW

**One todo list: `OPEN, IN PRIORITY ORDER` at the bottom of this file.** If a
plan, brief, handoff or findings file disagrees with it, this file wins.
`plan.md` holds the *why* — history, the phase roadmap, the reasoning behind an
item. It does not hold a second todo list, and any list that appears there is a
bug to delete.

**A handoff or brief is temporary by definition.** Write one only to bridge a
session; fold its durable content into this file or `plan.md`, then **delete
it**. A handoff that survives its session becomes a competing plan that nobody
knows to distrust.

**Why this rule is written down** (2026-09-01): the folder had accumulated two
standalone handoffs, four more embedded in `plan.md`, a duplicate "NEXT SESSION"
list, and six `seo/` docs. The same metric read **26** in `plan.md`, **62** here
and **18** in the actual run log. `HANDOFF-2026-08-27.md` was still instructing
the reader to merge two branches that no longer existed and to run
`git clean -fd` in `site-output/`. Both handoffs were deleted and the duplicate
list replaced with a pointer. **Before adding a doc, ask which of the two it
belongs in.**

---

## WHO YOU ARE WORKING FOR

**Wellington.** South African, owns saremotejobs.co.za. GitHub: Wellew98.

- He is the reviewer, not a developer. Do the work yourself; never send him into a terminal.
- He reviews **with his eyes on a rendered page**, not in markdown. Screenshot before claiming done.
- He hates padding, emojis, thin data, and being told something is done when it is not.
- He handles his own signups, API keys and referral codes. Never sign him up for anything.
- **He asks for research before building.** Study the target first.
- When he says stop, stop. He has stopped mid-task more than once this session and was right each time.

---

## WHAT THIS IS

**A directory of platforms a South African can join to get remote work paid in foreign currency.**

Platform-led, not job-led. Each platform gets a page that stands on its own
**whether or not it has jobs open right now** — what it is, whether a South
African can join, what it pays, how the money reaches you, how hard it is to
get in, how to sign up. Jobs sit underneath their platform as the freshness
layer.

Categories: 8 of 9 populated (Agencies & Talent, AI Training, Testing,
Microtask, Transcription & Writing, Tutoring, Freelance Marketplaces,
Developer Platforms). Support Platforms is the one still empty — nothing
named for it has cleared a verbatim eligibility quote yet. Full list and the
reasoning in `plan.md`.

**Model to copy:** paidproperly.co.za — platform-first nav, difficulty tags,
payment-rail tags, entry-level routing. **Not** hirezar.co.za, whose nav item
one is "All Jobs" — that is the firehose this site deliberately avoids.

**Ideal user:** an entry-level South African looking for their first remote job.

**Monetisation is mostly out of scope** until there is real traffic. No email
lists or subscriptions yet. Free is a sequencing decision, not a permanent one.

**Exception, Wellington 2026-08-22: referral links are now wanted on every
outbound link.** AfterQuery's sign-up already carries his code. This reverses the
old "no affiliate links" rule — do not revert it back. **He supplies every code
himself; never sign him up for anything.** The site never charges the reader, and
a referral must never change which platform we recommend or what we say about it:
Prolific is listed saying South Africans cannot join, and that stays true whether
or not a code is ever attached to it.

---

## RULES

1. **Never determine SA eligibility with keyword matching.** Only an LLM may set that field, and only with a verbatim quote from the source.
2. Never publish a job whose eligibility is `unknown` or `excluded`, or whose `sa_evidence` is empty.
3. Never publish an on-site or hybrid role.
4. No stubs that let the pipeline continue. If you cannot implement it, stop and report.
5. Never claim anything is live without fetching the URL yourself.
8. **Never invent a fact, figure or company.** Wellington checks. "Not published" is a valid answer and often the right one.
7. No emojis on the site.
8. Back up `data/jobs.db` to `data/jobs.db.<ISO>.bak` before touching it.
9. Verify against the database and the rendered page, never against a summary.
10. Verify UI with a real browser screenshot before reporting done.
11. When Wellington says stop, stop.

**Rand-only pay is ALLOWED** (rule dropped 2026-08-20). Remote Recruitment
stays blocked because Wellington applied there and found them scammy — not
because of currency. The old record said currency; it was wrong.

**The trap to watch for:** thin input produces confident, worthless output.
When a normalisation run returns near-100% `explicit` and the evidence strings
are near-identical across rows, the model is quoting a field we synthesised,
not the posting. That has happened twice (Mercor's fabricated "16", Assist
World's first pass). **Identical evidence repeated across rows is the tell.**

---

## STATE (verified 2026-09-01 against the bot's snapshot and CI run `33421937977`)

- **The nightly pipeline runs, and its margin is no longer thin.** The
  2026-08-31 run took **45m33s against `timeout-minutes: 120`** — 1h36m on
  08-29, 59m56s on 08-30, 45m33s now — leaving **74 minutes of headroom**. The
  08-30 discovery gates and the 08-31 parking work did exactly what they were
  meant to. **A cancelled run saves no cache, which is the 08-22->08-24
  deadlock, so runtime stays a correctness question and not just a speed one.**
  It scrapes, builds and pushes `site-output/` on its own. **Read state from the
  bot's snapshot (`git show origin/main:data/curated.sql`), never from the local
  `jobs.db`, which is always behind. Never build from the local DB and push.**
- **1,109 published jobs across 84 companies with listings** (plus 255 company
  records with no jobs — the platform pages), **463 company records in total**.
  The 08-31 build rendered 2,375 HTML pages: 1,106 job pages, 116 company pages,
  26 category pages, 4 guides. Its smoke test saw 1,057 job URLs live.
  Freshness tiers are in PIPELINE below.
- **THE NORMALISATION BACKLOG IS DRAINED — 179 rows — and the number finally
  means something.** It read 1,811 on 08-30, but 1,166 of that was prefiltered
  rows that could never settle, so the true figure was never what was reported.
  The 08-31 parking work split the report into three numbers, only one of which
  is drainable: the run logged `raw_jobs to normalise 179` (never tried)
  alongside `1166 prefiltered + 36 failed` parked. **179 is the number to watch,
  it is in the run log and NOT in `curated.sql`** (see the trap below).
- **258 published jobs still have no link verdict** (`link_status IS NULL`),
  up from 191 — **the one figure moving the wrong way**, because intake still
  outruns the per-host budget. The snapshot says 294 rather than 258 because
  `dump_db` runs at step 4b, before the build's link gate writes verdicts back;
  258 is the post-run figure from the build log. **Categories recovered:** 18
  published jobs have no category, down from 62, against a target under 10, and
  `classify_categories` spent 85 calls of a 560 budget instead of exhausting it.
- **All five commits that had never run in CI have now run, and every check
  passed.** `77ecaba` (INFUSE location gate) — `Location gate: ON | in scope 6
  of 382`, 0 stored, 376 dropped as other-country. `83f3441` (RAY AI live-set
  identity) — `ray_ai 5 | 0 | 5 | 0 | ok`, unpublished back to zero, and
  `/companies/ray-ai/` shows 2 live roles rather than none. `2a58fc5` (discovery
  gate on the keyword sweep) — `dropped off-topic: 347`. `3032487` (guide 3 +
  the footer's false claim) — the guide renders 200. Site-repo `5f3b0c05` (the
  CSS) was already deployed and is confirmed live. **Open item 1 is closed.**
  The five jobs confirmed dead-but-published on 08-29 (Chemin, Cloudlinux x2,
  ReWorks, TydeCo) are retiring on the two-strike rule as intended: the 08-31
  run unpublished 2 more, and 1 published job now sits on a dead-link streak.
- **ONE commit is pushed nowhere and has never run in CI: `8bf7be7`.** It
  retitles `/companies/` and the 8 category pages to job-seeker intent and adds
  `/outsourcing-to-south-africa/`. It sat **uncommitted on the work machine**
  from 2026-08-31 until the 09-01 housekeeping pass found it, which is why the
  live site still reads "Companies Hiring Remote Workers in South Africa" and
  `/outsourcing-to-south-africa/` still 404s. **Verify on the first run after it
  is pushed:** `/companies/` title reads "Companies That Hire South Africans for
  Remote Work" and its H1 "Who hires South Africans for remote work"; **8** pages
  carry "You Can Join From South Africa" and **0** still say "Hiring South
  Africans"; `/outsourcing-to-south-africa/` returns 200, is in `sitemap.xml`,
  is linked from `/companies/`, and `grep '\$[0-9,]*'` on it returns nothing.
- **36 companies hold the platform content floor** (`platform_category` set),
  spanning 8 of 9 named categories. Agencies: Somewhere, Assist World,
  VirtuHire, Hire Hangar, Cherry Assistant, Hire Overseas, Remote Raven, RAY
  AI, Globaltize. AI training: Micro1, Mercor, AfterQuery, Prolific,
  Braintrust, RemoExperts, SME Careers, **Toloka (now Mindrift)**. Testing:
  Respondent, Testbirds, **UserTesting**. Microtask: Appen, TELUS Digital.
  Transcription: Way With Words, **TranscribeMe**. Developer platforms:
  Arc.dev, Turing, **Toptal**. Tutoring: Superprof, **Preply, italki, Cambly,
  AmazingTalker, Verbling**. Freelance marketplaces: Upwork, **Contra, Malt**.
  19 in bold were added 2026-08-27 in two passes — see
  `scripts/backfill_platforms.py` for the sourced quote and evidence URL on
  each. Second pass worked through CLAUDE.md's ~19-24 "likely/unclear"
  backlog; the method that worked repeatedly was finding a real, named,
  currently-listed contributor based in South Africa on the platform's OWN
  site (a tutor/developer/freelancer profile), not a policy statement — same
  shape as the pre-existing Arc.dev entry. **Support Platforms is the one
  category still empty** — every named candidate (ModSquad, SupportNinja,
  Working Solutions, TTEC, Concentrix, Foundever) was either a confirmed
  exclusion or nothing beyond inference, which does not clear Rule 1.
- **Still unresolved after a real attempt, 2026-08-27** (do not re-research
  without new evidence): Clickworker, Rev, GoTranscript, Scribie, Fiverr,
  Proxify, Gun.io — no first-party South Africa naming found despite a direct
  fetch of their own sites. **Lemon.io is a special case**: two independent
  secondary sources agree it currently excludes Africa entirely, but Lemon.io's
  own pages never confirmed or denied it — worth one more direct attempt at
  their own FAQ/signup form before calling it either way.
- **Checked 2026-08-26/27 and REFUSED a floor — do not re-research without new
  evidence:** Ethos (country-neutral terms, payouts at Ethos's sole discretion,
  SA never affirmed); Vetto ("work from anywhere" and +27 in their forms, but
  no country list, no eligibility statement, no named rail); **SupportYourApp**
  (current careers copy and a live Workable search both came back with no
  South Africa mention or posting — the one historical SA listing on record is
  expired); **Staff Scout** (own site never names South Africa; the only
  SA-specific postings on record are Glassdoor mirrors, not first-party).
  **Scalesource is a NEW reversal, not a first refusal:** the 08-19 research
  pass found 15 of 159 board postings named South Africa (Gauteng); their live
  Workable board checked in full on 2026-08-27 has turned over to 25 postings,
  all US-commercial-landscaping recruiting, **zero of which name South Africa
  anywhere**. **A board can go from floored to refused between sessions — this
  is exactly the "recorded diagnosis is not evidence" trap, caught this time by
  re-checking instead of trusting the old count.**
  Recording a refusal is the point: it stops the next session re-doing the work
  and stops a guess drifting in as fact.
- **RAY AI's `source_uid` bug, found and fixed 2026-08-27.**
  `scrape_teamtailor_company.py` was doing `str(ld.get("identifier"))` on a
  schema.org PropertyValue *object*, stringifying the whole dict into
  `source_uid` — and since `normalise_jobs.py` builds every slug as
  `title-company-{source_uid[:6]}`, six live job URLs read
  `ray-ai-{'@typ` (both locally and on the deployed site). Fixed at the
  source (`identifier_value()` now extracts `.value`) and the 6 already-
  published rows were migrated directly (`source_uid` + `slug` on both
  `raw_jobs` and `jobs`) — cross-checked against each job's own `apply_url`,
  which still carries the real numeric id, so the recovered value is provably
  correct, not guessed.
- **Remote Raven's evidence_urls carried a 410'd posting** (the exact bug the
  2026-08-27 handoff flagged) because `backfill_platforms.py`'s UPDATE
  *merges* old and new evidence_urls rather than replacing them — a URL that
  goes dead after being cited is never retired automatically. Fixed for this
  row directly; **the merge-not-replace behaviour is still there and will
  zombie any other evidence URL that later dies — worth a real fix, not done
  this session.** Separately: of Remote Raven's 6 published jobs, a real
  link-check build confirmed 2 genuinely alive and found the other 4 already
  410 by direct curl, but the pipeline's own concurrent check saw those 4 as
  network-`UNREACHABLE` rather than a formal dead verdict (Workable appears to
  rate-limit concurrent checks) — they have **zero** dead strikes recorded, not
  one, so `DEAD_STREAK_TO_UNPUBLISH` will not retire them until a future real
  build gets a clean read. Deliberately not hand-unpublished — that would
  bypass the two-strike safeguard on a single manual check.
- **`intake_open` distinguishes "never accepts SA" from "accepts SA but shut
  right now".** `sa_accepted=0` is the permanent no (Prolific). Way With Words
  is the first `intake_open=0` case: eligible, real pay, real payout rail, but
  its own site says registrations are suspended. This turned out to need
  fixing in **five separate render paths** before it stopped lying anywhere —
  see the hard-won detail below.
- **`/categories/ai-data-training/` is gone**, merged into `/ai-training/`
  (platforms lead, its job listings render underneath). 301 in place, sitemap
  no longer lists the old URL, no built page still links to it.
- **Logos exist for the 7 newest zero-job platforms** (Prolific, Respondent,
  Testbirds, Way With Words, Arc.dev, Superprof, Upwork) — `fetch_logos.py`'s
  routine sweep silently skips any tier-B company with zero jobs, so a new
  platform needs `--only <slug>` the first time or it renders initials forever.
- 92 orphan jobs (company_id pointing at deleted companies). Pre-existing, none
  published.
- **Repos** (re-read 2026-09-01). `sa-remote-jobs` (public) is `site-output/`
  → Cloudflare, head **`b6f8a34b8`** "Auto-update 2026-08-31" **(pushed by the
  bot, not by this machine)**. `sa-remote-jobs-pipeline` (**private**) is the
  code + `data/curated.sql`, origin head **`537aa62`**, local `main` one commit
  ahead at **`8bf7be7`, unpushed**. Private because that dump is the whole
  curated database — the asset is the data, not the code.
  **Both working copies are on their one real branch and clean.** The 09-01 pass
  deleted two dead session branches: `hermes/batch-2026-08-26` (pipeline, fully
  merged) and `hermes/css-batch-2026-08-26` (site, at `c2abeed8` — its CSS had
  already reached production inside `5f3b0c05`, verified selector by selector
  before deleting; `git reflog` still has it). The site checkout had been left
  on that branch **10 commits behind production**, which is how the 08-31 session
  came to report live CSS as missing.

---

## PIPELINE

```
migrate_db -> migrate_legacy_sources (0b)
  -> scrape_* + scrape_workable_companies (1b2) -> raw_jobs
  -> normalise_jobs.py (Gemini, free) -> jobs
  -> dedupe -> classify_categories -> fetch_logos
  -> fix_ray_ai_source_uid (3b) -> backfill_platforms (4a) -> dump_db (4b)
  -> expire_jobs (21-day age-out) -> runs.md
  -> build_site (budgeted link gate, writes link_status back) -> site-output/
  -> git push -> Cloudflare
```

**Company freshness is three tiers, not one** (recounted 2026-09-01 against the
bot's own snapshot). **13 companies have a dedicated daily scraper** in
`COMPANY_SCRAPERS` — Somewhere (429 published), VirtuHire (100), Assist World
(96), Hire Hangar (71), Cherry Assistant (20), Hire Overseas (12), **RAY AI (5,
recovered from 0 — `83f3441` verified in CI on 08-31)**, Scalesource (5), Welo
Data (3), Lionbridge (3), ALX Africa (1), 5CA (1), plus INFUSE (0 — see below).
**Count these PER COMPANY, not per source.** VirtuHire's 100 arrive as 32 on
`source='virtuhire'` and 68 on `workable_search`; Scalesource and Lionbridge are
also split. Counting by source on 2026-09-01 made VirtuHire look like it had
collapsed from 93 to 32 and nearly put a phantom regression in this file.
**74 companies carry published jobs from the Workable
search** (432 jobs between them; 2 of the 74 also have a dedicated scraper,
which is the split described above), and `scrape_workable_companies.py` walked
**71** of them on the 08-31 run to re-confirm each by name. **255 company records have no jobs at all** —
the hand-researched platform pages, refreshed by nobody.

**One published row still sits on the legacy source `lever.co/lionbridge`.** It
is the duplicate Lionbridge URL open item 16 expected to age out "around 01
September". As of 2026-09-01 it has not. Check it, and if `last_seen_at` is
being stamped by nothing, retire it rather than waiting another 21 days.

**INFUSE is deliberately near-zero, not broken.** Its board is country-by-
country and only 6 of 387 postings name South Africa; the location gate in
`scrape_greenhouse_company.py` keeps those 6 and drops 381. Do not "fix" it by
removing the gate — the other 381 are Ukraine, Poland and Georgia, and they
were measured publishing nothing while consuming the entire nightly LLM budget.

`python scripts/update_pipeline.py [--skip-push]` runs the lot.
**`COMPANY_SCRAPERS` in that file is the single registry — add every new
scraper there or it goes stale after one run.** That exact mistake has now
been made twice.

**It runs nightly on GitHub Actions** (`.github/workflows/daily.yml`, 11:00
UTC), which is now the primary — it scrapes, builds and pushes `site-output/`
itself. Windows `SAJobsUpdate` is the backup. `NORMALISE_LIMIT` caps LLM
normalisation per source (250 in CI) so a run always reaches its end; a run
that is cancelled saves no cache and loses the work. Watch runs with
`gh run list --workflow daily`.

**A failed source does not fail the run.** `run_source()` records it in
`FAILED_SOURCES` and continues — one broken board is a bad day for that board,
not for the site. The cost is that a permanently broken scraper is silent:
check `data/runs.md` or `ingest_runs`, not the exit code.

**Inference is free-tier Gemini** via `scripts/llm_provider.py` — the single
place every LLM call goes. Ordered fallback across FIVE Gemini models, because
Google meters free quota **per model per day**: `gemini-3.6-flash` exhausted
after ~20 calls on 2026-08-22 while every other flash model still answered. A
429 rolls to the next bucket.

**Nothing paid is reachable without `--allow-paid`.** Cerebras and DeepSeek stay
configured but gated: Cerebras was measured billing real credit ($5.00 → $4.98
over 33 calls) despite its published free tier. **Never price a provider at zero
in that table** — a zero makes the cost report print "free" whatever is actually
being charged, which is exactly how that charge went unnoticed.

Measured 2026-08-22 on `gemini-flash-lite-latest`: 25/25 returned, 88%
eligibility agreement with the old DeepSeek answers, **0 verbatim-check
failures**, ~1,280 in / 290 out tokens per job, 5.8s per job.

**Windows console is cp1252** — no unicode in `print()`, it crashes under Task
Scheduler. Scripts are ASCII-only in prints.

---

## FILES

All code in `scripts/`. Root holds `plan.md`, this file, `.env`,
`run_update.bat`, `data/`, `site-output/`, `logs/`.

**Core:** `build_site.py` (generator) · `normalise_jobs.py` (LLM normaliser, `--source`)
· `update_pipeline.py` (orchestrator) · `dedupe_jobs.py` · `classify_categories.py`
· `fetch_logos.py` · `guides_content.py` (blog) · `dump_db.py` (text snapshot of
the curated tables, pipeline step 4b, `--restore` to rebuild)

**Dev tools (not in the pipeline):** `shoot.py` — screenshots every page shape
at 1440 and 390 with Playwright and reports real horizontal overflow.
`--only <shape>` · `--path /any/url/` · `--port N` (the default 8123 collides
with a server left running for review) · `--folds N`. Needs the Playwright
interpreter, not the pipeline venv:
`C:/Users/DELL/AppData/Local/Python/bin/python.exe scripts/shoot.py`

**Backfills:** `backfill_platforms.py` (**the platform content floor — closed
list, refuses to write unless every floor field is present**) ·
`backfill_tier.py` · `backfill_seniority.py` · `backfill_workplace_type.py`

**Scrapers — generic adapters** (pass `--account`/`--source`/`--company-slug`/`--company-name`):
`scrape_workable_company.py` · `scrape_ashby_company.py` · `scrape_lever_company.py`
· `scrape_greenhouse_company.py` · `scrape_teamtailor_company.py` (uses `--base-url`)

**Scrapers — bespoke:** `scrape_somewhere.py` · `scrape_cherryassistant.py`
· `scrape_mercor_v2.py` · `scrape_workable_search.py` (cross-customer Workable search)
· `scrape_workable_companies.py` (**per-company refresh for the search-only
companies** — asks the same index about each company BY NAME so it is
re-confirmed daily instead of only when it happens to match a keyword query)

**Discovery gates — where the LLM budget is actually decided.**
`worth_storing()` in `scrape_workable_search.py` is THE one definition
(imported by `scrape_workable_companies.py`) and gates BOTH Workable paths;
`location_verdict()` / `in_scope()` in `scrape_greenhouse_company.py` gates the
Greenhouse boards on the structured location field. Both gate NEW rows only,
always keep anything already published, print their full breakdown every run,
and warn when they keep nothing from a non-empty board. Neither decides
eligibility — that is still the normaliser's job, with a verbatim quote.

**Migrations (idempotent, live in the pipeline):** `fix_ray_ai_source_uid.py`
· `migrate_legacy_sources.py` (re-points INFUSE/5CA/Lionbridge off their
scraper-less legacy `source` strings)

`data/jobs.db` is the source of truth. `jobs_data.json` is legacy, do not extend.

---

## HARD-WON DETAILS — do not rediscover these

- **Workable search paginates by `pageToken` only.** `page`/`offset`/`per_page` are silently ignored and it caps at 20 rows while looking like it works.
- **Lever's `descriptionPlain` is empty on a large minority of postings** while `description` (HTML) holds the full text. Read both — `html_to_text()` in `scrape_lever_company.py` is the shared helper.
- **Lever's `allLocations` matters, not just `location`.** 40 Assist World roles have primary location "Philippines" while explicitly listing South Africa as eligible. Showing only the primary made them look excluded.
- **Somewhere's jobs are not on somewhere.com.** That page is a Webflow shell iframing a Next.js app. The data is at `salarycalculator.somewheretypingtest.com/api/trpc/jobs.getJobs?input={"json":{"query":"","limit":100,"cursor":N}}`. Undocumented, unauthenticated, can vanish. **A 400 rather than 404 from a tRPC endpoint means the procedure exists and the input is wrong — the Zod error names the missing fields.**
- **RAY AI's Teamtailor board sets `applicantLocationRequirements: Argentina` on all 20 postings**, including the South African ones. It is default junk. Use `jobLocation.addressCountry`.
- **Cherry Assistant's body text names a client timezone** ("Americas") on jobs whose structured "Eligible locations" says South Africa. Only trust the structured field.
- **`jobs.workable.com/view/...` 404s on HEAD but serves GET.** The link checker falls back; do not regress to HEAD-only.
- **A network/DNS failure is not evidence a link is dead.** `check_links()` separates them and skips the gate entirely if most checks cannot reach any server. This is what killed the 2026-08-19 run.
- **Greenhouse descriptions are double-encoded.** `build_site.py` unescapes and strips tags twice.
- **`page()` escapes the `<title>` and meta description itself.** Passing an already-`esc()`d string double-escapes it — job titles rendered as "Finance &amp;amp; Controller" in the browser tab. For the same reason an HTML entity inside a title string comes out as literal text: 60 platform pages read "&mdash;". Use a real em dash; files are written UTF-8.
- **Cloudflare `_redirects` defaults an unqualified rule to 302, not 301.** The status code must be written explicitly or a permanent move tells Google the old URL is still canonical. Every rule the site ever served was a 302 until 2026-08-21.
- **A platform's public ATS board is usually its own staff hiring.** AfterQuery, Braintrust and Turing all run public boards full of "Chief of Staff" and "Cloud Infrastructure Engineer" — San Francisco jobs, not contributor work. Vetto's is the opposite: every posting is an expert gig. Never present a board count as work the reader can take without reading the titles first. A 200 response is not identity: a Greenhouse board named `ethos` returning 0 jobs proves nothing about which Ethos it is.
- **The expert site is often a different site.** `afterquery.com` is corporate; the work lives at `experts.afterquery.com`, a client-rendered app that returns nothing but a `<title>` to curl. When a fetch comes back empty, drive it with Playwright (`C:/Users/DELL/AppData/Local/Python/bin/python.exe`) and read `document.body.innerText`. **Encode prints ASCII-safe** — a stray `\u200b` killed a run outright on the cp1252 console.
- **The identical-evidence tell struck twice more on 08-22.** 16 Mercor rows shared one `sa_evidence` string that no posting contains, and 35 of the 39 retired platform listings cited `Remote (Global)` — a label our own importer wrote. Both had been on the site. **When evidence repeats verbatim across rows, it was synthesised, not quoted.**
- **`companies.platform_category` is not a label — it is the switch** at `build_company_page()` that hands a company the full platform template, and since 08-22 it also **guarantees the page is built at all**. Prolific found that: tier B, zero jobs, full floor, and the build silently wrote no page — the screenshot was a 404 that looked like a short page. Always open the page you just claimed to have made. Set it only when the content floor is genuinely present, or the page renders "Evidence pending verification" with no sign-up button. Directory listing is a separate question: `in_platform_category()` selects on `kind` so all 12 agencies list while only 2 (Somewhere, Assist World) have the floor.
- **The link gate filters at build time and writes nothing back.** A job with a dead apply link keeps `is_published=1` and just stops rendering, so the DB count and the live page count legitimately differ.
- **`scripts/dump_db.py` is the only versioned copy of the curated data** (`data/jobs.db` is gitignored binary). It runs as pipeline step 4b. It once sat at the repo root and silently stopped working when the cleanup moved scripts into `scripts/` without re-pointing its path — check it still runs after any reorganisation. `--restore` rebuilds the DB from the two text files and refuses to overwrite an existing one.
- **Python's `http.server` ignores `_redirects`.** Redirect behaviour is only testable against the deployed site, so verify it after a push, never before.
- **saremotejobs.co.za 403s the default Python urllib user-agent.** Use curl, or set a browser UA, when fetching the live site to verify.
- **A browser UA is not enough to see edge-injected markup.** Cloudflare only
  injects the Web Analytics beacon when the request carries a real
  `Accept: text/html,...` header. `curl -A "Mozilla/..."` alone gets a page
  with NO beacon in it, which reads exactly like analytics being switched off.
  That misread happened twice on 08-25 and was reported to Wellington as fact
  while his dashboard was showing live data. Send `Accept` when verifying
  anything Cloudflare injects, and trust the dashboard over a fetch.
- **`site-output/assets/style.css` is hand-maintained AND lives in the site repo, not the pipeline repo.** Edit it directly; it is not regenerated. Pushing only the pipeline repo ships markup with no CSS behind it — the 08-25 age flag went live as unstyled text that way.
- **`site-output/` is its own git repo**, deployed by Cloudflare Pages on push to `master`.
- **`actions/cache` only saves on a job that FINISHES.** A cancelled run saves
  nothing, so a timeout is self-perpetuating: cold cache -> full re-normalise ->
  too slow -> cancelled -> cold cache. That loop ate every nightly run from
  08-22 to 08-24 and could never converge.
- **A `raw_jobs` row may be dumped with an empty payload ONLY when
  `normalised_hash = content_hash`.** `dump_db.py` carries the hash columns so a
  cold start knows what is already normalised — but a row still pending gets its
  payload READ, and `json.loads('')` raised out of a worker thread and killed a
  whole source's normalise pass. Dump the settled rows; leave pending ones out
  and let the scraper refill them.
- **Streaming subprocess output takes both halves.** `Popen` + reading the pipe
  is useless while the child block-buffers, which CPython does whenever stdout
  is not a terminal. `run()` streams AND passes `PYTHONUNBUFFERED=1`. Without
  both, a 70-minute stage is silent and a grinding pipeline looks identical to a
  hung one.
- **An import inside the module docstring is not an import.**
  `import pipeline_guard as G` sat in the middle of a docstring sentence in
  `scrape_greenhouse_company.py` for three days; every run fetched cleanly then
  died at `G.mark_seen()` with `NameError`. `run_source()` records a source
  failure and continues, so the pipeline reported healthy while ALX Africa
  quietly stopped being ingested. **A source that fails every run is invisible
  unless you read `data/runs.md` or `ingest_runs`.**
- **Read the pipeline's behaviour by RUNNING it, not by reading it.** The
  08-25 audit read clean and the code looked right; one real run found a dead
  scraper, a self-perpetuating CI timeout, and a guard that (correctly) refused
  a zero fetch. None of it was visible statically.
- **`roles_label()` (`build_site.py`) is the single state machine for a card's roles text** — `sa_accepted` > `intake_open` > `kind`, shared by `platform_card()` and the homepage. It exists because six AI-training cards printed a raw "0 roles" under a heading claiming "8 live now", and **Prolific**, which does not accept South Africans, read as a joinable platform with "Sign-up open" — contradicting its own page. Add new zero-state wording THERE, not in a card builder.
- **"Show nothing/zero honestly" is not one code path, it is at least five.** A
  zero-job company's card/CTA/empty-state text is independently generated by
  `ent_card()` (homepage spotlight), `platform_card()` (category pages, also
  serves `/agencies/` via the kind-fallback), `company_card()` and
  `company_card_featured()` (`/companies/` index, three tiers), **and**
  `build_company_page()`'s own pre-floor fallback template (`build_platform_page()`
  is a *different* function reached only when `platform_category` is set — a
  company without the floor renders through the older branch instead, with its
  own separate "Open Roles (N)" heading and empty job-grid). Fixing the text in
  one does nothing for the other four; each was found only by clicking through
  to a specific company after the "fix" and finding the bug still there. Grep
  for the literal string before claiming a zero-state bug is closed.
- **The same split applies to WHOLE PAGES, not just cards — it bit twice more
  on 08-26.** `build_platform_page()` and `build_company_page()` are two page
  builders for one URL shape (`/companies/<slug>/`); which one runs depends
  entirely on whether `platform_category` is set. A batch added `BreadcrumbList`
  and the Phase 5.3 category chips to the floored builder only, and shipped
  **17 of 73** company pages with breadcrumbs and **2 of 18** qualifying
  companies with chips — VirtuHire (83 roles, 7 categories) and Hire Hangar
  (69, 7) among the misses. Both times the build passed and the schema counts
  looked plausible until they were counted against the number of pages that
  should have had them. **Every page-level addition must land in both builders,
  and the count to check is coverage (`grep -rl X | wc -l` against the page
  count), never mere presence.** The durable fix is to put the markup in one
  shared helper both builders call — `company_crumbs()` and
  `category_chip_links()` now do exactly that; add to those, not to a builder.
- **A throttled link check is not a verdict, and that made dead jobs immortal.**
  Workable rate-limits: `check_links()` correctly treats 429 as "unreachable"
  and KEEPS the job published, and `persist_link_verdicts()` correctly writes
  nothing for it. Together they meant a job Workable *always* throttled never
  got a verdict, never earned a dead strike, and so never retired — however long
  it had been gone. Measured 2026-08-29: **51 published jobs had never once been
  verified** (`link_status IS NULL`), five confirmed dead by hand (Chemin,
  Cloudlinux x2, ReWorks, TydeCo). The cause was checking ALL ~890 links every
  night, which tripped the limit early and blinded the rest of the run. **The
  lever is VOLUME, not spacing** — 12s spacing still drew 429s once tripped.
  `select_links_to_check()` now spends a per-host budget backlog-first
  (dead-streak, then never-verified, then oldest); one run went from 0 verdicts
  to **15 real dead verdicts**. A skipped job always has an ALIVE last verdict,
  because anything whose last verdict was dead carries a streak and is always
  re-checked.
- **The five search phrases are the DISCOVERY ENGINE, and they were silently
  truncated.** 61 of the 74 companies with listings were found by
  `scrape_workable_search.py`, not by picking a board — Wellington's point, and
  it is right: the method was good, only the refresh was broken. But every
  query shared one flat `MAX_PAGES = 25` (a hard 500 ceiling) while the file's
  own recorded measurement had `"south africa"` at **totalSize 1095**. The best
  query has been cut to under half its results since the day it was written,
  with nothing in any log to say so. Budgets are now **per query**, and each run
  reports whether a query **exhausted naturally or was TRUNCATED by its
  budget** — that report is how the next adjustment gets decided.
- **Nothing recorded which query found what, so the phrase list was never
  tunable.** `raw_jobs.discovered_by` now does, set on INSERT only. It is a
  COLUMN and must stay one: `content_hash` is taken over the payload alone, so
  a column marks no existing row changed, while putting it in the payload would
  re-hash all ~1,400 rows and re-create the 08-22->08-24 re-normalise deadlock.
  It is also listed in `dump_db.py`'s `RAW_HASH_COLS` — **a column that file
  does not know about does not survive a cold start.**
- **A rate-limited discovery run used to look exactly like a quiet one.** A
  failed fetch returned zero rows and the summary said nothing, so "no new
  companies today" and "the search never answered" were indistinguishable. The
  per-query report now prints `FETCH FAILED - not a real zero`, and any failed
  query marks the whole run `degraded`, which makes `expire_jobs.py` skip the
  source — a throttled discovery pass must never be read as "these jobs closed".
  Production is healthy as of 2026-08-29 (`fetched` ~1,680 a run, status `ok`);
  the 429s seen while building this were a local IP in Workable's penalty box.
- **One angry host can hold the whole build hostage.** Workable is paced at ONE
  request at a time, and `THROTTLE_RETRIES` waits up to ~20s per attempt, so a
  host that has decided to punish this IP costs ~80s for a SINGLE link. A
  42-link sweep was still running after 15 minutes on 2026-08-29. Against CI's
  `timeout-minutes: 120` that can eat the run — and a cancelled run saves no
  cache and loses all its work, which is the 08-22->08-24 deadlock exactly.
  `LINK_CHECK_BUDGET_SECONDS` now caps the sweep; anything not reached returns
  `SKIPPED`, which like a 429 is **not a verdict** — the job stays published,
  nothing is written, and `select_links_to_check()` puts it first next run.
  **Checking fewer links than planned is fine; not finishing the run is not.**
- **A site-wide safety floor must not live inside a function that stopped
  seeing the whole site.** `check_links()` ended with "fewer than 40 survive ->
  abort", which was right while it was handed every published job. The moment
  the gate became budgeted it was handed ~40, so an ordinary run with a dozen
  genuinely dead links tripped the floor and raised `SystemExit(1)` — **killing
  the build after the checker had spent minutes obtaining 15 real dead verdicts
  and before `persist_link_verdicts()` could write a single one.** Two runs in a
  row silently discarded their findings this way (the first to a unicode crash
  at the same point, the second to this). The floor is now
  `enforce_job_floor()`, applied at the call site where the whole site is known.
  **When you narrow what a function sees, re-check every guard inside it.**
- **A stored `link_status=200` is not proof a link is alive today.** TydeCo's
  "Sr. Accountant" carried a 200 on record and answered 410 when asked. That is
  why the recheck cycle exists, not just the never-verified backlog.
- **Lever runs regional instances and there is no cross-region fallback.**
  Lionbridge is EU-hosted (`jobs.eu.lever.co/lionbridge/...`); every guess at
  `api.lever.co` — `lionbridge`, `lionbridge-technologies`, `lionbridge-ai` —
  404s. `scrape_lever_company.py` takes `--base-url` for this.
- **A Workable company's ACCOUNT SLUG is not recoverable from anything we
  store.** Four routes checked and all failed: `jobs.workable.com/view/<code>/`
  carries a display name, the search payload has `company.id`/`title`/`website`
  but no subdomain, `apply.workable.com/j/<code>` redirects to `/oops`, and the
  rendered job page contains no `apply.workable.com/<account>` link. That is why
  the 61 search-only companies are refreshed by querying the search index per
  company rather than by pointing `scrape_workable_company.py` at each board.
- **Two Workable scrapers, two different identities for the same posting.**
  `workable_search` stores `source_uid` = the job UUID;
  `scrape_workable_company.py` stores the shortcode. Since `normalise_jobs.py`
  identifies a posting by `(source, source_uid)`, moving a company between them
  does not migrate it — it DUPLICATES it, and the slug-collision retry just
  lengthens the uid rather than failing, so every job silently re-URLs itself.
  Re-point identity with a migration instead; `normalise_jobs.py`'s UPDATE
  branch never touches `slug`, so a re-pointed row keeps its live URL.
- **A per-company query returns a company's ENTIRE listing, not its SA slice.**
  Unfiltered that measured ~2,255 new rows and ~1,280 needing normalisation
  across ~60 companies, against `NORMALISE_LIMIT=250` a night — the
  08-22->08-24 deadlock, re-created. `worth_storing()` gates DISCOVERY only;
  a row we already carry is always refreshed regardless, or `mark_seen()` would
  skip it and `expire_jobs.py` would age out a listing we just proved is live.
- **Unicode in DATA can kill an ASCII-only script, and it cost a whole run's
  findings.** A coconut emoji (U+1F965) in one Workable job title raised
  `UnicodeEncodeError` from the link gate's own progress print — AFTER the
  checker had obtained 15 dead verdicts and BEFORE `persist_link_verdicts()`
  could write them. The convention ("ASCII-only in prints") covers our own
  literals; job titles are not ours. `build_site.py` now calls
  `sys.stdout.reconfigure(errors="replace")` at import.
- **Never persist Somewhere's `isSourcingUnit` by adding it to the adapter.**
  The adapter dict is what `content_hash` is computed over, so a new key marks
  all ~1,735 Somewhere rows changed and triggers a ~2.8-hour re-normalise that
  exhausts the Gemini free tier — the 08-22→08-24 deadlock, re-created on
  purpose. The 90 Sourcing Unit rows were retired by matching the live flag on
  `source_uid`, never on the `SU - ` title (`BDR - ` and `CFO - ` are real
  titles in the same column). Persisting the flag needs its own session with
  that cost budgeted.
- **A platform may be named as accepting South Africans only if
  `companies.sa_quote` holds a verbatim published statement.** Hand-written
  prose bypasses every Rule 1/2 gate the pipeline enforces — that is how two
  live guides came to claim seven platforms with no evidence in the DB at all,
  and invented micro1's "$50–$200 per hour" from nothing. The rule lives in
  `guides_content.py`'s docstring. Check any NEW prose against the DB.
- **CSS column count is not card size.** `.cat-grid` at 3 columns still read as
  "smaller" than the homepage's `.ent-grid` cards at the same 3 columns,
  because a category card had a heading and one line while an ent-card has a
  logo, badges, a description and a footer stat. Matching the grid math is not
  matching the visual weight — measure actual rendered height, don't assume
  parity from matching CSS.

---
- **The backlog is INVISIBLE in the snapshot, and reading it there gives a
  confident zero.** `dump_db.py` dumps only settled rows (`normalised_hash =
  content_hash`) and prints the rest as a one-line count. So
  `SELECT count(*) FROM raw_jobs WHERE normalised_hash != content_hash` against
  a restored `curated.sql` **always returns 0**, whatever the real backlog is.
  That reading was reported as "backlog zero, no deadlock" on 2026-08-30 while
  the true figure was **1,811 and growing**. The only place the number exists is
  the `raw_jobs pending N rows omitted` line in the run log. **A measurement
  that CANNOT return a non-zero answer is not evidence of zero.**
- **A rejected row was retried for ever, and it jumped the queue.** Fixed
  2026-08-31. `normalised_hash` is stamped only on success, the reject path
  wrote nothing at all, and the pending SELECT had no `ORDER BY` — so SQLite
  answered it from the `UNIQUE(source, source_uid)` index and `raw_rows[:250]`
  handed the model the SAME failing rows first, every night. Proven in the run
  logs, not inferred: `12efd992`, `36a0a1fd`, `3773dfaf`, `8083188` and
  `8083207` were each rejected on 08-29 AND again on 08-30, and the reject
  count went 15 -> 20 as the pile grew. `raw_jobs.normalise_attempts` /
  `normalise_attempt_hash` / `normalise_last_error` now record it: three
  deterministic failures against one content_hash parks a row. **Quota and
  network errors never count** (`is_transient_error`) — free Gemini is metered
  per model per day, so counting them would park hundreds of good rows after
  one bad night. An edited posting changes its hash and unparks itself;
  `--retry-parked` and `--raw-ids` bypass parking, and any deliberate requeue
  must clear the columns the way `fix_ray_ai_source_uid.py` now does.
- **The 1,166 'backlog' rows were never drainable.** The §0a prefilter dropped
  rows without stamping anything, so they matched the pending query for ever:
  the 1,811 reported on 08-30 was ~645 real rows plus 1,166 that could never
  settle. The prefilter now parks its own decision (`normalise_attempts = -1`,
  no call ever spent), and `dump_db.py` reports **three** numbers — never
  tried, prefiltered, failed — and carries parked rows through a cold start.
  **Only `raw_jobs to normalise` can reach zero; that is the one to watch.**
- **Never write to the main connection inside the `as_completed` loop.** The
  first cut of the attempt bookkeeping did, which holds a write transaction
  open while worker threads write their own companies — SQLite answers
  `database is locked` and the whole source's pass dies. Failures are batched
  after the pool drains instead. A stubbed local harness caught it on the
  first run; nothing about it is visible by reading the code.
- **`ingest_runs` is not dumped, so a cold start silently disables a guard.**
  `dump_db.py`'s `CURATED` list is companies/specialties/jobs/job_countries/
  job_skills plus raw_jobs — `ingest_runs` is absent. `pipeline_guard`'s
  `recent_median_fetch()` reads that table for check 2 of `guard_unpublish()`
  ("fetch far below this source's recent median -> refuse to unpublish"), and
  the check is written `if med and ...`, so an empty table skips it entirely.
  After any cache miss the run history is gone and the guard that should catch a
  100%-unpublish event is off. CLAUDE.md says "check `data/runs.md` or
  `ingest_runs`" — only the markdown survives.
- **Derive an identity ONCE. Two expressions for the same id is a whole class of
  bug.** `scrape_teamtailor_company.py` stored `source_uid` with
  `identifier_value(ld, url)` but built its live set with its own
  `str(ld.get("identifier"))`, which stringifies the schema.org PropertyValue
  DICT. The 2026-08-27 fix corrected the first and not the second, so the
  overlap between `live` and `jobs.source_uid` was **exactly zero**: every night
  `mark_seen()` stamped nothing (freezing `last_seen_at`, which would age the
  jobs out at 21 days anyway) and `guard_unpublish()` retired every published
  job, while the same run printed "Skipped (unchanged): 5". **The tell in
  `runs.md` is `unchanged > 0` AND `unpublished >= unchanged` — a source that
  saw its postings and then called them gone.** Checked across all recorded runs
  and the whole snapshot: RAY AI was the only one.
- **A discovery gate is not an eligibility decision, and it is the main lever on
  cost.** Rule 1 binds who may set `sa_eligibility`; it does not require an LLM
  call on every posting in existence. `worth_storing()` (Workable) and
  `location_verdict()` (Greenhouse) decide only what is worth spending a call
  on, and the normaliser still needs a verbatim quote before anything publishes.
  Measured: INFUSE 373 -> 6 stored a night, and `"work from anywhere"` keeps 0
  of 20 while `"south africa"` keeps 20 of 20.
- **Gate DISCOVERY only — a row we already publish must always refresh.** First
  cut of the Greenhouse gate dropped 5CA's one published job out of `live_ids`,
  and `guard_unpublish()` retired it on the spot: the RAY AI shape, recreated by
  hand within an hour of diagnosing it. A published `source_uid` is now always
  in scope whatever the gate says. Skipping a refresh also stops `mark_seen()`
  stamping the row, and `expire_jobs.py` then ages out a listing we just proved
  is live. **Test a gate with the affected jobs PUBLISHED, or the regression
  cannot appear.**
- **Pushing `style.css` alone can never be visible, however correct it is.**
  Every page requests `/assets/style.css?v={BUILD_TS}` and `_headers` caches
  that `max-age=31536000, immutable` — safe precisely because a rebuild always
  mints a new URL. A CSS-only push between builds leaves every page pointing at
  the old immutable URL: the file is right at the origin and the site still
  renders unstyled. Confirmed 08-30 — the `pages.dev` preview served 42,118
  bytes with the fix while the apex served 40,812 from cache, same HTML, same
  CSS URL. Either purge the zone (Cloudflare dashboard -> the DOMAIN, not the
  Pages project -> Caching -> Configuration -> Purge Everything) or wait for the
  next build. **A `curl` of the bare asset path proves nothing; fetch the exact
  `?v=` URL the page requests.**
- **`llm_provider` fails over, it does not load-balance — ~14,900 free requests
  a day go unused.** `call()` walks `PROVIDERS` in order and only advances after
  a failure, so the run lives on `gemini-3.5-flash-lite`'s 500 RPD while
  `gemma-4-31b-it`'s 14,400 sits idle. Each provider already has its own
  `HostPacer` (keyed on provider NAME, not host) and Google meters free quota
  per model, so concurrent dispatch is a legitimate ~3x. **Tokens have never
  been the constraint** — clearing the entire 1,811-row backlog needs ~2.8M
  tokens. The constraint is wall-clock: ~9.4 jobs/minute, so 1,811 rows is 193
  minutes inside a 120-minute run. Do not solve this by adding a token
  aggregator.
- **The site's own footer made a promise the pipeline could not keep.** "Every
  apply link checked before publishing" shipped on all ~1,145 pages while 191 of
  998 published jobs had `link_status IS NULL` and had never been checked once.
  Editorial copy in `build_site.py` is subject to the same evidence standard as
  `guides_content.py` — **grep the templates, not just the guides**, when
  auditing what the site claims.
- **A stale local checkout is not a neutral inconvenience — it manufactures
  false diagnoses.** On 2026-09-01 the `site-output/` working copy was sitting
  on `hermes/css-batch-2026-08-26`, **10 commits behind `origin/master`**, with
  a `git status` showing ` M assets/style.css` that was **only CRLF vs LF**.
  Reading state from that checkout is what produced the 08-31 session's report
  that the site's CSS was not live, when the deployed stylesheet had served it
  for days. The same shape in the pipeline repo left a fully-merged
  `hermes/batch-2026-08-26` lying around. **Before reading anything from a
  working copy, check what branch it is on and how far behind its remote it is**
  — `git rev-list --count HEAD..origin/<branch>`. And prove content claims with
  hashes, not with `git status`: `git show origin/master:path | tr -d '
' |
  sha1sum` against the same on the working file settles CRLF noise in one line.
- **Work that is finished, screenshotted and documented can still be invisible,
  because nobody ran `git commit`.** `8bf7be7` — the `/companies/` retitle and
  the whole `/outsourcing-to-south-africa/` page, built on paid DataForSEO
  measurement — sat uncommitted in the working tree from 08-31 to 09-01. CI
  builds from `origin/main`, so uncommitted work is not "not deployed yet", it
  is one `git checkout -- .` from gone. The site-repo commit `c2abeed8` says the
  same thing about CSS in its own message. **End a session by reading
  `git status` in BOTH repos and either committing or deliberately discarding
  every line it prints.**
- **Check a guide's claims against the DB before wiring it, including the ones
  that sound like boilerplate.** Guide 3 asserted "no legitimate platform on
  this site charges applicants anything" — contradicted by our own Upwork
  record, "you build a profile, buy 'Connects' credits, and bid". It sat
  directly under the red flag "You pay to get the job". The honest version (a
  fee to START is the flag; a cut of what you already earned is ordinary) is a
  better paragraph than the false one.

---

## OPEN, IN PRIORITY ORDER

Last reconciled 2026-09-01. See `plan.md` for detail. **Completed items are not
listed here** — the lesson from each lives in HARD-WON DETAILS or RULES above.

**Wellington's steer, 2026-08-30: traffic acquisition ahead of housekeeping.**
Items 6-9 are blocked on him and are the ones that move readers.

1. **VERIFY `8bf7be7` ON TONIGHT'S RUN.** Pushed 2026-09-01 after this pass
   found it sitting uncommitted since 08-31. It retitles `/companies/` and the 8
   category pages to job-seeker intent and adds `/outsourcing-to-south-africa/`.
   It was test-built in isolation against the bot's snapshot before pushing (8
   pages retitled, 0 leftovers, in sitemap, linked, no `$` figures) but has
   **never run in CI**. Check on the live site after the run: `/companies/`
   title reads "Companies That Hire South Africans for Remote Work", H1 "Who
   hires South Africans for remote work"; **8** pages carry "You Can Join From
   South Africa" and **0** still say "Hiring South Africans";
   `/outsourcing-to-south-africa/` returns 200, is in `sitemap.xml`, is linked
   from `/companies/`, and `grep '\$[0-9,]*'` on it returns nothing.
2. **The link-verdict backlog is the figure moving the wrong way: 258 published
   jobs have never been link-checked**, up from 191 on 08-30 and 51 on 08-29.
   Intake outruns the per-host budget. This is not cosmetic — `3032487` had to
   remove the footer's "every apply link checked before publishing" precisely
   because it was false, and it stays false while this climbs. The lever is
   VOLUME, not spacing. Consider raising `LINK_CHECK_BUDGET_SECONDS` now that
   the run has **74 minutes of headroom** rather than 24.
   *(The normalisation backlog that used to sit here is DRAINED — 179 rows.
   Do NOT add a token aggregator: tokens were never the constraint, wall-clock
   was, and load-balancing `llm_provider` is now headroom rather than a need.)*
3. **Rewrite the 7 entry-level facet pages for "no experience" phrasing**
   (`build_site.py:1896`). They already exist and are already indexed — this is
   a rewrite, not a build — but they say "Entry-Level" twelve times and "no
   experience" twice, and the demand is on the second phrasing. **Sized
   honestly:** the theme is ~1,780/month across 10 terms, NOT the ~5,900 first
   claimed, which summed 68 near-identical variants Google collapses. Real, but
   the brand terms in item 6 are bigger. Detail in `seo/README.md`.
4. **`lastmod` carries no signal: 98.1% of sitemap URLs claim to have changed
   today, every day** (`build_site.py:3273`). **Read the ten-line rationale at
   `build_site.py:3261` first** — this revises a deliberate earlier fix whose
   intent was right and whose field is wrong. The sitemap is the least-indexed
   thing on the site (12%), so this is not cosmetic.
5. **Tune the search phrases.** The yield report is decisive — `south africa`
   found 319 of 323 new rows and exhausts naturally; the other four phrases
   produced FOUR new rows between them. The report's own "raise budget" advice
   is wrong for those. Re-read it once the discovery gate has run. Worth one
   probe: `autoAppliedFilters` in the response suggests a country filter exists,
   which would beat phrase-matching outright.
6. **Companies still lacking the platform content floor.** 36 have it, across 8
   of 9 categories. Left: Support Platforms (still 0 — genuinely nothing clears
   Rule 1), the 7 checked 2026-08-27 that did not clear (Clickworker, Rev,
   GoTranscript, Scribie, Fiverr, Proxify, Gun.io), Lemon.io (leaning excluded,
   unconfirmed), and the Tier-C long tail. **Refused on evidence, do not
   re-research without new evidence:** Ethos, Vetto, SupportYourApp, Staff
   Scout, Scalesource. **`platform_category` grants the floor template AND
   guarantees a page — never set it speculatively.**
7. **Referral codes go on all outbound links** (Wellington, 2026-08-22). **2 of
   36** floored platforms carry one — AfterQuery and Mercor. He supplies every
   code; never sign him up for anything.
8. **Re-inspect the six pages indexing was requested on, ~1 week after
   2026-09-01.** The four brand pages — `/companies/somewhere/`,
   `/companies/upwork/`, `/companies/telus-digital/`, `/companies/virtuhire/`
   — were **submitted via the Search Console UI on 2026-09-01** and each
   confirmed "Indexing requested" on screen (Upwork was already "URL is on
   Google"). **A request is a hint, not a guarantee**, so the job is not done
   until re-inspection shows them indexed. `/companies/hire-hangar/` and
   `/companies/hire-overseas/` were sent to Wellington to submit himself and
   are **unconfirmed** — ask him before assuming. Evidence and the exact
   wording are in `seo/README.md` under "First four actions".
   *(This item read "WELLINGTON: request indexing, ~15 min" until 09-01, copied
   from the 08-31 handoff, which was already out of date when it was written.
   `seo/README.md` had recorded the work as done. That contradiction is why the
   WHICH DOC TO FOLLOW rule at the top of this file exists.)*
9. **WELLINGTON: Bing Webmaster Tools**, ~15 min. Last open Phase 0 item. Also
   feeds ChatGPT search, and `robots.txt` already allows the citation crawlers.
10. **WELLINGTON: Facebook groups.** plan.md is blunt that on a young domain with
   no backlinks this is the fastest realistic traffic, ahead of organic search.
11. **Guide 4.** The token system makes a new guide cheap and safe; safe topics
   are ranked in plan.md 6.7. **Check any new prose against the DB before
   wiring** — two of guide 3's claims were false on review.
12. **Tier-C long tail.** 130 companies, 43 with published jobs, 27 with fewer
    than three. `noindex` on **0 of 115** live company pages — not started.
13. **Older card styles** still on `/companies/`, `/agencies/`
    (`.platform-card`, via `build_platform_category_page()`), the guides, and
    `build_company_page()`'s pre-floor fallback.
14. **`update_pipeline.py` never commits the code repo**, so `data/curated.sql`
    regenerates each run (step 4b) and sits uncommitted. Wellington has not
    decided whether an unattended job should push to his repo.
15. **Phase 5.6 visible breadcrumbs and 5.7 "similar roles"** (16 of 60 sampled
    job pages). JSON-LD breadcrumbs are already at 114/114 and 60/60.
16. **Small, unchanged:** 92 orphan jobs (company_id pointing at deleted
    companies, none published); 8 of 1,109 published jobs get no `JobPosting`
    markup because their description is under 300 chars, which is correct
    behaviour; the rasterised icons have opaque white corners (`favicon.ico` is
    what Google and bookmarks use — but `apple-touch-icon.png` must STAY opaque
    or iOS renders it black); Assist World's jobs carry no pay figures because
    none of their postings state one; one Lionbridge posting was published at
    two URLs from a missed legacy `source` row and should have aged out around
    01 September — confirm it did.
