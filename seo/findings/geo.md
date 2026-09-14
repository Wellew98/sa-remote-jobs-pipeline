# GEO / AI-Search Readiness — saremotejobs.co.za
Audited 2026-08-30. Evidence: live robots.txt fetch, live HTTP probes with 17 distinct
crawler user-agents, rendered HTML/JSON of homepage + 6 platform pages (Prolific, Upwork,
Appen, Preply, Toptal, Mercor) via `render_page.py --mode auto`, direct byte-level
inspection of served HTML.

---

## 1. Robots.txt claim — CONFIRMED, with one correction to the brief's own framework

**The claim is right: every blocked token is a training/dataset crawler; every token that
drives a live AI-search citation is unnamed and falls through to `Allow: /`.**

Verified two ways:

**(a) Token-level, against each vendor's own documented bot taxonomy.** None of the
blocked tokens are the same string as the citation-facing product:

| Blocked (training) | Distinct citation/search token — NOT in robots.txt, therefore allowed |
|---|---|
| `GPTBot` (OpenAI training crawl) | `OAI-SearchBot` (ChatGPT search citations), `ChatGPT-User` (live browsing on a user's behalf) |
| `ClaudeBot` (Anthropic training crawl) | `Claude-SearchBot` (Claude's search/citation feature), `Claude-User` (live fetch on a user's behalf) |
| `Google-Extended` (opt-out of Gemini/Vertex training use) | `Googlebot` — unnamed anywhere in the file. Google has stated AI Overviews are grounded from the regular Search index built by Googlebot, not gated by Google-Extended |
| `Applebot-Extended` (Apple Intelligence training opt-out) | `Applebot` (Siri/Spotlight/Safari) — unnamed, allowed |
| `Bytespider`, `CCBot`, `meta-externalagent` | dataset/training crawlers with no live citation product tied to that token for this site's target surfaces |
| `CloudflareBrowserRenderingCrawler` | Cloudflare's own AI-rendering service, unrelated to third-party citation |

`PerplexityBot` and `Bingbot` are not named anywhere in the file at all — they match only
the wildcard groups.

**(b) Technical enforcement — tested live, not assumed.** I sent GET requests to
`https://saremotejobs.co.za/` with 17 different `User-Agent` headers, including every
blocked and every citation-facing token above (`GPTBot`, `OAI-SearchBot`, `ChatGPT-User`,
`ClaudeBot`, `Claude-SearchBot`, `Claude-User`, `PerplexityBot`, `Perplexity-User`,
`Googlebot`, `Google-Extended`, `Bingbot`, `Applebot`, `Applebot-Extended`, `Amazonbot`,
`CCBot`, `meta-externalagent`, `Bytespider`). **All 17 returned HTTP 200 with full page
content.** There is no Cloudflare WAF/firewall rule behind this — it is robots.txt-only,
advisory, and relies entirely on the requesting bot choosing to honour it. A non-compliant
scraper using any of the blocked tokens (or no declared token at all) is not stopped by
anything measured here.

**Net effect: the block costs approximately nothing in AI-search referral traffic**, because
(1) none of the tokens that actually feed ChatGPT search, Perplexity, Google AI Overviews or
Bing Copilot are named, and (2) even the named block isn't a hard technical wall — it's an
opt-out signal aimed at model-training ingestion specifically.

**One correction to the audit brief's own dimension table**: the brief lists "Allow for AI
search visibility: GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot" as one group. That
conflates two different things — `GPTBot` and `ClaudeBot` are documented as *training*
crawlers, not the tokens that drive ChatGPT-search or Claude-search citations. Scoring this
site down for blocking `GPTBot`/`ClaudeBot` would be scoring the wrong signal; the tokens
that matter for citation (`OAI-SearchBot`, `Claude-SearchBot`, `Claude-User`, `ChatGPT-User`,
`PerplexityBot`, `Perplexity-User`, `Googlebot`, `Bingbot`) are all unblocked here.

**`/go/` — does it actually apply to the second wildcard group?** Yes. Per Google's own
published robots.txt grouping rule ("If there are several groups in a robots.txt file
relevant to a specific user agent, crawlers internally merge the groups into one" — true
even when the groups are non-adjacent), a compliant crawler matching `User-agent: *` combines
**both** wildcard groups rather than letting the second overwrite the first. Combined ruleset
for any generically-matched crawler (which is all of the citation-facing bots above, since
none has its own named group) = `Content-Signal: search=yes,ai-train=no,use=reference` +
`Allow: /` + `Disallow: /go/`. So yes, outbound referral-redirect links are correctly kept out
of crawl scope for every search/citation bot, without touching the platform-page content
itself. This is working as intended and needs no fix.

**Severity: informational / no action required.** The reading in the brief is correct;
recommend no change to robots.txt.

---

## 2. Is llms.txt worth building here, or cargo cult?

Confirmed 404 on both `/llms.txt` and `/llms-full.txt`.

**What it would NOT buy:** No public documentation from Google, OpenAI, Anthropic or
Perplexity states that any of their retrieval or indexing pipelines consume llms.txt.
Google has said plainly it is not a ranking or indexing input, and Google AI Overviews are
sourced from the regular indexed HTML, not from a companion markdown file. It is not a
crawler directive — robots.txt already does that job — and it will not increase citation
frequency on a well-crawled site the way a Wikipedia entry or backlinks would.

**What it WOULD buy, concretely, for this specific site:** a clean, hand-curated,
prose-only index of the 36 platform pages (each already carrying a sourced eligibility quote
and named payment rail), stripped of nav/footer/CTA chrome. That is useful in two narrow,
real cases: (1) if a user or developer pastes the llms.txt URL directly into an LLM chat or a
RAG pipeline as a manual context source, they get a clean list instead of scraping the site;
(2) as a hedge if any of the major AI products later start consuming it (none currently do,
per above, but it is a live, evolving proposal). It costs almost nothing to produce — every
field it needs (slug, one-line description, sourced quote, payment rail) is already in the
database that `build_site.py` reads, so it's a small addition to the build step, not new
research.

**Verdict: low-effort, plausible-but-unproven insurance — build it once, don't expect it to
move the "53 impressions / 0 clicks" number, and don't report it to Wellington as something
that will.** The actual levers for that number are (a) brand-mention signals that are
currently near-zero for this domain (no evidence found in this pass of a Wikipedia entry,
Reddit presence, or YouTube mentions — all high-correlation signals per the brief's own
table), and (b) the site being three days into having any search-console data at all. Do not
let llms.txt work displace the traffic items in `plan.md` (Search Console reading, Bing Webmaster
Tools, Facebook groups) — those move the traffic number; llms.txt does not.

**Severity: Low.** Effort: Low (est. one script, reuses existing DB fields).

---

## 3. Passage-level citability of the platform pages

**What's already working, verified directly in rendered output:**
- **FAQPage JSON-LD is present and valid** on the Prolific page (`Question`/`Answer`/
  `FAQPage` types, `BreadcrumbList` also present) — this is exactly the structured format
  AI answer engines parse most readily for direct Q&A extraction.
- **H2s are already framed as the questions a reader (and an LLM) would ask**: "Can a South
  African join?", "What it pays", "How the money reaches you", "How hard is it to get in?" —
  three of four are already question-form.
- **Self-contained, sourced answer blocks are real, not aspirational.** Sampled directly:
  Appen's answer opens with the platform's own quoted location requirement ("Residing in
  South Africa" — the stated requirement on their live posting) before any elaboration.
  Upwork's opens by naming the exact excluded-country list and stating South Africa is not
  on it. Prolific's states the negative result in its own first sentence ("this is the one
  platform in this directory where the answer is no") before the supporting quotes. This
  directness is the right shape for extraction.

**Concrete gaps found:**

1. **Meta descriptions are systematically truncated mid-word, with no ellipsis, on every
   page sampled (6 of 6).** Byte-level check on the live HTML:
   - Prolific: cuts at "...product and brand feedback, a" (150 chars, mid-word "and")
   - Appen: cuts at "...uality work [em-dash] taken from a que" (150 chars, mid-word "queue")
   - Preply: cuts at "...ching brings you students. No " (150 chars)
   - Toptal: cuts at "...lti-stage vetting process (lan" (160 chars, mid-word "language")
   - Mercor: cuts at "...raining and evaluation project" (160 chars)
   - Upwork: cuts at "... on client-posted jobs - some " (160 chars)
   This is the same string feeding `<meta name="description">`, `og:description` and
   `twitter:description` on every page — a plain string-slice truncation with no
   word-boundary trim and no ellipsis. It is a real, reproducible bug (not a rendering
   artifact — confirmed against raw UTF-8 bytes; the file is correctly UTF-8-encoded
   throughout, so this is a truncation-length bug, not an encoding bug). A broken mid-word
   snippet in a Google/Bing SERP looks unpolished and works directly against click-through —
   relevant given GSC already shows 53 impressions and 0 clicks for the tracked window.
   **Severity: Medium. Effort: Low — truncate on a word boundary and append "…", or
   hand-cap the source string to ≤155 characters before it's ever written to these three tags.**

2. **No visible freshness or authorship signal on the platform pages themselves.**
**RESOLVED 2026-09-02**, on 37 of 37 floored pages: an eligibility-block line
reading `Checked against these sources on <time datetime="2026-08-22">22 August
2026</time>`, plus `dateModified` on the FAQPage JSON-LD, built from the same
variable so the two can never disagree (checked: 0 mismatches across 37).
Three corrections to this finding as written:
  - The date this proposed reusing did not exist. `companies.verified_at` was
    stamped with *today* by `backfill_platforms.py` on every nightly run, so all
    37 rows always carried one identical date - publishing it would have claimed
    a re-verification of all 37 platforms every night. It is now a hand-written
    `researched=` date per PLATFORMS entry, gated by `validate()` and seeded from
    the file's git history (7 real dates spanning 20 Aug - 1 Sep).
    `open_roles_checked_at`, the other field named here, is NULL on all 37 and
    has no writer at all.
  - The suggested wording "[Platform]'s own site" would be false on 10 of the 37:
    15 evidence URLs are third-party (Appen cites crowdgen.com, Toloka cites
    mindrift.ai, TELUS cites a South African jobs aggregator). "These sources" is
    true of all 37.
  - Fixing the same clock in `companies.updated_at` removed 50 of 1,293 sitemap
    URLs from the build date - a regression this audit did not look for.
 Direct
   grep of the rendered HTML for `dateModified`, `datePublished`, byline/author markup, or a
   visible "last verified" sentence returned nothing structured — only the bare word
   "verified" appearing once in body copy, not tied to a date. For a page whose entire value
   proposition is "this eligibility answer was true as of when we checked," the absence of a
   visible, dated verification line is a real gap for both human trust and for LLMs that
   weight recency on time-sensitive eligibility claims (platforms change country lists;
   Prolific's own page already documents this kind of policy churn). The brief notes guide
   pages carry `BlogPosting` + dates — the 36 platform pages, which are the site's actual
   highest-value citable asset, do not appear to get the same treatment.
   **Severity: Medium. Effort: Low-Medium** — add a visible one-line "Checked against
   [Platform]'s own site on [date]" near the top of each Q&A block (the underlying date
   already exists in the DB, since Rule 1 requires a sourced quote to have been checked
   against something), and mark it up with `dateModified` in the existing FAQPage/company
   schema rather than inventing new schema.

3. **Answer length is inconsistent, not tuned to the 134-167-word window the brief sets as
   the optimal AI-citation passage length.** Measured directly on the Prolific FAQPage
   block: the "Can a South African join?" answer is 187 words / 1,114 characters — visibly
   longer than the "What does Prolific pay?" answer at 89 words, and both exceed or undershoot
   the target band. This isn't a defect (the longer answer earns its length by stacking three
   separate sourced quotes for a "no" verdict, which is the hardest claim on the site to get
   right), but a pass to trim the eligibility answers toward ~150 words each — leading with the
   one-sentence verdict, then exactly the quotes needed to support it, cutting restatement —
   would put more of the 36 pages inside the window that's actually citable in one extract
   rather than needing a model to summarize a longer block itself.
   **Severity: Low. Effort: Medium** (36 pages, editorial pass, must preserve the sourced
   quotes verbatim per Rule 1 — this is a trim/reorder task, not a rewrite of claims).

**ANSWERED 2026-09-02, by the coverage grep this paragraph asks for:** 37 of 37
floored pages emit FAQPage, and exactly 37 of 117 built company pages do - the
count matches the floored count, so coverage is uniform and the pre-floor
builder is correctly emitting none. All 37 parse as valid JSON-LD and all 37
now carry `dateModified`.

**Not evaluated this pass, flagged as untested:** whether the FAQPage schema and question
headings are present on all 36 floored platform pages or only some — I confirmed Prolific
directly; Upwork's and Appen's `extracted_text` looked consistent in style but I did not
pull their raw JSON-LD. Given the codebase's own repeated "count coverage, not presence"
lesson (two page-builder functions exist for the same URL shape — `build_platform_page()`
vs `build_company_page()`'s pre-floor fallback), **do not assume schema coverage is uniform
across all 36 without grepping the built output for `FAQPage` count against the 36 count.**

---

## 4. `Content-Signal: ai-train=no` — enforcement reality

**No technical enforcement exists.** Confirmed by the same live probe as Section 1: a
request carrying the `ClaudeBot`/`GPTBot`/`CCBot`/etc. user-agent string still gets a 200 and
the full page — nothing reads the header or the Disallow rule and blocks the response at the
server or edge. The signal works only if the requesting company (a) parses it and (b)
chooses to comply. The major labs (OpenAI, Anthropic, Google) do publicly commit to
respecting robots.txt for their declared crawlers, so in practice the declared training bots
will likely self-exclude — but there is no barrier here against an undeclared user agent, a
third party redistributing a Common-Crawl-era dataset scraped before this signal existed, or
any scraper that simply doesn't check.

**Legal weight, not technical weight.** The comment block explicitly frames this as an
Article 4 EU DSM Directive reservation of rights — a real, formal TDM opt-out mechanism, but
one whose enforcement is through EU copyright law against EU-jurisdiction actors, not a
firewall. saremotejobs.co.za is a `.co.za` site with a South African operator; the practical
reach of an EU-directive opt-out for this specific site is limited and untested, not zero,
but not something to represent as "blocking" anything.

**One inconsistency worth noting:** the `Content-Signal` header is only emitted in the first
(Cloudflare-managed) `User-agent: *` group, not repeated in the site's own second `User-agent:
*` group. This doesn't create a rule conflict (Content-Signal and Allow/Disallow are
independent directive types, and per the merge behaviour in Section 1 both groups' directives
still combine for the wildcard), but it means the signal is not self-evidently permanent if
Cloudflare's managed block is ever edited or the site migrates off Cloudflare — it's
inherited infrastructure, not a deliberate first-party statement. **Severity: Low,
informational.**

---

## Summary of findings by severity

| # | Finding | Severity | Effort |
|---|---|---|---|
| 1 | Robots.txt block is training-only; citation crawlers unblocked; no WAF enforcement either way | Informational — reading confirmed, no fix needed | — |
| 2 | llms.txt/llms-full.txt both 404 | Low | Low |
| 3 | Meta/OG/Twitter descriptions truncated mid-word on 6/6 pages sampled, no ellipsis | Medium | Low |
| 4 | No visible dateModified/"last verified" line on platform pages (guides have dates, platform pages don't) | Medium | Low-Medium |
| 5 | FAQPage answer lengths inconsistent vs. 134-167-word citation-optimal window | Low | Medium |
| 6 | Content-Signal header only in Cloudflare-managed block, not restated in site's own group | Low | Low |
| 7 | FAQPage/question-heading coverage confirmed on 1 of 36 floored pages directly — coverage across all 36 not verified this pass | Untested — flag for next audit | — |

**Top-line answer to the brief's core question:** the training-crawler block costs this site
close to nothing in AI-search referral terms — the tokens that actually feed ChatGPT search,
Perplexity, Google AI Overviews and Bing Copilot are all unnamed and fall through to
`Allow: /`, and there is no hard technical block behind any of it regardless. The bigger
open items for AI-search visibility are not in robots.txt at all: truncated meta snippets
hurting CTR, no visible per-page freshness signal on the highest-value citable asset (the 36
platform pages), and — per the brief's own brand-correlation table — an apparent absence of
Wikipedia/Reddit/YouTube presence, which correlates far more strongly with AI citation than
anything in this robots.txt.
