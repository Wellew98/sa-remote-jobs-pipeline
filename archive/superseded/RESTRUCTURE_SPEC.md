# RESTRUCTURE SPEC — INFORMATION ARCHITECTURE
# Author: Claude (architect). Executor: Hermes. Date: 2026-08-12.
# Status: AWAITING WELLINGTON'S SIGN-OFF ON §1 AND §4 BEFORE EXECUTION.
# Supersedes the flat file layout in site-output/. Read with CLAUDE.md.

---

## THE DECISION THAT DRIVES EVERYTHING

Wellington, 2026-08-12: *"the jobs are grouped under companies, not just an
overwhelming list of jobs."*

Companies are the spine. `/jobs/` still exists for scanning, but it is not the
primary way in. This matches decision #4 in CLAUDE.md — jobs expire, "this
company hires South Africans" stays true for years.

---

## 1. URL MAP

Directory URLs with trailing slashes. Cloudflare Pages serves `index.html` from
each directory, so `/companies/virtuhire/` is a real path, not a rewrite.

```
/                             Homepage. Companies lead, newest jobs beneath.
/companies/                   The directory. PRIMARY BROWSE.
/companies/{slug}/            Company profile + that company's open jobs.
/jobs/                        All published jobs, newest first. Secondary.
/jobs/{slug}/                 Individual job. Carries JobPosting JSON-LD.
/categories/{slug}/           Eight fixed categories. Cross-cutting filter.
/guides/                      Content hub. Currently empty — the blog gap.
/guides/{slug}/               Individual article.
/about/ /contact/ /faq/
/privacy/ /terms/ /disclaimer/
/404.html /robots.txt /sitemap.xml /_redirects /assets/
```

**Deleted outright:** `cities.html`, `city-cape-town.html`,
`city-johannesburg.html`, `city-remote-anywhere.html`.

Wellington's call, 2026-08-12: the job is remote, so the city is irrelevant to
whether a South African can do it. Twelve sibling doorway pages were already
301'd; keeping three was inconsistent.

**Redirects to add to `_redirects` (301, all of them):**

```
/jobs.html                    /jobs/
/categories.html              /categories/
/cities.html                  /jobs/
/city-cape-town.html          /jobs/
/city-johannesburg.html       /jobs/
/city-remote-anywhere.html    /jobs/
/category-ai-data-training.html    /categories/ai-data-training/
/category-customer-service.html    /categories/customer-support/
/category-design-creative.html     /categories/design-creative/
/category-finance-accounting.html  /categories/finance-accounting/
/category-it-development.html      /categories/software-it/
/category-marketing-sales.html     /categories/marketing-sales/
/category-remote-jobs.html         /jobs/
/about.html /contact.html /faq.html /disclaimer.html
/privacy-policy.html /terms-conditions.html   → their new directory paths
/jobs/{slug}.html             /jobs/{slug}/
```

The existing doorway redirects in `_redirects` currently point at
`/cities.html`, which will no longer exist. **Repoint all twelve to `/jobs/`.**
A 301 to a 404 is worse than no redirect.

---

## 2. THE STALE-FILE BUG — FIX BEFORE ANYTHING ELSE

`site-output/jobs/africa-regional-lead-stablecoin-solutions-anchorage.html`
exists on disk. Anchorage was purged from the database and is absent from
`sitemap.xml`. The page is still deployed and reachable.

`build_site.py` writes files but never removes pages for jobs that have been
unpublished or deleted. Every job ever published is still live as an orphan,
unlinked and unlisted but crawlable.

**Fix:** `build_site.py` must clear its output directory at the start of every
run, or diff and delete. Until it does, the restructure will leave 303 orphaned
files from the old naming alongside the new tree.

**Acceptance:** after a clean build, no HTML file exists in `site-output/` that
is not either in `sitemap.xml` or an intentional noindex page.

---

## 3. CATEGORY TAXONOMY — DATA FIX REQUIRED FIRST

Categories cannot ship in their current state.

- **92 of 208 published jobs have `specialty = NULL`** — 44% of the board
  appears on no category page at all.
- The remaining 116 are spread across **63 distinct values**, including
  "Joomla Development", "Artworker", "Amazon PPC", "Interview Coaching" and
  "Video Editing, Graphic Design, AI Content Generation" (one field, three
  trades). These are free-text LLM output, not a taxonomy.

**Fix: eight fixed buckets. A job belongs to exactly one.**

| Slug | Label |
|---|---|
| `ai-data-training` | AI & Data Training |
| `admin-virtual-assistance` | Admin & Virtual Assistance |
| `customer-support` | Customer Support |
| `sales-business-development` | Sales & Business Development |
| `marketing-content` | Marketing & Content |
| `finance-accounting` | Finance & Accounting |
| `software-it` | Software & IT |
| `design-creative` | Design & Creative |

