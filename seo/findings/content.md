# Content Quality Audit — saremotejobs.co.za

Method: DB facts supplied by the audit coordinator (treated as given, sourced from the
site's own snapshot) + 2 live page fetches (`render_page.py`, raw HTML, no JS render
needed — `is_spa: false` on both) + `content_quality.py` scoring on the extracted
prose of each. Sample size for live measurement: **n=2 pages** (`/companies/prolific/`,
`/companies/somewhere/`), chosen as the smallest and largest floored pages by HTML
weight. No thin (<3-job, unfloored) page was fetched live this session — findings on
that tier rely on the coordinator's DB counts and the shared-template architecture
documented in the codebase's own CLAUDE.md, not on a fresh fetch. State that
distinction if this report is relied on further.

## Content Quality Score

| Tier | Pages | Score /100 | Basis |
|---|---|---|---|
| Floored platform pages | 36 | **~82** (measured 77 / 96 on n=2) | `content_quality.py`: 0 filler, 0 AI-pattern flags on both samples |
| Unfloored, has-job fallback | 75 (51 of these <3 jobs) | **~35** (not directly measured — see caveat above) | Shared template, per CLAUDE.md: "no researched prose," near-empty grid |
| Site blended (weighted by page count, 36/116 ≈ 31% floored) | 116 | **~48** | Weighted average of the two rows above |

The single blended number is close to meaningless here — the real finding is that the
score is **bimodal, not mediocre-everywhere**. Treat the two tiers separately in any
prioritisation.

## E-E-A-T Breakdown (floored tier, n=2 measured; thin tier inferred from architecture)

| Factor | Weight | Floored /100 | Thin /100 | Evidence |
|---|---|---|---|---|
| Experience | 20% | ~80 | ~10 | Somewhere page states an original aggregate: "Across the 210 USD monthly figures on the South African roles we currently list, the typical band is $1,000–$2,500/month (10th–90th percentile)" — first-hand analysis of the site's own data, not boilerplate. Thin pages carry no equivalent. |
| Expertise | 25% | ~80 | ~15 | Correct, unglossed use of domain terms (OECD membership, employer-of-record, payment rails) plus self-correcting caveats ("likely an annual figure mislabelled as monthly — check the listing itself") that show genuine subject checking, not paraphrase. No author byline/credential was found in the fetched HTML (see Low finding below — inconclusive, sample truncated). |
| Authoritativeness | 25% | ~70 on-page / ~15 earned | ~15 | On-page citation practice is strong — every claim traces to a named, quoted primary source (Prolific's own eligibility page, Somewhere's own pricing page). External authority is not yet earned by anyone on the site: GSC shows 0 clicks and avg. position 63.5 over the sampled week, consistent with a 5-week-old domain with no backlinks. This is a site-wide ceiling, not a content defect — see finding C-1 below. |
| Trustworthiness | 30% | ~90 | ~35 | Prolific is presented as the platform this directory says **no** to — "South Africa is not on Prolific's supported-country list, and this is the one platform in this directory where the answer is no." A directory willing to say no to a platform is a real trust signal. Thin pages don't violate trust (jobs shown are still Rule-1/2/3/4-compliant), they just deliver none of the site's stated promise (eligibility, pay, payment rail, difficulty) — silence, not dishonesty. |

## AI Citation Readiness

| Tier | Score /100 | Why |
|---|---|---|
| Floored | ~85 | Both sampled pages use a fixed, quotable Q&A skeleton — "Can a South African join?", "What it pays", "How the money reaches you", "How hard is it to get in?" — each answered in 2–4 sentences with an attributed direct quote and a specific number. This is close to the ideal shape for an LLM answer engine to lift a self-contained, sourced answer. |
| Thin | ~20 | No claims to extract — a job title and an employer name are quotable as a listing, not as an answer to "can I do this" or "what does it pay," which is the query shape this site is built to answer. |

## Findings

### CRITICAL
None found in this pass. No fabricated facts, no keyword stuffing, no AI-pattern
flags on either sample — `content_quality.py` returned `ai_pattern_score: 0` and
`filler_score: 0` on both.

### HIGH

