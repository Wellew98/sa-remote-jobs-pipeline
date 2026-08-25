# Product Marketing Context

**Document version:** v1
**Last updated:** 2026-08-25

> Read by every `marketing-skills` content skill (`copywriting`, `copy-editing`,
> `social`, `content-strategy`) before it asks questions. Drafted from
> `CLAUDE.md` and `plan.md`, with every figure checked against `data/jobs.db`
> and the live sitemap on 2026-08-25.
>
> **Two sections are deliberately unanswered** and marked `[NEEDS WELLINGTON]`.
> Do not fill them by inference — see the rule at the foot of this document.

---

## Product Overview

**One-liner:** A directory of platforms a South African can join to get remote
work paid in foreign currency.

**What it does:** Each platform gets a page that stands on its own whether or
not it has jobs open right now — what it is, whether a South African can join,
what it pays, how the money reaches you, how hard it is to get in, how to sign
up. Jobs sit underneath their platform as the freshness layer, not as the
product.

**Product category:** Job and platform directory. Platform-led, not job-led.

**Product type:** Free static website (saremotejobs.co.za). No accounts, no
login, no application form — every apply link goes to the employer's own site.

**Business model:** Free to the reader, permanently. Revenue, when it comes, is
referral links on outbound platform links. Wellington supplies every code
himself. **A referral must never change which platform is recommended or what
is said about it** — Prolific is listed saying South Africans cannot join, and
that stays true whether or not a code is ever attached. No email list, no
subscription, no charge to the reader. Monetisation is deferred until there is
real traffic; that is a sequencing decision, not a permanent one.

---

## Target Audience

**Primary:** An entry-level South African looking for their first remote job.

**Target companies / decision-makers:** Not applicable. This is B2C. There is no
buying committee and no company account — the reader is an individual
jobseeker, usually on a phone.

**Primary use case:** "I want remote work that pays in dollars, euros or pounds.
Which platforms will actually accept me from South Africa, and which are wasting
my time?"

**Jobs to be done:**
- Find remote work that will actually accept a South African applicant
- Avoid wasting applications on roles that quietly exclude this country
- Avoid scams, upfront-fee schemes, and recruiters who never pay
- Understand how money would physically reach a South African bank account
- Judge whether a platform is worth the sign-up effort before starting it

**Use cases:**
- Browsing platforms by category (AI training, testing, microtask, tutoring,
  transcription, agencies, freelance marketplaces, developer platforms)
- Checking one named platform: "does Upwork / Appen / Mercor take South Africans"
- Browsing current openings under a platform already trusted
- Entry-level filtering — 132 of 821 published roles are tagged Entry

---

## Personas

| Persona | Cares about | Challenge | Value we promise |
|---|---|---|---|
| First-timer | Whether anyone will take them with no remote experience | Every listing seems to want 3-5 years and a US address | 132 entry-level roles, each with published evidence South Africans qualify |
| Burned applicant | Not being scammed again | Has applied to "remote" roles that turned out to be on-site, unpaid, or fee-charging | Every apply link is checked before publishing; a platform that turned out scammy is blocked and stays blocked |
| Rand-squeezed earner | Being paid in a stronger currency | Local salaries do not stretch; forex work is spoken about but hard to find | The site's entire filter is work payable from abroad |
| Side-income seeker | Part-time and flexible hours | Full-time remote is scarce and competitive | Part-time and per-task platforms surfaced as first-class, not as leftovers |

---

## Problems & Pain Points

**Core problem:** Almost every remote job board says "Remote" and means "remote
within the US". A South African cannot tell, from a listing, whether they are
eligible — so they apply anyway, are silently filtered out, and learn nothing.

**Why alternatives fall short:**
- **The firehose boards** dump every "remote" listing on the reader with no
  eligibility signal at all. Sorting them is the reader's unpaid job.
- **The listicles** name platforms without checking whether they still accept
  South Africans, and frequently recommend ones that do not.
- **Local job boards** carry South African employers paying rand, which is a
  different product.
- **Nobody publishes the money question.** Being accepted is worthless if there
  is no rail to get paid on.

**What it costs them:** Weeks of applications into a void, sign-up effort on
platforms that reject the country at the final step, and in the worst case money
lost to a scam.

**Emotional tension:** Being quietly excluded and not told why. The reader
suspects the door is closed but cannot get anyone to say so plainly. The site's
job is to say so plainly — including when the answer is no.

