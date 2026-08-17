"""Dump the curated tables of data/jobs.db to text SQL so git can version them.

data/jobs.db is a 13 MB binary blob -- committing it directly bloats history and
diffs to nothing useful. raw_jobs is a scraper cache (re-derivable, ~11 MB of
payloads) so it is excluded. What cannot be re-derived is the DeepSeek-normalised,
human-curated layer: companies, jobs, and their join tables. Those go to text.

Writes:
  data/schema.sql   full CREATE statements, all tables including raw_jobs
  data/curated.sql  INSERTs for the curated tables only

Restore:
  python -c "import sqlite3;c=sqlite3.connect('data/jobs.db');
             c.executescript(open('data/schema.sql').read());
             c.executescript(open('data/curated.sql').read())"
  then re-run the scrapers to refill raw_jobs.

ASCII-only output -- Task Scheduler runs this under a cp1252 console.
"""
import sqlite3
from pathlib import Path

DB = Path(__file__).parent / "data" / "jobs.db"
OUT = DB.parent
CURATED = ["companies", "specialties", "jobs", "job_countries", "job_skills"]


def main():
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
