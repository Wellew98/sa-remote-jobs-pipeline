# SA REMOTE JOBS — BUILD PLAN V2
# Architect: Claude. Executor: Hermes. Approved by Wellington, 2026-08-11.
# Supersedes BUILD_PLAN.md entirely and reorders HERMES_BRIEF.md (see §0).
# Read REMOWORK_TEARDOWN.md first — this plan is built on those findings.

---

## THE STRATEGY IN ONE PARAGRAPH

RemoWork has a database and a normalisation layer; they do not have South Africa. Their SA page is a query result with a templated sentence on top, 87% supplied by one staffing agency, with listings on it that have not been cleaned since January and a filter loose enough to admit EU-only roles. We take their structural advantage — normalised data, cross-axis pages — at a fraction of the scale, and put the thing they will never build on top of it: real answers for South Africans. **A few hundred good jobs, not twelve thousand.**

Decisions locked: SQLite as source of truth with static output; "getting paid in SA" as the first content pillar; Wellington's affiliate platforms as first job supply.

---

## §0 WHAT SURVIVES FROM HERMES_BRIEF.md

Still valid, do these first (they are cheap and the site is currently lying to users):

- **P0.1** Purge the 77 dead links and the Jobgether tranche → 72 survivors
- **P0.2** Remove the false "every listing verified" claims from homepage and FAQ
- **P0.4** Normalise `posted` to ISO and fix the homepage sort order

Superseded by this plan — **do not build these as described**:

- P0.3 link-health gate → becomes a database column and build gate, §3
- P1.3 taxonomy map → replaced by the LLM normalisation layer, §2
- P1.4 job pages and schema → still happening, but generated from SQLite, §4
- P2 platform directory → still happening, sequenced in Sprint 3

Still valid and unchanged: **P1.1** (sitemap, robots, real 404) and **P1.2** (kill the 12 doorway pages and the duplicate category set, with 301s).

---

## §1 ARCHITECTURE

```
scrapers/  →  raw_jobs (SQLite)  →  LLM normaliser  →  jobs + relations (SQLite)
                                                              ↓
                                                    link health checker
                                                              ↓
                                                    build.py (queries DB)
                                                              ↓
                                              static HTML → Cloudflare Pages
```

Nothing here needs a server. Cloudflare Pages and the existing GitHub repo stay exactly as they are.

### SQLite schema (create as `data/jobs.db`)

```sql
CREATE TABLE companies (
  id INTEGER PRIMARY KEY,
  slug TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  domain TEXT,
  kind TEXT NOT NULL,            -- 'platform' | 'employer' | 'agency'
  referral_url TEXT,             -- NULL if we hold no code
  logo_path TEXT,
  description TEXT,              -- long-form, hand-written for platforms
  sa_accepted INTEGER,           -- 1 yes / 0 no / NULL unverified
  payment_methods TEXT,          -- JSON array, verified only
  created_at TEXT, updated_at TEXT
);

CREATE TABLE raw_jobs (
  id INTEGER PRIMARY KEY,
  source TEXT NOT NULL,
  source_uid TEXT NOT NULL,      -- stable id from the source
  content_hash TEXT NOT NULL,    -- hash of raw payload; skip re-normalising if unchanged
  payload TEXT NOT NULL,         -- raw JSON/text exactly as scraped
  scraped_at TEXT NOT NULL,
  UNIQUE(source, source_uid)
);

CREATE TABLE jobs (
  id INTEGER PRIMARY KEY,
  raw_job_id INTEGER REFERENCES raw_jobs(id),
  company_id INTEGER REFERENCES companies(id),
  slug TEXT UNIQUE NOT NULL,
  title TEXT NOT NULL,
  description TEXT NOT NULL,     -- cleaned, full
  summary TEXT,                  -- 1-2 sentences for cards
  specialty_id INTEGER REFERENCES specialties(id),
  employment_type TEXT,
  seniority TEXT,
  salary_min REAL, salary_max REAL,
  salary_currency TEXT, salary_period TEXT,   -- 'hr' | 'mo' | 'yr'
  salary_note TEXT,              -- e.g. 'Location-based pay'
  salary_zar_min REAL, salary_zar_max REAL,   -- computed, see §5
  sa_eligibility TEXT NOT NULL,  -- 'explicit' | 'global' | 'unknown' | 'excluded'
  sa_evidence TEXT,              -- the quoted text that justified the call
  apply_url TEXT NOT NULL,
  link_status INTEGER,           -- last HTTP code
  link_checked_at TEXT,
  posted_at TEXT,                -- from source; never invented
  first_seen_at TEXT NOT NULL,
  last_seen_at TEXT NOT NULL,
  is_published INTEGER DEFAULT 0
);

CREATE TABLE specialties (
  id INTEGER PRIMARY KEY,
  domain TEXT NOT NULL,          -- ~8 of these
  name TEXT NOT NULL,            -- ~30 of these
  slug TEXT UNIQUE NOT NULL
);

CREATE TABLE job_countries (job_id INTEGER, country TEXT, PRIMARY KEY (job_id, country));
CREATE TABLE job_skills    (job_id INTEGER, skill   TEXT, PRIMARY KEY (job_id, skill));
```

