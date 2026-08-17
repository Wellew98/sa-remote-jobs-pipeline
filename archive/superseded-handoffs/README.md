# SA REMOTE JOBS — START HERE
# Last updated: 2026-08-12 by Claude (architect)
#
# If you are an agent picking this project up: read this file first, in full,
# before opening anything else. Files in archive/ are DEAD. Do not act on them.

---

## CURRENT TASK

**Execute `PIPELINE_PROOF_SPEC.md`.** Nothing else.

Prove the pipeline end to end on one company (VirtuHire): scrape full job
descriptions → normalise with DeepSeek → check links → produce a numbered
review list of at most 40 jobs for Wellington.

Do not build the website. Do not add other companies. Do not write blog
content. One company, proven, then we scale.

---

## AUTHORITATIVE DOCUMENTS

Read in this order.

| File | What it is |
|---|---|
| `SPEC_V3_CURATED.md` | **The strategy.** What we're building, who it's for, the qualification bar for companies, the evidence rules. Everything else inherits from this. |
| `PIPELINE_PROOF_SPEC.md` | **The current work order.** Self-contained execution spec. Hard rules, schema, the DeepSeek prompt, acceptance tests per stage. |
| `BUILD_PLAN_V2.md` | Architecture: SQLite source of truth, static output, normalisation layer. Still valid. |
| `COMPANIES_TIER_A.md` | Company research with evidence URLs. Six verified, plus leads. Living document — add to it. |
| `REMOWORK_TEARDOWN.md` | Competitor analysis. How RemoWork sources jobs and why their SA page is weak. |
| `REMOTE4AFRICA_TEARDOWN.md` | Competitor analysis. Paid Africa job board; hides employer names behind a paywall. |

---

## THE PROJECT IN SIX LINES

We run saremotejobs.co.za. It failed twice by scraping indiscriminately —
77 of 151 apply links died, and 49 US-located jobs were published as open to
South Africans.

We are rebuilding as a **small curated directory of foreign companies that
demonstrably hire South Africans and pay in foreign currency**, with their
current openings underneath. Wellington reviews every job before it publishes.

Volume is unwinnable — Indeed ZA alone lists 1,000+ remote jobs. Our edge is
answering what nobody answers: *can I get this from here, and will the money
reach my account?*

---

## NON-NEGOTIABLE RULES

1. **Never determine SA eligibility with keyword matching or heuristics.** Only
   an LLM may set that field, and only with a verbatim supporting quote from
   the source text. This rule exists because `if 'remote' in location` put 25
   United States jobs on the live site.
2. **Never publish a job whose eligibility is `unknown` or `excluded`.**
3. **Never publish a job with empty `sa_evidence`.**
4. **No stubs or placeholders that let the pipeline continue.** A previous
   normaliser returned `None` and a regex silently took over. If you cannot
   implement something, stop and report.
5. **No SA-domestic-only employers.** Takealot, Woolworths and the banks are on
   PNet already and pay in rand. We add nothing.
6. **Never invent a fact, figure, customer or landmark.** Wellington checks.
7. **Never claim anything is live without fetching the URL yourself.**
8. **No emojis on the site.** SVG icons only.
9. **Never sign Wellington up for anything.** He handles accounts and referral
   codes himself.
10. **When Wellington says stop, stop.**

---

## LIVE FILES IN ROOT

| File | Status |
|---|---|
| `data/jobs.db` | SQLite database. **Back up before touching.** Currently holds a partly-broken import — 49 foreign-located jobs are still flagged published. |
| `jobs_data.json` | Legacy JSON, 111 jobs. Being replaced by the database. Do not extend it. |
| `jobs_data.json.2026-08-11.bak` | Backup of the original 151-job file. Keep. |
| `build_site.py` | Static site generator. Reads the legacy JSON. Will need rewriting against SQLite — **not yet, out of scope.** |
| `micro1_scraper.py` | **Works.** The reference pattern for platform scraping. Use as a template; do not rewrite from scratch. |
| `normaliser.py` | Schema and prompt are sound; the LLM caller is an unimplemented stub. Superseded by `PIPELINE_PROOF_SPEC.md` §4. |
| `scrapers.py`, `init_db.py` | Recent, partially complete. |
| `site-output/` | Currently empty. The deployed site lives in the GitHub repo. |
| `worldwide_companies.json` | 403 companies from remoteintech. Unused so far. |
| `remoteintech-companies/` | Cloned reference repo. |

---

## OUTSTANDING — NEEDS WELLINGTON, NOT AN AGENT

1. **Unpublish the 49 foreign-located jobs.** They are live right now on a
   South African job board, each carrying `sa_evidence` reading "United States".
2. Regenerate the Mercor referral link — `t.mercor.com/238bY` returns 404.
3. Confirm which of the nine platform referral codes are still live.
4. Rotate the DeepSeek API key and supply the new one.

---

## LIVE URLS

- Site: https://saremotejobs.co.za (verified live 2026-08-11)
- Mirror: https://sa-remote-jobs.pages.dev
- Repo: https://github.com/Wellew98/sa-remote-jobs (branch `master`)
- First scrape target: https://apply.workable.com/virtuhire/

---

## ARCHIVE — DO NOT ACT ON THESE

`archive/old-plans/` — superseded strategy documents. **`CLAUDE.md` in there is
actively wrong**: it states the site was never deployed. It was, and it is live.
`BUILD_PLAN.md` describes cloning RemoWork at 12,000 jobs, which we have
explicitly rejected.

`archive/old-scrapers/` — one-off scripts from the first two attempts.
`pump_jobs.py` is the script that published the 49 US jobs; kept only as a
record of what not to do.

`archive/research-inputs/` — raw research material, screenshots, old exports.