Add a `category` column to `jobs` (the existing free-text `specialty` stays as
a subtitle — it is useful on the job page, just not as navigation).

Classify all 208 published jobs into exactly one bucket in a single DeepSeek
pass, same pattern as `normalise_virtuhire.py` — thinking disabled, JSON object
response, static system prompt for the cache. At ~R0.74 per 163 jobs this costs
under R1.

**Constraint:** the model returns one slug from the eight above, or `null`.
It may not invent a ninth. A job that genuinely fits none stays out of the
category pages rather than forcing a bad fit.

**Acceptance:** `SELECT COUNT(*) FROM jobs WHERE is_published=1 AND category IS
NULL` is under 10, and every value is one of the eight slugs.

---

## 4. COMPANY PAGES — THE CONTENT FLOOR

**The blocker, stated plainly.** The `companies` table has 50 rows. Fill rates:

| Field | Populated |
|---|---|
| `slug`, `name`, `kind` | 50/50 |
| `domain` | 1/50 |
| `referral_url` | 1/50 |
| `description` | **0/50** |
| `sa_accepted` | **0/50** |
| `payment_methods` | **0/50** |
| `logo_path` | **0/50** |

All 31 companies that have published jobs lack a description. Generating a page
per company today produces 31 pages whose entire unique content is a name and a
job list. That is the same thin-doorway failure as the city pages, at ten times
the scale, and Google treats it the same way.

### 4a. The floor — a company page publishes only if it has all four

1. **What they are** — one paragraph, sourced, not invented. Agency, platform
   or direct employer, and what they actually do.
2. **SA evidence** — a verbatim quote plus a live source URL showing they hire
   South Africans. Same standard as `sa_evidence` on jobs. No quote, no page.
3. **How the money works** — currency, and payment rail if published. Where it
   is not published, the page says *"not published"*. It never guesses.
4. **Application route** — the URL a South African actually applies through.

Without all four, the company appears as a **row in `/companies/`** linking to
its jobs, but gets **no page of its own**. Rows are honest; empty pages are not.

### 4b. Where the effort goes — 8 companies cover 87% of the board

| Company | Published jobs | Research status |
|---|---|---|
| VirtuHire | 101 | Verified — COMPANIES_TIER_A.md §4 |
| Micro1 | 26 | **None** |
| Mercor | 16 | **None** |
| ALX Africa | 15 | **None** |
| Vetto | 6 | **None** |
| INFUSE | 6 | **None** |
| AfterQuery | 5 | **None** |
| Braintrust | 5 | **None** |
| — remaining 23 companies — | 28 total | mostly 1 job each |

**180 of 208 jobs sit in those eight.** Research those eight properly and 87%
of the board has a real company page behind it. The 23 one-job companies get
directory rows until they earn more.

Research for RAY AI, Somewhere, Assist World, JobRack and Toloka already exists
in `COMPANIES_TIER_A.md` — but **only VirtuHire and Somewhere are in the
database**, and Somewhere has one job. The research done so far and the jobs
actually held barely overlap. That gap is the real work item, and it is
Claude's, not Hermes'.

### 4c. What a company page contains

```
Name · kind badge (Agency / Platform / Employer)
One-paragraph description (sourced)
── Evidence they hire South Africans ──
   Verbatim quote + source link
── How you get paid ──
   Currency · payment rails · salary range observed across their listings
── Open roles (N) ──
   Job cards, grouped by category where the company has 20+
   (VirtuHire has 101 — an ungrouped list there is exactly the
    "overwhelming list" problem moved one level down)
── Apply / referral link ──
```

Salary range and role mix are aggregated from jobs already in the database, so
they are real and cost nothing to produce.

---

## 5. ORDER OF WORK

1. Back up `data/jobs.db` to `data/jobs.db.<ISO>.bak`
2. Fix the stale-file bug in `build_site.py` (§2) — nothing else is verifiable until output is clean
3. Add the `category` column, run the eight-bucket classification pass (§3)
4. Add `companies` columns needed for §4a if missing; purge the junk rows
   (18 companies with 0 jobs: SA-domestic employers, plus the
   `anchorage` / `Anchorage Digital` / `toptal` duplicates)
5. Claude researches the eight companies in §4b to the §4a floor
6. Hermes rebuilds templates against the new URL map (§1)
7. Write `_redirects` in full, including the twelve repointed doorways
8. Clean build, verify no orphans, verify sitemap matches the file tree
9. HEAD-check every internal link and every apply URL
10. Deploy, then fetch the live URLs and confirm — do not report from the build log

---

## 6. WHAT NOT TO DO

- Do not publish a company page that fails the §4a floor. A row is fine.
- Do not invent a company description, salary or payment method. Wellington checks.
- Do not keep the old flat files "just in case" — they are the orphan problem.
- Do not let the category classifier invent a ninth bucket.
- Do not report this complete until the live URLs have been fetched.
