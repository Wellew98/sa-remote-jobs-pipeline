"""
dedupe_jobs.py - safety net for the Workable-search duplicate problem.

scrape_workable_search.py can return the same job under multiple IDs
(reposts per region/team - see CLAUDE.md "Known data quirks"). Left
unchecked, that surfaces as N identical cards on one company's page.

This does NOT delete anything. For each (company_id, normalised title)
group of currently-published jobs, it keeps exactly one row published -
preferring the longest description (most complete source), tie-broken by
earliest first_seen_at - and sets is_published=0 on the rest. Unpublished
duplicates stay in the DB and can be re-published by hand if this ever
picks the wrong one.

Usage:  python dedupe_jobs.py [--dry-run]
ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import sqlite3, sys, os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "jobs.db")


def main():
    dry = "--dry-run" in sys.argv
    db = sqlite3.connect(DB_PATH)
    cur = db.cursor()

    cur.execute("""
        SELECT company_id, LOWER(TRIM(title)) AS norm_title, COUNT(*) AS c
        FROM jobs
        WHERE is_published = 1 AND company_id IS NOT NULL
        GROUP BY company_id, norm_title
        HAVING c > 1
    """)
    groups = cur.fetchall()

    if not groups:
        print("No duplicate published jobs found.")
        return

    total_unpublished = 0
    for company_id, norm_title, count in groups:
        cur.execute("""
            SELECT id, title, LENGTH(description) AS dlen, first_seen_at
            FROM jobs
            WHERE is_published = 1 AND company_id = ? AND LOWER(TRIM(title)) = ?
            ORDER BY dlen DESC, first_seen_at ASC
        """, (company_id, norm_title))
        rows = cur.fetchall()
        keep = rows[0]
        drop = rows[1:]
        print(f"company_id={company_id} title={rows[0][1]!r}: {count} copies, "
              f"keeping id={keep[0]}, unpublishing {[r[0] for r in drop]}")
        if not dry:
            for r in drop:
                cur.execute("UPDATE jobs SET is_published = 0 WHERE id = ?", (r[0],))
        total_unpublished += len(drop)

    if dry:
        print(f"\n--dry-run: would unpublish {total_unpublished} duplicate rows")
    else:
        db.commit()
        print(f"\nUnpublished {total_unpublished} duplicate rows across {len(groups)} groups")

    db.close()


if __name__ == "__main__":
    main()
