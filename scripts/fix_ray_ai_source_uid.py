"""
fix_ray_ai_source_uid.py - one-off, idempotent repair for the source_uid bug
scrape_teamtailor_company.py had until 2026-08-27 (see identifier_value()
there): source_uid stored the whole stringified schema.org PropertyValue
dict instead of its .value, producing job slugs like
'...-ray-ai-{'@typ'. The already-published rows built under that bad
identity were never corrected when the scraper was fixed, and every
rescrape since then creates a NEW, correctly-identified row for the same
posting (same content_hash, different source_uid) instead of recognising it
as the job it already had - so left alone, the same posting eventually goes
live twice under two different URLs. Confirmed happening to RAY AI's board:
5 of its 6 postings now have both a broken published row and a clean
unpublished duplicate.

Filters on source_uid LIKE '{%' rather than hardcoding to RAY AI, so this
also catches any other company that ever ends up on
scrape_teamtailor_company.py's board with the same shape bug - there is only
one today (RAY AI), but the fix should not need rewriting for a second one.

For each broken row:
  - if a duplicate already exists (a rescrape under the fixed code already
    ran), adopt its slug/source_uid/raw_job_id and delete the duplicate -
    trusts the pipeline's own already-correct output rather than
    recomputing anything.
  - if no duplicate exists yet, reconstruct the correct identity from the
    job's own apply_url (never affected by the bug - it is scraped
    separately) using the same rule normalise_jobs.py uses for a fresh row.

Idempotent: a second run finds nothing left with a '{'-prefixed source_uid
and does nothing. Touches only identity columns (source_uid, slug,
raw_job_id) - never sa_eligibility, sa_evidence, description or pay.

Usage: python fix_ray_ai_source_uid.py [--dry-run]
ASCII-only prints - Windows console is cp1252.
"""
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")

BROKEN_RE = re.compile(r"^\{.*'value':\s*'(\d+)'")


def legacy_slugify(text):
    """Same rule as normalise_jobs.py's legacy_slugify() - kept identical on
    purpose so a freshly-reconstructed slug is byte-for-byte what the
    pipeline would have produced itself."""
    text = text.lower().strip()
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    text = re.sub(r'\s+', '-', text)
    text = re.sub(r'-+', '-', text)
    return text[:100].strip('-')


def main():
    dry = "--dry-run" in sys.argv
    db = sqlite3.connect(DB_PATH)

    broken = db.execute("""
        SELECT j.id, j.slug, j.source_uid, j.apply_url, j.title, j.company_id, c.slug
        FROM jobs j JOIN companies c ON j.company_id = c.id
        WHERE j.source_uid LIKE '{%'
    """).fetchall()

    if not broken:
        # NOT a reason to stop. `jobs` was repaired on 2026-08-27 while
        # raw_jobs was left poisoned, so "jobs is clean" is exactly the state
        # in which the raw_jobs repair below is the only thing left to do.
        # This early return used to skip it entirely.
        print("jobs: nothing to fix - no corrupted PropertyValue source_uid.")
        repair_raw_jobs(db, dry)
        db.close()
        return

    fixed = merged = skipped = 0
    for job_id, slug, source_uid, apply_url, title, company_id, company_slug in broken:
        m = BROKEN_RE.match(source_uid)
        if not m:
            print(f"  SKIP job {job_id} ({slug}): source_uid doesn't match the expected broken shape")
            skipped += 1
            continue
        correct_uid = m.group(1)

        dup = db.execute("""
            SELECT id, slug, raw_job_id FROM jobs
            WHERE company_id = ? AND source_uid = ? AND id != ?
        """, (company_id, correct_uid, job_id)).fetchone()

        if dup:
            dup_id, dup_slug, dup_raw_job_id = dup
            print(f"  MERGE job {job_id} ({title}): adopt {dup_slug!r} from duplicate {dup_id}, delete duplicate")
            if not dry:
                # Delete the duplicate FIRST - jobs.slug is UNIQUE, so
                # updating the old row onto dup_slug while dup_id still
                # holds it is an immediate constraint violation.
                db.execute("DELETE FROM jobs WHERE id=?", (dup_id,))
                db.execute("UPDATE jobs SET source_uid=?, slug=?, raw_job_id=? WHERE id=?",
                           (correct_uid, dup_slug, dup_raw_job_id, job_id))
            merged += 1
        else:
            # No rescrape under the fixed code has produced a duplicate yet -
            # reconstruct from apply_url, which the bug never touched.
            new_uid = apply_url.rsplit("/", 1)[-1].split("-", 1)[0] if apply_url else None
            if not (new_uid and new_uid.isdigit()):
                print(f"  SKIP job {job_id} ({slug}): could not recover a numeric id from apply_url {apply_url!r}")
                skipped += 1
                continue
            base = legacy_slugify(f"{title}-{company_slug}")
            new_slug = f"{base}-{new_uid[:6].lower()}"
            print(f"  FIX job {job_id} ({title}): {slug!r} -> {new_slug!r}")
            if not dry:
                db.execute("UPDATE jobs SET source_uid=?, slug=? WHERE id=?",
                           (new_uid, new_slug, job_id))
            fixed += 1

    if not dry:
        db.commit()
    print(f"\n{'DRY RUN - ' if dry else ''}Merged {merged}, fixed {fixed}, skipped {skipped} "
          f"of {len(broken)} broken row(s)")

    repair_raw_jobs(db, dry)
    db.close()