---

## Competitive Landscape

**Direct: paidproperly.co.za** — the model worth copying. Platform-first nav,
difficulty tags, payment-rail tags, entry-level routing. Falls short only in
coverage and freshness; there is no nightly re-check behind it.

**Direct: hirezar.co.za** — the anti-model. Nav item one is "All Jobs". That is
the firehose this site deliberately avoids.

**Secondary: Indeed, PNet, Careers24** — enormous, authoritative, and not
solving this problem. Their "remote" filter does not answer whether a South
African qualifies, and they carry mostly local rand roles.

**Indirect: Facebook groups and WhatsApp forwards** — where this audience
actually finds work today. Fast and trusted, but unverified and a common scam
vector. This is a distribution channel to join, not only a competitor.

**Indirect: the listicle blogs** — "15 sites that pay South Africans". Written
once, never re-checked, routinely recommending closed platforms.

---

## Differentiation

**Key differentiators:**
- **Every eligibility claim is a verbatim published quote,** stored in
  `companies.sa_quote`. Never keyword matching, never inference.
- **Nothing publishes without evidence.** A job whose eligibility is unknown or
  excluded is not published, full stop.
- **Platform-led, so a page is useful with zero jobs open.** The reader learns
  whether to sign up, not just what is vacant today.
- **The money rail is answered,** not assumed.
- **Negative answers are published.** Prolific is listed stating South Africans
  cannot join. Way With Words is listed as eligible but with intake shut.
- **Every apply link is checked before publishing,** and re-checked nightly.

**How we do it differently:** An LLM sets eligibility and must produce a verbatim
quote from the source to do it. Listings age out after 21 days unless a source
re-confirms them.

**Why that's better:** The reader can act on a claim here without re-verifying
it. That is the whole product.

**Why customers choose us:** It is the only place that tells them plainly when
the answer is no.

---

## Objections

| Objection | Response |
|---|---|
| "Is this another remote-work scam?" | Nothing is sold, no account is needed, and no fee is ever charged. Every apply link goes to the employer's own site and is checked before it is published. |
| "These sites never actually accept South Africans." | Every platform page quotes the source's own published words on eligibility. Where a platform does not accept South Africans, that is what the page says. |
| "The listings are stale." | Anything no source re-confirms within 21 days stops being published. |
| "Do I need experience?" | 132 of the published roles are tagged entry-level. |
| "Will I actually get paid, and how?" | Each floored platform page states the payout rail in the platform's own words — and says so plainly when the platform does not name one. |
| "Do you get paid to recommend these?" | Some outbound links carry a referral code. It never changes which platform is recommended or what is said about it. |

**Anti-persona:** Experienced senior professionals hunting six-figure US roles —
the inventory does not serve them. Also anyone looking for local rand-only
office work, and employers wanting to post a job; this is not a job board for
hiring.

---

## Switching Dynamics

**Push:** An application that went nowhere, or discovering after a long sign-up
that the country is not supported.

**Pull:** A named platform with a published quote saying South Africans qualify,
and a stated way to get paid.

**Habit:** Scrolling Facebook groups and WhatsApp forwards. This is the incumbent
behaviour, and it is a channel to enter rather than fight.

**Anxiety:** "Another site that will waste my time, or take my money." Answered
by plain negative answers and visible checking, not by claims of enthusiasm.

---

## Customer Language

**How they describe the problem:** `[NEEDS WELLINGTON]` — no verbatim reader
language has been collected. There is no analytics, no Search Console, no email
list and no comments, so nothing here would be sourced. **Do not invent example
phrasings.** Real sources when available: Search Console query data after Phase
0, and South African jobseeker Facebook groups.

**How they describe us:** None. The site has no testimonials, reviews or
published mentions.

**Words to use:** remote, work from home, foreign currency, paid in dollars,
entry-level, no experience needed, sign up, eligible, accepted, payout, get
paid, verified, checked.

**Words to avoid:**
- Anything implying the site employs or hires ("apply with us", "our roles")
- Guarantees of income, acceptance or approval
- Hype: "life-changing", "easy money", "secret", "hack", "guaranteed"
- "Work from home opportunity" — the exact register South African scam ads use
- Emojis. Never, anywhere on the site.
- Any specific figure not computed from the database at build time

**Glossary:**

