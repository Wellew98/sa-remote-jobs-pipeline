# PLAN — saremotejobs.co.za

**The todo list is `CLAUDE.md` → OPEN.** This file is the *why* behind it: what
the product has to be, which categories are blocked and on what evidence, the
roadmap still ahead, and the questions nobody has answered.

**Forward-looking on purpose.** History is one table at the bottom, one line per
session. **Do not add a handoff section here.** When something ships, the lesson
goes to `.claude/skills/pipeline-traps/`, the number to CLAUDE.md STATE, the
roadmap line to Shipped.

**Every figure here is a snapshot, and none may be transcribed into page copy** —
page copy computes its numbers at build time or does not state them.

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

8 of 9 populated; 37 companies hold the content floor (Lemon.io added
2026-09-01, excluded). Live counts are in CLAUDE.md STATE.

| # | Category | Floored | What is blocking the rest |
|---|---|---:|---|
| 1 | Agencies & Talent | 9 of 12 | HireSava **deliberately page-only, decided 09-01** — see below. Scalesource, SupportYourApp, Staff Scout **refused on evidence**. |
| 2 | AI Training | 7 | — |
| 3 | Testing | 3 | — |
| 4 | Microtask | 3 | Clickworker: only a generic "136 countries", no SA-specific quote. |
| 5 | Transcription & Writing | 2 | Rev, GoTranscript, Scribie — see refusals below. |
| 6 | Tutoring | 6 | — |
| 7 | **Support Platforms** | **0** | ModSquad, SupportNinja unclear; Working Solutions, TTEC, Concentrix excluded under Rule 2; Foundever softest exclusion. **Genuinely nothing clears Rule 1.** |
| 8 | Freelance Marketplaces | 3 | Fiverr still nothing first-party; signup behind a bot-check wall. |
| 9 | Developer Platforms | 4 | Lemon.io resolved 09-01 (excluded). Proxify, Gun.io refused on evidence. |
| — | Companies Hiring Directly | n/a | ~130 unresearched employers — the Tier-C demote + `noindex` work, footnoted below. |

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

