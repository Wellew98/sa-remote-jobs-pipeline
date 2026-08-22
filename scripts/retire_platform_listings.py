"""retire_platform_listings.py - stop listing platform jobs; keep the platforms.

DECISION 4, and Wellington restated it on 2026-08-22: platforms like Mercor and
the AI-training sites get a page about the platform, not a feed of their jobs.
A reader does not join Mercor to apply for one posting - they join Mercor. The
posting is noise; the page is the product.

The original plan gated this behind each platform's page being finished, so that
unpublishing micro1's 26 listings could not turn a thin page into an empty one.
Wellington dropped that gate: the site has no traffic yet, so an empty page costs
nothing and the gate was only holding up work.

WHAT THE ROWS ACTUALLY LOOK LIKE (measured 2026-08-22)
35 of the 39 published platform jobs prove South African eligibility with the
string "Remote (Global)" - a label our own importer wrote, identical across every
row. That is the tell CLAUDE.md names for worthless evidence, and it does not
name South Africa at all. Decision 5 kept structured location fields as evidence
because a Lever field reading "South Africa" is the employer's own answer. This
is not that.

Nothing is deleted. The rows keep their raw payloads, their evidence and their
apply URLs; they stop rendering. build_site.py then 301s each retired
/jobs/<slug>/ to its platform page, because those URLs are in the live sitemap
today and must not become 404s.

Usage:
    python retire_platform_listings.py              # dry run, changes nothing
    python retire_platform_listings.py --apply      # backs up the DB, then writes

ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import argparse
import os
import shutil
import sqlite3
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "jobs.db")

SELECT = """
    SELECT j.id, j.slug, j.title, j.sa_evidence, c.slug AS company_slug, c.name AS company
    FROM jobs j JOIN companies c ON c.id = j.company_id
    WHERE c.kind = 'platform' AND (c.blocked IS NULL OR c.blocked = 0)
      AND j.is_published = 1
    ORDER BY c.name, j.title
"""


def backup(db_path):
    """Rule 8: back up data/jobs.db before touching it."""
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    dest = "%s.%s.bak" % (db_path, stamp)
    shutil.copy2(db_path, dest)
    print("Backed up to %s" % os.path.basename(dest))
    return dest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true",
                    help="actually unpublish; without it this is a dry run")
    args = ap.parse_args()

    if not os.path.exists(DB):
        sys.exit("No database at %s" % DB)

    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    rows = db.execute(SELECT).fetchall()

    if not rows:
        print("Nothing to retire - no published jobs under a platform-kind company.")
        return

    by_company = {}
    for r in rows:
        by_company.setdefault((r["company_slug"], r["company"]), []).append(r)

    print("PLATFORM LISTINGS TO RETIRE%s" % ("" if args.apply else "   [DRY RUN]"))
    print("")
    print("  %-14s %-22s %5s  %s" % ("slug", "platform", "jobs", "most common evidence"))
    for (cslug, cname), js in sorted(by_company.items(), key=lambda kv: -len(kv[1])):
        ev = {}
        for j in js:
            ev[j["sa_evidence"] or ""] = ev.get(j["sa_evidence"] or "", 0) + 1
        top = max(ev.items(), key=lambda kv: kv[1])
        print("  %-14s %-22s %5d  %r x%d" % (cslug, cname[:22], len(js), top[0][:34], top[1]))
    print("")
    print("  total: %d job(s) across %d platform(s)" % (len(rows), len(by_company)))
    print("")
    print("Each retired URL 301s to its platform page, e.g.")
    for r in rows[:3]:
        print("    /jobs/%s/  ->  /companies/%s/" % (r["slug"], r["company_slug"]))

    if not args.apply:
        print("")
        print("Dry run. Re-run with --apply to write.")
        db.close()
        return

    db.close()
    backup(DB)
    db = sqlite3.connect(DB)
    # Stamp WHY it came down, not just that it did. build_site.py needs to tell
    # a retired listing (was live, is in the sitemap, needs a 301) from a job
    # that was never published at all (URL never existed, must stay a 404).
    # is_published=0 alone cannot: 456 platform jobs are unpublished, only these
    # 39 were ever live.
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    db.execute("""UPDATE jobs
                    SET is_published = 0,
                        retired_reason = 'platform_listing',
                        retired_at = ?
                  WHERE id IN (
                    SELECT j.id FROM jobs j JOIN companies c ON c.id = j.company_id
                    WHERE c.kind='platform' AND (c.blocked IS NULL OR c.blocked=0)
                      AND j.is_published=1)""", (stamp,))
    db.commit()
    left = db.execute("""SELECT COUNT(*) FROM jobs j JOIN companies c ON c.id=j.company_id
                         WHERE c.kind='platform' AND j.is_published=1""").fetchone()[0]
    print("Retired %d listing(s). Still published under a platform: %d" % (len(rows), left))
    print("Rebuild the site so the redirects are written.")
    db.close()


if __name__ == "__main__":
    main()
