# RemoWork.life — Technical Teardown
# Investigated by Claude, 2026-08-11. Supersedes BUILD_PLAN.md sections 1 and 4.
# Method: live fetch of homepage, a job detail page, and /remote-jobs-in/south-africa,
# plus ObjectId decoding of 30 job IDs. What is inference is labelled as inference.

---

## HEADLINE NUMBERS (live, 2026-08-11)

| Metric | Value |
|---|---|
| Total jobs | 11,916 |
| Companies | 342 |
| Taxonomy | 22 domains → 152 specialties → sub-specialties |
| AI & Data Training share | 5,103 jobs (43% of the board) |
| Jobs on their South Africa page | **1,792** (75 pages) |
| Ingestion cadence | every 6 hours (00:00 / 06:00 / 12:00 / 18:00 UTC) |
| Free AI tools | 13 |

For scale: their South Africa slice alone is roughly 25× the entire working inventory of saremotejobs.co.za.

---

## 1. WHERE THE JOBS ACTUALLY COME FROM

There are two separate pipelines, and they are easy to tell apart by the logo URL.

### Pipeline A — AI-training platforms (the monetized half)

Company logos served from `res.cloudinary.com/dsfo4ce9m/.../remowork/companies/{name}-logo.webp`. These are hand-onboarded: someone uploaded a logo, wrote a company description, and wired up a referral link.

Observed volumes from the homepage:

| Platform | Open roles |
|---|---|
| Alignerr (Labelbox) | 463 |
| Micro1 | 300 |
| Mercor | 293 |
| SME Careers (SuperAnnotate) | 181 |
| Outlier (Scale AI) | 73 |
| Handshake | 57 |
| Mindrift (Toloka) | 45 |

Plus Prolific, Welo Data, Verita AI, Productive Playhouse, Pasiflora AI, RWS, TransPerfect.

**This is the exact pattern `micro1_scraper.py` already implements.** Scrape the platform's public opportunities page, parse the roles, attach your own referral code to the apply link. Hermes built this and it worked. It is the one thing on our side that was never the problem.

### Pipeline B — ATS feeds (the other half)

Company logos fall back to `www.google.com/s2/favicons?domain={domain}` — nobody hand-onboarded these. Observed: Kraken, Neo4j, Cohere, ElevenLabs, Bending Spoons, Moniepoint, Pogo, Bjak, Foxelli Group, Assist World.

**Evidence this is ATS-derived and not HTML scraping:** the Kraken listing carries a structured 22-country eligibility array — United Kingdom, Brazil, UAE, Ireland, Peru, Sweden, Colombia, Argentina, Romania, Cyprus, Switzerland, Portugal, Lithuania, **South Africa**, Czech Republic, Canada, Hungary, Mexico, Chile, Poland, Spain, Bulgaria. Greenhouse, Lever and Ashby expose eligible-region data in their JSON. A scraped job page usually does not. Hermes had the right endpoints (`boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com`) and the wrong idea of what to do with the output.

### How the 1,792 "South Africa" jobs are actually produced

This is the most important finding on the page, and it is not what it looks like.

The Kraken job is not a South African job. It is a job whose eligibility list happens to include South Africa, alongside 21 other countries. It therefore appears on 22 different country pages.

So RemoWork's 1,792 SA jobs are mostly **global and multi-region roles where SA sits in the eligibility array**, not SA-specific supply. They are not out-sourcing us on South African inventory. They are running a global corpus and slicing it by a parsed eligibility field.

That is legitimate — provided the eligibility parsing is accurate. It is also completely reproducible. The number is a function of the parsing, not of privileged access.

---

## 2. THE THING HERMES NEVER BUILT: AN LLM NORMALIZATION LAYER

This is the actual engineering core, and it is why their site looks like a product and ours looks like a list.

Take the Micro1 "Korean Language Expert" posting. It arrives from Micro1 as unstructured prose. On RemoWork it renders with:

- Category path: AI & Data Training › Language Data › Bilingual LLM & Translation (three levels)
- 15 skill tags: Korean, AI, Accuracy, English, Translation, Annotation, Training, Communication, Linguistics, Localization, Korean Language, Data Collection, AI Training, Verbal communication, Language Skills
- Languages: English, Korean
- Salary parsed to `$65 – $98/hr`
- Employment type: Contractor
- Location: South Korea