`first_seen_at` / `last_seen_at` matter: they let us age jobs out honestly instead of re-dating them the way RemoWork appears to.

---

## §2 THE NORMALISATION LAYER (the core of the build)

One LLM pass turns a messy posting into the schema above. This is what Hermes never built and it is what makes everything downstream possible.

**Input:** raw title, company, full description text, source URL.
**Output:** strict JSON, schema-validated before insert. Reject and log on validation failure — never insert a partial record.

### The SA eligibility field — read this twice

This is the single most important field in the system, and it is where both Hermes and RemoWork failed. It has four states:

| Value | Meaning | Publish? |
|---|---|---|
| `explicit` | Text names South Africa or Africa in the eligible locations | Yes — badge "Open to South Africa" |
| `global` | Text says worldwide/global remote with no country restriction found | Yes — badge "Global remote — confirm eligibility" |
| `unknown` | Cannot determine from the text | **No** |
| `excluded` | Text restricts to regions that exclude SA (US-only, EU-only, etc.) | **No** |

Rules for the prompt:

1. **Default to `unknown`, never to `global`.** Absence of a restriction is not evidence of eligibility.
2. **Require evidence.** The model must return the quoted span from the source text that justifies its call, stored in `sa_evidence`. No quote, no publication.
3. **Title text counts as a restriction.** RemoWork has a role titled "100% Remote EU" sitting on their South Africa page. A title containing EU / US-only / UK-only forces `excluded` regardless of body text.
4. **Populate `job_countries` from explicit lists only.** When an ATS gives a 22-country array, store all 22. Never infer membership.

If we get only this field right, we beat their SA page on accuracy on day one.

### Cost control

Hash the raw payload; only normalise when the hash changes. At 300–500 jobs with a cheap model this is negligible, and re-scrapes cost nothing.

### Taxonomy sizing

Do **not** copy RemoWork's 152 specialties. Build roughly 8 domains and 30 specialties sized to our inventory, informed by the demand map their own SA page gave us: admin/EA, customer support, AI training, language data, sales, finance, marketing, engineering.

**Hard rule: a page is only generated when it has 5 or more published jobs.** This is what stops us regenerating the doorway-page problem. Thin pages simply do not get built.

---

## §3 LINK HEALTH

A dead link is the failure that killed the last board. It is now structural, not a script.

