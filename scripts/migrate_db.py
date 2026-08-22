"""migrate_db.py — idempotent schema migrations for data/jobs.db.

Run it as often as you like; every step checks before it acts. It exists because
the pipeline is moving to GitHub Actions, where a run may start from a database
rebuilt by dump_db.py --restore. A restore must produce a schema the current code
can read, and ad-hoc ALTERs typed into a console do not survive that.

Usage:
  python migrate_db.py            apply anything outstanding
  python migrate_db.py --dry-run  say what would change, touch nothing

ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import os
import sqlite3
import sys

DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                  "data", "jobs.db")


def cols(db, table):
    return {r[1] for r in db.execute("PRAGMA table_info(%s)" % table)}


def tables(db):
    return {r[0] for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}


def indexes(db):
    return {r[0] for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type='index'")}


def main():
    dry = "--dry-run" in sys.argv
    if not os.path.exists(DB):
        raise SystemExit("No database at %s" % DB)
    db = sqlite3.connect(DB)
    done = []

    def do(label, sql, params=()):
        done.append(label)
        if dry:
            print("  WOULD: %s" % label)
            return
        db.execute(sql, params)
        print("  DID:   %s" % label)

    print("Migrating %s%s" % (DB, "  [DRY RUN]" if dry else ""))

    jc = cols(db, "jobs")

    # --- A1: provenance on the curated row itself -------------------------
    # jobs.source was only reachable by joining raw_jobs, which curated.sql
    # excludes. A restore therefore lost every job's provenance AND renumbered
    # raw_job_id, so the normaliser's "WHERE raw_job_id=?" lookup would miss and
    # duplicate all 788 rows. These two columns are what make a restore correct.
    if "source" not in jc:
        do("add jobs.source", "ALTER TABLE jobs ADD COLUMN source TEXT")
    if "source_uid" not in jc:
        do("add jobs.source_uid", "ALTER TABLE jobs ADD COLUMN source_uid TEXT")

    # --- G1: how eligibility was established ------------------------------
    # 'quote'          a sentence in the posting body
    # 'location_field' the employer's structured ATS location field
    # Wellington's call: both are acceptable evidence, but the site must stop
    # presenting the second as if it were a quote.
    if "evidence_basis" not in jc:
        do("add jobs.evidence_basis",
           "ALTER TABLE jobs ADD COLUMN evidence_basis TEXT")

    # --- C1: link-gate verdict history ------------------------------------
    # The gate checks every apply URL each build and throws the answer away, so
    # link_status is NULL on 708 of 788 rows. Counting consecutive dead verdicts
    # is what lets a job be unpublished on the SECOND 404, not a one-off blip.
    if "link_dead_streak" not in jc:
        do("add jobs.link_dead_streak",
           "ALTER TABLE jobs ADD COLUMN link_dead_streak INTEGER DEFAULT 0")

    # --- H1: why a job stopped being published ----------------------------
    # NULL for a job that was never published in the first place. Set to a
    # reason string when a job that WAS live comes down.
    #
    # This exists because build_site.py has to answer one question at build
    # time: does this unpublished job need a 301, or did its URL never exist?
    # "is_published = 0" cannot tell those apart. Today 456 platform jobs are
    # unpublished while only 39 were ever live - Mercor alone was scraped 353
    # times and published twice. Redirecting all 456 would emit 912 rules for
    # URLs Google has never seen, against a Cloudflare ceiling of 2,000 static
    # redirects that the site is already 874 into.
    if "retired_reason" not in jc:
        do("add jobs.retired_reason",
           "ALTER TABLE jobs ADD COLUMN retired_reason TEXT")
    if "retired_at" not in jc:
        do("add jobs.retired_at", "ALTER TABLE jobs ADD COLUMN retired_at TEXT")

    if "idx_jobs_source_uid" not in indexes(db):
        do("index jobs(source, source_uid)",
           "CREATE INDEX idx_jobs_source_uid ON jobs(source, source_uid)")

    # --- A2: the run log --------------------------------------------------
    if "ingest_runs" not in tables(db):
        do("create ingest_runs", """
            CREATE TABLE ingest_runs (
              id INTEGER PRIMARY KEY,
              run_id TEXT NOT NULL,
              source TEXT NOT NULL,
              started_at TEXT NOT NULL,
              finished_at TEXT,
              fetched INTEGER DEFAULT 0,
              stored INTEGER DEFAULT 0,
              unchanged INTEGER DEFAULT 0,
              unpublished INTEGER DEFAULT 0,
              status TEXT NOT NULL DEFAULT 'ok',
              note TEXT
            )""")
        do("index ingest_runs(source, started_at)",
           "CREATE INDEX idx_ingest_runs_source ON ingest_runs(source, started_at)")

    # --- A3: backfill provenance from the join that still exists ----------
    if not dry:
        db.commit()
    # In a dry run the column may not exist yet, so there is nothing to count.
    have_source = "source" in cols(db, "jobs")
    missing = db.execute(
        "SELECT COUNT(*) FROM jobs WHERE source IS NULL AND raw_job_id IS NOT NULL"
    ).fetchone()[0] if have_source else db.execute(
        "SELECT COUNT(*) FROM jobs WHERE raw_job_id IS NOT NULL").fetchone()[0]
    if missing:
        do("backfill source/source_uid on %d rows" % missing, """
            UPDATE jobs SET
              source     = (SELECT r.source     FROM raw_jobs r WHERE r.id = jobs.raw_job_id),
              source_uid = (SELECT r.source_uid FROM raw_jobs r WHERE r.id = jobs.raw_job_id)
            WHERE source IS NULL AND raw_job_id IS NOT NULL""")

    if not dry:
        db.commit()

    if not done:
        print("  nothing to do - schema is current")

    # Report, never assume.
    n_all = db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    if "source" in cols(db, "jobs"):
        n_src = db.execute(
            "SELECT COUNT(*) FROM jobs WHERE source IS NOT NULL").fetchone()[0]
        print("")
        print("jobs with provenance: %d / %d   (no source: %d)"
              % (n_src, n_all, n_all - n_src))
    else:
        print("")
        print("jobs: %d  (provenance columns not created yet)" % n_all)
    db.close()


if __name__ == "__main__":
    main()
