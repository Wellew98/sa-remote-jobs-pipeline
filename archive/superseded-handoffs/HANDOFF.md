# HANDOFF.md — 2026-08-13 (night session)
# Handoff from Hermes to the next agent (Claude). Read CLAUDE.md first.
# This supersedes the previous HANDOFF.md. CLAUDE.md is current and includes
# the new data quirks (Workable search dupes, HEAD-404/GET-200, normalise_jobs).

## WHAT HAPPENED THIS SESSION

### 1. scrape_workable_search.py ran — the new supply engine is live

- Workable's PUBLIC cross-customer search API (`jobs.workable.com/api/v1/jobs?query=...`),
  5 queries, cursor pagination via `pageToken` (page/offset params are silently ignored).
- 1,729 unique jobs seen; 502 on-site + 268 hybrid dropped at scrape time (RULE 3).
- 959 remote rows stored in raw_jobs (source='workable_search'), median description
  2,875 chars — full payloads, no second fetch needed.
- 109 companies created/enriched (domain + logo_url now populated for the first time).

### 2. normalise_jobs.py — normaliser generalised (NORMALISER_GENERALISATION.md executed)

- `normalise_jobs.py` is the real normaliser: `--source`, `--limit`, `--dry-run`,
  `--no-prefilter-for SLUG` args. `normalise_virtuhire.py` is now a thin wrapper.
- Per-job company lookup uses `scrape_workable_search.slugify` IMPORTED directly
  (the two slugify implementations had drifted — lookups would have silently
  missed and created duplicate companies).
- Job slugs: legacy rule with lowercased uid → 5 VirtuHire sample slugs verified
  byte-identical to live URLs before the batch ran.
- §0a prefilter: rows with no SA/worldwide wording are skipped (they can only
  normalise to unknown). 375-215 skipped depending on Remote Raven bypass.
- SQLite threading fix: worker threads open their own connection.
- INSERT placeholder bug (23 vs 22) fixed.

### 3. Wellington's decisions (§0)

- **0a:** normalise 560, not 959. AGREED by default (Wellington was away; the
  conservative reading). The 399 no-signal rows were skipped.
- **0b: Remote Raven — "include remote raven all jobs for sa".** All 186 Remote
  Raven rows normalised via `--no-prefilter-for remote-raven`. Outcome: 15
  published (explicit SA), 23 unknown, 148 excluded by the rules.
- **0c:** .co.za companies went through the normaliser normally. Remote
  Recruitment (SA-registered, foreign clients — VirtuHire's model) is now the
  second-biggest company at ~81 jobs.

### 4. Full batch results

- 50-job trial first (per spec §2): 42 ok / 8 rejected, 15 publishable.
- Full batch: 702 attempted, 632 succeeded, 70 rejected
  (40 verbatim-quote failures, 15 JSON parse, 13 other validation, 2 request errors).
- Eligibility: explicit 213 / global 20 / unknown 57 / excluded 342.
- Cost: $0.28 for the whole batch.

### 5. DUPLICATE FLOOD — the big find, and the dedupe

Workable's search API returns the SAME job under MULTIPLE IDs (reposts per
region/team). The batch produced 34 duplicate groups (same company + same
normalised title): 111 excess rows. Worst: Autism Parenting Magazine listed
"B2B Advertising Sales and Account Manager" 20 times.

- Dedupe: same company + same normalised title → keep newest posted_at,
  unpublish the rest. 417 → 306 → 301 published.
- **NOT YET AUTOMATED.** Dedupe must run after every workable_search
  normalisation until it's built into the pipeline. This is the top follow-up.

### 6. Dead links caught and unpublished this session (5 total)

- ALX: Financial Controller (8090927), Learning Scientist (8083202),
  Mid Multimedia Designer (7267793) — greenhouse 404s.
- INFUSE: Instructional Designer (4706993005), B2B Content Writer (4707600005) —
  greenhouse 404s. INFUSE's greenhouse links keep dying; watch them.

### 7. link-health GET fallback (build_site.py)

`jobs.workable.com/view/...` returns 404 on HEAD but 200 on GET. The checker
now falls back to GET on HEAD 404/410/405/501. Without this, every
workable_search job page would silently drop from the build. (Mercor's
t.mercor.com had the same disease.)

### 8. Categories

144 new jobs classified (Admin 37, Sales 29, Finance 25, Support 15, Software
14, Marketing 11, Design 4, AI 0). 9 NULL no-fit remain (target <10 met).
1 transient network error on classification — re-runnable, it only processes
NULL rows.

## CURRENT SITE STATE (verified live, screenshots taken)

- **220 published jobs, 44 companies, 0 dead links**

### Remote Recruitment — PURGED 2026-08-13 night (Wellington's call, confirmed by evidence)

Wellington distrusted them; the evidence backed him. Their own homepage
remoterecruitment.co.za says "get paid in Rands to your South African bank
account" — Decision 3 (no rand-paying employers) applies. They also sell
$97/$57/$47 courses to job seekers ("8-Week Prompt to Profit"). All 85
Remote Recruitment jobs unpublished, company page removed. If they reappear
via a scrape, they must be excluded at source (they were the only .co.za
company in the published set).

- Top companies: VirtuHire 82, Micro1 26, Mercor 16, Remote Raven 14, ALX 11
- All previous fixes still hold: no on-site jobs (workplace_type guard),
  location strings clean, logos crisp, 30-day round-robin homepage preview.

## NEXT FOR CLAUDE

1. **Automate the dedupe** (highest priority — duplicates return on every
   workable_search normalisation). Suggested: dedupe check in normalise_jobs.py
   at insert time (same company_id + normalised title → update existing row
   instead of inserting, or mark is_published=0).
2. Company page content — still 0/14 (now 0/45) with description/sa_accepted/
   payment_methods. VirtuHire research in COMPANIES_TIER_A.md §4.
3. Grouped rendering for big company job lists (VirtuHire 82, Remote
   Recruitment 81 ungrouped).
4. CORRECTION_BRIEF Fix 2-4 still open: global-evidence enforcement, blocking
   verbatim check, thin-source re-scraping (Micro1/Mercor/Vetto/AfterQuery).
5. INFUSE greenhouse links are rotting — re-verify their whole job set.

## VERIFICATION CHECKLIST (before claiming done)

- Curl the live URL yourself; screenshot with a real browser
- site-output git log shows the Auto-update trail; Task Scheduler run at 08:00
- `python update_pipeline.py --skip-push` runs clean
- Dedupe check after any workable_search normalisation: same company + title
  groups must be 1 row each
