# SEO — audit of 2026-08-30/31

Nothing in this folder changed the site. It is all measurement.

Two separate pieces of work ended up here and have now been reconciled: a
106-keyword DataForSEO batch (files at the top level, `BRIEF.md` and
`raw_*.json`), and a Search Console indexation audit (`seo-audit-*.html`,
`findings/`, `data/`). The keyword batch supplied the brand-term figures that
turned out to be the most important finding, so read them together.

## Start here

**[seo-audit-2026-08-30.html](seo-audit-2026-08-30.html)** — the report. Open it
in a browser, not a text editor. Three parts: the problem (three compounding
causes, each with its solution), the plan (nine steps with `build_site.py` line
numbers and a verification step each), and what not to spend time on.

Live copy: https://claude.ai/code/artifact/f61042e6-aaf3-42ee-a37f-71ea437975d3

## The finding that matters

There is real, low-difficulty demand for the agencies this site covers in most
depth — and Google has not read the pages that answer it.

| Search term | Volume/mo | Difficulty | The page that answers it |
|---|---|---|---|
| cherry assistant | 5,400 | 0 | **Indexed** |
| somewhere jobs | 2,400 | 3 | **Unknown to Google** |
| upwork south africa | 1,900 | 27 | Discovered, not indexed |
| telus digital south africa | 1,600 | 0 | Discovered, not indexed |
| virtuhire | 1,000 | 0 | **Unknown to Google** |

Cherry Assistant is the only one indexed, and `cherry assistant careers` is the
only job-seeker query the site has ever earned an impression for (position 20).
Where the page is in the index it earns impressions; where it is not, nothing.
**About 6,900 searches a month sit behind pages Google has not read.**

## Overall position

| | |
|---|---|
| Indexed | 33 of 92 URLs sampled (36%) |
| Impressions, 24–28 Aug | 53 |
| Clicks | 0 |
| Average position | 63.5 |

Three compounding causes:

1. **Reach.** Two thirds of the site is not indexed. Job pages are 87% of the
   sitemap and the least-indexed thing on it (12%). 98.1% of sitemap URLs claim
   to have changed today, every day, so `lastmod` carries no signal.
2. **Audience.** Of 22 queries, ~20 are employers wanting to hire South Africans.
   38 of 53 impressions came from the UK, 8 from South Africa. Cause is employer
   sales copy sitting at job-seeker prominence on company pages.
3. **Vocabulary.** Demand is on agency brand names (above) and, secondarily, on
   "no experience" phrasing. The entry-level facet pages are already indexed but
   say "Entry-Level" twelve times and "no experience" twice.

## First four actions

1. **Request indexing** on `/companies/somewhere/`, `/companies/upwork/`,
   `/companies/telus-digital/`, `/companies/virtuhire/` — Search Console UI,
   15 minutes, no code. Use the UI, not the Indexing API: that API is restricted
   to JobPosting pages and company pages do not qualify.
   **DONE 2026-09-01.** Submitted via Search Console UI (built-in browser) for
   somewhere, upwork, telus-digital, virtuhire — each confirmed "Indexing
   requested" on screen. Upwork's inspection already showed "URL is on Google"
   at request time (indexed since the 08-30 audit), request submitted anyway,
   harmless. Also sent Wellington direct links for `/companies/hire-hangar/`
   and `/companies/hire-overseas/` (the "if quota allows" bonus pair) to submit
   himself — not confirmed back, so treat those two as unconfirmed until he
   says otherwise. **Verify:** re-inspect all six in Search Console in about a
   week per the report's own step-1 verification note — a request is a hint,
   not a guarantee.
2. Retitle the entry-level facet pages for "no experience" (`build_site.py:1896`).
3. Noindex the 51 thin company pages (mechanism already exists at line 749).
4. Fix `lastmod` (`build_site.py:3273`) — read the comment at 3261 first, this
   revises a deliberate earlier decision.

## Files