Elsewhere the salary parser handles `From $40/hr`, `Up to $18/hr`, `$180,000 – $225,000/yr`, `Location-based pay`, and even `$40 hr + $20 proposal`.

**Regex does not do this.** They are running an LLM extraction pass over every raw posting to force it into a fixed schema. Everything downstream — the taxonomy pages, the country pages, the language pages, the skill pages, the matching engine — is only possible because that schema exists.

Our `jobs_data.json` has a flat `category` string that produced "For Banks" as a category and two labels resolving to the same URL. That is the gap, and it is not a design gap.

---

## 3. HOW THE SCHEMA BECOMES SEO SURFACE

One job corpus, cross-cut on six axes:

| Axis | URL pattern |
|---|---|
| Domain / specialty | `/jobs/{specialty-slug}` — 152 of them |
| Country | `/remote-jobs-in/{country}` |
| **Country × specialty** | `/remote-jobs-in/south-africa/executive-assistant` |
| Language | `/jobs/languages/{language}` |
| Skill | `/jobs?skills={skill}` |
| Company | `/companies/{slug}` and `/jobs?company={name}` |

The country × specialty cross is the scale play. Countries × 152 specialties generates thousands of pages, each genuinely distinct because it is backed by a real filtered result set.

Contrast with our 12 `remote-job-board-in-{city}.html` pages, which are byte-identical apart from the city name and contain zero jobs. Same instinct, no data behind it. That is the difference between a programmatic page and a doorway page, and Google treats them very differently.

**On top of the job corpus they run a second content layer:** 13 free AI tools (each its own landing page), `/salaries`, `/resume-examples`, `/cover-letter-examples`, `/interview-questions`, a blog with per-company reviews ("Micro1 review: how to get hired and what to expect"), and a `/remowork-vs-job-aggregators` comparison page.

---

## 4. INGESTION CADENCE — DECODED FROM THE JOB IDs

Their job URLs are `/jobs/{24-hex}/{slug}`. That 24-hex string is a MongoDB ObjectId: 4-byte Unix timestamp + 5-byte per-process random + 3-byte counter. The timestamp is the moment the record was inserted. I decoded 30 of them.

**Result — insert times cluster on a 6-hour cron:**

```
2026-08-11 00:15  Assist World
2026-08-11 06:38  Bjak            06:44  Mercor
2026-08-11 12:04  Prolific, Cohere ×2
2026-08-11 12:24  Micro1 ×4
2026-08-11 12:25  Moniepoint      12:26  TransPerfect
2026-08-11 12:36  Bending Spoons, Pogo ×2   12:37  Neo4j
2026-08-11 18:10  ElevenLabs
```

Runs at roughly 00:00, 06:00, 12:00 and 18:00 UTC. The 12:00 run on 11 August spanned about 33 minutes.

**Companies are processed sequentially in batches.** Micro1's Korean, Japanese and Technical Problem Author roles carry consecutive counters (…3964, …3965, …3966) inside the same second, with the Accountant role at …3982. So Micro1's batch that run was about 19 documents, written as one unit, then the worker moved on to the next company.

**Two writer processes are visible:** `b60b4fcb0a` covering 7–10 August, replaced by `413a2a759f` from 11 August. The worker restarts every few days — a deploy or a container recycle.

**One anomaly worth noting.** The RWS listing has an ObjectId timestamp of **19 May 2026** but displays a posted date of **5 August 2026**. So the displayed date is not the insert date. Either they re-date records on re-confirmation, or the displayed field is a "last seen" date. *This is a single observation and I have not confirmed the mechanism.* If it is re-dating, part of "updated daily" is old records being refreshed rather than new supply.

---

## 5. HOW THEY HANDLE THE PROBLEM THAT KILLED OUR BOARD

Next to every Apply button: a **"Job expired?"** report link.

That is crowdsourced dead-link detection. Cheap, no engineering, and it directly addresses the failure mode that left us with 77 dead links out of 151. Their own copy admits the approach — "When something looks dead, it comes down."

