# Sitemap Architecture Audit — saremotejobs.co.za
Date: 2026-08-30. Evidence sources: live fetch of `/sitemap.xml` and `/robots.txt`
(curl, browser UA + `Accept: text/html`, both 200 OK), `sitemap_discovery.py`
run against the live domain, direct read of `scripts/build_site.py`'s sitemap
generation code, and GSC figures supplied by the orchestrator (Sitemaps API +
Search Analytics + a 16-URL Inspect sample). A later attempt to spot-check 67
sampled URLs' live HTTP status failed at the transport layer (all 67 returned
curl code `000`, no connection) — see Section 6. That is not evidence those
pages are broken; it is a failed measurement and is reported as such, not
converted into a finding.

## Executive Summary

1. **The sitemap is a single flat `urlset`, no index, 1,215 URLs, valid XML,
   well inside the 50,000-URL/50MB cap.** (Pass — Info)
2. **87% of the file (1,057/1,215 URLs) is job pages that self-delete after 21
   days.** The other 13% (~158 URLs: 115 company pages + 26 category pages + 4
   guides + 15 static/index pages) is the site's permanent, differentiated
   asset per its own architecture doc. The sitemap gives Google no structural
   signal to tell the two apart. (Medium — Section 1/7, evidence + convention
   both cited)
3. **`lastmod` is not doing what its own code comment says it does.** The
   mechanism (`last_seen_at`) gets touched on essentially every successful
   nightly re-scrape, so 98.7% of job pages, 93.9% of company pages and 100%
   of category pages carry today's date on the file fetched today. This is the
   same "everything says today" pattern a prior commit explicitly tried to fix,
   reproduced by a different mechanism. (High)
4. **`priority` is confirmed-ignored by Google (documented, not measured here)
   and is also internally incoherent on this site**: durable company pages and
   21-day job pages carry the identical value (0.7), and category pages split
   inconsistently between 0.6 and 0.7 with no visible rule. (Info per the given
   severity table; naming the incoherence as a Low code-quality note)
5. **`changefreq` is absent from all 1,215 URLs.** Per the check table this is
   Info-severity and requires no fix — Google has stated it does not use the
   field for crawl scheduling.
6. **Independent evidence the durable pages are under-discovered right now**:
   a 16-URL GSC hand sample found 6 indexed, 4 "discovered — not indexed", and
   6 "unknown to Google" — including `/ai-training/` and `/tutoring/`, both one
   click from the homepage nav. 53 impressions over 24–28 Aug, 51 of them to a
   single URL (`/companies/`), 0 clicks. This is real and current, but it is
   not proof the flat sitemap causes it — see the evidence/convention split in
   Section 7.

---

## 1. XML Validity, Format, Size

Confirmed via `sitemap_discovery.py --json` against the live domain:

| Check | Result | Severity |
|---|---|---|
| robots.txt declares a sitemap | Yes — one line, `Sitemap: https://saremotejobs.co.za/sitemap.xml` | Pass |
| Sitemap fetches and parses | HTTP 200, `kind: urlset`, `valid: true`, `error: null` | Pass |
| Sitemap index present | No. `/sitemap_index.xml`, `/sitemap-index.xml`, `/wp-sitemap.xml` all 404 — genuinely a single flat file, not an undeclared index | Info (architecture gap addressed in Section 8) |
| URL count vs 50,000 cap | 1,215 — 2.4% of the cap | Pass |
| File size vs 50MB cap | 194,269 bytes uncompressed — 0.37% of the cap | Pass |
| `news:` sitemap present / 1,000-URL cap | Not applicable — no `news:` namespace on this site | N/A |
| Duplicate `<loc>` entries | 0 found across all 1,215 | Pass |
| Malformed/placeholder entries | None found | Pass |

No structural XML defect. Splitting into multiple files is not required by
size or count — if it happens, it is purely for the signal/architecture
reasons in Section 7-8, not a limits problem.

## 2. Composition (measured, live fetch)

