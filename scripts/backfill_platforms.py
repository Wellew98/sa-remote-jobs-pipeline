"""
backfill_platforms.py - populates the platform-directory fields on `companies`:
platform_category, difficulty, pay_note, signup_url, verified_at (plus
description / payment_methods / evidence_urls where researched).

Same closed-list pattern as backfill_tier.py: an explicit slug list, idempotent,
safe to re-run, never removes a company or a job. COALESCE keeps any existing
non-empty description rather than blindly overwriting research already done.

THE CONTENT FLOOR - every entry must carry all of these, because a platform page
has to stand on its own even with zero live jobs:
  1. what it is
  2. whether a South African can join, with a verbatim quote AND a source URL
  3. what it pays - real figures where published, honestly "not published" where not
  4. how the money reaches you - only when the platform states it
  5. how hard it is to get in (difficulty)
  6. how to sign up (signup_url)

RULE 6: nothing here is invented. Where a figure is quoted it either comes from
the platform's own page (quoted verbatim) or is computed from the postings we
have actually scraped, and says which.

difficulty is easy | medium | hard, judged on the real seniority mix of that
company's published jobs plus how open its intake is - not a guess.

Usage: python backfill_platforms.py [--dry-run]
ASCII-only prints - Windows console is cp1252.
"""
import json, sqlite3, sys, os
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")

CATEGORY_AGENCIES = "agencies"
# Must match a key in PLATFORM_CATEGORIES in build_site.py, or the company gets
# the platform template but appears in no browse listing.
CATEGORY_AI_TRAINING = "ai-training"
CATEGORY_TESTING = "testing"
CATEGORY_MICROTASK = "microtask"
CATEGORY_TRANSCRIPTION = "transcription"
CATEGORY_DEVELOPER = "developer-platforms"
CATEGORY_TUTORING = "tutoring"
CATEGORY_FREELANCE = "freelance-marketplaces"

