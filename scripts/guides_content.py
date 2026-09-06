"""
Guides (blog) content for SA Remote Jobs.
Every factual claim must trace to the jobs DB, a platform record in
`companies` (sa_quote / pay_note / payment_methods / intake_note), or a cited
primary source.
Payment-rail articles (PayPal/Payoneer/Wise) are deliberately ABSENT — they
require Wellington's review.

2026-08-24 — both posts rewritten after an audit found Rule 1 and Rule 6
breaches serving live. The AI-training post had asserted South African
eligibility for seven platforms with NO eligibility evidence in the database
(Braintrust, Turing, Ethos, SME Careers, RemoExperts, Vetto, Lionbridge), and
quoted "$50–$200 per hour" for micro1 as "observed rates in our current data"
when micro1 has 26 rows and not one of them carries any salary figure at all.
It also contradicted the site's own platform pages: the guide said Mercor and
AfterQuery accept South Africans while /companies/mercor/ says in terms that
"Mercor does not name South Africa, and we will not pretend otherwise".

RULE FOR ANY FUTURE EDIT: a platform may be named here as accepting South
Africans only if companies.sa_quote holds a verbatim published statement. If
you cannot quote it, do not claim it. "We could not verify this one" is a
valid and useful thing to tell the reader.

FIXED 2026-08-25 (was the known weakness noted here): "remote-jobs-south-
africans-can-get-2026"'s board-wide counts and pay figures used to be a
hand-written snapshot, date-stamped in the copy. They did not update with
the build, which is exactly how "189 live listings" survived into a board of
830, and how "830" itself was still there days after the DB read 821 locally
and 836 live. They are now {{token}} placeholders - see
compute_guide_tokens() in build_site.py, which substitutes every one of them
against the live jobs/companies tables on every build. An unresolved token
fails the build rather than shipping literal brace text, so a new number
this file references has to be added there before it can be used here.

This does NOT apply to the AI-training post's platform-specific numbers
(Mercor's "408 live roles", AfterQuery's per-role rates, and so on) - those
are a dated primary-source snapshot of each platform's OWN board on the day
we read it, not a count of rows in our database, and cannot be
recomputed from our jobs table (we only ever store the subset that clears
Rule 1 and Rule 3, never the platform's full board). Re-verify those by
hand against the platform's own site; do not try to tokenise them.
"""

import datetime

