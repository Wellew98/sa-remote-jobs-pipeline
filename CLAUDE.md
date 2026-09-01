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
| Published jobs never link-checked | **294** ↑ |
| Published jobs with no category | **18** |
| Companies with the platform content floor | **36** |

- **Repos.** `sa-remote-jobs` (public) = `site-output/` → Cloudflare on push to
  `master`. `sa-remote-jobs-pipeline` (**private**) = code + `data/curated.sql`;
  private because that dump is the whole curated database. The asset is the
  data, not the code.
- **294 never-checked links is the one figure moving the wrong way** (258 on
  08-31, 191 on 08-30, 51 on 08-29). The footer claim depends on it — top item
  on OPEN, and the fix it names for 09-01 is unverified.
- **`8bf7be7` is verified live**, checked directly 2026-09-01: `/companies/`,
  `/ai-training/` and `/outsourcing-to-south-africa/` all match. The
  09-01 workflow_dispatch run that built it (`33482914859`) reported FAILURE,
  but only the data-snapshot push failed, on a race with a concurrent human
  push to main — the site build and deploy steps both succeeded. Fixed in
  `d37f43b` (rebase before push); trap recorded in pipeline-traps. **A red run
  does not mean a bad deploy — read which step failed first.**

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

Reconciled 2026-09-01 (`8bf7be7`'s verification closed out same day — see STATE).
**Detail for every item is in `plan.md`.** Wellington's steer, 2026-08-30:
**traffic acquisition ahead of housekeeping.**

1. **The link-check backlog needed a different fix than first assumed.** ~294
   jobs have never been checked (up from 258, 191, 51). The 08-31 run maxed its
   40-link `jobs.workable.com` cap at 3.0s spacing and still got 14 of 41 back
   UNREACHABLE, while finishing in 378 of its 480s budget — neither the time
   ceiling nor the per-host cap was the real constraint; Workable was already
   throttling inside them. **Tried 2026-09-01, unverified:** widened Workable
   spacing to 5.0s and raised the budget to 900s to give the slower pace room
   (`build_site.py:795,811-812`). Read the next run's Alive/Dead/Unreachable
   line before touching this again — unchanged unreachable fraction means the
   block isn't rate-based and this did nothing. Detail in plan.md.
2. **Cherry Assistant and Somewhere: indexed, but not competitive, and the gap
   is authority, not on-page work.** Both pages are `Submitted and indexed`
   (checked directly 2026-09-01 via GSC URL Inspection) — the "get both
   indexed" half of this item is done. But Search Console shows why they
   aren't winning: 90 days of data, zero impressions for `somewhere jobs`,
   and `cherry assistant` variants sitting at position 20-48 on 1-2
   impressions total. `cherry assistant` ran 5,400/mo average to **27,100 last
   month (+515%)**; `somewhere jobs` 2,400 to **8,100 (+1,355%)**, both
   verified against a live SERP where bebee/myjobmag/careerjet hold most of
   the remaining slots. **No on-page fix reaches this** — it needs backlinks
   and off-site signal — Bing Webmaster Tools and Facebook groups below, and
   roadmap 7.6 (digital PR) — not more content here. One real on-page bug
   found and fixed in passing: the meta-description item below. Detail in
   plan.md MEASURED DEMAND.
3. **Five of the six keywords this item named are one authority-gated cluster,
   not five content gaps — live-SERP-checked 2026-09-01, don't build five
   pages.** `online jobs south africa`, `work from home jobs south africa`,
   `remote work south africa`, `part time online jobs south africa` and `entry
   level remote jobs south africa` all return the SAME competitor set: Indeed,
   LinkedIn, Pnet, CareerJunction, Careers24, SimplyHired, plus
   `remoterecruitment.co.za` and two niche players already outranking us
   (remote4africa.com, remoteafrica.io). Building near-duplicate pages into
   that cluster risks cannibalising each other for a fight we can't win without
   backlinks — the same problem as item 2, not a content fix. **One real
   exception: `online jobs for students south africa`** (390/mo, KD 3) — the
   SERP rewards editorial curation (a stale 2023 FundiConnect listicle still
   ranks), which is what this site can actually do: recommend our own
   verified, entry-level and part-time-friendly platforms by name. **Built
   09-01, awaiting your review before it ships** — a new guide in
   `guides_content.py`, ten already-verified platforms, nothing new
   researched. Test-built and screenshotted clean, not yet run through a real
   pipeline build or deployed. **`paid online surveys south africa`
   (1,900/mo, KD 0) is a supply gap, not a content one** — the site has zero
   survey platforms researched at all; skipped for now, stays open. Detail in
   plan.md.
4. **Done 09-01, not yet deployed.** The 7 entry-level pages' visible label
   changed "Entry-Level" → "No Experience Needed" at the single shared
   definition (`CATEGORY_SLICE_DEFS` in `build_site.py`), so H1, title, meta
   description and breadcrumb all moved together. URL slug (`/entry-level/`)
   left untouched — these pages are already indexed and changing it would need
   redirects for no reason. Test-built and screenshotted clean. Theme is
   ~1,780/month, not the ~5,900 first claimed.
5. **`lastmod` still carries no signal, and the 08-25 fix didn't fix it —
   read before attempting this again.** It reads `jobs.last_seen_at`, dated
   "the only honest date a job page has", but `last_seen_at` is stamped every
   time the nightly scrape re-confirms a job is still live, not when anything
   about it actually changed — so it still moves to today for nearly every
   published job on nearly every run, the same practical effect the 08-25 fix
   thought it had closed. A real fix needs a genuine content-change column
   (`jobs` has no `updated_at` or equivalent today), set only when the
   normaliser's `content_hash` actually differs from last time — a schema
   migration plus a `dump_db.py` column-list update plus a normaliser write-path
   change, not a copy edit. **Deliberately not attempted this session** — it's
   a bigger pipeline change than the others fixed today, and lastmod is a weak
   signal Google already discounts even when accurate. Detail in plan.md.
6. **The search phrases aren't the bottleneck — the storage gate is, and
   fixing it is an LLM-budget risk, not a phrase-wording task.**
   `autoAppliedFilters` is confirmed a dead end (checked live 09-01, always
   `{}`). `worth_storing()` only reads a job's title+department, never its
   description — measured live: `work from anywhere`'s first page had 0 of 17
   remote candidates pass today, 12 would pass if description were checked.
   That's very likely why `south africa` performs (recruiters put the country
   in the title) and the other four don't (eligibility lives in the
   description). Fixing it could turn near-zero yield into real coverage, but
   it also raises exactly the failure mode that caused the 08-22→08-24 CI
   deadlock — more candidates in, more free-tier LLM calls, same
   `NORMALISE_LIMIT`. **Needs a real volume measurement against a page budget
   before it goes near the nightly run — not shipped this session.** Detail
   in plan.md.
