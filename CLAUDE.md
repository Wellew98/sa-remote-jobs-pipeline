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

## STATE (verified 2026-08-24 against the DB, live and deployed)

- **830 published in the DB, and the live site matches it.** Every build this
  session ran the real link-health gate (not `--skip-links`) before pushing;
  both repos are pushed and verified live with curl after every deploy.
- **14 companies hold the platform content floor** (`platform_category` set),
  spanning 8 of 9 named categories: Somewhere, Assist World (agencies);
  Micro1, Mercor, AfterQuery, Prolific (AI training); Respondent, Testbirds
  (testing); Appen, TELUS Digital (microtask); Way With Words (transcription);
  Arc.dev (developer platforms); Superprof (tutoring); Upwork (freelance
  marketplaces). **Support Platforms is the one category still empty** —
  every named candidate (ModSquad, SupportNinja, Working Solutions, TTEC,
  Concentrix, Foundever) was either a confirmed exclusion or nothing beyond
  inference, which does not clear Rule 1.
- **`intake_open` distinguishes "never accepts SA" from "accepts SA but shut
  right now".** `sa_accepted=0` is the permanent no (Prolific). Way With Words
  is the first `intake_open=0` case: eligible, real pay, real payout rail, but
  its own site says registrations are suspended. This turned out to need
  fixing in **five separate render paths** before it stopped lying anywhere —
  see the hard-won detail below.
- **`/categories/ai-data-training/` is gone**, merged into `/ai-training/`
  (platforms lead, its job listings render underneath). 301 in place, sitemap
  no longer lists the old URL, no built page still links to it.
- **`/platforms/` hub reviewed and iterated on directly by Wellington** across
  several rounds this session: card size now matches the homepage's "checked
  by hand" cards (real description text per category, count pinned to a
  footer line), category back-links point to `/platforms/` not `/companies/`,
  and every "0 roles" / "no roles listed today" / "Open Roles (0)" instance
  sitewide now says something true instead of a bare zero.
- **Logos exist for the 7 newest zero-job platforms** (Prolific, Respondent,
  Testbirds, Way With Words, Arc.dev, Superprof, Upwork) — `fetch_logos.py`'s
  routine sweep silently skips any tier-B company with zero jobs, so a new
  platform needs `--only <slug>` the first time or it renders initials forever.
- **`normalise_jobs.py` no longer re-publishes a retired row on re-scrape.**
  The UPDATE path set `is_published` unconditionally, ignoring
  `retired_reason` — found while restoring 9 AI-training jobs that had been
  wrongly unpublished, fixed for the 39 `platform_listing` retirements too.
- 92 orphan jobs (company_id pointing at deleted companies). Pre-existing, none
  published.
- **Both repos have remotes and are clean, pushed and verified live.**
  `sa-remote-jobs` (public) is `site-output/` → Cloudflare, head `3faec50a`.
  `sa-remote-jobs-pipeline` (**private**) is the code + `data/curated.sql`,
  head `e623e6b`. Private because that dump is the whole curated database —
  the asset is the data, not the code.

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
- **A platform's public ATS board is usually its own staff hiring.** AfterQuery, Braintrust and Turing all run public boards full of "Chief of Staff" and "Cloud Infrastructure Engineer" — San Francisco jobs, not contributor work. Vetto's is the opposite: every posting is an expert gig. Never present a board count as work the reader can take without reading the titles first. A 200 response is not identity: a Greenhouse board named `ethos` returning 0 jobs proves nothing about which Ethos it is.
- **The expert site is often a different site.** `afterquery.com` is corporate; the work lives at `experts.afterquery.com`, a client-rendered app that returns nothing but a `<title>` to curl. When a fetch comes back empty, drive it with Playwright (`C:/Users/DELL/AppData/Local/Python/bin/python.exe`) and read `document.body.innerText`. **Encode prints ASCII-safe** — a stray `\u200b` killed a run outright on the cp1252 console.
- **The identical-evidence tell struck twice more on 08-22.** 16 Mercor rows shared one `sa_evidence` string that no posting contains, and 35 of the 39 retired platform listings cited `Remote (Global)` — a label our own importer wrote. Both had been on the site. **When evidence repeats verbatim across rows, it was synthesised, not quoted.**
- **`companies.platform_category` is not a label — it is the switch** at `build_company_page()` that hands a company the full platform template, and since 08-22 it also **guarantees the page is built at all**. Prolific found that: tier B, zero jobs, full floor, and the build silently wrote no page — the screenshot was a 404 that looked like a short page. Always open the page you just claimed to have made. Set it only when the content floor is genuinely present, or the page renders "Evidence pending verification" with no sign-up button. Directory listing is a separate question: `in_platform_category()` selects on `kind` so all 12 agencies list while only 2 (Somewhere, Assist World) have the floor.
- **The link gate filters at build time and writes nothing back.** A job with a dead apply link keeps `is_published=1` and just stops rendering, so the DB count and the live page count legitimately differ.
- **`scripts/dump_db.py` is the only versioned copy of the curated data** (`data/jobs.db` is gitignored binary). It runs as pipeline step 4b. It once sat at the repo root and silently stopped working when the cleanup moved scripts into `scripts/` without re-pointing its path — check it still runs after any reorganisation. `--restore` rebuilds the DB from the two text files and refuses to overwrite an existing one.
- **Python's `http.server` ignores `_redirects`.** Redirect behaviour is only testable against the deployed site, so verify it after a push, never before.
- **saremotejobs.co.za 403s the default Python urllib user-agent.** Use curl, or set a browser UA, when fetching the live site to verify.
- `site-output/assets/style.css` is hand-maintained — edit it directly, it is not regenerated.
- **`site-output/` is its own git repo**, deployed by Cloudflare Pages on push to `master`.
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
- **CSS column count is not card size.** `.cat-grid` at 3 columns still read as
  "smaller" than the homepage's `.ent-grid` cards at the same 3 columns,
  because a category card had a heading and one line while an ent-card has a
  logo, badges, a description and a footer stat. Matching the grid math is not
  matching the visual weight — measure actual rendered height, don't assume
  parity from matching CSS.

