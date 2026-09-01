# CLAUDE.md — entry point

**Keep this file under ~200 lines.** Anthropic's guidance is explicit that a
bloated CLAUDE.md makes Claude *ignore the rules inside it* — and this file has
been deleted once already for sprawl. It hit **815 lines on 2026-09-01** and was
cut back to this. For each line ask: *would removing it cause a mistake?* If
not, cut it.

## WHICH DOC TO FOLLOW

- **This file** — who, what, the rules, the state headline, the todo list.
- **`plan.md`** — the *why*: history, the phase roadmap, and the detail behind
  every state figure and open item here.
- **`.claude/skills/pipeline-traps/`** — 60 hard-won engineering traps. **Load it
  before touching any scraper, `build_site.py`, the nightly pipeline,
  `site-output/`, or before reporting what is live.**
- **`seo/`** — the 08-30/31 audit: findings, raw measurement, `README.md`.

**One todo list: `OPEN` at the bottom of this file.** If a plan, brief, handoff
or findings file disagrees with it, **this file wins**. A handoff is temporary:
fold it in, then delete it. **A second list anywhere is a bug** — on 2026-09-01
one metric read 26, 62 and 18 across three docs at once.

---

## WHO YOU ARE WORKING FOR

**Wellington.** South African, owns saremotejobs.co.za. GitHub: Wellew98.

- He is the reviewer, not a developer. Do the work yourself; never send him into a terminal.
- He reviews **with his eyes on a rendered page**, not in markdown. Screenshot before claiming done.
- He hates padding, emojis, thin data, and being told something is done when it is not.
- He handles his own signups, API keys and referral codes. Never sign him up for anything.
- **He asks for research before building.** Study the target first.
- When he says stop, stop. He has been right every time.

---

## WHAT THIS IS

**A directory of platforms a South African can join to get remote work paid in
foreign currency.** Platform-led, not job-led: each platform page stands on its
own **whether or not it has jobs open right now** — what it is, whether a South
African can join, what it pays, how the money reaches you, how hard it is to get
in, how to sign up. Jobs sit underneath as the freshness layer.

**Ideal user:** an entry-level South African looking for their first remote job.

**Categories: 8 of 9 populated.** Support Platforms is empty — nothing named for
it has cleared a verbatim eligibility quote. Reasoning in `plan.md`.

**Model to copy:** paidproperly.co.za — platform-first nav, difficulty and
payment-rail tags, entry-level routing. **Not** hirezar.co.za, whose nav item one
is "All Jobs" — the firehose this site deliberately avoids.

**Monetisation is mostly out of scope** until there is real traffic. No email
lists or subscriptions. Free is a sequencing decision, not a permanent one.

**Referral links ARE wanted on every outbound link** (Wellington, 2026-08-22 —
this reversed the old no-affiliate rule; do not revert it). He supplies every
code. A referral must **never** change which platform we recommend or what we
say about it: Prolific is listed saying South Africans cannot join, and that
stays true whether or not a code is ever attached.

---

## RULES

1. **Never determine SA eligibility with keyword matching.** Only an LLM may set that field, and only with a verbatim quote from the source.
2. **Never publish** a job whose eligibility is `unknown` or `excluded`, whose `sa_evidence` is empty, or that is on-site or hybrid.
3. **Never invent a fact, figure or company, and never stub a step to let the pipeline continue.** Wellington checks. "Not published" and "I could not do it" are valid answers and often the right ones.
4. **Verify against the real thing, never a summary or your own assumption** — fetch the URL, query the DB, and screenshot the rendered page before saying anything is live or done.
5. Back up `data/jobs.db` to `data/jobs.db.<ISO>.bak` before touching it.
6. No emojis on the site.

**Rand-only pay is ALLOWED** (rule dropped 2026-08-20). Remote Recruitment stays
blocked because Wellington applied there and found them scammy — not currency.

**The trap that recurs:** thin input produces confident, worthless output. When a
normalisation run returns near-100% `explicit` and the evidence strings are
near-identical across rows, the model is quoting a field *we* synthesised.
**Identical evidence repeated across rows is the tell.** It has happened twice.

---

## STATE — headline only (2026-09-01, CI run `33421937977`)

**Read state from the bot's snapshot (`git show origin/main:data/curated.sql`),
never from the local `jobs.db`, which is always behind. Never build from the
local DB and push.** Full detail and history in `plan.md`.

| | |
|---|---:|
| Published jobs / companies with listings | **1,109 / 84** |
| Company records (255 with no jobs — platform pages) | **463** |
| Nightly run time against a 120-min cap | **45m33s** |
| Normalise backlog (drainable) | **179** |
| Published jobs never link-checked | **258** ↑ |
| Published jobs with no category | **18** |
| Companies with the platform content floor | **36** |

