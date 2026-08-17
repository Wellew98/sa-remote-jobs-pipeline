# PIPELINE PROOF — EXECUTION SPEC
# Written for an AI coding agent (DeepSeek) to execute end to end.
# Author: Claude (architect). Owner: Wellington. Date: 2026-08-12.
#
# This document is SELF-CONTAINED. You do not need any other file in this
# repository to execute it. Read it fully before writing any code.

---

## 0. WHAT YOU ARE BUILDING AND WHY

We run **saremotejobs.co.za**, a South African remote job board. It currently fails because jobs were scraped indiscriminately: half the apply links died, and 49 listings located in the United States were published as "open to South Africans".

We are rebuilding around one idea: **a small, curated board where every job is verified to genuinely accept South African applicants, and pays in foreign currency.** Quality over volume. A human (Wellington) reviews every job before it publishes.

**Your task is to prove the pipeline works end to end on one company: VirtuHire.**

VirtuHire is a South-Africa-only staffing agency that places SA professionals with businesses worldwide and acts as Employer of Record. Their public job board is at `https://apply.workable.com/virtuhire/`. If the pipeline produces jobs Wellington would actually publish, we scale it to ~20 similar agencies. If it does not, we learn that now.

**Success is not "the code runs." Success is a numbered list of 25–40 real, live, SA-eligible jobs with evidence, in Wellington's hands.**

---

## 1. HARD RULES — VIOLATING ANY OF THESE FAILS THE TASK

These exist because each one has already been broken once on this project.

1. **Never write a stub or placeholder function and let the pipeline continue.** A previous attempt shipped an LLM caller that returned `None`, and a regex quietly took over. If something cannot be implemented, stop and report — do not substitute.

2. **Never determine SA eligibility with keyword matching, string rules, or heuristics.** Only the LLM may set that field, and only with a supporting quote. A previous attempt used `if 'remote' in location: eligibility = 'global'`, with an `else` branch that also set `global`. That is how 25 United States jobs went live.

3. **Never publish a job whose `sa_eligibility` is `unknown` or `excluded`.**

4. **Never publish a job with an empty `sa_evidence`.**

5. **Never invent data.** No placeholder salaries, no made-up dates, no filler descriptions. If a field is unknown, write `NULL`.

6. **Never delete or overwrite an existing database without a timestamped backup first.**

7. **Report honestly.** If a step half-works, say so. Do not describe a step as complete when it is not. Partial progress reported accurately is worth more than false completion.

---

## 2. ENVIRONMENT

- Python 3.11+
- Working directory: the folder containing this file
- Database: `data/jobs.db` (SQLite). **If it exists, back it up to `data/jobs.db.<ISO-timestamp>.bak` before touching it.**
- Secrets: read `DEEPSEEK_API_KEY` from the environment. **Never hardcode a key. Never print a key.**

Install what you need, but keep dependencies minimal: `requests`, and a headless browser only if §3 forces it.

---

## 3. STEP 1 — SCRAPE VIRTUHIRE (FULL PAYLOADS)

### The critical requirement

A previous attempt stored *summaries* in the raw table — descriptions averaged 267 characters because the full text had been discarded upstream. The LLM then had nothing to reason about. **You must capture the complete job description text.**

### How to fetch

`https://apply.workable.com/virtuhire/` is JavaScript-rendered; a plain HTTP GET returns an empty shell. Do not try to parse that shell.

Work through these options **in order**, and stop at the first that returns real structured data:

1. **Workable's public JSON API.** Workable job boards are backed by a JSON endpoint. Discover the exact URL by loading the board in a browser and inspecting the network requests (or by searching current Workable documentation). Candidate patterns to try include an `apply.workable.com/api/...accounts/virtuhire/jobs` shape. **Verify what actually returns data — do not assume any URL in this document is correct.**
2. **Headless browser** (Playwright, `playwright install chromium`), render the board, extract listings, then visit each job page for the full description.
3. If both fail, **stop and report.** Do not fall back to a different company or to summary data.

