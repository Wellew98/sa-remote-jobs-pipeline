"""Dump the curated tables of data/jobs.db to text SQL so git can version them.

data/jobs.db is a 13 MB binary blob -- committing it directly bloats history and
diffs to nothing useful. raw_jobs payloads are a scraper cache (re-derivable,
~11 MB) so the payload TEXT is excluded. What cannot be re-derived is the
normalised, human-curated layer: companies, jobs, and their join tables.

raw_jobs' IDENTITY AND HASH COLUMNS ARE DUMPED, with an empty payload.
Excluding the table entirely was what broke GitHub Actions. A cold start
rebuilt the DB with no raw_jobs at all, so every scraped row looked new: the
2026-08-24 run queued 837 normalisations, took over 90 minutes, hit
timeout-minutes and was cancelled - and because actions/cache only saves on a
job that finishes, the next run started cold too. It could never converge.

Carrying content_hash and normalised_hash costs a few hundred KB and lets a
rebuilt database skip everything already normalised. normalise_jobs.py selects
on `normalised_hash IS NULL OR normalised_hash != content_hash`, so a row whose
hashes match is never read and its empty payload never parsed. A genuinely
changed row gets its real payload rewritten by the scraper before use.
Dumping raw_jobs.id also keeps jobs.raw_job_id pointing at a real row.

Writes:
  data/schema.sql   full CREATE statements, all tables including raw_jobs
  data/curated.sql  INSERTs for the curated tables only

Restore (from the repo root, with no data/jobs.db present):
  python scripts/dump_db.py --restore
  then re-run the scrapers to refill raw_jobs.

ASCII-only output -- Task Scheduler runs this under a cp1252 console.
"""
import sqlite3
import sys
from pathlib import Path

# scripts/ is one level below the repo root, where data/ lives. This script
# was written when it sat at the root; moving it without moving this line is
# how it silently stopped being run.
DB = Path(__file__).resolve().parent.parent / "data" / "jobs.db"
OUT = DB.parent
CURATED = ["companies", "specialties", "jobs", "job_countries", "job_skills"]
# raw_jobs, minus the payload. Order matters only for readability.
# discovered_by added 2026-08-29: which search query first surfaced the row.
# It MUST be listed here or GitHub Actions' cold start (restore from
# data/curated.sql) silently drops the attribution and the query-yield history
# resets to nothing every time the cache misses. A column this file does not
# know about does not exist as far as a rebuilt database is concerned.
RAW_HASH_COLS = ["id", "source", "source_uid", "content_hash",
                 "normalised_hash", "url", "scraped_at", "discovered_by"]


def restore():
    """Rebuild data/jobs.db from the two text files. Refuses to overwrite an
    existing database - this is a recovery path, not a reset button."""
    if DB.exists():
        raise SystemExit("%s already exists. Move it aside first; this will "
                         "not overwrite a live database." % DB)
    for f in (OUT / "schema.sql", OUT / "curated.sql"):
        if not f.exists():
            raise SystemExit("missing %s" % f)
    conn = sqlite3.connect(DB)
    conn.executescript((OUT / "schema.sql").read_text(encoding="utf-8"))
    conn.executescript((OUT / "curated.sql").read_text(encoding="utf-8"))
    conn.commit()
    n = conn.execute("SELECT count(*) FROM jobs").fetchone()[0]
    has_raw = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                           "AND name='raw_jobs'").fetchone()
    raw = conn.execute("SELECT count(*) FROM raw_jobs").fetchone()[0] if has_raw else 0
    conn.close()
    print("Restored %s with %d jobs and %d raw_jobs hash rows (payloads empty - "
          "the scrapers refill those; already-normalised rows are skipped)."
          % (DB, n, raw))


def main():
    if "--restore" in sys.argv:
        return restore()
    conn = sqlite3.connect(DB)
    conn.text_factory = str

    schema = [
        row[0] + ";"
        for row in conn.execute(
            "SELECT sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY type DESC, name"
        )
    ]
    (OUT / "schema.sql").write_text("\n".join(schema) + "\n", encoding="utf-8")

    lines = ["PRAGMA foreign_keys=OFF;", "BEGIN TRANSACTION;"]
    counts = {}
    for table in CURATED:
        rows = 0
        cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]
        if not cols:
            print(f"  WARNING: table {table} not found, skipped")
            continue
        collist = ",".join(f'"{c}"' for c in cols)
        for row in conn.execute(f"SELECT {collist} FROM {table}"):
            vals = ",".join(_lit(v) for v in row)
            lines.append(f'INSERT INTO "{table}" ({collist}) VALUES ({vals});')
            rows += 1
        counts[table] = rows

    # raw_jobs: hashes only. payload is NOT NULL in the schema, so it is written
    # as an empty string - see the module docstring for why this table is here.
    have_raw = [r[1] for r in conn.execute("PRAGMA table_info(raw_jobs)")]
    if have_raw:
        cols = [c for c in RAW_HASH_COLS if c in have_raw]
        collist = ",".join(f'"{c}"' for c in cols + ["payload"])
        rows = 0
        # ONLY rows already normalised. The payload is written empty, so a row
        # is safe to dump exactly when nothing will ever read that payload -
        # which is true only when normalised_hash matches content_hash. Dumping
        # everything (the first cut of this, 2026-08-24) put 647 still-pending
        # rows into the restore with payload='', and normalise_jobs.py then hit
        # json.loads('') and killed the whole source's pass: ALX Africa died
        # that way on the first green Actions run. A pending row is better left
        # out entirely - absent from the dump, the scraper sees it as new and
        # stores the real payload.
        for row in conn.execute(
                "SELECT %s FROM raw_jobs WHERE normalised_hash IS NOT NULL "
                "AND normalised_hash = content_hash"
                % ",".join(f'"{c}"' for c in cols)):
            vals = ",".join(_lit(v) for v in row) + ",''"
            lines.append(f'INSERT INTO "raw_jobs" ({collist}) VALUES ({vals});')
            rows += 1
        counts["raw_jobs (normalised)"] = rows
        pending = conn.execute(
            "SELECT count(*) FROM raw_jobs WHERE normalised_hash IS NULL "
            "OR normalised_hash != content_hash").fetchone()[0]
        if pending:
            print("  %-16s %d rows omitted (still pending; the scrapers refill "
                  "them with real payloads)" % ("raw_jobs pending", pending))
    else:
        print("  WARNING: raw_jobs not found - a cold start will re-normalise everything")

    lines.append("COMMIT;")
    (OUT / "curated.sql").write_text("\n".join(lines) + "\n", encoding="utf-8")

    for table, n in counts.items():
        print(f"  {table:16} {n} rows")
    size = (OUT / "curated.sql").stat().st_size / 1_048_576
    print(f"Wrote data/schema.sql and data/curated.sql ({size:.1f} MB)")


def _lit(v):
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, bytes):
        return "X'" + v.hex() + "'"
    return "'" + str(v).replace("'", "''") + "'"


if __name__ == "__main__":
    main()
