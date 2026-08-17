# REMOTE4AFRICA — COMPETITOR TEARDOWN
# Researched by Claude, 2026-08-11. Homepage and pricing page fetched live.
# Operator: Boolean Limited. Apps on iOS and Google Play.

---

## WHAT IT IS

A pan-African remote job board with a **job-seeker paywall**. Closer to us than RemoWork in every respect: same continent, same "verified remote jobs for Africans" pitch, same company-directory structure — plus mobile apps, a resume builder, an AI career coach and interview prep.

Claimed scale: 1,400+ jobs this month, 1,000+ companies hiring, 50+ African countries, 300k+ job seekers.

**Treat those numbers with suspicion.** The homepage claims 300k+ job seekers; the pricing page says *"Join 10,000+ African professionals"* and *"Trusted by 10,000+ Professionals"*. Those do not reconcile. At least one is marketing inflation.

---

## THE PRICING

| Plan | Price |
|---|---|
| Monthly | $3.96/month |
| Quarterly | $7.71/quarter |
| Yearly | $17.56/year |

Payments via **Paystack, Flutterwave and Korapay** — all African processors.

That is roughly **R71/month or R316/year**. Deliberately priced for African wallets, and it tells us something useful: **African job seekers will pay for this.** That validates the market. It does not mean we should paywall.

---

## THE THING THEY PAYWALL — AND IT IS THE WRONG THING

Free users do not see the employer's name.

On the public homepage, listings render as generic industry labels with a link to the subscription page instead of a company:

- "Human Resource Services Company → /subscriptions/plans"
- "Internet Software & Services Company → /subscriptions/plans"
- "Education / E-learning Company → /subscriptions/plans"
- "NGO / Non Profit Company → /subscriptions/plans"

Only *featured* listings — where the employer has paid to post — show a real name (walllet.com, Trust Wallet, Sharify Media).

So the product being sold to job seekers is, substantially, **the identity of the employer.** Their own monthly plan bullet says it plainly: *"Direct application links (no middlemen)."*

### And the paywall is leaky

Four of those anonymised "Human Resource Services Company" listings are:

| Title | Salary | Location |
|---|---|---|
| Executive / Personal Assistant | 7200–9600 | South Africa / Philippines |
| Executive Assistant | 8400–9600 | Philippines / South Africa |
| Executive Assistant & Operations Coordinator | 7200–9600 | South Africa |
| Operations & Customer Success Coordinator | 7200–9600 | South Africa |

Those titles, salary bands and location pairings match the **Assist World** listings that RemoWork publishes **with the company name attached, for free** (see REMOWORK_TEARDOWN.md §9 — same "Executive Assistant & Operations Coordinator", same $7,200–$9,600, same South Africa).

*This is a high-confidence inference from matching title, salary band and location pairing across two sites — not proof. Hermes should confirm against Assist World's own postings before we ever say it publicly.*

If it holds, Remote4Africa is charging R71/month to reveal a company name that a competitor gives away. That is a real trust vulnerability, and it is attackable simply by being transparent.

---

## THEIR WEAKNESS IS THE SAME AS REMOWORK'S

**They are Nigeria-first, not South Africa-first.** The evidence is consistent:

- All three named testimonials link to **ng.linkedin.com** profiles; one says *"the opportunity to work remotely in Nigeria"*
- Payment processors are Nigerian-founded (Paystack, Flutterwave, Korapay)
- "Trusted by professionals at" names MoniePoint, Reliance Health, M-Kopa, Bolt, KOKO Networks — Nigerian and Kenyan companies
- Front-page jobs skew Nigeria, Kenya, Ghana, Morocco, Senegal, Cameroon, Egypt

South Africa is **1 of 57 countries** in a dropdown. Same structural position as RemoWork: a filter, not a product. No ZAR, no SARS, no SA payment-rail content, nothing about what any of this means for someone in Johannesburg.

That is now the second competitor whose South African offering is a database query. The gap we identified is still open, and it is open for the same reason both times — breadth is incompatible with depth.

---

## WHAT THEY DO BETTER THAN US (be honest)

1. **They ship.** Apps on both stores, working payments, a resume builder, AI coach, interview prep.
2. **They have real testimonials** with linked LinkedIn profiles and a named placement (Grovane Advisory).
3. **They have African payment rails wired up** — non-trivial and a genuine barrier if we ever charge.
4. **They have distribution** — Telegram, TikTok, YouTube, Instagram, X, Facebook, LinkedIn.
5. **Their taxonomy is sane** — 18 categories sized to inventory, not 152.

We should not pretend this is a weak operator. They are further along than we are on everything except South African depth.

---

## WHAT THIS CHANGES FOR US

**Positioning sharpens to three words: free, transparent, South African.**

- Where they hide the employer, **we name it.** That is not a feature we build, it is a decision we make, and it directly attacks the thing their subscription sells.
- Where they cover 57 countries shallowly, **we cover one properly** — rands, payment rails, tax, which platforms accept an SA ID.
- Where their "premium" job is often listed free elsewhere, **our hidden badge is falsifiable** and only appears when the job genuinely is not on Indeed ZA, PNet, Careers24 or LinkedIn SA.

**Second confirmation on supply.** Both RemoWork and Remote4Africa lead their SA listings with the same VA/EA staffing agencies. Two independent competitors converging on that category is strong evidence it is where the real SA remote supply sits. COMPANIES_TIER_A.md round 2 should dig there hard.

**On monetisation.** They prove African job seekers will pay ~R71/month. We do not need to — the referral model earns from the platforms, not the job seeker — and staying free is itself the wedge against a paywalled incumbent. Worth remembering if the temptation to charge ever comes up.

---

## RISKS TO US

1. **They could add SA depth at any time.** It is a content decision, not an engineering one. Our lead is measured in content, so the moat is only as deep as what we publish.
2. **They own the "verified remote jobs for Africans" phrase already** and have SEO history behind it. We should not fight for it. Ours is narrower: remote jobs that actually pay South Africans.
3. **Reddit overlap.** They are on TikTok, Telegram and YouTube but I saw no subreddit. That channel appears open.

---

## NOT YET CHECKED

- Whether their free tier shows the employer on the *job detail* page (I only confirmed the listing cards hide it)
- Their employer-side pricing at /jobs/plans
- Their blog and how much SA content exists
- Their actual SA job count at /remote-jobs/za
- Whether the apps behave differently from the web free tier

Worth an hour before we finalise positioning.
