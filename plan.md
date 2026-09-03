# PLAN — saremotejobs.co.za

**The todo list is `CLAUDE.md` → OPEN.** This file is the *why*: product
spec, blocked-category evidence, the roadmap, and unanswered questions.
History is one line per session at the bottom — the durable lesson from each
goes to `.claude/skills/pipeline-traps/`, the number to CLAUDE.md STATE.
**Every figure here is a snapshot, never transcribed into page copy** — page
copy computes its numbers at build time or doesn't state them.

---

## THE PRODUCT — what a platform page must be

A directory of **platforms a South African can join**, grouped by category.
Each stands on its own whether or not it has jobs open right now; jobs are
the freshness layer underneath. Section order and eligibility/pay/CTA rules
live in the page template and CLAUDE.md Rules 1–3 — not repeated here.
Edge cases worth knowing: `/companies/way-with-words/` (closed-intake,
three-state CTA), `/companies/superprof/` (blog-comment quote, the thinnest
evidence that ever cleared Rule 1), `/companies/somewhere/` (429 jobs).

---

## MEASURED DEMAND — the keyword study, 2026-08-31

106 keywords priced through DataForSEO, location ZA (raw data: `seo/`). What
it *changed* is on CLAUDE.md's OPEN list; kept here is the evidence. 71/106
returned volume, 35 null, **none measured zero** — null means "no Ads data",
not "no demand". 50,380 distinct monthly searches once three
Google-duplicated pairs are removed (the raw sum, 73,480, is wrong).

| Theme | n | Volume | Reads as |
|---|---:|---:|---|
| A. Head terms | 10 | 26,140 | The whole market, and it is real |
| E. Platform brand + SA | 37 | 13,950 | Concentrated, not broad |
| D. Category / work type | 26 | 6,760 | Maps to pages that exist |
| B. Entry level | 10 | 1,780 | The stated user, modest volume |
| F. Trust / scam | 8 | 1,000 | One term carries it |
| G. Payout rails | 5 | 660 | Thin |
| **C. Foreign currency / pay** | 10 | **90** | **The differentiator has no demand** |

**The positioning can't be the acquisition channel** — "paid in foreign
currency" is barely searched (Theme C, 90/mo). That doesn't make it wrong,
it's what makes the site worth using once someone arrives. Build acquisition
on Theme A/D language ("remote jobs south africa"), keep currency framing
for the page itself.

**The platform-page bet only half-holds.** 86% of Theme E sits in four
platforms (Cherry Assistant, Somewhere, Upwork, TELUS Digital); the 13
un-rankable floored platforms (OPEN item 1) earn their keep on-site, not as
a traffic source.

**Two platforms are visibly accelerating** (live-SERP-checked, both rank #1
for their own name):

| Query | 12-mo avg | Last month | Trend | On the site |
|---|---:|---:|---:|---|
| `cherry assistant` | 5,400 | **27,100** | **+515%** | Floored, ~20 jobs |
| `somewhere jobs` | 2,400 | **8,100** | **+1,355%** | Floored, 429 jobs |
| `telus digital south africa` | 1,600 | 1,300 | +13% | Floored |
| `upwork south africa` | 1,900 | 880 | declining | Floored |
| `virtuhire` | 1,000 | 1,000 | −4% | Floored, 100 jobs |

**Treat KD as a filter, never a forecast.** `remote jobs south africa` reads
KD 7 at 14,800/mo, yet the live SERP is PNet/Indeed/LinkedIn/etc and we're
not top 20 — KD reflects the ranking pages' backlinks, not how hard *we'd*
rank. **remoterecruitment.co.za holds position 6** there — the operation
Wellington applied to and found scammy, a live argument for guide 3.

**Winnable and unbuilt — 150+/mo at KD under 30** (33 keywords, 49,000
combined; rank on last-month, not average — the baseline for OPEN item 4's
re-run):

