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

    # --- When this row's CONTENT last changed (2026-09-02) -----------------
    # The sitemap's per-URL lastmod needs a date that only moves when the page
    # actually changes. It read last_seen_at, which cannot do that job:
    # mark_seen() stamps last_seen_at every night a scraper still finds the
    # posting listed, so 1,078 of 1,115 published rows carry yesterday's date
    # and 1,228 of 1,275 sitemap URLs claimed to have changed last night. That
    # is the failure the 2026-08-25 "fix" (lastmod off the build clock, onto
    # last_seen_at) believed it had closed - it swapped one always-today value
    # for another. last_seen_at is a LIVENESS stamp and expire_jobs.py needs it
    # to stay one; this is the change log it was mistaken for.
    #
    # NULL on every pre-existing row and deliberately NOT backfilled: we have
    # no record of when those rows last changed, and build_site.py falls back
    # to posted_at then first_seen_at, which is the honest answer for a row
    # whose content has never been observed changing. Inventing a date here
    # would be inventing exactly the signal this column exists to make real.
    #
    # normalise_jobs.py writes it, and only when the normalised values differ
    # from what is already stored - not merely because a row was re-processed.
    # No dump_db.py change: jobs is in CURATED and dumped from PRAGMA
    # table_info, so a new column carries across a cold start on its own
    # (RAW_HASH_COLS is a hand-list for raw_jobs only).
    if "content_changed_at" not in jc:
        do("add jobs.content_changed_at",
           "ALTER TABLE jobs ADD COLUMN content_changed_at TEXT")

    if "idx_jobs_source_uid" not in indexes(db):
        do("index jobs(source, source_uid)",
           "CREATE INDEX idx_jobs_source_uid ON jobs(source, source_uid)")

    # --- Which search query first surfaced a row (2026-08-29) --------------
    # The five phrases in scrape_workable_search.py are the site's discovery
    # engine - 61 of the 74 companies with listings came from them and have no
    # board scraper of their own - yet nothing recorded which phrase found what,
    # so the list could never be tuned on evidence. Deliberately a COLUMN, not a
    # payload field: content_hash is taken over the payload alone, so this marks
    # no existing row as changed and cannot trigger a mass re-normalise.
    # NULL on every pre-existing row; there is nothing to backfill it from.
    # Also listed in dump_db.py's RAW_HASH_COLS, or a cold start would drop it.
    if "raw_jobs" in tables(db) and "discovered_by" not in cols(db, "raw_jobs"):
        do("add raw_jobs.discovered_by",
           "ALTER TABLE raw_jobs ADD COLUMN discovered_by TEXT")

    # --- Normalisation attempt bookkeeping (2026-08-31) -------------------
    # A rejected row was indistinguishable from one never tried.
    # normalise_jobs.py stamps normalised_hash only on success; the reject path
    # wrote nothing at all, and the pending SELECT had no ORDER BY - so SQLite
    # returned rows in UNIQUE(source, source_uid) index order and
    # `raw_rows[:limit]` handed the SAME failing rows to the model first, every
    # night, for ever. Proven in CI, not inferred: 12efd992, 36a0a1fd,
    # 3773dfaf, 8083188 and 8083207 were each rejected on 08-29 AND again on
    # 08-30, and the run's reject count went 15 -> 20 as the pile grew. Left
    # alone the pile reaches NORMALISE_LIMIT and the run spends its entire
    # budget re-failing the same rows while the log still says "Attempted: 250".
    #
    # normalise_attempt_hash is what makes parking safe: attempts are counted
    # AGAINST one specific content_hash, so an edited posting is new material
    # and gets a clean slate automatically - no scraper needs to know this
    # exists. normalise_attempts = -1 is the prefilter's own park, kept
    # distinct from a failure count because no LLM call was ever spent on it.
    #
    # Columns, never payload fields: content_hash is taken over the payload
    # alone, so a new payload key marks all ~2,900 rows changed and recreates
    # the 08-22->08-24 re-normalise deadlock (the discovered_by reasoning).
    # All three are in dump_db.py's RAW_HASH_COLS or a cold start loses them.
    rjc = cols(db, "raw_jobs") if "raw_jobs" in tables(db) else set()
    if rjc and "normalise_attempts" not in rjc:
        do("add raw_jobs.normalise_attempts",
           "ALTER TABLE raw_jobs ADD COLUMN normalise_attempts INTEGER NOT NULL DEFAULT 0")
    if rjc and "normalise_attempt_hash" not in rjc:
        do("add raw_jobs.normalise_attempt_hash",
           "ALTER TABLE raw_jobs ADD COLUMN normalise_attempt_hash TEXT")
    if rjc and "normalise_last_error" not in rjc:
        do("add raw_jobs.normalise_last_error",
           "ALTER TABLE raw_jobs ADD COLUMN normalise_last_error TEXT")

    # --- H2: the platform pulse -------------------------------------------
    # Platforms get a page, not a job feed, so the page needs a live signal
    # that the platform is actually running. platform_pulse.py writes these.
    #
    # open_roles_audience is the field that stops this lying. A platform's
    # public board is usually its OWN staff hiring - AfterQuery's Ashby board
    # is "Chief of Staff", "Growth Associate" - not the contributor gigs a
    # reader joins the platform to do. Vetto's board is the opposite: every
    # posting is an expert gig. Printing one number for both would tell a
    # reader there are 28 openings for them when there are none.
    cc = cols(db, "companies")
    if "open_roles_count" not in cc:
        do("add companies.open_roles_count",
           "ALTER TABLE companies ADD COLUMN open_roles_count INTEGER")
    if "open_roles_audience" not in cc:
        do("add companies.open_roles_audience",
           "ALTER TABLE companies ADD COLUMN open_roles_audience TEXT")
    if "open_roles_note" not in cc:
        do("add companies.open_roles_note",
           "ALTER TABLE companies ADD COLUMN open_roles_note TEXT")
    if "open_roles_checked_at" not in cc:
        do("add companies.open_roles_checked_at",
           "ALTER TABLE companies ADD COLUMN open_roles_checked_at TEXT")

    # --- H4: the real intake, not the generic label -----------------------
    # "How hard is it to get in?" rendered a string derived from difficulty
    # alone - "Expect a screening or vetting step" - which is true of almost
    # any employer and tells a reader nothing. intake_note holds the platform's
    # actual process in its own words. NULL falls back to the generic line.
    if "intake_note" not in cols(db, "companies"):
        do("add companies.intake_note",
           "ALTER TABLE companies ADD COLUMN intake_note TEXT")

    # --- H5: a platform can accept South Africans and still be shut right now -
    # sa_accepted already covers the permanent "no" (Prolific). Way With Words
    # is a different case: eligible, real pay, real payout rail - but its own
    # site says "we won't be accepting any new applications" today. Without
    # this flag the sidebar kept printing an active "Sign up on X" button over
    # a form that was not accepting sign-ups, caught only by screenshotting the
    # built page. NULL/1 means open; 0 means the CTA must say so instead of
    # implying a route in that is not there today.
    if "intake_open" not in cols(db, "companies"):
        do("add companies.intake_open",
           "ALTER TABLE companies ADD COLUMN intake_open INTEGER")

    # --- H3: widen companies.kind to allow 'board' ------------------------
    # HireSava is a job board: its own listings carry a "Cherry Assistant"
    # company badge against roles from a company we already list directly.
    # Calling it an Agency told the reader it finds work for them. There was no
    # kind that fit, and CHECK(kind IN (...)) refused anything else - so the
    # table is rebuilt, which is the only way SQLite changes a CHECK.
    #
    # Safe here specifically: companies has no triggers, no views and one
    # implicit index (UNIQUE slug), all of which the rebuild recreates. Columns
    # are read from the live table rather than listed, so this does not go stale
    # the next time a column is added.
    ddl = db.execute("SELECT sql FROM sqlite_master WHERE type='table' "
                     "AND name='companies'").fetchone()
    if ddl and "'board'" not in ddl[0]:
        names = [r[1] for r in db.execute("PRAGMA table_info(companies)")]
        new_ddl = ddl[0].replace(
            "CHECK(kind IN ('platform','employer','agency'))",
            "CHECK(kind IN ('platform','employer','agency','board'))"
        ).replace("CREATE TABLE companies", "CREATE TABLE companies_new", 1)
        if new_ddl == ddl[0]:
            print("  WARN: companies.kind CHECK not in the expected form - skipped")
        else:
            cols_csv = ", ".join('"%s"' % n for n in names)
            do("widen companies.kind CHECK to allow 'board'", "SELECT 1")
            if not dry:
                db.execute("PRAGMA foreign_keys=OFF")
                db.execute(new_ddl)
                db.execute("INSERT INTO companies_new (%s) SELECT %s FROM companies"
                           % (cols_csv, cols_csv))
                db.execute("DROP TABLE companies")
                db.execute("ALTER TABLE companies_new RENAME TO companies")
                db.commit()
                db.execute("PRAGMA foreign_keys=ON")
                n = db.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
                print("         rebuilt, %d companies preserved" % n)

    # --- Plain-language pay/money leads (2026-09-01) -----------------------
    # content.md's M-1: the evidence-first voice that makes the "What it
    # pays" and "How the money reaches you" blocks trustworthy is also what
    # makes them dense - Somewhere's own pay_note runs to hedges like "likely
    # an annual figure mislabelled as monthly - check the listing itself".
    # "Can a South African join?" and "How hard is it to get in?" don't need
    # a stored column: their bottom line is derived at build time straight
    # from sa_accepted/intake_open/difficulty, which is already what gates
    # what those blocks show, so there is no new fact to get wrong. Pay and
    # payment-rail text is free-form prose with no such structure to derive
    # from - it needs an actual compressed sentence, written per company
    # against its own pay_note/payment_methods, not synthesised from a
    # template. NULL means "no lead yet"; the block renders exactly as before.
    if "pay_bottom_line" not in cols(db, "companies"):
        do("add companies.pay_bottom_line",
           "ALTER TABLE companies ADD COLUMN pay_bottom_line TEXT")
    if "money_bottom_line" not in cols(db, "companies"):
        do("add companies.money_bottom_line",
           "ALTER TABLE companies ADD COLUMN money_bottom_line TEXT")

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