POSTS = [
    {
        "slug": "ai-training-platforms-that-accept-south-africans",
        # Which company_platform_category this guide is relevant to, for the
        # "Worth reading first" link build_job_page adds to a job page. Every
        # job at a floored ai-training company (micro1, Mercor, AfterQuery,
        # Prolific) links here; see guide_posts_rendered() in build_site.py.
        "topic": "ai-training",
        # Target keyword, recorded so a guide's intent survives the
        # session that wrote it. Guides 3 and 4 take theirs from
        # plan.md; 1 and 2 predate the keyword study and were matched
        # to it afterwards. Internal only - never rendered.
        "keyword": "ai training jobs south africa",
        "section": "Types of work",
        # No "updated" key: these four have been edited since
        # publication, but nobody recorded WHEN they were last checked
        # against their sources. Stamping today would be the
        # verified_at bug again - a script run reported as a
        # verification. Absent means build_guide_page emits no
        # dateModified at all, which is honest. A post earns one the first
        # time it is genuinely re-checked against its sources.
        "faqs": [],
        "title": "Which AI Training Platforms Actually Accept South Africans",
        "date": "2026-08-24",
        "excerpt": "Four AI training platforms, checked against their own published words: what each says about South African eligibility, what it pays, and how the money reaches you. Including the big one that says no.",
        "body": """
<h2>The problem with AI training job lists</h2>
<p>Most &ldquo;AI training jobs for Africans&rdquo; articles are written by people who have never applied. They list platforms that quietly reject South African applicants at signup, quote pay rates that do not exist, and recommend routes that dead-end at a &ldquo;country not supported&rdquo; screen.</p>
<p>This list works differently. A platform appears below only if we can point at its own published words about who may join, and we quote those words rather than summarise them. Where a platform does not name South Africa, we say so instead of implying otherwise. Where it publishes no pay rate, we leave the number out rather than estimate one.</p>
<p>That leaves four platforms. One of them is here to tell you not to bother. Everything below was checked on 22&ndash;24 August 2026.</p>

<h2>Micro1 &mdash; the clearest evidence of the four</h2>
<p>A US AI data-research company that hires contractors worldwide as &ldquo;experts&rdquo; to train and evaluate AI models. You do not get hired into a job: you join the platform, sit an AI interview, and are matched to client projects across engineering, science, medicine, law and other domains. It is part-time by design &mdash; micro1 expects roughly 15&ndash;20 hours a week and says outright that you may keep your day job.</p>
<p><strong>Can a South African join?</strong> Yes, and the evidence is unusually good. Their FAQ answers it directly &mdash; &ldquo;Yes. We hire talent from around the world&rdquo; &mdash; and then names the places it cannot hire from: Afghanistan, Belarus, China, Cuba, DR Congo, Hong Kong, Iran, Iraq, Libya, Macao, Myanmar, North Korea, Russia, Somalia, South Sudan, Sudan, Syria, Venezuela, Ukraine and Yemen. South Africa is not on that list. An exclusion list that leaves South Africa out is stronger evidence than any &ldquo;remote, global&rdquo; tag.</p>
<p><strong>What it pays:</strong> not published. Micro1 advertises &ldquo;competitive compensation for expert knowledge&rdquo; and states no rate anywhere on its expert pages, so we do not quote one. What their FAQ does set out is the structure: hourly on time you track and the project team approves; pay-per-task, where an approved task pays your hourly rate multiplied by a &ldquo;Project Payout Multiple&rdquo; no matter how long it actually took; or a flat fee per approved task. Which one applies is written into your contract. Agree the rate before you sign it.</p>
<p><strong>How the money reaches you:</strong> USD, twice a month, through Deel. Their FAQ: &ldquo;Payments are processed in USD on a bi-monthly basis (twice per month). As part of the onboarding process, you will receive a contract from us via Deel, our payroll platform.&rdquo; KYC runs through Deel and nothing is paid until it clears. You supply your own laptop.</p>
<p><a href="/companies/micro1/">Full micro1 breakdown &rarr;</a></p>

<h2>AfterQuery &mdash; open worldwide, but it does not name us</h2>
<p>A San Francisco applied research lab that pays professionals to turn their working knowledge into AI training data. The expert marketplace is a separate site from the corporate one &mdash; the work is at experts.afterquery.com, not afterquery.com.</p>
<p><strong>Can a South African join?</strong> Step one of their own sign-up says &ldquo;We welcome experts worldwide (availability of projects may vary by country)&rdquo;, under the headline &ldquo;Work From Anywhere in the World&rdquo;. AfterQuery does not name South Africa anywhere, and we have found no South African testimonial. Treat it as a platform that is open worldwide rather than one recruiting here. Their own caveat is the honest part and worth reading twice: being welcome to join is not the same as projects being available in your country.</p>
<p><strong>What it pays:</strong> published per role, which is rarer than it should be. Rates on their expert site on 22 August 2026: Medical MD Expert $120&ndash;$200/hr; Finance Expert (Undergraduate / Early Career) $50/hr; Content Writer and AI Evaluation Specialist $35&ndash;$50/hr; General Expert / Data Annotator $25&ndash;$60/hr; and a global content evaluation role at $15. The spread is wide because it tracks the expertise, not the hours &mdash; read the individual role.</p>
<p><strong>How the money reaches you:</strong> per task or per project. Their FAQ promises &ldquo;fast, reliable payouts with multiple payment options available&rdquo; but names no rail anywhere on the site. Confirm how money would reach a South African account before you take work on.</p>
<p><strong>Getting in:</strong> create an account, then an interview or an asynchronous video, then a short skills assessment. Credential checks are real, but they also say plainly: &ldquo;No prior AI experience required.&rdquo; The bar is your existing profession, not AI. One current role is openly titled Undergraduate / Early Career, which is unusual on these platforms.</p>
<p><a href="/companies/afterquery/">Full AfterQuery breakdown &rarr;</a></p>

<h2>Mercor &mdash; eligible by absence, and not an entry-level platform</h2>
<p>A San Francisco marketplace that matches professionals to AI training and evaluation projects for AI labs. You apply once and are matched to projects rather than hired into a job.</p>
<p><strong>Can a South African join?</strong> Mercor does not name South Africa, and we will not pretend otherwise. What it says is &ldquo;work on your schedule from anywhere you choose&rdquo;. What its own listings show is better evidence than the slogan: of 408 live roles we read on 22 August 2026, 263 carried no country restriction at all and are therefore open to a South African. Of the 145 that were restricted, 97 were United States only, and exactly one named South Africa among about 180 eligible countries. So you are eligible for most of the board by the absence of a restriction, not because Mercor invites South Africans. Check the eligible countries on the individual listing before you spend time on it.</p>
<p><strong>What it pays:</strong> Mercor advertises an &ldquo;average contracted rate $109/hr&rdquo;. The live board is lower than that headline. Across the 392 hourly roles we read, the midpoint of the advertised range had a median of $80/hr; across the 254 hourly roles with no country restriction &mdash; the ones a South African can actually take &mdash; a median of $72/hr, ranging $14 to $250. US-restricted roles pay better, at a median of $84. Their $109 figure may reflect rates actually agreed rather than advertised; we quote what the listings say.</p>
<p><strong>How the money reaches you:</strong> weekly. Their experts page says &ldquo;Get paid weekly for contributing your expertise&rdquo;. The rail itself is not published &mdash; no Deel, Wise, PayPal or wire is named on any page we could reach, and their terms and FAQ pages return 404. Ask how you will be paid into South Africa before you accept a contract.</p>
<p><strong>Be realistic about the bar.</strong> The board runs to biostatisticians, pharmacologists, clinical regulatory specialists, lawyers and senior engineers. This is not a first-remote-job platform. You are assessed by their AI rather than interviewed &mdash; only 3 of the 408 roles we read had a scheduled interview attached &mdash; and 291 of them hid the client&rsquo;s name.</p>
<p><a href="/companies/mercor/">Full Mercor breakdown &rarr;</a></p>

<h2>Prolific &mdash; the one that says no</h2>
<p>Prolific is recommended in almost every list like this one. It should not be, not for a South African signing up today, and knowing that before you spend an evening on it is the single most useful thing on this page.</p>
<p>South Africa is not on Prolific&rsquo;s supported-country list. Their eligibility page names 48 countries and South Africa is not among them: &ldquo;Prolific is open to participants from most Organisation for Economic Co-operation and Development (OECD) countries&rdquo; &mdash; and South Africa is not an OECD member. Their waitlist page is blunter still: &ldquo;You may also be added to the waitlist if you don&rsquo;t meet Prolific&rsquo;s prescreening criteria, or if you reside in a country not supported by Prolific, such as a non OECD country.&rdquo;</p>
<p>Everyone now joins through that waitlist, and Prolific states it &ldquo;isn&rsquo;t a queue, so your position doesn&rsquo;t change over time&rdquo;. South Africans who joined years ago are still working and being paid &mdash; the restriction tightened later &mdash; but someone signing up from South Africa today should expect to wait rather than to start. Eligibility is judged on where you live, not your passport.</p>
<p><a href="/companies/prolific/">Full Prolific breakdown &rarr;</a></p>

<h2>Platforms we could not verify</h2>
<p>Plenty of other names get recommended for AI training work &mdash; Braintrust, Turing, Ethos, Vetto, RemoExperts, Clickworker and Toloka among them. They are absent from this list for one reason: we could not find a published statement from any of them about whether a South African may join. That is not an accusation. It means we looked, found nothing quotable, and will not tell you a platform accepts you on the strength of a &ldquo;global remote&rdquo; tag.</p>
<p>If you try one of them anyway, the sequence that saves the most time is: find their eligible-countries page before you build a profile, and stop if there is not one.</p>

<h2>What to watch out for</h2>
<ul>
<li><strong>&ldquo;Remote&rdquo; does not mean South Africa.</strong> Many global boards advertise &ldquo;remote&rdquo; roles that are US-only or EU-only. Always check the eligible-countries section before applying.</li>
<li><strong>&ldquo;Worldwide&rdquo; is not the same as available.</strong> AfterQuery says it best in its own caveat: projects may or may not exist in your country even when the door is open.</li>
<li><strong>Unpublished pay is normal, invented pay is not.</strong> Two of these four publish no rate at all. That is ordinary for project-based work &mdash; but never accept a rate you have not seen in writing, and never pay a fee to apply or to &ldquo;unlock&rdquo; a listing. Legitimate platforms do not charge applicants.</li>
<li><strong>Ask how you get paid before you start.</strong> Only micro1 names an actual payment rail. On the others, establish how money reaches a South African account before you do the work, not after.</li>
<li><strong>This list changes.</strong> Platform availability for South Africans shifts. Every figure above was checked on the date given, and we update this post when a platform changes policy.</li>
</ul>
""",
    },
    {
        "slug": "remote-jobs-south-africans-can-get-2026",
        # "general" links from every job page, not just one platform_category
        # - see the topic field on the post above and build_job_page().
        "topic": "general",
        # Target keyword, recorded so a guide's intent survives the
        # session that wrote it. Guides 3 and 4 take theirs from
        # plan.md; 1 and 2 predate the keyword study and were matched
        # to it afterwards. Internal only - never rendered.
        "keyword": "remote jobs south africa",
        "section": "Getting started",
        # No "updated" key: these four have been edited since
        # publication, but nobody recorded WHEN they were last checked
        # against their sources. Stamping today would be the
        # verified_at bug again - a script run reported as a
        # verification. Absent means build_guide_page emits no
        # dateModified at all, which is honest. A post earns one the first
        # time it is genuinely re-checked against its sources.
        "faqs": [],
        "title": "What Remote Work Can South Africans Actually Get in 2026",
        "date": "2026-08-25",
        "excerpt": "The real breakdown of remote work open to South Africans right now, by category and by who is hiring — counted off our own board, with the gaps stated rather than glossed.",
        "body": """
<h2>The honest picture</h2>
<p>South Africans are not short of remote job boards. We are short of boards that only show work South Africans can actually get. Most aggregators dump thousands of listings that quietly exclude us at the application stage.</p>
<p>This breakdown is counted off the {{total_published}} listings live on this site as of {{build_date_long}}. Every one of them is remote, and every one carries evidence that a South African may apply &mdash; either the employer&rsquo;s own words or the eligible-location field on their job board. Nothing is published here on a guess.</p>
<p>One number up front, because it shapes everything below: <strong>{{with_pay_count}} of those {{total_published}} listings state what they pay.</strong> The other {{without_pay_count}} do not. That is the honest state of this market, and any site that quotes you a confident salary range for remote work from South Africa is filling in the blanks.</p>

<h2>Where the work actually is</h2>
<p>Counted by category as of {{build_date_long}}:</p>
<ul>
<li><strong>Admin &amp; virtual assistance &mdash; {{cat_admin_virtual_assistance}} roles.</strong> The largest cluster by a distance. Executive assistants, operations and back-office support for founders and small businesses abroad. This is where most first remote jobs are.</li>
<li><strong>Sales &amp; business development &mdash; {{cat_sales_business_development}} roles.</strong> SDR, appointment-setting and closing roles for foreign companies, usually base plus commission on US or UK hours.</li>
<li><strong>Marketing &amp; content &mdash; {{cat_marketing_content}} roles.</strong> Paid ads, SEO, content and social for UK and US clients.</li>
<li><strong>Finance &amp; accounting &mdash; {{cat_finance_accounting}} roles.</strong> Bookkeepers, accountants and analysts for foreign small and mid-sized businesses.</li>
<li><strong>Software &amp; IT &mdash; {{cat_software_it}} roles.</strong> Developers, QA and data engineers hired remotely, often on UK or US hours.</li>
<li><strong>Design &amp; creative &mdash; {{cat_design_creative}} roles.</strong> Design, video editing and artwork for international brands.</li>
<li><strong>Customer support &mdash; {{cat_customer_support}} roles.</strong> Support and client-success work, remote from South Africa.</li>
<li><strong>AI &amp; data training &mdash; {{cat_ai_data_training}} roles.</strong> Small as a job count, because this work is not really advertised as jobs &mdash; you join a platform and are matched to projects. See <a href="/guides/ai-training-platforms-that-accept-south-africans/">the AI training platform guide</a> for the four we have verified.</li>
</ul>

<h2>Who is actually hiring South Africans</h2>
<p>The board&rsquo;s largest sources as of {{build_date_long}}:</p>
<ul>
<li><strong>Somewhere &mdash; {{company_jobs_somewhere}} roles.</strong> A US recruiting agency (formerly Shepherd) that places South Africans, Latin Americans and Filipinos into full-time remote roles at US companies. They run the search; the US company hires you. Free for candidates.</li>
<li><strong>Assist World &mdash; {{company_jobs_assist_world}} roles.</strong> A US virtual-assistant agency placing contractors onto single American client accounts across accounting, legal, healthcare, real estate and e-commerce.</li>
<li><strong>VirtuHire &mdash; {{company_jobs_virtuhire}} roles.</strong> Places South African talent with UK and US clients across most of the categories above.</li>
<li><strong>Hire Hangar &mdash; {{company_jobs_hire_hangar}} roles.</strong> Sales, marketing and operations roles for foreign companies.</li>
<li><strong>Cherry Assistant &mdash; {{company_jobs_cherry_assistant}} roles.</strong> Smaller, but the only source on this board where every single listing states its pay.</li>
</ul>
<p class="job-fineprint">This list is a snapshot, not a live ranking &mdash; it names the five companies that were the largest sources on 2026-08-24. The role counts above update every build; check <a href="/companies/">the companies directory</a> if you want to see who currently has the most listings.</p>

<h2>What the pay looks like</h2>
<p>Only the {{with_pay_count}} listings that state a figure are counted here. Of those, {{usd_mo_count}} quote a monthly figure in US dollars:</p>
<ul>
<li>The middle of the market is <strong>${{usd_mo_median}} a month</strong>.</li>
<li>The lower end sits around <strong>${{usd_mo_p10}}</strong>, the upper end around <strong>${{usd_mo_p90}}</strong>. The highest on the board is ${{usd_mo_max}}.</li>
<li>A further {{zar_mo_count}} listings quote rand directly, from <strong>R{{zar_mo_min}} to R{{zar_mo_max}} a month</strong>, with a midpoint of R{{zar_mo_median}}.</li>
</ul>
<p>We are not converting the dollar figures to rand here. The exchange rate moves, a converted number goes stale the day it is written, and you can do the sum against today&rsquo;s rate better than a static page can. What matters more is that dollar-denominated pay is the point: it is why remote work for a foreign company is worth more than the same job locally.</p>
<p>And the caveat that belongs next to every one of these numbers: the {{without_pay_count}} listings with no stated figure outnumber the {{with_pay_count}} that publish one. Ask early, and ask before you invest hours in an assessment.</p>

<h2>What to do next</h2>
<ol>
<li>Pick one category and one or two companies from the lists above &mdash; do not spray applications everywhere.</li>
<li>Read the listing in full before applying, and check the eligibility line on the page. Every listing here shows where its eligibility evidence came from.</li>
<li>For platform work rather than jobs, apply through the platform&rsquo;s own signup, never through a middleman.</li>
<li>Check the posting date. Some sources keep roles listed for a long time; anything we hold that is over six months old is marked as such on the listing.</li>
<li>Never pay anyone to apply for a job. Everything on this site is free to apply to.</li>
</ol>
""",
    },
    {
        "slug": "how-to-spot-a-remote-work-scam-south-africa",
        # "general" reaches every job page (see build_job_page). A scam
        # checklist is relevant to every listing on the board, not one
        # platform kind, so it belongs here rather than under a category.
        "topic": "general",
        # Target keyword, recorded so a guide's intent survives the
        # session that wrote it. Guides 3 and 4 take theirs from
        # plan.md; 1 and 2 predate the keyword study and were matched
        # to it afterwards. Internal only - never rendered.
        "keyword": "legitimate work from home jobs south africa",
        "section": "Trust and choosing",
        # No "updated" key: these four have been edited since
        # publication, but nobody recorded WHEN they were last checked
        # against their sources. Stamping today would be the
        # verified_at bug again - a script run reported as a
        # verification. Absent means build_guide_page emits no
        # dateModified at all, which is honest. A post earns one the first
        # time it is genuinely re-checked against its sources.
        "faqs": [],
        "title": "How to Tell a Remote-Work Scam From a Real Listing",
        "date": "2026-08-30",
        "excerpt": "A five-minute checklist for any remote listing aimed at South Africans: the red flags that almost always mean scam, the green flags that almost always mean real, and the difference between a joining fee and a normal cut of what you earn.",
        "body": """
<p>Most &ldquo;work from home&rdquo; listings aimed at South Africans are not jobs. They are recruitment fees, deposit schemes, or funnels into someone else&rsquo;s downline. The cruel part is that real remote work also exists &mdash; paid in dollars or pounds into a South African account every day &mdash; so the advice &ldquo;just avoid everything&rdquo; costs honest people honest income.</p>
<p>This guide gives you a checklist you can apply to any listing in about five minutes: the red flags that almost always mean scam, the green flags that almost always mean real, and what to do when you cannot tell.</p>

<h2>The five red flags</h2>
<p><strong>1. You pay to get the job.</strong> Any &ldquo;registration fee&rdquo;, &ldquo;training kit&rdquo;, &ldquo;laptop deposit&rdquo; or &ldquo;clearance certificate&rdquo; you must buy before starting is the scam. Real employers deduct lawful costs from pay you have already earned; they do not invoice you before day one.</p>
<p>Be careful with the distinction, though, because it is where honest platforms get mistaken for scams and scams get mistaken for platforms. A fee to <em>start</em> is the red flag. A cut of money you have already earned is ordinary. Upwork, listed in this directory, is free to join but sells &ldquo;Connects&rdquo; credits that you spend bidding for work &mdash; that is a real cost with no guaranteed return, and worth understanding before you spend. No platform in this directory charges a joining fee, and this site never charges you anything.</p>
<p><strong>2. The pay is absurd for the work.</strong> &ldquo;R8,500 per week for data entry, no experience&rdquo; is bait. Compare it against what real listings state: across the {{total_published}} roles on this board right now, {{with_pay_count}} state an actual figure and {{without_pay_count}} do not &mdash; and the ones that do cluster in ranges you can sanity-check. A number wildly above every comparable role is not an offer; it is a hook.</p>
<p><strong>3. They contacted you, and urgency does the selling.</strong> A WhatsApp forward with &ldquo;only 3 spots left, interview tomorrow&rdquo; is marketing, not hiring. Real remote hiring has a paper trail: a company domain that is not a day old, a named interviewer, a process that survives you asking questions.</p>
<p><strong>4. The company cannot be found outside the ad.</strong> Search the company name plus &ldquo;reviews&rdquo;. Look for a real website with named people. Check the domain age. Scam operations reuse the same script with new names; someone has usually posted the identical message before you.</p>
<p><strong>5. Payment goes through a person.</strong> Salary arriving from someone&rsquo;s personal bank account, or &ldquo;we pay via gift cards or crypto only&rdquo;, ends the conversation. Employers pay from business accounts through traceable rails.</p>

<h2>The four green flags</h2>
<p><strong>1. The posting names where you may live, specifically.</strong> Real remote employers say who can apply: &ldquo;remote &mdash; South Africa&rdquo;, &ldquo;open to applicants in EMEA&rdquo;, or an eligible-countries field naming your country. Vague global ads attract thousands of unqualified applications; specific ones signal a real hiring process. Every listing on this site carries its eligibility evidence for exactly this reason.</p>
<p><strong>2. The process has steps and takes time.</strong> Application, screening, interview, offer. Nobody legitimate hires you inside one WhatsApp conversation, and nobody legitimate needs you to start before you have read a contract.</p>
<p><strong>3. The money maths is boring.</strong> Real postings state pay in normal ranges and periods &mdash; &ldquo;$1,200&ndash;$1,800 per month&rdquo;, &ldquo;R180 per hour&rdquo; &mdash; or honestly say &ldquo;competitive salary&rdquo;. Boring is good. Exciting is bait.</p>
<p><strong>4. There is a real product behind the role.</strong> You can name what the company sells and who buys it. Your work will have a manager, a team, outputs somebody pays for. If you cannot explain what the business does, pause.</p>

<h2>The two-minute verification routine</h2>
<ul>
<li>Search the company name with &ldquo;reviews&rdquo;, then again with &ldquo;scam&rdquo;.</li>
<li>Open their site. Named humans? Real address? A jobs page consistent with the ad?</li>
<li>Check the email domain matches the company &mdash; hr@companyname.com, not companyname.careers.hiring2026@gmail.com.</li>
<li>Search the exact ad text in quotation marks. Copy-paste farms repeat themselves.</li>
<li>Ask one direct question, such as which time zone you would work. A real recruiter answers; a scammer deflects or flatters.</li>
</ul>

<h2>Where South African jobseekers actually get caught</h2>
<p>Not usually by fake ads &mdash; by fake <em>platforms</em>. The shape is a site that looks like a job board, &ldquo;verifies&rdquo; you for a fee, then vanishes. The defence is to use platforms with a public track record, and never to pay at the door.</p>
<p>Every platform reviewed on this site was checked against its own published material before being listed, including the negative findings. Prolific, for example, is listed here explicitly as <strong>not</strong> open to South African residents, in their own words. A directory that only ever says yes is selling you something.</p>

<h2>If you were scammed</h2>
<p>Report it to SAPS, which opens a case number. Tell your bank immediately if money moved &mdash; reversals are sometimes possible within hours, not days. Report the ad to the platform where it ran. Then warn people in the groups where you found it: the same operation often relists under a new name within weeks.</p>

<h2>What this site does differently</h2>
<p>Every listing here carries a verbatim eligibility quote or structured location evidence, an honest &ldquo;not published&rdquo; where no figure exists, and an age flag when a posting is old. Apply links are re-checked on a rolling basis and dead ones are retired, though on any given day the newest listings may not have been re-checked yet.</p>
<p>{{total_published}} roles are live as of {{build_date_long}}. We are a directory, not a recruiter, and we never charge you anything.</p>
""",
    },
    {
        "slug": "online-jobs-for-students-south-africa",
        # Spans five platform_category values (tutoring, testing, microtask,
        # transcription, agencies), not one - "general" is the honest choice
        # here rather than picking a single category and missing the rest.
        "topic": "general",
        # Target keyword, recorded so a guide's intent survives the
        # session that wrote it. Guides 3 and 4 take theirs from
        # plan.md; 1 and 2 predate the keyword study and were matched
        # to it afterwards. Internal only - never rendered.
        "keyword": "online jobs for students south africa",
        "section": "Getting started",
        # No "updated" key: these four have been edited since
        # publication, but nobody recorded WHEN they were last checked
        # against their sources. Stamping today would be the
        # verified_at bug again - a script run reported as a
        # verification. Absent means build_guide_page emits no
        # dateModified at all, which is honest. A post earns one the first
        # time it is genuinely re-checked against its sources.
        "faqs": [],
        "title": "The Online Jobs South African Students Can Actually Get",
        "date": "2026-09-01",
        "excerpt": "Ten platforms rated easy to get into, checked against what each says about South Africa, pay and how the money actually reaches you — tutoring, testing and task work built to fit around a timetable, not a 40-hour week.",
        "body": """
<h2>Most &ldquo;online jobs for students&rdquo; lists are just aggregator spam</h2>
<p>Search &ldquo;online jobs for students south africa&rdquo; and you get thousands of live job-board listings that assume you can work forty hours a week, plus recycled listicles that name platforms nobody checked against South Africa specifically. Neither is much use when you have lectures, exams and a submission deadline.</p>
<p>Everything below is different: a platform is on this list only if it explicitly accepts South Africans in its own published words, and this site already rates it &ldquo;easy&rdquo; to get into &mdash; no portfolio, no employer interview, and in most cases no prior experience. That is ten platforms, not fifty, and every one links through to the full breakdown with the evidence behind it.</p>

<h2>Tutoring &mdash; set your own hours around your timetable</h2>
<p><strong>Cambly.</strong> The fastest approval of any tutoring platform researched here: no live interview, no demo lesson, no teaching certificate &mdash; native or near-native English is the bar. Pay is $0.17/min (about $10.20/hour), or $0.20/min on Cambly Kids, with weekly direct deposit. Their own featured-tutor page currently lists a South Africa&ndash;based tutor. <a href="/companies/cambly/">Full Cambly breakdown &rarr;</a></p>
<p><strong>Preply.</strong> You set your own rate and schedule across languages and academic subjects; most subjects need no degree or certificate. English tutors typically charge $15&ndash;25/hour on Preply&rsquo;s own figures, paid via PayPal, Payoneer, Skrill or Wise. Our evidence is a real, currently-listed South African tutor&rsquo;s own profile. <a href="/companies/preply/">Full Preply breakdown &rarr;</a></p>
<p><strong>italki.</strong> Splits into credentialed &ldquo;Professional Teachers&rdquo; and &ldquo;Community Tutors&rdquo; &mdash; the community track needs no credential at all, just native/C2 fluency and an intro video. Two currently-active South Africa&ndash;based tutors are on the platform now, both setting their own USD lesson prices. Paid via Payoneer, PayPal, Alipay or Skrill, $30 minimum withdrawal. <a href="/companies/italki/">Full italki breakdown &rarr;</a></p>
<p><strong>Superprof.</strong> Any subject, you set your own rate, and Superprof takes no commission at all &mdash; South Africa&rsquo;s average tutor rate on their own published figures is R140/hour. Read the payment line before you sign up, though: Superprof states outright that <em>&ldquo;it is not possible to receive payment via the Superprof platform in South Africa&rdquo;</em> &mdash; your student pays you directly, by whatever you agree between you, with no escrow and nobody chasing a non-payment on your behalf. Agree terms before the first lesson. <a href="/companies/superprof/">Full Superprof breakdown &rarr;</a></p>

<h2>Task and testing work &mdash; no interview, paid per task</h2>
<p><strong>Testbirds.</strong> Crowdtesting for bugs and usability issues, on your own devices, on your own schedule. Their own FAQ: bug bounties typically run &euro;1&ndash;5 depending on severity, and &ldquo;if you work at a normal speed you are usually going to earn 10 Euros or more per hour.&rdquo; Usability tests pay a fixed fee instead. Paid via PayPal for South Africa, &euro;6 minimum payout. Testbirds&rsquo; own tester count names South Africa directly: nearly 13,000 registered testers. <a href="/companies/testbirds/">Full Testbirds breakdown &rarr;</a></p>
<p><strong>UserTesting.</strong> Recorded usability tests &mdash; you narrate your screen and thoughts while using a website or app. No fixed schedule; you take tests as they become available for your profile, and the reward is shown before you accept it. Their participant-facing help page is deliberately vague about which countries qualify, but their separate client-facing &ldquo;Supported Countries&rdquo; list names South Africa directly. PayPal only, paid roughly 14 days after a test is uploaded. <a href="/companies/usertesting/">Full UserTesting breakdown &rarr;</a></p>
<p><strong>Appen (CrowdGen).</strong> Short paid microtasks &mdash; data labelling, audio recording, image and search-quality work &mdash; taken from a queue rather than assigned. Pay is per posting rather than platform-wide: a current listing states $8.50/hour for South Africa, while a separate one we found earlier ran closer to $5/hour. Paid via PayPal, Payoneer, Airtm or a direct bank transfer, in their own words. <a href="/companies/appen/">Full Appen breakdown &rarr;</a></p>
<p><strong>TranscribeMe.</strong> Transcribing audio and video from a queue you pick up yourself. No prior transcription experience required, but you do need to pass an entrance exam first. Starting rate is $15&ndash;22 per audio hour, rising to $60&ndash;70+ on specialised teams once you qualify. Paid via PayPal. <a href="/companies/transcribeme/">Full TranscribeMe breakdown &rarr;</a></p>

<h2>If you want fixed hours instead of picking up tasks</h2>
<p>Everything above is task-based: you work when you choose, and nobody is waiting on a shift. If you&rsquo;d rather have a set part-time schedule and a steadier flow of work, <strong>Cherry Assistant</strong> is the one platform on this board rated &ldquo;easy&rdquo; that works more like a normal part-time job &mdash; ZAR-denominated roles, no fee to apply, current listings spanning roughly R7,500 up to R38,000 a month across different roles and seniority (their own pay notes are explicit that this is a spread, not one company-wide figure). That is a real commitment against a timetable, not something to pick up between lectures. <a href="/companies/cherry-assistant/">Full Cherry Assistant breakdown &rarr;</a></p>

<h2>Before you sign up to any of them</h2>
<ul>
<li><strong>None of the ten above charge a fee to join.</strong> If a platform asks you to pay before you can start earning, it is not one of these ten, and it is very likely the pattern in <a href="/guides/how-to-spot-a-remote-work-scam-south-africa/">our scam checklist</a>.</li>
<li><strong>Read the payment line before you start working, not after.</strong> Several of these pay PayPal only. One &mdash; Superprof &mdash; does not process any payment for South Africa at all; you are trusting the student directly.</li>
<li><strong>&ldquo;Easy&rdquo; means no portfolio or employer interview, not zero effort.</strong> TranscribeMe still has an entrance exam. Tutoring platforms still expect you to actually teach a lesson worth paying for.</li>
<li><strong>Task-based pay is real but irregular.</strong> None of these publish a monthly salary because there isn&rsquo;t one &mdash; you are paid per task, per lesson or per test, and how much you earn depends on how much time you put in and how many tasks are available that week.</li>
</ul>

<h2>Looking for something more like a regular job?</h2>
<p>These ten are the platforms built for fitting work around a timetable. If you want a proper remote job instead &mdash; fixed hours, one employer, a monthly salary &mdash; <a href="/guides/remote-jobs-south-africans-can-get-2026/">see what remote work South Africans can actually get</a>, or browse <a href="/categories/">every open role by category</a> directly.</p>
""",
    },
    # -- WAVE 1: money -------------------------------------------------
    # Five posts, drafted 2026-09-06 after a live SERP check on each target
    # keyword. Two of the five changed as a result of that check, and the
    # reasons are recorded on the posts themselves - a keyword picked off a
    # volume table alone is how you end up writing a page for a search that
    # wanted something else entirely.
    #
    # No "updated" key on a post published today: datePublished already says
    # 2026-09-06 and a dateModified repeating it carries no information. One
    # gets added the first time a post is genuinely re-checked against its
    # sources, which is also the only thing that entitles it to say so.
    {
        "slug": "how-to-get-paid-in-dollars-south-africa",
        "topic": "general",
        # Retargeted after the SERP check. The obvious phrasing - "how to get
        # paid from a foreign company in south africa" - returns BDO,
        # taxconsulting, Webber Wentzel and SARS: it is a query COMPANIES ask
        # about employing South Africans, not one workers ask about being
        # paid. This phrasing returns job boards, a fintech blog and two
        # affiliate listicles, which is the intent we actually serve.
        "keyword": "how to get paid in dollars in south africa",
        "section": "Money",
        "title": "How Money From a Foreign Employer Actually Reaches a South African Account",
        "date": "2026-09-06",
        "excerpt": "Which rails the platforms themselves name, the FNB profile every PayPal withdrawal in South Africa runs through, and the platforms that will not tell you how they pay at all.",
        "faqs": [
            ("Do I need an FNB account to use PayPal in South Africa?",
             "No, but you do need a free FNB Online Banking profile. PayPal's own South African help centre says you will need one, and FNB's page says the service pays out to your FNB account or any linked South African bank account. You can bank with Capitec or Nedbank and still withdraw."),
            ("Which payment method do most platforms use?",
             "Across the {{platforms_with_payment_methods}} researched platforms that publish how they pay, PayPal and Payoneer are named most often, on {{platforms_paypal}} and {{platforms_payoneer}} platforms respectively. Wise appears on {{platforms_wise}} and direct bank transfer on {{platforms_bank_transfer}}."),
            ("Can a platform refuse to tell me how it will pay me?",
             "Several do. Their own pages advertise fast or weekly payouts without naming a single method. That is not automatically a warning sign, but it does mean the question belongs in your first conversation rather than after you have done the work."),
            ("Do I pay South African tax on money from a foreign company?",
             "SARS taxes residents on worldwide income, so foreign earnings are declarable. The R1.25 million foreign employment exemption is widely misread: it applies to services rendered outside South Africa, not to work you do from home here. We are not tax advisers, so read SARS directly or speak to one."),
        ],
        "body": """
<h2>Everyone names the platforms. Nobody explains the plumbing.</h2>
<p>Search for how to get paid in dollars from South Africa and you will find lists of platforms, a few affiliate pages promising $1,500 a month for data entry, and a lot of job-board feeds. What almost none of them tell you is the part that decides whether the money arrives: which method the platform pays through, whether that method works properly from here, and how long it sits in transit.</p>
<p>This page is built from the {{platforms_with_payment_methods}} platforms, out of {{platforms_researched}} we have researched, that publish something about how they pay. Where a platform states its method we quote it. Where it does not, we say so instead of guessing.</p>

<h2>What the platforms actually name</h2>
<ul>
<li><strong>PayPal &mdash; {{platforms_paypal}} platforms.</strong> The most commonly named method, and the one with the biggest South African catch. See the next section.</li>
<li><strong>Payoneer &mdash; {{platforms_payoneer}} platforms.</strong> Equally common, and generally the smoother of the two from here.</li>
<li><strong>Wise &mdash; {{platforms_wise}} platforms.</strong> Usually offered alongside another option rather than on its own.</li>
<li><strong>Direct bank transfer or EFT &mdash; {{platforms_bank_transfer}} platforms.</strong> Including the ones that pay into a South African account in rand.</li>
<li><strong>Deel &mdash; {{platforms_deel}} platforms.</strong> Worth separating from the others, because Deel is not a payment method. It is a contracting and payroll layer: the platform hires you through Deel, Deel handles the contract and the compliance, and money reaches you through whichever method you set up inside it. Micro1 puts it plainly in their own FAQ &mdash; &ldquo;you will receive a contract from us via Deel, our payroll platform&rdquo; &mdash; and adds that nothing is paid until their identity check clears.</li>
</ul>
<p class="job-fineprint">Those counts move as we research more platforms. They are computed from the database on every build rather than typed, so what you are reading is the current state and not a snapshot from whenever this page was written.</p>

<h2>The PayPal catch, which is specific to South Africa</h2>
<p>PayPal is the single most-named method on this board, and it does not work here the way it works in the countries most of these platforms are based in. You cannot simply press withdraw and have the money land in your bank account.</p>
<p>Every PayPal withdrawal in South Africa runs through First National Bank. PayPal&rsquo;s own South African help centre is direct about it: <strong>&ldquo;You will need an FNB Online Banking profile.&rdquo;</strong> The withdrawal happens inside FNB&rsquo;s site rather than PayPal&rsquo;s &mdash; log in at fnb.co.za, click Forex, then PayPal Services, then Withdraw from PayPal.</p>
<p>The good news is that you do not have to move your banking. FNB&rsquo;s own page says the service <em>&ldquo;allows you to withdraw funds paid into your PayPal account to your FNB or any linked South African bank account&rdquo;</em>, and that you can create a free FNB Online Banking profile for the purpose without holding an FNB account. Capitec, Nedbank, Absa and Standard Bank customers all use this route.</p>
<p>Two things to plan around. FNB quotes a fee of <em>&ldquo;a maximum of 1.51%&rdquo;</em>, tapering with transaction size. And the two sources disagree on timing: FNB says a withdrawal <em>&ldquo;reflects instantly in an FNB bank account and takes up to 3 business days to reflect in a non-FNB bank account&rdquo;</em>, while PayPal&rsquo;s article for the same process says funds arrive <em>&ldquo;within 3 to 5 business days&rdquo;</em>. Budget for the longer of the two.</p>
<p>This matters more than it looks, because several platforms pay through PayPal and nothing else. UserTesting answers the question on their own site as bluntly as it can be answered: &ldquo;Is PayPal the only way to get paid? Yes.&rdquo; Prolific is PayPal-only too, and its own record on this site carries the warning in plain sight, that PayPal works differently in South Africa from most of the countries Prolific serves. TranscribeMe collects your PayPal details at registration. Testbirds uses SEPA transfer for EU residents and PayPal for everyone else, South Africa included.</p>
<p>If you are signing up to any of those four, sort the FNB profile out first. Doing it after you have earned money is how a small balance sits untouched for a month.</p>

<h2>The platforms that will not say</h2>
<p>This is the part the listicles leave out. A number of well-known platforms advertise how <em>fast</em> they pay while never naming <em>how</em>.</p>
<ul>
<li><strong>Mercor</strong> advertises weekly pay and &ldquo;daily payouts $4M+&rdquo; across the platform, but no method is published anywhere we could reach, and their terms and FAQ pages return 404.</li>
<li><strong>AfterQuery</strong>&rsquo;s FAQ offers &ldquo;fast, reliable payouts with multiple payment options available&rdquo; without naming one of them.</li>
<li><strong>Arc.dev</strong> confirms only the shape: freelancers are paid for time worked, a tax form is required before payout, and Arc is <em>&ldquo;not responsible for any additional fees or charges&rdquo;</em> your bank adds. Arc&rsquo;s blog does compare freelance payment methods in general, which is market commentary and not a statement of what Arc itself uses.</li>
<li><strong>Assist World</strong> employs you directly &mdash; <em>&ldquo;The candidate will be employed by Assist World and contracted to the client&rdquo;</em> &mdash; but names no method and no currency in any of the postings we hold.</li>
<li><strong>Toptal</strong> pays in USD by a process it calls fully automated, without saying what that process is.</li>
</ul>
<p>None of that makes them scams, and two of them are among the better-known names in this market. It does mean one question belongs in your first real conversation with any of them, before you invest hours in an assessment: how, in what currency, and on what schedule would I be paid into South Africa? A company that cannot answer that quickly is telling you something.</p>

<h2>The one that pays nothing at all</h2>
<p>Superprof deserves its own line, because the answer is not a payment method and most write-ups get it wrong. Their own South African page says it outright: <em>&ldquo;It is not possible to receive payment via the Superprof platform in South Africa.&rdquo;</em> The student pays you directly, by cash, EFT or whatever the two of you agree, and Superprof states it <em>&ldquo;is not involved in the payment process between tutors and students&rdquo;</em>.</p>
<p>The upside is real: no commission, so <em>&ldquo;you will receive 100% of the lesson fee the student pays&rdquo;</em>. The downside is equally real and much less advertised. Nothing holds the money in escrow, and Superprof will not chase a student who does not pay. Agree terms before the first lesson, not after.</p>

<h2>Getting paid in rand is not a downgrade</h2>
<p>Some platforms convert and pay a South African account directly. Globaltize takes USD from the client and pays the South African hire in rand into a local bank account. Way With Words is unusually specific: <em>&ldquo;Our transcribers are paid monthly directly into their South African Bank Account, irrespective of who their account is with.&rdquo;</em> Cherry Assistant quotes rand on the listing itself.</p>
<p>That route skips the FNB step, the conversion spread and the wait. Whether it leaves you better off depends on the rate, which is a separate argument &mdash; we make it in <a href="/guides/rands-or-dollars-remote-work-south-africa/">rands or dollars</a>.</p>

<h2>What about SARS?</h2>
<p>Short version, and we are not tax advisers: South Africa taxes residents on worldwide income, so money from a foreign company is declarable regardless of which method carried it or which currency it arrived in. SARS states the principle plainly &mdash; <em>&ldquo;residents are, subject to certain exclusions, taxed on their worldwide income, irrespective of where their income was earned&rdquo;</em>.</p>
<p>The R1.25 million foreign employment exemption you will see quoted everywhere is very widely misread, and it probably does not apply to you. We set out what SARS actually publishes, and why, in <a href="/guides/tax-on-foreign-income-south-africa/">the tax guide</a>. Read that before you assume either way.</p>

<h2>Before you accept anything</h2>
<ol>
<li>Ask which method, in which currency, on what schedule. Get it in writing.</li>
<li>If the answer is PayPal, set up your free FNB Online Banking profile before your first payday.</li>
<li>Check the minimum payout. Prolific will not release below a combined balance of about six pounds or dollars, italki sets $30, and Testbirds sets a EUR 6 balance. A small first month can sit locked behind a threshold.</li>
<li>Check when the clock starts. Several platforms pay a set number of days after approval rather than after you finish the work, which is a different date entirely. <a href="/guides/online-jobs-that-pay-daily-south-africa/">We have counted those</a>.</li>
<li>Never pay a fee to get set up for payment. No platform on this site charges you to be paid.</li>
</ol>
""",
    },
    {
        "slug": "online-jobs-that-pay-daily-south-africa",
        "topic": "general",
        "keyword": "free online jobs that pay daily south africa",
        "section": "Money",
        "title": "Nothing Online Pays You Daily in South Africa. Here Is What Actually Pays, and When",
        "date": "2026-09-06",
        "excerpt": "The daily-pay search is served almost entirely by affiliate pages and survey bait. This is the real payment schedule of every researched platform that publishes one.",
        "faqs": [
            ("Are there any online jobs that pay daily in South Africa?",
             "None of the platforms we have researched pay a South African daily. The fastest published schedules are weekly, on Cambly, Mercor, SME Careers and Verbling. Anything advertising guaranteed daily pay for beginners is selling something."),
            ("What is the fastest I can realistically see money?",
             "About a week to ten days after you finish your first piece of work on a weekly-paying platform, assuming you are already approved and past any payout minimum. Onboarding, identity checks and approval windows make the first payment slower than every one after it."),
            ("Why do so many sites promise daily pay?",
             "Because the phrase gets searched a great deal and almost nothing legitimate matches it, which leaves the results to affiliate pages and survey-mill adverts. A page that cannot name the platform, the payment method and the schedule is not describing real work."),
            ("Which platform pays soonest after the work is done?",
             "On published terms, the weekly payers. The slowest are the approval-gated ones: Prolific holds earnings pending until a researcher approves your submission, which it says can take up to 22 days, and Braintrust invoiced contracts run net-30."),
        ],
        "body": """
<h2>What is actually on this search</h2>
<p>Search for free online jobs that pay daily in South Africa and look at what comes back. A transcription affiliate site registered in the United Kingdom. Two generic job-board feeds matching on the word &ldquo;free&rdquo; and nothing else. A freelance marketplace landing page. A Facebook group advertising flexible hours and no income limits. An Adzuna listing titled &ldquo;Work From Home Data Entry&rdquo; whose own description is about taking surveys for gift-card codes.</p>
<p>Almost nothing on that page answers the question. So here is the answer, taken from what the platforms themselves publish.</p>

<h2>Nothing pays daily. The fastest is weekly.</h2>
<p>Of the {{platforms_with_payment_methods}} researched platforms that publish how and when they pay, not one pays a South African every day. Four pay weekly, which is the fastest real cadence available:</p>
<ul>
<li><strong>Cambly</strong> &mdash; &ldquo;Weekly pay via direct deposit and more&rdquo;, in their own words. The underlying method for non-US tutors is not detailed further.</li>
<li><strong>Mercor</strong> &mdash; &ldquo;Get paid weekly for contributing your expertise&rdquo;. Note that the payment method itself is not published anywhere we could reach.</li>
<li><strong>SME Careers</strong> &mdash; &ldquo;receive reliable weekly payments&rdquo;, through Deel, with tax and regulatory compliance handled for your country.</li>
<li><strong>Verbling</strong> &mdash; weekly cashout, through PayPal, Wise, Payoneer or platform credit.</li>
</ul>

<h2>Twice a month</h2>
<ul>
<li><strong>Micro1</strong> &mdash; &ldquo;Payments are processed in USD on a bi-monthly basis (twice per month)&rdquo;, through Deel. Nothing is paid until their identity check clears, so the first payment lands later than the schedule suggests.</li>
<li><strong>Toloka, now Mindrift</strong> &mdash; twice monthly, through Payoneer or Tipalti. Payoneer carries a $20 minimum withdrawal, no fee from Mindrift itself, and a $1 per-payment Payoneer fee on top.</li>
</ul>

<h2>Monthly</h2>
<ul>
<li><strong>AmazingTalker</strong> &mdash; monthly, on a 2nd-to-15th cycle, through PayPal, Payoneer or bank transfer.</li>
<li><strong>Way With Words</strong> &mdash; monthly, and unusually specific about where it lands: &ldquo;paid monthly directly into their South African Bank Account, irrespective of who their account is with&rdquo;.</li>
<li><strong>RemoExperts</strong> &mdash; typically monthly, through Stripe, Payoneer or Wise.</li>
</ul>

<h2>The ones where the clock starts somewhere else</h2>
<p>This is the group that catches people out, because the schedule is not counted from the day you finish the work.</p>
<ul>
<li><strong>Prolific</strong> holds your earnings pending until the researcher approves your submission, and says that can take <strong>up to 22 days</strong>. A rejected submission is removed rather than paid. There is also a minimum cash-out of a combined balance of about six pounds or dollars, and the PayPal and FNB step described in <a href="/guides/how-to-get-paid-in-dollars-south-africa/">our payments guide</a> sits after all of that. Prolific does say that after your first four cash-outs, payments transfer instantly.</li>
<li><strong>UserTesting</strong> pays roughly 14 days after a test is uploaded, through PayPal only.</li>
<li><strong>Malt</strong> pays by bank transfer roughly 10 days after invoicing, so the clock starts when you invoice rather than when you deliver.</li>
<li><strong>Braintrust</strong> sends payments through Wise and Stripe, and invoiced contracts are net-30.</li>
<li><strong>Respondent</strong> pays through Tremendous once your session is verified, which is worth stating because most third-party reviews of the platform claim it pays through PayPal. It does not.</li>
</ul>

<h2>So how long until your first money, honestly</h2>
<p>Assume weeks, not days. Even on a weekly payer the sequence runs: apply, get approved, complete an assessment or trial, do the work, clear the approval window, clear the payout minimum, then clear the withdrawal itself. Three to six weeks from signup to first cleared payment is normal and not a sign that anything has gone wrong.</p>
<p>The second payment is much faster than the first, because most of that sequence only happens once. That is the part the daily-pay pages get backwards. The delay is front-loaded, not permanent.</p>

<h2>What &ldquo;pays daily&rdquo; usually means</h2>
<p>When a page does promise same-day money, it is almost always one of four things. Paid surveys, where the hourly rate is far below what the page implies and the payout is a gift-card code. A referral scheme, where you are paid to recruit rather than to work. An advance-fee setup, where a starter kit, training or a background check has to be bought first. Or a job that does not exist, harvesting your ID number and bank details.</p>
<p>The test is simple, and it is the same one we apply to everything on this site: can the page name the platform, name the payment method, and point you at the platform&rsquo;s own published terms? Every schedule above can. <a href="/guides/how-to-spot-a-remote-work-scam-south-africa/">Our scam guide</a> covers the rest of the pattern.</p>

<h2>If you need money sooner than this</h2>
<p>Then the honest advice is not to look for faster-paying online work. It is to start the slow part now, while you still have runway, so the pipeline is already flowing by the time you need it. Sign up, clear the identity checks and finish the first assessment on a weekly payer this week, and you are roughly a month ahead of where you would be starting the same process once it is urgent.</p>
<p>Browse <a href="/categories/">the full board by category</a>, or read <a href="/guides/what-remote-work-pays-south-africa/">what this work actually pays</a> before you decide the setup is worth it.</p>
""",
    },
    {
        "slug": "what-remote-work-pays-south-africa",
        "topic": "general",
        "keyword": "how much do remote jobs pay in south africa",
        "section": "Money",
        "title": "What Remote Work Actually Pays a South African, in Real Numbers",
        "date": "2026-09-06",
        "excerpt": "Counted off every listing on this board that states a figure, with the far larger number that states nothing given equal billing. No estimates, no aggregated ranges, no conversions.",
        "faqs": [
            ("How much do remote jobs pay in South Africa?",
             "Of the listings on this board quoting a monthly figure in US dollars, the middle of the market is ${{usd_mo_median}} a month, with the lower end near ${{usd_mo_p10}} and the upper end near ${{usd_mo_p90}}. Listings quoting rand directly have a midpoint of R{{zar_mo_median}} a month."),
            ("Why do most remote job ads not state a salary?",
             "Because they are not required to, and because many are agency placements where the final figure is set by the end client rather than the agency. On this board {{without_pay_count}} of {{total_published}} published listings state no figure at all."),
            ("Is remote work for a foreign company better paid than a local job?",
             "Often, but not automatically, and it depends on the role and the rate on the day. We do not convert the dollar figures on this page, because a converted number is stale the moment it is written."),
            ("Where do these numbers come from?",
             "From the listings published on this site, recomputed on every build. They are not survey estimates and not an aggregate of self-reported salaries."),
        ],
        "body": """
<h2>Why this page exists</h2>
<p>The salary pages ranking for this question are aggregates. One of the better-known ones currently reports a range of nought to $308,000 a year for remote work in South Africa, and says plainly that it is drawn from 29 salaries. Another gave two different monthly ranges within a few weeks. Neither is dishonest. They simply do not have enough data, and an average built on 29 self-reported figures spanning an entire labour market cannot tell you anything you can act on.</p>
<p>We publish {{total_published}} listings, each carrying evidence that a South African may apply. {{with_pay_count}} of them state what they pay. That is the set counted below, and nothing here is estimated.</p>

<h2>The one number that matters most</h2>
<p><strong>{{without_pay_count}} of the {{total_published}} listings on this board state no pay figure at all.</strong> That is the majority by a wide margin, and it is the first thing anyone answering this question should tell you.</p>
<p>So treat every figure below as a description of the minority of employers who publish, not of the market. Employers who state a salary up front are not a random sample. They skew towards the more organised end, and towards roles where the rate is fixed rather than negotiated per client.</p>

<h2>Dollar-denominated pay</h2>
<p>{{usd_mo_count}} listings quote a monthly figure in US dollars:</p>
<ul>
<li>The middle of the market is <strong>${{usd_mo_median}} a month</strong>.</li>
<li>The lower end sits around <strong>${{usd_mo_p10}}</strong>, and the upper end around <strong>${{usd_mo_p90}}</strong>.</li>
<li>The highest figure currently on the board is <strong>${{usd_mo_max}}</strong>.</li>
</ul>
<p>The shape of that spread is worth more than any single number in it. Most of this market sits in a fairly narrow band, with a thin tail of much better-paid specialist roles above it. If you are starting out, the lower figure is the one to plan against.</p>

<h2>Rand-denominated pay</h2>
<p>{{zar_mo_count}} listings quote rand directly, running from <strong>R{{zar_mo_min}} to R{{zar_mo_max}} a month</strong>, with a midpoint of <strong>R{{zar_mo_median}}</strong>.</p>
<p>Across the whole board, {{pay_usd_count}} listings that state a figure quote it in dollars, {{pay_zar_count}} in rand, and {{pay_other_count}} in another currency. Rand-paying remote work is a real and legitimate part of this market rather than a consolation prize, and we do not filter it out. Whether the currency should change your decision is <a href="/guides/rands-or-dollars-remote-work-south-africa/">a longer argument</a>.</p>

<h2>Why we do not convert</h2>
<p>You will notice no rand equivalents next to the dollar figures. That is deliberate. The exchange rate moves, a converted figure is stale the day it is published, and you can do the sum against today&rsquo;s rate more accurately than a static page can. Sites that publish converted ranges and never revisit them are a large part of why so much of this market&rsquo;s salary information is quietly wrong.</p>
<p class="job-fineprint">Every figure on this page is recomputed from the live board on each build, so what you are reading is current rather than a snapshot from whenever the page was written. That is also why no date is quoted next to them.</p>

<h2>What this means when you are negotiating</h2>
<ol>
<li><strong>Ask early.</strong> With most listings publishing nothing, the figure is a conversation, and having it in the first conversation costs you nothing.</li>
<li><strong>Ask what the figure covers.</strong> Monthly, hourly and per-task pay are all present on this board, and a headline rate on one basis tells you very little about another.</li>
<li><strong>Ask about the currency and the payment method together.</strong> A dollar figure that arrives through a conversion you did not choose is not the figure you agreed. <a href="/guides/how-to-get-paid-in-dollars-south-africa/">How the money reaches you</a> is part of what it pays.</li>
<li><strong>Do not anchor on the top of the range.</strong> The highest number on this board belongs to a specialist role, not an entry point.</li>
<li><strong>Discount commission-only offers heavily.</strong> A large advertised figure with no base is a forecast, not pay.</li>
</ol>
<p>To see the current listings that state their pay, browse <a href="/categories/">the board by category</a>. Every listing shows its figure where one was published, and says so plainly where none was.</p>
""",
    },
    {
        "slug": "rands-or-dollars-remote-work-south-africa",
        "topic": "general",
        "keyword": "online jobs that pay in rands",
        "section": "Money",
        "title": "Rands or Dollars: Which Platforms Pay in Which, and Why It Matters Less Than You Think",
        "date": "2026-09-06",
        "excerpt": "Most of this market treats rand pay as a second-class outcome. The numbers on our own board do not support that, and the currency is rarely the thing that decides what you take home.",
        "faqs": [
            ("Are there legitimate online jobs that pay in rands?",
             "Yes. {{pay_zar_count}} of the listings on this board that state a figure quote it in rand, from employers and agencies paying directly into a South African bank account. We do not treat rand pay as disqualifying and we do not filter it out."),
            ("Is it better to be paid in dollars or rands?",
             "It depends on the rate, the payment method and the fees, not on the currency label. A dollar figure loses something to conversion and transfer on the way in; a rand figure does not. Compare what lands in your account, not what is advertised."),
            ("Which platforms pay South Africans in rand?",
             "Globaltize converts from USD and pays the South African hire in rand into a local account. Way With Words pays monthly into a South African bank account. Cherry Assistant quotes rand on the listing itself."),
            ("Does getting paid in dollars protect me from the exchange rate?",
             "Only while the money stays in dollars. Once you convert it to spend here, you are exposed to the same rate as everyone else, plus whatever the conversion costs."),
        ],
        "body": """
<h2>The assumption worth checking</h2>
<p>Most writing about remote work from South Africa carries an unstated premise: that dollar pay is the goal and rand pay is what you settle for. It is easy to see why. Foreign-currency earnings are the whole reason this kind of work is worth pursuing, and the arithmetic in a strong dollar month is genuinely striking.</p>
<p>But that premise quietly turns into advice, which is to skip anything quoting rand, and the numbers on our own board do not support it.</p>

<h2>What the board actually splits</h2>
<p>Of the {{with_pay_count}} listings here that state a figure, <strong>{{pay_usd_count}} quote dollars, {{pay_zar_count}} quote rand, and {{pay_other_count}} quote another currency</strong>, mostly pounds and euros.</p>
<p>Rand-quoting listings are a minority, but they are not a fringe. Ruling them out on principle removes a real slice of the available work, and it removes a slice with a particular characteristic: employers who quote rand tend to be the ones who quote at all. Cherry Assistant is the clearest example on this board. It is the only source here where every single listing states its pay, and it states it in rand.</p>

<h2>Who pays in what</h2>
<p>Paying you in rand, directly into a South African account:</p>
<ul>
<li><strong>Globaltize.</strong> The client pays in USD, Globaltize converts, and the South African hire is paid in rand into a South African bank account.</li>
<li><strong>Way With Words.</strong> &ldquo;Our transcribers are paid monthly directly into their South African Bank Account, irrespective of who their account is with.&rdquo;</li>
<li><strong>Cherry Assistant.</strong> Rand, quoted on each listing, from their own board.</li>
</ul>
<p>Quoting or settling in dollars, with the conversion left to you:</p>
<ul>
<li><strong>Micro1</strong> &mdash; USD, twice a month, through Deel.</li>
<li><strong>Toptal</strong> and <strong>Turing</strong> &mdash; USD, through their own processes.</li>
<li><strong>Prolific</strong>, <strong>Appen</strong>, <strong>RemoExperts</strong>, <strong>italki</strong>, <strong>Contra</strong> and <strong>Somewhere</strong> all quote or settle in USD, though the method differs on each.</li>
</ul>
<p><strong>Malt</strong> is worth a separate mention because it fits neither column: it pays by bank transfer in euros, dollars or pounds, roughly ten days after invoicing.</p>

<h2>Why the label is not the decision</h2>
<p>Three reasons the currency on the advert tells you less than it seems.</p>
<p><strong>A dollar figure is not what arrives.</strong> It arrives after a conversion at somebody&rsquo;s rate, minus a transfer fee, and sometimes minus a payout minimum you have not reached yet. If it comes through PayPal it arrives after the FNB step, at a fee FNB caps at 1.51%. A rand figure paid into your account by EFT arrives as itself. Compare the landed amounts, not the headline numbers.</p>
<p><strong>Dollar pay is not protection unless you keep it in dollars.</strong> The reason foreign-currency earnings feel like a hedge is that a weakening rand makes them worth more here. That is real. But it lasts only as long as the money stays offshore, and if you are converting every month to live on, you carry the same exposure as everyone else, with an extra conversion cost on the way.</p>
<p><strong>The spread within each currency is bigger than the gap between them.</strong> On this board, dollar-quoting monthly listings run from roughly ${{usd_mo_p10}} at the low end to ${{usd_mo_p90}} at the high end, and rand-quoting ones from R{{zar_mo_min}} to R{{zar_mo_max}}. In both cases the difference between a weak offer and a strong one in the same currency dwarfs the difference the currency itself makes. Choosing the role well matters more than choosing the currency.</p>

<h2>When the currency genuinely does matter</h2>
<p>It is not never. Three cases where it is the deciding factor:</p>
<ul>
<li><strong>You are saving rather than spending.</strong> If the money is going towards something priced in foreign currency, or is simply being held, dollar pay left in dollars does something rand pay cannot.</li>
<li><strong>The rand figure was set years ago.</strong> A local rate that has not moved in three years has quietly lost value. A dollar rate that has not moved has not, in rand terms.</li>
<li><strong>The amounts are small.</strong> Fixed per-transaction fees and payout minimums hurt small dollar balances disproportionately. A $20 minimum withdrawal plus a $1 fee is a meaningful bite out of a first month. The same work paid in rand by EFT is not.</li>
</ul>

<h2>What to do with this</h2>
<ol>
<li>Do not filter listings by currency. Filter by role, then by what actually lands.</li>
<li>For a dollar offer, ask which payment method, and price the conversion and fees before you compare it to anything.</li>
<li>For a rand offer, ask when the rate was last reviewed and whether it is reviewed at all.</li>
<li>Ignore anyone who tells you rand-paying online work is automatically a scam. It is a common claim in this market and it is simply false.</li>
</ol>
<p>The mechanics of each payment method are in <a href="/guides/how-to-get-paid-in-dollars-south-africa/">how money from a foreign employer actually reaches you</a>, and the full pay distribution is in <a href="/guides/what-remote-work-pays-south-africa/">what remote work actually pays</a>.</p>
""",
    },
    {
        "slug": "tax-on-foreign-income-south-africa",
        "topic": "general",
        # Kept despite the SERP: positions one through eight are SARS itself,
        # TaxTim, PwC, SAIT, Investec and Nedbank, so this will not rank, and
        # it was never proposed on volume. It exists because every one of
        # those pages is written for an expat earning abroad or an
        # established freelancer, and none of them answers the question our
        # reader actually has - whether the R1.25m exemption they keep seeing
        # quoted applies to them. It does not, and nobody tells them.
        "keyword": "do i pay tax on foreign income south africa",
        "section": "Money",
        "title": "Do You Pay South African Tax on Money From a Foreign Company?",
        "date": "2026-09-06",
        "excerpt": "What SARS actually publishes about foreign income, and why the R1.25 million exemption everyone quotes almost certainly does not apply to you. Sources linked throughout. We are not tax advisers.",
        "faqs": [
            ("Do I pay South African tax on money earned from a foreign company?",
             "If you are a South African tax resident, yes. SARS states that residents are taxed on their worldwide income, irrespective of where it was earned. The currency, the country of the payer and the method it arrived through do not change that."),
            ("Does the R1.25 million foreign income exemption apply to me?",
             "Almost certainly not, if you work remotely from inside South Africa. The exemption under section 10(1)(o)(ii) applies to services rendered outside South Africa, with day-count conditions attached. Working from your home in Cape Town for a US employer is not services rendered outside South Africa."),
            ("Do I need to declare small amounts from platforms like Prolific or Appen?",
             "SARS makes no exception for small foreign amounts or for platform work. Whether you must submit a return depends on your total income against the year's thresholds, which SARS publishes. Check those rather than assuming."),
            ("Is this tax advice?",
             "No. This page reports what SARS publishes and links to it so you can read it yourself. It is not advice, it is not complete, and it cannot account for your circumstances. Speak to a registered tax practitioner."),
        ],
        "body": """
<h2>Read this first</h2>
<p>We are not tax advisers and this is not tax advice. What follows is a plain-language summary of what SARS itself publishes, with links so you can read the source rather than trust us. Tax is one of the few areas where being confidently wrong is expensive, so if any of this touches your situation, speak to a registered tax practitioner.</p>
<p>We have written it anyway because of a specific gap. Search this question and every result is aimed either at expats working abroad or at established freelancers with registered businesses. Almost none of it is written for the person this site is for: someone in South Africa, earning a few thousand rand a month from a foreign platform, who has seen a very large exemption figure quoted everywhere and wants to know whether it covers them.</p>

<h2>The rule, in one sentence</h2>
<p>South Africa taxes people on where they live, not on where their income comes from. SARS puts it this way: <strong>&ldquo;South Africa has a residence-based tax system, which means residents are, subject to certain exclusions, taxed on their worldwide income, irrespective of where their income was earned.&rdquo;</strong></p>
<p>So money from a US platform, a UK agency or a European client is taxable here in the same way local income is. It does not matter that the payer has no South African presence, that the money arrived in dollars, or that it came through PayPal rather than a salary run.</p>

<h2>The exemption everyone quotes, and why it probably is not yours</h2>
<p>You will see R1.25 million cited constantly in answers to this question. It is real. It is also far narrower than most summaries of it imply.</p>
<p>The exemption sits in section 10(1)(o)(ii), and SARS describes it as meaning that <em>&ldquo;only the first R1.25 million of foreign employment income earned by a tax resident will qualify for exemption&rdquo;</em>. The part that gets dropped in the retelling is what has to be true to qualify. SARS describes the condition as rendering <em>&ldquo;services outside South Africa on behalf of an employer&hellip; for longer than 183 full days in any 12-month period as well as a continuous period exceeding 60 full days&rdquo;</em>.</p>
<p><strong>Services outside South Africa.</strong> That is the hinge, and it is why this exemption almost certainly does not apply to remote work done from home here. If you are sitting in Durban doing the work, the services are rendered in South Africa, whoever employs you and wherever they are based. The exemption was written for South Africans physically working abroad, not for South Africans working remotely for foreign companies.</p>
<p>This is the most common misreading of South African tax we come across, and it runs in the direction that costs you. People assume they are covered up to R1.25 million when they are not covered at all.</p>

<h2>Whether you are a tax resident</h2>
<p>All of the above turns on being a South African tax resident, which SARS defines two ways. You are <em>ordinarily resident</em> if South Africa is <em>&ldquo;the country to which that individual will naturally and as a matter of course return after his or her wanderings&rdquo;</em>. Failing that, there is a physical presence test with day counts SARS publishes in full.</p>
<p>If you live here, work here and intend to stay, you are almost certainly a tax resident, and the worldwide income rule applies. Someone who is neither ordinarily resident nor meets the presence test is a non-resident, taxed only on South African-sourced income. That is a genuinely different situation, and not the one most readers of this page are in.</p>

<h2>What this means practically</h2>
<ul>
<li><strong>Declare it.</strong> Foreign platform and freelance income is declarable, converted to rand, on your return. SARS does not carve out small amounts or platform work.</li>
<li><strong>Whether you must submit a return</strong> depends on your total income against the thresholds SARS publishes for that year of assessment. Check the current figures on the SARS site rather than on a blog, including this one.</li>
<li><strong>If you are not on a payroll, nobody is withholding for you.</strong> A local employer deducts PAYE before you see the money. A foreign platform does not. The tax is still due, so it has to come out of money already sitting in your account.</li>
<li><strong>Keep records from the first payment.</strong> Platform statements, payout dates, the rand amount that landed and the rate it landed at. Reconstructing a year of small foreign payouts afterwards is genuinely painful.</li>
<li><strong>Foreign tax already paid may be creditable</strong> against your South African liability. That is exactly the kind of thing to raise with a practitioner rather than work out from a web page.</li>
</ul>

<h2>Read the source</h2>
<p>Everything above is drawn from two SARS pages, and both are worth reading in full rather than in summary:</p>
<ul>
<li><a href="https://www.sars.gov.za/individuals/tax-during-all-life-stages-and-events/tax-and-non-residents/" rel="nofollow noopener" target="_blank">SARS &mdash; Tax and Non-Residents</a>, for the residence-based system and the residency tests.</li>
<li><a href="https://www.sars.gov.za/individuals/tax-during-all-life-stages-and-events/foreign-employment-income-exemption/" rel="nofollow noopener" target="_blank">SARS &mdash; Foreign Employment Income Exemption</a>, for section 10(1)(o)(ii) and its conditions.</li>
</ul>
<p class="job-fineprint">SARS updates these pages. If what you read there differs from what is written here, the SARS page is right and this one is out of date. Tell us and we will fix it.</p>

<h2>Related</h2>
<p>How the money physically reaches you, method by method, is in <a href="/guides/how-to-get-paid-in-dollars-south-africa/">our payments guide</a>. What the work pays before any of this applies is in <a href="/guides/what-remote-work-pays-south-africa/">what remote work actually pays</a>.</p>
""",
    },
]