def repair_raw_jobs(db, dry):
    """The same bug, in raw_jobs - which the original pass never touched.

    Fixing only `jobs` left raw_jobs holding BOTH identities for each posting:
    the clean numeric uid written by the fixed scraper AND the old stringified
    dict. Measured 2026-08-30: 11 rows for RAY AI's 6 postings. Those extras
    are not harmless - a row nothing scrapes again never settles, so it counts
    against the normalisation backlog forever.

    Lossless by construction: a broken row is DELETED only when the clean row
    it duplicates already exists; otherwise it is re-pointed onto the recovered
    numeric id so the posting is kept.
    """
    rows = db.execute(
        "SELECT id, source, source_uid FROM raw_jobs WHERE source_uid LIKE '{%'").fetchall()
    if not rows:
        print("raw_jobs: nothing to repair.")
        return

    deleted = repointed = skipped = 0
    for raw_id, source, source_uid in rows:
        m = BROKEN_RE.match(source_uid)
        if not m:
            print(f"  SKIP raw_jobs {raw_id}: unexpected shape")
            skipped += 1
            continue
        correct_uid = m.group(1)
        clean = db.execute(
            "SELECT id FROM raw_jobs WHERE source=? AND source_uid=? AND id<>?",
            (source, correct_uid, raw_id)).fetchone()
        if clean:
            print(f"  DELETE raw_jobs {raw_id}: duplicate of clean row {clean[0]} ({correct_uid})")
            if not dry:
                db.execute("DELETE FROM raw_jobs WHERE id=?", (raw_id,))
            deleted += 1
        else:
            print(f"  REPOINT raw_jobs {raw_id}: -> {correct_uid} (no clean row exists; kept)")
            if not dry:
                db.execute("UPDATE raw_jobs SET source_uid=? WHERE id=?", (correct_uid, raw_id))
            repointed += 1

    # The bug retired live jobs, and repairing the identity does not bring them
    # back: the raw rows are unchanged, so normalise_jobs.py skips them and
    # is_published stays 0 - RAY AI's page would keep saying "None today".
    # Clear normalised_hash on the affected sources so the next normalise pass
    # re-reads the posting and re-derives eligibility ITSELF. Deliberately not
    # a hand-written UPDATE ... SET is_published=1: publication is a RULE 2
    # decision for the LLM to make from the posting text, not for a repair
    # script to assert. Costs one call per row (6 for RAY AI) and settles by
    # construction, so it cannot loop.
    # The attempt record is cleared with it. Clearing normalised_hash alone
    # would return the row to the queue and a park (added 2026-08-31) could
    # then hold it back out - a deliberate requeue has to mean a clean slate,
    # or this repair would run, report success and silently change nothing.
    sources = sorted({s for _, s, _ in rows})
    requeued = 0
    for source in sources:
        cur = db.execute(
            "UPDATE raw_jobs SET normalised_hash=NULL, normalise_attempts=0, "
            "normalise_attempt_hash=NULL, normalise_last_error=NULL "
            "WHERE source=?", (source,)) \
            if not dry else None
        n = cur.rowcount if cur else db.execute(
            "SELECT count(*) FROM raw_jobs WHERE source=?", (source,)).fetchone()[0]
        print(f"  REQUEUE {n} raw row(s) for source '{source}' -> normalise_jobs.py "
              f"will re-decide is_published")
        requeued += n

    if not dry:
        db.commit()
    print(f"{'DRY RUN - ' if dry else ''}raw_jobs: deleted {deleted} duplicate(s), "
          f"repointed {repointed}, skipped {skipped} of {len(rows)}; "
          f"requeued {requeued} row(s) for re-normalisation")


if __name__ == "__main__":
    main()
