"""backfill_evidence_basis.py — record HOW each job's SA eligibility was proved.

THE PROBLEM
sa_evidence is presented on the site as a verbatim quote from the posting. For
most jobs it is not one. Measured across 400 published rows, 327 cite a line the
pipeline itself constructs before showing the posting to the model:

    LOCATION: {city}, {country} ({Remote})

With an empty city that renders as "LOCATION: , South Africa (Remote)" - the
stray comma readers can see. The verbatim check passes because the string really
does occur in the text the model was given; it just is not a sentence anybody
wrote.

WELLINGTON'S CALL: the underlying data is fine. A Lever or Workable location
field saying South Africa is the employer's own structured answer, and is
arguably better evidence than prose. "If the source says SA is eligible, we keep
that." Nothing is unpublished here.

What changes is honesty of presentation. Two bases:
  'quote'          the evidence appears in the posting body
  'location_field' it does not - it comes from the board's structured location
build_site.py renders them differently: a real quote as a quote, the other as
"Listed location: South Africa - from the employer's own job board."

Usage:  python backfill_evidence_basis.py [--dry-run]
ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import json
import os
import sqlite3
import sys

import normalise_jobs as N

DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                  "data", "jobs.db")


def body_text(raw_data):
    """Everything a human would call 'the posting', excluding our own header."""
    return " ".join(str(raw_data.get(k) or "") for k in (
        "description", "requirementsSection", "requirements",
        "benefitsSection", "benefits", "title"))


def basis_for(evidence, raw_data):
    if not (evidence or "").strip():
        return None
    return "quote" if N.quote_norm(evidence) in N.quote_norm(body_text(raw_data)) \
        else "location_field"


def main():
    dry = "--dry-run" in sys.argv
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    rows = db.execute("""SELECT j.id, j.sa_evidence, j.is_published, r.payload
                         FROM jobs j JOIN raw_jobs r ON r.id = j.raw_job_id
                         WHERE j.sa_evidence IS NOT NULL AND j.sa_evidence != ''"""
                      ).fetchall()
    counts = {"quote": 0, "location_field": 0, None: 0}
    pub = {"quote": 0, "location_field": 0}
    updates = []
    for r in rows:
        try:
            raw = json.loads(r["payload"])
        except Exception:
            continue
        b = basis_for(r["sa_evidence"], raw)
        counts[b] = counts.get(b, 0) + 1
        if b and r["is_published"]:
            pub[b] += 1
        if b:
            updates.append((b, r["id"]))

    if not dry:
        db.executemany("UPDATE jobs SET evidence_basis=? WHERE id=?", updates)
        db.commit()

    print("Evidence basis across %d rows with evidence%s:"
          % (len(rows), "  [DRY RUN]" if dry else ""))
    print("  quote (a sentence in the posting)  : %5d   (published: %d)"
          % (counts.get("quote", 0), pub["quote"]))
    print("  location_field (structured board)  : %5d   (published: %d)"
          % (counts.get("location_field", 0), pub["location_field"]))
    print("")
    print("Both are acceptable evidence. Only the wording on the page differs.")
    db.close()


if __name__ == "__main__":
    main()
