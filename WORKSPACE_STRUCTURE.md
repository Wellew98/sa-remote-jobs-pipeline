# WORKSPACE CLEANUP — 2026-08-18

## Summary of Changes

**Deleted:**
- `recovery-codes.txt` (security risk — never commit actual secrets)

**Archived to `archive/legacy/`** (superseded, do not extend):
- `normaliser.py` — old, replaced by `normalise_jobs.py`
- `scrapers.py` — old, replaced by individual `scrape_*.py` files
- `worldwide_companies.json` — legacy data
- `probe_logos.py` — old, replaced by `fetch_logos.py`
- `jobs_data.json` — legacy, see CLAUDE.md
- `jobs_data.json.2026-08-11.bak` — backup of legacy

**Archived to `archive/utilities/`** (active but supplementary, not in main pipeline):
- `init_db.py` — database initialization (reference only)
- `gen_review_list.py` — generates markdown review list (manual utility)

**Archived to `archive/generated/`** (output files, not source):
- `logo_probe.json` — regenerable logo probing output
- `review/` — dated review outputs (reference)

**Note:** `remoteintech-companies/` (a clone of a public third-party repo with its own `.git`, legacy per CLAUDE.md) lives only at `archive/remoteintech-companies/` now — 2026-08-18's cleanup left a stray empty `.git` skeleton at root too, which has since been deleted. Still gitignored either way, so nothing was ever committed.

---

## Current Workspace Structure (Clean)

**2026-08-19: all `.py` moved into `scripts/`.** Root now holds only the `.md`
docs Wellington reads, plus `.env`, `run_update.bat`, `data/`, `site-output/`,
`logs/`. Every script below lives at `scripts/<name>`, not root. Each script
resolves `data/jobs.db` and `site-output/` via `__file__`-relative paths that
climb one directory (`scripts/` → project root), so they still work run from
anywhere — but if you add a new script, follow the same pattern (see any file
in `scripts/` for the idiom) or it'll write to `scripts/data/` by mistake.

### `scripts/`: Production Code

**Site generation & building:**
- `build_site.py` — Reads SQLite, generates static HTML, link-health gate inside
- `dump_db.py` — Snapshots the curated tables to `data/schema.sql` + `data/curated.sql`. Pipeline step 4b, so it cannot go stale. `python scripts/dump_db.py --restore` rebuilds `data/jobs.db` from those two files.

**Scrapers (data collection):**
- `scrape_workable_search.py` — **Supply engine** (Workable public cross-customer search)
- `scrape_virtuhire.py` — Reference scraper (single Workable board example)
- `scrape_mercor.py` — Mercor-specific scraper
- `micro1_scraper.py` — Micro1-specific scraper

**Normalisation (LLM processing):**
- `normalise_jobs.py` — Core DeepSeek normaliser (source-generic: `--source`/`--limit`/`--dry-run`)
- `normalise_virtuhire.py` — Thin wrapper calling normalise_jobs.py

**Classification & enrichment:**
- `dedupe_jobs.py` — dedupes Workable reposts (same job, multiple IDs); wired into `update_pipeline.py` step 2b — must live in `scripts/`, not archive
- `classify_categories.py` — 8-bucket taxonomy classifier
- `fetch_logos.py` — Automatic logo fetching + caching
- `guides_content.py` — Blog post definitions (POSTS list)
- `discover_ats.py` — ATS board discovery probe (22% hit rate, use with caution)

**Automation & coordination:**
- `update_pipeline.py` — End-to-end daily run (scrape → normalise → classify → logo → build → git push)

### Root: entry point + docs
- `run_update.bat` — Windows Task Scheduler entry point (scheduled daily at 08:00), calls `scripts\update_pipeline.py`

### Configuration & Secrets
- `.env` — DeepSeek API key (gitignored, never committed)
- `.gitignore` — Excludes secrets, database binary, git submodules

### Documentation (Single source of truth)
- **`MASTER_PLAN.md`** — Consolidated master plan (read this for project direction)
- **`CLAUDE.md`** — Current verified state (update after major runs; numbers verified 2026-08-18)
- **`Remote hiring comps.md`** — Wellington's own hand-curated priority list of companies to pursue. Primary sourcing input, not archive material.
- `COMPANIES_TIER_A.md` — Claude's research verifying a subset of that list (RAY AI, Somewhere, Assist World) plus VirtuHire and further leads. Sourcing priority input, not just company-metadata content.
- `AGENTS.md` — Wellington's requirements and working style

### Data
- `data/jobs.db` — SQLite source of truth (jobs, companies, relationships)
- `data/jobs.db.*.bak` — Backups before major operations
- `data/r4a_companies.txt` — Remote4Africa company names (lead source, 364 names)
- `data/ats_candidates.csv` — Discovered ATS boards (85 found, ranked by sa_mentions)
- `data/schema.sql` — Complete database schema. Written by `scripts/dump_db.py`
- `data/curated.sql` — Text SQL of the curated tables (companies, specialties, jobs, job_countries, job_skills) for git versioning. `raw_jobs` is excluded: it is a re-derivable scraper cache. **This pair is the only versioned copy of the normalised layer, because `data/jobs.db` is gitignored binary.**

