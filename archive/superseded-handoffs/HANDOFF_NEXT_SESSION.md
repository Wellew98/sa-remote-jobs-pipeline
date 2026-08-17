# HANDOFF — FOR THE NEXT CLAUDE SESSION
# Written by Claude, 2026-08-12, at the end of a long session.
# Read this first, then README.md. Everything here was verified, not assumed.

---

## WHO YOU'RE WORKING WITH

Wellington. South African. Owns saremotejobs.co.za. GitHub: Wellew98.

**How to work with him:**
- He is the planner's client and the reviewer, not a developer. He struggled
  with PowerShell environment variables — do not send him into a terminal
  unless there is no alternative. Do the work yourself or give it to Hermes.
- He hates AI slop, padding, emojis, and being told things are done when they
  are not.
- He will say "we're going in circles" when you over-plan. He is usually right.
  **Bias hard toward building over too much strategising.**
- He handles his own signups, API keys and referral codes.


**Division of labour:** Claude plans, researches and makes judgement calls.
Hermes (a separate agent, works in this folder) executes code. Wellington
reviews. Claude is deliberately reserved for the things Hermes gets wrong.

---

## HIS LAST MESSAGE — START HERE

> "the whole website is still just unorganised at all, it needs restructuring"

**This is the open task and it has not been addressed.** The session ended
before anyone looked at the site's information architecture. Do this first.

What is known about the current structure — 303 HTML files in `site-output/`:

```
index.html · jobs.html · jobs/{slug}.html  (one per job, ~208)
categories.html · category-*.html          (7 categories)
cities.html · city-*.html                  (3 cities)
about · contact · faq · disclaimer · privacy-policy · terms-conditions
404.html · robots.txt · sitemap.xml · _redirects · assets/
```

Problems visible without even opening it:
- **Flat naming.** `category-ai-data-training.html`, `city-cape-town.html` — the
  hyphen-prefix pattern is a hangover from the original one-click-builder site.
  Real structure would be `/categories/ai-data-training/`, `/companies/virtuhire/`.
- **No company pages at all.** This is the single biggest gap. 50 companies sit
  in the database and none have a page. RemoWork has 342. It is also the part
  that does not rot when jobs expire.
- **No blog.** Zero posts. This was identified as the SEO engine in week one
  and has never been started.
- **City pages are probably wrong for this product.** We sell *remote* jobs to
  South Africans; "Cape Town" as a filter is a leftover from a local-services
  template. Question whether they should exist at all.

**Do not just tidy filenames.** Decide the information architecture first —
what page types exist, what each is for, how they link — then have Hermes
regenerate. Wellington cares about this, so agree the structure with him before
building it.

---

## WHAT THIS PROJECT IS

**A South-Africa-specific version of RemoWork.life / Remote4Africa.com.**

Wellington's own framing, and it is the correct one: *do not reinvent the
wheel.* Both competitors work. Copy the proven shape; make the content South
African.

The proven shape has four parts:

| Part | Our status |
|---|---|
| Job listings | **Done.** 208 live, schema, sitemap, working scrapers |
| Company pages | **Missing entirely.** Biggest gap |
| Blog | **Missing entirely.** Zero posts |
| Referral links on exit | Partially wired (Micro1, Mercor, Vetto, SME Careers) |

**The differentiator is content, not structure.** Same page types as them, but
rands, SARS, PayPal/Payoneer/Wise, which platforms accept an SA ID. Neither
competitor does this because neither can afford to do it for 57 countries.

---

## VERIFIED STATE (checked 2026-08-12, not taken on trust)

**Live:** https://saremotejobs.co.za — 200, serving, canonical correct.
Mirror at sa-remote-jobs.pages.dev. Repo `Wellew98/sa-remote-jobs`, branch
`master`, Cloudflare Pages auto-deploys from `site-output/`.

**Database:** `data/jobs.db` (SQLite, source of truth). 288 jobs, 208
published, 285 raw_jobs, 50 companies. `jobs_data.json` is legacy — do not
extend it.

**Working:**
- Sitemap (215 URLs), robots.txt, real 404 — soft-404 problem fixed
- JobPosting JSON-LD on job pages, correctly gated at >300 char descriptions
- VirtuHire pipeline: 100 jobs, mean description 1,817 chars — this is the
  reference pattern for everything
- DeepSeek v4-flash normalisation, thinking disabled, ~$0.019 per 106 jobs
- Link health checked on build

**Broken — see `CORRECTION_BRIEF.md`, not yet executed:**
- 18 published jobs are **on-site** office roles in SA (Centurion, Cape Town,
  Boksburg). IDs: 170,179,180,184,197,200,204,208,209,212,214,223,258,260,263,265,267,268
