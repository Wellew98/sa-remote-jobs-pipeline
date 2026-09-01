# PLAN — saremotejobs.co.za

**The todo list is `CLAUDE.md` → OPEN. This file is the *why* behind it:** what
the product has to be, which categories are blocked and on what evidence, the
roadmap that is still ahead, and the questions nobody has answered yet.

**It is forward-looking on purpose.** It was 1,438 lines on 2026-09-01, of which
roughly 630 were dated handoffs and lists of finished work — you cannot follow a
plan that is mostly a diary. History is now one table at the bottom, one line per
session. **Do not add another handoff section here.** When something ships, the
lesson goes to `.claude/skills/pipeline-traps/`, the number goes to CLAUDE.md's
STATE, and the roadmap line moves to Shipped.

---

## THE PRODUCT — what a platform page must be

A directory of **platforms a South African can join**, grouped by category. Each
platform page stands on its own whether or not it has jobs open. Jobs sit
underneath their platform as the freshness layer.

**Required order on a platform page:**

1. Name, badges (Verified / kind / difficulty), domain
2. What it is — plain description
3. **Can a South African join?** — verbatim quote in a callout, plus the source URLs checked
4. **What it pays** — real figures where published, honest "Not published" where not; observed ranges from our own listings kept visually separate
5. **How the money reaches you** — only when the platform states it
6. **How hard is it to get in?** — easy / medium / hard
7. Sign-up CTA with the line that we are not the employer and never charge.
   Three states: open, closed-but-eligible (`intake_open=0`), permanently
   excluded (`sa_accepted=0`)
8. Open roles — entry-level first, and **a zero-job state that reads as
   finished, not broken**

**Live examples to copy:** `/companies/way-with-words/` (closed-intake — the
three-state CTA test) · `/companies/superprof/` (verbatim quote from a blog
comment — the thinnest evidence that still cleared Rule 1) ·
`/companies/somewhere/` (429 jobs — the volume test).

---

## CATEGORIES — what is blocked, and the method that unblocks it

8 of 9 populated; 36 companies hold the content floor. Live counts are in
CLAUDE.md STATE.

| # | Category | Floored | What is blocking the rest |
|---|---|---:|---|
| 1 | Agencies & Talent | 9 of 12 | HireSava is page-only. Scalesource, SupportYourApp, Staff Scout **refused on evidence**. |
| 2 | AI Training | 7 | — |
| 3 | Testing | 3 | — |
| 4 | Microtask | 3 | Clickworker: only a generic "136 countries", no SA-specific quote. |
| 5 | Transcription & Writing | 2 | Rev, GoTranscript, Scribie — see refusals below. |
| 6 | Tutoring | 6 | — |
| 7 | **Support Platforms** | **0** | ModSquad, SupportNinja unclear; Working Solutions, TTEC, Concentrix excluded under Rule 2; Foundever softest exclusion. **Genuinely nothing clears Rule 1.** |
| 8 | Freelance Marketplaces | 3 | Fiverr still nothing first-party; signup behind a bot-check wall. |
| 9 | Developer Platforms | 3 | Lemon.io, Proxify, Gun.io — see below. |
| — | Companies Hiring Directly | n/a | ~130 unresearched employers, still to demote + `noindex`. |

**THE METHOD THAT WORKS.** Eleven platforms moved from "unclear" to floored in a
single 2026-08-27 pass by **giving up on eligibility policy pages** — FAQs are
deliberately vague ("join from anywhere", "150+ countries") — and instead
searching the platform's own site for a **real, named, currently-active South
African contributor**: a tutor profile, a developer resume, a freelancer hire
page. Every tutoring and developer platform that cleared, cleared this way.
Structured data (a country filter, an open/blocked table, an exclusion list)
is the other thing that works when it exists, and it beats a marketing quote
every time.

