# EXECUTION BRIEF — SA Remote Jobs
# Author: Claude (planner). Executor: Hermes. Approved by: Wellington, 2026-08-11.
# Supersedes the "what remains to be done" section of CLAUDE.md.

---

## 0. CORRECTIONS TO YOUR HANDOFF

Read these first. Several claims in CLAUDE.md are wrong and you will waste days working off them.

**WRONG — "Never verified the live deployment" (#8).**
The site IS live and correctly deployed. Verified 2026-08-11:
- `https://saremotejobs.co.za` → 200, serving
- `https://sa-remote-jobs.pages.dev` → 200, serving
- Canonical on both correctly points to the apex domain
- Cloudflare Pages is connected to `Wellew98/sa-remote-jobs` (master), last push 2026-07-31T19:38Z

Close this item. Do not rebuild the deployment.

**WRONG — "jobs_data.json — 151 jobs (THE source of truth)".**
It is the source of truth, but 77 of the 151 apply URLs are dead 404s as of 2026-08-11. Verified by HEAD-checking all 151. Breakdown:

| Source | Jobs | 404 |
|---|---|---|
| lever.co/jobgether | 76 | 70 (+2 conn err) |
| adzuna.co.za | 22 | 3 |
| mercor.com (referral) | 3 | 3 |
| micro1.ai (referral) | 13 | 1 |
| greenhouse.io | 12 | 0 |

**UNDERSTATED — the Jobgether problem (#5).**
You logged it as "generic descriptions". It is worse. Mean description length across those 76 jobs is **14 characters** — the literal values are `"Product role."`, `"Support role."`, `"Business Development role."`. No employer name (company reads "jobgether"), no salary, no referral code. They were never publishable inventory.

**MISSING — things you never logged:**
- Zero JSON-LD on the entire site. No `JobPosting` schema anywhere.
- No individual job pages. BUILD_PLAN specified `job/{slug}.html`; none exist. All 151 jobs are in one 220KB `jobs.html`.
- No `sitemap.xml`, no `robots.txt`. Both return the homepage with HTTP 200. So does any nonexistent URL — every 404 is a soft-404 serving duplicate homepage content.
- 12 doorway pages (`remote-job-board-in-*.html`) that are byte-identical apart from the city name, 384 words, zero jobs on them.
- A duplicate URL set competing with the category pages: `customer-service.html` vs `category-customer-service.html` and ~6 more pairs, near-identical titles.
- Local `site-output/` is empty. The built site exists only in the GitHub repo.
- `t.mercor.com/238bY` — Wellington's Mercor referral link — is a 404. Broken monetization, not just broken UX.

---

## 1. DECISIONS (LOCKED — do not relitigate)

1. **Purge now.** Drop to a smaller honest board rather than keep a large dishonest one.
2. **The platform directory and blog are the product.** Job listings are the freshness layer, not the centre of gravity.
3. **Stop chasing ATS volume.** Two weeks of Greenhouse/Lever work produced 76 jobs that are now 92% dead. The constraint is supply, and aggregated ATS supply is neither SA-accessible nor monetized. The micro1 pattern is the only one that has paid off.

---

## 2. P0 — STOP THE BLEEDING (do today, in one push)

### P0.1 Purge dead and junk inventory

Back up `jobs_data.json` to `jobs_data.json.2026-08-11.bak` first (handoff pitfall #6 — the dedup logic is fragile).

Remove: every job where `source` contains `jobgether`, plus every job whose `apply_url` returns 404 or a connection error.

Expected survivor set: **72 jobs**. Verified composition:

| Source | Count |
|---|---|
| adzuna.co.za | 19 |
| micro1.ai (referral) | 12 |
| greenhouse.io (infuse 5, charliehealth 2, alxafrica 1, 5ca 1, datadog 1, lyft 1, other 1) | 12 |
| afterquery.com (referral) | 3 |
| vetto.ai, rex.zone (referral) | 4 |
| lever.co (lionbridge 2, anchorage 1, toptal 1) | 4 |
| askethos, sme.careers, turing, braintrust (referral) | 4 |
| SA direct employers (takealot, yoco, luno, mukuru, woolworths, oldmutual, entersekt, dvt, amazon, webhelp, offerzen, aerobotics, boldr, xero) | 14 |

23 of the 72 carry a referral code. That is the revenue-bearing inventory.

**Acceptance:** `jobs_data.json` has 72 jobs; a fresh HEAD check of all 72 returns zero 404s; backup file exists.

### P0.2 Remove the false verification claims

Live right now, the homepage says "Every Job Verified for SA" and the FAQ says "Every listing is verified to accept applicants based in South Africa. We check location requirements before adding any job." That was not true and is now provably not true. It is also the kind of claim that makes an aggregator legally exposed.

Replace with what is actually true. Suggested, adjust wording with Wellington:
- Card: "Filtered for SA access" / "We filter for roles that state South Africa or global-remote eligibility. Always confirm with the employer before applying."
- FAQ: "We filter listings for South African or global-remote eligibility, and we check every apply link before publishing. We are an aggregator, not the employer — confirm requirements on the employer's page."

**Acceptance:** no page on the site claims individual human verification of every listing.

### P0.3 Link-health gate in the build

This is the fix that stops P0.1 from recurring. `build_site.py` must not be able to emit a job with a dead link.

Add a pre-build stage: HEAD every `apply_url` (20-way thread pool, 12s timeout, `User-Agent: Mozilla/5.0` — some boards 403 a bare urllib UA). Drop 404/410. Keep 403 and connection errors but flag them (`link_status` field) — Xero, Mukuru and Entersekt legitimately 403 bots while serving humans fine. Abort the build and exit non-zero if the survivor count drops below 40, so a source outage can never silently empty the board.

**Acceptance:** running `build_site.py` against a deliberately-poisoned copy of the JSON drops the bad rows and logs them; a poisoned copy with 35 survivors aborts the build.

### P0.4 Fix the sort order

The homepage "Latest Remote Jobs" block currently leads with a job posted 2026-05-26. It is not sorted. 15 of the 72 survivors use `"Jul 28, 2026"` format instead of ISO — normalize all `posted` values to ISO `YYYY-MM-DD` at merge time, then sort descending.

**Acceptance:** homepage's first listing is the most recently posted job in the dataset.

---

## 3. P1 — SEO PLUMBING (this week)

Do this before writing any new content. Publishing a directory onto broken plumbing wastes the content.

### P1.1 sitemap.xml, robots.txt, real 404

Generate `sitemap.xml` from the page list in `build_site.py` (with `lastmod`), write a `robots.txt` that allows everything and points at the sitemap, and add a `404.html` plus a Cloudflare Pages `_redirects`/`_routes` config so unknown URLs return an actual 404 status instead of a 200 homepage.

Right now `curl -o /dev/null -w "%{http_code}" https://saremotejobs.co.za/anything-at-all` returns **200** with the full homepage body. Google reads that as unlimited duplicate content on unlimited URLs.

**Acceptance:** `/robots.txt` returns robots text; `/sitemap.xml` returns valid XML; a random nonexistent path returns 404.

### P1.2 Kill the doorway pages

Delete all 12 `remote-job-board-in-*.html`. They are 384 words, byte-identical apart from the city token, and contain zero job listings. This is the exact pattern named in Google's spam policy on doorway pages, and it is a site-wide quality risk, not a per-page one.

Also delete the duplicate category set that competes with `category-*.html`: `customer-service.html`, `data-entry-and-admin.html`, `design-and-creative.html`, `it-and-development.html`, `marketing-and-sales.html`, `finance-and-accounting.html`, `services.html`, `service-areas.html`.

301 each deleted URL to its surviving equivalent via `_redirects` (city doorways → `cities.html`; duplicate categories → the matching `category-*.html`). Do not just delete — they may hold what little indexation exists.

Keep the five `city-*.html` pages that have real job counts (Cape Town, Johannesburg, Pretoria, Durban, Stellenbosch). Suppress any city page with fewer than 3 jobs rather than generating a thin one.

**Acceptance:** the 20 URLs above 301 to live destinations; no page under 300 words remains indexable.

### P1.3 Fix the taxonomy

Current live state is visibly broken: "AI & Data Training" and "AI Data Training" both link to `category-ai-data-training.html`; "For Banks" is a parse artifact; "Services" and "Analyst" hold 1 job each. City counts don't reconcile — "Remote (Anywhere)" claims 164 jobs against a 151-job dataset, so a job is being counted into multiple buckets.

Build an explicit canonical category map in `build_site.py` (`{raw_value: canonical_value}`), fold the strays into it, and suppress any category page with fewer than 3 jobs. Fix the city counter to count each job exactly once.

**Acceptance:** no two category labels resolve to the same URL; every displayed count equals the number of jobs actually rendered on that page; counts sum to 72.

### P1.4 Individual job pages + JobPosting schema

Generate `job/{slug}.html` per job with valid `JobPosting` JSON-LD: `title`, `description`, `datePosted`, `validThrough`, `hiringOrganization`, `jobLocation` / `applicantLocationRequirements`, `employmentType`, `baseSalary` where known.

**Two honest caveats — tell Wellington, don't oversell this:**
1. Median description length across the 72 survivors is **87 characters**, and 52 of 72 are under 200. Google requires a genuine job description in the schema. Thin job pages with stub descriptions will not earn rich results and may be flagged as thin content. Schema is worth doing, but only on jobs where we hold a real description — which today is roughly the 19 Adzuna and 12 Greenhouse rows. Gate schema emission on `len(desc) > 300`.
2. Google has progressively restricted third-party job aggregators in Google Jobs. Eligibility is not guaranteed by adding markup. Treat this as necessary-not-sufficient, and set expectations accordingly.

**Acceptance:** every job page validates in Google's Rich Results Test; pages with thin descriptions render without JobPosting markup rather than with invalid markup.

---

## 4. P2 — THE ACTUAL PRODUCT: PLATFORM DIRECTORY

This is the centre of gravity from here. It is what RemoWork monetizes, it does not decay when a job posting expires, and every page carries one of Wellington's referral links.

### P2.1 Platform audit (research first, no code)

For each platform, answer four questions and put the answers in `platforms.json`: (a) is there a public job/opportunities page reachable without login, (b) is it parseable, (c) does Wellington hold a referral code, (d) does it accept South Africans.

Tier 1 — Wellington already has accounts: Micro1, Mercor, AfterQuery, SME Careers, Turing, Braintrust, RemoExperts, Vetto, Ethos.
Tier 2 — join later, research now: Alignerr, Mindrift, Outlier, Prolific, Toloka, DataAnnotation.tech, Welocalize, Appen, TELUS International, Remotasks.

**Do not sign Wellington up for anything.** He handles all signups and provides codes. Handoff pitfall #7.

**Deliverable:** a table Wellington can act on — which platforms are worth a page, which need a signup from him, which are dead ends. No code until he has reviewed it.

### P2.2 Platform pages

One page per platform that clears the bar RemoWork sets: what the platform actually is, what work it offers, real pay ranges, whether South Africans are accepted, payment methods that work in SA (this is the differentiator — PayPal/Payoneer/Wise availability is the single most-searched question for SA users on these platforms), signup process, and the referral link.

Target the queries SA users actually type: "is [platform] legit in south africa", "does [platform] pay south africans", "[platform] review south africa".

Use the `local-content-editor` skill before publishing. Do not invent pay figures, user counts, or testimonials — cite the platform's own published rates or say the rate is undisclosed.

**Acceptance:** 800+ words of non-boilerplate per page, every factual claim traceable to a source, referral link present and returning 200.

### P2.3 Fix the Mercor link before publishing anything Mercor-related

`t.mercor.com/238bY` is dead. Wellington needs to regenerate it from his Mercor dashboard. Flag it to him; do not attempt to reconstruct it.

---

## 5. P3 — BLOG (after P2 lands)

The 403 companies in `worldwide_companies.json` are still unused, and no blog infrastructure exists. Both stay parked until the platform directory is real. A blog with no product behind it is just content debt.

When it starts, the first posts write themselves from the platform audit: "Which AI training platforms actually pay South Africans", "How to get paid from [platform] in South Africa", "Remote jobs in South Africa that don't require a degree".

---

## 6. DO NOT

1. Do not tell Wellington anything is live without curling it yourself first. You did this once already.
2. No emojis. SVG icons only.
3. Do not add jobs back from Jobgether, or any source where the employer name is the aggregator.
4. Do not build another scraper before P2.1 is reviewed by Wellington.
5. Do not create accounts or sign up for affiliate programs on his behalf.
6. Do not overwrite `jobs_data.json` without a timestamped backup.
7. Do not build a Next.js app. Static HTML stays until traffic justifies otherwise.
8. When Wellington says stop, stop.

---

## 7. STATE VERIFIED 2026-08-11

- Live: saremotejobs.co.za (200), sa-remote-jobs.pages.dev (200), canonical correct
- Repo: github.com/Wellew98/sa-remote-jobs, branch `master`, last push 2026-07-31T19:38Z
- Data: 151 jobs, 77 dead links, 72 publishable survivors, 23 revenue-bearing
- Pages in repo: 54 HTML files, 0 with JSON-LD, 0 individual job pages
- Missing: sitemap.xml, robots.txt, 404 handling, blog, company/platform directory
- Local `site-output/` is empty; rebuild before assuming it holds anything
