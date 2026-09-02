"""expire_jobs.py — unpublish jobs no source will confirm are still open.

WHY
A job board's whole promise is that the listings are real. Two ways a job goes
stale here:
  1. Its source still runs, and the job vanished from the board. The scrapers
     handle that directly (see pipeline_guard.guard_unpublish).
  2. NOTHING re-checks it. 42 published jobs came from a one-off hand import on
     2026-08-11 - micro1, Braintrust, Lionbridge, Turing, Ethos, AfterQuery,
     5CA, Infuse - and no scraper exists for any of them. They have sat on the
     site ever since with nothing confirming they exist.

Case 2 is what this handles: if no source has re-observed a job in MAX_AGE_DAYS,
stop publishing it. "We checked" has to mean something.

THE CASCADE GUARD
A source whose most recent run is degraded or failed is SKIPPED entirely. If
Somewhere's endpoint breaks for three weeks, its 427 jobs must not quietly age
out because a scraper is broken - that would turn one outage into an empty site.
Broken scraper and closed job are different things and must not look the same.

Usage:
  python expire_jobs.py --dry-run     always do this first
  python expire_jobs.py
  python expire_jobs.py --days 30

ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import argparse
import os
import sqlite3
from datetime import datetime, timedelta, timezone

DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                  "data", "jobs.db")
MAX_AGE_DAYS = 21


def degraded_sources(db):
    """Sources whose most recent ingest_runs row is not 'ok'."""
    has = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                     "AND name='ingest_runs'").fetchone()
    if not has:
        return set()
    rows = db.execute("""
        SELECT source, status FROM ingest_runs r
        WHERE started_at = (SELECT MAX(started_at) FROM ingest_runs r2
                            WHERE r2.source = r.source)
    """).fetchall()
    return {s for s, st in rows if st not in ("ok", "running")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=MAX_AGE_DAYS)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    cutoff = (datetime.now(timezone.utc) - timedelta(days=args.days)
              ).strftime("%Y-%m-%dT%H:%M:%SZ")

    skip = degraded_sources(db)
    print("Expiring published jobs unseen since %s (%d days)%s"
          % (cutoff[:10], args.days, "  [DRY RUN]" if args.dry_run else ""))
    if skip:
        print("Skipping degraded sources (broken scraper != closed job): %s"
              % ", ".join(sorted(skip)))

    rows = db.execute("""
        SELECT id, source, title, last_seen_at FROM jobs
        WHERE is_published = 1 AND last_seen_at < ?
        ORDER BY source, last_seen_at
    """, (cutoff,)).fetchall()

    by_source = {}
    for r in rows:
        by_source.setdefault(r["source"] or "(none)", []).append(r)

    expired = kept = 0
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print("")
    print("  %-26s %7s  %s" % ("source", "expiring", "oldest last_seen"))
    for source in sorted(by_source):
        group = by_source[source]
        if source in skip:
            kept += len(group)
            print("  %-26s %7s  %s   SKIPPED (degraded)"
                  % (source[:26], len(group), group[0]["last_seen_at"][:10]))
            continue
        print("  %-26s %7d  %s" % (source[:26], len(group),
                                   group[0]["last_seen_at"][:10]))
        if not args.dry_run:
            # retired_at / content_changed_at: a job coming off the board
            # changes every page that listed it, and the sitemap's lastmod
            # cannot see that from the rows it still renders - the row is
            # gone from them. retired_REASON stays NULL: that column records
            # a human decision and drives build_site.py's 301 logic, which
            # an automatic age-out must not enter.
            db.executemany("""UPDATE jobs SET is_published = 0, retired_at = ?,
                              content_changed_at = ? WHERE id = ?""",
                           [(stamp, stamp, r["id"]) for r in group])
        expired += len(group)

    if not args.dry_run:
        db.commit()

    total = db.execute("SELECT COUNT(*) FROM jobs WHERE is_published=1").fetchone()[0]
    print("")
    print("  %s %d job(s); %d held back on degraded sources."
          % ("Would expire" if args.dry_run else "Expired", expired, kept))
    print("  Published now: %d%s" % (total, " (unchanged - dry run)" if args.dry_run else ""))
    db.close()


if __name__ == "__main__":
    main()