- **Repos.** `sa-remote-jobs` (public) = `site-output/` → Cloudflare on push to
  `master`. `sa-remote-jobs-pipeline` (**private**) = code + `data/curated.sql`;
  private because that dump is the whole curated database. The asset is the
  data, not the code.
- **258 never-checked links is the one figure moving the wrong way** (191 on
  08-30, 51 on 08-29). The footer claim depends on it — see open item 2.
- The 08-31 run verified every previously-unrun commit and all passed. The one
  commit never run in CI is **`8bf7be7`** — open item 1.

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

**Runs nightly on GitHub Actions** (`.github/workflows/daily.yml`, 11:00 UTC) and
is the primary — it scrapes, builds and pushes on its own. Watch with
`gh run list --workflow daily`. `python scripts/update_pipeline.py [--skip-push]`
runs it locally.

**A full run is ~45 min, of which ~34 is scraping and LLM work** (measured
2026-09-01: `scrape_workable_companies` 16m31s at a mandatory 1s/request
Workable pace, `normalise workable_search` 11m39s, `classify_categories` 6m19s,
`build_site` 6m36s). **For a markup or editorial change that does not touch the
database, use `--build-only`** — `gh workflow run daily -f build_only=true`, or
locally `python scripts/update_pipeline.py --build-only`. It runs migrate_db and
build_site only, ~7 min. **It deliberately skips `expire_jobs` too: with no
scrape, `mark_seen()` never stamps `last_seen_at`, so expiry would retire live
jobs.**

- **`COMPANY_SCRAPERS` in `update_pipeline.py` is the single registry** — add
  every new scraper there or it goes stale after one run. Missed twice already.
- **A failed source does not fail the run.** `run_source()` records it and
  continues, so a permanently broken scraper is silent: **check `data/runs.md`,
  not the exit code.**
- **INFUSE is deliberately near-zero, not broken** — only 6 of 382 postings name
  South Africa. Do not remove its location gate.
- **All inference is free-tier Gemini** via `scripts/llm_provider.py`, the single
  place every LLM call goes, with ordered fallback across five models because
  Google meters free quota per model per day. **Nothing paid is reachable
  without `--allow-paid`**, and never price a provider at zero in that table —
  Cerebras billed real credit while the report said "free".
- **Windows console is cp1252** — ASCII-only in `print()`.

**Company freshness is three tiers:** 13 companies have a dedicated daily
scraper, 74 carry jobs from the Workable search (71 re-confirmed by name each
run), and 255 company records have no jobs at all — the hand-researched platform
pages, refreshed by nobody. Counts and the per-company/per-source trap: `plan.md`.

---

## FILES

All code in `scripts/`; `ls scripts/` names them. Root holds `CLAUDE.md`,
`plan.md`, `.env`, `run_update.bat`, `data/`, `site-output/`, `seo/`.
**Only the non-obvious bits are worth writing down:**

- **Discovery gates decide the LLM budget.** `worth_storing()` in
  `scrape_workable_search.py` gates both Workable paths; `location_verdict()` in
  `scrape_greenhouse_company.py` gates Greenhouse. **Neither decides
  eligibility** — that is still the normaliser's job, with a verbatim quote.
- **Generic ATS adapters** (`scrape_{workable,ashby,lever,greenhouse,teamtailor}_company.py`)
  take `--account`/`--source`/`--company-slug`/`--company-name`; Lever also needs
  `--base-url` for its regional instances.
- **`dump_db.py`** is the only versioned copy of the curated data
  (`data/jobs.db` is gitignored binary). `--restore` rebuilds it.
- **`shoot.py`** screenshots every page shape at 1440 and 390 and reports real
  horizontal overflow. **Needs the Playwright interpreter, not the pipeline
  venv:** `C:/Users/DELL/AppData/Local/Python/bin/python.exe scripts/shoot.py`
- `data/jobs.db` is the source of truth. `jobs_data.json` is legacy, do not extend.

---

## OPEN, IN PRIORITY ORDER

Reconciled 2026-09-01. **Detail for every item is in `plan.md`.** Wellington's
steer, 2026-08-30: **traffic acquisition ahead of housekeeping.**

1. **VERIFY `8bf7be7` on the next run** — the `/companies/` + 8 category retitles
   and `/outsourcing-to-south-africa/`. Pushed 09-01, never run in CI.
2. **258 published jobs have never been link-checked**, up from 191 and 51. The
   footer claim depends on it. The lever is VOLUME; the run now has 74 minutes
   of headroom, so `LINK_CHECK_BUDGET_SECONDS` can rise.