They pair it with a positional claim rather than a verification claim: "curated", "hand-picked", "we filter out non-remote, scammy, and obviously stale listings". Note what they never say — they never claim a human verified every listing accepts applicants from your country. Our homepage does say that. Theirs is the defensible version of the same message.

---

## 6. APPLY FLOW AND MONETIZATION

Apply links do not go straight out. They route through:

```
/jobs/{id}/apply-out?ch={channel}
```

where `ch` is `detail`, `card`, or `related` — click attribution by placement, so they know whether the detail page, the listing card or the related-jobs rail converts.

*Caveat: I could not follow this redirect to its destination — the endpoint returned an empty body to my fetcher. Hermes previously documented the destination as the platform URL carrying RemoWork's own referral code (e.g. `jobs.micro1.ai/post/{id}?referralCode=57c8b9e3-…`). That is consistent with the tracker pattern but I have not independently confirmed it.*

Revenue surfaces observed:

1. Referral/affiliate on apply-out
2. Display advertising — an "Advertisement" slot mid-listing on the SA page
3. Employer paid postings — `/post-a-job`, `/pricing`
4. Talent marketplace — `/find-talent`
5. 13 free AI tools as the signup funnel ("no signup wall on the first run")
6. Weekly newsletter — "one email per week, 5 hand-picked roles"

Trust layer: Trustpilot, seven social channels including their own subreddit, a community section.

---

## 7. CORRECTIONS TO BUILD_PLAN.md

| BUILD_PLAN said | Actual |
|---|---|
| PostgreSQL (inferred from scale) | **MongoDB** — ObjectIds in every job URL |
| Express + EJS, custom CSS | Not confirmed either way by this investigation. Do not rely on the earlier claim; it was inferred from asset naming, not verified. |
| "311 companies" | 342 as of today |
| "11K+ jobs" | 11,916 |
| Static-first is fine as a clone strategy | Their entire product is derived fields over a database. A static generator cannot reproduce the taxonomy, the country × specialty cross, or the matching engine. |

Also observed: per-job Open Graph images generated on demand at `/og/jobs/{id}.jpg`.

---

## 8. THE HONEST ASSESSMENT

Wellington is right that what we built is not close to this. But the gap is not design, and it is not effort. It is architecture:

- **They have a normalization layer.** An LLM pass that turns messy prose into a fixed schema. Everything else they do is downstream of it.
- **They have a database.** 11,916 records, refreshed four times a day, queried across six axes.
- **We have 72 jobs in a JSON file** rendered to flat HTML and rebuilt by hand.

Cloning RemoWork feature-for-feature is a multi-month build. That is a real answer, not a discouraging one — the question is whether cloning it is the right goal.

**The strategic observation their SA page hands us for free:** it is a generic slice of a global corpus. There is no South African content on it. No ZAR. Nothing about how a South African actually gets paid by these platforms, which ones accept an SA ID, PayPal's limitations for receiving money in SA, Payoneer versus Wise, SARS treatment of foreign contract income, or provisional tax. They serve South Africans a filtered list. Nobody is serving South Africans the answers.

That is a gap a global site is structurally unmotivated to close — and it happens to be the one thing we can write better than they can.

**Decision needed from Wellington before any further build:** clone the architecture, or attack the gap. These lead to very different projects.

---

## 9. THEIR SOUTH AFRICA SIDE — EXAMINED

*Method note: I read page 1 of `/remote-jobs-in/south-africa` (75 pages total) and page 1 of `/remote-jobs-in/south-africa/executive-assistant` (2 pages total). Statements about the full 1,792 are extrapolated from those two samples and are labelled as such.*

### There is no SA side. There is an SA filter.

The entire unique content on `/remote-jobs-in/south-africa` is:

- H1: "Remote Jobs in South Africa 2026"
- One sentence: "1792 remote jobs open to candidates in South Africa. Updated daily."
- A row of category chips
- Job cards
- Pagination

That is roughly 30 words of original text on a page targeting one of the most commercially valuable job queries in the country. No intro copy. No FAQ. No ZAR anywhere. Nothing about how a South African gets paid, which platforms accept an SA ID, tax, or connectivity.