```
seo-audit-2026-08-30.html        The report. Open in a browser.

BRIEF.md                         Keyword-research brief (written before the batch ran).
keywords_sa.txt                  The 106 keywords, 7 themes.
payload_search_volume.json       The request that was sent.
raw_search_volume_2026-08-31.json    Raw API response. Source of the brand figures.
raw_difficulty_2026-08-31.json       Keyword difficulty scores.
raw_ranked_keywords_2026-08-31.json  What the domain ranks for (nothing).
results_2026-08-31.csv           All 106 keywords, scored and themed. Start here
                                 for keyword questions.

guides/
  connecting-search-console.html Setting up the GSC service account. Keep it —
                                 needed if credentials are rotated or lost.
findings/
  sitemap.md    Sitemap architecture. Found the lastmod defect.
  content.md    E-E-A-T, thin pages, readability. Found the employer-copy cause.
  geo.md        AI crawlers, llms.txt, citability. Found the meta truncation.
  schema.md     JSON-LD validation and coverage.
  queries.md    Search performance (added 2026-08-31). The page x query join.
                Corrects the step-5 attribution below and measures employer
                demand for the first time.

keywords_employer.txt              60 employer keywords, 5 themes.
fetch_employer_volume.py           The volume call. One task per request.
fetch_employer_difficulty.py       Difficulty on the 13 survivors.
raw_search_volume_employer_2026-08-31.json   Raw. ZA + UK.
raw_difficulty_employer_2026-08-31.json      Raw. ZA + UK.
results-employer-2026-08-31.csv    All 60 scored. Start here for employer
                                   keyword questions.
data/
  url-inspection-2026-08-30.json  92 URLs, Google's own per-URL index verdict.
  inspection-urls.txt             The exact 92 URLs, so a re-run is comparable.
  sitemap-2026-08-30.xml          Sitemap as fetched (1,215 URLs).
  dataforseo-spend-ledger.json    The 10 calls from the 48-keyword pass, $0.2542.
```

## Provenance — what is fact and what is estimate

**First-party, from Google:** indexation, impressions, clicks, position, queries,
countries, rich results. Search Console via service account on
`sc-domain:saremotejobs.co.za`, plus the URL Inspection API.

**Third-party estimate, from DataForSEO:** all keyword volume, difficulty and
competitor rankings. Two passes, $0.34 total. Directional, not settled.

**Does not exist:** Core Web Vitals field data. CrUX reports insufficient Chrome
traffic for this origin. Anything about page speed here is lab or static analysis
and is labelled as such.

**Deprecated and always zero:** the Sitemaps API reports `indexed: 0` for every
property, this one included. It is not a measurement of indexation and must not
be quoted as one - use `data/url-inspection-*.json` (33 of 92 indexed). Same
trap as `site:` counts above.

**Sample sizes are small.** 53 impressions over 5 days, 92 URLs of 1,215. The
re-inspection in two weeks is what turns a snapshot into a trend.

## To re-run the indexation check

```
bash "C:/Users/DELL/.claude/plugins/cache/agricidaniel-claude-seo/claude-seo/2.2.5/bin/claude-seo" \
  run gsc_inspect.py --batch "seo/data/inspection-urls.txt" --delay 0.6 --json \
  > seo/data/url-inspection-<date>.json
```

About 90 seconds. Compare the `coverage_state` distribution against the 30 August
baseline: 33 indexed / 31 discovered-not-indexed / 28 unknown.

## Corrections made during the audit

Recorded because the wrong versions were stated out loud before being caught.

- **The "no experience" cluster is smaller than first claimed.** ~5,900/month
  summed 68 near-identical variants Google very likely collapses into one query.
  The 106-keyword batch puts the theme at 1,780 across 10 terms. Real, but not
  the biggest opportunity — the brand terms are.
- **Page weight is not a problem.** The 434 KB Somewhere page is 40,892 bytes
  over the wire, and all 432 images are lazy-loaded with explicit dimensions.
  The raw byte count was quoted before compression was checked.
- **The "no experience" pages did not need building.** Seven already exist and
  are indexed. The fix is a rewrite, not a build.
- **A `site:` query estimated ~229 indexed pages.** Direct inspection superseded
  it; `site:` counts are unreliable and were flagged as such at the time.