PLATFORMS = [
    dict(
        slug="assist-world", name="Assist World",
        platform_category=CATEGORY_AGENCIES,
        domain="assistworld.com",
        difficulty="medium",
        description=(
            "US virtual-assistant agency placing vetted VAs with American businesses across "
            "accounting, legal, healthcare, real estate, e-commerce, logistics and other "
            "industries. In their own words you are \"employed by Assist World and "
            "contracted to the client\" - you work on one client account, but Assist World "
            "is the employer. South Africa is one of their main hiring markets alongside "
            "the Philippines."
        ),
        sa_quote=(
            "Their public Lever board lists \"South Africa\" as an eligible location on 96 of "
            "105 current postings - 51 of those name South Africa as the primary location, "
            "the rest list it alongside the Philippines, Colombia or Argentina."
        ),
        evidence_urls=["https://jobs.lever.co/assist-world", "https://assistworld.com"],
        pay_note=(
            "Not published. Assist World's own site quotes costs to clients, never contractor "
            "pay, and none of the 94 South African postings we currently list state a figure. "
            "Expect pay to be agreed per role at offer stage - ask before accepting."
        ),
        payment_methods=(
            "Assist World pays you, not the client. Their own posting sets the structure "
            "out: \"All HR, payroll, and employment matters are managed by Assist World... "
            "The candidate will be employed by Assist World and contracted to the client.\" "
            "The rail itself is not published - no Deel, Wise, Payoneer or bank transfer is "
            "named on their site or in any of the 98 postings we hold, and not one of them "
            "states a currency either. Ask how, in what currency, and on what schedule you "
            "would be paid before you accept."
        ),
        signup_url="https://jobs.lever.co/assist-world",
    ),
    dict(
        slug="somewhere", name="Somewhere",
        platform_category=CATEGORY_AGENCIES,
        domain="somewhere.com",
        difficulty="medium",
        description=(
            "Recruiting agency (formerly Shepherd) that places people from South Africa, Latin "
            "America and the Philippines into full-time remote roles at US companies. They run "
            "the search and the shortlist; you are then hired by the US company itself. Roles "
            "span admin and executive assistance, bookkeeping and finance, sales, marketing, "
            "design and software. It is free to candidates - they are paid by the employer."
        ),
        sa_quote=(
            "\"Somewhere is completely free for candidates. If a company hires you through us, "
            "we're paid by them - never by you.\" Their South Africa page adds: \"You can hire "
            "amazing full-time remote employees for around $18,000 USD per year in South Africa.\""
        ),
        evidence_urls=["https://www.somewhere.com/candidates",
                       "https://www.somewhere.com/hire-in/south-africa"],
        pay_note=(
            "Most listings state pay. Across the 210 USD monthly figures on the South African "
            "roles we currently list, the typical band is $1,000-$2,500 per month (10th to 90th "
            "percentile); a further 9 roles quote R20,000-R80,000 per month. Somewhere's own "
            "South Africa page cites \"around $18,000 USD per year\" as a typical full-time "
            "salary. One outlier sales role quotes far higher and is likely an annual figure "
            "mislabelled as monthly - check the listing itself."
        ),
        payment_methods=(
            "Somewhere does not pay you - the US company that hires you does, so the rail is "
            "set per role rather than by the platform. Their model is a one-time recruiting "
            "fee to the client, after which \"you join them full-time\"; they separately sell "
            "an employer-of-record service to \"handle payroll, benefits, and compliance\" for "
            "clients who want it, so which entity actually pays you depends on the route your "
            "employer took. Where the postings we hold say anything at all they say it per "
            "role - \"paid biweekly\", \"on-time direct deposit pay 2x/month\", and in one case "
            "\"paid via Payoneer in two installments\". Pay is quoted in USD. Confirm the payer, "
            "the rail and the currency at offer stage."
        ),
        signup_url="https://www.somewhere.com/jobs",
    ),
    # HireSava was REMOVED from this list on 2026-08-22 and its platform_category
    # cleared. It is a job board that republishes other companies' listings, not
    # an agency that places you: its own job pages carry a company badge reading
    # "CA - Cherry Assistant" against roles from a company we already list
    # directly with 22 jobs of its own. Sitting it beside Somewhere and Assist
    # World under "Agencies & Talent Platforms" told the reader it finds work for
    # them, which it does not. It also has zero jobs in our database and no
    # scraper feeding it.
    #
    # It keeps an ordinary company page. Do not restore it here without deciding
    # what a job-board entry should actually claim - that is a different content
    # floor from an agency's, and it does not exist yet.

    # ---- AI training platforms -------------------------------------------
    # Researched and approved 2026-08-22. Every quote below was fetched from
    # the source URL on that date, not recalled. The 26 micro1 job listings we
    # used to carry were retired the same day: all 26 proved South African
    # eligibility with the string "Remote (Global)", a label our own importer
    # wrote, and their pay strings were corrupted by the legacy scraper's regex
    # ("6-130/h", "00-180/h"). Neither is quotable, which is why this page
    # stands on the platform's own words instead.
    dict(
        slug="micro1", name="Micro1",
        platform_category=CATEGORY_AI_TRAINING,
        domain="micro1.ai",
        difficulty="medium",
        description=(
            "US AI data-research company — styled on its own site as \"the data research "
            "company to accelerate AI in the real world\" — that hires contractors worldwide "
            "as \"experts\" to train and evaluate AI models for its products Realm, Cortex and "
            "Robotics. You do not get hired into a job here. You join the platform, sit an AI "
            "interview, and are matched to client projects as they come up, across engineering, "
            "science, medicine, law and other domains. It is part-time by design: micro1 expects "
            "roughly 15–20 hours a week and says outright that you may keep your day job."
        ),
        sa_quote=(
            "\"Yes. We hire talent from around the world.\" Micro1 then names the places it "
            "cannot hire from: \"due to legal, regulatory, and security requirements, we are "
            "unable to hire individuals who reside in the following countries and regions\" "
            "— Afghanistan, Belarus, China, Cuba, DR Congo, Hong Kong, Iran, Iraq, Libya, "
            "Macao, Myanmar, North Korea, Russia, Somalia, South Sudan, Sudan, Syria, Venezuela, "
            "Ukraine and Yemen. South Africa is not on that list. An exclusion list that leaves "
            "South Africa out is stronger evidence than any \"remote, global\" tag."
        ),
        evidence_urls=["https://micro1.ai/experts",
                       "https://library.micro1.ai/working/faqs"],
        intake_note=(
            "Four steps, in micro1's own words: \"Apply for opportunities\", \"Take the AI "
            "interview\", \"Get onboarded\", \"Start earning\". The interview is conducted by "
            "their own AI rather than a person. Some work also needs a certification, which "
            "\"verifies your expertise through structured evaluation\" — and they are honest "
            "that it is not a queue ticket: \"Certification does not guarantee immediate "
            "placement, but it allows you to access and be considered for projects that match "
            "your verified skills.\" Onboarding then adds a KYC check through Deel and a "
            "background check through KarmaCheck. Nothing is paid until KYC clears."
        ),
        pay_note=(
            "Not published. Micro1 advertises \"competitive compensation for expert knowledge\" "
            "and states no rate anywhere on its expert pages, so we do not quote one — and "
            "the figures in our own old listings were corrupted, so we will not use those "
            "either. What their FAQ does set out is how you get paid: hourly, on time you track "
            "and the project team approves; pay-per-task, where an approved task pays your "
            "hourly rate multiplied by a \"Project Payout Multiple\" no matter how long it "
            "actually took; or a flat fee per approved task. Which applies is written into your "
            "contract. Agree the rate before you sign it."
        ),
        payment_methods=(
            "USD, twice a month, through Deel. Micro1's own FAQ: \"Payments are processed in USD "
            "on a bi-monthly basis (twice per month). As part of the onboarding process, you "
            "will receive a contract from us via Deel, our payroll platform.\" KYC runs through "
            "Deel and nothing is paid until it clears; a background check runs through "
            "KarmaCheck. You work from your own time zone and supply your own laptop — they "
            "state plainly that equipment is not provided."
        ),
        signup_url="https://micro1.ai/experts",
    ),
    dict(
        slug="mercor", name="Mercor",
        platform_category=CATEGORY_AI_TRAINING,
        domain="mercor.com",
        # Wellington's call, 2026-08-22, and the listings bear it out: the open
        # roles are Biostatistician, Pharmacologist, Clinical Regulatory Expert.
        # Applying is easy; being picked needs a real professional record.
        difficulty="hard",
        description=(
            "San Francisco marketplace — \"organizing human intelligence to power the AI "
            "economy\" — that matches professionals to AI training and evaluation projects for "
            "AI labs. In their own words: \"Mercor connects professionals to AI training "
            "projects. We partner with leading AI companies to train and evaluate advanced "
            "models through human expertise.\" You apply once and are matched to projects "
            "rather than hired into a job. The work is graduate-level and up — the board today "
            "runs to biostatisticians, pharmacologists, clinical regulatory specialists, "
            "lawyers and senior engineers — so this is not a first-remote-job platform. Founded "
            "2023."
        ),
        sa_quote=(
            "Mercor does not name South Africa, and we will not pretend otherwise. What it says "
            "is \"work on your schedule from anywhere you choose\", and what its own listing "
            "data shows is better evidence than the slogan: of 408 live roles we read on their "
            "board on 2026-08-22, 263 carried no country restriction at all and are therefore "
            "open to a South African. Of the 145 that were restricted, 97 were United States "
            "only and exactly one named South Africa (ZAF) among about 180 eligible countries. "
            "So you are eligible for most of the board by the absence of a restriction, not "
            "because Mercor invites South Africans. Check the eligible countries on the "
            "individual listing before you spend time on it."
        ),
        evidence_urls=["https://www.mercor.com/experts",
                       "https://work.mercor.com/explore"],
        pay_note=(
            "Mercor advertises an \"average contracted rate $109/hr\" on its experts page. The "
            "live board is lower than that headline: across the 392 hourly roles we read on "
            "2026-08-22, the midpoint of the advertised range was a median of $80/hr, and "
            "across the 254 hourly roles with no country restriction — the ones a South African "
            "can actually take — a median of $72/hr, ranging $14 to $250. US-restricted roles "
            "pay better, at a median of $84. Their $109 figure may reflect rates actually "
            "agreed rather than advertised, which can run above the posted minimum; we quote "
            "what the listings say. Most roles are hourly, a few are per-task or a one-off fee."
        ),
        payment_methods=(
            "Weekly. Mercor's experts page states \"Get paid weekly for contributing your "
            "expertise\" and advertises \"daily payouts $4M+\" across the platform. The payment "
            "rail itself is not published — no Deel, Wise, PayPal or wire is named on any page "
            "we could reach, and their terms and FAQ pages return 404. Ask how you will be paid "
            "into South Africa before you accept a contract."
        ),
        intake_note=(
            "Three steps in Mercor's own words: \"1. Create a profile — sign up for Mercor to "
            "create a professional profile. 2. Take AI assessments. 3. Find opportunities.\" "
            "You are assessed by their AI rather than interviewed by a person — only 3 of the "
            "408 live roles we read had a scheduled interview attached. \"Apply once and "
            "receive offers that match your qualifications.\" The gate is not the application, "
            "it is your professional record: these are expert seats and the platform matches on "
            "verified expertise. Worth knowing before you apply — 291 of those 408 listings hid "
            "the client's name, so you often will not know who you would be working for until "
            "later in the process."
        ),
        signup_url="https://www.mercor.com/experts",
    ),
    dict(
        slug="afterquery", name="AfterQuery",
        platform_category=CATEGORY_AI_TRAINING,
        domain="afterquery.com",
        # Credential checks, an interview and an assessment - but no AI
        # experience required and a role openly titled "Undergraduate / Early
        # Career". Wellington's call, 2026-08-22.
        difficulty="medium",
        description=(
            "San Francisco applied research lab that pays professionals to turn their own "
            "working knowledge into AI training data — \"we teach machines how experts think\". "
            "The expert marketplace is a separate site from the company one: afterquery.com is "
            "corporate, and the work a South African can actually take is at "
            "experts.afterquery.com. You apply once, are verified, and are then invited to "
            "projects in your field. Roles run from medical and legal review through finance, "
            "software and content evaluation. The company raised a $30M Series A in 2026."
        ),
        sa_quote=(
            "\"We welcome experts worldwide (availability of projects may vary by country)\" — "
            "step one of their own sign-up process — alongside the headline \"Work From "
            "Anywhere in the World\". AfterQuery does not name South Africa and we have found "
            "no South African testimonial, so treat this as a platform that is open worldwide "
            "rather than one recruiting here. Their own caveat is the honest part and worth "
            "reading twice: being welcome to join is not the same as projects being available "
            "in your country."
        ),
        evidence_urls=["https://experts.afterquery.com/",
                       "https://www.afterquery.com/"],
        pay_note=(
            "Published per role, which is rarer than it should be. Rates on their expert site "
            "on 2026-08-22: Medical MD Expert $120–$200/hr; Finance Expert (Undergraduate / "
            "Early Career) $50/hr; Content Writer and AI Evaluation Specialist $35–$50/hr; "
            "General Expert / Data Annotator $25–$60/hr; and a global content evaluation role "
            "at $15. They state \"$1M+ paid out\" across the platform. The spread is wide "
            "because it tracks the expertise, not the hours — read the individual role."
        ),
        payment_methods=(
            "Per task or per project. Their FAQ: \"Experts are paid per task or project based "
            "on transparent rates set upfront. We offer fast, reliable payouts with multiple "
            "payment options available.\" Which options, they do not say — no rail is named "
            "anywhere on the site, so confirm how money would reach a South African account "
            "before you take work on."
        ),
        intake_note=(
            "Four steps, in AfterQuery's words: create an account, then \"meet with our team or "
            "take an asynchronous video interview to discuss your experience and goals\", then "
            "\"pass a short skills assessment\", then start earning. Verification is real — "
            "their FAQ says \"all experts undergo a verification process that includes "
            "credential checks and expertise validation\", and they ask for \"advanced degrees, "
            "significant industry experience, or demonstrated expertise\". But they also say "
            "plainly: \"No prior AI experience required — we provide clear instructions and "
            "guidelines.\" So the bar is your existing profession, not AI. One current role is "
            "openly titled Undergraduate / Early Career, which is unusual on these platforms."
        ),
        signup_url="https://experts.afterquery.com/apply?ref=JODYcTrywkdToxJjwkfh757cQP82",
    ),
    dict(
        slug="prolific", name="Prolific",
        platform_category=CATEGORY_AI_TRAINING,
        domain="prolific.com",
        # Not hard because the work is hard - the tasks are surveys and
        # evaluations anyone can do. Hard because the door is shut: South Africa
        # is not on the supported-country list, so a new sign-up joins a
        # waitlist that Prolific says is not a queue.
        difficulty="hard",
        # THE ONE ENTRY HERE THAT DOES NOT ACCEPT SOUTH AFRICANS. Listed anyway,
        # deliberately: every "make money online in South Africa" article
        # recommends Prolific, and "we checked, and the answer is no" is the
        # most useful thing this site can say about it.
        sa_accepted=0,
        description=(
            "Research platform, co-founded at Oxford in 2014, that pays people to take part in "
            "online studies — behavioural research, product and brand feedback, and AI "
            "evaluation work. You are not hired and there is no employer: researchers publish "
            "studies, you pick the ones you want, and you are paid per study. Prolific says a "
            "new task is published every two minutes, and that it pays \"real money, no gift "
            "cards or cashback\". The AI training work is seasonal rather than constant; the "
            "steady base is academic and market research."
        ),
        sa_quote=(
            "South Africa is not on Prolific's supported-country list, and this is the one "
            "platform in this directory where the answer is no. Their eligibility page names 48 "
            "countries, from Australia to the United States; South Africa is not among them. "
            "\"Prolific is open to participants from most Organisation for Economic "
            "Co-operation and Development (OECD) countries\" — and South Africa is not an OECD "
            "member. Their waitlist page is blunter: \"You may also be added to the waitlist if "
            "you don't meet Prolific's prescreening criteria, or if you reside in a country not "
            "supported by Prolific, such as a non OECD country.\" Everyone now joins through "
            "that waitlist, and Prolific states it \"isn't a queue, so your position doesn't "
            "change over time\". South Africans who joined years ago are still working and "
            "being paid — the restriction tightened later — but someone signing up from South "
            "Africa today should expect to wait rather than to start. Eligibility is judged on "
            "where you live, not your passport. We list Prolific because it is recommended "
            "everywhere, and this is the fact worth knowing before you spend an evening on it."
        ),
        evidence_urls=[
            "https://participant-help.prolific.com/en/articles/445007-who-can-participate-in-studies-on-proli",
            "https://participant-help.prolific.com/en/articles/445008-what-is-the-sign-up-waitlist",
            "https://www.prolific.com/participants"],
        pay_note=(
            "Per study, not per hour, and Prolific publishes no rate card — each study shows "
            "its own reward and estimated time before you accept it. They claim to \"offer "
            "higher payment than many other survey platforms\" but put no figure to it. "
            "Balances are held in GBP and USD, shown in GBP unless you have a US address. This "
            "is supplementary income rather than a salary: it is paid in small amounts per "
            "completed study, and how much there is depends on how many researchers currently "
            "want your demographic."
        ),
        payment_methods=(
            "PayPal only. You must connect a PayPal account before you can cash out, and "
            "Prolific pays nothing any other way — \"You'll always receive cash, never gift "
            "cards or points.\" The minimum cash-out is a combined GBP and USD balance of "
            "£6/$6. Earnings sit in \"pending\" until the researcher approves your submission, "
            "which can take up to 22 days, and a rejected submission is removed rather than "
            "paid. After your first four cash-outs Prolific says payments transfer instantly. "
            "PayPal works differently in South Africa from most of the countries Prolific "
            "serves — check how funds would actually reach your bank before counting on this."
        ),
        intake_note=(
            "There is no application to pass — there is a queue to be picked from, and for a "
            "South African resident that is the whole difficulty. Prolific's own steps: \"Join "
            "our waitlist in 3 minutes\", then \"once tasks are available, you'll get an "
            "exclusive invite\", then a 15-minute identity verification and a short practice "
            "task, then you start. You have no account at all until the invitation arrives — "
            "so password resets and logins will not work while you wait. Invitations go out by "
            "demographic demand, not by how long you have waited: \"some people get invited "
            "within hours, while others wait months or longer\", and support cannot tell you "
            "your position because there is no position to tell. Combine that with South Africa "
            "being outside the supported list and the honest expectation is a wait with no "
            "guaranteed end."
        ),
        signup_url="https://www.prolific.com/participants",
    ),

    # ---- 2026-08-23 research pass: Testing, Microtask, Transcription, Developer ----
    # Each entry below either has no company row yet (kind/tier set here, at
    # INSERT time) or reclassifies an existing zero-job tier-A "employer" row
    # that was really always a platform (kind/tier set here too, applied via
    # UPDATE). Everything else in this list leaves kind/tier alone.
    dict(
        slug="respondent", name="Respondent",
        platform_category=CATEGORY_TESTING,
        domain="respondent.io", kind="platform", tier="B",
        difficulty="medium",
        description=(
            "US research-recruitment platform that pays people to take part in paid research "
            "studies, interviews and surveys for other companies' UX and market-research teams. "
            "You are not hired — you apply to individual studies as they are published and are "
            "paid per session you are accepted into."
        ),
        sa_quote=(
            "South Africa is named directly among Respondent's primary target markets: "
            "\"Australia, Brazil, Canada, Colombia, France, Germany, Italy, India, Indonesia, "
            "Ireland, Kenya, Mexico, Netherlands, New Zealand, Philippines, Singapore, South "
            "Africa, Spain, the United Kingdom, and the United States.\""
        ),
        evidence_urls=[
            "https://help.respondent.io/en/articles/5471299-what-countries-can-i-recruit-in-on-respondent",
            "https://www.respondent.io/participants",
        ],
        pay_note=(
            "Their own participant page states it plainly: \"Most sessions pay $50–$250 "
            "depending on length and seniority. Senior B2B roles regularly pay $400+.\" Paid "
            "per study, not hourly, and only once a researcher approves the session."
        ),
        payment_methods=(
            "Tremendous, once your session is verified — not PayPal, despite what most "
            "third-party reviews of the platform claim."
        ),
        signup_url="https://app.respondent.io/next/participants/signup",
    ),
    dict(
        slug="testbirds", name="Testbirds",
        platform_category=CATEGORY_TESTING,
        domain="testbirds.com", kind="platform", tier="B",
        difficulty="easy",
        description=(
            "German crowdtesting platform — paid to find usability issues and bugs in websites, "
            "apps and connected devices, testing on your own equipment on your own schedule."
        ),
        sa_quote=(
            "Their own public tester count states it directly: \"South Africa: 12,957 testers, "
            "22,009 devices\" registered."
        ),
        evidence_urls=[
            "https://www.testbirds.com/en/why-testbirds/testing-with-the-crowd/crowdtesters-in-numbers/",
            "https://nest.testbirds.com/faq/list",
        ],
        pay_note=(
            "Their own FAQ: bug tests pay per unique bug found, \"usually between 1 Euro for "
            "low severity Bugs and 5 Euros for critical Bugs\", with a stated rule of thumb — "
            "\"if you work at a normal speed you are usually going to earn 10 Euros or more per "
            "hour\". Usability tests pay a fixed fee per test."
        ),
        payment_methods=(
            "SEPA bank transfer (IBAN/SWIFT) for EU residents; PayPal for everyone else, "
            "including South Africa. Minimum payout is a €6 account balance."
        ),
        signup_url="https://nest.testbirds.com/home/tester",
    ),
    dict(
        slug="way-with-words", name="Way With Words",
        platform_category=CATEGORY_TRANSCRIPTION,
        domain="waywithwords.net", kind="platform", tier="B",
        difficulty="hard",
        description=(
            "Transcription, captioning and data-annotation services company hiring South "
            "African freelance transcribers directly, paid in Rand into a local bank account."
        ),
        sa_quote=(
            "\"highly proficient English first language speakers from the following countries "
            "and regions: South Africa, the United Kingdom, countries in the European Union, "
            "the United States, Canada, Australia, New Zealand, Malaysia, Singapore and Hong "
            "Kong.\""
        ),
        evidence_urls=["https://waywithwordsjobs.com/"],
        pay_note=(
            "Their own careers site states a figure directly in Rand: \"Earn between R5.00 - "
            "R10.71 per audio minute based on project turnaround time.\" No prior transcription "
            "experience is required."
        ),
        payment_methods=(
            "Paid monthly, direct to a South African bank account — their own words: \"Our "
            "transcribers are paid monthly directly into their South African Bank Account, "
            "irrespective of who their account is with.\""
        ),
        intake_note=(
            "Registrations are currently closed. Their own site: \"Registrations have "
            "therefore been temporarily suspended, and we won't be accepting any new "
            "applications.\" Worth rechecking periodically — the eligibility and pay above are "
            "real, the door just isn't open right now."
        ),
        intake_open=False,
        signup_url="https://waywithwordsjobs.com/",
    ),
    dict(
        slug="appen", name="Appen",
        platform_category=CATEGORY_MICROTASK,
        domain="crowdgen.com", kind="platform", tier="B",
        difficulty="easy",
        description=(
            "Appen's crowd/gig arm, now branded CrowdGen. Short paid microtasks — data "
            "labelling, audio recording, image and search-quality work — taken from a queue "
            "rather than assigned. Casual, task-based hours, not a job."
        ),
        sa_quote=(
            "\"Residing in South Africa.\" — the stated location requirement on their live "
            "\"Project Coffee\" data-labelling posting."
        ),
        evidence_urls=["https://crowdgen.com/coffee-en-za/"],
        pay_note=(
            "Pay is per posting, not platform-wide. Their live \"Project Coffee\" role states: "
            "\"Earn $8.50 USD/hour (about R146) remotely.\" A separately-tagged posting found in "
            "an earlier pass, \"Data Labeling Specialist - South Africa\", listed roughly $5/hr — "
            "rates move with the project, not a fixed platform rate."
        ),
        payment_methods=(
            "\"PayPal, Payoneer, Airtm, or directly to your bank account\", depending on "
            "location — their own words."
        ),
        signup_url="https://crowdgen.com/",
    ),
    dict(
        slug="telus-digital", name="TELUS Digital",
        platform_category=CATEGORY_MICROTASK,
        domain="telusdigital.com", kind="platform", tier="B",
        difficulty="medium",
        description=(
            "Crowd/microtask arm of TELUS Digital's \"AI Community\" platform — short, "
            "self-serve tasks like online data analysis, search-quality rating and data "
            "collection, posted with an explicit South Africa residency requirement rather than "
            "a general worldwide call."
        ),
        sa_quote=(
            "\"living in South Africa for the last 2 consecutive years\" — the stated residency "
            "requirement on their live \"Online Data Analyst - South Africa\" posting, alongside "
            "full professional English proficiency. TELUS's own domain has twice blocked a "
            "direct fetch (403) across two separate research passes; this quote is drawn from "
            "cached listing text, not a page we could load ourselves."
        ),
        evidence_urls=["https://jobs.telusdigital.com/search/jobs/in/country/south-africa"],
        pay_note=(
            "Not published. The listing states pay follows \"the terms of the contributor "
            "agreement\" with no figure given, and an earlier pass found the same on sibling "
            "SA-tagged roles (Media Search Analyst, Personalized Internet Assessor)."
        ),
        payment_methods=(
            "Not confirmed from TELUS's own words. Their domain has now blocked a direct "
            "fetch (403) on three separate research passes, so there is nothing of theirs "
            "to quote. Multiple independent contributor accounts describe the same "
            "arrangement - payment raised through the AI Community platform and settled via "
            "Hyperwallet, withdrawn from there to PayPal or a bank account, processed around "
            "the middle of the following month - but that is third-party reporting, not "
            "TELUS's published policy. Treat it as likely rather than established, and "
            "confirm it during onboarding before you rely on it."
        ),
        signup_url="https://jobs.telusdigital.com/search/jobs/in/country/south-africa",
    ),
    dict(
        slug="arc-dev", name="Arc.dev",
        platform_category=CATEGORY_DEVELOPER,
        domain="arc.dev", kind="platform", tier="B",
        difficulty="medium",
        description=(
            "Vetted freelance and full-time developer marketplace and job board — a profile "
            "screening, a behavioural interview and a technical interview or pair-programming "
            "round before you are listed to companies."
        ),
        sa_quote=(
            "Arc's own South Africa page lists real, named South African developers available "
            "for hire — Emmanuel M., Adekunle U., Kudakwashe T. and others — rather than a "
            "written eligibility policy. It is the clearest evidence found that South African "
            "developers are actively placed through Arc, though no formal \"who can join\" "
            "statement was located."
        ),
        evidence_urls=[
            "https://arc.dev/en-za/hire-developers",
            "https://arc.dev/salaries/software-engineers-in-south-africa",
        ],
        pay_note=(
            "For freelance placements, their own FAQ: \"you pay an hourly rate set by the "
            "freelancer based on their skills, experience, and location. Rates range from $15 "
            "to $110+.\" That range is global, not South-Africa-specific. Their separate salary "
            "page reports South-Africa-based remote developers on Arc self-reporting an average "
            "of $68,956/year."
        ),
        payment_methods=(
            "Not published. Arc's terms confirm only the shape of it: \"Freelancers are paid "
            "on a 'time' basis, meaning they are compensated for the time spent working on "
            "Freelance Jobs and approved expenses\"; \"All Freelancers are required to "
            "complete a tax form to receive payouts\"; and \"Arc is not responsible for any "
            "additional fees or charges that the Clients or Freelancers incur from their "
            "banks or financial institutions\". No payout rail is named on any page we could "
            "reach. Arc's blog does run a general comparison of freelance payment methods - "
            "that is market commentary, not a list of what Arc itself pays through, and must "
            "not be read as one. Ask before you take a contract."
        ),
        signup_url="https://arc.dev/talent",
    ),
    dict(
        slug="superprof", name="Superprof",
        platform_category=CATEGORY_TUTORING,
        domain="superprof.co.za", kind="platform", tier="B",
        difficulty="easy",
        description=(
            "Local/online tutoring marketplace for any subject, from school subjects to "
            "music and languages. You set your own rate and are paid directly by the "
            "student - Superprof takes no commission."
        ),
        sa_quote=(
            "\"you can only register as a tutor on our platform when you have reached the "
            "legal working age in South Africa\" - Superprof's own support team, replying "
            "to a prospective tutor on their South Africa blog. Superprof also runs a "
            "dedicated superprof.co.za domain with South Africa-specific pricing and "
            "listings, not a generic global site."
        ),
        evidence_urls=[
            "https://www.superprof.co.za/blog/how-to-start-tutoring-south-africa/",
            "https://www.superprof.co.za/",
        ],
        pay_note=(
            "Fully tutor-set - you choose your own hourly rate. Their own South Africa "
            "blog states: \"the average hourly wage for a tutor in South Africa is R140 "
            "per hour.\""
        ),
        payment_methods=(
            "Not through Superprof, and that cuts both ways. Their own South Africa page is "
            "explicit: \"It is not possible to receive payment via the Superprof platform in "
            "South Africa.\" The student pays you directly - \"Superprof is not involved in "
            "the payment process between tutors and students\" - by whatever the two of you "
            "agree, \"whether this is in cash, by bank transfer (EFT), or using another "
            "payment mechanism\", and they suggest Wise where a student is paying from "
            "abroad. No commission is taken: \"you will receive 100% of the lesson fee the "
            "student pays.\" The other side of that is no protection - nothing holds the "
            "money in escrow and Superprof will not chase a student who does not pay, so "
            "agree terms before the first lesson."
        ),
        signup_url="https://www.superprof.co.za/tutor/",
    ),
    dict(
        slug="upwork", name="Upwork",
        platform_category=CATEGORY_FREELANCE,
        domain="upwork.com", kind="platform", tier="B",
        difficulty="medium",
        description=(
            "General freelance marketplace spanning almost every skill category. You "
            "build a profile, buy \"Connects\" credits, and bid on client-posted jobs - "
            "some jobs invite qualified freelancers automatically instead."
        ),
        sa_quote=(
            "Upwork's own eligibility article names a short, specific list of places the "
            "platform is unavailable - Iran, North Korea, Cuba, the Crimea, Luhansk and "
            "Donetsk regions of Ukraine, and (since May 2022) Russia and Belarus. South "
            "Africa is not on it. Upwork separately publishes a South-Africa-specific VAT "
            "guide for freelancers, confirming it treats South Africa as a real operating "
            "market rather than an omission."
        ),
        evidence_urls=[
            "https://support.upwork.com/hc/en-us/articles/211067778-Who-s-eligible-to-join-and-use-Upwork",
            "https://support.upwork.com/hc/en-us/articles/15158822865427-South-Africa-VAT-for-freelancers",
        ],
        pay_note=(
            "Freelancer-set rates - no platform-wide figure. Upwork deducts its own "
            "service fee from earnings before payout; the exact rate depends on your plan "
            "and lifetime billings with each client, not independently confirmed this pass."
        ),
        payment_methods=(
            "Upwork's own support articles describe \"Direct to Local Bank\" transfers in "
            "your local currency, alongside PayPal and Payoneer (outside the US) - these "
            "titles come from Upwork's help center, but the pages themselves blocked a "
            "direct fetch, so this is not independently confirmed as available in South "
            "Africa specifically."
        ),
        signup_url="https://www.upwork.com/nx/signup",
    ),
    # Researched 2026-08-26. RemoExperts operates at rex.zone (legal entity
    # "Remoexperts Inc." per their Terms of Use) - NOT remoexperts.com.
    #
    # Reordered 2026-08-27 (Wellington). The evidence is unchanged; the order
    # is not. The quote used to OPEN with "RemoExperts never names South Africa
    # anywhere on its site", which is true but is the caveat, not the answer -
    # and it was the first line a South African read under the heading "Can a
    # South African join?". It now leads with the affirmative per-posting field
    # and keeps the caveat at the end.
    #
    # The strongest evidence is structured, not prose: every open posting
    # carries an "Available in" field reading "All Countries". Wellington
    # captured it 2026-08-27 (screencapture-rex-zone-open-opportunities-
    # 2026-08-27-10_22_45.pdf, in the repo root). That is an affirmative
    # inclusion statement, which is stronger than the Upwork precedent - there,
    # SA merely fails to appear on an exclusion list.
    #
    # Rule 1 still holds: everything below is quoted, nothing inferred, and the
    # fact that SA is never named by name is stated rather than papered over.
    dict(
        slug="remoexperts", name="RemoExperts",
        platform_category=CATEGORY_AI_TRAINING,
        domain="rex.zone", kind="platform", tier="B",
        difficulty="medium",
        description=(
            "AI-training platform (\"REX\", legal entity Remoexperts Inc.) where "
            "experts do LLM evaluation, annotation and similar project work. A "
            "bachelor's degree is required for all contributors, there is a one-shot "
            "entry exam with no retakes, and VPN use is prohibited. Pay is monthly."
        ),
        sa_quote=(
            "Every open posting on rex.zone carries an \"Available in\" field, and on "
            "each one it reads \"All Countries\" (checked 27 August 2026). Their FAQ "
            "puts it directly: \"Can I sign up if I am not in the US? Yes. REX welcomes "
            "talents globally unless restricted by the project.\" The homepage invites "
            "experts \"from any country, any time zone\", and the Terms of Use state "
            "that \"This Agreement applies to all users worldwide, regardless of "
            "nationality, place of residence, or payment method\" (section 2). The only "
            "geographic exclusion anywhere in their Terms is standard US-sanctions "
            "language, which does not affect South Africa. Note that RemoExperts "
            "publishes no supported-country list and never names South Africa "
            "specifically - the permission above is global rather than country-by-"
            "country."
        ),
        evidence_urls=[
            "https://www.rex.zone/faqs",
            "https://www.rex.zone/contact-us/terms-of-use",
            "https://www.rex.zone/open-opportunities/68cba7d19ab885c7b2b3cf47",
        ],
        pay_note=(
            "Their own postings state \"$30 - $65 USD per hour\" (Generalist AI Trainer) "
            "and \"USD $80 - 120/Day, dependent on actual skills and experience\" "
            "(Repo-based Code Annotator). The FAQ adds only that rates depend on project "
            "complexity, skill level, region and accuracy performance."
        ),
        payment_methods=(
            "Per their FAQ: \"REX currently supports: Stripe, Payoneer, Wise\", paid "
            "typically monthly."
        ),
        intake_note=(
            "Bachelor's degree required for every contributor; one entry exam with no "
            "retakes; persona identity verification; VPN use prohibited."
        ),
        signup_url="https://portal.rex.zone/signup",
    ),
    # Researched 2026-08-26 (subagent, primary sources). Braintrust CLEARS
    # Rule 1 outright: South Africa is named, verbatim, in their own
    # supported-countries list on their support site. Framing note recorded in
    # the quote: the list is their payment-country coverage, and it gates the
    # full job feed - unsupported countries are explicitly downgraded to
    # direct-pay-only roles. Their ToS restricted territories are US-sanctions
    # only; South Africa is not among them.
    dict(
        slug="braintrust", name="Braintrust",
        platform_category=CATEGORY_AI_TRAINING,
        domain="usebraintrust.com", kind="platform", tier="B",
        difficulty="medium",
        description=(
            "Talent network for AI training and consulting work - RLHF rating, data "
            "labelling, expert evaluation, red teaming, code review - alongside "
            "traditional freelance engineering and design roles. Zero fees for talent: "
            "clients pay Braintrust, you keep 100% of your rate. Payments weekly on "
            "AI-training work, net-30 invoicing on client contracts."
        ),
        sa_quote=(
            "Braintrust's support site publishes a supported-countries list for payouts "
            "that names South Africa under \"Middle East & Africa\": \"United Arab "
            "Emirates / Israel / South Africa / Egypt / Kenya\". Per the same page, \"If "
            "your country isn't currently supported, you can still use Braintrust and "
            "apply to jobs. However, your job feed will only show opportunities where "
            "clients can pay you directly\" - so supported-country status is what unlocks "
            "the full feed for South Africans. Their Terms restrict only sanctioned "
            "\"Restricted Territory\" persons (Cuba, Iran, North Korea, Syria, Crimea/"
            "Donetsk/Luhansk); South Africa is not among them."
        ),
        evidence_urls=[
            "https://support.usebraintrust.com/hc/en-us/articles/41239692662807-Where-does-Braintrust-send-payments",
            "https://www.usebraintrust.com/terms",
            "https://www.usebraintrust.com/ai-training",
        ],
        pay_note=(
            "Published on their own AI-training page: \"$20-200/hr\" overall - RLHF "
            "Rating $25-60, Data Labeling $20-45, Expert Evaluation $60-150, Prompt & "
            "Content Creation $35-80, Red Teaming $50-120, Code Review & Generation "
            "$75-200. Role examples on /join range from English Linguistics $10-30 to "
            "Staff ML Engineer $180-260. \"Keep 100% of your earnings\" - no talent fees."
        ),
        payment_methods=(
            "Per their support article: \"Braintrust sends payments through Wise and "
            "Stripe\" to bank accounts in supported countries. Invoiced contracts are "
            "net-30; fallback options described include a Wise multi-currency account "
            "or Payoneer account details."
        ),
        signup_url="https://app.usebraintrust.com/auth/sign_up/goals",
    ),
    # Researched 2026-08-26 (subagent, primary sources). Turing CLEARS Rule 1:
    # turing.com runs dedicated South Africa recruiting pages addressing
    # engineers located here, in their own words. No published rate card
    # exists anywhere (their own salary-review blog declines to publish
    # figures) - pay_note therefore records that honestly instead of
    # inventing a range.
    dict(
        slug="turing", name="Turing",
        platform_category=CATEGORY_DEVELOPER,
        domain="turing.com", kind="platform", tier="B",
        difficulty="hard",
        description=(
            "Vetted developer network matching remote engineers with US companies. "
            "You set your own expected rate at profile creation, work as an independent "
            "contractor, and manage your own taxes. Their South Africa pages pitch "
            "long-term roles with US companies paid in USD."
        ),
        sa_quote=(
            "From Turing's own South Africa recruiting page: \"If you're a seasoned "
            "software engineer based in South Africa, we at Turing are offering you the "
            "chance to build your dream career with a high-paying opportunity focused on "
            "your growth. Turing jobs offer you the flexibility to work from anywhere "
            "and pay you in US dollars.\" A companion page opens: \"Get the best software "
            "developer jobs in South Africa and accelerate your career while working "
            "with leading U.S. companies.\" Both carry live Apply CTAs."
        ),
        evidence_urls=[
            "https://www.turing.com/jobs/software-engineer-jobs-in-south-africa",
            "https://www.turing.com/jobs/software-developer-jobs-in-south-africa",
            "https://help.turing.com/articles/6582454854-what-if-i-haven-t-received-my-deel-contract-yet",
        ],
        pay_note=(
            "Not published. Turing states no rate card anywhere public - their own "
            "salary-review blog explicitly does \"not reveal actual Turing salaries\". "
            "Developers propose their own rate during signup and are paid in USD; the "
            "SA pages market \"high-paying\" roles with US companies without figures."
        ),
        payment_methods=(
            "Per their knowledge base, most talent is now paid direct to a bank account "
            "with invoices through the Developer Portal (\"Deel is not used for payments "
            "in this flow\"); some talent remains on Deel contracts, where payslips and "
            "payments sit inside Deel."
        ),
        intake_note=(
            "Pitched at experienced hires - \"seasoned software engineer\" is their own "
            "threshold wording - with a multi-step application including technical "
            "screening before matching. Selective by design."
        ),
        signup_url="https://developers.turing.com/signup",
    ),
]