| Bucket | Count | % of sitemap | Lifecycle |
|---|---|---|---|
| Job pages (`/jobs/...`) | 1,057 | 87.0% | Deleted after 21 days (site's own expiry job) |
| Company/platform pages (`/companies/<slug>/`) | 115 | 9.5% | Permanent — the site's stated differentiated asset |
| Category pages incl. slices (`/categories/...`) | 25 | 2.1% | Permanent, content shifts as jobs move through |
| Guides (`/guides/<slug>/`) | 3 | 0.2% | Permanent editorial |
| Static/index (home, `/companies/`, `/categories/`, `/guides/`, `/about/`, `/faq/`, 8 platform-category browse pages, `/platforms/`) | 15 | 1.2% | Permanent |

Totals reconcile against the orchestrator's independently-supplied composition
(1,057 / 116 / 26 / 4 / static) once each bucket's own index page is folded
back in (115 company pages + `/companies/` = 116; 25 categories +
`/categories/` = 26; 3 guides + `/guides/` = 4). Two independent measurements
agree.

## 3. Priority — is it doing anything?

**Google-side: no, by Google's own long-standing public documentation** —
`<priority>` is not used by Google's indexing or ranking systems. This is
cited as documented policy, not something falsifiable from this site's own
GSC data.

**Site-side, measured**: priority is not internally coherent as a hierarchy
either.

| Value | Applied to |
|---|---|
| 1.0 | Home only |
| 0.9 | `/companies/`, all 8 platform-category browse pages, `/platforms/` |
| 0.8 | `/categories/`, `/guides/` |
| 0.7 | All 1,057 job pages AND all 115 company pages AND 3 guides AND 7 of 25 category pages |
| 0.6 | `/about/` and 18 of 25 category pages |
| 0.5 | `/faq/` |

The 0.7 bucket is the problem: it makes no distinction between a job page with
a 21-day lifespan and a company page the project's own documentation calls
"permanent... the site's differentiated asset." Category pages split 0.6/0.7
with no rule visible from the data alone (worth a one-line grep of
`build_site.py`'s category-priority assignment if this is ever fixed, not done
here since Google ignores the field regardless).

**Recommendation**: since Google ignores the field, this is Info-severity per
the check table — no ranking impact either way. Cheapest fix is to drop
`<priority>` entirely (smaller file, one less inconsistency to maintain). If
kept, it should at minimum stop being identical between company and job pages,
since that identity contradicts the site's own stated page hierarchy.

## 4. Changefreq — does the omission matter?

No. Zero of 1,215 URLs carry `<changefreq>`, on both this fetch and the
orchestrator's earlier one. Per the check table this tag is Info-severity and
"can remove" — Google has stated it does not use `changefreq` to schedule
crawls (it derives its own change-frequency estimate from observed history).
Its absence is not a defect and adding it back would add bytes with no
measurable benefit. No fix needed.

## 5. Lastmod — format and accuracy

**Format**: valid. Every value is a bare W3C date (`YYYY-MM-DD`), which the
sitemap protocol accepts.

**Accuracy — this is the substantive finding.** Reading `build_site.py`
directly: a prior commit explicitly diagnosed and tried to fix a version of
this exact bug (its own comment: "Every URL used to be stamped with today,
every single night, so 89% of the sitemap... claimed to have changed on a
night it had not"). The fix makes a job page's `lastmod` equal `last_seen_at`
(falling back to `first_seen_at`, then build date), and makes a
company/category/platform page's `lastmod` the newest `last_seen_at` among the
jobs it lists.

The problem: `last_seen_at` is stamped by the scraper on every night it
re-confirms a job is still live, not on nights the job's content actually
changed. Per the project's own state notes, most of the board (13 companies
with a dedicated daily scraper, plus 61 more re-confirmed daily via the
Workable search) is re-scraped every single night. So for the large majority
of jobs, `last_seen_at` advances every night regardless of whether anything on
the page changed — functionally reproducing the exact pattern the fix
targeted, just gated through "still online" instead of "no change at all."
Measured on the live file fetched today (2026-08-30):

| Bucket | Dated today (2026-08-30) | Total | % |
|---|---|---|---|
| Job pages | 1,043 | 1,057 | 98.7% |
| Company pages | 108 | 115 | 93.9% |
| Category pages | 25 | 25 | 100% |
| Guides | 1 | 3 | 33.3% |

Company and category pages are hit harder than jobs by construction: the
`newest()` aggregation means a company or category page's `lastmod` flips to
today if even one of the many jobs it lists was reconfirmed overnight, even
though the page's own template, copy and the rest of its listings did not
change.

This matters because Google's own sitemap documentation explicitly warns
against setting `lastmod` to a value that does not reflect a real content
change, and says it may disregard `lastmod` for a site if it judges the values
unreliable (Google guidance, cited as convention/documented policy, not
something this audit measured directly). Given that risk applies site-wide
once triggered, and 93.9-100% of the durable pages this audit is trying to get
more attention for are the ones misreporting, this is rated High rather than
the table's default "Low" for identical-lastmod (the table's Low case is
literally-all-identical; this is a near-universal "always today" pattern
produced by an aggregation function, which is a worse version of the same
defect because it actively launders a single unrelated job's re-scrape into a
false "this company page changed" signal).

