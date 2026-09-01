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

POSTS = [
    {
        "slug": "ai-training-platforms-that-accept-south-africans",
        # Which company_platform_category this guide is relevant to, for the
        # "Worth reading first" link build_job_page adds to a job page. Every
        # job at a floored ai-training company (micro1, Mercor, AfterQuery,
        # Prolific) links here; see guide_posts_rendered() in build_site.py.
        "topic": "ai-training",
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
]


def get_posts():
    return sorted(POSTS, key=lambda p: p["date"], reverse=True)