### What to store

Create and populate `raw_jobs`:

```sql
CREATE TABLE IF NOT EXISTS raw_jobs (
  id INTEGER PRIMARY KEY,
  source        TEXT NOT NULL,          -- 'virtuhire'
  source_uid    TEXT NOT NULL,          -- Workable shortcode / stable job id
  url           TEXT NOT NULL,          -- canonical public job URL
  content_hash  TEXT NOT NULL,          -- sha256 of payload
  payload       TEXT NOT NULL,          -- COMPLETE raw JSON incl. full description
  scraped_at    TEXT NOT NULL,
  UNIQUE(source, source_uid)
);
```

`payload` must contain the full description, the stated location, employment type, and any salary field the source provides. Store it raw. Do not clean, truncate or summarise it.

### ACCEPTANCE TEST — STEP 1

Print and confirm all of these before continuing:

- Number of rows in `raw_jobs` (expect roughly 30–160; if you get fewer than 10, something is wrong)
- **Mean and median description length. Median must exceed 800 characters.** If it does not, you have captured summaries, not full descriptions — go back.
- Three full payloads printed in full, so a human can eyeball them

Do not proceed until the median clears 800.

---

## 4. STEP 2 — NORMALISE WITH DEEPSEEK

### API configuration

- Base URL: `https://api.deepseek.com` (OpenAI-compatible)
- Model: **`deepseek-v4-flash`** — do not use `deepseek-v4-pro`, it costs roughly 3x for no benefit on extraction
- **Disable thinking mode.** V4 defaults to thinking; for structured extraction it wastes tokens and latency. Consult DeepSeek's current docs for the exact parameter and set it explicitly.
- Enable **JSON Output mode** so the response is guaranteed-parseable JSON
- Put the static system prompt **first and identical on every call** so it hits the prefix cache (cache-hit input is ~$0.0028/1M vs ~$0.14/1M on a miss)
- Concurrency: batch up to ~20 in flight. The flash concurrency limit is high; the constraint is politeness, not throughput.
- Skip any `raw_job` whose `content_hash` is unchanged since its last normalisation

**Expected cost for this entire run: well under $0.10.** If your projection exceeds $1, you have made an error — stop and recheck.

### The database

```sql
CREATE TABLE IF NOT EXISTS companies (
  id INTEGER PRIMARY KEY,
  slug TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  domain TEXT,
  kind TEXT NOT NULL,              -- 'agency' | 'platform' | 'employer'
  evidence_urls TEXT,              -- JSON array of URLs proving SA hiring
  created_at TEXT, updated_at TEXT
);

CREATE TABLE IF NOT EXISTS jobs (
  id INTEGER PRIMARY KEY,
  raw_job_id INTEGER NOT NULL REFERENCES raw_jobs(id),
  company_id INTEGER REFERENCES companies(id),
  slug TEXT UNIQUE NOT NULL,
  title TEXT NOT NULL,
  description TEXT NOT NULL,       -- cleaned, FULL
  summary TEXT,                    -- 1–2 sentences
  specialty TEXT,
  employment_type TEXT,
  seniority TEXT,
  salary_min REAL, salary_max REAL,
  salary_currency TEXT, salary_period TEXT,   -- 'hr' | 'mo' | 'yr'
  salary_note TEXT,
  salary_zar_min REAL, salary_zar_max REAL,
  fx_rate REAL, fx_date TEXT,
  sa_eligibility TEXT NOT NULL,    -- 'explicit' | 'global' | 'unknown' | 'excluded'
  sa_evidence TEXT,                -- VERBATIM quote from the source text
  apply_url TEXT NOT NULL,
  link_status INTEGER, link_checked_at TEXT,
  hidden_badge INTEGER DEFAULT 0, badge_checked_at TEXT,
  posted_at TEXT,
  first_seen_at TEXT NOT NULL, last_seen_at TEXT NOT NULL,
  is_published INTEGER DEFAULT 0,
  reviewed_by_human INTEGER DEFAULT 0, reviewed_at TEXT
);

CREATE TABLE IF NOT EXISTS job_countries (job_id INTEGER, country TEXT, PRIMARY KEY (job_id, country));
CREATE TABLE IF NOT EXISTS job_skills    (job_id INTEGER, skill   TEXT, PRIMARY KEY (job_id, skill));
```

