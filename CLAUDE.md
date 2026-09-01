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

## STATE — headline only (2026-09-01, CI run `33517113733`, confirmed
complete and verified; two more runs followed, see below)

**Read state from the bot's snapshot (`git show origin/main:data/curated.sql`),
never from the local `jobs.db`, which is always behind. Never build from the
local DB and push.** Full detail and history in `plan.md`.

| | |
|---|---:|
| Published jobs / companies with listings | **1,116 / 85** |
| Company records (258 with no jobs — platform pages) | **467** |
| This run's time against a 120-min cap | **1h10m7s** |
| Normalise backlog (drainable) | **0** |
| Published jobs never link-checked | **313** ↑ |
| Published jobs with no category | **19** |
| Companies with the platform content floor | **37** |

- **Repos.** `sa-remote-jobs` (public) = `site-output/` → Cloudflare on push to
  `master`. `sa-remote-jobs-pipeline` (**private**) = code + `data/curated.sql`;
  private because that dump is the whole curated database. The asset is the
  data, not the code.
- **`33517113733` confirmed live and verified 2026-09-01**, not just
  triggered: link-check retune works (63 checked, 60 alive/1 dead/2
  unreachable — pipeline-traps §4 closed), students guide and Lemon.io page
  both return 200 with correct titles on direct fetch, normalise backlog
  drained to 0. **Never-link-checked count rising to 313 is expected, not a
  regression** — the checker spends a fixed nightly budget against a backlog
  that also grows as new jobs publish; see plan.md footnote.
- **Two more runs followed the same afternoon**: `33522920913`
  (workflow_dispatch, no new commit — nothing had changed) and `33525412012`
  (schedule, in progress when this was last read). **Re-check `data/runs.md`
  once that one lands** rather than trusting this table indefinitely.
- `8bf7be7`'s live-verification and the push-race fix (`d37f43b`) are fully
  resolved; detail lives in git history and pipeline-traps §8, not worth a
  STATE line anymore.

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

Reconciled 2026-09-01, end of session; verification pass the same afternoon
folded the link-check retune and the students guide out to pipeline-traps §4
and plan.md (both confirmed live). A second pass shipped the `worth_storing()`
description check (`SA_TERMS` only, `GLOBAL_TERMS` unchanged — full finding
in pipeline-traps §5) — **confirmed working 09-01 on run `33530614139`**:
`workable_search` stored rose 1 → 17 against the same-day pre-fix baseline
(1995 fetched | 1 stored | 1090 unchanged), `unchanged` barely moved
(1090→1092), normalise backlog still drained to 0, whole run finished in
51m58s against the 120-min cap. No sign of the 08-22 deadlock shape.
A third pass folded the old items 2 and 14 out: schema.md's
`directApply`/`employmentType`/`baseSalary`/duplicate-description findings were
all already resolved in code (confirmed live), and `BreadcrumbList` — the one
real gap, on the 8 platform-category pages and 4 guide pages, 0/8 and 0/4, not
the "category-slug pages" the old wording named — is now fixed and confirmed rendering one well-formed block per page in a local
build (`1695c83`, pushed) — **not yet deployed**, a `--build-only` run
(`33532963783`) is queued behind an already-running full run (`33530614139`)
to confirm both this and the `worth_storing()` fix live; neither had
finished as of this reconciliation. A fourth pass closed item 2 (HireSava
checked, decided page-only, `f683075`) and is mid-way through item 4: H-2
and an M-1 pilot (Somewhere) are coded and smoke-tested locally but **not
yet committed** — a real screenshot is still needed before this counts as
done. **Detail for every item is in `plan.md`.** Wellington's steer,
2026-08-30: **traffic acquisition ahead of housekeeping.**

**`paid online surveys south africa`** (1,900/mo, KD 0) stays open as a
supply gap, not a content one — zero survey platforms researched, deferred
by choice this session.

1. **`lastmod` still carries no signal — the 08-25 fix didn't fix it.**
   Root cause and why a real fix is a separate, bigger job: pipeline-traps §6.
   Deliberately not attempted 2026-09-01.
2. **Companies still lacking the platform content floor. NOT a traffic play** — 13 of the pre-09-01 floored platforms return no Google Ads data at all (AfterQuery, AmazingTalker, Arc.dev, Braintrust, Contra, Mercor, Micro1, Mindrift, Testbirds, Toptal, Turing, Verbling, Welo Data - every AI-training platform the site leaned on). Floors still earn their keep for a reader already on the site; they do not bring one. Rank this work accordingly. **Lemon.io resolved 2026-09-01** (excluded, confirmed live) — no longer on the research list. Refused on evidence,
   do not re-research without new evidence: Ethos, Vetto, SupportYourApp, Staff
   Scout, Scalesource. **Never set `platform_category` speculatively. HireSava
   resolved 2026-09-01** — checked every remaining un-floored, non-refused
   candidate in the DB (there was exactly one) and it doesn't fit any existing
   category by kind or by definition; Wellington decided page-only, no new
   category. Detail in plan.md. **This item currently has no open candidates
   left** — re-check only if a new company enters `companies` with
   `platform_category IS NULL`.