---

## OPEN, IN PRIORITY ORDER

See `plan.md` for the detail. Headlines:

0. **A live guide publishes a fabricated figure.** `guides_content.py`, post
   `ai-training-platforms-that-accept-south-africans`, says micro1 pays "$50–$200
   per hour" — invented by the corrupted salary strings — and claims five
   platforms "all accept South African applicants" with nothing behind it. It
   also needs Prolific corrected. Every fact needed to fix it now exists on the
   four platform pages. **Highest priority: it is a Rule 6 breach serving now.**
1. **Four platform-kind companies confirmed still lacking the floor:**
   Braintrust, Turing, Ethos, SME Careers — each still renders the plain
   pre-floor template (verified 08-24). Vetto and RemoExperts unchecked this
   session. Ten agencies also still lack it, including VirtuHire (83 live jobs)
   and Hire Hangar (75). Beyond those: ~24 platforms from the 08-23 research
   pass never cleared a verbatim quote and stayed unpublished — italki, Cambly,
   AmazingTalker, Verbling, Preply (tutoring, beyond Superprof); Fiverr, Contra,
   Malt (freelance, beyond Upwork); ModSquad, SupportNinja (support platforms —
   the whole category is still empty); UserTesting (testing, beyond
   Respondent/Testbirds); Clickworker, Toloka (microtask, beyond
   Appen/TELUS Digital); Rev, TranscribeMe, GoTranscript, Scribie
   (transcription, beyond Way With Words); Toptal, Lemon.io, Proxify, Gun.io
   (developer, beyond Arc.dev). **`platform_category` grants the floor template
   AND guarantees a page — never set it speculatively.**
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
4. **Homepage "Browse by Category" is still second-to-last** in `build_home()`
   (`scripts/build_site.py`). Wellington asked for it at the top, sliced by
   **platform category**, with AI Training as its own section. Untouched this
   session — only the role-count math inside that section got fixed (it was
   silently showing 0 for AI Training instead of the 9 absorbed roles).
5. Tier-C long tail (~130 employers) still needs demoting and `noindex`.
6. **Daily run moves to GitHub Actions** (`.github/workflows/daily.yml`, written, inert until its secrets exist). The Windows task completed 3 of its last 8 attempts.
7. Task Scheduler reliability was already broken before this session and is untouched.
8. `update_pipeline.py` pushes `site-output/` nightly but **never commits the code repo**, so `data/curated.sql` regenerates each run (step 4b) and sits uncommitted. Wellington has not decided whether an unattended job should push to his repo.
9. Remote Raven: three of its apply links died in the 2026-08-21 gate, and its page still cites a 410 posting as eligibility evidence. A pattern now, not a one-off.
10. 88 job titles carry an `SU - ` prefix. Not stripped: `BDR - ` and `CFO - ` sit in the same column and are real titles. Needs someone who knows what SU means.