- Every published job gets a HEAD check on each build: 20-way pool, 12s timeout, `User-Agent: Mozilla/5.0` (bare urllib gets 403'd by several boards).
- 404/410 → `is_published = 0`, permanently.
- 403 or connection error → keep published, record `link_status`. Xero, Mukuru and Entersekt legitimately block bots while serving humans.
- Not seen in a scrape for 30 days → unpublish. Aging out beats re-dating.
- **Build aborts non-zero if published count drops below 40.** A source outage must never silently empty the board.
- Add a "Report this job as expired" link on every job page, writing to a simple log. RemoWork's version of this is the cheapest good idea on their site.

---

## §4 PAGE GENERATION

`build.py` queries SQLite and writes static HTML. Page types, all gated on the 5-job minimum:

| Page | Source query |
|---|---|
| `/` | latest published, sorted by `posted_at DESC` |
| `/jobs/` | all published, paginated at 50 |
| `/jobs/{slug}` | one job — **this is the long-tail surface we currently have none of** |
| `/jobs/{specialty}` | by specialty |
| `/companies/{slug}` | company profile + its jobs |
| `/guides/{slug}` | the content pillar, §5 |

**JobPosting JSON-LD** on individual job pages only, and only where `length(description) > 300`. Two honest caveats to repeat to Wellington: thin descriptions will not earn rich results and may be flagged as thin content, and Google has progressively restricted third-party aggregators in Google Jobs — markup is necessary, not sufficient.

Carry over unchanged from HERMES_BRIEF §P1.1 and §P1.2: real sitemap.xml, robots.txt, a genuine 404, and 301s for the 20 deleted doorway and duplicate-category URLs.

---

## §5 CONTENT PILLAR — "GETTING PAID IN SOUTH AFRICA"

This is the differentiator. It is also where slop would do the most damage, so the rules are strict.

### Planned pieces

1. How South Africans actually get paid by international remote platforms (pillar page)
2. PayPal in South Africa — what works, what does not, and the withdrawal reality
3. Payoneer vs Wise for South African freelancers
4. What a $15/hr AI training job actually pays you in rand, after fees
5. Which AI training platforms accept a South African ID (a verified table, feeding `companies.sa_accepted`)

### Non-negotiable rules

- **Verify every factual claim against a primary source** — the provider's own SA-facing documentation — and cite it. Payment rails, fees, limits and country availability change; do not write any of it from memory or from another blog.
- **No invented figures, users, testimonials or case studies.** Wellington will check.
- Show FX with the rate and date stated, and label it as indicative.
- Run everything through the `local-content-editor` skill before publish.
- **Tax is out of scope for this pillar.** It is regulated territory and belongs in its own later piece with a clear "not tax advice, speak to a registered practitioner" disclaimer.
- Where something cannot be verified, write that it could not be verified. That sentence is worth more trust than a confident guess.

`salary_zar_*` in the schema is computed at build time from a single rate constant stored with its date, and every rand figure on the site renders with "indicative, at R__/$ as of __".

---

## §6 SEQUENCE

**Sprint 0 — honesty pass (do immediately, hours not days)**
Purge dead links and Jobgether. Strip the false verification claims. Fix the sort order. The live site stops misleading people.
*Done when:* zero 404s among published jobs; no page claims every listing is human-verified.

**Sprint 1 — the spine**
SQLite schema. Port `micro1_scraper.py` to write into `raw_jobs` (it works — it is the template, do not rewrite it from scratch). Build the normaliser with the four-state eligibility field. Backfill the 72 survivors through it.
*Done when:* every published job has a specialty, skills, parsed salary, and an `sa_evidence` quote.

**Sprint 2 — supply**
Scrapers for Wellington's remaining affiliate platforms, all writing to `raw_jobs` through one shared interface. Target 200–400 published jobs, every one carrying a referral link.
*Done when:* ≥200 published jobs, ≥90% with a referral URL, zero dead links.

**Sprint 3 — surface**
Rewrite `build.py` against SQLite. Individual job pages, specialty pages, company pages, JobPosting schema, sitemap, robots, 404, doorway-page 301s.
*Done when:* every published job has its own URL; Rich Results Test passes; no page under 300 words is indexable.

**Sprint 4 — the moat**
The five payment articles, plus a real profile per platform.
*Done when:* five verified, cited, edited pieces are live.

---

## §7 WHAT NEEDS WELLINGTON, NOT HERMES

Hermes is blocked on these — flag them early, do not work around them, and do not create accounts on Wellington's behalf.

1. **Regenerate the Mercor referral link.** `t.mercor.com/238bY` returns 404. It is currently broken monetisation.
2. **Confirm which of the nine platforms you hold live codes for**, and supply them: Micro1, Mercor, AfterQuery, SME Careers, Turing, Braintrust, RemoExperts, Vetto, Ethos.
3. **Decide on any Tier 2 signups** — Alignerr, Outlier, Mindrift, Prolific, DataAnnotation are the highest-volume platforms on RemoWork's board.
4. **Review the payment articles before they publish.** You have lived experience of these rails that no amount of research replaces, and the accuracy risk here is yours.
5. **Sign off the replacement wording** for the verification claims.

---

## §8 STANDING RULES

1. Never call anything live or deployed without curling it yourself first.
2. No emojis anywhere on the site. SVG icons only.
3. Never publish a job with `sa_eligibility` of `unknown` or `excluded`.
4. Never invent a fact, a figure, a customer or a landmark.
5. Never overwrite `jobs_data.json` or `jobs.db` without a timestamped backup.
6. Never sign Wellington up for anything.
7. Do not add a specialty, city or country page below the 5-job threshold.
8. When Wellington says stop, stop.
