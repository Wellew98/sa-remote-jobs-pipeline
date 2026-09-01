# PLAN — platform-category directory

Updated 2026-08-31. Read `CLAUDE.md` first for rules, state and the traps —
**its OPEN, IN PRIORITY ORDER list is the single current todo.** This file
holds the detail and the history behind it. Completed work was ticked off and
removed from both on 2026-08-29.

**Two plans live in this file.** The platform-directory work is below;
the traffic roadmap is at **ORGANIC TRAFFIC** (phases 0-7, counts verified
against the DB). Phases 1 and 2 shipped 2026-08-25; **Phase 0 is Wellington
signing up for Search Console and blocks judging any of it.**

**Wellington 2026-08-25: content and the blog are the lever.** The sequencing
table in that section is ordered on that basis, and the `marketing-skills`
plugin is installed to serve it. Drafting `.agents/product-marketing.md`
unblocks every content skill and is the first item after measurement.

---

## HANDOFF — 2026-08-31 (the backlog was never the number we were reading)

Wellington asked three questions in sequence: did the backlog clear, why do we
have it at all, and then fix it. Answering the first properly reopened the
second.

**Did it clear: no, but it fell for the first time.** The 08-30 run (`33318859241`,
success, 59m56s, down from 1h36m) reported `raw_jobs pending` **1,811 -> 1,483**.
The 08-30 gates worked exactly as intended: the two Workable paths put **22 new
rows** into `workable_search` (4 sweep + 18 per-company refresh) against 250
normalised. INFUSE stored **6 of 387**. `classify_categories` spent **154 of 974**
calls. No source failed.

### The number itself was wrong, and that changed the plan

1,166 of those 1,483 rows can never settle. The §0a prefilter drops a row
WITHOUT stamping `normalised_hash`, so it matches the pending query for ever.
Both runs printed exactly `Prefiltered out: 1166`. So the drainable figure was:

    08-29:  1,811 - 1,166 = 645
    08-30:  1,483 - 1,166 = 317

At 250 a run against ~22 arriving, **317 clears in about two runs on its own.**
That is why **load-balancing `llm_provider` was demoted from 'the big one' to
headroom** (item 2 below): it was queued because 1,811 rows would not fit in a
120-minute run, and 317 fits comfortably. It would also have re-failed the
stuck rows 3x faster.

### The cause nobody had recorded: rejects are immortal AND they queue-jump

`normalised_hash` is stamped only in the success branch. The reject path wrote
nothing at all — no counter, no error, no bookkeeping anywhere in the file —
so a row that always fails is indistinguishable tomorrow from one never tried.

Worse, it was tried FIRST. The pending SELECT had no `ORDER BY`, so SQLite
answered `WHERE source=?` from the `UNIQUE(source, source_uid)` index and
`raw_rows[:250]` took the front of that stable order. Failures near the front
of the UUID space kept their slot every night.

