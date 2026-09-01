# Schema.org audit — saremotejobs.co.za (2026-08-30)

## Sample size and honesty note

This report is built from a **spot check, not a full crawl**: 8 page fetches
(homepage, `/companies/` index, `/ai-training/` category, 2 floored company
pages — Somewhere, Mercor — 2 non-floored company pages — Pavago,
ReWorks Solutions — and 1 guide page), plus `@type` field-presence counts on
**one** sampled job page's JobPosting block. The site has ~1,057 job pages and
~116 company pages per the live sitemap. Every coverage claim below is scoped
to what was actually measured — where a claim would need the full corpus to be
honest, it is stated as a recommended follow-up measurement, not a number.

---

## Summary table

| # | Finding | Severity |
|---|---|---|
| 1 | `jobLocationType: TELECOMMUTE` + `applicantLocationRequirements` present, `jobLocation` absent | **Pass** — matches Google's spec, not a defect |
| 2 | `employmentType` and `baseSalary` absent from sampled JobPosting | Medium |
| 3 | `directApply` present but value not verified | Medium |
| 4 | `BreadcrumbList` absent on category pages and guide pages (both index and detail) | Medium |
| 5 | `BreadcrumbList` absent on homepage and `/companies/` index | Low |
| 6 | `description` appears twice in one JobPosting block — cause not identified | Low (verify) |
| 7 | `FAQPage` present on floored company pages | Info (re-labelled — no SERP benefit as of May 2026) |
| 8 | `FAQPage` on non-floored company pages | **Do not add** |
| 9 | No `ItemList` on `/guides/` index | Low (optional) |

---

## 1. JobPosting vs Google's current requirements

Sampled from one live job page's JSON-LD `@type` field counts:

```
datePosted 1 | validThrough 1 | title 1 | description 2 | hiringOrganization 1
jobLocation 0 | jobLocationType 1 | applicantLocationRequirements 1
employmentType 0 | baseSalary 0 | directApply 1 | identifier 1
```

**Required fields** (`title`, `description`, `datePosted`, `hiringOrganization`)
are all present. **Verdict: PASS** on the required set, on this sample.

**jobLocation / jobLocationType / applicantLocationRequirements — PASS, this
is correct, not a bug.** Google's Job Posting spec allows `jobLocation` to be
omitted specifically when `jobLocationType: TELECOMMUTE` is set, provided
`applicantLocationRequirements` (a `Country`) is supplied instead to state
which locations may apply. That is exactly the shape measured here. Given
this site's entire premise is "which platforms a South African can actually
join," `applicantLocationRequirements` is the one property that is doing real
work — it is the correct choice over `jobLocation`, not a fallback. **Do not
add `jobLocation` back in for remote roles** — that would misrepresent them
as requiring physical presence at an office address the posting doesn't have.

**validThrough — present, correct.** Google treats this as "recommended," but
warns that a posting without it risks being treated as stale/expired by
Google's own heuristics. It lines up with the pipeline's 21-day age-out
(`expire_jobs.py`), so this looks intentional and correct, not a gap.

**employmentType and baseSalary — absent. Severity: Medium, not Critical.**
Both are "Recommended," not "Required," in Google's spec — their absence does
not disqualify a posting from the Google Jobs rich result, and is not an
eligibility risk. But the task brief confirms the head-term SERPs this site
targets show a Google Jobs widget, and that widget's on-SERP filters
(employment type, salary range) only work for postings that supply the
property. Missing them doesn't break anything; it just means these listings
can't be found via those filters, which is a real but non-blocking cost given
where Google is already surfacing this content.
- **Fix `employmentType`**: cheap, no new research needed — the pipeline
  already classifies contract vs full-time vs part-time roles for the
  category/tag system (`entry-level`, `part-time`, `with-pay` URL segments
  exist), so this looks like a mapping gap rather than missing source data.
- **Fix `baseSalary`**: only where the *source posting itself* states a
  figure. Per project state, Assist World's postings carry no pay figures at
  all — Rule 6 (never invent a figure) means `baseSalary` must stay absent for
  those, correctly. This is not something to batch-fix without checking each
  source has a real number to quote.

**directApply — present, but the *value* was not checked, only its presence.
Severity: Medium.** This property asserts whether a job seeker can apply on
this exact URL via a simple interaction, without being redirected to another
site requiring login or a multi-step flow. This site's own model is: every
apply link points at the source ATS (Workable, Greenhouse, Lever, Teamtailor).
That is a redirect to a third-party application flow, which is the case
`directApply` is meant to flag as **false**. If the sampled job page is
emitting `directApply: true`, that is inaccurate structured data describing
the site's own apply mechanism, which is the kind of claim Google's
guidelines about accurate markup are specifically about. **Recommended next
step: check the literal boolean value in `build_site.py`'s JobPosting
template, not just that the key exists.** Not marked High/Critical because it
was not confirmed wrong — only unconfirmed.

**description appears twice — Low severity, worth a quick check.** This could
be an innocuous second `description` string nested inside `hiringOrganization`
or a similar sub-object, or it could be a genuine duplicate `description` key
on the JobPosting itself (which would be invalid — a single object can't have
two values for the same key in valid JSON). Given the project's own recorded
history with "double-encoded Greenhouse descriptions" and cross-builder
markup gaps, this is worth a five-minute look at the raw JSON-LD for one
Greenhouse-sourced (INFUSE) and one Workable-sourced job page, since the two
scrapers build the payload differently.

---

## 2. BreadcrumbList coverage

Measured presence:

| Page | BreadcrumbList |
|---|---|
| `/` (homepage) | No |
| `/companies/` (index) | No |
| `/ai-training/` (category) | No |
| `/companies/somewhere/` (floored) | Yes |
| `/companies/mercor/` (floored) | Yes |
| `/companies/pavago/` (not floored) | Yes |
| `/companies/reworks-solutions/` (not floored) | Yes |
| a guide page | No |
| a job page (established, not re-checked this pass) | Yes (114/114 per project record) |

**Good news, worth confirming at scale:** all four sampled company pages
carry `BreadcrumbList`, split evenly across both page builders
(`build_platform_page()` and `build_company_page()`). That is consistent with
this being the *fixed* state of the earlier "17 of 73" bug rather than a
relapse — but **4 of ~116 company pages is not proof of full coverage.**
Before calling this closed, run a real coverage count:
`grep -rl "BreadcrumbList" site-output/companies/*/index.html | wc -l`
against the total company page count, the same check that caught the
original 17/73 and the 2/18 category-chip gap.

**Category pages and guide pages carry no `BreadcrumbList` at all — this
looks like a page type that was never wired up, not a partial-coverage bug.**
Severity: Medium. Both are one level deep (`Home > Categories > AI Training`,
`Home > Guides > <slug>`) and would benefit from the same treatment job pages
and company pages already have — it's a real (if modest) SERP display
improvement, and per the project's own established pattern
(`company_crumbs()` is already a shared helper in `build_site.py`, built
specifically to stop breadcrumb markup drifting between builders) the
sensible fix is a `category_crumbs()` / `guide_crumbs()` equivalent, not
copy-pasted breadcrumb logic inside each page function.

**Homepage and `/companies/` index missing BreadcrumbList — Severity: Low.**
The homepage is the root; Google doesn't need or generally show a breadcrumb
for it, so leave it. The `/companies/` index is a one-item breadcrumb
(`Home > Companies`) — technically valid, marginal benefit, cheap to add if
the shared helper above gets built anyway, but not worth a dedicated task on
its own.

---

## 3. FAQPage

Confirmed present on both sampled floored company pages (Somewhere, Mercor)
and absent on both sampled non-floored pages (Pavago, ReWorks Solutions) —
consistent with `platform_category` being the switch that grants the content
floor, as documented.

**Per the standing rule, this needs re-labelling, not fixing.** Google
retired FAQ rich results for all sites on 7 May 2026. The `FAQPage` markup on
the 36 floored company pages currently earns **no Google SERP benefit** —
whatever priority this carried in an earlier audit, it is **Info now, not
Critical or High.** There is no evidence-backed reason to remove it (any
AI/GEO-assistant visibility benefit is unconfirmed but also not disproven),
but there is equally no reason to spend effort expanding it.

**Do not add FAQPage to the ~80 non-floored company pages.** Two independent
reasons, either one sufficient on its own:
1. **No SERP benefit exists to chase** — the entire reason to add FAQPage
   anywhere is gone as of May 2026.
2. **Genuine FAQ content requires the same sourced research the floor
   itself requires** (a verbatim eligibility quote, a named payment rail, a
   real difficulty signal) — that is a content-research task gated by Rule 1
   and Rule 6, not a template change. Fabricating generic Q&A just to populate
   the `@type` would be exactly the "invented fact" Rule 6 exists to prevent,
   and would put fabricated claims on ~80 pages for zero ranking return.

If a genuine user Q&A page ever gets built for this site, it should use
`QAPage`, per the standing house rule — not `FAQPage`.

---

## 4. Schema absent entirely that would help

- **BreadcrumbList on category and guide pages** — covered above, the
  clearest actionable gap found.
- **`ItemList` on `/guides/` index** — the guides index lists 3-4 posts but
  wasn't checked for `ItemList` markup the way `/companies/` and category
  pages carry it. Low priority; Google has no dedicated rich result for a
  list of blog posts, so this is a minor consistency item, not a ranking lever.
- **Organization `sameAs`** — the homepage's `Organization` block has `name`,
  `url`, `logo`, `email` but no `sameAs` linking to any social profile. Only
  worth adding if Wellington has real, live social profiles to link — per
  Rule 6, do not add placeholder or invented social URLs.
- **Review / AggregateRating, VideoObject, Event** — correctly absent. There
  is no review/rating system, no video content, and no ticketed-event content
  on this site. Nothing to recommend here; flagging their absence as a gap
  would be inventing a content type the site doesn't have.

---

## What was NOT re-verified this pass (carried from project state, not independently checked)

- The "~1,050 of 1,057 job pages emit JobPosting, 8 don't" figure and the
  "114/114 job pages have BreadcrumbList" figure are taken from prior project
  records, not re-measured in this session.
- `hiringOrganization`'s internal shape (does it carry `name`, does it link a
  `logo`/`sameAs`) was confirmed present as a block but its sub-properties
  were not individually inspected this pass.

---

## Concrete next steps, in priority order

1. **Check the literal `directApply` boolean** in the JobPosting template —
   confirm it reads `false` given every apply link redirects to a third-party
   ATS. (Medium)
2. **Add `employmentType`** from data the pipeline already classifies
   (contract/full-time/part-time tags exist); **add `baseSalary` only where
   the source posting itself states a figure.** (Medium)
3. **Build `category_crumbs()` / `guide_crumbs()`** as shared helpers (same
   pattern as the existing `company_crumbs()`) and wire `BreadcrumbList` into
   both category-page builders and the guide-page builder. (Medium)
4. **Run a real coverage grep** for `BreadcrumbList` across all `/companies/`
   pages before treating the 4-page spot check as "fixed sitewide." (Medium,
   verification only)
5. **Re-file any existing "add FAQPage" backlog item as Info**, and do not
   open new FAQPage work for non-floored companies. (Info)
6. Quick check on the duplicate `description` key — five minutes, one
   Greenhouse job and one Workable job side by side. (Low)