| Keyword | Avg/mo | KD | What exists |
|---|---:|---:|---|
| `online jobs south africa` | 5,400 | 11 | No dedicated page |
| `work from home jobs south africa` | 2,900 | 7 | No dedicated page |
| `remote work south africa` | 1,900 | 10 | No dedicated page |
| `paid online surveys south africa` | 1,900 | 0 | No category — no survey platforms researched |
| `part time online jobs south africa` | 720 | 5 | No dedicated page |
| `legitimate work from home jobs south africa` | 720 | 14 | Guide 3 territory |
| `online jobs for students south africa` | 390 | 3 | Shipped 09-01 — see History |
| `entry level remote jobs south africa` | 210 | 7 | No page, +75% trend |

**Live-SERP-checked 09-01 before building any of these:** five of the eight
pull the **identical** top-10 (Indeed/LinkedIn/Pnet/Careers24/SimplyHired,
`remoterecruitment.co.za` on three of five) — one authority-gated cluster,
not five opportunities, would cannibalise itself and still lose on
backlinks. **Not recommended.** The sixth, students, had real (if stale)
editorial content still holding top-10 — curation beats raw listing volume
there, which is why it was worth building, and it's already shipped.

---

## THE ROADMAP

### Shipped — do not redo

Phases 0–4 (measurement, JobPosting/OG/sitemap, FAQPage/Organization/
BreadcrumbList/ItemList) plus **5.1** homepage→category, **5.2** job→guides,
**5.5** footer links, **6.1–6.3** category slices, **6.7** guide tokens,
**7.1** WhatsApp share. The trap each produced lives in
`.claude/skills/pipeline-traps/`.

### Phase 5 — internal linking, what's left

- **5.3 Company → job-category chips.** 28/117 pages. Somewhere alone spans
  8 categories at 22–115 jobs each.
- **5.6 Visible breadcrumbs.** JSON-LD coverage is done (numbers in
  CLAUDE.md item 15); needs CSS in the **site repo**. Rendering isn't
  centralised — each page-shape builder repeats its own `breadcrumb_ld()`
  call instead of sharing a helper, the shape that once shipped breadcrumbs
  to only 17/73 pages. Next new page shape should share a helper.
- **5.7 "Similar {category} roles."** 16/60 sampled job pages. Somewhere
  holds ~40% of all jobs, so company-siblings alone keeps half the site
  linking only to itself.

### Phase 6 — content and programmatic SEO within the verbatim rule

**The verbatim rule binds claims about a named platform's SA stance — not
DB-computed counts, job attributes, or generic role descriptions.** No
template may carry a hand-written sentence about a specific platform — that
broke the guides once. `CATEGORY_BLURBS`/`compute_guide_tokens()` in
`build_site.py` are the pattern: DB values resolved at build time.

- **6.4 Skill/tool pages** — curated allowlist of ~15–20, never
  auto-generated. Head terms are worthless as queries; the searchable ones
  are tools (Excel, HubSpot, Canva, Salesforce, Python...).
  **`job_skills` needs case-folding/deduping in `normalise_jobs.py` first.**
- **6.6 Fill `/faq/`** (a 3 KB stub, already in the sitemap) from the DB:
  verified-platform count, whether the site charges or is the employer
  (both no), eligibility method, re-check cadence (21 days). Mark up as
  `FAQPage`.
- **6.8 Guide 4** — what "remote" excludes for South Africans, reading an
  eligible-countries field, entry-level with no experience, pay here (all
  computed). **Payment-rail articles stay absent** — need Wellington's review.
- **Do NOT build `/specialty/` pages** — 2,911 distinct free-text values
  (`Sales` / `Sales and Business Development` / `Sales Development` as three
  strings). Normalisation project first.
- **Do NOT build company × category pages** — 20 combos clear 8 jobs but 8
  are Somewhere, near-duplicating both the company and category page.
- **The gate against doorway pages:** a slice page needs a minimum job count
  enforced *in code*, and must vanish when it drops below.

### Phase 7 — off-site distribution

Organic search on a young domain with no backlinks is slow no matter how
good 1–6 are. **The fastest realistic traffic is not search.**