**Proven in the logs, not inferred:** `12efd992`, `36a0a1fd`, `3773dfaf`,
`8083188` and `8083207` were each rejected on 08-29 AND again on 08-30, and the
count went 15 -> 20 (roughly fourteen carried plus six new). The repeat
offenders fail the verbatim check on a sentence the model composed ("This is
not an active vacancy. It is an ongoing talent pool..."). The check is right to
refuse it, and would refuse it again every night for ever.

Trajectory, stated honestly: once the real backlog drains, ~22 rows arrive a
night and ~8% fail permanently, so the pile grows ~2/night and takes **months**
to reach the 250 ceiling. It is a quiet tax, not an emergency — but nothing in
the log distinguishes twenty fresh rejects from the same twenty for the
hundredth time.

### What shipped — `66fed3d`, pushed to origin/main 2026-08-31

`raw_jobs` gains `normalise_attempts` / `normalise_attempt_hash` /
`normalise_last_error`. Three deterministic failures against ONE content_hash
parks a row: still pending, no longer dispatched. Counting against the hash is
what makes it safe — an edited posting starts clean with no scraper needing to
know parking exists.

- **Quota and network errors never count** (`is_transient_error`). Free Gemini
  is metered per model per day, so counting them would park hundreds of good
  rows after one bad night — a worse bug than the one being fixed.
- The **prefilter records its own decision** the same way (`attempts = -1`, no
  call ever spent), so those 1,166 stop being re-derived nightly and stop
  poisoning the count.
- The queue is ordered **never-tried first**, FIFO by id inside a tier.
- `--retry-parked` and `--raw-ids` both bypass parking; `fix_ray_ai_source_uid.py`
  clears the columns when it requeues, or that repair would run, report success
  and silently change nothing.
- `dump_db.py` reports **three numbers** and carries parked rows through a cold
  start, or every cache miss resurrects rows already proven to fail.

**A bug I introduced and the harness caught.** The first cut wrote each failure
inside the `as_completed` loop. That holds a write transaction open on the main
connection while worker threads write their own companies, and SQLite answers
`database is locked` — the source's whole pass dies. Failures are batched after
the pool drains instead. Invisible by reading the code; it surfaced only because
a stubbed harness removed the network latency that normally spaces the writes.

**Verified with no network against a copy of `jobs.db`:** attempts climb 1/2/3
then freeze; a transient error still sits at 0 after four runs and is still
retried; a success clears the record; a rewritten payload unparks itself at
attempts 1; `--retry-parked` and `--raw-ids` both reach parked rows; 450 rows
parked by the prefilter are skipped before dispatch next run; the dump
round-trips with zero duplicate ids and the restore keeps the parks.

### Adjacent, named and NOT fixed

The success path still writes to the DB from the main thread while workers write
from theirs, with only a commit every 20 rows between them — the same
contention, surviving today on network latency spacing the writes out. Worth
closing properly; it did not belong in this commit.

---

## HANDOFF — 2026-08-30 (the first real run, and what it exposed)

Wellington asked for an audit of the live site against the plans, then to work
the list in priority order with **traffic ahead of housekeeping**.

**Open item 1 is CLOSED.** `09ad6e1` and `cea576e` ran in CI on 2026-08-29
(run `33260369201`, success, 1h36m). All five checks pass: the four new sources
report `ok`, the link gate produced its first real verdicts (20 jobs reached
`link_dead_streak=2` and **all 20 unpublished**), `workable_search` fetched
2,538 against 1,688, and `discovered_by` is in `schema.sql` so it survives a
cold start.

**The run also broke four things, and the audit found two more.** Five commits
were pushed in response and **NONE has executed in CI yet** — that is open
item 1 for the next session, the same shape as last time.

Counts as at the 08-29 snapshot: **998 published jobs, 82 companies with
listings, 432 company records, 36 with the platform floor.**

### What was wrong, and what was done

**1. RAY AI unpublished its own live jobs every night.** Its page read "Open
roles: None today" while its board carried five live SA-remote roles the
scraper fetched in the same run. The log contradicted itself: `Skipped
(unchanged): 5` then `Unpublished 5 jobs no longer live`. **The recorded
diagnosis (poisoned `raw_jobs` rows) was NOT the cause.** Proved by probing the
live set the guard actually receives:

    live set   "{'@type': 'PropertyValue', 'name': 'RAY AI', 'value': '5686295'}"
    jobs table "5686295"
    OVERLAP    NONE

The 08-27 pass fixed `identifier_value()` but not the OTHER place the same id
was derived — `scrape_teamtailor_company.py` built its live set with its own
`str(ld.get("identifier"))`. So `mark_seen()` also matched nothing and
`last_seen_at` froze at 08-20, which would have aged the jobs out at 21 days
regardless. One-line fix: derive the identity ONCE, at both call sites.
`fix_ray_ai_source_uid.py` additionally repairs `raw_jobs` (it only ever
touched `jobs`) and clears `normalised_hash` so the pipeline re-derives
publication itself rather than a repair script asserting `is_published=1`.
**Checked the whole snapshot and all 9 recorded runs: RAY AI is the ONLY
company affected.**

**2. INFUSE burned the whole LLM budget for zero jobs.** Its board is
country-by-country (`location.name` = Ukraine 19, Poland 17, Georgia 15, ...)
and exactly 6 of 387 say South Africa. The old comma test kept all 373
comma-free country names, so INFUSE alone spent 250 LLM calls and 27 of the
run's 96 minutes to publish NOTHING (238 came back `unknown`). A structured
location gate cuts it to 6 while keeping all 6 SA postings. ALX Africa
unchanged at 10, so no regression.

**3. `classify_categories.py` never set a call budget**, so it inherited
`llm_provider`'s flat 400 regardless of workload, spent it at ~job 100 of 152
and abandoned 50. Published jobs with no category went 26 -> **62** against the
script's own target of <10. Budget is now proportional to the work.

**4. The keyword sweep had no discovery gate.** `worth_storing()` already
existed and was already proven on the per-company path — it had simply never
been applied to `scrape_workable_search.py`, which is where the waste is. See
THE BACKLOG below.

**5. A stylesheet commit had never been pushed** — `.rolelist__head` was still
UNCOMMITTED on `hermes/css-batch-2026-08-26` (c2abeed8 never contained it),
rendering "RoleLevelPay" as run-together text on ~940 of 989 job pages, and
`.cat-chips` clipped 5 of Assist World's 7 categories mid-word. Pushed as
`5f3b0c05`, built from `origin/master` via plumbing so none of the 1,201 stale
local build files rode along. **Third recurrence of this failure.**

**6. Guide 3 was reviewed against the DB and TWO of its claims were false.**
See EDITORIAL below.

### THE BACKLOG — cause and fix

**The recorded reading was wrong, and so was mine at first.** `dump_db.py`
dumps only settled rows, so measuring the backlog from `curated.sql` can never
find one — it always reads zero. The real figure is printed in the run log and
it is **growing**: 1,206 -> 1,312 -> 1,355 -> **1,811** over four runs.

**The cause is arithmetic.** Two scrapers write into `source='workable_search'`
— the keyword sweep (323 stored) and the per-company refresh (216) = 539 a run,
against a `NORMALISE_LIMIT` of 250 that is per SOURCE, not per scraper. Adding
the second scraper doubled intake against an unchanged ceiling: **+289 a run,
forever.** INFUSE added another +123. Together +412 against the +456 observed.

**Raising the cap is not the lever.** Normalisation is paced at one request per
4.5s to stay inside Gemini's 15 RPM, so 250 rows already costs ~27 minutes of a
120-minute budget, and a cancelled run saves no cache — the 08-22->08-24
deadlock. The fix has to be less intake.

**Why the cap is hit at all:** `workable_search` yields **17.8%**. Of 1,680
normalised rows, 659 came back `excluded` and 170 `unknown` — 49% of every LLM
call produced a row that can never publish — and **493 of those 659 exclusions
(75%) rested on nothing but a bare location string** like `LOCATION: , Spain
(remote)`. We were spending the scarce resource to re-derive a fact the payload
already carried.

Measured against the live endpoint, one page per query:

    "south africa"        20 results -> keep 20, drop  0
    "work from anywhere"  20 results -> keep  0, drop 20   (UK, Germany, Spain)

`worth_storing()` now gates the sweep too, on NEW rows only. It also moved to
`scrape_workable_search.py` as THE one definition, imported by
`scrape_workable_companies.py` which used to hold the only copy.

### Tokens are NOT the constraint — do not chase more of them

Wellington asked which LLM does normalisation and noted we are not spending
tokens. **Free-tier Google Gemini**, four models on one key, tried as a
FAILOVER chain: `gemini-3.5-flash-lite` and `gemini-3.1-flash-lite` (15 RPM,
500 RPD each), `gemma-4-31b-it` (30 RPM, **14,400 RPD**), `gemini-3.6-flash`
(20 RPD, near useless). Cerebras and DeepSeek stay gated behind `--allow-paid`.

Numbers, weighed against the FreeLLMAPI note in the repo root:

- tokens to clear the whole backlog: **~2.8M**, against 4 billion — 0.07%
- requests/day available: **15,420**; needed: 1,811
- requests/day actually used: **~500**, because the chain is failover, not
  load-balancing — **~14,900 requests/day of free quota sits idle every night**

The binding constraint is wall-clock: ~9.4 jobs/minute measured, so 1,811 rows
would take **193 minutes** inside a 120-minute run. More tokens buys nothing.
**The real lever, still open: dispatch across the models concurrently instead
of only on failure.** Each has its own pacer and its own per-model daily quota,
so that is a legitimate ~3x — 250 rows in ~9 minutes instead of 27 — with no
new provider and no spend.

### EDITORIAL — guide 3 is wired, and the footer was lying

Guide 3 (scam-spotting) was drafted 08-26 and left unwired pending review. Every
claim was checked against the DB first. **Two were false:**

1. *"No legitimate platform on this site charges applicants anything."*
   Contradicted by our own Upwork record: *"You build a profile, buy 'Connects'
   credits, and bid on client-posted jobs."* That sentence sat directly under
   red flag #1, "You pay to get the job", so a reader who bought Connects and
   got nothing would have been misled by us specifically. Replaced with the
   distinction that actually helps: a fee to START is the red flag, a cut of
   what you have already earned is ordinary — and Connects named as a real cost
   with no guaranteed return.
2. *"a link-health check before publishing"* — false for **191 of 998 (19%)**
   which have `link_status IS NULL` and have never been verified once.

**The same false claim was in the site FOOTER on every page** (176 of 176
sampled, so all ~1,145): *"Every apply link checked before publishing."* That
mattered more than the guide — a promise the site made site-wide and could not
keep. Both fixed.

Verified true and left alone: all four tokens resolve and the build hard-fails
on an unresolved one; the Prolific claim (`sa_accepted=0`, real `sa_quote`);
"every listing carries eligibility evidence" (0 of 998 with empty
`sa_evidence`); the age flag genuinely renders ("over 2 years old" on a 2024
posting).

Guide 3 is `topic="general"`, so it links from every job page —
`build_job_page()` builds a LIST of related guides, so it adds a second link
rather than replacing the existing one.

### plan.md was stale about the SEO phases — corrected in place below

Phases 3, 4 and 5 were marked "not started". Checked against the DEPLOYED pages
rather than the doc, most of that work is live: per-URL `lastmod`, `FAQPage`
36/36, `Organization`+`WebSite`, `BreadcrumbList` 114/114 company and 60/60 job
pages, `ItemList`, homepage->categories, job->guides 60/60, footer policy links.
The phase headings below now say so. Also `validThrough` ships on 59 of 60
sampled job pages, while this file still said the column does not exist and it
was an open Rule 6 decision.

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

4. The discovery engine itself, after Wellington's correction that the five
   phrases were a **good method that simply never refreshed**. Every query
   shared one flat 500-result ceiling while the file's own recorded measurement
   had `"south africa"` at totalSize 1095 — the best query cut to under half,
   silently, since the day it was written. Budgets are now per query, and each
   run reports whether a query exhausted or was **TRUNCATED**. Added
   `raw_jobs.discovered_by` (which phrase found a row) because nothing had ever
   recorded it, so the list could never be tuned on evidence. A failed fetch
   now says `FETCH FAILED - not a real zero` and marks the run degraded.

**Shipped:** `09ad6e1` (1-3) and `cea576e` (4), both on `main`.

**VERIFIED 2026-09-01.** Both commits executed in CI on the 2026-08-31 run
(`33421937977`, success, 45m33s) and every check passed — see CLAUDE.md STATE.
The paragraph below records why they could not be tested locally at the time.
Originally written as: "NOT YET VERIFIED — this is the first thing next
session." Neither commit had The last run was 08:48 UTC on 08-29, before the push. The
per-query budgets and truncation report could not be tested locally at all:
this session's investigation put the machine's IP in Workable's rate-limit
penalty box and every `?query=` call returned 429 (production is unaffected —
`data/runs.md` shows ~1,680 fetched a run, status `ok`).

**Not done, deliberately:** no new search phrases (wait for the yield report);
the 61 companies still have no board scraper of their own — their Workable
account slugs are not recoverable, verified four ways, so the search index is
the refresh path; the 343 platform pages are unchanged.

---

## Previous sessions (context — do not redo)

The 2026-08-25 handoff below and the sections after it are kept for background.
**Everything they list as open has either been done or moved into CLAUDE.md's
OPEN list, which is the single current todo.** Read that first.

## HANDOFF — 2026-08-25 and 2026-08-24 (superseded, condensed 2026-08-29)

Every number these two sessions recorded is now stale (they were written at 821
and 836 published jobs and 14 floored companies; current figures are in
CLAUDE.md STATE). The write-ups were removed rather than left to rot. What they
produced that still matters:

- **The nightly pipeline was made to complete** — it never had before 08-25.
  Both prior Actions runs were cancelled at exactly 90 minutes and the Windows
  task had 1 success in 12. The deadlock and its fixes are in CLAUDE.md's
  PIPELINE and HARD-WON DETAILS sections.
- **The editorial audit** (a CLAUDE.md open item at the time; since closed). Two live guides claimed
  seven platforms as SA-eligible with no evidence in the DB, and invented
  micro1's "$50-$200 per hour". Both were rebuilt from the floored platform
  records and verified gone by fetch. The rule it produced is in
  `guides_content.py`'s docstring and CLAUDE.md's traps list.
- **The 08-24 UI pass** — `/platforms/` and `/categories/` got real cards with
  description text matching the homepage's `.ent-card` sizing. The remaining
  older card styles are CLAUDE.md open item 13.

### Repos

| Repo | Holds | Visibility |
|---|---|---|
| `Wellew98/sa-remote-jobs` | `site-output/`, deploys via Cloudflare on push | public |
| `Wellew98/sa-remote-jobs-pipeline` | code + `data/curated.sql` | **private** |

Heads are deliberately not recorded here — the bot pushes both and any number
written down is wrong within a day. **The bot owns the deploy.** Do not build
from the local DB and push; see CLAUDE.md STATE.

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

## NEXT SESSION — read CLAUDE.md's OPEN list, not this file

**The todo list is `CLAUDE.md` -> OPEN, IN PRIORITY ORDER. There is no second
list.** This section used to restate it and drifted out of step within a day:
on 2026-09-01 the same metric read **26** here, **62** in CLAUDE.md and **18**
in the run log. A list that disagrees with itself is worse than no list, so the
detail that used to sit here has been folded into the CLAUDE.md items and the
duplicate removed.

**What this file is for:** the reasoning and history behind those items — the
ORGANIC TRAFFIC phases below, the category and platform argument, and the dated
handoffs above. Read it when you need *why*; read CLAUDE.md when you need *what
next*.

**Verifying the 08-30/08-31 commits, which used to be item 1 here, is DONE.**
All six ran in CI on the 2026-08-31 run (`33421937977`, success, 45m33s) and
every check passed. The results are recorded in CLAUDE.md STATE.

## ORGANIC TRAFFIC — the plan (written 2026-08-25)

Session goal was traffic. This is the whole roadmap, phase 0 to 7, with the
inventory counts checked against the DB rather than guessed. **Phases 1 and 2
were largely built the same day** — marked DONE below. Everything unmarked is
open.

### Ground truth as at 2026-08-25 — **counts are STALE, see CLAUDE.md STATE**
(written when local held 821 published and the bot 836; it is 889 as at
2026-08-29. The inventory shapes below still hold; the numbers do not.)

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

### Phases 0-2 — **ALL DONE, condensed 2026-08-29**

Kept as one block because they are finished; the full write-ups were removed to
stop this file sprawling. Nothing below needs redoing.

- **Phase 0 — Measurement. DONE 2026-08-25 (Wellington).** Search Console and
  Cloudflare Web Analytics are live and verified. **Trust the dashboard over a
  fetch:** Cloudflare only injects its beacon when the request carries a real
  `Accept: text/html,...` header, so `curl -A "Mozilla/..."` alone returns a
  page with no beacon — which reads exactly like analytics being switched off.
  That misread was reported to Wellington as fact, twice, while his dashboard
  was showing live data.
- **Phase 1 — JobPosting structured data. DONE 2026-08-25** (`3f6cecf`,
  `5e92543`). Every job page carries valid JSON-LD.
- **Phase 2 — `page()` head. DONE 2026-08-25** (`3f6cecf`, site repo
  `4ef68d7a`). Canonicals, OG and meta descriptions sitewide. **`page()`
  escapes the `<title>` and meta description itself** — passing an already
  `esc()`d string double-escapes it, and an HTML entity inside a title comes
  out as literal text. Use a real em dash; files are written UTF-8.

### Phase 3 — Sitemap. **DONE — verified live 2026-08-30.**

Per-URL `lastmod` from real data (`last_seen_at`, not the build clock), 1,145
URLs, `/contact/` dropped. `/faq/` is still listed and still a stub — 6.6.
The text below is the original brief, kept for the reasoning.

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

### Phase 4 — Schema beyond JobPosting. **4.1-4.5 DONE — verified live 2026-08-30.**

Counted against the deployed pages, not merely present: `FAQPage` 36/36 floored
platform pages, `Organization`+`WebSite` on the homepage, `BreadcrumbList`
114/114 company and 60/60 job pages, `ItemList` on category pages.
`validThrough` also ships on 59/60 sampled job pages.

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

### Phase 5 — Internal linking. **5.1, 5.2, 5.5 DONE; 5.3 partial; 5.6, 5.7 open.**

Verified live 2026-08-30: homepage links all 7 `/categories/{slug}/` pages;
job->guides on 60/60 sampled pages (now TWO guides each, since guide 3 is
`topic="general"`); footer carries all four policy links. 5.3 chips render on
28 company pages. 5.6 visible breadcrumbs and 5.7 "similar roles" (16/60) are
still open.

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
| 6.8 | Write the next guide(s) | ~a session each | **Guide 3 SHIPPED** in `3032487` and is live at `/guides/how-to-spot-a-remote-work-scam-south-africa/` (200, verified 2026-09-01). It is in `POSTS` in `guides_content.py`; board figures resolve through `compute_guide_tokens()`. The draft it came from, `drafts/guide-3-spotting-remote-work-scams.md`, was **deleted on 2026-09-01** — it still carried the claim "No legitimate platform on this site charges applicants anything", which our own Upwork record contradicts ("buy 'Connects' credits, and bid"). That was caught and rewritten before shipping, so the draft was the FALSE version sitting under a note telling the next session to wire it. **Next up is guide 4** — topics ranked in 6.7; check any new prose against the DB first. |
| 0.2 | Bing Webmaster Tools | ~15 min, Wellington | The only part of Phase 0 still open; GSC and Cloudflare Analytics are live. |
| 7.2 | Facebook groups | ongoing, Wellington | Where the content actually gets read |

**Done and removed from this table 2026-08-29** (item 0 GSC/CF Analytics, P
`.agents/product-marketing.md`, 3 per-URL `lastmod` + redirect chains, 5.2 job
pages -> guides, 6.7 guide token-substitution, 6.1-6.3 programmatic category
slices, 4 FAQPage/Organization/BreadcrumbList, 5.1 + 5.3-5.5 internal linking,
7.1 WhatsApp share). The traps each one produced are in CLAUDE.md's HARD-WON
DETAILS — two page builders for one URL shape, `style.css` living in the SITE
repo, and `page()` escaping its own title.

### The 2026-08-26/27 batch (hermes, then a review pass)

Was on branches `hermes/batch-2026-08-26` (pipeline) and
`hermes/css-batch-2026-08-26` (site). **MERGED and live as of 2026-08-28** —
`git branch --no-merged main` is empty. The "not merged, see the note at the
end of this section" warning that stood here is obsolete; kept below only as
the record of what the batch contained.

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

Was pushed to `claude/resume-from-repo-r4kduo` on both repos and left unmerged,
because that session ran without laptop access and could not do the usual "let
the bot build and push" verification against a live-scraped DB. **That branch
no longer exists on either remote and `main` is the only head — treat this work
as landed** (checked 2026-08-29: `git ls-remote --heads origin` returns `main`
alone). See the commit messages for exactly what was verified locally
(restored `jobs.db` from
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
- **Whether CF Web Analytics reports every distinct `/go/` path** or truncates.
- **Actual search volume** for any Phase 6 template. Inventory counts are from
  the DB; the intent judgements are reasoning, not keyword data.
- **Every number in this section is a stale 2026-08-25 snapshot** (821 local /
  836 bot; it is 889 as at 2026-08-29). Directionally identical, but **any
  figure that ships into page copy must be computed at build time, never
  transcribed from this document.**

---

## Small open items

Reconciled 2026-09-01 against the bot's snapshot and CI run `33421937977`.
**Where a figure here disagrees with CLAUDE.md, CLAUDE.md wins** — it is the
one reconciled against a real run.

- **The rasterised icons have opaque white corners.** `favicon.ico`,
  `apple-touch-icon.png`, `assets/icon-192.png` and `icon-512.png` all carry
  `(255,255,255,255)` at their corners, because `make_brand_assets.py`
  screenshots without `omit_background=True` and Playwright's default page
  background is white. `icon.svg` is fine (written from source, never
  rasterised) and is masking the problem in browser tabs — but **the ICO is
  what Google results, bookmarks, history and Windows shortcuts use.** Fix
  needs care: apple-touch-icon must stay OPAQUE (iOS masks it; transparent
  renders black on some versions) and should be full-bleed brand purple, and
  the OG card must keep its background because JPEG has no alpha. Offered to
  Wellington 2026-08-27, not yet done.
- **`/contact/` is now linked from the footer** (item 5.5), which removes the
  stated reason it was dropped from the sitemap on 08-25 (zero in-links).
  Re-adding it is a live judgement call — deliberately not taken.
- **18** published jobs have `category` NULL, against a target under 10 — down
  from 62, not the 26 recorded here since 08-29. `classify_categories` now
  spends a budget (85 calls of 560 on the 08-31 run) instead of exhausting it.
- `update_pipeline.py` pushes `site-output/` nightly but never commits the code
  repo, so `data/curated.sql` regenerates each run (step 4b) and sits
  uncommitted. All commits so far have been manual. Wellington has not decided
  whether an unattended job should push to his repo.
- Assist World's 96 published jobs have no pay figures at all; none of their
  postings state one. (96 confirmed 2026-09-01.)
- 92 orphan jobs (company_id pointing at deleted companies). Pre-existing, none
  published, unchanged.

**Closed since this list was last reconciled** — do not re-open: the DeepSeek
peak-window move (obsolete, all inference is free-tier Gemini); Task Scheduler
reliability (the `SAJobsUpdate` backup was deliberately disabled 08-26); the 90
`SU - ` Sourcing Unit listings (retired 08-26); Remote Raven's dead apply links
(the gate that could never retire them was fixed 08-29 and **is confirmed
working** — the 08-31 run unpublished 2 jobs dead two runs running, with 1 more
on a streak).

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

---

## STATE AND OPEN-ITEM DETAIL - moved here 2026-09-01

CLAUDE.md was 815 lines against Anthropic's ~200-line guidance, which warns
that a bloated file makes Claude ignore the rules inside it. The headline
numbers and the one-line open list stay there; the reasoning behind each moved
here. **CLAUDE.md is still the todo list** - this is its footnotes.

### State detail, verified 2026-09-01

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

### Open-item detail, in the same order as CLAUDE.md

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

### Pipeline detail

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

### File map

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

