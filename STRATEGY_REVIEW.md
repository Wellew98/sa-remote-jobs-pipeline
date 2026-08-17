# STRATEGY REVIEW — IS THIS WORTH BUILDING?
# Claude, 2026-08-12. Written to be honest rather than encouraging.

---

## 1. THE GOAL, STATED PLAINLY

**Help South Africans get remote jobs that pay in foreign currency, and take a
cut of the transaction.**

Everything else — the board, the directory, the blog — is machinery for that.

The underlying fact that makes it work: a South African doing admin, support or
AI-training work locally earns roughly R12,000–R20,000 a month. The same person
doing the same work for a US or UK company earns **$18,000 a year, about
R27,000 a month** (Somewhere's own published figure), or $8,000–$20,000 a year
through the VA agencies we verified. RAY AI bills clients €2,520–€3,000 a month
for one assistant.

That gap is the product. It is real, it is large, and it is growing — SA has
English, a European-overlapping timezone, and a weak currency. Nothing we do
creates that arbitrage; we just make it findable.

---

## 2. IS THE USER VALUE REAL?

Yes, and this is the strongest part of the case.

The question that actually blocks a South African is not *"do remote jobs
exist?"* — Indeed ZA lists 1,000+ and Google finds them. It is:

- Will this company actually hire someone in South Africa?
- How does the money reach my bank account?
- Does PayPal work here, or do I need Payoneer or Wise?
- What does SARS want from me on foreign income?
- Is this a scam?

**Nobody answers these.** Not Indeed, not PNet, not RemoWork, not Remote4Africa.
Two competitors have SA pages that are database queries with a templated
sentence on top. That gap is not an accident of their execution — it is
structural. Neither can afford to do for 57 countries what we can do for one.

This is the part of the thesis I have the most confidence in.

---

## 3. IS IT MONETISABLE? — THE HONEST ANSWER

**The monetisation thesis has never been tested, and that is the biggest
unexamined risk in this project.**

We have spent weeks on scrapers, schemas and normalisation. We have spent zero
time verifying that the referral programmes actually pay anything. The entire
revenue model currently rests on an assumption.

### Path A — Platform referral links (current assumption)

Micro1, Mercor, Vetto, AfterQuery, Ethos, Turing, Braintrust, SME Careers.

**Unknown and urgent:** what do these actually pay? Many AI-training referral
schemes pay nothing, or a small one-off on *activation* rather than signup —
and activation rates for annotation platforms are low because most applicants
never pass vetting. A programme paying $10 on activation, with 2% of visitors
signing up and 20% activating, needs enormous traffic to matter.

**Action: read the actual terms of all nine before building anything else.**
This is a two-hour job that could invalidate or confirm the whole plan.

### Path B — Agency candidate referral (unexplored, possibly the real business)

This is the path I would test first, and we have not touched it.

VirtuHire, Somewhere, RAY AI, Assist World and Scalesource all *pay to acquire
candidates*. Somewhere runs a formal **"Refer a Candidate"** programme. These
firms earn real placement fees from employers — Somewhere charges a one-time
recruiting fee, VirtuHire bills clients monthly as EOR.

Sending them qualified, pre-screened South Africans is worth far more per head
than an affiliate signup. One placement fee plausibly exceeds a month of
referral-link income.

**Action: ask three of them directly what they pay for a successful placement.**
Wellington can send that email today. It is the highest-value unanswered
question in the project.

### Path C — Employer job postings

The site already advertises R349 per post. Realistic only once there is traffic
and an audience worth advertising to. Not a near-term line.

### Path D — Job-seeker subscription

Remote4Africa proves South Africans and Nigerians will pay ~R71/month. But
being free is our wedge against a paywalled incumbent. Keep it free; the option
stays available later.

### Path E — Productised service

CV rewriting and application coaching specifically for people applying to these
agencies. Higher margin than any of the above, and it compounds the expertise
being built anyway. Worth holding in reserve.

**Ranking by expected value: B, then A, then E. C and D are later.**

---

## 4. WHAT SUCCESS LOOKS LIKE

Concrete, so it can be measured rather than felt.

### 3 months
- 40–80 genuinely verified jobs live, zero dead links, zero on-site listings
- 10–15 company pages with real evidence
- 5 payment/tax articles published
- Referral terms for all nine platforms documented
- Answers from at least three agencies on candidate-referral fees
- **First rand earned.** Any amount. The point is proving a channel exists.

### 12 months
- 3,000–8,000 monthly visitors, mostly organic on long-tail SA queries
- Ranking for "does [platform] pay south africans" type questions
- R5,000–R15,000/month across two channels
- Reddit presence that doesn't get you banned
- A defensible reason someone returns rather than searching again

### 3 years — the ambitious version
- The default place a South African looks for international remote work
- Agencies paying for candidate flow as a routine channel
- R50,000+/month
- The company dataset is the asset, not the job listings

### The failure modes, named
1. **Abandonment.** This board has rotted twice in six weeks. It dies from
   neglect, not competition.
2. **Referral programmes pay nothing.** Path A collapses; Path B becomes
   mandatory rather than optional.
3. **Content never gets written.** The technology is solved. The moat is
   entirely in writing nobody else will write, and that takes sustained effort.
4. **Remote4Africa adds SA depth.** They could, cheaply. Our lead is only as
   deep as what we publish.

---

## 5. THE HONEST BOTTOM LINE

**Worth continuing — with one condition.**

What is genuinely good: the user need is real and unserved, the arbitrage is
large, competitors have a structural blind spot, running costs are near zero
(R0.74 per 163 jobs, free hosting), and the hard technical work is now done.
The VirtuHire pipeline proves the machine works.

What is genuinely concerning: we have built a lot of machine and verified no
revenue. That is the wrong order, and it is my error as much as anyone's. It is
also the cheapest thing to fix.

**The condition: before another line of code, spend one day answering two
questions.**

1. What do the nine platform referral programmes actually pay?
2. What will VirtuHire, Somewhere and RAY AI pay for a candidate who gets placed?

If either answer is meaningful, this is a business and the machine is ready for
it. If both are zero, the model needs rethinking before more is invested — and
better to know that now, at six weeks in, than at six months.

Everything else — the 18 on-site jobs, the `global` classifier, the thin
sources — is maintenance. Important, but not the question that decides whether
this is worth your time.

---

## 6. WHAT I WOULD DO NEXT, IN ORDER

1. **Wellington emails three agencies** about candidate referral fees. One day.
2. **Wellington reads the nine referral programme terms.** Two hours.
3. Hermes executes `CORRECTION_BRIEF.md` in parallel — it does not block the above.
4. Depending on the answers: double down on Path B, or rethink.
5. Only then: more companies, more content, more scrapers.

The machine is built. Point it at something that pays.