- **`lastmod` is not an oversight.** `build_site.py:3261` carries a deliberate
  earlier fix with a ten-line rationale. The intent was right; the field is wrong.
- **Cause #2 was attributed to the wrong page, and the fix aimed at a page with
  no traffic.** Step 5 of the report moves employer pitch quotes on individual
  company pages, and calls that "the only lever identified" on the
  employer/job-seeker mismatch. Joining Search Console on `["page","query"]` -
  a cross this audit never ran - shows all 20 employer queries land on
  `/companies/`, the index, which took 48 of the site's 53 impressions. No
  company page has earned one. `/companies/somewhere/`, which carries the quote
  step 5 targets, is Discovered - not indexed. The actual lever was that index
  page's own title, "Companies Hiring Remote Workers in South Africa", which
  parses both ways; it is named nowhere in this report or its findings files.
  Fixed in `build_site.py` on 2026-08-31. See `findings/queries.md`.

- **The employer traffic is largely not employers.** 15 of 17 GBR queries had
  exactly 2 impressions each at positions 60-81, arriving at ~1 per query per
  day; one carried ten negative site operators. A 60-keyword DataForSEO pass
  then found that **17 of the 20 employer queries Search Console recorded have
  no measurable search volume in either South Africa or the UK**. Real employer
  demand does exist, but in different words - outsourcing, BPO, employer of
  record - at 1,530/month combined and KD 0-6.

- **The UK was briefly recorded as having zero employer demand, wrongly.**
  DataForSEO's live endpoint rejects a multi-task body with "You can set only
  one task at a time" - at $0 cost with `result: null`, which summarises
  exactly like a genuine zero. Caught by checking each task's `status_code`.
  `fetch_employer_volume.py` now sends one task per request.

- **Two hypotheses tested and refuted:** the unindexed category pages are not
  orphaned (all are homepage-linked), and the two category URL shapes are not
  duplicates (job function vs platform type — different taxonomies).

## Credentials

Not stored here. They live in `~/.config/claude-seo/` (`service_account.json`,
`google-api.json`). DataForSEO username and password are in
`~/.claude/settings.json` under `mcpServers.dataforseo.env`, in plain text, which
is how the official installer stores them.

The DataForSEO API password was sent in plain chat during this session. Rotate it
in the DataForSEO dashboard whenever you would rather it were not.

## Spend - the ledger is not the account

Reconciled 2026-08-31: **$1.00 deposited, $0.3142 left, so $0.6858 actually
spent**, against a ledger claiming $0.4613. **$0.2245 is unreconciled.**

**A third cause, found by the 2026-08-31 keyword study: the cost tracker
multiplies where it must not.** Asked to price a 106-keyword call with
`--count 106` it returned **$5.30 and blocked the call** - it multiplies unit
cost by count for every endpoint. The plugin's own table says that endpoint is
priced *per batch of keywords*. **For a batch-priced endpoint the count is 1.**
The call actually cost $0.09. Batch pricing was the right model: per-keyword
really would have been $5.30 and the balance could not have covered it.

Two causes, both worth knowing before the next call:

- **MCP DataForSEO calls bill but never reach the ledger.** Only the scripts in
  this folder log. About $0.09 of the gap is one
  `kw_data_google_ads_search_volume` call made through the MCP tool before
  switching to REST. The rest is unaccounted for. Check the real balance at
  `/v3/appendix/user_data` (free) rather than trusting any local tally - the
  BRIEF's warning about the cost tracker applies one layer down as well.
- **The MCP tool truncates its result array at 10 rows.** The first employer
  batch read as 10 keywords with no volume; it was 60, truncated. That is why
  `fetch_employer_volume.py` and `fetch_employer_difficulty.py` go straight to
  the REST endpoint and save the raw response.

And one shape that reads exactly like a zero: the live endpoint rejects a
multi-task body with `"You can set only one task at a time"` - **at $0 cost with
`result: null`**. Always check each task's own `status_code`, never just the
row count.

## Note on git

`seo/` is **not** gitignored, so `git add -A` would commit all of it — including
the 225 KB raw API responses. Decide whether you want that before the next commit.