# Index grouping, in the order the sections appear on /guides/. This is
# EDITORIAL and separate from "topic", which is the internal-linking key that
# has to match a companies.platform_category value (or "general") for
# build_job_page's related-reading block to find it. Overloading one field
# with both jobs would silently break job-page linking the first time a guide
# was filed under a section no platform_category uses.
SECTION_ORDER = (
    "Getting started",
    "Money",
    "Where you live",
    "Types of work",
    "Trust and choosing",
)

_REQUIRED = ("slug", "topic", "title", "date", "excerpt", "body",
             "keyword", "section")


def _real_date(value):
    """YYYY-MM-DD that is a real calendar date and not in the future."""
    if not isinstance(value, str):
        return None
    try:
        d = datetime.date(*(int(x) for x in value.split("-")))
    except (ValueError, TypeError):
        return None
    return None if d > datetime.date.today() else d


def validate(posts):
    """Refuse to build on a malformed post rather than ship a broken page.

    Mirrors validate() in backfill_platforms.py, and exists for the same
    reason: the fields below are published claims or the machinery that keeps
    them honest, so a missing one is a bug, not a default. Raises SystemExit
    so a bad edit stops the build at import instead of rendering a guide with
    an empty title or a dateModified from next year.
    """
    seen = set()
    for i, post in enumerate(posts):
        where = post.get("slug") or "post #%d" % i

        for field in _REQUIRED:
            if not str(post.get(field) or "").strip():
                raise SystemExit(
                    "guides_content: %s is missing a non-empty %r."
                    % (where, field))

        if post["slug"] in seen:
            raise SystemExit(
                "guides_content: duplicate slug %r - two posts would fight "
                "over one URL and one would silently win." % post["slug"])
        seen.add(post["slug"])

        if post["section"] not in SECTION_ORDER:
            raise SystemExit(
                "guides_content: %s has section %r, which is not in "
                "SECTION_ORDER. Add it there (and decide where it sorts) "
                "rather than letting the index drop the group."
                % (where, post["section"]))

        published = _real_date(post["date"])
        if not published:
            raise SystemExit(
                "guides_content: %s has date %r - must be a real, non-future "
                "YYYY-MM-DD." % (where, post["date"]))

        # "updated" is OPTIONAL and must stay that way. It is published as
        # dateModified, so it is a claim about when a human last checked the
        # post against its sources - never a build clock, a file mtime or a
        # git date. Three columns in this codebase have already shipped that
        # bug. Absent is the correct value when nobody checked.
        if "updated" in post:
            updated = _real_date(post["updated"])
            if not updated:
                raise SystemExit(
                    "guides_content: %s has updated %r - must be a real, "
                    "non-future YYYY-MM-DD, or absent." % (where, post["updated"]))
            if updated < published:
                raise SystemExit(
                    "guides_content: %s was updated (%s) before it was "
                    "published (%s)." % (where, post["updated"], post["date"]))

        faqs = post.get("faqs") or []
        if not isinstance(faqs, (list, tuple)):
            raise SystemExit(
                "guides_content: %s has a non-list faqs." % where)
        for pair in faqs:
            if not (isinstance(pair, (list, tuple)) and len(pair) == 2):
                raise SystemExit(
                    "guides_content: %s has an faqs entry that is not a "
                    "(question, answer) pair." % where)
            q, a = pair
            if not str(q or "").strip() or not str(a or "").strip():
                raise SystemExit(
                    "guides_content: %s has an empty FAQ question or answer."
                    % where)
            # Plain text only. These strings are esc()'d into the page AND
            # passed verbatim into FAQPage JSON-LD; markup would render as
            # literal tags in a rich result. Same rule as SITE_FAQ.
            if "<" in str(q) or "<" in str(a):
                raise SystemExit(
                    "guides_content: %s has HTML in an FAQ entry. FAQ text is "
                    "plain text - it is escaped into the page and copied into "
                    "the JSON-LD, and the two must not disagree." % where)
    return posts


def get_posts():
    return sorted(validate(POSTS), key=lambda p: p["date"], reverse=True)
