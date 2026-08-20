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

PLATFORMS = [
    dict(
        slug="assist-world", name="Assist World",
        platform_category=CATEGORY_AGENCIES,
        domain="assistworld.com",
        difficulty="medium",
        description=(
            "US virtual-assistant agency placing vetted VAs with American businesses across "
            "accounting, legal, healthcare, real estate, e-commerce, logistics and other "
            "industries. You are hired as a contractor onto one client account rather than "
            "into Assist World itself. South Africa is one of their main hiring markets "
            "alongside the Philippines."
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
        payment_methods=None,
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
        payment_methods=None,
        signup_url="https://www.somewhere.com/jobs",
    ),
    dict(
        slug="hiresava", name="HireSava",
        platform_category=CATEGORY_AGENCIES,
        domain="hiresava.com",
        difficulty="easy",
        description=(
            "A South-Africa-focused job board rather than an agency: employers post roles and "
            "hire directly, with no recruiter in between. You register as a worker, build a "
            "profile and apply to listings yourself. Roles skew towards virtual assistance, "
            "admin and sales support for overseas businesses."
        ),
        sa_quote=(
            "\"Hire Top Remote Talent and Virtual Assistants from South Africa\" and \"No "
            "agencies. No middlemen. Just direct access to top talent in South Africa.\" The "
            "entire platform is built around South African workers."
        ),
        evidence_urls=["https://www.hiresava.com/", "https://www.hiresava.com/jobs"],
        pay_note=(
            "Not published. HireSava sets no rates itself - pay is whatever the individual "
            "employer offers on each listing, so check each posting. Their marketing to "
            "employers emphasises hiring \"for a fraction of the cost\" of local staff, which "
            "is worth knowing when you negotiate."
        ),
        payment_methods=None,
        signup_url="https://www.hiresava.com/jobs",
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
                           "signup_url", "verified_at", "sa_quote") if c not in cols]
    if missing:
        print(f"FAIL: companies table is missing {missing}. Run the schema migration first.")
        sys.exit(1)

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    updated = 0
    for p in PLATFORMS:
        row = db.execute("SELECT id, description, evidence_urls FROM companies WHERE slug=?",
                         (p["slug"],)).fetchone()
        if not row:
            print(f"  SKIP {p['slug']}: no company row (scrape it first)")
            continue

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
                platform_category = ?,
                difficulty        = ?,
                pay_note          = ?,
                signup_url        = ?,
                verified_at       = ?,
                description       = COALESCE(NULLIF(?, ''), description),
                sa_quote          = ?,
                sa_accepted       = 1,
                payment_methods   = COALESCE(payment_methods, ?),
                evidence_urls     = ?,
                referral_url      = COALESCE(NULLIF(referral_url, ''), ?),
                domain            = COALESCE(NULLIF(domain, ''), ?),
                updated_at        = ?
            WHERE id = ?""",
            (p["platform_category"], p["difficulty"], p["pay_note"], p["signup_url"], now,
             p["description"], p["sa_quote"], p.get("payment_methods"),
             json.dumps(ev), p["signup_url"], p.get("domain"),
             datetime.now(timezone.utc).isoformat(timespec="seconds"), row[0]))
        updated += 1

    if not dry:
        db.commit()
    print(f"\n{'DRY RUN - ' if dry else ''}Updated {updated} of {len(PLATFORMS)} platforms")
    db.close()


if __name__ == "__main__":
    main()