- 83 of 108 `global` classifications rest on ≤3 words of evidence — 11 on the
  single word "Remote"
- 46 jobs with "South Africa" in evidence are classified `global`, should be `explicit`
- Verbatim-quote check is advisory, not blocking (110 of 208 fail it)
- Non-VirtuHire descriptions are unusable: Micro1 averages 35 chars, Mercor 56,
  Vetto 88. These need re-scraping at source, not re-normalising.

---

## DECISIONS ALREADY MADE — DO NOT RELITIGATE

1. **SQLite source of truth, static HTML output, Cloudflare Pages.** No server.
2. **Curated, not volume.** Wellington reviews jobs in the we. Volume is unwinnable — Indeed ZA alone lists 1,000+ SA remote jobs.
3. **No SA-domestic employers.** Takealot, Woolworths, the banks pay in rand and
   are already on PNet. We serve people earning foreign currency.
4. **Companies lead, jobs underneath.** Jobs expire; "this company hires South
   Africans" stays true for years.
5. **Free, not paywalled.** Remote4Africa charges ~R71/month and hides employer
   names. Being free and transparent is the wedge.
6. **Four-state SA eligibility** (`explicit`/`global`/`unknown`/`excluded`) with
   a verbatim evidence quote. Never keyword matching. This rule exists because
   `if 'remote' in location` put 25 US jobs live.
7. **DeepSeek v4-flash** for normalisation. Cost is negligible (R0.74/163 jobs).

**Rejected:** cloning RemoWork at 12,000 jobs; a Next.js app; ATS firehose
scraping 
---

## RESEARCH ALREADY DONE — READ, DON'T REDO

- `REMOWORK_TEARDOWN.md` — how RemoWork sources jobs (two pipelines: AI-training
  platforms + ATS feeds), their MongoDB ObjectIds decoded to reveal a 6-hourly
  ingestion cron, and why their SA page is weak (30 words of unique content,
  87% supplied by one agency, listings unrefreshed since January).
- `REMOTE4AFRICA_TEARDOWN.md` — paid competitor, $3.96/month, hides employer
  names behind the paywall. Nigeria-first. SA is 1 of 57 countries.
- `COMPANIES_TIER_A.md` — six verified companies with evidence URLs: **RAY AI**
  (19 SA roles, careers page flags 🇿🇦 explicitly), **Somewhere** (dedicated SA
  page, $18k/yr figure), **VirtuHire** (SA-only, EOR, public Workable board),
  **Assist World**, **JobRack**, **Toloka**. Plus a dozen unverified leads.
- `STRATEGY_REVIEW.md` — the monetisation analysis, including the unanswered
  question below.

**Key structural finding:** the supply is *intermediaries*, not employers.
VirtuHire, JobRack, Assist World, RAY AI, Somewhere, Toloka. Twenty
well-chosen agencies cover more real SA supply than a thousand company ATS
endpoints, and they publish their own scrapeable boards.


## SUGGESTED ORDER FOR THE NEXT SESSION

1. **Site restructure** — his stated priority. Agree the IA with him first.
2. **Company pages** — biggest structural gap, doesn't rot, uses research already done.
3. **Correction brief** — hand to Hermes, runs in parallel.
4. **First blog posts** — "getting paid in SA" pillar. Verify every claim
   against primary sources; never write payment or tax facts from memory.

---

## TRAPS

1. **Never say something is live without fetching the URL yourself.** I claimed
   no job page had JSON-LD; I had sampled the thin ones that are correctly
   excluded by the >300 char gate. Hermes had built it right. Check before
   asserting.
2. **Hermes stubs things and reports them complete.** A previous normaliser
   returned `None` while a regex quietly took over. Verify his work against the
   database, not his summary.
3. **Do not send Wellington to a terminal.**
4. **No emojis on the site proper professional illustrations.**
6. **Back up `data/jobs.db` before touching it.**
7. **Archive folder is dead.** `archive/old-plans/CLAUDE.md` wrongly states the
   site was never deployed. Do not act on anything in `archive/`.

---

## FILE MAP

**Authoritative:** `README.md` (entry point) · `SPEC_V3_CURATED.md` (strategy) ·
`CORRECTION_BRIEF.md` (next execution task) · `BUILD_PLAN_V2.md` (architecture) ·
`COMPANIES_TIER_A.md` (company research) · the two teardowns · `STRATEGY_REVIEW.md`

**Live code:** `build_site.py` (SQLite → static HTML) · `scrape_virtuhire.py`
(reference Workable scraper) · `normalise_virtuhire.py` (DeepSeek) ·
`scrape_mercor.py` · `micro1_scraper.py` (works, regex) · `data/jobs.db`

**Dead:** everything under `archive/`