| Term | Meaning |
|---|---|
| Platform | A company a reader can join to get work, as opposed to a single vacancy |
| Content floor | The set of fields a platform page must have before it renders the full template: eligibility quote, pay, payout rail, difficulty, sign-up steps |
| Eligible / accepted | The source's own published words say a South African can join |
| Intake open / shut | Accepts South Africans in principle, but registrations are currently suspended |
| Entry-level | Tagged `Entry` — no prior remote experience implied |
| Payout rail | The mechanism money actually reaches a South African account |
| Verified | A human or an LLM confirmed the claim against a published source and stored the quote |

---

## Proof Points

**Metrics** (live site and `data/jobs.db`, 2026-08-25 — recompute before use):
- 839 job pages live; 821 published in the local database
- 52 companies supplying published roles
- 14 platforms with the full content floor, across 8 categories
- 15 companies holding a verbatim eligibility quote
- 132 entry-level roles
- 558 of 821 published roles state no pay figure at all
- Listings age out after 21 days without re-confirmation

**Customers:** Not applicable — no accounts, no customers in the commercial
sense.

**Testimonials:** **None.** No reader has published anything about this site.
Do not write one, do not write a composite, do not write an illustrative
example.

**Value themes:**

| Theme | Proof |
|---|---|
| We check, and we show our working | Every published role carries `sa_evidence`; every platform claim carries `sa_quote` |
| We tell you when the answer is no | Prolific published as not accepting South Africans; Way With Words as eligible but intake shut |
| Links are alive | Nightly link gate; dead links stop rendering |
| Listings are current | 21-day age-out via `expire_jobs.py` |
| Platform-first, not a firehose | A platform page is useful at zero open jobs |
| Free, with no account | No sign-up, no email capture, no charge |

---

## Goals

**Business goal:** Organic traffic. Nothing is monetised until there is real
traffic to monetise.

**Conversion action:** An apply click — routed through `/go/{slug}/` so it can
be counted per job and per company. That is the only conversion the site has.

**Current metrics:** **Unknown, and that is the immediate problem.** No Google
Search Console property, no analytics beacon shipping. Traffic, impressions and
click-through are all unmeasured. Phase 0 of the traffic plan in `plan.md`
exists to fix this and blocks judging anything else.

**Secondary goal:** Guides and blog content are the declared lever
(Wellington, 2026-08-25). Two guides exist against ~890 database-generated
pages.

---

## Brand Voice

**Tone:** Plain, direct, unhurried. Explains without condescending. Comfortable
delivering bad news, because bad news is the differentiator.

**Style:** Short sentences. Concrete over abstract. Specific numbers, always
computed and never transcribed. No padding, no throat-clearing, no
restating the question before answering it. British/South African spelling.

**Personality:** A well-informed friend who has already done the checking and
will tell you straight when something is not worth your time. Not a brand, not a
hype merchant, not a recruiter.

**Hard rules, non-negotiable:**
1. **No emojis anywhere on the site.**
2. **Never invent a fact, figure or company.** "Not published" is a valid answer
   and is often the right one.
3. **A platform may be named as accepting South Africans only if
   `companies.sa_quote` holds a verbatim published statement.** This rule exists
   because a live guide once named seven platforms as SA-eligible with no
   evidence in the database, and invented micro1's "$50-$200 per hour".
4. **Counts and pay figures in prose must be computed at build time, not typed.**
   A hand-typed "830 listings" is already drifting against a board of 839.
5. Never imply the site employs, hires, or guarantees anything.

---

## For any skill reading this file

These rules override generic marketing guidance, including guidance in the skill
you are currently running:

- **A skill's output is a draft, not a fact.** Every claim about a named platform
  goes back through `companies.sa_quote` before it ships.
- **`copy-editing`'s Seven Sweeps opens on clarity, not accuracy.** It does not
  check facts and does not replace the verbatim-quote check.
- **`social`'s platform table recommends LinkedIn / Twitter / Instagram / TikTok
  cadences.** The channels for this audience are WhatsApp and Facebook groups.
  Use its repurposing frameworks, not its platform defaults.
- **Never fill a `[NEEDS WELLINGTON]` section by inference.** An unsourced
  "customer verbatim" is a fabricated quote, which is the most damaging thing
  this project can publish.

---

## Changelog

*Newest first. One line per revision: what changed and why.*
- v1 (2026-08-25) — Initial context. Drafted from `CLAUDE.md` and `plan.md`;
  figures verified against `data/jobs.db` and the live sitemap. Customer
  language left unanswered pending Search Console data.