**REFUSED ON EVIDENCE — do not re-research without something new.** Clickworker,
Rev (the one first-party page that would confirm it now 404s — do not cite the
secondary paraphrase as Rev's own words), GoTranscript, Scribie, Fiverr,
Proxify, Gun.io, Ethos, Vetto, SupportYourApp, Staff Scout, Scalesource.

**Lemon.io is the one worth another attempt.** Two independent secondary sources
describe the same region list with Africa absent, one saying outright that South
Africa is not accepted. Lemon.io's own pages neither confirm nor deny. Leaning
excluded, not confirmed — **one direct attempt at their FAQ/signup form settles
it either way.**

**Scalesource is the cautionary tale:** the 08-19 pass found 15 of 159 postings
naming Gauteng; the same board on 08-27 had turned over to 25 US postings naming
South Africa nowhere. **A board can go from floored to refused between sessions.
Re-check, do not trust the old count.**

Anything listed as unresearched is a **research target, not a verified entry.**
Each needs a primary fetch of the platform's own site producing a verbatim
quote. A secondary source repeating a claim is not enough.

---

## MEASURED DEMAND — the keyword study, 2026-08-31

106 keywords priced through DataForSEO (Google Ads volume, Labs difficulty,
Labs ranked keywords, three live SERPs), location 2710 ZA, Aug 2025 – Jul 2026.
$0.1345 spent. **Raw data: `seo/results_2026-08-31.csv` plus the `raw_*.json`
responses beside it.** Full write-up is the "The Platform-Page Bet" artifact.

71 of 106 returned volume, 35 returned null, **none returned a measured zero**.
A null is "Google Ads has no data", not proof of no demand. 50,380 distinct
monthly searches once three Google-aggregated duplicate pairs are removed —
summing the raw response gives 73,480 and is wrong.

| Theme | n | Volume | Reads as |
|---|---:|---:|---|
| A. Head terms | 10 | 26,140 | The whole market, and it is real |
| E. Platform brand + SA | 37 | 13,950 | Concentrated, not broad |
| D. Category / work type | 26 | 6,760 | Maps to pages that exist |
| B. Entry level | 10 | 1,780 | The stated user, modest volume |
| F. Trust / scam | 8 | 1,000 | One term carries it |
| G. Payout rails | 5 | 660 | Thin |
| **C. Foreign currency / pay** | 10 | **90** | **The differentiator has no demand** |

### Three findings that should change what gets built

**1. The positioning cannot be the acquisition channel.** The site's whole
proposition is remote work *paid in foreign currency*, and that intent is close
to invisible in search: 7 of 10 Theme C keywords returned no data, including
`jobs that pay in dollars south africa` and `remote jobs paying in usd south
africa`; the three that returned volume total **90 a month**. This does not make
the positioning wrong — it is still what makes the site worth using once someone
arrives, and it is a real differentiator against PNet. **People search "remote
jobs south africa" and find out about the dollars afterwards.** Build acquisition
on Theme A and D language; keep the currency framing for the page itself.

**2. The platform-page bet only half-holds.** Theme E has real volume, but **86%
of it sits in four platforms** (Cherry Assistant, Somewhere, Upwork, TELUS
Digital), and **13 of the 34 floored platforms return no Google Ads data at
all** — AfterQuery, AmazingTalker, Arc.dev, Braintrust, Contra, Mercor, Micro1,
Mindrift, Testbirds, Toptal, Turing, Verbling, Welo Data. That is every
AI-training platform the site leaned hardest on. **Those pages still earn their
keep** — they answer "can a South African join, and how does the money arrive"
for someone already on the site — **but they are not a traffic source, and more
content-floor work should not be justified as one.**

**3. Two platforms are taking off, and the slots beside them are weak.**

| Query | 12-mo avg | Last month | Trend | On the site |
|---|---:|---:|---:|---|
| `cherry assistant` | 5,400 | **27,100** | **+515%** | Floored page, ~20 jobs |
| `somewhere jobs` | 2,400 | **8,100** | **+1,355%** | Floored page, 429 jobs |
| `telus digital south africa` | 1,600 | 1,300 | +13% | Floored page |
| `upwork south africa` | 1,900 | 880 | declining | Floored page |
| `virtuhire` | 1,000 | 1,000 | −4% | Floored page, 100 jobs |

Both were checked against a live SERP rather than assumed: `cherry assistant`
returns cherryassistant.com at 1, `somewhere jobs` returns somewhere.com at 1,
2, 3 and 6 — these are people looking for those companies by name. **The
remaining slots are held by thin aggregators**: bebee, myjobmag and careerjet
take positions 3/4/6/9 on the first and 5/7/8/9/10 on the second. **A platform
page carrying real eligibility evidence, a payment rail and live jobs beats a
bebee stub on merit.** This is the best-evidenced traffic opportunity on the
board, and both pages already exist.

### The difficulty scores need a caveat

DataForSEO puts `remote jobs south africa` at **KD 7 against 14,800 a month**,
which would be extraordinary. The live SERP is PNet, Indeed, RecruitMyMom,
LinkedIn, CareerJunction, Remote Recruitment, Careers24, HireSava, beBee —
saremotejobs.co.za is **not in the top 20**. KD is computed from the backlink
profiles of the ranking pages, and those are thin category listings on enormous
domains. **Treat KD as a filter, never as a forecast.**

Worth noting: **remoterecruitment.co.za holds position 6 on the head term** —
the operation Wellington applied to and found scammy. That is a live argument
for guide 3 and the trust angle generally.

### Winnable and unbuilt — 150+/month at KD under 30

| Keyword | Avg/mo | KD | What exists |
|---|---:|---:|---|
| `online jobs south africa` | 5,400 | 11 | **No dedicated page** |
| `work from home jobs south africa` | 2,900 | 7 | **No dedicated page** |
| `remote work south africa` | 1,900 | 10 | **No dedicated page** |
| `paid online surveys south africa` | 1,900 | 0 | **No category — the site carries no survey platforms** |
| `part time online jobs south africa` | 720 | 5 | **No dedicated page** |
| `legitimate work from home jobs south africa` | 720 | 14 | Guide 3 territory |
| `online jobs for students south africa` | 390 | 3 | **No page** |
| `entry level remote jobs south africa` | 210 | 7 | **No page**, +75% trend |

33 keywords clear that bar, 49,000 combined. **Averages hide trajectory — rank
on the last-month column, not the average.**

### The baseline to re-run

**DataForSEO Labs finds zero keywords where saremotejobs.co.za ranks in South
Africa.** The domain had been live about a week. That is the expected reading,
and it is the number to re-run against in a month, not a verdict.

---

## THE ROADMAP

### Shipped — do not redo

Phases 0–4 are complete and verified live. **Phase 0** measurement (Search
Console, Cloudflare Analytics) · **Phase 1** JobPosting schema · **Phase 2** OG
and share cards · **Phase 3** sitemap · **Phase 4** FAQPage, Organization,
BreadcrumbList, ItemList (4.1–4.5, verified 2026-08-30) · **5.1** homepage →
category pages · **5.2** job → guides · **5.5** footer policy links · **6.1–6.3**
programmatic category slices · **6.7** guide token substitution · **7.1**
WhatsApp share.

The traps each produced live in `.claude/skills/pipeline-traps/`.

### Phase 5 — internal linking. What is left

- **5.3 Company/platform page → its jobs' categories.** Partial: chips render on
  28 company pages. Somewhere alone spans 8 categories at 22–115 jobs each.
- **5.6 Visible breadcrumbs.** JSON-LD is already at 114/114; this needs CSS,
  which lives in the **site repo**, not the pipeline repo.
- **5.7 "Similar {category} roles" from other companies.** 16 of 60 sampled job
  pages. "More from {company}" exists, but Somewhere holds ~40% of all jobs, so
  company-siblings alone keeps half the site linking only to itself.

### Phase 6 — content and programmatic SEO that cannot breach the verbatim rule

**The safety principle.** The verbatim rule binds claims about *a named
platform's stance on South Africans*. It does not bind (a) counts computed from
the DB at build time, (b) a job's own attributes, (c) generic descriptions of
what a role type involves. **Every template below stays inside (a), (b), (c),
and none names a platform's SA stance in generated prose.**

`CATEGORY_BLURBS` in `build_site.py` is already exactly this pattern and its
comment says why; `compute_guide_tokens()` is the same idea for guide bodies,
resolving `{{total_published}}` and friends from the DB at build time so a
figure cannot drift once typed.

**The structural protection: a programmatic page must never contain a
hand-written sentence about a specific platform.** That is exactly what went
wrong in the guides, and a template that can only interpolate DB values cannot
repeat it.

- **6.4 Skill/tool pages — a curated allowlist of ~15–20, never
  auto-generated.** Head terms are worthless as queries (`communication` 261,
  `attention to detail` 65); the searchable ones are tools — Excel, HubSpot,
  SEO, Canva, cold calling, video editing, Salesforce, Python.
  **`job_skills` needs case-folding and deduping in `normalise_jobs.py` first.**
  That is a prerequisite, not an afterthought.
- **6.6 Fill `/faq/`** (a 3 KB stub, already in the sitemap). Answer from the DB:
  how many platforms are verified and what "verified" means here, whether the
  site charges (no), whether it is the employer (no), how eligibility is
  decided, how often listings are re-checked (21 days). Every answer traces to a
  rule or a number that exists. Then mark it up as `FAQPage`.
- **6.8 Guide 4.** Guide 3 shipped. Safe topics in intent order: what "remote"
  actually means on a job ad and why it usually excludes South Africans; how to
  read an eligible-countries field; entry-level work with no experience; what
  remote pay actually looks like on this board (all figures computed).
  **Payment-rail articles stay absent** — they need Wellington's review.
- **Do NOT build `/specialty/` pages** — 2,911 distinct free-text values, with
  `Sales` / `Sales and Business Development` / `Sales Development` as three
  separate strings. Normalisation project first.
- **Do NOT build company × category pages.** 20 combos clear 8 jobs but 8 are
  Somewhere, and they near-duplicate both the company and the category page.
- **The gate is what keeps this from being doorway pages.** A slice page needs a
  minimum job count enforced *in code*, and must vanish when it drops below.

### Phase 7 — off-site distribution

Organic search on a young domain with no backlinks is slow no matter how good
1–6 are. **The fastest realistic traffic is not search.**

- **7.2 Facebook Groups.** SA job-seeking groups are large and active in a way
  LinkedIn is not for entry-level. Post value, not links: "12 admin roles this
  week that name South Africa in the posting", link once. **Wellington's own
  account — never sign him up for anything.**
- **7.3 A weekly digest — do NOT build unasked.** Every ingredient exists, but
  no email lists until there is real traffic.
- **7.5 Do not buy links, swap directories, or spin up satellite sites.** A site
  whose whole value proposition is "we do not fabricate" cannot afford a link
  profile that looks bought.
- **7.6 Digital PR, later.** The linkable asset is the honest negative finding —
  *"of N remote listings open to South Africans, M publish no pay figure at
  all"*, or *"Prolific, the platform every list recommends, does not accept
  South African residents."* Checkable, publishable, the sort of thing a South
  African careers publication would cite.
- **7.4 The AI-crawler position is correct; nothing to change.** Cloudflare
  prepends a managed `robots.txt` block that is in neither repo. It blocks
  **training** crawlers only (`GPTBot`, `ClaudeBot`, `CCBot`, `Google-Extended`,
  `Bytespider`, `meta-externalagent`). Every **citation** agent is allowed —
  `OAI-SearchBot`, `ChatGPT-User`, `PerplexityBot`, `Claude-SearchBot`,
  `Claude-User`, plus `Googlebot` and `Bingbot`. A chatbot asked "which
  platforms accept South Africans" can already fetch and quote the site. **It is
  a dashboard toggle** — if switched off, the rights reservation disappears with
  no commit anywhere to show it.

### Sequencing — content is the lever (Wellington, 2026-08-25)

Content moves ahead of the remaining technical items; those stay in front only
because they are hours, not sessions. **Traffic acquisition ahead of
housekeeping** (Wellington, 2026-08-30). The ordered list is CLAUDE.md → OPEN.

The two items blocked on Wellington are the ones that move readers: **Bing
Webmaster Tools** (~15 min, the last open Phase 0 item, also feeds ChatGPT
search) and **Facebook groups**.

---

## OPEN QUESTIONS — answer before acting on anything downstream

- **Does the `autoAppliedFilters` field in the Workable search response expose a
  country filter?** If it does, it beats phrase-matching outright and makes the
  five-phrase discovery engine obsolete. One probe settles it.
- **Does CF Web Analytics report every distinct `/go/` path, or truncate?**
  Unanswered since 08-25. Determines whether outbound-click data is usable.
- **Should the unattended nightly job commit to Wellington's repo?**
  `update_pipeline.py` pushes `site-output/` but never commits the code repo, so
  `data/curated.sql` regenerates each run and sits uncommitted. **His decision,
  not a technical one.**
- **Should `/contact/` go back in the sitemap?** It was dropped on 08-25
  *because* it had zero in-links; item 5.5 gave it a footer link, so the premise
  no longer holds. A judgement call, deliberately not taken.
- **Do the six pages submitted for indexing on 2026-09-01 actually get
  indexed?** A request is a hint, not a guarantee. Re-inspect ~1 week after.

**Answered, do not re-ask:** job pages pass Google's Rich Results Test
(`rich=PASS ['Breadcrumbs', 'Job Postings']`, 08-31) · the site is indexed and
Search Console has real data · search volume for the employer cluster is
measured in `seo/`.

**Any figure in this file is a snapshot. Nothing that ships into page copy may
be transcribed from this document — it must be computed at build time.**

---

## FOOTNOTES TO CLAUDE.MD'S OPEN LIST

Only where the one-liner in CLAUDE.md is not enough.

**Item 2 — the link-verdict backlog.** 258 published jobs have never been
link-checked, up from 191 (08-30) and 51 (08-29). Intake outruns the per-host
budget. Not cosmetic: `3032487` had to delete the footer's "every apply link
checked before publishing" precisely because it was false, and it stays false
while this climbs. **The lever is VOLUME, not spacing** — 12s spacing still drew
429s once tripped. The run now has ~74 minutes of headroom against the 120-minute
cap, so `LINK_CHECK_BUDGET_SECONDS` can afford to rise.

**Item 3 — the entry-level rewrite.** Seven pages already exist and are indexed;
this is a rewrite, not a build. They say "Entry-Level" twelve times and "no
experience" twice, and demand is on the second phrasing. **Sized honestly at
~1,780/month across 10 terms** — the ~5,900 first claimed summed 68
near-identical variants Google collapses into one query. Real, but the brand
terms behind item 8 are bigger.

**Item 5 — the search phrases.** `south africa` found 319 of 323 new rows and
exhausts naturally; the other four phrases produced **four rows between them**.
The yield report's own "raise the budget" advice is wrong for those four. See
the `autoAppliedFilters` question above before spending a session tuning.

**Item 7 — referral codes.** 2 of 36 floored platforms carry one (AfterQuery,
Mercor). Wellington supplies every code. **A referral must never change which
platform we recommend or what we say about it.**

**Item 12 — the Tier-C long tail.** ~130 companies, 43 with published jobs, 27
with fewer than three. `noindex` on **0 of 115** live company pages. Not started.

**Item 16 — the icons.** `favicon.ico`, `apple-touch-icon.png`, `icon-192.png`
and `icon-512.png` all carry opaque white corners because `make_brand_assets.py`
screenshots without `omit_background=True`. `icon.svg` is fine and masks the
problem in browser tabs, but **the ICO is what Google results, bookmarks and
Windows shortcuts use**. Fix needs care: **`apple-touch-icon.png` must STAY
opaque** (iOS masks it; transparent renders black on some versions) and the OG
card must keep its background because JPEG has no alpha.

**Assist World's 96 published jobs carry no pay figures** because none of their
postings state one. Correct behaviour, not a bug — do not "fix" it.

**Item 15 - the thin-page noindex.** The 08-30 audit measured **51 pages**
matching `platform_category IS NULL AND job_count < 3`: a near-empty grid with
no researched prose, scoring ~20/100 for citation readiness against 85 for the
floored pages. **The mechanism already exists at `build_site.py:749`**, which
emits `noindex,nofollow` for other page types - reuse it with `follow`.
Reversible. Count coverage against the 51, never presence.

**Item 17 - the two cheap build fixes.** (a) Four hard `[:150]` slices at
`build_site.py` **425, 1770, 1795, 2254** cut meta descriptions mid-word with no
ellipsis - "...remote roles at US compan", "...taken from a que". Truncate on a
word boundary. (b) `BreadcrumbList` was never wired for category-slug or guide
pages: verified 2026-09-01, `/ai-training/` and
`/guides/how-to-spot-a-remote-work-scam-south-africa/` emit none, while
`/companies/somewhere/` and `/categories/` do. **Put it in a shared helper
beside `company_crumbs()`** - added to one builder it will miss the other, the
failure that shipped breadcrumbs to 17 of 73 company pages once already.

---

## MEASURED HEALTHY — do not re-audit these

From the 2026-08-30 audit. Each was measured and came back fine; they are listed
so they stop reappearing as work.

- **Page weight.** The 434 KB Somewhere page is **40,892 bytes over the wire**;
  the homepage 5,570. All 432 images carry `loading="lazy"` and explicit
  dimensions. CSS is 10 KB compressed on a one-year immutable cache.
- **The AI-crawler block.** Verified by sending live requests with all 17
  crawler tokens - every one returned **HTTP 200**, so `robots.txt` is advisory
  with no edge block behind it. Only training crawlers are named; the citation
  crawlers that drive AI referrals fall through to `Allow: /`.
- **The missing `jobLocation` in JobPosting.** Correct as-is.
  `jobLocationType: TELECOMMUTE` plus `applicantLocationRequirements` is exactly
  Google's remote-role spec; adding `jobLocation` would misrepresent these as
  office-bound.
- **Canonicals.** All 33 indexed URLs matched their declared canonical. No
  conflicts anywhere in the sample.
- **Content quality on the researched platform pages.** Scored 77/100 and
  96/100, ~85/100 AI citation readiness, zero filler. **Content is not the
  bottleneck; external authority is.**
- **`llms.txt`.** Absent, and worth building only as cheap insurance. No major
  AI product documents consuming it for ranking.
- **Zero rich results.** Real but expected while job pages sit at 12% indexed.
  Not evidence the markup is broken - recheck once indexation improves.
- **`employmentType` on JobPosting.** The audit listed it as missing; it is
  emitted (`build_site.py:696`) and present on live job pages, confirmed
  2026-09-01. **Do not add `baseSalary` unless the posting states a figure.**

### Indexation baseline, 2026-08-30

92 URLs inspected individually through the URL Inspection API: **33 indexed, 31
discovered-not-indexed, 28 never crawled**, against an error-free sitemap.

| Section | Sampled | Indexed | Rate |
|---|---:|---:|---:|
| Facet pages (entry-level / with-pay / part-time) | 18 | 18 | **100%** |
| Parent category pages | 8 | 0 | **0%** |
| Company / platform pages | 25 | 8 | 32% |
| Guides | 4 | 1 | 25% |
| Job pages | 25 | 3 | **12%** |

**Job pages are 87% of the sitemap and the least-indexed thing on it** - the
bulk of what Google is asked to crawl is the part it least wants. Re-inspect the
same 92 URLs to turn this into a trend; the URL list is saved at
`seo/data/inspection-urls.txt`.

---

## THE SKILL PACK

`marketing-skills@marketingskills` v2.11.0 (Corey Haines), 50 skills, installed
user-scope 2026-08-25. **Skills load at session start — restart before use.**

**Every content skill reads `.agents/product-marketing.md` first** and only asks
about what is missing. Without that file each one re-interrogates Wellington
about audience, voice and positioning that CLAUDE.md and this file already
answer. It is a prerequisite, not an optional extra.

---

## HISTORY — one line per session

Detail is deliberately not kept. The durable lesson from each session is in
`.claude/skills/pipeline-traps/`; the current numbers are in CLAUDE.md STATE.

| Date | What changed |
|---|---|
| 2026-08-20 | 240 → 788 published jobs. Somewhere solved (jobs behind a tRPC API). Assist World, Cherry Assistant, RAY AI scrapers built. Content floor approved on three pages. **Rand-only pay allowed.** |
| 2026-08-21 | Platform-led pivot. `_redirects` found serving 302s for every rule the site had ever had. |
| 2026-08-22→24 | **The CI deadlock.** Cold cache → full re-normalise → timeout → cancelled → cold cache, three nights running. Fixed by `NORMALISE_LIMIT` and the realisation that a cancelled run saves no cache. |
| 2026-08-25 | Phases 1–2 shipped. Search Console and Cloudflare Analytics connected. Guides audited — two were claiming platforms with no evidence in the DB. |
| 2026-08-26/27 | The batch: 19 platforms reached the content floor across two passes, via the named-contributor method. RAY AI's `source_uid` bug found and fixed. Scalesource re-checked and refused. |
| 2026-08-29 | Company freshness split into three tiers. The dead-link gate rebuilt around a per-host budget — one run went from 0 verdicts to 15 real ones. |
| 2026-08-30 | First full audit run. Discovery gates added to INFUSE and the Workable sweep. The reported backlog turned out to be unmeasurable from the snapshot. |
| 2026-08-31 | Normalise parking (`66fed3d`) — 1,166 of the "1,811" backlog could never drain. Search Console read for the first time: the 20 "employer" queries were a scraper, not buyers. `/companies/` retitle and `/outsourcing-to-south-africa/` built. |
| 2026-09-01 | Housekeeping. Found a whole session's SEO work uncommitted and the site repo 10 commits behind on a dead branch. 0.93 GB of stale backups removed. Two handoffs and three root docs deleted. **CLAUDE.md cut 815 → 214 lines**, traps moved to a skill. This file cut 1,438 → ~400. |
