# SPEC V3 — CURATED SA REMOTE WORK DIRECTORY
# Architect: Claude. Executor: Hermes. Reviewer: Wellington.
# Approved 2026-08-11. Supersedes the sourcing sections of BUILD_PLAN_V2.md.
# The SQLite spine and normalisation design from V2 still stand. What changes is
# WHAT we source and WHY. Read REMOWORK_TEARDOWN.md §9 for the competitive basis.

---

## THE PRODUCT

**A directory of companies that demonstrably hire South Africans and pay in foreign currency — with their current openings underneath.**

Companies lead. Jobs are the freshness layer. Every job on the site was read by a person in South Africa before it went up.

### Why this shape

- Job listings expire in weeks. "This company hires South Africans" stays true for years. We have now watched this board rot twice; the company layer does not rot.
- Volume is unwinnable. Indeed ZA advertises 1,000+ remote jobs, Glassdoor 1,864. We are not competing on finding jobs.
- Nobody answers the question that actually blocks people: *can I get this from here, and will the money reach my account?* That needs per-job research — cheap for an LLM with web search, impossible for Indeed at a million listings, pointless for RemoWork across a hundred countries.

---

## §1 THE QUALIFICATION BAR — READ THIS BEFORE SOURCING ANYTHING

### What does NOT belong on this site

**South African employers hiring South Africans locally.** Takealot, Woolworths, Old Mutual, Shoprite, the banks. These are on PNet, Careers24 and Indeed ZA already, they pay in rand, and we add nothing. Listing them makes us a worse version of PNet.

Remove the ones currently in the database on this basis.

### What DOES belong

**Foreign companies and platforms that hire South Africans remotely and pay in foreign currency.** That is the entire edge. A South African earning USD from Johannesburg is the reader we serve, and no local job board serves them.

Three qualifying tiers:

| Tier | Definition | Example from our data |
|---|---|---|
| **A — Proven** | Documented evidence they currently employ or contract South Africans | Assist World, RAY AI, Scalesource (all advertising SA-eligible roles today) |
| **B — Platform** | Global AI-training/freelance platform open to SA signups | Micro1, Vetto, AfterQuery, Ethos, SME Careers, Turing, Braintrust |
| **C — Africa-facing** | Foreign or pan-African company with SA operations or an Africa hiring remit | ALX Africa, INFUSE, 5CA, Luno |

A company enters the directory only with **at least one evidence URL a human can click.** No URL, no entry. This is the same rule as `sa_evidence` and it exists because we already shipped a database column full of confident strings that meant nothing.

### Evidence that counts

- A live job posting naming South Africa in its eligible locations
- The company's own careers or about page stating SA hiring, an SA office, or global contractor hiring
- A named EOR arrangement covering South Africa (Deel, Remote, Oyster, Playroll)
- LinkedIn showing current employees located in South Africa

### Evidence that does not count

- "Remote" or "Global" with no country detail
- Another job board asserting it
- An LLM's opinion with no source
- Our own previous `sa_accessible` field — it was `True` for all 151 jobs and was never verified

---

## §2 PIPELINE

```
discovery  →  research (LLM + geo-targeted search)  →  shortlist  →  WELLINGTON  →  publish
```

**Discovery.** Hunt where the big aggregators crawl badly: Ashby, Workable, Recruitee, Teamtailor, Personio, SmartRecruiters, plus company career pages directly, plus the SA-focused staffing agencies. Not Anchorage-style board dumps — targeted at companies that pass §1.

**Research.** Per candidate, produce: SA eligibility with a quoted span and source URL, pay converted to rand with the rate and date stated, the company's SA-hiring evidence, and the hidden-badge check. DeepSeek v4-flash, JSON output mode, static prompt first for cache hits. Measured cost: **R0.74 per 163 jobs.** Cost is not a constraint here; evidence quality is.

**Shortlist — the hard constraint.** Wellington's queue must arrive at **25–40 candidates**, never 200. At 2 minutes each that is roughly an hour. If the pipeline cannot filter to that, the pipeline is not finished. Rejecting aggressively upstream is the job.