- **7.2 Facebook Groups** (Wellington's own account, never sign him up) —
  post value, not links: "12 admin roles this week that name South Africa",
  link once.
- **7.3 A weekly digest — do NOT build unasked.** No email lists until
  there's real traffic.
- **7.5 Never buy links, swap directories, or spin up satellite sites** — a
  "we do not fabricate" site can't afford a link profile that looks bought.
- **7.6 Digital PR, later.** The linkable asset is an honest negative
  finding — *"of N listings open to South Africans, M publish no pay
  figure"* — checkable, the kind a SA careers publication would cite.
- **7.4 AI crawlers — nothing to change.** Cloudflare's managed `robots.txt`
  (in neither repo) blocks training bots only (`GPTBot`, `Google-Extended`...);
  citation/search crawlers (`OAI-SearchBot`, `Googlebot`...) are allowed.
  **It's a dashboard toggle, not a commit** — if switched off, nothing in
  git history shows it.

## NOTES ON OPEN ITEMS — the "why" behind the terse ones

**`lastmod` — fixed 2026-09-02, folded out of OPEN.** Got wrong twice before that, which
is the part worth remembering. Until 08-25 every URL carried the build date.
The 08-25 fix moved it to `jobs.last_seen_at` and looked done — but
`mark_seen()` stamps that every night a scraper still *sees* a posting listed,
so it is a liveness stamp, not a content-change marker: 1,078 of 1,115
published rows carried yesterday's date and 1,249 of 1,293 sitemap URLs still
claimed to have changed last night. **The same bug, one column further along,
and it survived because nobody measured the output.**

The fix is `jobs.content_changed_at`, written by `normalise_jobs.py` only when
the freshly normalised values actually differ from what is stored
(`content_stamp_for()`, compared against `CONTENT_COLS` — not merely because a
row was re-processed, since `fix_ray_ai_source_uid.py` clears
`normalised_hash` on purpose), and by the two paths that take a live job down
(`expire_jobs.py` and the link gate), which now also set `retired_at` so a job
*leaving* a page counts as that page changing. Rows predating the column stay
NULL and fall back to `posted_at` → `first_seen_at`: we have no record of them
changing, and inventing one would be inventing the signal.

**And it was wrong a third time, found 09-02 while shipping item 8.** The job
URLs were fixed; the 37 platform pages were not, because `company_own_lastmod()`
max'd `verified_at`/`updated_at` and **both** were clocks — `backfill_platforms.py`
rewrites them on every nightly pass. That put 50 of 1,293 URLs back on the build
date (37 platform pages, plus the 13 hubs that aggregate them). It survived the
item-1 verification because that test restored a snapshot into a scratch tree and
**never ran the script that does the stamping** — a measurement that could not
fail. `verified_at` is now hand-written research (`researched=` per PLATFORMS
entry); `company_own_lastmod()` takes it by *precedence*, not `max()`, so
`updated_at` still serves the 354 zero-job companies where it is honest (a real
2026-08-13..08-31 spread) and can never come back for the 37 where it is not. The
test that would have caught all three failures: **re-run `backfill_platforms.py`
and rebuild — the sitemap must come back byte-identical.** It does.

Company/category/platform-category pages take the newest date among what they
list plus that retirement stamp; a company with no jobs (258 of them) reports
when its own row was last touched instead of falling through to the build
clock. Hubs take the newest date they aggregate. `/about/` and `/faq/` still
carry the build date — hand-written copy with no tracked edit date, 2 URLs,
deliberately scoped out.

Verified against a restore of the bot's own snapshot, in an isolated tree:
**187 distinct lastmod dates against 1,293 URLs, 2 on the build date**; a
second build with no data change produced a byte-identical sitemap; and
changing one job plus retiring another moved exactly 11 URLs — the job, both
companies, both categories, and the hubs that aggregate them. Worth being
plain about the value: GSC validates 6 JobPosting items against 1,105 pages
that emit them, so discovery, not freshness signalling, is what limits this
site. This was a correctness fix.

**Tier-C long tail / thin-page `noindex` (item 10).** One item, not two. The
08-30 audit measured **51 pages** matching `platform_category IS NULL AND
job_count < 3` — near-empty grids. `noindex` sits on 0/115 live company
pages; the mechanism already exists at `build_site.py:749` (emits
`noindex,nofollow` elsewhere) — reuse it with `follow`. Count coverage
against the 51, never presence.

**Open questions.** Does CF Web Analytics report every distinct `/go/` path
or truncate (unanswered since 08-25 — determines if outbound-click data is
usable)? Should `/contact/` go back in the sitemap — dropped 08-25 for zero
in-links, but 5.5 gave it a footer link since (a judgement call, not taken).

**The skill pack.** `marketing-skills@marketingskills` v2.11.0, user-scope
since 2026-08-25, loads at session start (restart to pick it up). Every
content skill reads `.agents/product-marketing.md` first and only asks
about what's missing — skip that file and each one re-interrogates
Wellington on audience/voice/positioning it already answers.

## HISTORY — one line per session

| Date | What changed |
|---|---|
| 2026-08-20/21 | 240 → 788 published jobs. Somewhere solved (tRPC API). Cherry Assistant/RAY AI scrapers built. **Rand-only pay allowed.** Platform-led pivot; `_redirects` found serving 302s for every rule the site ever had. |
| 2026-08-22→24 | **The CI deadlock.** Cold cache → full re-normalise → timeout → cancelled → cold cache, three nights running. Fixed by `NORMALISE_LIMIT`. |
| 2026-08-25→27 | Phases 1–2 shipped, Search Console/Cloudflare Analytics connected, guides audited (two were claiming platforms with no evidence in the DB). 19 platforms then reached the content floor via the named-contributor method; RAY AI's `source_uid` bug found and fixed; Scalesource refused. |
| 2026-08-29/30 | Freshness split into three tiers; dead-link gate rebuilt around a per-host budget. First full audit run — the reported backlog turned out unmeasurable from the snapshot. |
| 2026-08-31 | Normalise parking (`66fed3d`) — 1,166 of the "1,811" backlog could never drain. `/companies/` retitle and `/outsourcing-to-south-africa/` built. |
| 2026-09-01 | Housekeeping (CLAUDE.md cut 815→214, this file cut 1,438→~200). `trunc_meta()` fix, entry-level pages relabelled, students guide shipped, five other "unbuilt demand" keywords shelved as one cluster, Lemon.io resolved (excluded), `lastmod` re-confirmed still broken. Verified live as run `33517113733` (link-check retune closed, backlog drained to 0). Evening: `worth_storing()` fix (`9f5cf15`, confirmed on `33530614139`); `BreadcrumbList` shipped (`1695c83`); HireSava closed page-only (`f683075`); content.md H-2/M-1 drafted, **not yet committed** — screenshot still pending. |
| 2026-09-02 | **`lastmod` fixed** (`jobs.content_changed_at`) — 1,249 of 1,293 URLs on one nightly date → 187 distinct dates, 2 on the build date; confirmed on the live sitemap after run `33604829275`, item folded out of OPEN and the whole queue renumbered. **content.md M-1/H-2/M-2 shipped** — 86 leads across 37 pages, Somewhere's employer pitch quote moved out of the top block, M-2 confirmed a text-extraction artefact rather than a bug. Copy approved by Wellington on a review page before it shipped. |
| 2026-09-02 | **geo.md finding 2 built and committed** (live on the next rebuild) — "Checked against these sources on [date]" plus `dateModified`, on 37 of 37 floored pages; FAQPage coverage confirmed 37/37 at the same time, which geo.md had flagged as untested. Required making `verified_at` honest first (it was a nightly clock, identical on all 37) and exposed the **third** `lastmod` clock, in `companies.updated_at`. Remaining GEO item: `llms.txt`, deliberately below items 6-7. **Two operational findings the same afternoon:** overlapping runs (`33641721349` dispatched 14:23, cron `33645531618` at 14:58) made the second fail at its snapshot commit — unmergeable conflict in `data/curated.sql`; the site deployed fine, only that snapshot was lost. And the snapshot's `link_status` is always one run stale, because `dump_db.py` precedes `build_site.py`'s link gate. |
