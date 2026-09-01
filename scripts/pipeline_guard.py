"""pipeline_guard.py — stop a bad fetch from emptying the site.

THE FAILURE THIS EXISTS TO PREVENT
Nine scrapers end with the same block: take the ids the API just returned, and
unpublish every stored job whose id is not among them. With a healthy fetch that
is correct. With a fetch that returns 200 and an empty list - a changed API
shape, a silent auth wall, an endpoint that moved - it unpublishes the entire
source. Somewhere is 427 jobs, 54% of the site, and its tRPC endpoint is
undocumented and unauthenticated. It can change shape any day.

Every advisor consulted when the pipeline was designed raised this, and the
codebase had no guard. (That transcript, Datapipelines.md, was retired on
2026-09-01; the conclusion is the part worth keeping.)

WHAT IT DOES
guard_unpublish() refuses to act when the fetch looks wrong rather than small:
  - nothing came back at all
  - the fetch is far below this source's recent norm
  - the removal would take out a large share of what is published
On refusal nothing changes and the run is marked degraded. Yesterday's data
beats no data - a stale listing disappoints, an empty site destroys trust.

It is deliberately NOT clever. No statistics beyond a median, no learning. A
guard you cannot reason about at 3am is not a guard.

ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import os
import sqlite3
from datetime import datetime, timezone

# A fetch smaller than this share of the recent norm is treated as broken.
MIN_FRACTION_OF_MEDIAN = 0.40
# A single run may not unpublish more than this share of a source's live jobs.
MAX_UNPUBLISH_FRACTION = 0.40
# Below this many published jobs, proportions are meaningless - a source with
# 3 jobs legitimately loses 2. Small sources are allowed to move freely.
SMALL_SOURCE_FLOOR = 8
# How many past runs form the "recent norm".
MEDIAN_WINDOW = 7


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_id():
    """One id shared by every source in a single pipeline pass, so a run can be
    read as a whole. update_pipeline.py sets it; a scraper run by hand gets its
    own."""
    return os.environ.get("PIPELINE_RUN_ID") or now_iso()


def _has_table(db, name):
    return db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone() is not None


def start_run(db, source):
    """Open an ingest_runs row. Returns its id, or None if unmigrated."""
    if not _has_table(db, "ingest_runs"):
        return None
    cur = db.execute(
        "INSERT INTO ingest_runs (run_id, source, started_at, status) VALUES (?,?,?,?)",
        (run_id(), source, now_iso(), "running"))
    db.commit()
    return cur.lastrowid


def finish_run(db, row_id, status="ok", fetched=0, stored=0, unchanged=0,
               unpublished=0, note=None):
    if row_id is None:
        return
    db.execute("""UPDATE ingest_runs SET finished_at=?, status=?, fetched=?,
                  stored=?, unchanged=?, unpublished=?, note=? WHERE id=?""",
               (now_iso(), status, fetched, stored, unchanged, unpublished,
                note, row_id))
    db.commit()


def recent_median_fetch(db, source, window=MEDIAN_WINDOW):
    """Median `fetched` over this source's last successful runs, or None."""
    if not _has_table(db, "ingest_runs"):
        return None
    rows = [r[0] for r in db.execute(
        """SELECT fetched FROM ingest_runs
           WHERE source=? AND status IN ('ok','degraded') AND fetched > 0
           ORDER BY started_at DESC LIMIT ?""", (source, window))]
    if not rows:
        return None
    rows.sort()
    return rows[len(rows) // 2]


def mark_seen(db, source, live_uids):
    """Stamp last_seen_at on every job the source still lists.

    Scrapers skip rows whose content_hash is unchanged, so before this
    last_seen_at only moved when a posting CHANGED - it was a change log
    wearing a freshness label, and expire_jobs.py cannot work against that.
    """
    if not live_uids:
        return 0
    stamp = now_iso()
    n = 0
    for uid in live_uids:
        cur = db.execute(
            "UPDATE jobs SET last_seen_at=? WHERE source=? AND source_uid=?",
            (stamp, source, str(uid)))
        n += cur.rowcount
    db.commit()
    return n


def record_run(db, source, fetched=0, stored=0, unchanged=0, unpublished=0,
               status="ok", note=None):
    """Write one finished ingest_runs row. Safe on an unmigrated database."""
    if not _has_table(db, "ingest_runs"):
        return
    stamp = now_iso()
    # If a board refused SARemoteJobsBot and we fell back to a browser string,
    # say so here. Every scraper reaches ingest_runs through this function, so
    # this is the one place that cannot be forgotten - and a silent downgrade
    # is exactly the kind of thing that is only ever noticed years later.
    try:
        import http_client
        ua = http_client.ua_note()
    except Exception:
        ua = None
    if ua:
        note = "%s; %s" % (note, ua) if note else ua

    db.execute("""INSERT INTO ingest_runs
        (run_id, source, started_at, finished_at, fetched, stored, unchanged,
         unpublished, status, note) VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (run_id(), source, stamp, stamp, fetched, stored, unchanged,
         unpublished, status, note))
    db.commit()


def guard_unpublish(db, source, live_uids, fetched_count, stored=0,
                    unchanged=0, apply=True):
    """Unpublish jobs the source no longer lists - unless the fetch looks broken.

    Also writes the ingest_runs row for this source. Logging lives here rather
    than in each scraper because every scraper already calls this exactly once,
    at the end, knowing every number worth recording - and eight hand-wired call
    sites is eight chances to forget one.

    Returns (unpublished_count, status, note). status is 'ok' or 'degraded'.
    On 'degraded' NOTHING is unpublished and the caller should surface the note.
    """
    def done(n, status, note):
        record_run(db, source, fetched=fetched_count, stored=stored,
                   unchanged=unchanged, unpublished=(n if status == "ok" else 0),
                   status=status, note=note)
        return n, status, note
    live = {str(u) for u in live_uids if u is not None}

    published = [r[0] for r in db.execute(
        "SELECT source_uid FROM jobs WHERE source=? AND is_published=1", (source,))]
    n_pub = len(published)
    missing = [u for u in published if u not in live]

    # 1. Nothing came back. Never a legitimate reason to empty a source.
    if fetched_count == 0:
        return done(0, "degraded",
                    "fetch returned 0 rows; refused to unpublish %d live job(s)" % n_pub)

    # 2. Far below this source's recent norm - a partial or broken fetch.
    med = recent_median_fetch(db, source)
    if med and fetched_count < med * MIN_FRACTION_OF_MEDIAN:
        return done(0, "degraded",
                    "fetch of %d is under %d%% of the %d-run median (%d); refused "
                    "to unpublish %d job(s)"
                    % (fetched_count, int(MIN_FRACTION_OF_MEDIAN * 100),
                       MEDIAN_WINDOW, med, len(missing)))

    # 3. Would remove too much at once. Skipped for genuinely small sources,
    #    where losing 2 of 3 jobs is ordinary rather than alarming.
    if n_pub >= SMALL_SOURCE_FLOOR and missing:
        share = len(missing) / float(n_pub)
        if share > MAX_UNPUBLISH_FRACTION:
            return done(0, "degraded",
                        "would unpublish %d of %d (%.0f%%), over the %.0f%% "
                        "ceiling; refused"
                        % (len(missing), n_pub, share * 100,
                           MAX_UNPUBLISH_FRACTION * 100))

    if not apply or not missing:
        return done(len(missing), "ok", None)

    for uid in missing:
        db.execute(
            "UPDATE jobs SET is_published=0 WHERE source=? AND source_uid=? "
            "AND is_published=1", (source, uid))
    db.commit()
    return done(len(missing), "ok", None)
