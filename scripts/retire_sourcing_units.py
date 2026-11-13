"""One-off: unpublish the Somewhere Sourcing Unit listings (Tier 2, 2026-08-26).

Wellington's decision: unpublish all SU listings. They are talent-pool entries,
not client vacancies - Somewhere's own API carries `isSourcingUnit: true` on
them. 88 are currently published as ordinary jobs (10.7% of the board),
including "SU - Chief Executive Officer".

Method constraints (from the working brief, each paid for once already):
  - NEVER match on the "SU - " title prefix: BDR - / CFO - prefixes are real
    titles in the same column, and title-matching mis-retires ~1 genuine
    vacancy per plan.md's 470-of-471 finding.
  - NEVER add isSourcingUnit to scrape_somewhere.py's adapter and re-scrape:
    the adapter dict is what content_hash covers, so every one of ~1,735
    Somewhere rows would look changed and re-normalise (~2.8h, exhausts the
    Gemini free tier - the exact 08-22..08-24 deadlock).
  - The safe path is this one-off script: fetch the board directly, collect
    source_uids where isSourcingUnit is true, retire published jobs matching
    those uids via retired_reason='sourcing_unit' (which normalise_jobs.py
    already respects on any re-scrape).

Usage:
    python scripts/retire_sourcing_units.py --apply   # write
    python scripts/retire_sourcing_units.py           # report only

ASCII-only prints (cp1252 rule).
"""

import json
import ssl
import sqlite3
import sys
import time
import urllib.parse as up
import urllib.request
from datetime import datetime, timezone

ROOT = r"C:\Users\DELL\OneDrive\Desktop\Jobs Board"
DB_PATH = ROOT + r"\data\jobs.db"

API = ("https://salarycalculator.somewheretypingtest.com"
       "/api/trpc/job.list?input=")
PAGE_SIZE = 10
MAX_PAGES = 250
SOURCE = "somewhere"

_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE


def fetch_page(cursor):
    payload = {"json": {
        "query": "",
        "industries": [],
        "isSourcingUnit": True,     # server-side filter - the whole point
        "countries": [],
        "otherCountry": None,
        "cursor": cursor,
    }}
    url = API + up.quote(json.dumps(payload))
    req = urllib.request.Request(url, headers={
        "Referer": "https://www.somewhere.com/",
        "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=60, context=_CTX) as resp:
        body = json.loads(resp.read().decode("utf-8", errors="replace"))
    return body["result"]["data"]["json"]


def fetch_all():
    """Page through the whole board; refuse a partial read."""
    jobs, cursor, total = [], 1, None
    for _ in range(MAX_PAGES):
        page = fetch_page(cursor)
        total = page.get("totalCount")
        jobs.extend(page.get("jobs") or [])
        if not page.get("hasNextPage"):
            break
        cursor = page.get("nextCursor")
        if cursor is None:
            break
        time.sleep(0.2)
    if total is not None and len(jobs) < total - 10:
        raise RuntimeError(
            f"Incomplete fetch: {len(jobs)} of {total} postings.")
    return jobs, total


def main():
    apply = "--apply" in sys.argv

    print("Fetching the Somewhere board ...")
    jobs, total = fetch_all()
    print(f"  Fetched {len(jobs)} of {total} postings")

    su = [j for j in jobs if j.get("isSourcingUnit") is True]
    su_uids = {str(j.get("slug") or j.get("id")) for j in su}
    print(f"  isSourcingUnit=true on the live board: {len(su)} "
          f"({len(su_uids)} distinct source_uids)")

    db = sqlite3.connect(DB_PATH)
    published = db.execute(
        "SELECT id, source_uid, title FROM jobs "
        "WHERE company_id=(SELECT id FROM companies WHERE slug='somewhere') "
        "AND is_published=1").fetchall()
    print(f"  Published Somewhere rows in local DB: {len(published)}")

    hit_ids, hit_uids, prefixed = [], set(), []
    for jid, uid, title in published:
        if str(uid) in su_uids:
            hit_ids.append(jid)
            hit_uids.add(str(uid))
            if str(title).startswith("SU - "):
                prefixed.append(title)

    # Sanity cross-checks against everything the docs recorded.
    print(f"  Published rows whose source_uid carries the flag: {len(hit_ids)}")
    print(f"  ... of which carry the literal 'SU - ' prefix:     {len(prefixed)}")
    # Titles with the prefix that would NOT be retired (the mis-retire check):
    prefix_uids = {str(uid) for (_, uid, t) in published
                   if t and str(t).startswith("SU - ")}
    missed_prefix = prefix_uids - hit_uids
    print(f"  Prefix-titled rows NOT backed by the flag (would be wrongly "
          f"retired by title-matching): {len(missed_prefix)}")

    if not apply:
        print("\nDRY RUN - nothing written. Re-run with --apply to retire "
              f"{len(hit_ids)} rows.")
        return

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    before = db.execute(
        "SELECT COUNT(*) FROM jobs WHERE is_published=1").fetchone()[0]
    db.execute("BEGIN")
    cur = db.execute(
        "UPDATE jobs SET is_published=0, retired_reason='sourcing_unit', "
        "retired_at=? WHERE id IN (%s)" % ",".join("?" * len(hit_ids)),
        [now_iso] + hit_ids)
    db.commit()
    after = db.execute(
        "SELECT COUNT(*) FROM jobs WHERE is_published=1").fetchone()[0]
    print(f"\nAPPLIED: {cur.rowcount} rows retired with "
          f"retired_reason='sourcing_unit'.")
    print(f"Local published count: {before} -> {after} "
          f"(expected 821 -> 733 if this DB was at 821).")

    # Post-write guard: no BDR-/CFO- collateral.
    bad = db.execute(
        "SELECT COUNT(*) FROM jobs WHERE retired_reason='sourcing_unit' "
        "AND (title LIKE 'BDR - %' OR title LIKE 'CFO - %')").fetchone()[0]
    print(f"Collateral check (BDR-/CFO- retired by mistake): {bad} "
          f"{'OK' if bad == 0 else 'PROBLEM'}")


if __name__ == "__main__":
    main()
