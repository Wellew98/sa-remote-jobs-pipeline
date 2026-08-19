"""
backfill_tier.py — one-time (idempotent) migration: add companies.tier and
populate it from COMPANIES_TIER_A.md's Round 1-4 research, NOT from `kind`
or job count.

Wellington's correction (2026-08-19): Tier A is his hand-curated list
(Remote hiring comps.md), individually verified — not something to infer
from what happens to already have live jobs in the DB.

Tier A: the explicit slug list below (VERIFIED / VERIFIED WITH CAVEAT in
COMPANIES_TIER_A.md Rounds 1-4). New rows are inserted with description +
evidence_urls + referral_url where not already present; existing rows
(VirtuHire, Scalesource, SupportYourApp) are enriched, not overwritten
blindly — COALESCE keeps any existing non-empty description.

Tier B: existing kind='platform' rows (the AI-training/freelance platform
grouping Wellington asked to keep separate).

Tier C: everything else (default).

Safe to re-run: uses ON CONFLICT(slug) DO UPDATE, and only ever adds a tier
label — never removes a company or a job.

Usage: python scripts/backfill_tier.py [--dry-run]
ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import json, sqlite3, sys, os
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")

# Each entry: slug, name, domain, kind, description, evidence_urls (list),
# referral_url (real candidate application route, never a client sales page),
# payment_methods (only when directly evidenced - never invented).
TIER_A = [
    dict(
        slug="virtuhire", name="VirtuHire", domain="virtuhire.com", kind="agency",
        referral_url="https://apply.workable.com/virtuhire/",
        evidence_urls=["https://virtuhire.com/about", "https://virtuhire.com/roles",
                        "https://apply.workable.com/virtuhire/"],
        payment_methods=None,
    ),
    dict(
        slug="ray-ai", name="RAY AI", domain="getray.ai", kind="agency",
        description=(
            "Berlin-based agency placing full-time AI-literate executive assistants "
            "with founders, VCs and operators in the US and Europe, recruiting from "
            "Africa, South America and Asia. Their own careers page lists South Africa "
            "explicitly on 3 of 4 open tracks, first on every track that has openings "
            "(19 SA-eligible roles at time of research). Clients are charged EUR2,520-3,000/month "
            "per assistant; what the assistant is paid is not published."
        ),
        referral_url="https://getray.ai/careers",
        evidence_urls=["https://getray.ai/careers", "https://getray.ai/careers/executive-support",
                        "https://getray.ai/careers/technical-assistants",
                        "https://getray.ai/careers/ray-ai-operations"],
        payment_methods=None,
    ),
    dict(
        slug="somewhere", name="Somewhere", domain="somewhere.com", kind="agency",
        description=(
            "US recruitment firm (formerly Support Shepherd) placing remote staff with "
            "US companies via an EOR model. Runs a dedicated South Africa hiring page - "
            "one of only three country-specific pages. Their own words: \"You can hire "
            "amazing full-time remote employees for around $18,000 USD per year in South "
            "Africa.\" Caveat: Somewhere also posts on PNet, so their listings must never "
            "carry a hidden-from-SA-boards badge."
        ),
        referral_url="https://somewhere.com/candidates",
        evidence_urls=["https://somewhere.com/hire-in/south-africa", "https://somewhere.com/candidates"],
        payment_methods=None,
    ),
    dict(
        slug="globaltize", name="Globaltize", domain="globaltize.com", kind="agency",
        description=(
            "Global EOR/recruitment platform. Own regional page, verbatim: \"You pay in "
            "USD. We convert and deliver ZAR directly to your hire's South African bank "
            "account every pay cycle, on schedule, with full records.\" No live public job "
            "board right now (Workable board exists, zero jobs) - a company profile, not "
            "yet a jobs source."
        ),
        referral_url="https://globaltize.com/careers",
        evidence_urls=["https://globaltize.com/regions-guide/south-africa/hire-virtual-assistants-in-cape-town",
                        "https://globaltize.com/careers"],
        payment_methods="Client pays in USD; Globaltize converts and pays the SA hire in ZAR directly to their SA bank account (their own description).",
    ),
    dict(
        slug="hire-hangar", name="Hire Hangar", domain="hirehangar.com", kind="agency",
        description=(
            "US (Sacramento) staffing intermediary. Static careers copy says \"US-based "
            "companies only\" but that describes their clients, not candidates - their live "
            "Ashby board shows 72 of 102 open roles explicitly located in South Africa "
            "(Cape Town/Johannesburg), across Data Analyst, Account Executive, SDR, "
            "UI/UX Designer, Recruiter, Customer Success and more."
        ),
        referral_url="https://jobs.ashbyhq.com/hirehangar",
        evidence_urls=["https://jobs.ashbyhq.com/hirehangar"],
        payment_methods=None,
    ),
    dict(
        slug="hire-overseas", name="Hire Overseas", domain=None, kind="agency",
        description=(
            "Staffing intermediary running a public Workable board. Of 384 total live "
            "postings, 72 explicitly list South Africa as the country, across 64 distinct "
            "titles (Account Manager, AI Engineer, Executive Assistant, Chief of Staff, "
            "Financial Analyst, Sales Development Rep, Senior Bookkeeper and more)."
        ),
        referral_url="https://jobs.workable.com/company/cvRB9R7vtuSYbz8sUcfYEC/jobs-at-hire-overseas?location=south+africa",
        evidence_urls=["https://jobs.workable.com/company/cvRB9R7vtuSYbz8sUcfYEC/jobs-at-hire-overseas?location=south+africa"],
        payment_methods=None,
    ),
    dict(
        slug="scalesource", name="Scalesource", domain="scalesource.com", kind="agency",
        description=(
            "US remote-staffing intermediary. Own board copy: \"Grow your team with "
            "ScaleSource... a full time remote team member that's actually on your team... "
            "for 75% less cost.\" Of 159 job/location entries on their Workable board, 15 "
            "explicitly list South Africa (Gauteng) - Accounting Specialist, Executive "
            "Assistant, Customer Support Specialist and more."
        ),
        referral_url="https://apply.workable.com/scalesource-1/?lng=en#jobs",
        evidence_urls=["https://apply.workable.com/scalesource-1/?lng=en#jobs"],
        payment_methods=None,
    ),
    dict(
        slug="welo-data", name="Welo Data (WeloGlobal)", domain="weloglobal.com", kind="employer",
        description=(
            "Direct employer, AI-training-data company. Runs two live postings on their "
            "Lever board targeted specifically at South African language talent: "
            "\"Shape the Future of AI - Afrikaans Talent Hub\" and \"...Zulu Talent Hub,\" "
            "both listing South Africa as a filterable location, not an inferred worldwide catch-all."
        ),
        referral_url="https://jobs.lever.co/weloglobal?department=Welo%20Data%20-%20AI%20Services&location=South%20Africa",
        evidence_urls=["https://jobs.lever.co/weloglobal?department=Welo%20Data%20-%20AI%20Services&location=South%20Africa"],
        payment_methods=None,
    ),
    dict(
        slug="appen", name="Appen", domain="appen.com", kind="employer",
        description=(
            "Australian data-for-AI company (20+ years, 170+ countries). Crowd/gig work runs "
            "through their CrowdGen brand on a public Lever board. SA-titled postings found: "
            "\"Data Labeling Specialist - South Africa\" ($5/hr) and \"Audio Transcriptionist "
            "(Afrikaans)\" (~$5.50/hr, requires SA residency) - casual/gig hours, not full-time, "
            "but genuinely forex-paid and SA-eligible at source."
        ),
        referral_url="https://jobs.lever.co/appen",
        evidence_urls=["https://jobs.lever.co/appen", "https://www.appen.com/careers"],
        payment_methods="USD, paid per hour/unit for crowd/gig work (own postings, ~$5-5.50/hr).",
    ),
    dict(
        slug="telus-digital", name="TELUS Digital", domain="telusdigital.com", kind="employer",
        description=(
            "Canadian BPO/CX/AI-data company (78,000+ staff, 33 countries), runs a global "
            "\"AI Community\" crowd platform. Job titles are country-tagged, e.g. \"Media "
            "Search Analyst - South Africa (English language)\" and \"Personalized Internet "
            "Assessor - South Africa (Zulu Language)\", requiring SA residency (1-5 years "
            "depending on role). Confirmed via a live mirror - TELUS's own domain blocked "
            "direct fetches (403); a first-party re-check is still owed."
        ),
        referral_url="https://jobs.telusdigital.com/search/jobs/in/country/south-africa",
        evidence_urls=["https://jobs.telusdigital.com/search/jobs/in/country/south-africa",
                        "https://jobs.pricesinsouthafrica.co.za/job/telus-digital-work-from-home-south-africa-job-vacancies/"],
        payment_methods=None,
    ),
    dict(
        slug="cherry-assistant", name="Cherry Assistant", domain="cherryassistant.com", kind="agency",
        description=(
            "US staffing firm placing VAs across admin/support/sales/ops. Own careers page: "
            "\"Cherry Assistant supports South Africa and the Philippines across managed "
            "hire, direct placement, and custom enterprise hiring.\" Pay shown in rand with "
            "USD equivalent alongside on live listings (e.g. R7,100-R12,700 / ~$430-774). "
            "States they charge candidates no fees to apply. Caveat: confirm a currently-open "
            "role before publishing a live job - the sampled listing was closed."
        ),
        referral_url="https://www.cherryassistant.com/jobs",
        evidence_urls=["https://www.cherryassistant.com/roles", "https://www.cherryassistant.com/jobs"],
        payment_methods="ZAR quoted with USD equivalent shown per listing (own board).",
    ),
    dict(
        slug="hiresava", name="HireSava", domain="hiresava.com", kind="agency",
        description=(
            "SA-exclusive talent marketplace, sister platform to Cherry Assistant (same "
            "founders). \"Profiles are from South Africa only.\" Launched late 2025 to help "
            "international SMBs hire South African virtual assistants directly. Caveat: no "
            "pay figures confirmed on the live pages fetched - a referenced cost guide "
            "exists but wasn't reachable."
        ),
        referral_url="https://www.hiresava.com/jobs",
        evidence_urls=["https://www.hiresava.com/jobs", "https://www.hiresava.com/why-hiresava"],
        payment_methods=None,
    ),
    dict(
        slug="staff-scout", name="Staff Scout", domain="staffscout.com", kind="agency",
        description=(
            "US legal-staffing agency placing remote legal assistants, paralegals and "
            "bookkeepers with US law firms. Own site never names South Africa by name, but "
            "three separate SA-city-specific postings (Johannesburg, Pretoria, Cape Town) "
            "are confirmed via Glassdoor mirrors. Pay plausibly USD given the US client base, "
            "but unconfirmed - evidence is third-party, re-verify if a first-party SA posting surfaces."
        ),
        referral_url="https://wkf.ms/3zSrNwR",
        evidence_urls=["https://staffscout.com/"],
        payment_methods=None,
    ),
    dict(
        slug="supportyourapp", name="SupportYourApp", domain="supportyourapp.com", kind="agency",
        description=(
            "\"Support as a Service\" company (technical/customer support, CX, data "
            "annotation), Eastern-Europe-founded, US-registered, 30+ countries served. "
            "Current careers copy does not name South Africa, but a still-cached Workable "
            "listing confirms historical SA hiring (\"(South Africa) Technical Support "
            "Consultant\", Cape Town) - now expired. Caveat: no currently-open SA req found; "
            "monitor their Workable board before claiming they're currently hiring in SA."
        ),
        referral_url="https://apply.workable.com/supportyourapp/",
        evidence_urls=["https://supportyourapp.com/career/", "https://apply.workable.com/supportyourapp/"],
        payment_methods=None,
    ),
]

TIER_A_SLUGS = {c["slug"] for c in TIER_A}


def ensure_columns(db):
    cols = {r[1] for r in db.execute("PRAGMA table_info(companies)")}
    if "tier" not in cols:
        db.execute("ALTER TABLE companies ADD COLUMN tier TEXT")
        print("Added companies.tier")
    db.commit()


def main():
    dry = "--dry-run" in sys.argv
    db = sqlite3.connect(DB_PATH)
    ensure_columns(db)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    inserted = updated = 0

    for c in TIER_A:
        row = db.execute("SELECT id, description, evidence_urls, referral_url, domain, payment_methods "
                          "FROM companies WHERE slug=?", (c["slug"],)).fetchone()
        evidence_json = json.dumps(c.get("evidence_urls") or [])
        desc = c.get("description")  # None for VirtuHire - keep its existing description untouched
        if row:
            cid, old_desc, old_evid, old_ref, old_domain, old_pay = row
            new_desc = old_desc if (old_desc and old_desc.strip()) else desc
            new_evid = old_evid if (old_evid and old_evid.strip() and old_evid != "[]") else evidence_json
            new_ref = old_ref if (old_ref and old_ref.strip()) else c.get("referral_url")
            new_domain = old_domain if (old_domain and old_domain.strip()) else c.get("domain")
            new_pay = old_pay if (old_pay and old_pay.strip()) else c.get("payment_methods")
            if not dry:
                db.execute("""UPDATE companies SET tier='A', name=?, domain=COALESCE(?, domain),
                              kind=?, description=?, evidence_urls=?, referral_url=?,
                              payment_methods=?, updated_at=? WHERE id=?""",
                           (c["name"], new_domain, c["kind"], new_desc, new_evid, new_ref,
                            new_pay, now_iso, cid))
            updated += 1
            print(f"  UPDATE  {c['slug']:24s} tier=A (existing row id={cid})")
        else:
            if not dry:
                db.execute("""INSERT INTO companies
                    (slug, name, domain, kind, tier, description, evidence_urls,
                     referral_url, payment_methods, created_at, updated_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (c["slug"], c["name"], c.get("domain"), c["kind"], "A",
                     c.get("description"), evidence_json, c.get("referral_url"),
                     c.get("payment_methods"), now_iso, now_iso))
            inserted += 1
            print(f"  INSERT  {c['slug']:24s} tier=A (new row)")

    # Tier B: existing kind='platform' companies - the AI-training/freelance
    # platform grouping Wellington asked to keep visually separate.
    if not dry:
        db.execute("UPDATE companies SET tier='B' WHERE kind='platform' AND slug NOT IN (%s)" %
                   ",".join("?" * len(TIER_A_SLUGS)), tuple(TIER_A_SLUGS))
    b_count = db.execute("SELECT COUNT(*) FROM companies WHERE kind='platform' AND slug NOT IN (%s)" %
                         ",".join("?" * len(TIER_A_SLUGS)), tuple(TIER_A_SLUGS)).fetchone()[0]
    print(f"  Tier B (platform, AI-training/freelance): {b_count} companies")

    # Tier C: everything else still NULL, default.
    if not dry:
        db.execute("UPDATE companies SET tier='C' WHERE tier IS NULL")
    c_count = db.execute("SELECT COUNT(*) FROM companies WHERE tier IS NULL OR tier='C'").fetchone()[0]
    print(f"  Tier C (default, unresearched): {c_count} companies")

    if not dry:
        db.commit()

    print(f"\n{'DRY-RUN ' if dry else ''}Tier A: {len(TIER_A)} companies ({inserted} inserted, {updated} updated)")
    tier_dist = db.execute("SELECT tier, COUNT(*) FROM companies GROUP BY tier").fetchall()
    print("Final tier distribution:", dict(tier_dist))
    db.close()


if __name__ == "__main__":
    main()
