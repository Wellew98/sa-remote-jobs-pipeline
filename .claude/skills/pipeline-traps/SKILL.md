---
name: pipeline-traps
description: The 60 hard-won traps behind saremotejobs.co.za - scraper quirks, job identity and the nightly unpublish loop, the LLM normalise budget, link checking, the two page builders, the two-repo deploy and its immutable CSS cache, CI mechanics, evidence rules, and how measurements lie. Load before touching any scripts/*.py, build_site.py, the nightly pipeline, site-output/, or before reporting what is live. Each entry is a bug that already shipped once.
---

# Pipeline traps — do not rediscover these

Every entry below cost a real run, a wrong report to Wellington, or a day.
They are grouped by where they bite. **The tell is bolded** — that is the
thing to check.

---

## 1. Scrapers and source quirks

- **Workable search paginates by `pageToken` only.** `page`/`offset`/`per_page`
  are silently ignored and it caps at 20 rows while looking like it works.
- **Lever's `descriptionPlain` is empty on a large minority of postings** while
  `description` (HTML) holds the full text. Read both; `html_to_text()` in
  `scrape_lever_company.py` is the shared helper.
- **Lever's `allLocations` matters, not just `location`.** 40 Assist World roles
  have primary location "Philippines" while listing South Africa as eligible.
  Showing only the primary made them look excluded.
- **Lever runs regional instances with no cross-region fallback.** Lionbridge is
  EU-hosted (`jobs.eu.lever.co/lionbridge/...`); every guess at `api.lever.co`
  404s. `scrape_lever_company.py` takes `--base-url` for this.
- **Somewhere's tRPC endpoint moved (2026-11-07), and a dead source is
  INVISIBLE in `runs.md`.** `jobs.getJobs` 404s; the rebuilt iframe app serves
  `job.list`, which pages **10** at a time (not 100) and carries no
  description - the full text is a second call, `job.description` with `{id}`.
  Rebuilding the adapter from the new payload reproduced the stored
  `content_hash` on 40/40 still-listed rows, so the fix re-normalises nothing.
  `isSourcingUnit` is a list filter now, which is how live talent-pool rows are
  retired by the flag (never by title). **The tell is a source MISSING from the
  `runs.md` table, not a failed row in it** - 7 nights read as if Somewhere had
  never existed while `gh run view <id> --log | grep "failed this run"` said
  otherwise. It cost 617 frozen jobs, which would have expired 21 days after
  their last `last_seen_at` (2026-11-06 -> 2026-11-27).
- **Somewhere's jobs are not on somewhere.com.** That page is a Webflow shell
  iframing a Next.js app. Data lives at
  `salarycalculator.somewheretypingtest.com/api/trpc/job.list?input={"json":{"query":"","industries":[],"isSourcingUnit":null,"countries":[],"otherCountry":null,"cursor":N}}`
  — undocumented, unauthenticated, can vanish. **A 400 rather than 404 from a
  tRPC endpoint means the procedure exists and the input is wrong** — the Zod
  error names the missing fields.
- **RAY AI's Teamtailor board sets `applicantLocationRequirements: Argentina` on
  all 20 postings**, including South African ones. Default junk. Use
  `jobLocation.addressCountry`.
- **Cherry Assistant's body text names a client timezone** ("Americas") on jobs
  whose structured "Eligible locations" says South Africa. **Trust only the
  structured field.**
- **Greenhouse descriptions are double-encoded.** `build_site.py` unescapes and
  strips tags twice.
- **A Workable company's ACCOUNT SLUG is not recoverable from anything we
  store.** Four routes checked, all failed: the `/view/<code>/` page carries a
  display name only; the search payload has `company.id`/`title`/`website` but
  no subdomain; `apply.workable.com/j/<code>` redirects to `/oops`; the rendered
  page has no `apply.workable.com/<account>` link. That is why search-only
  companies are refreshed by querying the search index per company.
- **A platform's public ATS board is usually its own staff hiring.** AfterQuery,
  Braintrust and Turing run boards full of "Chief of Staff" — San Francisco
  jobs, not contributor work. Vetto's is the opposite: every posting an expert
  gig. **Never present a board count as work the reader can take without reading
  the titles.** And a 200 is not identity: a Greenhouse board named `ethos`
  returning 0 jobs proves nothing about which Ethos it is.
- **The expert site is often a different site.** `afterquery.com` is corporate;
  the work is at `experts.afterquery.com`, a client-rendered app returning only
  a `<title>` to curl. When a fetch comes back empty, drive it with Playwright
  (`C:/Users/DELL/AppData/Local/Python/bin/python.exe`) and read
  `document.body.innerText`.

## 2. Job identity — the class of bug that unpublishes everything

- **Derive an identity ONCE. Two expressions for the same id is a whole class of
  bug.** `scrape_teamtailor_company.py` stored `source_uid` via
  `identifier_value(ld, url)` but built its live set with its own
  `str(ld.get("identifier"))`, stringifying the schema.org PropertyValue DICT.
  The 08-27 fix corrected one and not the other, so overlap between `live` and
  `jobs.source_uid` was **exactly zero**: `mark_seen()` stamped nothing and
  `guard_unpublish()` retired every published job nightly, while the same run
  printed "Skipped (unchanged): 5". **The tell in `runs.md` is `unchanged > 0`
  AND `unpublished >= unchanged`** — a source that saw its postings then called
  them gone.
- **Two Workable scrapers, two identities for the same posting.**
  `workable_search` stores the job UUID; `scrape_workable_company.py` stores the
  shortcode. `normalise_jobs.py` identifies by `(source, source_uid)`, so moving
  a company between them DUPLICATES rather than migrates, and the slug-collision
  retry lengthens the uid instead of failing — every job silently re-URLs
  itself. **Re-point identity with a migration**; the UPDATE branch never
  touches `slug`, so a re-pointed row keeps its live URL.
- **Gate DISCOVERY only — a row we already publish must always refresh.** The
  first Greenhouse gate dropped 5CA's one published job out of `live_ids` and
  `guard_unpublish()` retired it on the spot: the RAY AI shape, recreated by
  hand within an hour of diagnosing it. A published `source_uid` is now always
  in scope whatever the gate says. Skipping a refresh also stops `mark_seen()`
  stamping the row, so `expire_jobs.py` ages out a listing just proved live.
  **Test a gate with the affected jobs PUBLISHED, or the regression cannot
  appear.**
- **A discovery gate is not an eligibility decision, and it is the main lever on
  cost.** Rule 1 binds who may set `sa_eligibility`; it does not require an LLM
  call on every posting in existence. `worth_storing()` (Workable) and
  `location_verdict()` (Greenhouse) decide only what is worth a call; the
  normaliser still needs a verbatim quote before anything publishes. Measured:
  INFUSE 373 -> 6 stored a night; `"work from anywhere"` keeps 0 of 20 while
  `"south africa"` keeps 20 of 20.
- **A per-company query returns a company's ENTIRE listing, not its SA slice.**
  Unfiltered that measured ~2,255 new rows and ~1,280 needing normalisation
  against `NORMALISE_LIMIT=250` — the 08-22->08-24 deadlock, re-created.

## 3. The normalise backlog and the LLM budget

- **The backlog is INVISIBLE in the snapshot, and reading it there gives a
  confident zero.** `dump_db.py` dumps only settled rows
  (`normalised_hash = content_hash`), so
  `SELECT count(*) ... WHERE normalised_hash != content_hash` against a restored
  `curated.sql` **always returns 0**, whatever the real backlog is. Reported as
  "backlog zero, no deadlock" on 08-30 while the true figure was 1,811.
  **A measurement that CANNOT return a non-zero answer is not evidence of
  zero.** The number lives only in the run log.
- **The 1,166 'backlog' rows were never drainable.** The §0a prefilter dropped
  rows without stamping anything, so they matched the pending query for ever:
  the 1,811 was ~645 real rows plus 1,166 that could never settle. The prefilter
  now parks its decision (`normalise_attempts = -1`, no call spent) and
  `dump_db.py` reports three numbers. **Only `raw_jobs to normalise` can reach
  zero; that is the one to watch.**
- **A rejected row was retried for ever, and it jumped the queue.**
  `normalised_hash` is stamped only on success, the reject path wrote nothing,
  and the pending SELECT had no `ORDER BY` — SQLite answered from the
  `UNIQUE(source, source_uid)` index and `raw_rows[:250]` handed the model the
  SAME failing rows nightly. `normalise_attempts` / `normalise_attempt_hash` /
  `normalise_last_error` now record it; three deterministic failures against one
  content_hash parks a row. **Quota and network errors never count**
  (`is_transient_error`) — free Gemini is metered per model per day, so counting
  them would park hundreds of good rows after one bad night. An edited posting
  changes its hash and unparks itself; `--retry-parked` and `--raw-ids` bypass
  parking, and any deliberate requeue must clear those columns.
- **Never write to the main connection inside the `as_completed` loop.** It
  holds a write transaction open while worker threads write their own
  companies — SQLite answers `database is locked` and the source's pass dies.
  Batch failures after the pool drains. A stubbed local harness caught this on
  the first run; nothing about it is visible by reading the code.
  **STILL PARTLY OPEN:** the *success* path also writes to the DB from the main
  thread while workers write from theirs, with only a commit every 20 rows
  between them. Same contention, surviving today because network latency spaces
  the writes out. Worth closing properly.
- **Never persist Somewhere's `isSourcingUnit` by adding it to the adapter.**
  The adapter dict is what `content_hash` covers, so a new key marks all ~1,735
  Somewhere rows changed and triggers a ~2.8-hour re-normalise that exhausts the
  free tier — the deadlock, re-created on purpose. The 90 Sourcing Unit rows
  were retired by matching the live flag on `source_uid`, **never on the `SU - `
  title** (`BDR - ` and `CFO - ` are real titles in that column).
- **`llm_provider` fails over, it does not load-balance** — `call()` walks
  `PROVIDERS` in order and only advances after a failure, so the run lives on
  one model's 500 RPD while ~14,900 free requests/day sit idle. Each provider
  has its own `HostPacer` and Google meters per model, so concurrent dispatch is
  a legitimate ~3x. **Tokens have never been the constraint** — the constraint
  is wall-clock at ~9.4 jobs/minute. **Do not add a token aggregator.**

## 4. Link checking

- **A throttled link check is not a verdict, and that made dead jobs immortal.**
  `check_links()` correctly treats 429 as unreachable and KEEPS the job
  published; `persist_link_verdicts()` correctly writes nothing. Together, a job
  Workable *always* throttled never got a verdict, never earned a dead strike,
  and never retired. Cause was checking ALL ~890 links nightly, tripping the
  limit early and blinding the rest of the run. **The lever is VOLUME, not
  spacing** — 12s spacing still drew 429s once tripped.
  `select_links_to_check()` now spends a per-host budget backlog-first
  (dead-streak, then never-verified, then oldest). A skipped job always has an
  ALIVE last verdict, because anything whose last verdict was dead carries a
  streak and is always re-checked. Retirement needs `DEAD_STREAK_TO_UNPUBLISH`
  consecutive dead verdicts, so **a single manual check is never grounds to
  unpublish by hand** — that bypasses the safeguard.
- **One angry host can hold the whole build hostage.** Workable is paced at one
  request at a time and `THROTTLE_RETRIES` waits ~20s per attempt, so a punished
  IP costs ~80s for a SINGLE link. `LINK_CHECK_BUDGET_SECONDS` caps the sweep;
  anything unreached returns `SKIPPED`, which like a 429 is **not a verdict**.
  **Checking fewer links than planned is fine; not finishing the run is not.**
- **A site-wide safety floor must not live inside a function that stopped seeing
  the whole site.** `check_links()` ended with "fewer than 40 survive -> abort",
  right while it saw every published job. Once budgeted it saw ~40, so an
  ordinary run tripped the floor and raised `SystemExit(1)` — killing the build
  after the checker had obtained 15 real dead verdicts and before they could be
  written. Now `enforce_job_floor()`, applied at the call site. **When you
  narrow what a function sees, re-check every guard inside it.**
- **A network/DNS failure is not evidence a link is dead.** `check_links()`
  separates them and skips the gate if most checks cannot reach any server.
  This is what killed the 2026-08-19 run.
- **The snapshot's `link_status` is ALWAYS one run behind, so counting
  never-checked jobs against `curated.sql` over-reports it.** `dump_db.py` runs
  at `update_pipeline.py:490`; `build_site.py`'s link gate writes its verdicts
  back at `:512`, *after* the dump. On 09-02 a restore of `origin/main` gave
  109 published jobs with no link verdict while the same run's own HEALTH line
  said 62 - and 109 minus the 47 verdicts it wrote is exactly 62. Neither
  number is wrong; they are measured either side of one write. **Take this
  figure from the run log** (`gh run view <id> --log | grep "no link verdict"`),
  not from a query. Related: the health line keys on `link_status IS NULL`, and
  `link_checked_at` is a different column - check which one a claim was built
  from before comparing it to a previous figure.

- **A stored `link_status=200` is not proof a link is alive today.** TydeCo's
  "Sr. Accountant" carried a 200 and answered 410 when asked. That is why the
  recheck cycle exists, not just the never-verified backlog.
- **`jobs.workable.com/view/...` 404s on HEAD but serves GET.** The checker
  falls back; do not regress to HEAD-only.
- **The link gate filters at build time and writes nothing back.** A job with a
  dead apply link keeps `is_published=1` and just stops rendering, so **the DB
  count and the live page count legitimately differ.**
- **A gate can max out its own cap and still be the thing that's broken.**
  09-01: the 40-link `jobs.workable.com` cap was fully used, at the widened
  3.0s spacing, and 14 of 41 requests to the two Workable hosts still came
  back UNREACHABLE — while the whole sweep finished in 378 of its 480s budget.
  Two auto-generated "raise the budget" signals (the time ceiling, the
  per-host cap) both pointed at the wrong lever: neither was exhausted,
  Workable was throttling *inside* both of them. **Read the actual
  Alive/Dead/Unreachable ratio before trusting a truncation message** -
  raising a cap that's already tripping the limit just buys more 429s, not
  more verdicts. Tried: widened spacing 3.0s -> 5.0s, budget 480 -> 900s to
  give it room. **Confirmed working, run `33517113733` (09-01 14:03 UTC):**
  63 links checked, Alive 60 / Dead 1 / Unreachable 2 - unreachable down to
  ~3% from ~34%. `jobs.workable.com` used its full 40/40 host budget without
  re-tripping the throttle. The wider spacing was the fix. Read straight from
  the run log (`gh run view <id> --log | grep -i "alive\|unreachable"`) -
  `data/runs.md` does not carry this line, only the ingest table.

## 5. Discovery reporting

- **The five search phrases are the DISCOVERY ENGINE, and they were silently
  truncated.** Most companies with listings were found by
  `scrape_workable_search.py`, not by picking a board. But every query shared
  one flat `MAX_PAGES = 25` (a 500 ceiling) while the file's own measurement had
  `"south africa"` at totalSize 1095 — the best query cut to under half, with
  nothing in any log saying so. Budgets are now per query and each run reports
  **exhausted naturally vs TRUNCATED by budget**.
- **Nothing recorded which query found what, so the phrase list was never
  tunable.** `raw_jobs.discovered_by` now does, set on INSERT only. **It is a
  COLUMN and must stay one** — `content_hash` covers the payload alone, so a
  column marks no row changed while putting it in the payload would re-hash
  ~1,400 rows and re-create the deadlock. It is in `dump_db.py`'s
  `RAW_HASH_COLS`: **a column that file does not know about does not survive a
  cold start.**
- **A rate-limited discovery run used to look exactly like a quiet one.** A
  failed fetch returned zero rows and said nothing, so "no new companies today"
  and "the search never answered" were indistinguishable. The report now prints
  `FETCH FAILED - not a real zero`, and any failed query marks the run
  `degraded`, which makes `expire_jobs.py` skip the source — **a throttled pass
  must never be read as "these jobs closed".**
- **`autoAppliedFilters` in Workable's search response is always `{}` - checked
  live 09-01 across several queries, including one returning 1,174 results.**
  A working `location=` parameter DOES exist and does filter server-side, but
  it filters on the job's own stored location, not on who may apply - feeding
  it "South Africa" mostly returns on-site/hybrid SA-domestic roles (Rule 2
  rejects nearly all of them) and misses the entire foreign-based-but-open
  class of listing this scraper exists to find. **Neither is a shortcut past
  the five-phrase discovery engine.**
- **`worth_storing()` only ever reads a candidate's `title` and `department`,
  never its `description` - even though the scraper already fetches the full
  description for free.** That is very likely the whole reason `south africa`
  performs (5,400+/mo worth of postings that mention the country tend to name
  it in the title, since a recruiter hiring specifically for SA writes
  "Customer Success Manager - South Africa") while `work from anywhere` /
  `remote worldwide` / `remote emea` return almost nothing (a company writing
  "open to candidates working from anywhere" says so in the description,
  never the title). Measured live against Workable's public API, no LLM cost:
  `work from anywhere`'s first page had 0 of 17 remote candidates pass today;
  **12 of 17 (70%) would pass if description text were checked too.**
  Extending the check is NOT free, though - `GLOBAL_TERMS` is broad
  ("worldwide", "anywhere", "emea") and a much bigger text surface plausibly
  means much higher false-positive volume, all of it costing a normalise call
  before Rule 1's verbatim-quote check throws each one away. That is the
  exact shape of the 2026-08-22->08-24 CI deadlock. **Needs a real volume
  measurement against a page budget before this ships** - not shipped as of
  09-01 on the strength of a 20-row sample.
- **The real measurement (09-01, full production page budgets, 1,472 deduped
  remote candidates, no LLM cost) split the diagnosis in two.** Checking
  description text against `SA_TERMS` recovers 289 real candidates, almost
  all from the `south africa` query itself (61% -> 99% pass rate) - genuine
  eligibility language like "must currently live in North America, Europe,
  or South Africa" that title/department never surfaces. Checking the same
  description text against `GLOBAL_TERMS` was measured too and rejected:
  sampled matches were close to 100% noise - a "LATAM Only" role matching
  "anywhere in Latin America", a US-only call-centre role matching "anywhere
  within the United States", "EMEA" naming a sales territory rather than who
  may apply, one match from a company literally named "Euronet Worldwide".
  **Shipped 09-01: `worth_storing()` now also checks `description` /
  `requirementsSection` / `benefitsSection` against `SA_TERMS` only.**
  `GLOBAL_TERMS` stays title+department-only, exactly as before - the data
  said extending it there was the 2026-08-22 deadlock shape, not a fix. **The
  other four phrases' near-zero yield is NOT fixed by this** - their results
  genuinely never mention South Africa anywhere, positive or negative, so
  there was no gate blind spot to recover there. Check the next run's
  `workable_search`/`workable_search_bycompany` stored counts in
  `data/runs.md` against the pre-change baseline (~140/night) before trusting
  this note.

## 6. Build and render — two builders, one URL shape

- **`companies.platform_category` is not a label — it is the switch** at
  `build_company_page()` that hands a company the full platform template, and it
  **guarantees the page is built at all**. Prolific found that: tier B, zero
  jobs, full floor, and the build silently wrote no page — the screenshot was a
  404 that looked like a short page. **Always open the page you just claimed to
  have made.** Directory listing is separate: `in_platform_category()` selects
  on `kind`.
- **`build_platform_page()` and `build_company_page()` are two builders for one
  URL shape**, chosen entirely by whether `platform_category` is set. A batch
  added `BreadcrumbList` and category chips to the floored builder only and
  shipped **17 of 73** pages with breadcrumbs and **2 of 18** with chips. Both
  times the build passed and the counts looked plausible. **Every page-level
  addition must land in both, and the count to check is coverage
  (`grep -rl X | wc -l` against the page count), never mere presence.** Put
  markup in a shared helper — `company_crumbs()` and `category_chip_links()` do
  this; add to those, not to a builder.
  **Company-page coverage confirmed closed 09-01**: a real coverage grep
  (`grep -rl "BreadcrumbList" site-output/companies/*/index.html | wc -l`)
  found 117/117, not the 4-of-~116 spot check a prior audit had flagged as
  unconfirmed. **But the same class of gap existed one level up**, on page
  types that were never wired to `breadcrumb_ld()` at all rather than
  wired-to-one-builder-only: the 8 top-level platform-category pages
  (`/ai-training/` etc., `build_platform_category_page()`) and the 4 guide
  pages (`build_guide_page()`) were 0/8 and 0/4. Fixed by adding one
  `breadcrumb_ld()` call to each builder (still not centralised into a shared
  helper — a future page-shape addition should build one rather than repeat
  this per-builder pattern again).
- **"Show nothing/zero honestly" is not one code path, it is at least five.** A
  zero-job company's card text is generated independently by `ent_card()`,
  `platform_card()`, `company_card()`, `company_card_featured()` **and**
  `build_company_page()`'s own pre-floor fallback. Fixing one does nothing for
  the other four. **Grep for the literal string before claiming a zero-state bug
  is closed.**
- **`roles_label()` is the single state machine for a card's roles text** —
  `sa_accepted` > `intake_open` > `kind`. It exists because six AI-training
  cards printed a raw "0 roles" under a heading claiming "8 live now", and
  Prolific, which does not accept South Africans, read as joinable with
  "Sign-up open". **Add new zero-state wording THERE.**
- **`page()` escapes the `<title>` and meta description itself.** Passing an
  already-`esc()`d string double-escapes it — titles rendered "Finance
  &amp;amp; Controller". For the same reason an HTML entity inside a title comes
  out as literal text: 60 platform pages read "&mdash;". **Use a real em dash;
  files are written UTF-8.**
- **Unicode in DATA can kill an ASCII-only script.** A coconut emoji (U+1F965)
  in one job title raised `UnicodeEncodeError` from the link gate's own progress
  print — AFTER 15 dead verdicts were obtained and BEFORE they could be written.
  The ASCII-only convention covers *our* literals; job titles are not ours.
  `build_site.py` calls `sys.stdout.reconfigure(errors="replace")` at import.
- **CSS column count is not card size.** `.cat-grid` at 3 columns read as
  "smaller" than `.ent-grid` at the same 3 columns, because the card had a
  heading and one line against a logo, badges, description and footer stat.
  **Measure rendered height; do not assume parity from matching CSS.**
- **A hard `[:150]` slice with no word-boundary check ships as a broken meta
  description, and it takes a live SERP-style read to notice.** Four call
  sites did this - job card teaser, job-page meta description (double-sliced:
  once at `meta_desc[:150]`, again after concatenating a title/company prefix
  in front of it), company/platform page description - and it shipped
  "...into full-time remote roles at US compan" and "...on their own jobs
  page; cl" live on Cherry Assistant's and Somewhere's own pages. Fixed with
  one `trunc_meta()` helper beside `esc()` (word-boundary cut, real "…") and
  every `[:150]` site pointed at it instead of re-implementing the cut
  locally. The job-page site was also doing two truncations where one was
  needed - truncate the final assembled string once, not each ingredient
  separately.
- **`jobs.last_seen_at` looks like a content-change timestamp and is not
  one** - and a fix that reads plausibly is not a fix until its OUTPUT is
  counted. `mark_seen()` stamps `last_seen_at` every night a source's scrape
  still finds the job listed, whether or not anything about the row changed.
  The 2026-08-25 fix moved the sitemap's per-URL `lastmod` off the build clock
  and onto it, left a comment calling it "the only honest 'last changed' date
  a job page has", and shipped: 1,078 of 1,115 published rows still carried
  yesterday, and 1,249 of 1,293 sitemap URLs still claimed to have changed
  last night. **The same bug, one column further along, live for a week.**
  Fixed 2026-09-02 with `jobs.content_changed_at`, written by
  `normalise_jobs.py` only when the normalised values actually differ
  (`content_stamp_for()` against `CONTENT_COLS`) - **not merely because a row
  was re-processed**, since `fix_ray_ai_source_uid.py` clears
  `normalised_hash` on purpose and payload jitter can move `content_hash`
  without changing anything a reader sees. `expire_jobs.py` and the link gate
  stamp it too, with `retired_at`, so a job LEAVING a page counts as that page
  changing - the rendered set cannot show a removal, because the removed row
  is not in it. **`retired_reason` stays NULL on those automatic paths**: it
  records a human decision and drives `build_redirects()`'s 301 logic.
  No `dump_db.py` change was needed - `jobs` is in `CURATED` and dumped from
  `PRAGMA table_info`, so a new column carries across a cold start on its own;
  `RAW_HASH_COLS` is a hand-list for `raw_jobs` only. **The check that would
  have caught the 08-25 failure: count the lastmod distribution of the built
  sitemap, and rebuild twice with no data change and diff.** Both now pass on
  a restore of the bot's snapshot (187 distinct dates / 1,293 URLs; identical
  on rebuild). Note the scale, though: GSC validates 6 JobPosting items
  against 1,105 pages emitting them, so this was correctness, not traffic.
- **A manual edit to `companies` must be verified against the LIVE snapshot,
  never the local `jobs.db`.** Adding one company row (Lemon.io, 09-01) the
  naive way - edit local `jobs.db`, run `dump_db.py` - would have dumped
  whatever stale state the local db happened to be in over the top of
  `curated.sql`, silently reverting every row the nightly bot has added since
  that local db was last synced. The safe sequence: rebuild a fresh db from
  `origin/main`'s current `curated.sql`/`schema.sql` (the same restore path
  the bot's own cold start uses), apply the edit there, dump, and diff the
  result against `origin/main` before committing - a one-row edit should
  produce a one-line diff. If it doesn't, something regressed and the dump is
  not safe to commit.

- **THREE columns in a row have looked like "when did this change" and been
  "when did a script last run".** `jobs.last_seen_at` (08-25), then
  `jobs.content_changed_at` fixed that (09-02) - and the same afternoon, item 8
  found `companies.verified_at` AND `companies.updated_at` doing it too, both
  rewritten by `backfill_platforms.py` on every nightly pass. 50 of 1,293
  sitemap URLs were back on the build date: the 37 platform pages, plus the 13
  hub pages that aggregate them through `newest()`. **The item-1 fix's own
  verification could not see it**, because the scratch tree restored a snapshot
  and never RAN `backfill_platforms.py` - the offending writer was absent from
  the test. **Before trusting a date column, find its writer and check whether
  it runs unconditionally; then run it, rebuild, and diff.** The passing test is
  now: re-run `backfill_platforms.py`, rebuild, sitemap byte-identical.
  `verified_at` is a hand-written `researched=` date per PLATFORMS entry with a
  `validate()` gate (it is PUBLISHED on the page, so it is a claim, not
  bookkeeping); `company_own_lastmod()` takes it by **precedence, not max()** -
  `max()` would let the clock straight back in, and `updated_at` is still the
  honest date for the 354 zero-job companies backfill never touches.

- **A researched date must not move when the edit was a deletion.** Somewhere's
  git-derived date came out 2026-09-02 because the H-2 edit REMOVED a sentence
  from `sa_quote`. Nothing was re-checked against the source, so the honest date
  is the previous one (08-24). **Deriving "when did we last verify this" from
  "when did this field last change" over-reports every editorial pass** - and
  over-reporting freshness is the exact direction the whole `lastmod` family of
  bugs errs in.

- **geo.md's proposed wording "[Platform]'s own site" would have been false on
  10 of 37 pages.** 15 evidence URLs are third-party: Appen cites crowdgen.com,
  Toloka cites mindrift.ai, TELUS cites a South African jobs aggregator. Shipped
  as "Checked against these sources on [date]", which is true of all 37 and
  points at the list directly under it. **Check an audit's suggested copy
  against the data before shipping it verbatim** - the finding can be right and
  its wording still wrong.

- **The stylesheet is NOT in the pipeline repo, so grepping `scripts/` for a
  CSS class proves nothing.** `site-output/assets/style.css` is hand-maintained
  in the SITE repo. On 09-02 a grep of `build_site.py` for `.bottom-line`
  returned 0 and was reported to Wellington as "the markup has no CSS" - the
  rule was there the whole time, written and uncommitted one directory down in
  the other repo. **Markup and its CSS live in two repos; check both before
  calling a feature half-built**, and `git status` in `site-output/` as well as
  the root (it is routinely behind origin AND dirty with stale build output -
  1,311 files on 09-02, which is also why a CSS commit should be built against
  `origin/master`, not that checkout: `git hash-object` + `git read-tree` +
  `git commit-tree` needs no clean worktree, and a real `git worktree add`
  fails here anyway on Windows MAX_PATH with job slugs this long).

- **A plain-language lead above an already-plain sentence is padding.** The
  content audit's M-1 asks for a one-line answer above each dense floor block;
  written for all 69 pay/money blocks, 27 of them sat above text like "PayPal,
  Payoneer or Bank Transfer; paid monthly on a 2nd-15th cycle" and just said it
  again. **The test is the length and density of the paragraph BELOW, not the
  presence of a block** - the same reason `build_site.py` only gives the entry
  block a lead when a real `intake_note` exists. Cut on a 160-character
  threshold, recorded in `backfill_platforms.py` beside the SQL.

- **`fetch_logos.py` silently skips any tier-B company with zero jobs**, so a
  newly added platform page renders initials for ever unless you run it once
  with `--only <slug>`. Bit the 7 newest zero-job platforms (Prolific,
  Respondent, Testbirds, Way With Words, Arc.dev, Superprof, Upwork).

## 7. Deploy — two repos on different clocks

- **`site-output/` is its own git repo**, deployed by Cloudflare Pages on push
  to `master`. The pipeline repo only reaches the site when the bot rebuilds.
- **`site-output/assets/style.css` is hand-maintained AND lives in the site
  repo.** Edit it directly; it is not regenerated. Pushing only the pipeline
  repo ships markup with no CSS behind it.
- **Pushing `style.css` alone can never be visible, however correct it is.**
  Every page requests `/assets/style.css?v={BUILD_TS}` and `_headers` caches it
  `immutable` — safe precisely because a rebuild mints a new URL. A CSS-only
  push leaves every page pointing at the old immutable URL: correct at origin,
  unstyled in the browser. Confirmed 08-30. Either purge the zone (Cloudflare
  dashboard -> **the DOMAIN, not the Pages project** -> Caching -> Purge
  Everything) or wait for the next build. **A `curl` of the bare asset path
  proves nothing; fetch the exact `?v=` URL the page requests.**
- **Cloudflare `_redirects` defaults an unqualified rule to 302, not 301.** The
  status must be explicit or a permanent move tells Google the old URL is still
  canonical. Every rule the site served was a 302 until 2026-08-21.
- **A retired job page can answer 200 for a week, and that is not a build
  failure.** Pages caches assets per data centre with a one-week TTL, and a
  deploy does not evict what it no longer contains. Measured 2026-11-14: 4 of
  152 pages retired the previous night still returned 200, with `Age:` from 19h
  to 4.6 days, while the same path on `sa-remote-jobs.pages.dev` was a clean
  404 `no-store`. **The tell is the header trio `Cache-Control: public,
  s-maxage=604800` + `Age:` + `X-Robots-Tag: noindex`, and the way to tell a
  ghost from a real leak is to fetch the path on the `pages.dev` origin** —
  404 there means the pipeline did its job and only the CDN copy is left.
  `noindex` is the header Cloudflare adds when an asset is served over a
  preview URL, and that is the signature all four copies carried — so these
  were live pages fetched through a preview URL before they were retired.
  `cf-cache-status` is `DYNAMIC`, so purging the zone does nothing here; the
  Pages asset cache is not the zone cache. `_headers` now pins `/jobs/*` to
  `s-maxage=60`, which bounds future ghosts to a minute but cannot evict
  existing ones — only their TTL can, so do not "fix" it by deleting and
  recreating files.
- **Python's `http.server` ignores `_redirects`.** Redirect behaviour is only
  testable against the deployed site — verify after a push, never before.
- **saremotejobs.co.za 403s the default Python urllib user-agent.** Use curl or
  set a browser UA.
- **A browser UA is not enough to see edge-injected markup.** Cloudflare injects
  the Web Analytics beacon only when the request carries a real
  `Accept: text/html,...` header. `curl -A "Mozilla/..."` alone gets a page with
  NO beacon, which reads exactly like analytics being off. Misread twice on
  08-25 and reported to Wellington as fact while his dashboard showed live data.
  **Send `Accept`, and trust the dashboard over a fetch.**

- **"Changed pages" is not a thing git can tell you here, because every page
  changes every night.** Each page carries site-wide counters in its nav and
  footer, so a rebuild rewrites the whole site: the 09-12/13/14 nightly commits
  modified 1,439 / 1,460 / 1,455 files and ADDED 46 / 0 / 14.
  `ping_indexnow.py` therefore reads `git diff --name-status` and takes only
  `A` and `R`, never `M` — submitting the modified set would push ~1,450 URLs
  to IndexNow nightly and call it new content. **If you ever want a real
  "what changed" set, it is `jobs.content_changed_at`, not the git diff.**
- **A 202 from IndexNow does not mean the submission was accepted.** Measured
  2026-09-15 by posting a URL *before* the key file existed: the endpoint
  answered `202 accepted, key validation pending`, not the documented 403. Key
  validation happens later, at crawl time, and a submission whose key file was
  missing is discarded silently — successful in our log, dead at their end.
  That is why `ping_indexnow.py` polls `/<key>.txt` until it serves the key
  before it posts, and why the key file is written by `build_site.py` every
  build rather than committed once by hand. **IndexNow reaches Bing, Yandex,
  Seznam and Naver. It does NOT reach Google** — nothing in that file moves
  anything in the search engine that matters most here.

## 8. CI and pipeline mechanics

- **`actions/cache` only saves on a job that FINISHES.** A cancelled run saves
  nothing, so a timeout is self-perpetuating: cold cache -> full re-normalise ->
  too slow -> cancelled -> cold cache. That loop ate every run from 08-22 to
  08-24 and could never converge.
- **A `raw_jobs` row may be dumped with an empty payload ONLY when
  `normalised_hash = content_hash`.** A row still pending gets its payload READ,
  and `json.loads('')` raised out of a worker thread and killed a whole source's
  pass. Dump settled rows; leave pending ones for the scraper to refill.
- **`ingest_runs` is not dumped, so a cold start silently disables a guard.**
  `dump_db.py`'s `CURATED` list omits it, and `pipeline_guard`'s
  `recent_median_fetch()` reads that table for check 2 of `guard_unpublish()`
  ("fetch far below this source's median -> refuse to unpublish"). Written
  `if med and ...`, so an empty table skips it entirely. **After any cache miss
  the guard that should catch a 100%-unpublish event is off.**
- **An import inside the module docstring is not an import.**
  `import pipeline_guard as G` sat mid-sentence in a docstring for three days;
  every run fetched cleanly then died at `G.mark_seen()` with `NameError`.
  `run_source()` records a failure and continues, so the pipeline reported
  healthy while ALX Africa stopped being ingested. **A source that fails every
  run is invisible unless you read `data/runs.md` or `ingest_runs`.**
- **Streaming subprocess output takes both halves.** `Popen` + reading the pipe
  is useless while the child block-buffers, which CPython does whenever stdout
  is not a terminal. `run()` streams AND passes `PYTHONUNBUFFERED=1`. Without
  both, a 70-minute stage is silent and a grinding pipeline looks identical to a
  hung one.
- **`scripts/dump_db.py` is the only versioned copy of the curated data**
  (`data/jobs.db` is gitignored binary). It runs as step 4b. It once sat at the
  repo root and silently stopped working when scripts moved into `scripts/`
  without re-pointing its path. `--restore` refuses to overwrite an existing DB.
- **Read the pipeline's behaviour by RUNNING it, not by reading it.** The 08-25
  audit read clean; one real run found a dead scraper, a self-perpetuating CI
  timeout, and a guard correctly refusing a zero fetch. None of it was visible
  statically.

- **Pushing to the pipeline repo DURING a run makes the run fail at the very
  last step, after the site has already deployed.** The workflow checks `main`
  out at the start and pushes `data/curated.sql` + `data/runs.md` back at the
  end. On 2026-09-01 a human pushed five commits during a 53-minute run and the
  final push was rejected `! [rejected] main -> main (fetch first)`. **The
  deceptive part: the SITE was live and correct** — `site-output/` is a
  different repo with no conflict — so `gh run list` said `failure` while every
  deployed page was exactly right, and the only real loss was that day's
  snapshot. Do not roll anything back on the strength of that red mark; read
  which STEP failed. The step now does `git pull --rebase origin main` first,
  and the bot only touches `data/*` so it cannot conflict with code or docs.
  **Still, prefer not to push while a run is in flight** — `gh run list
  --workflow daily` before you push costs nothing.
  **And two RUNS must not overlap either - the `--rebase` does not save that
  case.** 09-02: a dispatched run (14:23-15:19) was still going when the cron
  fired at 14:58; the cron had checked out `main` before the first run pushed
  its snapshot, so at 15:53 its rebase hit `CONFLICT (content) in
  data/curated.sql` and `data/runs.md` and the run went red. Both files are
  fully regenerated every run (9,507 insertions / 7,619 deletions), so there is
  nothing for a rebase to merge. Same deceptive shape as the human case - the
  SITE deployed correctly at 15:53:30, and the only loss was that run's
  snapshot. **You cannot dodge this by timing the cron:** it is declared
  `0 11 * * *` but GitHub queues scheduled workflows for hours - real starts
  29 Aug - 2 Sep were 15:29, 15:09, 17:52, 15:23, 14:58 UTC, a 3-hour spread.
  `gh run list --workflow daily` for an in-flight run is the only reliable
  check, and a full run is 45-60 min.

## 9. Evidence and editorial — where Rules 1, 2 and 6 actually get broken

- **Identical evidence repeated across rows is the tell that it was
  synthesised, not quoted.** 16 Mercor rows shared one `sa_evidence` string no
  posting contains; 35 of 39 retired platform listings cited `Remote (Global)`,
  a label our own importer wrote. Both had been live on the site.
- **A platform may be named as accepting South Africans only if
  `companies.sa_quote` holds a verbatim published statement.** Hand-written
  prose bypasses every Rule 1/2 gate the pipeline enforces — that is how two
  live guides claimed seven platforms with no evidence in the DB, and invented
  micro1's "$50-$200 per hour" from nothing. **Check any NEW prose against the
  DB.**
- **Check a guide's claims against the DB including the ones that sound like
  boilerplate.** Guide 3 asserted "no legitimate platform on this site charges
  applicants anything" — contradicted by our own Upwork record ("buy 'Connects'
  credits, and bid"), sitting directly under the red flag "You pay to get the
  job". The honest version (a fee to START is the flag; a cut of what you
  already earned is ordinary) is a better paragraph than the false one.
- **The site's own footer made a promise the pipeline could not keep.** "Every
  apply link checked before publishing" shipped on ~1,145 pages while 191 of 998
  published jobs had never been checked once. **Grep the templates, not just the
  guides**, when auditing what the site claims.

## 10. Verification discipline — how a report goes wrong

- **A stale local checkout manufactures false diagnoses.** On 2026-09-01
  `site-output/` sat on a dead branch **10 commits behind `origin/master`** with
  a `git status` showing ` M assets/style.css` that was **only CRLF vs LF**.
  Reading state there produced the 08-31 report that the CSS was not live, when
  production had served it for days. **Check branch and distance first:**
  `git rev-list --count HEAD..origin/<branch>`. Prove content with hashes, not
  `git status`: `git show origin/master:path | tr -d '\r' | sha1sum` against the
  same on the working file settles line-ending noise in one line.
- **Work that is finished, screenshotted and documented can still be invisible,
  because nobody ran `git commit`.** `8bf7be7` sat uncommitted from 08-31 to
  09-01. CI builds from `origin/main`, so uncommitted work is not "not deployed
  yet" — it is one `git checkout -- .` from gone. **End a session by reading
  `git status` in BOTH repos** and either committing or deliberately discarding
  every line it prints.
- **Count PER COMPANY, not per source, when asked how many jobs a company has.**
  VirtuHire's 100 published jobs arrive as 32 on `source='virtuhire'` and 68 on
  `workable_search`; Scalesource and Lionbridge split too. Counting by source on
  2026-09-01 made VirtuHire look like it had collapsed 93 -> 32 and nearly put a
  phantom regression into CLAUDE.md. Caught by reading the rendered page against
  the query.
