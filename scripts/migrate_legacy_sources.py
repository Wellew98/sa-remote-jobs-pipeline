"""
migrate_legacy_sources.py - idempotent identity repair for the three companies
that never had a scraper.

THE PROBLEM
INFUSE, Lionbridge and 5CA reached the site as hand-inserted rows, long before
the per-company adapters existed. Their jobs.source strings - 'greenhouse.io/
infuse', 'lever.co/lionbridge', 'greenhouse.io/5ca' - match no scraper, so
nothing had re-confirmed them since 2026-08-11 and expire_jobs.py's 21-day
age-out would have removed all six around 2026-09-01. Wellington's call on
2026-08-29 was to adopt them into the daily run.

WHY A MIGRATION IS NEEDED AT ALL
Registering the adapters is not enough. normalise_jobs.py identifies a posting
by (source, source_uid), and these six rows carry SYNTHETIC 16-hex-char
source_uids ('8de51184a90193eb') from that old import, with no backing raw_jobs
row whatsoever. The adapters use the ATS's own id instead - Greenhouse's numeric
job id, Lever's posting UUID - so without this migration each scraper would
INSERT a parallel row for a posting the site already publishes: the same job
live twice, at two URLs, until the older one aged out. That is the RAY AI
duplicate shape (see fix_ray_ai_source_uid.py), deliberately not repeated.

WHAT IT DOES
Re-points each row's (source, source_uid) onto the scheme its new adapter uses,
recovering the real id from the job's own apply_url - which was never synthetic
and is checkable by eye against the live board. jobs.slug is deliberately NOT
touched, and normalise_jobs.py's UPDATE branch does not touch it either, so
every live URL stays exactly where it is. No redirects needed.

Idempotent: once migrated, no row matches a legacy source and the script is a
no-op. Safe to leave in the nightly pipeline forever.

Usage: python migrate_legacy_sources.py [--dry-run]
ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")

# legacy source -> (new source, ordered regexes tried against apply_url).
# Each regex is written against a real stored URL, not guessed:
#   INFUSE      https://job-boards.greenhouse.io/infuse/jobs/4720451005
#   5CA         https://jobs.5ca.com/jobs?gh_jid=4938308101
#   Lionbridge  https://jobs.eu.lever.co/lionbridge/4b1006af-d0f0-...-55257561d297
MIGRATIONS = {
    "greenhouse.io/infuse": ("greenhouse_infuse", [r"/jobs/(\d+)", r"gh_jid=(\d+)"]),
    "greenhouse.io/5ca":    ("greenhouse_5ca",    [r"gh_jid=(\d+)", r"/jobs/(\d+)"]),
    "lever.co/lionbridge":  ("lever_lionbridge",
                             [r"/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-"
                              r"[0-9a-f]{4}-[0-9a-f]{12})"]),
}


def recover_uid(apply_url, patterns):
    for pat in patterns:
        m = re.search(pat, apply_url or "", re.I)
        if m:
            return m.group(1)
    return None


def main():
    dry = "--dry-run" in sys.argv
    db = sqlite3.connect(DB_PATH)

    rows = db.execute(
        "SELECT id, source, source_uid, slug, apply_url, title FROM jobs "
        "WHERE source IN (%s)" % ",".join("?" * len(MIGRATIONS)),
        tuple(MIGRATIONS)).fetchall()

    if not rows:
        print("Nothing to migrate - no rows on a legacy source.")
        db.close()
        return 0

    migrated = skipped = collided = 0
    for job_id, source, source_uid, slug, apply_url, title in rows:
        new_source, patterns = MIGRATIONS[source]
        new_uid = recover_uid(apply_url, patterns)
        if not new_uid:
            print("  SKIP job %d (%s): no id recoverable from apply_url %r"
                  % (job_id, slug[:40], (apply_url or "")[:70]))
            skipped += 1
            continue

        # Another row already holding this identity means the two rows are the
        # same posting (Lionbridge stores its General Application twice, once
        # with an /apply suffix). Migrate one, leave the other on its legacy
        # source to age out - claiming the identity twice would make
        # normalise_jobs.py's lookup ambiguous.
        taken = db.execute(
            "SELECT id FROM jobs WHERE source=? AND source_uid=? AND id!=?",
            (new_source, new_uid, job_id)).fetchone()
        if taken:
            print("  COLLIDE job %d (%s): identity %s/%s already held by job %d "
                  "- left on legacy source to age out"
                  % (job_id, title[:38], new_source, new_uid, taken[0]))
            collided += 1
            continue

        print("  MIGRATE job %d (%s): %s/%s -> %s/%s"
              % (job_id, title[:38], source, str(source_uid)[:12], new_source, new_uid))
        if not dry:
            # slug deliberately untouched - the live URL must not move.
            db.execute("UPDATE jobs SET source=?, source_uid=? WHERE id=?",
                       (new_source, new_uid, job_id))
        migrated += 1

    if not dry:
        db.commit()
    print("\n%sMigrated %d, collided %d, skipped %d of %d legacy row(s)"
          % ("DRY RUN - " if dry else "", migrated, collided, skipped, len(rows)))
    db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
