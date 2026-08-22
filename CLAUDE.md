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

Categories: Agencies & Talent (built), AI Training, Testing, Microtask, plus
five recommended more. Full list and the reasoning in `plan.md`.

**Model to copy:** paidproperly.co.za — platform-first nav, difficulty tags,
payment-rail tags, entry-level routing. **Not** hirezar.co.za, whose nav item
one is "All Jobs" — that is the firehose this site deliberately avoids.

**Ideal user:** an entry-level South African looking for their first remote job.

**Monetisation is out of scope** until there is real traffic. No email lists,
affiliate links, referral fees or subscriptions yet. Free is a sequencing
decision, not a permanent one.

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

## STATE (verified 2026-08-21 against the DB and the live site)

- **788 published in the DB, 777 live.** Not a discrepancy — the link gate
  filters at build time and does **not** write `link_status` back, so 11 jobs
  with dead apply links stayed `is_published=1` and were simply not rendered.
  They get re-checked next run. **Quote 777 for the site, 788 for the DB.**
- 168 companies (Remote Recruitment blocked), **60 have pages** — the rest are
  Tier-C with no live roles. 138 entry-level, 266 with real pay figures.
- Somewhere 427 · Assist World 94 · VirtuHire 83 · Micro1 26 · Cherry Assistant 21 · Remote Raven 14
- Integrity gates all clean: 0 non-remote, 0 unknown/excluded, 0 empty evidence published
- **Somewhere is 54% of inventory.** Accepted deliberately; the cure is more sources, not fewer jobs.
- **Live site is current.** Deployed 2026-08-21, `sa-remote-jobs@8270139c`.
- **Both repos have remotes and are clean.**
  `sa-remote-jobs` (public) is `site-output/` → Cloudflare.
  `sa-remote-jobs-pipeline` (**private**) is the code + `data/curated.sql`.
  Private because that dump is the whole curated database — the asset is the
  data, not the code.

---

## PIPELINE

```
scrape_* -> raw_jobs -> normalise_jobs.py (Gemini, free) -> jobs
  -> dedupe -> classify_categories -> fetch_logos -> dump_db (4b)
  -> expire_jobs (21-day age-out) -> runs.md
  -> build_site (link gate, writes link_status back) -> site-output/
  -> git push -> Cloudflare
```

`python scripts/update_pipeline.py [--skip-push]` runs the lot.
**`COMPANY_SCRAPERS` in that file is the single registry — add every new
scraper there or it goes stale after one run.** That exact mistake has now
been made twice.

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
- **`companies.platform_category` is not a label — it is the switch** at `build_company_page()` that hands a company the full platform template. Set it only when the content floor is genuinely present, or the page renders "Evidence pending verification" with no sign-up button. Directory listing is a separate question: `in_platform_category()` selects on `kind` so all 13 agencies list while only 3 have the floor.
- **The link gate filters at build time and writes nothing back.** A job with a dead apply link keeps `is_published=1` and just stops rendering, so the DB count and the live page count legitimately differ.
- **`scripts/dump_db.py` is the only versioned copy of the curated data** (`data/jobs.db` is gitignored binary). It runs as pipeline step 4b. It once sat at the repo root and silently stopped working when the cleanup moved scripts into `scripts/` without re-pointing its path — check it still runs after any reorganisation. `--restore` rebuilds the DB from the two text files and refuses to overwrite an existing one.
- **Python's `http.server` ignores `_redirects`.** Redirect behaviour is only testable against the deployed site, so verify it after a push, never before.
- **saremotejobs.co.za 403s the default Python urllib user-agent.** Use curl, or set a browser UA, when fetching the live site to verify.
- `site-output/assets/style.css` is hand-maintained — edit it directly, it is not regenerated.
- **`site-output/` is its own git repo**, deployed by Cloudflare Pages on push to `master`.

---

## OPEN, IN PRIORITY ORDER

See `plan.md` for the detail. Headlines:

1. Ten remaining agencies need the content floor (only Somewhere, Assist World, HireSava are done). **Setting `platform_category` is what grants the floor template — never set it speculatively.**
2. The other eight platform categories are empty — Testing and Microtask have zero rows and are the most entry-level.
3. Six page shapes still use the pre-v3 classes: `/companies/`, `/agencies/`, `/categories/` (the index, not the category pages), the guides, and `build_company_page` generally.
4. Homepage still has "Browse by Category" second-to-last; it should be at the top. Currently *hidden* — the band only renders once a second platform category has members — so this is invisible rather than fixed.
5. Tier-C long tail (~130 employers) still needs demoting and `noindex`.
6. **Daily run moves to GitHub Actions** (`.github/workflows/daily.yml`, written, inert until its secrets exist). The Windows task completed 3 of its last 8 attempts.
7. Task Scheduler reliability was already broken before this session and is untouched.
8. `update_pipeline.py` pushes `site-output/` nightly but **never commits the code repo**, so `data/curated.sql` regenerates each run (step 4b) and sits uncommitted. Wellington has not decided whether an unattended job should push to his repo.
9. Remote Raven: three of its apply links died in the 2026-08-21 gate, and its page still cites a 410 posting as eligibility evidence. A pattern now, not a one-off.
10. 88 job titles carry an `SU - ` prefix. Not stripped: `BDR - ` and `CFO - ` sit in the same column and are real titles. Needs someone who knows what SU means.