**Review.** Hermes outputs a single numbered list — number, title, company, pay in rand, SA evidence link, hidden-badge result. Wellington replies with the numbers to drop. No tool to learn, no spreadsheet, no login.

**Publish.** Survivors go live. `reviewed_by_human = 1`, `reviewed_at` stamped.

---

## §3 THE HIDDEN BADGE

A job may display "Not listed on the major SA job boards" **only if** a geo-targeted SA search confirms it does not appear on Indeed ZA, PNet, Careers24, LinkedIn SA, or the first two pages of Google for its title plus "south africa".

Use Bright Data's SERP API with SA geo-targeting — the generic search tools available here are US-localised and will give the wrong answer. Store the check date. Re-check monthly. Where the check fails, the job can still be listed; it just does not get the badge.

This is the one claim no competitor can make, because making it would mean admitting most of their listings are not hidden. It is also falsifiable, which is why it is worth making.

---

## §4 SEED COMPANY LIST

Start from what we already hold evidence for. **Discard the rest of the database.**

**Tier A — verify and build pages first**
Assist World, RAY AI, Scalesource — all three currently advertise SA-eligible roles (found via the RemoWork teardown, §9). Highest value: foreign employers, dollar pay, actively hiring South Africans.

**Tier B — Wellington holds referral codes**
Micro1, Vetto, AfterQuery, Ethos, SME Careers, Turing, Braintrust, Mercor (link needs regenerating), RemoExperts.

**Tier B expansion — Wellington's call on signup**
Alignerr, Outlier, Mindrift, Prolific, DataAnnotation, Welo Data, Productive Playhouse.

**Tier C — verify SA hiring, then include**
ALX Africa, INFUSE, 5CA, Luno, Entersekt, OfferZen.

**Drop entirely**
Anchorage Digital (39 jobs, 38 foreign — a US crypto board that happened to respond), Datadog, Lyft, Toptal, and every SA-domestic employer per §1.

---

## §5 WHAT HERMES BUILDS

1. **Company research module** — given a company name and domain, gather SA-hiring evidence with source URLs, write to `companies` with a new `evidence_urls` JSON column and `tier`.
2. **DeepSeek client** — v4-flash, JSON output mode, static prompt first, content-hash skip, schema validation, reject on failure. Never insert a partial record.
3. **Re-scrape with full payloads** — `raw_jobs` must store the complete source text, not the old pipeline's summaries. Current payloads average 651 characters and the descriptions were discarded in July; the normaliser cannot work on those.
4. **Badge checker** — Bright Data SERP, SA geo-targeting, monthly recheck.
5. **Review list generator** — numbered markdown, one line per candidate plus evidence links.
6. **Company pages** — the primary page type. Jobs render underneath.
7. Carry forward from HERMES_BRIEF: sitemap, robots.txt, real 404, kill the 12 doorway pages and duplicate category set with 301s.

**Immediately, before anything else:** unpublish the 49 foreign-located jobs. They are live now, on a South African job board, each carrying an `sa_evidence` value reading "United States".

---

## §6 SPRINT ORDER

**0 — Stop the bleeding.** Unpublish the 49. Strip remaining false verification claims. *Hours.*

**1 — Company spine.** Research module, evidence columns, Tier A verified and written up. *Done when 3 Tier-A companies have pages with clickable evidence.*

**2 — Job layer.** Re-scrape with full payloads, DeepSeek normalisation, badge checker, first review list to Wellington. *Done when Wellington receives a 25–40 candidate list and the survivors are live.*

**3 — Content.** "Getting paid in South Africa" pillar per BUILD_PLAN_V2 §5. Verified, cited, `local-content-editor` before publish. This is what earns the right to post on Reddit.

---

## §7 STANDING RULES

1. No company or job enters without a clickable evidence URL.
2. Never publish `sa_eligibility` of `unknown` or `excluded`.
3. No SA-domestic-only employers.
4. Wellington's queue stays at 25–40. Overflow means filter harder upstream.
5. Never invent a fact, figure, customer or landmark.
6. No emojis.
7. Never claim anything is live without curling it first.
8. Never sign Wellington up for anything.
9. When Wellington says stop, stop.
