# CLAUDE.md — entry point

**Keep this file under ~200 lines.** A bloated CLAUDE.md makes Claude *ignore the rules inside it* — this file hit **815 lines on 2026-09-01** and was cut back. For each line ask: *would removing it cause a mistake?* If not, cut it.

## WHICH DOC TO FOLLOW

- **This file** — who, what, the rules, the state headline, the todo list.
- **`plan.md`** — the *why*: product spec, roadmap, evidence behind every state figure and open item here.
- **`.claude/skills/pipeline-traps/`** — 60 hard-won traps. **Load it before touching any scraper, `build_site.py`, the pipeline, or `site-output/`.**
- **`seo/`** — the 08-30/31 audit: findings, raw measurement, `README.md`.

**One todo list: `OPEN` at the bottom.** If plan.md disagrees, **this file wins**. **A second list anywhere is a bug** — one metric read 26, 62 and 18 across three docs at once, 2026-09-01.

---

## WHO YOU ARE WORKING FOR

**Wellington.** South African, owns saremotejobs.co.za. GitHub: Wellew98. He's the reviewer, not a developer — do the work yourself, never send him into a terminal. **He asks for research before building.**

---

## WHAT THIS IS

**A directory of platforms a South African can join to get remote work paid in foreign currency.** Platform-led, not job-led — each page stands on its own whether or not it has jobs open right now; jobs are the freshness layer. **Ideal user:** an entry-level South African looking for a first remote job.

**Categories: 8 of 9 populated** — Support Platforms is empty, nothing has cleared a verbatim eligibility quote for it (reasoning in `plan.md`).

**Monetisation is out of scope until there's real traffic** — no email lists or subscriptions. Free is a sequencing decision, not permanent.

---

## RULES

1. **Never determine SA eligibility with keyword matching** — only an LLM may set that field, and only with a verbatim quote from the source.
2. **Never publish** a job whose eligibility is `unknown`/`excluded`, whose `sa_evidence` is empty, or that's on-site/hybrid.
3. **Never invent a fact, figure or company, and never stub a step to let the pipeline continue.** "Not published" is often the right answer.
4. **Verify against the real thing, never a summary or assumption** — fetch the URL, query the DB, screenshot the render before calling it live.
5. **Back up `data/jobs.db`** to `data/jobs.db.<ISO>.bak` before touching it.

**Rand pay is ALLOWED.**

**The trap that recurs:** thin input produces confident, worthless output. When a normalisation run returns near-100% `explicit` and evidence strings are near-identical across rows, the model is quoting a field *we* synthesised. **Identical evidence repeated across rows is the tell.**

---

## STATE — headline only (2026-09-01, CI run `33517113733`)

**Read state from the bot's snapshot** (`git show origin/main:data/curated.sql`), **never the local `jobs.db`, which is always behind — and never build from the local DB and push.** Full detail and history in `plan.md`.

| | |
|---|---:|
| Published jobs / companies with listings | **1,116 / 85** |
| Company records (258 with no jobs — platform pages) | **467** |
| This run's time against a 120-min cap | **1h10m7s** |
| Normalise backlog (drainable) | **0** |
| Published jobs never link-checked | **313** ↑ |
| Published jobs with no category | **19** |
| Companies with the platform content floor | **37** |

- **Repos.** `sa-remote-jobs` (public) = `site-output/` → Cloudflare on push to `master`. `sa-remote-jobs-pipeline` (**private**) = code + `data/curated.sql` — private because that dump is the whole curated database.
- **Never-link-checked rising to 313 is expected, not a regression** — the checker spends a fixed nightly budget against a backlog that also grows as new jobs publish.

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

**Runs nightly on GitHub Actions** (`.github/workflows/daily.yml`, 11:00 UTC) — scrapes, builds and pushes on its own. Watch with `gh run list --workflow daily`; `python scripts/update_pipeline.py [--skip-push]` runs it locally. **A full run is ~45 min, ~34 of it scraping/LLM work. For a markup or editorial change that doesn't touch the database, use `--build-only`** (`gh workflow run daily -f build_only=true`, or `--build-only` locally) — migrate_db + build_site only, ~7 min, and deliberately skips `expire_jobs`: with no scrape, `mark_seen()` never stamps `last_seen_at`, so expiry would retire live jobs.

- **`COMPANY_SCRAPERS` in `update_pipeline.py` is the single registry** — add every new scraper there or it goes stale after one run. Missed twice already.
- **A failed source does not fail the run** — `run_source()` records it and continues, so a broken scraper is silent: **check `data/runs.md`, not the exit code.**
- **INFUSE is deliberately near-zero, not broken** — only 6 of 382 postings name South Africa. Do not remove its location gate.
- **All inference is free-tier Gemini** via `scripts/llm_provider.py`, with ordered fallback across five models (Google meters free quota per model per day). **Nothing paid is reachable without `--allow-paid`** — never price a provider at zero, Cerebras billed real credit while the report said "free".
- **Windows console is cp1252** — ASCII-only in `print()`.

**Company freshness is three tiers:** 13 companies have a dedicated daily scraper, 74 carry jobs from the Workable search, 255 have no jobs at all — hand-researched platform pages, refreshed by nobody. Detail: `plan.md`.

---

## FILES

All code in `scripts/`; `ls scripts/` names them. Root holds `CLAUDE.md`, `plan.md`, `.env`, `run_update.bat`, `data/`, `site-output/`, `seo/`.