### Build Output
- `site-output/` — Generated static HTML (deployed to Cloudflare Pages, its own git repo)
- `logs/` — Daily run logs (gitignored)

### Generated/Runtime
- `__pycache__/` — Python cache (gitignored)

### Ignored (legacy, per .gitignore)
- `remoteintech-companies/` — Clone of public third-party repo with its own .git (not committed)

---

## Archive Structure (Reference & Legacy)

### `archive/legacy/` — Superseded code, do not extend
| File | Reason |
|---|---|
| normaliser.py | Replaced by normalise_jobs.py |
| scrapers.py | Replaced by individual scrape_*.py |
| worldwide_companies.json | Legacy data file |
| probe_logos.py | Replaced by fetch_logos.py |
| jobs_data.json | Legacy; use data/jobs.db instead |
| jobs_data.json.2026-08-11.bak | Backup of legacy |

### `archive/utilities/` — Active helper scripts (not in main pipeline)
| File | Purpose |
|---|---|
| init_db.py | Database initialization (reference; pipeline handles this) |
| gen_review_list.py | Generates markdown review list from jobs table |

### `archive/generated/` — Output files (regenerable)
| Item | Note |
|---|---|
| logo_probe.json | Logo probing results (regenerable) |
| review/ | Dated review outputs (2026-08-12-virtuhire.md, etc.) |

### `archive/old-plans/` — Historic planning docs (pre-consolidation)
Contains: BUILD_PLAN.md, HERMES_BRIEF.md, PROJECT.md, SOURCING_RESEARCH.md, etc.

### `archive/old-scrapers/` — Historic scraper experiments
Contains: adzuna_scraper.py, backfill.py, parse_remowork.py, etc. (not part of current pipeline)

### `archive/research-inputs/` — Historical research data
Contains: keyword_research_raw.json, accountants.html, extracted_images/, etc.

### `archive/superseded/` — Fully superseded planning documents (replaced by MASTER_PLAN.md)
| Document | Consolidated into |
|---|---|
| BUILD_PLAN_V2.md | MASTER_PLAN.md §1-3 |
| SPEC_V3_CURATED.md | MASTER_PLAN.md §2, 4 |
| RESTRUCTURE_SPEC.md | MASTER_PLAN.md §3 (URL map) |
| STRATEGY_REVIEW.md | MASTER_PLAN.md §7-9 |
| REMOWORK_TEARDOWN.md | Reference material (competitive analysis) |
| REMOTE4AFRICA_TEARDOWN.md | Reference material (competitive analysis) |

### `archive/superseded-handoffs/` — Old handoff/transition docs (deprecated approach)

---

## How to Use This Cleaned Workspace

1. **For project direction:** Read `MASTER_PLAN.md` (single source of truth)
2. **For current state:** Read `CLAUDE.md` (20-30 top lines for verified counts)
3. **For daily work:** Run `python update_pipeline.py` or trust Windows Task Scheduler (08:00)
4. **For company research:** Use `COMPANIES_TIER_A.md` as input for Priority 2 task
5. **For legacy context:** Check `archive/superseded/` if you need old planning rationale
6. **For debugging:** Utility scripts in `archive/utilities/` may help

---

## Security Notes

- **No secrets in git.** Recovery codes, API keys, etc. belong in `.env` (gitignored).
- **`remoteintech-companies/` is gitlinked.** Its `.git` is a submodule issue; leaving it in .gitignore rather than committing.
- **Check before pushing:** `git status` should show mostly source code, not generated files.

---

## Next Steps

(From MASTER_PLAN.md Priority 1–2)

1. Wellington: Email 3 agencies (VirtuHire, Somewhere, RAY AI) → candidate referral rates
2. Wellington: Read 9 platform referral terms → document payment rates
3. Claude: Research top 5 companies (Tier A) → company descriptions + SA evidence
4. Hermes: Fix data integrity issues (Fixes 2–5 from MASTER_PLAN.md)
5. Hermes: Integrate company pages into build pipeline

---

## Change Log

| Date | Change |
|---|---|
| 2026-08-19 | Moved every active `.py` from root into `scripts/` so root holds only the `.md` docs Wellington reads. Fixed `__file__`-relative `data/jobs.db` and `site-output/` resolution in each moved script (now climbs one extra directory), and updated `run_update.bat` to call `scripts\update_pipeline.py`. Verified with a full local `python scripts/build_site.py` run. |
| 2026-08-18 | Cleaned workspace: deleted recovery-codes.txt, archived legacy code, utilities, and generated files. Created this documentation. |
| 2026-08-18 | Consolidated 7 planning documents into MASTER_PLAN.md. |
| 2026-08-18 | Correction: dedupe_jobs.py was archived but update_pipeline.py step 2b still called it from root — the check silently no-op'd, killing the dedupe safety net every run. Restored to root. Also deleted a stray empty remoteintech-companies/.git skeleton left at root after the real copy moved to archive/. |