3. **Referral codes on all outbound links.** 2 of 37 floored platforms carry one.
4. **Content findings**, from `seo/findings/content.md`. Demote the
   employer-facing pitch quote (Somewhere's "~$18,000 USD/year") out of
   top-of-page prose into the "What it pays" footnote on individual company
   pages — distinct from the `/companies/` index title fix already shipped
   08-31, and still the 08-30 report's own step 5. Add a 1-2 sentence
   plain-language "Bottom line" lead per Q&A block on the 36 floored pages for
   the ESL entry-level reader — additive, the evidence-dense caveats stay.
   Screenshot-check the "Checked against" heading isn't rendering with no
   date/source attached (may be a text-extraction artefact, not a real bug —
   confirm before touching code). Lower priority: consider
   paginating/lazy-loading Somewhere's 430-card job grid past the first 20-30
   roles — a DOM-size question, distinct from page byte-weight, which is
   already fine.
5. **Re-run the ranked-keyword baseline in early October.** DataForSEO Labs found **zero** keywords where the domain ranks in South Africa on 2026-08-31, with the site about a week old. Expected, not a verdict - but it is the number everything else is measured against.
6. **Re-inspect the six pages indexing was requested on**, ~1 week after 09-01.
    Four were submitted and confirmed; hire-hangar and hire-overseas went to
    Wellington and are **unconfirmed**.
7. **WELLINGTON: Bing Webmaster Tools**, ~15 min. Last open Phase 0 item. Also
    the most direct lever on Cherry Assistant/Somewhere's ranking gap — both
    pages are indexed and well-optimised already (a truncated meta description
    was found and fixed 09-01) but sit at position 20-48 or worse purely for
    lack of backlink authority. No content fix reaches that.
8. **WELLINGTON: Facebook groups** — the fastest realistic traffic on a young
    domain with no backlinks.
9. **GEO findings**, from `seo/findings/geo.md`. Add a visible "Checked
    against [Platform] on [date]" line + `dateModified` on the 36 floored
    platform pages — reuses the existing `verified_at`/`open_roles_checked_at`
    fields, wires into the FAQPage/company schema that already exists.
    `llms.txt`/`llms-full.txt`: cheap insurance, reuses DB fields already in
    the build — but do not let it jump the queue ahead of Bing Webmaster Tools
    or Facebook groups above, which are what actually move the impressions
    number.
10. **Guide 4.** Topics ranked in plan.md 6.8. **Check new prose against the DB**
    — two of guide 3's claims were false on review. (Distinct from the
    students guide shipped 09-01 — that filled a different, keyword-driven gap.)
11. **Tier-C long tail.** `noindex` on 0 of 115 live company pages; the audit measured **51** qualifying and the mechanism already exists at `build_site.py:749`. Detail in plan.md.
12. **`backfill_platforms.py` merges rather than replaces `evidence_urls`**, so
    a source URL that dies after being cited is **never retired automatically**.
    Found when Remote Raven's row was still citing a 410'd posting; fixed for
    that row by hand, but the behaviour is unchanged and will zombie any other
    evidence URL that later dies. **This is a Rule 6 problem** — the site cites
    evidence that no longer exists.
13. **Sitemap findings**, from `seo/findings/sitemap.md`. Split
    `/sitemap.xml` into a `sitemapindex` (core/companies/categories/guides/jobs)
    — diagnostic hygiene so GSC's per-sitemap coverage can separate the 158
    durable URLs from the 1,057 churning job pages; explicitly not a proven fix
    for the indexing gap on its own, so it sits below the traffic items above.
    Drop or fix `<priority>` — Google ignores it, and job pages/company pages
    currently share the same value despite one being permanent and the other
    21-day. Re-run the 67-URL live health check that failed at the transport
    layer in the 08-30 pass — no usable 404/redirect data exists yet.
14. **Older card styles** on `/companies/`, `/agencies/`, the guides.
15. **`update_pipeline.py` never commits the code repo**, so `data/curated.sql`
    regenerates each run and sits uncommitted. Wellington has not decided whether
    an unattended job should push to his repo.
16. **Phase 5.6 visible breadcrumbs and 5.7 "similar roles"** (JSON-LD
    breadcrumbs confirmed full coverage 09-01: 117/117 companies, 1121/1121
    jobs, 7/7 categories, 8/8 platform-category, 4/4 guides).
17. **Small:** 92 orphan jobs; 8 of 1,116 published jobs get no `JobPosting`
    markup (description under 300 chars — correct); rasterised icons have opaque
    white corners (**`apple-touch-icon.png` must STAY opaque**); one published
    row still on the legacy source `lever.co/lionbridge` that should have aged
    out by 01 September and has not.