The specialty pages are thinner still. `/remote-jobs-in/south-africa/executive-assistant` gets one templated sentence: "26 remote jobs open to candidates in South Africa in Executive Assistant. Updated daily."

These pages rank on the strength of the result set and the domain, not the writing. Which means the writing is unguarded.

### Weakness 1 — Extreme supplier concentration

On the Executive Assistant page, of the 24 listings on page 1:

| Company | Listings |
|---|---|
| **Assist World** | **21** |
| RAY AI | 2 |
| Scalesource | 1 |

One staffing agency supplies **87%** of "Executive Assistant jobs in South Africa". If Assist World stops posting, or RemoWork loses that feed, the page collapses. It also means their apparent SA depth in this category is a single relationship, not a moat.

Worth noting for our own sourcing: Assist World, RAY AI and Scalesource are all recruiting South Africans right now for USD-paying admin roles. That is real, findable SA supply that Hermes never touched.

### Weakness 2 — The tail is stale, on a page that says "Updated daily"

Posted dates across those same 24 Executive Assistant listings:

```
Aug 10 · Aug 6 · Aug 6 · Aug 6 · Jul 30 · Jul 27 · Jul 26 · Jul 22
Jul 21 · Jul 20 · Jun 19 · Jun 18 · May 22 · May 22 · May 19 · May 19
May 13 · May 12 · May 5 · May 4 · Mar 6 · Mar 6 · Feb 9 · Jan 19
```

Only 4 of 24 are from the last two weeks. **Ten are from May or earlier. One is from 19 January 2026** — seven months old, on a full-time Executive Assistant role that is realistically long filled.

Their own copy says "When something looks dead, it comes down." On this page it demonstrably has not. The "Job expired?" crowdsourced reporting only works where there is traffic to report it, and the deep tail of a country × specialty page gets none.

**This is the same disease our board has — a stale, partly-dead tail — just concealed by volume.** It is the single most attackable thing about them, and it undercuts the "curated, hand-picked, we check every role" positioning that is their entire brand.

### Weakness 3 — The 1,792 is mostly "Remote (Global)", and the filter leaks

On SA page 1, the overwhelming majority of listings show location **"Remote (Global)"** rather than an explicit country list. Only a few carry real SA eligibility data — the Assist World roles ("Philippines, South Africa"), and multi-region ATS roles like the Kraken listing where SA is 1 of 22 eligible countries.

So the 1,792 breaks down roughly as: global-remote roles assumed to include SA + multi-region ATS roles where SA is in the array + a small genuinely-SA core.

And it leaks. On page 1 sits a Foxelli Group role **titled "100% Remote EU"**, with location displayed as **"Europe"** — on the South Africa page. That is precisely the failure Wellington caught Hermes on (non-SA jobs slipping through a loose filter). RemoWork has the same bug; they are just carrying it at scale where nobody notices.

### What their own data tells us about SA demand

The category chips on their SA page are RemoWork's own read of where SA supply exists:

Operations & Administration · Executive Assistant · Marketing & Growth · Bilingual LLM & Translation · Transcription & Audio Training · Customer Support Specialist · Sales & Business Development · AI Expert (Software Engineering) · Finance & Accounting · AI & Data Training

That is a free demand map, derived from a corpus of 11,916 jobs. It says the SA opportunity is admin/EA, customer support, AI training and language data — not senior engineering.

### The number nobody has put in rands

Real advertised ranges on their SA Executive Assistant page: $4k–$7k, $7,200–$9,600, $8k–$10k, $8,400–$9,600, $10k–$13k, $12k–$14,400, $13,200, $14k–$17k, $14k–$19k, $14k–$20k per year.

At roughly R18/$, the $14k–$19k roles are about R21,000–R28,500 per month. Against typical SA in-office EA/PA salaries, several of these are strongly competitive — and they are paid in dollars.

Nobody has done this conversion, contextualised it against SA pay, or explained how the money actually reaches a South African bank account. RemoWork structurally will not: doing it for SA means doing it for 100+ countries.

### Verdict on their SA side

It is a query result with a sentence on top, fed largely by one staffing agency, containing a tail that has not been cleaned since January, behind a filter that admits EU-only roles.

They have the database. They do not have South Africa. Those are different assets, and only one of them is defensible by a person sitting in South Africa.
