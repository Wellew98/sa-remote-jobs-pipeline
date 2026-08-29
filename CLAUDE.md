# CLAUDE.md — entry point

Written 2026-08-20. **Keep this file short.** It was deleted once because the
previous version sprawled to 300+ lines and confused more than it helped. If
something belongs in a plan, it goes in `plan.md`, not here.

Two docs, that is all: **this file** (who, what, rules, where things are) and
**`plan.md`** (the plan and its progress).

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
6. **Never invent a fact, figure or company.** Wellington checks. "Not published" is a valid answer and often the right one.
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

## STATE (verified 2026-08-25 against the live site)

- **The nightly pipeline completes. It never had before.** Actions run
  `32750399297`: `success`, 47m25s, cache saved, deployed. The two runs before
  it were cancelled at exactly `timeout-minutes: 90`; the Windows task had 1
  success in 12. See `plan.md` for the deadlock and the fixes.
- **854 published live; the local `jobs.db` holds 739 after the Sourcing Unit
  retirement (731) plus a small live normalise run on VirtuHire (+8) this
  session, and is otherwise BEHIND the bot,** which scrapes, builds and
  pushes on its own now. Do not build from the local DB and push. **The gap is
  now two things at once** — the bot is ahead on scraping, and this machine is
  ahead on the 90 retirements plus the 8 platform-content-floor additions,
  none of which reach the site until the branch merges. Reconcile
  deliberately; do not read one number as the other's error.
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
- **Repos.** `sa-remote-jobs` (public) is `site-output/` → Cloudflare, head
  `e711a2a3` **(pushed by the bot, not by this machine)**.
  `sa-remote-jobs-pipeline` (**private**) is the code + `data/curated.sql`,
  head `cbf458b`. Private because that dump is the whole curated database —
  the asset is the data, not the code.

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

**Company freshness is three tiers, not one** (measured 2026-08-29 against the
bot's own snapshot). **12 companies have a dedicated daily scraper** in
`COMPANY_SCRAPERS` — Somewhere (430 jobs), Assist World (93), VirtuHire (90),
Hire Hangar (71), Cherry Assistant (21), Hire Overseas (12), Scalesource (5),
RAY AI (5), Welo Data (3), ALX Africa (1), plus **INFUSE, 5CA and Lionbridge,
adopted 2026-08-29**. **61 companies (152 jobs) arrive via the Workable search**
and had no scraper of their own until `scrape_workable_companies.py`; before it,
25 of the 61 had not been re-confirmed on the day checked, three not since
08-13. **343 company records have no jobs at all** — the hand-researched
platform pages, refreshed by nobody.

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
- **CSS column count is not card size.** `.cat-grid` at 3 columns still read as
  "smaller" than the homepage's `.ent-grid` cards at the same 3 columns,
  because a category card had a heading and one line while an ent-card has a
  logo, badges, a description and a footer stat. Matching the grid math is not
  matching the visual weight — measure actual rendered height, don't assume
  parity from matching CSS.

---

## OPEN, IN PRIORITY ORDER

See `plan.md` for the detail. Headlines:

0. ~~A live guide publishes a fabricated figure.~~ **DONE 2026-08-25.** It was
   worse than recorded: seven platforms claimed as SA-eligible with no evidence
   in the DB at all, and micro1's "$50–$200 per hour" invented from nothing
   (micro1 has 26 rows and zero salary figures). Both guides rebuilt from the
   floored platform records; verified gone from the live site by fetch.
   **The rule it produced, now in `guides_content.py`'s docstring: a platform
   may be named as accepting South Africans only if `companies.sa_quote` holds
   a verbatim published statement. Check any new prose against the DB.**
1. **Companies still lacking the platform content floor:** Ethos and Vetto
   remain refused (no new evidence); SupportYourApp and Staff Scout newly
   refused 2026-08-27 (re-checked, neither clears Rule 1 today); Scalesource
   newly refused 2026-08-27 (its board turned over — see STATE). The ten
   agencies, SME Careers, and 11 of the ~19 "likely/unclear" platforms are all
   DONE — see STATE, 36 companies now hold the floor. What is left: Support
   Platforms (still 0, genuinely nothing clears Rule 1), 7 platforms checked
   2026-08-27 that did NOT clear (Clickworker, Rev, GoTranscript, Scribie,
   Fiverr, Proxify, Gun.io — see plan.md for why each), Lemon.io (leaning
   excluded, not confirmed either way), and the Tier-C long tail. Full list and
   reasoning in `plan.md`. **`platform_category` grants the floor template AND
   guarantees a page — never set it speculatively.**
2. **Referral codes go on all outbound links** (Wellington, 2026-08-22).
   AfterQuery's is live, the rest still pending. This **contradicts the
   monetisation line above**, which he has changed — update it rather than
   reverting the work. He supplies every code; never sign him up for anything.
3. `/companies/`, `/agencies/`'s own card style (`.platform-card`, via
   `build_platform_category_page()`), the guides, and `build_company_page`'s
   pre-floor fallback still use the older card classes. `/platforms/` (the hub)
   and `/categories/` (the index) got a real pass on 08-24 — bigger cards with
   actual description text, matching the homepage's `.ent-card` sizing — so
   check those two off before assuming this item is still all-open.