**HireSava: decided 2026-09-01, deliberately left page-only — not a research
gap.** It already has everything the floor needs (verbatim quote, pay note,
difficulty, evidence URLs, tier A), re-verified live the same day (hiresava.com's
own footer: "A job board for South African Virtual Assistants"; homepage: "No
agencies. No middlemen."). The blocker isn't evidence, it's fit: `kind='board'`,
the only row in the DB with that value — every one of the 9 `agencies` rows is
`kind='agency'`, and that category's own reader-facing blurb ("They find the
work for you... paid by the employer, never by you") is the opposite of how
HireSava works (you apply to listings yourself; pay is whatever the individual
employer offers). `freelance-marketplaces` doesn't fit either — HireSava
handles neither the contract nor the payment. Wellington's call: leave it
page-only rather than force a categorisation. **Do not set
`platform_category` on HireSava without a new decision from him.**

**Lemon.io: resolved 2026-09-01, excluded.** The direct attempt this section
used to call for is done. Three first-party statements — their homepage twice,
and separately their actual developer application flow at me.lemon.io, not
just marketing copy — all name a region list that never includes Africa
("Europe, LatAm, the US, and Canada"; "North America, Europe, Latin America,
and Asia"; "the US, Canada, and Europe"). None is phrased as an exclusion, and
the list shifts slightly between pages, but it is first-party and repeated
three times, stronger than the two secondary sources this used to rest on.
Recorded as `sa_accepted=0`, tier B, developer-platforms, difficulty hard;
page test-built and screenshotted clean. Committed to both repos, not yet
through a real pipeline build.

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
Labs ranked keywords, three live SERPs), location 2710 ZA, Aug 2025 – Jul 2026,
$0.1345 spent. **Raw data and the full write-up live in `seo/`.** What the study
*changed* sits on CLAUDE.md's OPEN list — the accelerating-brand-terms item, the
unbuilt-demand item, the content-floor item. What is kept here is the evidence
behind them and the cautions that outlive them.

71 of 106 returned volume, 35 returned null, **none returned a measured zero**.
A null is "Google Ads has no data", not proof of no demand. 50,380 distinct
monthly searches once three Google-aggregated duplicate pairs are removed —
**summing the raw response gives 73,480 and is wrong.**

| Theme | n | Volume | Reads as |
|---|---:|---:|---|
| A. Head terms | 10 | 26,140 | The whole market, and it is real |
| E. Platform brand + SA | 37 | 13,950 | Concentrated, not broad |
| D. Category / work type | 26 | 6,760 | Maps to pages that exist |
| B. Entry level | 10 | 1,780 | The stated user, modest volume |
| F. Trust / scam | 8 | 1,000 | One term carries it |
| G. Payout rails | 5 | 660 | Thin |
| **C. Foreign currency / pay** | 10 | **90** | **The differentiator has no demand** |

### The caution that outlives the study

**The positioning cannot be the acquisition channel.** The site's proposition is
remote work *paid in foreign currency*, and that intent is close to invisible in
search: 7 of 10 Theme C keywords returned no data, including `jobs that pay in
dollars south africa` and `remote jobs paying in usd south africa`; the three
with volume total **90 a month**. This does not make the positioning wrong — it
is still what makes the site worth using once someone arrives, and a real
differentiator against PNet. **People search "remote jobs south africa" and find
out about the dollars afterwards.** Build acquisition on Theme A and D language;
keep the currency framing for the page itself.

**The platform-page bet only half-holds.** 86% of Theme E sits in four platforms
(Cherry Assistant, Somewhere, Upwork, TELUS Digital), and the 13 floored
platforms returning no Google Ads data at all are named in the OPEN list's
content-floor item —
every AI-training platform the site leaned hardest on. Those pages earn their
keep for a reader already on the site; they are not a traffic source.

### The two accelerating platforms — the evidence

Both top rows were checked against a live SERP rather than assumed: `cherry
assistant` returns cherryassistant.com at 1, `somewhere jobs` returns
somewhere.com at 1, 2, 3 and 6 — people looking for those companies by name.

| Query | 12-mo avg | Last month | Trend | On the site |
|---|---:|---:|---:|---|
| `cherry assistant` | 5,400 | **27,100** | **+515%** | Floored page, ~20 jobs |
| `somewhere jobs` | 2,400 | **8,100** | **+1,355%** | Floored page, 429 jobs |
| `telus digital south africa` | 1,600 | 1,300 | +13% | Floored page |
| `upwork south africa` | 1,900 | 880 | declining | Floored page |
| `virtuhire` | 1,000 | 1,000 | −4% | Floored page, 100 jobs |

### Treat KD as a filter, never as a forecast

DataForSEO puts `remote jobs south africa` at **KD 7 against 14,800 a month**,
which would be extraordinary. The live SERP is PNet, Indeed, RecruitMyMom,
LinkedIn, CareerJunction, Remote Recruitment, Careers24, HireSava, beBee —
saremotejobs.co.za is **not in the top 20**. KD is computed from the backlink
profiles of the ranking pages, and those are thin category listings on enormous
domains. Worth noting: **remoterecruitment.co.za holds position 6 on the head
term** — the operation Wellington applied to and found scammy. A live argument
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
on the last-month column, not the average.** The zero-ranked-keywords baseline
all of this is measured against is the OPEN list's re-run-the-baseline item.

**"No dedicated page" turned out to mean two different things — live SERP
check, 2026-09-01, before writing anything.** KD alone doesn't say what kind of
page wins; it's computed from the ranking pages' own backlink profiles, and
this table's "KD under 15" reads as uniformly easy when the actual competition
is not uniform at all.

`online jobs south africa`, `work from home jobs south africa`, `remote work
south africa`, `part time online jobs south africa` and `entry level remote
jobs south africa` all pulled the **same** top-10 on a live South Africa SERP:
Indeed, LinkedIn, Pnet, CareerJunction, Careers24, SimplyHired —
`remoterecruitment.co.za` present on three of the five — plus two niche
directories already outranking us with the same pitch we have
(`remote4africa.com`, `remoteafrica.io`). One of Pnet's URLs
(`/jobs/work-from-home-jobs`) placed on more than one of these SERPs, which is
Google itself telling us these five queries are one intent cluster, not five.
**This is the Cherry Assistant/Somewhere problem again — authority, not
content** — five new pages fighting five slices of the same cluster would
cannibalise each other and still lose to sites with orders of magnitude more
backlinks. Building them is not recommended.

`online jobs for students south africa` is the one that reads differently. The
SERP has real editorial content in it — a FundiConnect listicle from March
2023, stale and generic, still holding a top-10 spot — which means curation
beats raw listing volume here in a way it does not on the other five. This is
what the site can actually do that Indeed can't: point at our own verified,
entry-level and part-time-friendly platforms by name, with real evidence
behind each one.

**Built and approved 2026-09-01, pushed.** `guides_content.py`: "The Online
Jobs South African Students Can Actually Get"
(`online-jobs-for-students-south-africa`) — ten already-verified "easy"
platforms grouped by shape of work (tutoring, task/testing, one fixed-hours
option), every claim traced to existing `sa_quote`/`pay_note` data, nothing
new researched. `topic: "general"` since it spans five `platform_category`
values and the linking mechanism only supports one exact match. Wellington
reviewed the screenshot and approved shipping it. Deploy triggered as run
`33517113733`. **Confirmed live 2026-09-01** — direct fetch of
`/guides/online-jobs-for-students-south-africa/` returns 200 with the
correct title.

`paid online surveys south africa` was never a page-building question. The
"KD 0, no dedicated page" framing made it look like the other five; it isn't —
the site has not researched a single survey platform, so there is nothing to
write yet. This is a platform-research task (the same verbatim-quote,
one-at-a-time process as every other category), not a content or template one.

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
- **5.6 Visible breadcrumbs.** JSON-LD is confirmed full coverage 09-01
  (117/117 companies, 1121/1121 jobs, 7/7 categories, 8/8 platform-category,
  4/4 guides); this needs CSS, which lives in the **site repo**, not the
  pipeline repo.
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

### Sequencing

**Content ahead of the remaining technical items** (Wellington, 2026-08-25);
**traffic acquisition ahead of housekeeping** (2026-08-30). The ordered list is
CLAUDE.md → OPEN, and the two items that would move readers soonest are both
blocked on Wellington: Bing Webmaster Tools and Facebook groups.

---

## OPEN QUESTIONS — nobody has answered these

**Questions only.** Anything already decided is a task and belongs on CLAUDE.md
→ OPEN, not here. A second list is a bug.

- **Does CF Web Analytics report every distinct `/go/` path, or truncate?**
  Unanswered since 08-25. Determines whether outbound-click data is usable.
- **Should `/contact/` go back in the sitemap?** It was dropped on 08-25
  *because* it had zero in-links; 5.5 gave it a footer link, so the premise no
  longer holds. A judgement call, deliberately not taken.

**Answered, do not re-ask:** job pages pass Google's Rich Results Test
(`rich=PASS ['Breadcrumbs', 'Job Postings']`, 08-31) · the site is indexed and
Search Console has real data · search volume for the employer cluster is
measured in `seo/`. **`autoAppliedFilters` is a dead end, checked live
2026-09-01** — it comes back `{}` on every query tried, including one that
returns 1,174 results. A working `location=` parameter DOES exist and does
filter server-side, but it filters on the job's own stored location field
(where the posting or company is based), not on who may apply — feeding it
`location=South Africa` mostly surfaces on-site and hybrid SA-domestic roles
(Rule 2 would reject nearly all of them) and misses the entire class of
foreign-based, remote, open-to-South-Africa listings that is the actual
discovery target. It does not beat phrase-matching; see the search-phrases
footnote for what the real bottleneck turned out to be instead.

---

## FOOTNOTES TO CLAUDE.MD'S OPEN LIST

Only where the one-liner in CLAUDE.md is not enough. **Referenced by name, never
by number** — the OPEN list was renumbered once and every numeric cross-reference
in this section silently rotted, six of eight pointing at the wrong item.

**The link-verdict backlog.** 313 published jobs have never been
link-checked (bot snapshot, checked directly 2026-09-01 after run
`33517113733`), up from 294, 258 (08-31), 191 (08-30), 51 (08-29), still
almost entirely on `jobs.workable.com`. **This is expected, not a
regression** — the budgeted checker only spends its per-host cap
(40/night on that host) against a backlog that also grows every night new
jobs publish; the backlog climbing while the checker works correctly are not
in tension. **The retune itself is now confirmed working**: run
`33517113733` checked 63 links and came back Alive 60 / Dead 1 / Unreachable
2 — unreachable down to ~3% from ~34% before the widened spacing. Full
numbers in pipeline-traps §4. Closed as of 09-01; nothing left to verify
here unless the ratio regresses.

**The entry-level rewrite.** Done 2026-09-01, pushed. Seven already-indexed
category-slice pages relabelled "Entry-Level" → "No Experience Needed" at the
one shared `CATEGORY_SLICE_DEFS` tuple, matching where the 08-31 keyword study
found the actual demand (they said "Entry-Level" twelve times, "no
experience" twice). URL slugs untouched on purpose. Rendered and screenshotted
clean. **Sized honestly at ~1,780/month across 10 terms** — the ~5,900 first
claimed summed 68 near-identical variants Google collapses into one query.

**The search phrases — the real bottleneck was the storage gate, but only for
`south africa` itself; the other four phrases were never blocked by it.**
`south africa` found 319 of 323 new rows; the other four produced four
between them. Full finding (measured live against Workable's public API, no
LLM cost) in pipeline-traps §5. The 09-01 20-row sample said "loosen the gate
to check description text"; the follow-up measurement against full
production page budgets (1,472 deduped candidates) said that's only half
right — checking description text against `SA_TERMS` recovers 289 real
candidates (almost all from `south africa` itself, 61% → 99%), but checking
the same text against `GLOBAL_TERMS` (the change that would actually touch
the other four phrases) sampled as close to 100% noise: region-restricted-
elsewhere roles and coincidental matches, the exact false-positive shape
behind the 2026-08-22→08-24 CI deadlock. **Shipped 09-01: `SA_TERMS` added
to the description check; `GLOBAL_TERMS` stays title+department-only.** The
other four phrases' near-zero yield stands — their results genuinely don't
mention South Africa, so there was nothing for this fix to recover there.
Check `data/runs.md`'s next `workable_search` stored count against the
~140/night baseline before trusting the fix did what the measurement
predicted.

**Referral codes.** 2 of 36 floored platforms carry one (AfterQuery,
Mercor). Wellington supplies every code. **A referral must never change which
platform we recommend or what we say about it.**

**`lastmod`.** Re-checked 2026-09-01 per the item's own warning, and the 08-25
"fix" doesn't actually work: full finding in pipeline-traps §6.
`jobs.last_seen_at` is a nightly liveness stamp, not a content-change marker,
so it still moves to today for nearly every published job on nearly every
run - the same practical failure under a different mechanism. A real fix
needs a new column and a normaliser write-path change. **Deliberately not
built 09-01** - bigger and riskier than everything else fixed that day, for a
signal Google already treats as a hint at best.

**The Tier-C long tail and the thin-page `noindex` are one item, not two** — they
were footnoted separately here with figures that did not match. ~130 unresearched
employer companies, 43 with published jobs, 27 with fewer than three. The 08-30
audit measured **51 pages** matching `platform_category IS NULL AND job_count <
3`: a near-empty grid with no researched prose, scoring ~20/100 for citation
readiness against 85 for the floored pages. `noindex` sits on **0 of 115** live
company pages. **The mechanism already exists at `build_site.py:749`**, which
emits `noindex,nofollow` for other page types — reuse it with `follow`.
Reversible. **Count coverage against the 51, never presence.**

**The icons.** `favicon.ico`, `apple-touch-icon.png`, `icon-192.png`
and `icon-512.png` all carry opaque white corners because `make_brand_assets.py`
screenshots without `omit_background=True`. `icon.svg` is fine and masks the
problem in browser tabs, but **the ICO is what Google results, bookmarks and
Windows shortcuts use**. Fix needs care: **`apple-touch-icon.png` must STAY
opaque** (iOS masks it; transparent renders black on some versions) and the OG
card must keep its background because JPEG has no alpha.

**Assist World's 96 published jobs carry no pay figures** because none of their
postings state one. Correct behaviour, not a bug — do not "fix" it.

**The meta-description truncation is fixed** (pipeline-traps §6 has the
finding); **the `BreadcrumbList` half of this item is also now fixed
(2026-09-01, `1695c83`).** The old wording ("category-slug pages") was
imprecise about where the real gap was - a full coverage grep against
`site-output` (not a spot check) found `/companies/*` at 117/117 and
`/categories/*` at 7/7 already fine, and the actual 0-coverage pages were the
8 top-level platform-category pages (`/ai-training/` etc., built by
`build_platform_category_page()`) and the 4 guide pages
(`build_guide_page()`) - both page types simply never wired up, not a partial
bug. Added one `breadcrumb_ld()` call to each builder, mirroring each page's
own visible back-link; confirmed locally that every affected page renders
exactly one well-formed block (checked raw JSON-LD text, not `json.loads`).
Pushed; not yet confirmed live - check after the next build.
**Still not centralised in a shared helper** beside `company_crumbs()` - each
page-shape builder still carries its own `breadcrumb_ld()` call, the same
failure shape that shipped breadcrumbs to 17 of 73 company pages once
already. Low priority since coverage is now complete, but a future page-shape
addition should add to a shared helper, not repeat the per-builder pattern.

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
about what is missing; without that file each one re-interrogates Wellington on
audience, voice and positioning these two docs already answer. A prerequisite,
not an optional extra.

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
| 2026-09-01 | Housekeeping. Found a whole session's SEO work uncommitted and the site repo 10 commits behind on a dead branch. 0.93 GB of stale backups removed. Two handoffs and three root docs deleted. **CLAUDE.md cut 815 → 214 lines**, traps moved to a skill. This file cut 1,438 → 464, then leaned again to ~370: six of eight footnote cross-references were pointing at the wrong OPEN item after the renumber, Tier-C was footnoted twice with figures that disagreed, and two settled tasks were sitting in OPEN QUESTIONS as a second list. **Later the same day**, a priority-order pass worked the OPEN list top to bottom: closed `8bf7be7`'s verification; found the link-check and search-phrase "raise the budget" advice both wrong (the real constraint in each case was a gate tripping inside its own limit, not a shortage of time or count — pipeline-traps §4-5); shipped a `trunc_meta()` fix for meta descriptions truncating mid-word live on Cherry Assistant's and Somewhere's own pages; relabelled the 7 entry-level pages to match measured demand; live-SERP-checked the "unbuilt demand" keywords and found five of six were one authority-gated cluster not worth building into, built a guide for the one that wasn't (students); resolved Lemon.io (excluded, three first-party quotes); and re-investigated `lastmod`, confirming the 08-25 fix doesn't actually work. Diagnosed-but-deliberately-not-shipped: the `worth_storing()` description-check (LLM-budget risk) and the `lastmod` content-change column (bigger pipeline change than the rest). Deployed via a full pipeline run (`33517113733`) triggered from a cleared cache. |
| 2026-09-01 (later) | Verification pass on `33517113733` once it finished: link-check retune confirmed working (63 checked, 60 alive/1 dead/2 unreachable, ~3% unreachable vs ~34% before — pipeline-traps §4 closed), students guide and Lemon.io page both confirmed live by direct fetch, normalise backlog fully drained (0 rows). Local checkout was 1 commit behind `origin/main` at session start (trap §10's own shape) — fetched and fast-forwarded before reading any state. Two more runs followed close behind: `33522920913` (workflow_dispatch, no new commit — nothing had changed in the ~10 minutes since) and `33525412012` (schedule, in progress as this was written) — re-check `data/runs.md` once that one lands rather than trusting this row's counts indefinitely. |
| 2026-09-01 (evening) | Shipped and pushed: `worth_storing()`'s description check (`9f5cf15`); `BreadcrumbList` on the 8 platform-category and 4 guide pages, confirmed rendering correctly in a local build (`1695c83`) — **not yet confirmed live**, a `--build-only` run (`33532963783`) is queued behind an already-running full run (`33530614139`, triggered to verify the `worth_storing()` fix); both were still in progress when this line was written. Item 2 closed: checked every remaining un-floored, non-refused company (one left, HireSava) and found it genuinely doesn't fit any existing `platform_category` — Wellington decided page-only (`f683075`). **Item 4 in progress, not yet committed**: content.md's H-2 (demote Somewhere's employer-facing "$18,000/year" pitch out of the eligibility quote — it's already in `pay_note`, so this is a pure trim) and a M-1 pilot (`pay_bottom_line`/`money_bottom_line` columns, a "Bottom line:" lead rendered above each floor block — eligibility and difficulty derived mechanically from `sa_accepted`/`intake_open`/`difficulty` with zero new-fact risk, pay/money hand-written per company) are drafted and smoke-tested against a local DB, migration and template code written, **screenshot verification against a real render still pending** before this is committed — do not treat item 4 as done from this row. M-2 (the "Checked against" heading) checked live and confirmed **not a bug** - it's a label followed by a source-link list; a text extractor just doesn't render lists well. The actual missing piece (a date next to it) is already item 9's `dateModified` work, not a separate fix. |