ALLOWED_DIFFICULTY = {"easy", "medium", "hard"}


def validate():
    """The content floor is a hard gate, not a guideline."""
    problems = []
    for p in PLATFORMS:
        for field in ("slug", "name", "platform_category", "difficulty",
                      "description", "sa_quote", "pay_note", "signup_url"):
            if not (p.get(field) or "").strip():
                problems.append(f"{p.get('slug', '?')}: missing {field}")
        if p.get("difficulty") not in ALLOWED_DIFFICULTY:
            problems.append(f"{p['slug']}: bad difficulty {p.get('difficulty')!r}")
        if not (p.get("evidence_urls") or []):
            problems.append(f"{p['slug']}: no evidence_urls - RULE 1 needs a source URL")
    return problems


def main():
    dry = "--dry-run" in sys.argv

    problems = validate()
    if problems:
        print("FAIL: content floor not met, nothing written:")
        for p in problems:
            print("  -", p)
        sys.exit(1)

    db = sqlite3.connect(DB_PATH)
    cols = {r[1] for r in db.execute("PRAGMA table_info(companies)")}
    missing = [c for c in ("platform_category", "difficulty", "pay_note",
                           "signup_url", "verified_at", "sa_quote",
                           "intake_note") if c not in cols]
    if missing:
        print(f"FAIL: companies table is missing {missing}. Run the schema migration first.")
        sys.exit(1)

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
    updated = inserted = 0
    for p in PLATFORMS:
        row = db.execute("SELECT id, description, evidence_urls FROM companies WHERE slug=?",
                         (p["slug"],)).fetchone()
        if not row:
            # A platform found through research, not through a scraper, has no
            # company row to update - insert a bare one first, same pattern
            # backfill_tier.py already uses for TIER_A. 'kind' is required for a
            # new row (there is nothing to preserve); everything else below
            # fills in via the same UPDATE every other entry goes through.
            if not p.get("kind"):
                print(f"  SKIP {p['slug']}: no company row, and no kind given to create one")
                continue
            print(f"  INSERT {p['slug']:<16} kind={p['kind']} tier={p.get('tier', 'B')} (new row)")
            if not dry:
                db.execute("""INSERT INTO companies (slug, name, domain, kind, tier, created_at, updated_at)
                              VALUES (?,?,?,?,?,?,?)""",
                           (p["slug"], p["name"], p.get("domain"), p["kind"], p.get("tier", "B"),
                            now_iso, now_iso))
            row = db.execute("SELECT id, description, evidence_urls FROM companies WHERE slug=?",
                             (p["slug"],)).fetchone()
            if not row:  # dry-run: nothing was actually inserted, stop here
                continue
            inserted += 1

        # The eligibility quote belongs with the evidence, so the page can show
        # the sentence and the link that backs it.
        existing_ev = []
        if row[2]:
            try:
                existing_ev = json.loads(row[2])
            except (ValueError, TypeError):
                existing_ev = []
        ev = list(dict.fromkeys(list(existing_ev) + list(p["evidence_urls"])))

        print(f"  {p['slug']:<16} cat={p['platform_category']} diff={p['difficulty']} "
              f"desc={'set' if p['description'] else '-'} pay={'set' if p['pay_note'] else '-'}")
        if dry:
            continue

        db.execute("""
            UPDATE companies SET
                -- Only overwritten when THIS entry names one. The 16 entries
                -- above this batch never set kind/tier, so COALESCE(NULLIF(?,''),..)
                -- leaves them exactly as their original scrape/backfill_tier
                -- set them - this must never become a blanket "kind=platform"
                -- or it silently reclassifies every agency in the list too.
                kind               = COALESCE(NULLIF(?, ''), kind),
                tier               = COALESCE(NULLIF(?, ''), tier),
                platform_category = ?,
                difficulty        = ?,
                pay_note          = ?,
                signup_url        = ?,
                verified_at       = ?,
                description       = COALESCE(NULLIF(?, ''), description),
                sa_quote          = ?,
                intake_note       = COALESCE(NULLIF(?, ''), intake_note),
                -- Was hard-coded to 1. Prolific is the case that broke it: a
                -- platform can be worth listing and still NOT accept South
                -- African residents. Defaults to 1, set sa_accepted=0 to say
                -- otherwise. (build_site.py reads this column but currently
                -- renders nothing from it - do not rely on it to tell the
                -- reader anything; sa_quote is what the page shows.)
                sa_accepted       = ?,
                -- Same idea as sa_accepted, one door down: this platform DOES
                -- take South Africans, just not applications this week. NULL/1
                -- default to open so nothing already in the table regresses.
                intake_open       = ?,
                -- Supplied value WINS, as description does. It used to be
                -- COALESCE(payment_methods, ?), so existing text could never be
                -- corrected here - and Mercor's said rates "commonly run
                -- $65-$120/hr", a figure on no page of theirs. Researched text
                -- must be able to replace unresearched text. Passing None still
                -- preserves whatever is already there.
                payment_methods   = COALESCE(NULLIF(?, ''), payment_methods),
                evidence_urls     = ?,
                referral_url      = COALESCE(NULLIF(referral_url, ''), ?),
                domain            = COALESCE(NULLIF(domain, ''), ?),
                updated_at        = ?
            WHERE id = ?""",
            (p.get("kind"), p.get("tier"),
             p["platform_category"], p["difficulty"], p["pay_note"], p["signup_url"], now,
             p["description"], p["sa_quote"], p.get("intake_note"),
             1 if p.get("sa_accepted", 1) else 0,
             1 if p.get("intake_open", 1) else 0, p.get("payment_methods"),
             json.dumps(ev), p["signup_url"], p.get("domain"),
             datetime.now(timezone.utc).isoformat(timespec="seconds"), row[0]))
        updated += 1

    if not dry:
        db.commit()
    print(f"\n{'DRY RUN - ' if dry else ''}Inserted {inserted}, updated {updated} of {len(PLATFORMS)} platforms")
    db.close()


if __name__ == "__main__":
    main()