**Fix direction** (architecture, not code — flagging for the pipeline, not
implementing here): job-page `lastmod` should track a real content-diff
(title/description/pay hash), not "was still online last night." Company/
category `lastmod` should track changes to their own rendered content (job
added/removed/count changed), not the max of every child job's re-confirmation
date. One already-known near-term case that will exercise this churn: the
Lionbridge general-application job carries `lastmod=2026-08-11` and is
approaching its 21-day expiry (~2026-09-01) — tracked separately in the
project's own open-items list, cited here only as confirmation the churn this
audit is describing is real and imminent, not theoretical.

## 6. URL Health (404s, redirects, non-canonical)

**Not established in this session** for the 67-URL sample — every one of 67
follow-up requests returned curl exit code `000` (no HTTP response at all),
including for `/`, `/companies/`, `/about/`, all of which were reachable
earlier in this same session (both `/sitemap.xml` and `/robots.txt` returned
clean 200s with real content on the first pass). The most likely explanation
is rate-limiting or a transient network condition after a short burst of
requests, not that 67 sampled URLs — including the homepage — all went down
mid-session. This is reported as a failed measurement, not as 67 broken URLs —
no status-code finding is asserted from it.

What is established from source code rather than a live check:
- `build_site.py` explicitly excludes absorbed/redirecting category URLs from
  the sitemap ("An absorbed category has no page of its own... left out of the
  sitemap too: listing a URL that redirects is a crawl error") — the
  `/categories/ai-data-training/` -> `/ai-training/` merge is the example on
  record and was confirmed not to still appear in the file.
- `/go/<slug>/` (the tracked apply-redirect) is deliberately excluded from the
  sitemap and disallowed in `robots.txt`.
- No duplicate `<loc>` values exist (checked above), so there is no obvious
  non-canonical duplication inside the file itself.

**Recommendation**: re-run a live status/redirect/canonical check on the full
1,215 URLs (or a fresh random sample) once network access is reliable in this
environment. This audit cannot answer that item without inventing a figure,
and does not.

## 7. Crawl Discovery Evidence — flat sitemap vs durable-page visibility

Evidence supplied by the orchestrator, both genuinely relevant here:

- 16-URL GSC hand sample: 6 indexed, 4 "discovered — not indexed", 6 "unknown
  to Google" — the "unknown" group includes `/ai-training/` and `/tutoring/`,
  both linked directly from the homepage nav.
- 53 impressions over 24-28 Aug, 51 of them to one URL (`/companies/`), 0
  clicks.
- Sitemaps API: 0 errors, 0 warnings, `isPending: false`, last downloaded 29
  Aug, submitted count 1,035 against a live file of 1,215 — a gap consistent
  with one night's normal net churn (jobs added minus jobs expired) between
  GSC's last fetch and today's rebuild, not a rejection; the 0-error/0-warning
  result says GSC parsed whatever it fetched cleanly.

**What this evidences, plainly stated, split from what it does not:**

- Evidenced: the durable pages this site is built around are, right now,
  substantially under-indexed and under-served relative to the effort the
  project has put into them, on a domain receiving almost no search
  impressions at all.
- Evidenced: the sitemap currently gives Google (or any crawler reading it)
  zero structural signal to distinguish "index this, it's permanent" from
  "this disappears in three weeks" — both classes sit in the same file with an
  identical priority value (Section 3) and a lastmod field that has been shown
  not to discriminate real change from re-confirmation (Section 5).
- Convention/inference, not measured: Google's own sitemap documentation says
  sitemaps are most useful for large sites, sites with poorly cross-linked
  content, or new sites with few external links — and separately states crawl
  budget/frequency is primarily a function of site-level authority and demand,
  not sitemap file composition. There is no official Google statement that a
  sitemap being 87% one URL-type throttles crawling of the other 13% within
  the same file. A young domain with very few external backlinks (a fact
  established elsewhere in this audit, not repeated here) is a fully
  sufficient alternate explanation for low impressions/indexing on its own,
  independent of sitemap shape.
- Honest conclusion: splitting the sitemap is well-justified as hygiene and as
  a diagnostic improvement (Section 8) — it will let GSC's own per-sitemap
  reporting tell durable-page coverage apart from job-page churn, which the
  current merged file cannot do. It should not be sold as a fix expected to
  move the impressions/indexing numbers on its own; the likelier lever for
  that is backlinks/authority, which is outside this audit's scope.

## 8. Recommended Architecture

Current state (flat, single `urlset`) is not broken by any hard limit — this
recommendation is about signal clarity and operational hygiene, explicitly
convention, not a measured fix for the indexing gap in Section 7.

Convert `/sitemap.xml` from a `urlset` into a `sitemapindex` pointing at:

| File | Contents | Approx. count | Why separated |
|---|---|---|---|
| `sitemap-core.xml` | Home, `/companies/`, `/categories/`, `/guides/`, `/about/`, `/faq/`, all 8 platform-category browse pages, `/platforms/` | 15 | Rebuilt nightly but genuinely stable; this is the site's front door |
| `sitemap-companies.xml` | All `/companies/<slug>/` pages | 115 | The site's own stated permanent, differentiated asset — deserves its own GSC Coverage report, isolated from job churn |
| `sitemap-categories.xml` | `/categories/...` incl. slices | 25 | Permanent, but content shifts as jobs move through — worth watching separately from companies |
| `sitemap-guides.xml` | `/guides/<slug>/` | 3-4 | Small, permanent, editorial |
| `sitemap-jobs.xml` | `/jobs/<slug>/` | 1,057 | 87% of the file and the only bucket with a 21-day self-delete lifecycle; isolating it means its constant add/remove churn never shares a "last downloaded" timestamp or a coverage report row with the 158 durable URLs |

Each child file stays a normal `urlset` under the existing 50k/50MB limits
(1,057 jobs is 2% of the per-file cap on its own — no size-driven need to
shard jobs further). `robots.txt`'s single `Sitemap:` line changes to point at
the new index; no other robots.txt change is needed.

Concrete benefit that is evidenced, not assumed: right now GSC's Sitemaps API
reports one submitted-count and one error/warning total for the entire
1,215-URL file, so there is no way to see, at the sitemap level, whether the
158 durable URLs specifically are being fetched — the merged report is
dominated by the 1,057-URL job bucket by construction. Splitting fixes that
diagnostic blind spot directly, which is the point actually supported by
evidence gathered this session.

## 9. Location Page Quality Gates

**Not applicable.** This site has no location-based/programmatic pages (city x
service page templates); it is platform-led, per its own stated architecture.
The 30+/50+ location-page thresholds in the standing quality-gate instructions
have nothing to check against here — recorded as N/A rather than silently
skipped.

## 10. Missing / Extra Pages vs Crawl

Not established this session. No independent crawl dataset (e.g., a full site
crawl or server access log) was gathered to compare against sitemap coverage,
and inventing one would violate the evidence rule. If a future pass has crawl
or log data, compare it against the bucketed URL list produced this session
(retained at `.../saremotejobs.co.za-audit/sitemap_rows.tsv` in the scratch
directory) rather than re-deriving the sitemap contents from scratch.

---

## Structured Findings (for audit-data.json, category: Sitemap)

```json
[
  {"id": "sitemap-no-index", "severity": "Medium", "check": "Sitemap architecture", "finding": "Single flat urlset, 1,215 URLs, no sitemap index; 87% (1,057) are job pages with a 21-day self-delete lifecycle sharing a file with the 13% permanent asset pages.", "evidence": "sitemap_discovery.py + live fetch of /sitemap.xml", "fix": "Split into a sitemapindex: sitemap-core.xml, sitemap-companies.xml, sitemap-categories.xml, sitemap-guides.xml, sitemap-jobs.xml."},
  {"id": "sitemap-lastmod-always-today", "severity": "High", "check": "lastmod accuracy", "finding": "98.7% of job pages, 93.9% of company pages, 100% of category pages carry today's date; company/category lastmod is max() of every listed job's last_seen_at, so one job's nightly re-scrape flips the whole page's lastmod even when nothing else changed.", "evidence": "build_site.py source read + measured distribution on live sitemap.xml fetched 2026-08-30", "fix": "Base job lastmod on a real content-diff hash, not last-seen/still-online; base company/category lastmod on changes to their own rendered output, not the newest child job's re-confirmation date."},
  {"id": "sitemap-priority-noise", "severity": "Info", "check": "priority tag", "finding": "Google ignores <priority> (documented policy). On-site it is also incoherent: company pages (permanent) and job pages (21-day) share identical priority 0.7; category pages split 0.6/0.7 with no visible rule.", "evidence": "Google Search Central docs (convention) + measured distribution", "fix": "Remove, or at minimum stop giving job and company pages the same value."},
  {"id": "sitemap-changefreq-absent", "severity": "Info", "check": "changefreq tag", "finding": "0 of 1,215 URLs carry changefreq. Google does not use this field for crawl scheduling.", "evidence": "measured (0/1215) + Google documented policy", "fix": "None needed; absence is correct, not a defect."},
  {"id": "sitemap-size-limits", "severity": "Info", "check": "Per-file URL/size cap", "finding": "1,215 URLs / 194,269 bytes, both well inside the 50,000-URL / 50MB cap.", "evidence": "live fetch", "fix": "None needed now; re-check if job volume grows materially."},
  {"id": "durable-pages-underindexed", "severity": "Medium", "check": "Crawl discovery of durable pages", "finding": "16-URL GSC hand sample: 6 indexed, 4 discovered-not-indexed, 6 unknown to Google, including homepage-linked /ai-training/ and /tutoring/; 51 of 53 impressions over 5 days went to one page (/companies/); 0 clicks.", "evidence": "GSC Search Analytics + Inspect (supplied)", "fix": "Isolate durable pages into their own sitemap (see sitemap-no-index) so GSC per-sitemap coverage can be read separately from job churn; treat as a diagnostic aid, not a proven indexing fix -- domain authority/backlinks are the more likely root cause and are out of this audit's scope."},
  {"id": "url-health-not-verified", "severity": "Low", "check": "Live URL status (404/redirect/canonical)", "finding": "A 67-URL live spot-check failed at the transport layer (curl code 000 on every request, including previously-working URLs) and produced no usable status-code data.", "evidence": "status_results.tsv, this session", "fix": "Re-run the check when network access is reliable; do not treat this session's attempt as evidence of broken URLs."},
  {"id": "sitemap-excludes-redirects-by-design", "severity": "Pass", "check": "Redirected/absorbed URLs in sitemap", "finding": "build_site.py explicitly omits absorbed category URLs (e.g. the retired /categories/ai-data-training/) and the /go/ redirect tracker from the sitemap, by comment and by code.", "evidence": "source read of build_site.py", "fix": "None; confirmed working as intended."}
]
```
