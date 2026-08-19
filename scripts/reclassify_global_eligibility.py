"""
reclassify_global_eligibility.py — one-time (rerunnable) re-check of
jobs.sa_eligibility='global' rows that have suspiciously thin sa_evidence
(<=3 words) against their ORIGINAL raw_jobs payload.

Why this exists (OPEN TASKS 1, Fix 2 in CLAUDE.md): 59 published 'global'
jobs rest on <=3 words of evidence; 26 of those literally contain "South
Africa" in the evidence and look mislabeled (should be 'explicit'). But per
RULE 1, eligibility may ONLY be set by an LLM verifying a real verbatim quote
from the source text — never by a keyword patch. Investigation found nearly
all of those 26 rows have NO real source text behind them at all: they come
from curated payloads (raw_jobs.payload keys like 'desc'/'title' only, no
'description' field) inserted directly by one-off scripts that bypassed
normalise_jobs.py entirely (see scrape_mercor.py). Re-running an LLM against
a boilerplate one-liner and calling the result "verified" would be LLM
theater, not a real RULE 1 check — so this script only reconsiders rows
where raw_jobs.payload actually has a substantive 'description' field
(>150 chars), which structurally excludes the curated rows without
hardcoding a company list. It is expected to find few or no changes today;
its value is being correct and rerunnable once real source data exists for
more of the curated companies (see scrape_greenhouse_company.py etc.).

Reuses normalise_jobs.py's real SYSTEM_PROMPT and validate() DIRECTLY
(imported, not copied) so this can never drift from RULE 1's wording.

Never touches workplace_type — that's backfill_workplace_type.py's job.

Usage: python scripts/reclassify_global_eligibility.py [--limit N] [--dry-run] [--all]
  --all also reconsiders unpublished 'global' rows (default: published only).
ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import json, sqlite3, os, sys, argparse

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(SCRIPTS)
DB_PATH = os.path.join(BASE, "data", "jobs.db")
sys.path.insert(0, SCRIPTS)

from normalise_jobs import SYSTEM_PROMPT, call_deepseek, validate  # never fork RULE 1's wording


def load_env():
    env_path = os.path.join(BASE, ".env")
    if os.path.exists(env_path):
        for line in open(env_path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def build_posting_text(raw_data):
    """Same shape normalise_jobs.py's _normalise_one uses, rebuilt from the
    ORIGINAL raw payload (not the DB's post-normalisation description) so
    re-verification checks the real source, not our own prior output."""
    title = raw_data.get("title", "")
    desc = raw_data.get("description", "")
    reqs = raw_data.get("requirementsSection") or raw_data.get("requirements", "")
    dept = raw_data.get("department", [])
    if isinstance(dept, str):
        dept = [dept]
    location = raw_data.get("location", {}) or {}
    country = location.get("countryName") or location.get("country", "")
    city = location.get("city", "")
    remote = raw_data.get("remote", None)
    workplace = str(raw_data.get("workplace", "")).lower()
    emp_type = raw_data.get("employmentType") or raw_data.get("employment_type", "")
    published = raw_data.get("published") or raw_data.get("publishedOn", "")

    return f"""TITLE: {title}
DEPARTMENT: {', '.join(dept) if dept else 'Not specified'}
LOCATION: {city}, {country} ({'Remote' if remote else workplace or 'Not specified'})
EMPLOYMENT TYPE: {emp_type or 'Not specified'}
PUBLISHED: {published}

DESCRIPTION:
{desc}

REQUIREMENTS:
{reqs}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--all", action="store_true", help="also reconsider unpublished global rows")
    args = ap.parse_args()

    load_env()
    if not os.environ.get("DEEPSEEK_API_KEY"):
        print("FAIL: DEEPSEEK_API_KEY not set (checked .env)")
        sys.exit(1)
    import normalise_jobs
    normalise_jobs.API_KEY = os.environ["DEEPSEEK_API_KEY"]

    db = sqlite3.connect(DB_PATH)
    where = "j.sa_eligibility='global'" if args.all else "j.sa_eligibility='global' AND j.is_published=1"
    rows = db.execute(f"""
        SELECT j.id, j.sa_eligibility, j.sa_evidence, j.workplace_type, j.is_published,
               c.blocked, rj.payload
        FROM jobs j
        JOIN companies c ON c.id = j.company_id
        LEFT JOIN raw_jobs rj ON rj.id = j.raw_job_id
        WHERE {where}
    """).fetchall()

    candidates = []
    for jid, elig, evidence, wtype, is_pub, blocked, payload in rows:
        if not payload:
            continue
        try:
            raw_data = json.loads(payload)
        except json.JSONDecodeError:
            continue
        if len(raw_data.get("description") or "") <= 150:
            continue  # curated/boilerplate payload, no real source text to re-verify
        candidates.append((jid, evidence, wtype, is_pub, blocked, raw_data))

    if args.limit:
        candidates = candidates[:args.limit]

    print(f"Found {len(rows)} sa_eligibility='global' rows {'(all)' if args.all else '(published only)'}; "
          f"{len(candidates)} have a real source description (>150 chars) worth re-verifying "
          f"{'DRY-RUN' if args.dry_run else ''}...")

    changed = 0
    unchanged = 0
    errors = 0
    diffs = []

    for jid, old_evidence, wtype, old_is_pub, blocked, raw_data in candidates:
        posting_text = build_posting_text(raw_data)
        content, usage, error = call_deepseek(posting_text)
        if error:
            print(f"  [{jid}] ERROR: {error}")
            errors += 1
            continue
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            print(f"  [{jid}] JSON parse error: {content[:100]}")
            errors += 1
            continue

        ok, reason = validate(parsed, posting_text)
        if not ok:
            print(f"  [{jid}] Validation failed, keeping existing value: {reason[:100]}")
            errors += 1
            continue

        new_elig = parsed["sa_eligibility"]
        new_evidence = parsed.get("sa_evidence") or ""

        if new_elig == "global" and new_evidence.strip() == (old_evidence or "").strip():
            unchanged += 1
            continue

        eligible = new_elig in ("explicit", "global")
        new_is_pub = 1 if (eligible and wtype == "remote" and not blocked) else 0

        diffs.append((jid, "global", new_elig, old_evidence, new_evidence, old_is_pub, new_is_pub))
        changed += 1
        if not args.dry_run:
            db.execute(
                "UPDATE jobs SET sa_eligibility=?, sa_evidence=?, is_published=? WHERE id=?",
                (new_elig, new_evidence, new_is_pub, jid))

    if not args.dry_run:
        db.commit()

    print(f"\n{'='*60}")
    print(f"RECLASSIFICATION {'DRY-RUN ' if args.dry_run else ''}COMPLETE")
    print(f"  Candidates checked: {len(candidates)}  Changed: {changed}  "
          f"Unchanged: {unchanged}  Errors: {errors}")
    if diffs:
        print("\n  Changes:")
        for jid, old_e, new_e, old_ev, new_ev, old_p, new_p in diffs:
            print(f"    [{jid}] {old_e} -> {new_e}  is_published {old_p} -> {new_p}")
            print(f"        old evidence: {(old_ev or '')[:80]!r}")
            print(f"        new evidence: {new_ev[:80]!r}")

    dist = db.execute("SELECT sa_eligibility, COUNT(*) FROM jobs WHERE is_published=1 GROUP BY 1").fetchall()
    print(f"\n  Post-run published sa_eligibility distribution: {dict(dist)}")
    db.close()


if __name__ == "__main__":
    main()
