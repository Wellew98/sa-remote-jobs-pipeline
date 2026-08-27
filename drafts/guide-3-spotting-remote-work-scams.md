# DRAFT GUIDE - NOT WIRED INTO THE SITE
#
# WHEN WIRING THIS IN: strip this entire header block (everything above
# the first '## ' heading). It is notes to a reviewer, not article copy,
# and it discusses token syntax in prose - shipping it verbatim would put
# meta-commentary in front of a reader.
#
# Typo fix note: the byline below must read "saremotejobs.co.za" when wired.

**Status:** proposal only. This file is imported by nothing. Do not add it to
`POSTS` in `scripts/guides_content.py` without Wellington's review.

**Why this topic first:** plan.md 6.7 ranks "how to tell a remote-work scam
from a real listing" top of the safe-topic list by intent - it matches the
exact question the audience asks ("is this another remote-work scam") and it
needs no platform-eligibility claims at all, which makes it the safest guide
on the site to write.

**Token rule:** every board-wide number is written as a double-brace
placeholder rather than typed, so it is computed from the DB at build
time. (Not spelled out literally here: a bare placeholder with no
matching entry would make `render_guide_tokens()` fail the build, which
is the designed behaviour.) The placeholders used below already exist in
`compute_guide_tokens()`: `{{total_published}}`,
`{{with_pay_count}}`, `{{without_pay_count}}`, `{{build_date_long}}`.
No new token is required. If any are added later, extend
`compute_guide_tokens()` FIRST, or the build fails on unresolved braces -
which is the designed behaviour, not a bug.

**Platform-claim rule:** this draft names platforms ONLY where the claim is a
negative finding or points at our own evidence-backed pages, and every
eligibility statement traces to `companies.sa_quote` (evidence table at the
bottom). It names NO platform as accepting South Africans beyond what those
records support.

---

# How to Tell a Remote-Work Scam From a Real Listing (South Africa)

*Updated {{build_date_long}} · saremotejobs.co.za guides*

Most "work from home" listings aimed at South Africans are not jobs. They are
recruitment fees, deposit schemes, or funnels into someone else's downline.
The cruel part is that real remote work also exists - paid in dollars or
pounds into a South African account every day - so the advice "just avoid
everything" costs honest people honest income.

This guide gives you a checklist you can apply to any listing in about five
minutes: the red flags that almost always mean scam, the green flags that
almost always mean real, and what to do when you cannot tell.

## The five red flags

**1. You pay to get the job.**
Any "registration fee", "training kit", "laptop deposit" or "clearance
certificate" you must buy before starting is the scam. Real employers deduct
lawful costs from pay you have already earned; they do not invoice you before
day one. No legitimate platform on this site charges applicants anything -
the ones we list are free to join, and we say so on every page because the
opposite claim is the oldest con in this space.

**2. The pay is absurd for the work.**
"R8,500 per week for data entry, no experience" is bait. Compare against what
real listings state: across the {{total_published}} roles on this board right
now, {{with_pay_count}} state an actual figure and {{without_pay_count}} do
not - and the ones that do cluster in ranges you can sanity-check. A number
that is wildly above every comparable role is not an offer; it is a hook.

**3. They contacted you, and urgency does the selling.**
A WhatsApp forward with "only 3 spots left, interview tomorrow" is marketing,
not hiring. Real remote hiring has a paper trail: a company domain that isn't
a day old, a named interviewer, a process that survives you asking questions.

**4. The "company" cannot be found outside the ad.**
Search the company name plus "reviews". Look for a real website with named
people. Check domain age. Scam operations reuse the same script with new
names; someone has usually posted the identical message before you.

**5. Payment goes through a person.**
Salary arriving from someome's personal bank account, or "we pay via gift
cards / crypto only", ends the conversation. Employers pay from business
accounts through traceable rails.

## The four green flags

**1. The posting names where you may live - specifically.**
Real remote employers say who can apply: "remote - South Africa", "open to
applicants in EMEA", or an eligible-countries field naming your country.
Vague global ads attract thousands of unqualified applications; specific ones
signal a real hiring process. On our site every single listing carries its
eligibility evidence verbatim for exactly this reason.

**2. The process has steps and takes time.**
Application, screening, interview, offer. Nobody legit hires you inside one
WhatsApp conversation, and nobody legit needs you to start before you have
read a contract.

**3. The money maths is boring.**
Real postings state pay in normal ranges and periods ("$1,200-$1,800 per
month", "R180 per hour"), or honestly say "competitive salary". Boring is
good. Exciting is bait.

**4. There is a real product behind the role.**
You can name what the company sells and who buys it. Your work will have a
manager, a team, outputs somebody pays for. If you cannot explain what the
business does, pause.

## The two-minute verification routine

1. Google "[company] + reviews" and "[company] + scam".
2. Open their site. Named humans? Real address? Jobs page consistent with the ad?
3. Check the email domain matches the company (hr@companyname.com, not
   companyname.careers.hiring2026@gmail.com).
4. Search the exact ad text in quotes - copy-paste farms repeat.
5. Ask one direct question ("which time zone would I work?"). A real recruiter
   answers; a scammer deflects or flatters.

## Where South African jobseekers actually get caught

Not usually by fake ads - by fake *platforms*. The shape: a site that looks
like a job board, "verifies" you for a fee, then vanishes. The defence is to
use platforms with a public track record and to never pay at the door. Every
platform reviewed on this site was checked against its own published material
before being listed, including the negative findings - Prolific, for example,
is listed here explicitly as **not** open to South African residents, with
their own words quoted. A directory that only ever says yes is selling you
something.

## If you were scammed

Report it: SAPS (opens a case number), your bank (if money moved, immediately
- reversals are sometimes possible within hours, not days), and the platform
where the ad ran. Then warn others in the groups where you found it - the
same operation often relists under a new name within weeks.

## What this site does differently

Every listing here carries: a verbatim eligibility quote or structured
location evidence, a link-health check before publishing, an honest "not
published" where no figure exists, and an age flag when a posting is old.
{{total_published}} roles are live as of {{build_date_long}}. We are a
directory, not a recruiter, and we never charge you anything.

---

## Evidence table (for Wellington's review, not for publication)

| Claim in draft | Backed by | Source |
|---|---|---|
| Board totals/counts | computed at build | `compute_guide_tokens()` |
| "Prolific... not open to SA residents" | companies.sa_quote (verbatim) | DB record `prolific`, quoted on /companies/prolific/ |
| "platforms on this site are free to join" | CLAUDE.md product rule: "The site never charges the reader" | CLAUDE.md 2026-08-22 referral section |
| Red/green flag heuristics | generic advice, no factual assertions about named parties | n/a |

**Deliberately absent:** payment-rail content (PayPal/Payoneer/Wise) - held
per standing rule pending Wellington's review. Any sentence naming a platform's
SA stance beyond Prolific above would need a fresh `companies.sa_quote` check
before wiring this in.

**New tokens required:** none.
