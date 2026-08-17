# CORRECTION BRIEF — POST-PIPELINE AUDIT
# Author: Claude (architect). Executor: Hermes. Date: 2026-08-12.
# Audit performed against data/jobs.db and the live site.
# Read alongside README.md and SPEC_V3_CURATED.md.

---

## FIRST: WHAT YOU GOT RIGHT

Stated plainly because the rest of this document is corrections, and the
corrections are smaller than the win.

- **The VirtuHire pipeline works end to end.** 100 published jobs, mean
  description 1,817 characters, DeepSeek-normalised, live, with JobPosting
  JSON-LD serving correctly on the pages that clear the 300-character gate.
  I verified the schema on three VirtuHire pages myself. It is there.
- The Workable two-step (widget endpoint for listings, per-job endpoint for
  full descriptions) is the right pattern and is now the reference.
- Anchorage purged: 0 remaining. SA-domestic employers purged.
- Rule checks pass: 0 published `unknown`/`excluded`, 0 published without
  evidence.
- `job_skills` (1,002) and `job_countries` (107) are populated — these were
  empty last time.
- Sitemap (215 URLs), robots.txt, and a real 404 all live. The soft-404
  problem is fixed.
- Disabling v4 thinking mode was the right call and the cost figures bear it out.

**One correction to my own earlier report:** I initially said no job page
carried JSON-LD. That was wrong — I sampled Vetto and Micro1 pages, whose
descriptions (88 and 35 characters) correctly fail your >300 gate. The gate is
working as specified. My check was bad, not your build.

---

## THE PROBLEM IN ONE LINE

The VirtuHire pipeline is sound. The old thin sources were then poured back in
around it, and the eligibility classifier is running loose on everything that
is not VirtuHire.

All three defects below sit in the ~108 non-VirtuHire published jobs.

---

## FIX 1 — UNPUBLISH THE 18 ON-SITE JOBS (do this first, it is one query)

18 published jobs are **office-based roles in South Africa**. Examples:

- "Software Engineer" — LOCATION: Centurion, South Africa (On-site)
- "Sales Closer - Onsite CPT" — Cape Town (On-site)
- "Signal Processing Specialist: Radar Warning Systems" — Centurion (On-site)
- "Contact Center Manager" — Johannesburg (On-site)

These are rand-paying office jobs on a remote job board. `SPEC_V3_CURATED.md`
§1 excludes them explicitly: they are already on PNet and Careers24, and we add
nothing.

**Exact IDs:**
```
170,179,180,184,197,200,204,208,209,212,214,223,258,260,263,265,267,268
```

Set `is_published = 0` on those. Back up `data/jobs.db` first.

**Then add a permanent guard to the normaliser:** a posting whose location or
workplace type indicates on-site, hybrid, or a named office must never be
published, regardless of `sa_eligibility`. Add a `workplace_type` field
(`remote` / `hybrid` / `onsite` / `unknown`) and publish only `remote`.

**Acceptance:** `SELECT COUNT(*) FROM jobs WHERE is_published=1 AND
(sa_evidence LIKE '%n-site%' OR title LIKE '%nsite%')` returns 0.

---

## FIX 2 — THE `global` BUCKET IS NOT BEING ENFORCED

Of 108 published `global` jobs, **83 rest on three words or fewer of evidence**:

| Evidence | Count |
|---|---|
| `Remote (Global)` | 39 |
| `South Africa` | 26 |
| `Remote` | 11 |
| `Johannesburg, Gauteng` | 3 |
| `Lagos, Nigeria` | 2 |

The spec says, verbatim: *"If the posting simply says 'Remote' with no further
detail, that is 'unknown', not 'global'."* Eleven jobs are published on the
evidence string `Remote`. That is the rule being ignored.

Two separate defects here:

**(a) Bare location strings are not evidence of eligibility.** `Remote`,
`Remote (Global)` and `Lagos, Nigeria` do not establish that a South African
may apply. These must become `unknown` and unpublish.

