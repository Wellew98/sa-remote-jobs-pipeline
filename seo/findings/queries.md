# Search Performance — what Google actually shows the site for

Written 2026-08-31. The four other findings files cover sitemap, content, geo
and schema. None covers search performance, which is where the 08-30 audit's
cause #2 came from — so its diagnosis was never checked against the query data
itself.

**Method.** Search Console Search Analytics API via the service account on
`sc-domain:saremotejobs.co.za`, joined on `["page","query"]` — a cross the
08-30 audit did not run. Plus one DataForSEO search-volume and difficulty pass
over 60 employer keywords (`keywords_employer.txt`), the first measurement of
employer demand for this domain. Reproduce the Google half with:

```
py -3 scripts/gsc_report.py --join --queries --pages --countries --since 90
```

**Range.** 2026-06-01 to 2026-08-30. Real data exists only for 24–28 August:
53 impressions, 0 clicks, average position 63.5. Search Console lags ~2 days.

---

## 1. The employer impressions are on `/companies/`, not on company pages

| Page | Impressions | Queries |
|---|---|---|
| `https://saremotejobs.co.za/companies/` | **48** | 21 |
| `.../jobs/cold-calling-virtual-assistant-cherry-assistant-cold-c/` | 1 | 1 |

Those are the only two pages that have ever earned an impression. Of the 21
queries on `/companies/`, 20 are employer-intent.

**This corrects step 5 of the 08-30 audit.** That step attributes the
employer/job-seeker mismatch to employer pitch quotes in the body copy of
individual company pages — Somewhere's "you can hire amazing full-time remote
employees for around $18,000 USD per year" — and calls it *"the only lever
identified on the employer/job-seeker mismatch."*

No company page has earned a single impression. `/companies/somewhere/`, which
carries that quote, is *Discovered — currently not indexed*. Moving a quote on
a page Google has not read cannot change what a different page ranks for.

The page that actually earns all 48 was titled **"Companies Hiring Remote
Workers in South Africa"** with H1 *"Companies Hiring South Africans"* — a
phrase that parses as either "companies that hire South Africans" (job seeker)
or "hiring South Africans" (employer). Google took the employer reading. That
title appears nowhere in the audit report or in any findings file.

Step 5's copy change is still worth making as content hygiene — the employer
figure genuinely does outrank the candidate figure on that page — but it is not
the fix for the intent mismatch and should not be sequenced as though it were.

**Fixed 2026-08-31** in `build_site.py`: title, H1 and meta moved to
job-seeker phrasing, and the same ambiguity removed from the shared f-string
that titles the platform category pages (`{heading} Hiring South Africans`
-> `{heading} You Can Join From South Africa`).

That f-string feeds **8** pages, not the 9 first assumed: `support-platforms`
has no members so no page is built, and `/platforms/` is a different builder
whose title was already job-seeker intent. Counted by
`grep -rl "You Can Join From South Africa" site-output --include=*.html`, with
`grep -rl "Hiring South Africans"` at 0 to confirm nothing was missed - coverage,
not presence, per the two-builder failures in CLAUDE.md.

---

## 2. Most of that traffic is probably not people

Three things line up, and the keyword data later confirmed them.

**The distribution is flat.** Of the 17 GBR queries, **15 have exactly 2
impressions** each, all at positions 60–81. Genuine human demand is lopsided —
a few phrasings dominate. A near-uniform spread across 17 near-synonyms is not
what people do.

**The rhythm is mechanical.**

| Date | Impressions | Queries |
|---|---|---|
| 2026-08-26 | 8 | 4 |
| 2026-08-27 | 19 | 18 |
| 2026-08-28 | 22 | 20 |

Roughly one impression per query per day, sustained — a keyword list being
swept.

**One query is provably automated:**
`"remote teams;;remote raven" -site:reddit.com -site:twitter.com -site:x.com
-site:wykop.pl -site:tripadvisor.com -site:youtube.com -site:yelp.com
-site:booking.com -site:facebook.com -site:instagram.com -site:tiktok.com` —
a double-semicolon delimiter and ten negative site operators, from Colombia,
position 10. That is a scraper's template, not a person.

Add 51 desktop / 2 mobile and 0 clicks at an average position in the 70s,
meaning almost nobody actually saw the site.

**The keyword data settles it.** Of the 20 employer queries Search Console
recorded, only **three** have any measurable Google Ads volume in either South
Africa or the United Kingdom:

| GSC query | Vol ZA | Vol UK |
|---|---|---|
| remote staffing agency | 210 | 140 |
| hire remote staff from south africa | — | 10 |
| south african talent for remote hire | — | 10 |

The other **17 have no measurable search volume anywhere**. Nobody searches
"hire south african remote contractors". Something generated impressions for it
on two consecutive days.

---

## 3. But a real employer market exists next door, in different words

60 employer keywords, `kw_data_google_ads_search_volume` + bulk difficulty, two
locations. Raw: `raw_search_volume_employer_2026-08-31.json`,
`raw_difficulty_employer_2026-08-31.json`. Cost $0.20.