**H-1. The 51 near-empty company pages are a live liability on a domain that cannot
yet afford one, and the fix is already identified but unbuilt.**
51 of 116 sitemap-listed company pages render through the older fallback template
with fewer than 3 published jobs and no researched prose (coordinator-supplied DB
fact). CLAUDE.md's own architecture notes confirm this fallback is a single shared
template function ("`build_company_page()`'s pre-floor fallback template ... with
its own separate 'Open Roles (N)' heading and empty job-grid") — meaning most of
what these 51 pages contain is identical boilerplate, differing only by company name,
logo and 1–2 job cards. That is the QRG "Lowest" pattern almost by definition:
minimal unique main content, templated shell repeated at scale.
The domain is 5 weeks old with, per GSC (24–28 Aug), 53 impressions and 0 clicks at
an average position of 63.5 — effectively unranked. Since the March 2024 merge,
helpfulness is evaluated as a core-ranking signal across the site, not page-by-page
in isolation, so 51 near-duplicate shells sitting alongside 36 genuinely strong pages
is downside risk to the site's overall quality signal during the exact window when a
new domain's reputation is being formed, for a page tier that is not earning any
traffic to offset that risk.
Recommendation: `noindex, follow` on any company page with `platform_category`
unset AND published job count < 3. Reversible per-company the moment either
condition flips. Follow (not `nofollow`) so link equity still reaches the individual
job/apply links, which are the only thing on these pages with standalone user value.
Do not delete or hard-consolidate — real, rule-compliant job postings live there and
some may be landed on directly. This is CLAUDE.md's own thin-page `noindex` item, BUILT 09-14 on branch
`claude/keen-lamport-p1mapw` and awaiting merge ("noindex on 0
of 115 live company pages — not started"); this audit corroborates it and raises its
priority rather than surfacing something new.

**H-2. Verbatim employer-facing pitch quotes sit at the same prominence as
jobseeker-facing ones, and this plausibly explains the GSC intent mismatch.**
**RESOLVED 2026-09-02** - the $18,000/year employer figure is out of Somewhere's
top-of-page `sa_quote` and now appears only in "What it pays", where the
candidate-facing $1,000-$2,500/month band leads.
The Somewhere sample quotes, unhedged and near the top of the page: "You can hire
amazing full-time remote employees for around $18,000 USD per year in South
Africa." That is Somewhere's pitch to a hiring company, not to a candidate, and it
sits in the same paragraph block as the candidate-facing eligibility quote. GSC
(24–28 Aug) shows ~20 of 22 queries were employer-intent ("hire remote staff south
africa"), not job-seeker intent, and 38 of 53 impressions came from the UK versus 8
from South Africa — a pattern consistent with the page currently reading, to Google,
as much like an outsourcing-agency research page as a jobseeker resource. This is a
genuine content-framing issue, not a technical one: the evidence-first style
correctly insists on quoting primary sources, but it doesn't yet subordinate the
employer-facing quote to the jobseeker framing the site exists to serve.
Recommendation: keep the quote (it is truthful, sourced, and relevant context on
what the client pays) but move it out of the top-of-page prose into the "What it
pays" evidence footnote, where the candidate-facing $1,000–$2,500/month figure is
the lead number, not the $18,000/year employer figure.

### MEDIUM

**M-1. Readability sits above where the stated audience needs it, and the
evidence-first voice is the reason.**
**RESOLVED 2026-09-02** - 86 plain-language leads now ship above the dense
blocks on all 37 floored pages, caveats untouched. 27 of an initial 69 written
leads were cut where the paragraph below was already one short plain sentence:
a lead there restates rather than simplifies.
Computed on the pre-listing prose of both samples (n=2, ~300 words each): Flesch
Reading Ease 50.5 (Prolific) and 56.6 (Somewhere) — "fairly difficult," roughly a
US grade 11–12 reading level, average sentence length 21–23 words. General guidance
for mass-market consumer content targets Flesch 60–70 (grade 8–9). The audience this
site names explicitly — an entry-level South African seeking a first remote job, in
a country where English is very often an additional language for that exact
demographic — sits below grade 11–12 as a comfortable reading level for a large
share of readers.
The cause is identifiable and is a genuine trade-off, not a simple writing fault: the
hedges and caveats that make this content trustworthy are also what makes it dense —
"likely an annual figure mislabelled as monthly — check the listing itself,"
"Confirm the payer, the rail and the currency at offer stage." These sentences are
exactly what the site's Rule 6 ("never invent a fact") and evidence-first identity
require, and stripping them would cut the thing that makes this content different
from every other remote-jobs listicle.
Recommendation: don't remove the caveats — add a 1–2 sentence plain-language lead
("Bottom line: ...") at grade 7–8 above each Q&A block, with the full evidence-dense
version retained immediately below it. This serves the stated reader without
weakening the trust signal, and gives AI citation systems both a short extractable
answer and the sourced detail to back it.

**M-2. "Checked against" renders as an orphaned heading in the crawlable text on
both samples — needs a visual check, not asserted as broken.**
**NOT A BUG, checked 2026-09-02** - the live page renders the heading followed
by `<ul class="floor-links">` carrying its real source URLs; the extraction
dropped the list, exactly as this finding suspected. No date is shown, but
adding one is the GEO finding's scope and is separately queued.
Extracted text on both pages contains the heading "Checked against" immediately
followed by unrelated content (Prolific: pay-structure text; Somewhere: a generic
"Expect a screening or vetting step" line) with no date or verification source
visible in the extracted text that follows. The DB carries `verified_at` and
`open_roles_checked_at` fields for exactly this purpose. This may be a trafilatura
extraction artefact (a value bound via markup that didn't survive plain-text
extraction) rather than a real rendering bug — not confirmed with a screenshot this
session, flagging for one. If the heading genuinely renders with no value attached,
it's a broken trust signal on a page whose whole selling point is "we checked."

**M-3. Somewhere's page weight (434 KB) is almost entirely one company's job grid,
which is a UX/crawl-efficiency question distinct from prose quality.**
Extracted prose is 882 words; the other ~430 KB is markup for 430 individual job
cards on one page (Somewhere holds 430 of ~998 published jobs sitewide — the single
most concentrated company by a wide margin). The prose itself is not thin — this is
a large-DOM problem, not a content-thinness problem. On a site targeting entry-level
South African users, a meaningful share of whom will be on mobile data, a single
430-KB company page is a real cost.
Recommendation: paginate or lazy-load the job grid past the first 20–30 roles; keep
the full prose block server-rendered and immediate.

### LOW

**L-1. No author byline or "about this page" credential was found in the fetched
HTML** — inconclusive, not a confirmed absence. The HTML capture was bounded (6,000
characters via `--max-text`), which may not have reached a footer-level byline. Worth
a full-page check before treating this as a real gap; if genuinely absent, it is a
missing Expertise/Trustworthiness signal Google's guidelines explicitly ask raters to
look for.

## Answers to the four questions

**1. Are the 51 thin pages a liability?** Yes — recommend noindex (not delete, not
consolidate). See H-1. The pages have earned zero clicks against 53 impressions
sitewide, contribute templated near-duplicate shells at a moment the domain has no
crawl-budget or reputation surplus to spend, and the fix (`noindex, follow` gated on
`platform_category IS NULL AND job_count < 3`) is cheap, reversible, and already
identified as open work (CLAUDE.md's thin-page `noindex` item; built 09-14,
awaiting merge).

**2. Is the 36-page floored content differentiated enough to rank?** On the two
pages measured, yes — genuinely, not just adequately. `content_quality.py` scored
77/100 (Prolific) and 96/100 (Somewhere) with zero filler and zero AI-pattern flags;
both contain original synthesis (Somewhere's own percentile pay-band calculation)
and named, verbatim, sourced quotes not obtainable by paraphrasing a competitor. The
content is not the bottleneck for this tier — external authority is (0 clicks, avg.
position 63.5, 5-week-old domain). This matches the coordinator-flagged open items
6–8 (GSC review, Bing Webmaster, Facebook groups): the floored tier is ready to rank
the moment the site has any external signal at all; more on-page work on these 36 is
not the highest-leverage next step.

**3. Does the evidence-first, caveat-heavy voice help or hurt the entry-level
reader?** Both, genuinely. It is the site's core Trustworthiness asset (Google:
"trust is most important") and its biggest asset for AI citation (self-contained,
attributed, checkable claims). Measured Flesch scores (50.5, 56.6) and grade level
(~11–12) sit above where a first-time, possibly-ESL, entry-level jobseeker reads
most comfortably. The fix is additive (a plain-language lead per section, M-1), not
subtractive — do not cut the caveats to fix readability.

**4. AI citation readiness of the floored pages?** Strong on structure and
substance — fixed Q&A headings, attributed verbatim quotes, specific figures,
self-correcting caveats an LLM can safely quote alongside the source. Estimated
~85/100 on the two pages sampled. (Schema/markup implementation of this structure —
FAQPage, JobPosting, etc. — is out of scope for this audit per the brief; a separate
specialist should confirm it's marked up, not just written this way.)

## Evidence log
- Live fetches: `render_page.py --mode never --json` on `/companies/prolific/` (655
  words extracted, `content_quality.py` overall_quality=77) and `/companies/somewhere/`
  (882 words extracted, overall_quality=96). `is_spa: false` on both — raw HTML fetch,
  no rendering needed.
- Readability computed on the first ~300 words of prose per page (before the job-card
  grid repeats): Prolific FRE 50.5 / FK-grade 12.0 / 23.2 words per sentence;
  Somewhere FRE 56.6 / FK-grade 10.7 / 21.6 words per sentence.
- DB-derived counts (432 companies, 116 with a page, 36 floored, 75 unfloored-with-jobs,
  51 of those <3 jobs, Somewhere 430/998 published jobs) supplied by the coordinator
  from the site's own snapshot and treated as given per instruction, not independently
  re-verified this session.
- GSC figures (53 impressions / 0 clicks / avg. position 63.5, query-intent and
  geography splits) supplied by the coordinator, not independently re-pulled.