- **Discovery gates decide the LLM budget**, not eligibility (still the normaliser's job, with a verbatim quote): `worth_storing()` in `scrape_workable_search.py` gates both Workable paths, `location_verdict()` in `scrape_greenhouse_company.py` gates Greenhouse.
- **Generic ATS adapters** (`scrape_{workable,ashby,lever,greenhouse,teamtailor}_company.py`) take `--account`/`--source`/`--company-slug`/`--company-name`; Lever also needs `--base-url` for its regional instances.
- **`dump_db.py`** is the only versioned copy of the curated data (`data/jobs.db` is gitignored binary). `--restore` rebuilds it.
- **`shoot.py`** screenshots every page shape at 1440/390 for real overflow. **Needs the Playwright interpreter, not the pipeline venv:** `C:/Users/DELL/AppData/Local/Python/bin/python.exe scripts/shoot.py`
- `data/jobs.db` is the source of truth. `jobs_data.json` is legacy, do not extend.

---

## OPEN, IN PRIORITY ORDER

Wellington's steer (2026-08-30, standing): **traffic acquisition ahead of housekeeping.** `paid online surveys south africa` (1,900/mo, KD 0) stays open as a supply gap, not a content one — zero survey platforms researched.

1. **`lastmod` — fixed 09-02, awaiting live confirmation.** New `jobs.content_changed_at`, written by the normaliser only when a row's normalised values differ, and by both retirement paths. Measured on the bot's snapshot: **1,249 of 1,293 URLs on one nightly date → 187 distinct dates, 2 on the build date** (`/about/`, `/faq/`, hand-written copy with no tracked edit date — the remaining known inaccuracy). Confirm against the live `/sitemap.xml` after the next run, then fold this out of OPEN.
2. **Companies still lacking the platform content floor — NOT a traffic play.** 13 floored platforms (every AI-training platform the site leaned on: AfterQuery, AmazingTalker, Arc.dev, Braintrust, Contra, Mercor, Micro1, Mindrift, Testbirds, Toptal, Turing, Verbling, Welo Data) return no Google Ads data — they earn their keep on-site, not as acquisition. Refused, don't re-research without new evidence: Ethos, Vetto, SupportYourApp, Staff Scout, Scalesource. **Never set `platform_category` speculatively. No open candidates left** — re-check only if a new company enters `companies` with `platform_category IS NULL`.
3. **Referral codes on all outbound links.** 2 of 37 floored platforms carry one.
4. **Content findings** (`seo/findings/content.md`): move Somewhere's "~$18,000 USD/year" pitch quote out of top-of-page prose into the "What it pays" footnote; add a 1-2 sentence "Bottom line" lead per Q&A block on the 36 floored pages for the entry-level reader (additive, caveats stay); confirm the "Checked against" heading isn't rendering with no date/source (may be a text-extraction artefact, not a real bug). Lower priority: paginate/lazy-load Somewhere's 430-card job grid past the first 20-30 roles.
5. **Re-run the ranked-keyword baseline in early October.** DataForSEO Labs found **zero** keywords ranking in South Africa on 2026-08-31, site about a week old — expected, not a verdict, but the number everything else is measured against.
6. **Re-inspect the six pages indexing was requested on**, ~1 week after 09-01. Four confirmed; hire-hangar and hire-overseas went to Wellington and are **unconfirmed**.
7. **WELLINGTON: Bing Webmaster Tools**, ~15 min. Last open Phase 0 item, and the most direct lever on Cherry Assistant/Somewhere's ranking gap (evidence: plan.md) — both pages are well-optimised already but rank on backlink authority alone.
8. **WELLINGTON: Facebook groups** — the fastest realistic traffic on a young domain with no backlinks.
9. **GEO findings** (`seo/findings/geo.md`): add a "Checked against [Platform] on [date]" line + `dateModified` on the 36 floored pages, reusing existing `verified_at`/`open_roles_checked_at` fields. `llms.txt`/`llms-full.txt` is cheap insurance but shouldn't jump the queue ahead of items 7-8, which actually move impressions.
10. **Guide 4.** Topics ranked in plan.md 6.8. **Check new prose against the DB** — two of guide 3's claims were false on review.
11. **Tier-C long tail.** `noindex` on 0 of 115 live company pages; the audit measured **51** qualifying and the mechanism already exists at `build_site.py:749`. Detail in plan.md.
12. **`backfill_platforms.py` merges rather than replaces `evidence_urls`**, so a source URL that dies after being cited is never retired automatically (found on Remote Raven, hand-fixed there only) — the site can end up citing evidence that no longer exists.
13. **Sitemap findings** (`seo/findings/sitemap.md`): split `/sitemap.xml` into a `sitemapindex` so GSC can separate the 158 durable URLs from 1,057 churning job pages (diagnostic, not a proven indexing fix, so it sits below the traffic items); drop/fix `<priority>` (Google ignores it, job/company pages wrongly share one value); re-run the 67-URL live health check that failed at the transport layer 08-30.
14. **Older card styles** on `/companies/`, `/agencies/`, the guides.
15. **`update_pipeline.py` never commits the code repo**, so `data/curated.sql` regenerates each run and sits uncommitted. Wellington hasn't decided whether an unattended job should push to his repo.
16. **Phase 5.6 visible breadcrumbs (CSS) and 5.7 "similar roles."** JSON-LD coverage is done; remaining work detailed in plan.md Phase 5.
17. **Small:** 92 orphan jobs; 8 of 1,116 published jobs get no `JobPosting` markup (description under 300 chars — correct); rasterised icons have opaque white corners (**`apple-touch-icon.png` must STAY opaque**); one published row still on the legacy source `lever.co/lionbridge` that should have aged out by 01 September.