**South Africa: 1,040 searches/month across 11 of 60 keywords.
United Kingdom: 490 across 13 of 60.**

| Keyword | Vol ZA | Vol UK | KD ZA | KD UK |
|---|---|---|---|---|
| remote staffing agency | 210 | 140 | 28 | 10 |
| outsourcing to south africa | 210 | 90 | 4 | 0 |
| south africa outsourcing | 210 | 90 | 0 | 0 |
| bpo south africa | 170 | 50 | 6 | 3 |
| employer of record south africa | 140 | 30 | 1 | — |
| eor south africa | 30 | 10 | — | — |
| south african virtual assistant | 20 | 20 | — | — |
| hire south african virtual assistant | 20 | 10 | — | — |
| virtual assistant agency south africa | 10 | 10 | — | 56 |
| hire virtual assistant south africa | 10 | 10 | — | — |
| peo south africa | 10 | 10 | — | — |

**The demand is in outsourcing vocabulary, not hiring vocabulary.** Every
"hire South African X" phrasing is at or near zero. The words with volume are
*outsourcing*, *BPO*, *employer of record*, *staffing agency*.

**Difficulty is strikingly low** — KD 0–6 on terms carrying 220–300 searches a
month, the same profile as the brand terms the 08-30 audit identified as the
site's cheapest wins (`cherry assistant` KD 0, `somewhere jobs` KD 3).

**Acted on 2026-08-31.** `/outsourcing-to-south-africa/` was built against
this cluster - `build_outsourcing_page()` in `build_site.py`, an employer-facing
view of the same 12 agency records, linked from `/companies/` and given its own
sitemap entry. It publishes no fee table: one of the twelve records carries a
client-side price and eleven do not, so a comparison grid would be one fact and
eleven fabrications. The page says that in as many words rather than leaving a
gap the reader has to notice.

Two cautions before anyone builds further on this:

- **`remote staffing agency` names no country.** In a South African location it
  is as likely to be a South African looking for an agency as an employer
  looking to hire through one. It is the largest single term here and the least
  certain.
- **The CPC figures are not trustworthy at this volume.** DataForSEO returned
  $555.44 and $636.52 for `employer of record south africa` and `eor south
  africa` in the UK on 30 and 10 searches a month. Those are estimates built on
  almost no data. The volume is the signal; the CPC is noise.

---

## 4. Geography and device

| Country | Impressions | Queries |
|---|---|---|
| GBR | 38 | 17 |
| ZAF | 6 | 4 |
| IND | 2 | 1 |
| USA / COL / IRL / PHL | 1 each | 1 each |

Desktop 51, mobile 2.

The site is a `.co.za` for South Africans and 79% of its impressions are
British. That is a consequence of `/companies/` being the only substantial page
indexed and reading as an outsourcing directory, not evidence of a UK audience.

---

## 5. Two outliers worth keeping

- **A job page reached position 4.0 on mobile** —
  `/jobs/software-engineer-21014-somewhere-178776/`. Job pages can rank when
  the query is specific. This is the only top-10 position the site has held
  for a human query.
- **`cherry assistant careers` (position 20) landed on a JOB page**, not on
  `/companies/cherry-assistant/`. The README frames this as the company page
  earning it. It did not — `/jobs/cold-calling-virtual-assistant-cherry-assistant-cold-c/`
  did. The conclusion still holds (indexed brand-adjacent pages earn
  impressions), but the mechanism is job pages, which matters when deciding
  what to get indexed next.

---

## 6. Rich results: valid, and unrelated to the zero

`searchAppearance` returns **0 rows** — no impression has been attributed to any
rich-result type. That is not a markup defect. URL Inspection on the one indexed
job page returns:

```
rich=PASS ['Breadcrumbs', 'Job Postings']
```

The JobPosting schema is valid and accepted by Google. There are simply almost
no impressions for it to attach to. Do not "fix" the schema on this evidence.

---

## 7. A measurement that cannot fail

The Sitemaps API reports `submitted: 1215, indexed: 0` for the property. **The
`indexed` field is deprecated and returns 0 for every site.** It is not
evidence of zero indexation, and it must not be quoted as such — the URL
Inspection results in `data/url-inspection-2026-08-30.json` are the real
measurement (33 of 92 indexed).

This belongs beside the README's existing note that `site:` counts are
unreliable, and it is the same shape as the normalisation-backlog query in
CLAUDE.md that could never return a non-zero answer.

Related: DataForSEO's live search-volume endpoint rejects a multi-task body
with `"You can set only one task at a time"` — **at $0 cost, with
`result: null`**, which reads in a summary exactly like a genuine zero. The
United Kingdom was briefly recorded as having no employer demand for this
reason before the per-task `status_code` was checked.
`fetch_employer_volume.py` now sends one task per request and prints
`TASK FAILED ... NOT a zero` rather than a total.