3. **Cherry Assistant and Somewhere are accelerating hard, both pages already
   exist, and the slots beside them are thin aggregators.** `cherry assistant`
   ran 5,400/mo average to **27,100 last month (+515%)**; `somewhere jobs` 2,400
   to **8,100 (+1,355%)**. Both verified against a live SERP - the queries do
   mean the companies. bebee/myjobmag/careerjet hold positions 3/4/6/9 and
   5/7/8/9/10 respectively, and **a page with real eligibility evidence, a
   payment rail and live jobs beats a bebee stub on merit.** Nothing needs
   building: get both indexed and competitive. Best-evidenced traffic
   opportunity on the board. Detail in plan.md MEASURED DEMAND.
4. **Build the pages for the demand that exists and has none.** All KD under 15:
   `online jobs south africa` 5,400/mo, `work from home jobs south africa`
   2,900, `remote work south africa` 1,900, `part time online jobs south africa`
   720, `online jobs for students south africa` 390, `entry level remote jobs
   south africa` 210 (+75%). **`paid online surveys south africa` is 1,900 at
   KD 0 and the site carries no survey platforms at all** - that one is a supply
   question, not a content one. Rank on the last-month column, not the average.
5. **Rewrite the 7 entry-level pages for "no experience" phrasing**
   (`build_site.py:1896`). They exist and are indexed; this is a rewrite. Theme
   is ~1,780/month, not the ~5,900 first claimed.
6. **`lastmod` carries no signal** — 98.1% of sitemap URLs claim to change daily
   (`build_site.py:3273`). **Read the rationale at `:3261` first.**
7. **Tune the search phrases.** `south africa` found 319 of 323 new rows and
   exhausts naturally; the other four produced four rows between them.
8. **Companies still lacking the platform content floor. NOT a traffic play - 13 of the 34 floored platforms return no Google Ads data at all** (AfterQuery, AmazingTalker, Arc.dev, Braintrust, Contra, Mercor, Micro1, Mindrift, Testbirds, Toptal, Turing, Verbling, Welo Data - every AI-training platform the site leaned on). Floors still earn their keep for a reader already on the site; they do not bring one. Rank this work accordingly. Refused on evidence,
   do not re-research without new evidence: Ethos, Vetto, SupportYourApp, Staff
   Scout, Scalesource. **Never set `platform_category` speculatively.**
9. **Referral codes on all outbound links.** 2 of 36 floored platforms carry one.
10. **Re-run the ranked-keyword baseline in early October.** DataForSEO Labs found **zero** keywords where the domain ranks in South Africa on 2026-08-31, with the site about a week old. Expected, not a verdict - but it is the number everything else is measured against.
11. **Re-inspect the six pages indexing was requested on**, ~1 week after 09-01.
   Four were submitted and confirmed; hire-hangar and hire-overseas went to
   Wellington and are **unconfirmed**.
12. **WELLINGTON: Bing Webmaster Tools**, ~15 min. Last open Phase 0 item.
13. **WELLINGTON: Facebook groups** — the fastest realistic traffic on a young
    domain with no backlinks.
14. **Guide 4.** Topics ranked in plan.md 6.8. **Check new prose against the DB**
    — two of guide 3's claims were false on review.
15. **Tier-C long tail.** `noindex` on 0 of 115 live company pages; the audit measured **51** qualifying and the mechanism already exists at `build_site.py:749`. Detail in plan.md.
16. **`backfill_platforms.py` merges rather than replaces `evidence_urls`**, so
    a source URL that dies after being cited is **never retired automatically**.
    Found when Remote Raven's row was still citing a 410'd posting; fixed for
    that row by hand, but the behaviour is unchanged and will zombie any other
    evidence URL that later dies. **This is a Rule 6 problem** — the site cites
    evidence that no longer exists.
17. **Two cheap `build_site.py` fixes, both verified still open 09-01:** meta descriptions truncate mid-word (four `[:150]` slices, lines 425/1770/1795/2254), and category-slug + guide pages emit no `BreadcrumbList`. Detail and the shared-helper warning in plan.md.
18. **Older card styles** on `/companies/`, `/agencies/`, the guides.
19. **`update_pipeline.py` never commits the code repo**, so `data/curated.sql`
    regenerates each run and sits uncommitted. Wellington has not decided whether
    an unattended job should push to his repo.
20. **Phase 5.6 visible breadcrumbs and 5.7 "similar roles"** (JSON-LD
    breadcrumbs already at 114/114).
21. **Small:** 92 orphan jobs; 8 of 1,109 published jobs get no `JobPosting`
    markup (description under 300 chars — correct); rasterised icons have opaque
    white corners (**`apple-touch-icon.png` must STAY opaque**); one published
    row still on the legacy source `lever.co/lionbridge` that should have aged
    out by 01 September and has not.