4. ~~Homepage "Browse by Category" is still second-to-last.~~ **DONE 2026-08-26,
   on the `hermes/batch-2026-08-26` branch.** It now sits second, directly under
   the hero, sliced by **platform category** with **AI Training as its own
   section** — the shape Wellington asked for three times. The same pass closed
   traffic item 5.1: the homepage links all 7 individual `/categories/{slug}/`
   pages, having previously linked none of them.
5. Tier-C long tail (~130 employers) still needs demoting and `noindex`.
6. ~~Daily run moves to GitHub Actions.~~ **DONE — it is the primary now.**
   Three consecutive successes (47m25s, 35m08s, 37m45s), warm cache each time;
   `timeout-minutes` dropped to 120 on 08-26.
7. ~~Task Scheduler reliability~~ **The Windows `SAJobsUpdate` backup task was
   DISABLED on 2026-08-26, deliberately.** It fired daily with no `--skip-push`
   and its push path had no `git pull`, so each morning it tried to push a build
   made from a stale tree (821 jobs vs the bot's 854). Only origin being ahead
   caused the rejection — one force-push away from reverting the live site.
   **A flaky second writer that cannot pull is worse than no backup.** If a
   backup is ever wanted again: it must pull first and must never push a build
   from a DB that is behind origin. The task remains defined but disabled; the
   timeout item in item 6 was done in the same pass.
8. `update_pipeline.py` pushes `site-output/` nightly but **never commits the code repo**, so `data/curated.sql` regenerates each run (step 4b) and sits uncommitted. Wellington has not decided whether an unattended job should push to his repo.
9. ~~Remote Raven: three of its apply links died in the 2026-08-21 gate, and
   its page still cites a 410 posting as eligibility evidence.~~ **The dead
   citation is FIXED 2026-08-27** — see STATE. The link-death pattern itself
   continues (now 4 of 6 published jobs, not 3) and is not fixed, deliberately:
   the pipeline's own two-strike safeguard hasn't confirmed them dead yet
   (Workable's concurrent-check behaviour is reading them as unreachable, not
   dead — also recorded in STATE), and hand-unpublishing on a single manual
   check would bypass that safeguard rather than fix it.
10. ~~88 job titles carry an `SU - ` prefix.~~ **CLOSED 2026-08-26. Wellington's
    decision: unpublish them all.** SU = Sourcing Unit, from Somewhere's own
    `isSourcingUnit: true` API field — talent-pool entries, not client
    vacancies. `scripts/retire_sourcing_units.py` retired **90** rows (not the
    88 on record) with `retired_reason='sourcing_unit'`; local published fell
    821 → 731. **It matched on the live flag by `source_uid`, never on the
    title** — `BDR - ` and `CFO - ` are real titles in the same column, and two
    genuine Sourcing Units had been renamed upstream to carry a prefix our
    stored copies lacked, so title-matching would have both over- and
    under-reached. No redirects, per `build_redirects()`'s settled call that
    retired listings 404. `normalise_jobs.py` keeps them unpublished on
    re-scrape, so it sticks.
    **Do NOT "fix" this by adding `isSourcingUnit` to `scrape_somewhere.py`'s
    adapter:** the adapter dict is what `content_hash` is computed over, so a
    new key marks all ~1,735 Somewhere rows changed and triggers a ~2.8-hour
    re-normalise that exhausts the Gemini free tier — the 08-22→08-24 deadlock,
    re-created on purpose. Persisting the flag needs its own session with that
    cost budgeted.