**(b) 46 jobs whose evidence contains "South Africa" are classified `global`
instead of `explicit`.** If the text names South Africa, that is `explicit` by
definition. The classifier is inconsistent with its own rules.

**Fix:** re-run normalisation over all published non-VirtuHire jobs with the
`global` definition enforced. Reject at validation time — do not repair in code:

- `global` requires evidence containing an explicit worldwide/anywhere
  statement. A bare location string is not that.
- If evidence names South Africa or Africa → `explicit`, not `global`.
- Evidence of fewer than 4 words → `unknown`, unpublish.

---

## FIX 3 — MAKE THE VERBATIM CHECK BLOCKING

110 of 208 published `sa_evidence` values do **not** appear as literal
substrings of their source payload.

Most are benign — the model assembled composites from structured fields, e.g.
`LOCATION: , South Africa (Remote)`, where the empty city is the giveaway. But
the guard that would catch a genuine invention is currently advisory, not
enforcing. That guard is the only thing standing between us and a repeat of
`sa_evidence` reading "United States".

**Fix:** whitespace-normalised substring check against the raw payload, run at
insert time. If the quote is not present, reject the record and log it. Do not
publish it and do not attempt to repair the quote.

Where the source is structured JSON rather than prose, the model should quote a
single field value verbatim (e.g. `Centurion, South Africa`) rather than build
a composite sentence. Adjust the prompt accordingly.

---

## FIX 4 — THE THIN SOURCES PROBABLY CANNOT BE SAVED

Mean description length among published non-VirtuHire jobs:

| Source | n | mean chars |
|---|---|---|
| adzuna.co.za | 19 | 200 |
| micro1.ai | 16 | **35** |
| mercor.com | 16 | **56** |
| greenhouse.io/alxafrica | 15 | 480 |
| micro1.ai (referral) | 10 | **33** |
| vetto.ai | 4 | 88 |
| braintrust.com | 4 | 69 |
| afterquery.com | 3 | 55 |

**You cannot determine SA eligibility from 35 characters.** No prompt fixes
this — the information was never captured. Re-normalising these would produce
confident-looking output derived from nothing, which is worse than leaving them
alone because it launders a guess into an evidence field.

Three options, in order of preference:

1. **Re-scrape at source with full payloads.** Micro1, Mercor, Vetto and
   AfterQuery all have public pages. Apply the VirtuHire two-step pattern:
   listing endpoint, then per-item page for the full description. This is the
   right fix and it is the same code you already wrote.
2. **Keep them unpublished** until re-scraped. The board drops to roughly 100
   VirtuHire jobs plus ALX/INFUSE. That is a smaller, honest board.
3. Do not publish them with thin descriptions and inferred eligibility.

Note these are the referral-bearing sources, so they matter commercially. That
is an argument for option 1, not for lowering the bar.

---

## ORDER OF WORK

1. Back up `data/jobs.db` to `data/jobs.db.<ISO>.bak`
2. Unpublish the 18 on-site IDs
3. Add `workplace_type` and the on-site publishing guard
4. Make the verbatim check blocking
5. Re-normalise published non-VirtuHire jobs with `global` enforced
6. Re-scrape Micro1, Mercor, Vetto, AfterQuery with full payloads
7. Rebuild, HEAD-check every apply URL, deploy
8. Report the before/after eligibility distribution

---

## REPORT BACK WITH

- Published count before and after
- Eligibility distribution before and after
- How many jobs the blocking verbatim check rejected
- Which sources you re-scraped and the new mean description length
- **Anything you could not do, and why**

Do not describe a step as complete unless it is. If a source cannot be
re-scraped, say so and leave those jobs unpublished.

---

## WHAT NOT TO DO

- Do not lower any threshold to keep the job count up. A 100-job honest board
  beats a 208-job board with 18 office jobs and 83 guesses in it.
- Do not repair a failed evidence quote in code. Reject it.
- Do not add new companies until these fixes land.
- Do not touch the VirtuHire jobs. They are correct.