7. **Companies still lacking the platform content floor. NOT a traffic play - 13 of the 34 floored platforms return no Google Ads data at all** (AfterQuery, AmazingTalker, Arc.dev, Braintrust, Contra, Mercor, Micro1, Mindrift, Testbirds, Toptal, Turing, Verbling, Welo Data - every AI-training platform the site leaned on). Floors still earn their keep for a reader already on the site; they do not bring one. Rank this work accordingly. Refused on evidence,
   do not re-research without new evidence: Ethos, Vetto, SupportYourApp, Staff
   Scout, Scalesource. **Never set `platform_category` speculatively.**
8. **Referral codes on all outbound links.** 2 of 36 floored platforms carry one.
9. **Re-run the ranked-keyword baseline in early October.** DataForSEO Labs found **zero** keywords where the domain ranks in South Africa on 2026-08-31, with the site about a week old. Expected, not a verdict - but it is the number everything else is measured against.
10. **Re-inspect the six pages indexing was requested on**, ~1 week after 09-01.
   Four were submitted and confirmed; hire-hangar and hire-overseas went to
   Wellington and are **unconfirmed**.
11. **WELLINGTON: Bing Webmaster Tools**, ~15 min. Last open Phase 0 item.
12. **WELLINGTON: Facebook groups** — the fastest realistic traffic on a young
    domain with no backlinks.
13. **Guide 4.** Topics ranked in plan.md 6.8. **Check new prose against the DB**
    — two of guide 3's claims were false on review.
14. **Tier-C long tail.** `noindex` on 0 of 115 live company pages; the audit measured **51** qualifying and the mechanism already exists at `build_site.py:749`. Detail in plan.md.
15. **`backfill_platforms.py` merges rather than replaces `evidence_urls`**, so
    a source URL that dies after being cited is **never retired automatically**.
    Found when Remote Raven's row was still citing a 410'd posting; fixed for
    that row by hand, but the behaviour is unchanged and will zombie any other
    evidence URL that later dies. **This is a Rule 6 problem** — the site cites
    evidence that no longer exists.
16. **Meta-description truncation fixed 09-01** (found live on Cherry Assistant's
    and Somewhere's own pages while checking why they aren't ranking — see item
    2). Not yet run through the pipeline or deployed. The other half of this
    item is still open: category-slug + guide pages emit no `BreadcrumbList`.
    Detail and the shared-helper warning in plan.md.
17. **Older card styles** on `/companies/`, `/agencies/`, the guides.
18. **`update_pipeline.py` never commits the code repo**, so `data/curated.sql`
    regenerates each run and sits uncommitted. Wellington has not decided whether
    an unattended job should push to his repo.
19. **Phase 5.6 visible breadcrumbs and 5.7 "similar roles"** (JSON-LD
    breadcrumbs already at 114/114).
20. **Small:** 92 orphan jobs; 8 of 1,109 published jobs get no `JobPosting`
    markup (description under 300 chars — correct); rasterised icons have opaque
    white corners (**`apple-touch-icon.png` must STAY opaque**); one published
    row still on the legacy source `lever.co/lionbridge` that should have aged
    out by 01 September and has not.