`job_countries` and `job_skills` were left empty by a previous attempt. **Populate them.**

### The system prompt — use this text

```
You extract structured data from job postings. Return ONLY valid JSON matching
the schema. No markdown, no commentary.

You are assessing whether a person living in SOUTH AFRICA can apply for and
legally hold this role. Be conservative. A wrong "yes" wastes a real person's
time and damages our credibility.

SCHEMA:
{
  "title": string,
  "company": string,
  "description": string,
  "summary": string,
  "specialty": string,
  "employment_type": "Full-time"|"Part-time"|"Contract"|"Freelance"|"Internship"|null,
  "seniority": "Entry"|"Mid"|"Senior"|"Lead"|"Executive"|null,
  "salary_min": number|null,
  "salary_max": number|null,
  "salary_currency": "USD"|"ZAR"|"EUR"|"GBP"|null,
  "salary_period": "hr"|"mo"|"yr"|null,
  "salary_note": string|null,
  "skills": [string],
  "countries": [string],
  "sa_eligibility": "explicit"|"global"|"unknown"|"excluded",
  "sa_evidence": string
}

SA ELIGIBILITY — THE MOST IMPORTANT FIELD:

"explicit"  The text names South Africa (or Africa) among eligible locations.
"global"    The text states worldwide/global/anywhere remote AND you found no
            country restriction anywhere in the posting.
"unknown"   You cannot determine it. THIS IS THE DEFAULT.
"excluded"  The text restricts to regions that exclude South Africa
            (US-only, EU-only, UK-only, "must be authorised to work in X",
            a specific non-SA city or country as the work location).

RULES:
1. DEFAULT TO "unknown". Absence of a restriction is NOT evidence of
   eligibility. If the posting simply says "Remote" with no further detail,
   that is "unknown", not "global".
2. sa_evidence MUST be a VERBATIM quote copied from the posting that justifies
   your call. Do not paraphrase. Do not summarise. If you cannot find such a
   quote, return "unknown" with an empty sa_evidence.
3. THE TITLE IS BINDING. If the title contains a geographic restriction
   ("100% Remote EU", "Remote - USA", "UK based"), return "excluded" no matter
   what the body says.
4. A named non-SA work location means "excluded", even alongside the word
   "remote". "Remote - New York" is excluded.
5. "countries" may ONLY contain countries explicitly listed in the posting.
   Never infer. Empty array if none are named.
6. Copy the description in full. Do not shorten it.
```

Send the posting as the user message.

### Validation before insert — reject, do not repair

- JSON parses, and every schema key is present
- `sa_eligibility` is one of the four allowed values
- If `sa_eligibility` is `explicit` or `global`, then `sa_evidence` is non-empty **and appears verbatim in the source payload** (substring check, whitespace-normalised). If the quote is not in the source, the model invented it — **reject the record and log it.**
- `is_published = 1` only when `sa_eligibility` is `explicit` or `global`; otherwise `0`

Log every rejection with the reason. Rejections are data, not failures.

### ZAR conversion

Fetch one USD/ZAR rate, store it in `fx_rate` with `fx_date`, and compute `salary_zar_*` from it. Every rand figure displayed anywhere must be labelled indicative and carry that date. Do not hardcode a rate without recording its date.

### ACCEPTANCE TEST — STEP 2

```sql
SELECT sa_eligibility, COUNT(*), SUM(is_published) FROM jobs GROUP BY 1;
SELECT COUNT(*) FROM jobs WHERE is_published=1 AND sa_eligibility IN ('unknown','excluded');  -- MUST be 0
SELECT COUNT(*) FROM jobs WHERE is_published=1 AND (sa_evidence IS NULL OR TRIM(sa_evidence)='');  -- MUST be 0
SELECT COUNT(*) FROM job_skills;     -- MUST be > 0
SELECT COUNT(*) FROM job_countries;  -- may be 0 if no posting names countries
SELECT COUNT(*) FROM jobs WHERE specialty IS NULL;  -- MUST be 0
```

