GLM-5.3

Thought for 2 seconds

The user has a website [https://saremotejobs.co.za/](https://saremotejobs.co.za/) which appears to be a South Africa remote jobs board site that's currently a shell. They want to know how to wire up data pipelines that update daily from listed companies.

Let me first fetch the site to understand what it currently looks like, then I can give tailored advice on building data pipelines for job aggregation.

Let me fetch the URL content to see what's there.

fetch-url-content//saremotejobs.co.za/

Thought for 50 seconds

The user has a job board site for South African remote jobs. It says "777 remote jobs open to South Africans, from 14 platforms checked by hand". So they have a site (likely a static site — the content structure looks like it could be an Astro/Next.js static site or similar) that displays jobs from \~14 platforms/companies. They currently have data that seems static or manually updated ("checked by hand"), and they want to wire up data pipelines that update daily from the listed companies.

Let me think about what advice to give:

1. Understand the current stack — The site seems to be a static site. The description mentions "Checked against primary sources" and "checked by hand". The data includes job counts per platform (427 roles at Somewhere, 83 at VirtuHire, etc.), entry-level counts, pay figures, dates posted.  
2. The key problem: Job boards typically aggregate from:  
   * Company careers pages (often powered by ATS providers: Greenhouse, Lever, Ashby, Workable, Teamtailor, BambooHR, JazzHR, Recruitee)  
   * Many of these have public JSON APIs that don't require auth:  
     * Greenhouse: https://boards-api.greenhouse.io/v1/boards/{company}/jobs  
     * Lever: https://api.lever.co/v0/postings/{company}?mode=json  
     * Ashby: https://api.ashbyhq.com/posting-api/job-board/{company}  
     * Workable: https://apply.workable.com/api/v1/widget/accounts/{account}?details=true or https://{company}.workable.com/api/jobs  
     * Teamtailor: needs API key  
     * Recruitee: https://{company}.recruitee.com/api/offers/  
3. From the listed companies on their site:  
   * Somewhere (formerly Shepherd) — they use their own site? Somewhere.com — I believe they have careers pages. Possibly Greenhouse?  
   * Cherry Assistant — they mentioned "public Workable board" for Hire Overseas. Cherry Assistant might use Workable too.  
   * Hire Overseas — explicitly "running a public Workable board"  
   * Lionbridge — big company, might have own ATS  
4. Architecture recommendation:  
   * Option A: Static site \+ scheduled rebuild (GitHub Actions cron daily → fetch jobs → build JSON → deploy to Netlify/Vercel/Cloudflare Pages)  
   * Option B: Separate pipeline (cron job) that writes to a database (Supabase, Postgres) and the site queries at runtime/build time  
   * Option C: Use an existing job aggregator API (e.g., their listed sources might be scrapable via RSS feeds, or use services like SerpAPI for LinkedIn/Indeed — though scraping LinkedIn violates ToS)  
5. Practical steps:  
   * For each of the 14 platforms, identify the ATS they use  
   * Write small fetchers/normalizers per source  
   * Common schema: title, company, location eligibility, salary, level (entry/mid/senior), URL, posted date, apply link  
   * Dedupe, filter for South Africa eligibility (keyword matching on location fields: "South Africa", "Africa", "Global", "LATAM, South Africa", "Remote \- Worldwide")  
   * Entry-level detection: keywords like "no experience", "entry level", "junior", "beginner"  
   * Salary extraction: regex for $X,XXX/mo, R15,000 etc.  
   * Store raw HTML/JSON snapshots for audit ("checked against primary sources")  
   * Link validation: re-check apply links on each build (they mention "Every apply link is re-checked on each build")  
   * GitHub Actions cron: schedule: cron '0 4 \* \* \*' — note GH Actions scheduled workflows can be delayed and disabled after 60 days of repo inactivity (need to keep repo active)  
   * Alternative schedulers: cron-job.org, Cloudflare Workers Cron Triggers, Vercel Cron Jobs  
6. Legal/ethical: respect robots.txt, rate limits, ToS. Prefer official APIs and RSS feeds. Many ATS boards are public data.

Let me think about what the actual site is built with. The fetched content shows a fairly typical marketing/jobs static site. The description says "checked by hand" — so it might have been built by an AI agent or manually. The user says "it's just a shell" — meaning they don't have the data pipeline yet; the numbers might be static placeholders.

I should probably check what stack the site uses to tailor advice. I could fetch the raw HTML to look at the generator meta tag. Let me try fetching the page again — but the tool returns Markdown, not raw HTML, so I can't see the generator tag. Hmm. Maybe I can search for the site. Actually, let me not overdo it. I could try fetching a URL like the sitemap or a jobs JSON file to guess the stack. But this might be excessive.

Actually, let me think about what's most helpful:

The user needs:

1. A clear mental model: sources → fetchers → normalizer → store → site build  
2. Concrete identification of ATS APIs for the platforms they list (Somewhere, VirtuHire, Cherry Assistant, Hire Overseas, Hire Hangar, Scalesource, Lionbridge, etc.)  
3. Sample code for one or two fetchers  
4. Scheduling options with pros/cons  
5. Data freshness checks / link validation

Let me quickly verify the ATS providers for a few of these companies so I can give accurate API endpoints. I should be careful not to hallucinate. Let me search for a few:

* Somewhere.com careers — Somewhere (formerly Shepherd): I recall they post jobs on their own site somewhere.com/jobs or via... not sure. Let me search.  
* Cherry Assistant careers — they mentioned "Own careers page" — likely Workable.  
* Hire Overseas — "running a public Workable board" — confirmed Workable.  
* Hire Hangar — static careers copy.  
* Scalesource — own board.  
* VirtuHire — SA agency.  
* Lionbridge — big company with Workday? Lionbridge careers... Lionbridge uses their own careers portal, maybe iCIMS or Phenom.

Rather than searching for every company, I can do a couple of quick searches to verify the main ATS API endpoints and which ones these companies use. Let me do a few searches in parallel:

1. "Somewhere.com jobs API greenhouse OR lever OR workable" — hmm, better: "somewhere.com careers API"  
2. "Cherry Assistant workable careers"  
3. Greenhouse boards API public endpoint documentation — I know this: [https://developers.greenhouse.io/job-board.html](https://developers.greenhouse.io/job-board.html) — GET https://boards-api.greenhouse.io/v1/boards/{token}/jobs returns JSON with jobs including location, updated\_at, etc. This is well-established knowledge.  
4. Lever postings API: https://api.lever.co/v0/postings/{company}?mode=json — well-established.  
5. Ashby: https://api.ashbyhq.com/posting-api/job-board/{org} — well-established.  
6. Workable: https://apply.workable.com/api/v3/accounts/{account}/jobs or widget API — there's https://{sub}.workable.com/api/jobs?details=true I believe. The widget API: https://apply.workable.com/api/v1/widget/accounts/{account}?details=true. Also a JSON endpoint. I'm fairly confident about https://apply.workable.com/api/v1/widget/accounts/{company}.

Since the user's site already lists these companies with role counts, maybe they already have data from somewhere. The site says "777 open roles" — where did that come from? Maybe manually. The user wants automation.

Let me do a few targeted searches to figure out the ATS for the top companies (Somewhere with 427 roles is the biggest source). Actually, Somewhere.com — they're a big remote staffing company for the Philippines/LatAm/South Africa. Their jobs page: somewhere.com/jobs. I believe it's a custom site, possibly with an API endpoint. Let me search.

I'll do parallel searches:

1. "somewhere.com jobs" careers page ATS  
2. "cherryassistant.com" workable  
3. "virtuhire" careers jobs board  
4. Maybe "hirehangar" "scalesource" jobs

Actually, I should be careful about spending too many searches. The user's core question is "how to wire up data pipelines that update everyday from the listed companies". The generic architecture advice matters most, plus concrete endpoints for common ATSs. I can identify the ATS per company as a step they do themselves, but giving them a head start on the big ones is valuable.

Let me do a handful of searches in parallel:

1. web\_search: "somewhere.com jobs careers API"  
2. web\_search: "Cherry Assistant careers workable"  
3. web\_search: "VirtuHire careers jobs South Africa"  
4. web\_search: "Scalesource careers jobs"

And maybe also check Lionbridge. Hmm, but I can keep it to these four. Actually let me also search for the generic ATS API endpoints to confirm current formats — but I'm confident about Greenhouse/Lever/Ashby. Workable I'm somewhat confident. Let me verify Workable's public jobs API quickly too.

Let me batch:

1. "somewhere.com careers jobs board"  
2. "Cherry Assistant workable careers page"  
3. "Workable public jobs API JSON endpoint"  
4. "VirtuHire jobs careers"

That's 4 parallel searches. Then I'll compose the answer.

Actually, let me think about whether searching is necessary. The user asked "how to wire up data pipelines that update everyday from the listed companies". A good answer:

1. Map each source to its extraction method (official API \> RSS \> HTML scrape). Most of these staffing companies use hosted ATS boards with public JSON endpoints. I can give the endpoint patterns for Greenhouse, Lever, Ashby, Workable, Recruitee, Teamtailor, JazzHR, BambooHR, Rippling.  
2. Build a small ETL: Python or Node script per source, normalize into one schema, dedupe, filter for SA eligibility, classify entry-level, extract salary, validate links.  
3. Store: JSON files in repo (simplest for a static site) or a small Postgres/Supabase if they want a database.  
4. Schedule: GitHub Actions cron (free), Vercel Cron, Cloudflare Workers Cron Triggers, cron-job.org pinging a webhook.  
5. Rebuild site on data change: if static site (Astro/Next), the GitHub Action can rebuild and deploy; or site reads JSON at runtime.  
6. Ops concerns: ATS changes break parsers → snapshot raw responses, alert on count drops (e.g., if Somewhere drops from 427 to 0, something broke rather than reality), robots.txt/ToS, rate limiting.

The searches would add specificity: e.g., "Somewhere uses X" — that makes the answer concretely actionable for their actual sources. Given their site lists specific companies, I think 3-5 quick searches are worth it.

Let me search:

1. somewhere.com jobs API/careers — how do they list 427 roles?  
2. Cherry Assistant careers — Workable?  
3. VirtuHire careers — what board?  
4. Workable JSON API endpoint (verify)

Also possibly:  
5\. Lionbridge careers API — Lionbridge has a "General Application \- GLOBAL" posting; Lionbridge careers run on... I think Lionbridge uses "jobs.lionbridge.com" powered by Avature or Phenom. Not critical.

Let me run the searches now.

After that, I'll write the answer with:

* A quick architecture diagram (text)  
* Source-by-source table: company → likely extraction method  
* Code samples: one fetcher (Workable), the normalizer skeleton, SA-eligibility filter, GitHub Actions workflow  
* Scheduling options  
* Failure modes and guardrails  
* Legal notes

I must use *formath*...*there*

′

*snomathherereally*.*Maybesalaryregex*—*nomathneeded*.*Fine*,*minimalornomathexpressions*.*IfImentionthingslike*"427→0"*noneedfor*. Actually numbers with dollar signs for salaries like 1,000–2,000—Ishouldbecareful:"1 000 – 2 000" in their site. In my answer, if I write salary amounts with dollar signs, the math formatting rule says math must use . A literal "$1,000" is not math, it's currency. But to be safe, I can write "USD 1,000–2,000" or just avoid inline dollar amounts. Actually dollar signs for currency could be misinterpreted by the renderer as math delimiters. The instruction says all math expressions use ; currency isn't math. But to avoid rendering issues, I'll write salaries like "USD 2,000–3,600/mo" or "R15,000". Safer.

Let me run the searches.

Web searchsomewhere.com jobs careers board API

Web searchCherry Assistant careers workable jobs

Web searchWorkable public jobs JSON API endpoint apply.workable.com

Web searchVirtuHire careers jobs board South Africa

Thought for 14 seconds

Good findings:

* Somewhere: custom site at somewhere.com/jobs with 1720 open roles (the user's site says 427 — filtered for SA presumably). It's a custom site, probably with an internal API — need to check network calls, but there may be a JSON endpoint. Somewhere.com might be a custom Next.js app; their jobs endpoint might be discoverable.  
* Cherry Assistant: cherryassistant.com/jobs — custom-looking URLs, but could be Webflow \+ a jobs API, or Workable embed. The URL pattern with UUID suggests a custom CMS (maybe Webflow CMS or a custom app). Actually cherryassistant.com/jobs/customer-service-and-scheduling-coordinator-b5798bc5... looks like Webflow CMS item slugs. Hmm, could also be their own app.  
* VirtuHire: apply.workable.com/virtuhire — confirmed Workable\!  
* Workable public API confirmed: apply.workable.com/ careers pages, JSON endpoint exists. The known endpoint: https://apply.workable.com/api/v1/widget/accounts/{account}?details=true or https://apply.workable.com/api/v3/accounts/{account}/jobs. Let me recall: Workable has "Widget API": https://apply.workable.com/api/v1/widget/accounts/{account} returns jobs list. Also https://{account}.workable.com/api/jobs. The sevic.dev note mentions widget-style JSON endpoint. I'll present it generally: fetch https://apply.workable.com/api/v1/widget/accounts/{account}?details=true and note the alternative.  
* Hire Overseas: Workable too (from the site copy "running a public Workable board" — the user's own site says so).

So the pattern: most of these staffing agencies run Workable boards. Great — Workable has a public unauthenticated JSON API. That's the easiest pipeline.

Somewhere has 1720 roles on their site — biggest source. Their site is custom; maybe there's an API. Let me quickly check if somewhere.com/jobs has an API endpoint. I could fetch [https://somewhere.com/jobs](https://somewhere.com/jobs) and look for hints, but the fetch tool returns Markdown, not raw HTML with scripts. I could guess endpoints like somewhere.com/api/jobs — risky. Let me do one more search: "somewhere.com api jobs json". Hmm, might not find anything. Alternatively, fetch the fantastic.jobs or jobspipe page about Workable to get exact endpoint format. Let me fetch [https://sevic.dev/notes/workable-public-jobs-api-nodejs/](https://sevic.dev/notes/workable-public-jobs-api-nodejs/) or fantastic.jobs/ats/workable to confirm the endpoint syntax. That would make my code sample accurate.

Also maybe quickly verify Somewhere's source: search "somewhere.com" greenhouse OR lever OR ashby. Let me batch:

1. fetch\_url\_content: [https://fantastic.jobs/ats/workable](https://fantastic.jobs/ats/workable) (to get endpoint format)  
2. web\_search: "somewhere.com jobs" API OR JSON scrape

Actually the sevic.dev page might be more precise on the endpoint. Let me fetch both sevic.dev and do a search on Somewhere's stack. Two calls in parallel.

Actually, let me also consider: the user's site itself — what's it built with? It might be Astro or similar. The user says "it's just a shell". The numbers (777 jobs, 14 platforms) suggest data exists somewhere — maybe hardcoded or from a previous manual/AI run. The user wants the pipeline. I don't need to know the site stack precisely, but I can advise: keep the static site, have the pipeline commit data JSON files, rebuild daily. That works regardless of framework.

Let me do the two calls.

fetch-url-content//sevic.dev/notes/workable-public-jobs-api-nodejs/

Web searchsomewhere.com jobs scrape API greenhouse lever ashby greenhouse.io

Thought for 1 minute, 26 seconds

*   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
  *   
*   
*   
*   
*   
*   
*   
*   
*   
*   
*   
*   
*   
*   
*   
*   
*   
*   
*   
*   
* 

Good news: what you have is closer to done than you think. Your site already has the hard part (the design, the taxonomy, the "verified" framing). What's missing is one boring, well-understood piece of plumbing. Here's the whole picture, then the specifics for your actual sources.

## The shape of it

css

copy

download

\[14 source extractors\] → \[normalizer \+ SA filter\] → \[jobs.json committed to repo\]

                                                          ↓

\[GitHub Actions cron, daily\] ————————→ push triggers rebuild → your site is fresh

No servers, no database needed. The pipeline runs once a day, writes JSON, and your existing site build reads that JSON. Git history doubles as your audit trail — which conveniently backs up your "checked against primary sources" claim.

## Step 1: Map each platform to its extraction method (80% of the work)

Most staffing agencies don't build their own job boards — they use hosted ATS products that expose public, no-authentication JSON endpoints. You don't need to scrape HTML at all for most of them:

| ATS | Public JSON endpoint | How to spot it |
| ----- | ----- | ----- |
| Workable | https://www.workable.com/api/accounts/{slug}?details=true | careers URL is apply.workable.com/{slug} |
| Greenhouse | https://boards-api.greenhouse.io/v1/boards/{board}/jobs | boards.greenhouse.io/{board} |
| Lever | https://api.lever.co/v0/postings/{company}?mode=json | jobs.lever.co/{company} |
| Ashby | https://api.ashbyhq.com/posting-api/job-board/{org} | jobs.ashbyhq.com/{org} |
| Recruitee | https://{company}.recruitee.com/api/offers/ | {company}.recruitee.com |

For your specific list:

* VirtuHire → confirmed Workable: their board lives at apply.workable.com/virtuhire, so https://www.workable.com/api/accounts/virtuhire?details=true will hand you every job as JSON.  
* Hire Overseas → also Workable (your own site copy says so).  
* Somewhere → custom site (\~1,720 roles on somewhere.com/jobs). Open the jobs page, hit F12 → Network tab → filter to XHR/Fetch → reload, and you'll almost certainly find the request that returns the job list as JSON. Copy that URL into your pipeline. Modern sites load jobs client-side via an unauthenticated call like this \~90% of the time.  
* Cherry Assistant, Hire Hangar, Scalesource, etc. → same DevTools trick first; only fall back to HTML parsing (cheerio, or Playwright if it's JS-rendered) if there's genuinely no JSON call.

This detection step — 20 minutes per source, once — is the only genuinely manual work in the whole project.

## Step 2: One small fetcher per source, one shared normalizer

Each fetcher's only job is to turn its source into the same flat shape:

js

copy

download

// pipeline/sources/workable.mjs — Node 18+, zero dependencies

export async function fetchWorkable(slug, company) {

  const res \= await fetch(

    \`https://www.workable.com/api/accounts/${slug}?details=true\`,

    { headers: { "User-Agent": "saremotejobs-pipeline/1.0 (+https://saremotejobs.co.za)" } }

  );

  if (\!res.ok) throw new Error(\`${company}: HTTP ${res.status}\`);

  const data \= await res.json();

  return (data.jobs ?? \[\])

    .filter((j) \=\> j.title && (j.shortlink || j.url))

    .map((j) \=\> ({

      source: company,

      externalId: j.id ?? j.shortcode,

      title: j.title,

      url: j.shortlink ?? j.url,

      location: j.location?.location\_str ?? "Unknown",

      description: (j.description ?? "") \+ (j.full\_description ?? ""),

      postedAt: j.published\_on ?? j.created\_at ?? null,

    }));

}

Then one normalizer applies your actual editorial rules. Your homepage already shows you what these rules are — "Priority Location: Africa or LATAM", "Eligible locations: South Africa" — so encode them:

js

copy

download

// default-deny: only include a job when it positively matches

const SA\_OK \= \[/south africa/i, /\\bafrica\\b/i, /worldwide|global|anywhere|international/i\];

const SA\_BLOCK \= \[/u\\.?s\\.? only/i, /americas only/i, /north america only/i\];

export function eligibleForSA(job) {

  const hay \= \`${job.location} ${job.title} ${job.description}\`;

  if (SA\_BLOCK.some((r) \=\> r.test(hay))) return false;

  return SA\_OK.some((r) \=\> r.test(hay));

}

const ENTRY \= /(no experience|entry\[- \]level|junior|beginner|trainee|graduate)/i;

Two things worth doing while you're in here:

1. Track firstSeenAt separately from postedAt. Keep a small state.json of previously seen job IDs. ATS dates are unreliable; your own first-seen timestamp is what makes your "Added recently" section and posted dates truthful.  
2. Re-check apply links on every run (a simple fetch; 404/410 \= drop it). Your site promises this — "every apply link is re-checked on each build" — and dead links are the fastest way to burn trust on a job board.

One honest framing note: since your brand says "checked by hand," let the pipeline *draft* and you *spot-check*. Have it log every job it couldn't confidently classify (no SA match, no clear level) into a review file you glance at weekly. That keeps "verified" true instead of aspirational.

## Step 3: The daily schedule

GitHub Actions cron, free, in the same repo as the site:

yaml

copy

download

\# .github/workflows/refresh-jobs.yml

name: refresh-jobs

on:

  schedule:

    \- cron: "17 3 \* \* \*"   \# daily; off the hour — GH's queue is crowded at :00

  workflow\_dispatch: {}     \# manual "run now" button

permissions:

  contents: write

jobs:

  refresh:

    runs-on: ubuntu-latest

    steps:

      \- uses: actions/checkout@v4

      \- uses: actions/setup-node@v4

        with: { node-version: 22 }

      \- run: node pipeline/run.mjs          \# fetch all sources, write src/data/jobs.json

      \- name: Commit fresh data

        run: |

          git config user.name "jobs-bot"

          git config user.email "bot@saremotejobs.co.za"

          git add src/data

          git diff \--cached \--quiet || git commit \-m "data: refresh $(date \-u \+%F)"

          git push

      \- name: Alert on failure

        if: failure()

        run: curl \-X POST \-d '{"content":"job pipeline failed"}' ${{ secrets.ALERT\_WEBHOOK }}

The push automatically triggers a rebuild on Netlify/Vercel/Cloudflare Pages — your site updates itself. (Alternatives if you're not on GitHub: Vercel Cron Jobs hitting an API route, or Cloudflare Workers Cron Triggers. But repo-commit is the simplest and most auditable.)

## Step 4: Guardrails so it doesn't silently rot

This is what separates a real pipeline from a script that works on day one and lies to you by day thirty:

* Never publish an empty pull. If Somewhere suddenly returns 0 jobs (instead of 427), that's a broken parser or a changed API — not reality. Rule: if a source returns less than 40% of its 7-day rolling median, keep yesterday's data for that source, mark it stale, and fire the alert. A job board showing stale data beats one showing nothing.  
* Snapshot raw responses per source per day (data/raw/{source}/{date}.json, pruned after a couple of weeks). When something breaks, you'll be debugging against what the API actually said, not your memory. Git history of the normalized JSON also works.  
* Be a polite client: identify yourself in the User-Agent (done above), fetch sources sequentially with small delays. These are public boards, so you're fine — but avoid LinkedIn/Indeed scraping entirely (ToS violations, and they actively block it).  
* Expect parsers to break. ATS companies change their JSON shapes occasionally. The alert-on-failure step is your early warning.

## One shortcut worth knowing

For breadth beyond your 14 verified platforms, there are free public remote-job APIs you can pull as secondary sources — Himalayas (himalayas.app), Remotive (remotive.com/api/remote-jobs), RemoteOK. They won't have your SA-eligibility curation, and your whole differentiator *is* the curation — so I'd treat them as optional filler, with your hand-verified sources always featured as primary.

---

If you tell me two things — what the site is built with (Astro/Next/plain HTML?) and what request you find in the Network tab when you load somewhere.com/jobs — I'll write you the actual Somewhere fetcher and the run.mjs orchestrator that ties the whole thing together.

Chatgpt 

To make this work reliably, treat it as a small data product:

1. **Company source registry** Create a database table (or a simple JSON/CSV initially) containing each company:

   * Company name  
   * Careers URL / ATS URL  
   * Source type: Greenhouse, Lever, Workday, Ashby, custom page, etc.  
   * Fetch frequency  
   * Whether it is active  
   * Any filters, such as South Africa / remote / engineering

**One normalized jobs table** Every connector should produce the same shape of data:

 type Job \= {  
  source: string  
  externalId: string  
  title: string  
  company: string  
  location: string | null  
  workplaceType: "remote" | "hybrid" | "onsite" | null  
  description: string | null  
  applyUrl: string  
  postedAt: string | null  
  discoveredAt: string  
  updatedAt: string  
  active: boolean  
}

2.  The key is `source + externalId`. That lets daily imports update an existing job instead of creating duplicates.

3. **Use APIs where possible** Many employers use applicant-tracking systems with accessible public endpoints:

   * **Greenhouse**: public board API  
   * **Lever**: public postings API  
   * **Ashby**: public job board API  
   * **SmartRecruiters**: public postings API  
4. Build a separate connector per platform, then map its fields into your normalized `Job` record. This is far more reliable than scraping HTML.

5. **Scrape only custom careers pages** For companies with bespoke sites:

   * Fetch the page daily.  
   * Extract job links and structured data (`JobPosting` JSON-LD) first.  
   * Use a targeted HTML parser such as Cheerio or Playwright only when necessary.  
   * Respect terms of service, `robots.txt`, rate limits, and avoid login-protected sources.  
6. **Schedule a daily ingestion job** Run the pipeline using one of:

   * GitHub Actions scheduled workflow  
   * Vercel Cron  
   * Cloudflare Workers Cron Triggers  
   * Railway/Render cron job  
   * Supabase Edge Functions plus scheduled invocation  
7. A good first schedule is once per day, for example at `05:00` South Africa time. Run connectors independently so one broken source does not stop every update.

8. **Upsert, then mark stale jobs inactive** Each run should:

   * Fetch all current jobs from a source.  
   * Validate and normalize them.  
   * Upsert them into the database.  
   * Mark jobs from that source as inactive if they were not observed in the latest successful run.  
   * Record the run result, job count, failures, and timestamp.  
9. Do not delete expired jobs immediately. Keep them inactive so you can audit source changes and avoid breaking shared links.

10. **Add review and monitoring** You need a small internal admin view with:

    * Failed source runs  
    * Last successful import per company  
    * Newly discovered jobs  
    * Suspected duplicates  
    * Manual approve/hide controls  
    * A way to flag bad location or remote classifications  
11. Send yourself an email or Slack alert if a source fails repeatedly or suddenly drops from, for example,  
12. 20  
13. jobs to zero.

A practical stack for your site would be:

* **Frontend:** keep the existing site  
* **Database/Auth/Admin:** Supabase/Postgres  
* **Ingestion:** TypeScript worker or serverless functions  
* **Scheduling:** GitHub Actions or Vercel Cron  
* **Parsing:** native `fetch`, Cheerio, and Playwright only for difficult sites  
* **Observability:** ingestion-runs table plus email alerts

Your initial build order should be:

1. List the companies and identify their ATS platform.  
2. Add Postgres tables for `companies`, `jobs`, and `ingestion_runs`.  
3. Implement Greenhouse and Lever first.  
4. Run them locally and confirm deduplication/inactivation behavior.  
5. Schedule the job daily.  
6. Add custom scrapers one company at a time.  
7. Connect the frontend to query only active, approved jobs.

The important design decision is to avoid “one scraper for every website.” Build platform connectors first. A single Greenhouse connector can often support dozens of employers with only configuration changes.

Grok Advice

Your site already frames the product as primary-source, re-checked listings (not a scrape-of-scrapers). Wire the daily pipeline around that: allowed sources only, normalize into one schema, then rebuild pages.

What “everyday from listed companies” actually is  
You do not need one giant crawler. You need per-source adapters:

Official job APIs (Greenhouse, Lever, Ashby, Workable public boards, SmartRecruiters, etc.)  
RSS / Atom / sitemap if they publish them  
Careers JSON the page already loads (only if ToS \+ robots allow)  
Manual / semi-manual for the rest (copy-paste or a human “verify” queue)  
If a company forbids automated access, do not scrape it. Mark it ingest: manual and keep the verification ritual you already market.

Target data model  
Store jobs and companies separately.

Company

id, name, type (agency / platform)  
ingest\_type (api | rss | allowed\_html | manual)  
source\_config (board token, feed URL)  
sa\_eligible\_rule (how you decide SA is allowed)  
payment\_notes, last\_verified\_at  
Job

external\_id \+ company\_id (unique)  
title, level, category  
locations\_raw, sa\_eligible (bool \+ quote/snippet)  
pay\_min, pay\_max, currency, pay\_period  
apply\_url, apply\_url\_ok (HEAD/GET check)  
posted\_at, first\_seen\_at, last\_seen\_at, is\_active  
no\_experience (from explicit text only)  
Keep the source quote that proves SA eligibility. That is the product.

Daily pipeline (simple and honest)  
sql  
copy  
download  
schedule (daily, e.g. 04:00 SAST)  
  → fetch each adapter  
  → normalize \+ filter SA  
  → upsert jobs  
  → mark missing jobs inactive  
  → re-check apply URLs  
  → recompute homepage stats (777 / 136 / 265\)  
  → rebuild / publish site  
Stack that matches a “shell” site:

Postgres (or SQLite to start)  
Python (httpx \+ pydantic) or n8n / Prefect / GitHub Actions  
Cron / Actions once a day  
Static site rebuild (Astro / Next / Hugo) from DB or generated JSON  
Example GitHub Action: nightly workflow that runs ingest && build && deploy. No need for Kubernetes.

Adapter pattern (one file per platform)  
text  
copy  
download  
adapters/  
  somewhere.py      \# official board if they have one  
  virtuhire.py  
  cherry\_assistant.py  
  hire\_overseas.py  \# Workable public API if offered  
  scalesource.py  
  manual\_csv.py     \# fallback  
Each adapter returns the same list of dicts. A shared layer:

dedupe on (company\_id, external\_id)  
parse money ($1 000 – 2 000/mo → min/max/currency)  
sa\_eligible only if location text or company policy is explicit  
never invent “no experience”; require phrases like “entry”, “no experience”, “beginner”  
SA filter (do this in code, not by vibe)  
Keep a small rules file per company:

allow if location contains South Africa / Africa / worldwide and company page already verified SA  
reject US-only / visa-required unless they name SA  
store the matching sentence for the UI (“Own careers page: …”)  
That is how you stay consistent with “checked against primary sources.”

Apply-link health (you already claim this)  
After ingest:

HTTP check each apply\_url (follow redirects, treat 404/410 as dead)  
if dead → is\_active \= false or hide from “open roles”  
recrawl only URLs, not whole sites  
Daily is enough. Hourly will get you blocked.

Stats your homepage already needs  
sql  
copy  
download  
SELECT  
  COUNT(\*) FILTER (WHERE is\_active) AS open\_roles,  
  COUNT(\*) FILTER (WHERE is\_active AND no\_experience) AS entry,  
  COUNT(\*) FILTER (WHERE is\_active AND pay\_min IS NOT NULL) AS with\_pay,  
  COUNT(DISTINCT company\_id) FILTER (WHERE is\_active) AS platforms;  
Write those numbers into stats.json at build time so the shell stays static and fast.

How to start this week (not a rewrite)  
Export your current 14 platforms into companies.yaml with ingest\_type.  
Implement adapters only for boards that publish Greenhouse/Lever/Workable/Ashby.  
Put everyone else on a Google Sheet / CSV that you paste into manual\_csv until an official feed exists.  
Run ingest locally → inspect 50 rows → then schedule.  
Add URL checker \+ “last 30 days” query last.  
That gets you daily updates without pretending every careers page is a public API.

Rules that keep you out of trouble  
Read robots.txt and ToS per domain. If they say no bots, use manual or ask for a feed.  
Identify your User-Agent (SARemoteJobsBot \+ contact email).  
Rate-limit hard (1 request every few seconds per host).  
Cache aggressively; do not hammer the same board.  
Do not sell or republish full JD text if the source forbids it — store title, location, pay, apply URL, and a short citation.