# NORMALISER GENERALISATION — SPEC FOR HERMES
# Author: Claude (architect). Date: 2026-08-13.
# Verified against data/jobs.db and normalise_virtuhire.py before writing.
# Read with CLAUDE.md. Do not start until §0 is agreed with Wellington.

---

## WHAT IS ALREADY TRUE (verified, do not redo)

- `raw_jobs` holds **959** rows at `source='workable_search'`. Every one has
  `workplace: "remote"` — checked, no exceptions. The scrape-time guard works.
- `companies` is now **123 rows, 123 with a domain, 102 with a logo URL**
  (was 0/50 populated this morning). `scrape_workable_search.py` creates and
  enriches these, so the normaliser does **not** need to invent company rows —
  it looks them up.
- **`normalise_virtuhire.py` already handles workplace correctly.** Lines
  223-238 derive `workplace_type` from the structured source fields and
  explicitly never trust the LLM for it; line 243 sets
  `publishable = eligible and workplace_type == "remote"`. That logic is
  already source-agnostic and reads the same `workplace` key the new payloads
  carry. **Leave it alone.** Hermes' point 3 is done.

Note for the record: that guard is why CORRECTION_BRIEF Fix 1 looks half-done.
The guard exists, but the 18 on-site VirtuHire jobs were normalised *before* it
landed, so they are still `is_published=1`. They need the one-line unpublish,
separately from this work.

---

## 0. DECISION REQUIRED BEFORE ANY SPEND

### 0a. Do not normalise all 959. Normalise 560.

Measured across the 959 stored payloads:

| Bucket | Count | Action |
|---|---|---|
| Mentions South Africa or an SA city | 343 | normalise |
| No SA, but worldwide/anywhere/EMEA wording | 217 | normalise |
| **Neither** | **399** | **skip** |
| (of which, mention LATAM explicitly) | 175 | skip |

The 399 contain no SA reference and no worldwide wording. There is no verbatim
quote in them that could support an eligibility finding, so the normaliser can
only return `unknown`, and `unknown` never publishes. Sending them to DeepSeek
buys nothing.

**This is a cost filter on what we show the model, not an eligibility
decision.** It is the same class of decision as the scraper's remote-only gate.
RULES §1 is intact: the LLM still sets `sa_eligibility`, still with a verbatim
quote, for every job it sees.

Cost at Wellington's measured rate (~R0.74/163 jobs): **560 jobs is about R2.50.**
All 959 would be about R4.35. The saving is small; the real reason to filter is
that 399 junk rows pollute the review list and the rejection stats.

### 0b. Remote Raven is 188 jobs. That is a curation question, not a bug.

Company concentration in the new source:

| Company | Jobs | SA-mentioning |
|---|---|---|
| Remote Raven | 188 | 24 |
| Remote Talent LATAM | 105 | 0 |
| Remote Recruitment | 86 | 86 |
| Blew & Associates, P.A. | 38 | - |
| Remote Talent Cloud | 35 | - |

VirtuHire, the flagship, has 101 published. **Remote Raven alone would become
the largest company on the site at 188**, and only 24 of those mention South
Africa. Remote Talent LATAM is 105 jobs with zero SA mentions — it is a Latin
America agency that the query terms dragged in.

The §0a filter removes most of this automatically (Remote Talent LATAM drops to
0). But Wellington should decide whether a single VA agency is allowed to
outweigh VirtuHire on the company directory. Options: let it in, cap per
company, or leave Remote Raven unpublished pending review.

### 0c. The 86 `.co.za` flags are NOT automatic exclusions

Decision 3 excludes SA-domestic employers because they pay rand. But Remote
Recruitment is an SA-registered agency placing people with **foreign** clients —
which is exactly VirtuHire's model, and VirtuHire is the flagship. A `.co.za`
domain alone does not mean rand. Leave them for the normaliser and Wellington's
review; do not bulk-exclude on domain.

---

## 1. THE FOUR CHANGES

Rename to `normalise_jobs.py` (it is no longer VirtuHire-specific). Keep
`normalise_virtuhire.py` as a thin wrapper calling it with `--source virtuhire`
so `update_pipeline.py` does not break.

### 1a. Parameterise the source

Line ~300 currently:

```python
"WHERE source='virtuhire' AND (normalised_hash IS NULL OR normalised_hash != content_hash)"
```

Becomes a bound parameter driven by `--source`. Default `virtuhire` so existing
behaviour is unchanged if called bare.

Add `--limit N` so a 50-job trial run is possible before committing the full spend.

### 1b. Per-job company mapping

Delete the single hardcoded lookup at lines ~281-289 and the
`job["company_id"] = company_id` assignment at line ~331.

Per job:

```python
name = (raw_data.get("company") or {}).get("title", "").strip()
cslug = slugify(name)
row = db.execute("SELECT id FROM companies WHERE slug=?", (cslug,)).fetchone()
```

The scraper already created these rows with the identical `slugify` rule, so
this is a lookup, not an insert, in the normal case. If a row is genuinely
missing, insert it with `kind='employer'` and the payload's `website`/`image`.

**Use the same `slugify` function in both files.** If the two implementations
drift, every lookup misses and you silently create duplicate companies.

For `source='virtuhire'` the payload has no `company` object — fall back to the
existing VirtuHire company. Do not regress the flagship.

### 1c. Slug scheme

Line ~247 currently hardcodes the company name:

```python
"slug": slugify(f"{parsed['title']}-virtuhire-{source_uid[:6]}")
```

Becomes `slugify(f"{parsed['title']}-{cslug}-{source_uid[:6]}")`.

`jobs.slug` is UNIQUE. The 6-char uid suffix carries the uniqueness, but
Workable ids are UUIDs — `source_uid[:6]` gives ~16.7M values, and at 959 rows
the birthday-collision probability is small but not zero. **Handle the
IntegrityError**: on collision, extend to `source_uid[:12]` and retry. Do not
let one collision abort the run.

Existing VirtuHire slugs must not change — they are live URLs with JSON-LD on
them. For `source='virtuhire'`, `cslug` resolves to `virtuhire`, so the scheme
produces byte-identical slugs. **Verify that before running: dump 5 existing
VirtuHire slugs, run with `--limit 5 --dry-run`, confirm they match.**

### 1d. Nothing else

Do not touch the DeepSeek prompt, the verbatim-quote validator, the workplace
guard, or the publish gate.

---

## 2. ORDER OF WORK

1. Back up `data/jobs.db` to `data/jobs.db.<ISO>.bak`
2. Write `normalise_jobs.py`; keep `normalise_virtuhire.py` as a wrapper
3. `--source virtuhire --limit 5 --dry-run` — confirm slugs byte-identical to live
4. `--source workable_search --limit 50` — real trial, report the numbers in §3
5. Stop. Wellington reviews the 50 before the remaining ~510 are spent.

---

## 3. REPORT BACK WITH

- Rows attempted, normalised, rejected — and the rejection reasons grouped
- How many rejected specifically by the **verbatim-quote** check
- Eligibility distribution: explicit / global / unknown / excluded
- How many came out `publishable` (eligible AND remote)
- Distinct companies created vs looked up (looked-up should dominate; if
  creates dominate, the two `slugify` functions have drifted — stop and say so)
- Any slug collisions hit, and whether the retry handled them
- **Anything you could not do, and why**

Do not describe a step as complete unless it is. Do not lower a threshold to
raise the publish count.