Then print 5 published jobs with title, `sa_eligibility` and `sa_evidence`, and **verify by hand that each quote actually appears in the source.** State in your report that you did this.

A distribution that is 100% one value is a red flag. Report it if you see it.

---

## 5. STEP 3 — LINK HEALTH

HEAD every `apply_url` on published jobs. 20 concurrent, 12s timeout, header `User-Agent: Mozilla/5.0` (a bare urllib UA gets 403'd by many boards).

- 404 or 410 → `is_published = 0`, permanently
- 403 or connection error → keep published, record `link_status`; some sites block bots but serve humans
- Record `link_checked_at` on every row

**ACCEPTANCE:** zero published jobs return 404 or 410. Print the full status-code distribution.

---

## 6. STEP 4 — HIDDEN BADGE (best effort, do not fake)

A job may claim "not listed on the major SA job boards" only if a **South-Africa-geolocated** search shows it absent from: Indeed ZA, PNet, Careers24, LinkedIn SA, Himalayas, Remotive, RemoteLeaf, Remote Rocketship, Jobgether, Dynamite Jobs, Remote4Africa.

Note that VirtuHire jobs are known to appear on several aggregators, so **expect most to fail this check.** That is the correct outcome, not a bug.

If you have no geo-targeted search capability, **set `hidden_badge = 0` for everything, set `badge_checked_at = NULL`, and say plainly in your report that the check did not run.** Do not approximate it with a non-geolocated search — a US-localised result answers a different question and would produce a false claim on the site.

---

## 7. STEP 5 — THE REVIEW LIST (the actual deliverable)

Write `review/YYYY-MM-DD-virtuhire.md`. This is what Wellington reads. He spends about 2 minutes per job and replies with the numbers to remove.

**Cap it at 40 entries.** If more qualify, take the 40 most recently posted and note how many were held back. A longer list means the pipeline has not filtered hard enough.

Format per entry — one block, scannable, no walls of text:

```
### 12. Full Stack Developer (UK hours)
**VirtuHire** · Full-time · Mid
**Pay:** $18,000–$24,000/yr  (~R27,000–R36,000/month, indicative at R18.00/$ on 2026-08-12)
**SA eligibility:** explicit
**Evidence:** "We are looking for a Full Stack Developer based in South Africa..."
**Apply:** https://apply.workable.com/virtuhire/j/ABC123/   (HTTP 200)
**Hidden badge:** no — also listed on Himalayas
**Summary:** One or two sentences on what the role actually is.
```

Header the file with: total scraped, total normalised, rejected and why, published count, and the eligibility distribution.

---

## 8. STEP 6 — APPLY WELLINGTON'S REMOVALS

He replies with numbers. Set `is_published = 0` on those, and `reviewed_by_human = 1` with `reviewed_at` on **all** entries he reviewed — kept and removed alike. We need to know a human saw each one.

---

## 9. WHAT TO REPORT BACK

Keep it short and factual:

1. Jobs scraped, and the median description length
2. Normalisation: succeeded, rejected, and the reason breakdown
3. Eligibility distribution
4. Link-health distribution
5. Whether the badge check ran — honestly
6. Actual DeepSeek spend in dollars
7. Path to the review file
8. **Anything you could not do, or did differently from this spec, and why**

Item 8 matters most. A previous executor reported a working normaliser that was in fact a placeholder returning `None`. Do not do that. If you got stuck, say where.

---

## 10. WHAT NOT TO BUILD

Out of scope. Do not start any of it:

- The website, HTML templates, or any page generation
- Scrapers for any company other than VirtuHire
- Company profile pages
- Blog or content
- Deployment, CI, or scheduling

One company, end to end, proven. That is the whole job.
