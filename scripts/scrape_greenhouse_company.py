"""
scrape_greenhouse_company.py — generic single-company Greenhouse scraper.

Built to recover ALX Africa's real job data (2026-08-19 data-integrity pass).
ALX Africa's 11 previously-published jobs came from a superseded curated-insert
script that stored raw HTML truncated to a flat 500 chars and never set
workplace_type, bypassing RULE 3 entirely. Greenhouse's public boards API
returns the FULL untruncated posting in one call:

    https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true

Stores the same normalise_jobs.py-shaped adapter payload as
scrape_ashby_company.py/scrape_lever_company.py (see those files' docstrings
for why this needs no changes to normalise_jobs.py itself).

Difference from Ashby/Lever: Greenhouse's public boards API exposes no
structured country field and no dedicated workplaceType field for this
account (`location` is a single free-text display string, e.g. "Remote",
"Lagos, Nigeria", "Casablanca, Morocco"). So RULE 3 is enforced here by a
narrower heuristic than Ashby/Lever's: only `location.name` == "Remote"
(exact, case-insensitive) survives as workplace='remote' and gets stored;
anything naming a specific city is dropped at scrape time as onsite, same
as Ashby/Lever drop on-site postings before they touch raw_jobs.

SUPERSEDED 2026-08-30 - this file used to say there was "no SA-specific
location prefilter here (none exists in this API)". There is one now: see
location_verdict() below. The API does expose enough, because for these
boards `location.name` IS the country ("Ukraine", "South Africa",
"Remote - Japan"). It gates DISCOVERY only - which postings are worth an LLM
call - and never eligibility, which normalise_jobs.py still decides from the
posting text with a verbatim quote, defaulting to "unknown" (never published)
when the text does not support SA eligibility. RULE 1 is unchanged.

Greenhouse's `content` field is HTML-encoded (entities for tags and
punctuation, e.g. "&lt;p&gt;", "Africa&#39;s"). Unescaped ONCE here via
html.unescape() before storing, so raw_jobs holds real HTML tags and real
punctuation — otherwise DeepSeek's verbatim-quote check fails validate()
every time, because the model naturally returns clean text (real "'") while
the untouched source still has the entity form ("&#39;"), so a substring
match can never succeed. build_site.py's existing double
unescape-and-strip-tags render step is idempotent against already-clean
input, so no changes needed there.

Usage:
  python scrape_greenhouse_company.py --account alxafrica --source greenhouse_alxafrica \
      --company-slug alx-africa --company-name "ALX Africa"

Deliberately uses a NEW raw_jobs.source ("greenhouse_alxafrica") distinct
from the old truncated rows' source ("greenhouse.io/alxafrica") so the old
rows are easy to identify and retire rather than silently overwritten.

ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import json, sqlite3, hashlib, sys, os, argparse, html, re
from datetime import datetime, timezone
from urllib.request import Request

# Sends SARemoteJobsBot, falls back to a browser UA on 403. Every board we
# scrape was measured accepting the bot string on 2026-08-22.
from http_client import urlopen

from scrape_workable_search import slugify as company_slugify  # never drift

# The unpublish guard. This import spent 2026-08-22 to 08-24 pasted into the
# middle of a sentence in the docstring above, so it never executed and every
# run of this scraper died at G.mark_seen() with NameError after a clean fetch.
# run_source() records a source failure and continues, so the pipeline looked
# healthy and ALX Africa simply stopped being ingested. Found by running the
# pipeline rather than reading it.
import pipeline_guard as G

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")

API_URL = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"

# ── The location gate (2026-08-30) ───────────────────────────────────────────
# Measured on the live boards: INFUSE publishes 387 postings and its
# `location.name` is a COUNTRY per posting (Ukraine 19, Poland 17, Georgia 15,
# Moldova 15, ...). Exactly 6 say "South Africa". The old gate here kept
# anything without a comma, so all 373 comma-free country names read as
# "remote/global" and every one was handed to the normaliser: 250 LLM calls and
# 27 minutes of a 96-minute run, for ZERO published jobs (238 came back
# 'unknown', which Rule 2 never publishes). That single source was the largest
# contributor to the 1,811-row normalisation backlog measured on 2026-08-29.
#
# This gates DISCOVERY, not eligibility - the same job worth_storing() does for
# workable_search. Nothing here decides whether a South African may apply; the
# LLM still makes that call, from the posting text, with a verbatim quote, on
# everything that survives. RULE 1 is untouched. What changes is only which
# postings are worth spending a call on.
#
# It reads the STRUCTURED location field and never the body text. Body text was
# measured and rejected: 14 of 5CA's 15 postings say "fully remote" while their
# location field restricts them to named countries that are not South Africa.
# Trust the structured field - the same lesson as Cherry Assistant and RAY AI.
GENERIC_LOCATION_WORDS = {
    "remote", "global", "globally", "worldwide", "anywhere", "flexible",
    "hybrid", "work from home", "wfh", "distributed", "any", "location",
    "optional", "first", "emea", "apac", "latam", "americas", "europe",
    "eu", "us", "uk", "na", "onsite", "",
}
_LOC_SPLIT = re.compile("[;,/()\u2013\u2014-]| or | and ")


def location_verdict(loc_name):
    """keep-sa | keep-generic | drop-othercountry | drop-empty.

    Deliberately biased toward KEEPING. A wrong drop silently loses a job we
    could have published and nothing in any log would show it; a wrong keep
    costs one LLM call and the normaliser correctly returns 'unknown'. So the
    generic word list is permissive and anything ambiguous survives to the LLM.
    """
    s = (loc_name or "").strip()
    if not s:
        return "drop-empty"
    if "south africa" in s.lower():
        return "keep-sa"
    residue = [p.strip().lower() for p in _LOC_SPLIT.split(s)]
    residue = [p for p in residue if p and p not in GENERIC_LOCATION_WORDS]
    return "keep-generic" if not residue else "drop-othercountry"


def in_scope(job, gate_on=True):
    """Does this posting earn a raw_jobs row (and an eventual LLM call)?"""
    loc = (job.get("location") or {}).get("name") or ""
    if not gate_on:
        # The pre-2026-08-30 behaviour: a comma means a named office (RULE 3).
        return "," not in loc and loc.strip() != ""
    return location_verdict(loc).startswith("keep")


def fetch(url):
    req = Request(url, headers={"Accept": "application/json"})
    with urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--account", required=True, help="Greenhouse board token")
    ap.add_argument("--source", required=True)
    ap.add_argument("--company-slug", required=True)
    ap.add_argument("--company-name", required=True)
    ap.add_argument("--company-domain", default=None)
    ap.add_argument("--company-kind", default="employer")
    ap.add_argument("--no-location-gate", action="store_true",
                    help="Store every remote-looking posting, as before "
                         "2026-08-30. For a board whose location field is not a "
                         "country - check the printed breakdown before using it.")
    args = ap.parse_args()

    if company_slugify(args.company_name) != args.company_slug:
        print(f"FAIL: --company-name '{args.company_name}' slugifies to "
              f"'{company_slugify(args.company_name)}', not --company-slug '{args.company_slug}'.")
        sys.exit(1)

    db = sqlite3.connect(DB_PATH)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    db.execute("""INSERT OR IGNORE INTO companies (slug, name, domain, kind, created_at, updated_at)
                  VALUES (?,?,?,?,?,?)""",
               (args.company_slug, args.company_name, args.company_domain,
                args.company_kind, now_iso, now_iso))
    db.commit()

    print(f"Fetching {args.company_name} ({args.account}) Greenhouse board...")
    data = fetch(API_URL.format(token=args.account))
    jobs = data.get("jobs", [])
    print(f"  Found {len(jobs)} total jobs")

    stored = skipped = dropped_onsite = 0
    desc_lengths = []
    gate_on = not args.no_location_gate

    # One scope decision, computed once and reused for BOTH the store loop and
    # live_ids below. They MUST agree: RAY AI's five jobs unpublished themselves
    # every night because a scraper matched a posting as unchanged and then, on a
    # differently-derived identity set, declared it gone. Never derive the two
    # from separate expressions.
    # A job we ALREADY publish is always in scope, whatever the gate now says.
    # The gate is a discovery filter - it chooses what is worth an LLM call, and
    # it must never retroactively retire a listing that already cleared RULE 1
    # and is live on the site. Retiring belongs to the link gate and
    # expire_jobs.py, which check whether a posting is actually gone.
    # Found by testing: without this, 5CA's one published job was dropped by the
    # gate, vanished from live_ids and was unpublished on the spot - the same
    # shape as the RAY AI bug. Same lesson as worth_storing() in
    # scrape_workable_search.py: gate DISCOVERY, never the refresh.
    published_uids = {r[0] for r in db.execute(
        "SELECT source_uid FROM jobs WHERE source=? AND is_published=1", (args.source,))}
    keep = [j for j in jobs
            if in_scope(j, gate_on) or str(j.get("id")) in published_uids]
    keep_ids = {str(j.get("id")) for j in keep}
    readopted = len([j for j in keep if not in_scope(j, gate_on)])
    verdicts = {}
    for j in jobs:
        v = location_verdict((j.get("location") or {}).get("name") or "")
        verdicts[v] = verdicts.get(v, 0) + 1
    dropped_onsite = len(jobs) - len(keep)

    for j in keep:

        emp_type = ""
        for m in j.get("metadata") or []:
            if m.get("name") == "Employment type":
                emp_type = m.get("value") or ""

        desc = html.unescape(j.get("content") or "")
        desc_lengths.append(len(desc))

        adapter = {
            "title": j.get("title", ""),
            "description": desc,
            "requirementsSection": "",
            "department": [],
            "location": {"countryName": "", "city": ""},
            "remote": True,
            "workplace": "remote",
            "employmentType": emp_type,
            "published": j.get("first_published") or j.get("updated_at"),
            "company": {"title": args.company_name, "website": None, "image": None},
            "url": j.get("absolute_url") or "",
        }

        source_uid = str(j.get("id"))
        payload = json.dumps(adapter, ensure_ascii=False)
        content_hash = hashlib.sha256(payload.encode()).hexdigest()

        existing = db.execute("SELECT id, content_hash FROM raw_jobs WHERE source=? AND source_uid=?",
                              (args.source, source_uid)).fetchone()
        if existing and existing[1] == content_hash:
            skipped += 1
            continue
        if existing:
            db.execute("UPDATE raw_jobs SET payload=?, content_hash=?, scraped_at=? WHERE id=?",
                       (payload, content_hash, now_iso, existing[0]))
        else:
            db.execute("INSERT INTO raw_jobs (source, source_uid, url, content_hash, payload, scraped_at) "
                       "VALUES (?,?,?,?,?,?)", (args.source, source_uid, adapter["url"], content_hash, payload, now_iso))
        stored += 1

    db.commit()

    # Out-of-scope rows already in raw_jobs would otherwise sit pending forever
    # and be retried against NORMALISE_LIMIT every single night - the saving
    # above would never actually materialise. Delete only rows this gate now
    # excludes AND that back no published job, so a live URL can never be
    # pulled out from under a reader. Idempotent: the in-scope set is stable, so
    # a kept posting is never deleted and a dropped one is never re-added.
    pruned = 0
    if gate_on:
        stale = [r[0] for r in db.execute(
            "SELECT source_uid FROM raw_jobs WHERE source=?", (args.source,))
            if r[0] not in keep_ids]
        for uid in stale:
            live_job = db.execute(
                "SELECT 1 FROM jobs WHERE source=? AND source_uid=? AND is_published=1",
                (args.source, uid)).fetchone()
            if live_job:
                continue
            db.execute("DELETE FROM raw_jobs WHERE source=? AND source_uid=?",
                       (args.source, uid))
            pruned += 1
        db.commit()

    live_ids = keep_ids
    # GUARDED 2026-08-22. This used to unpublish every stored job whose id
    # was absent from the fetch, with no floor - so a 200 carrying an empty
    # list emptied the source. See pipeline_guard.py.
    G.mark_seen(db, args.source, live_ids)
    unpublished, guard_status, guard_note = G.guard_unpublish(
        db, args.source, live_ids, len(jobs), stored=stored, unchanged=skipped)
    if guard_note:
        print("GUARD: %s" % guard_note)
    db.commit()

    desc_lengths.sort()
    n = len(desc_lengths)
    median_desc = desc_lengths[n // 2] if n else 0

    print(f"\n--- {args.company_name} (Greenhouse) SCRAPE COMPLETE ---")
    print(f"Stored: {stored} | Skipped (unchanged): {skipped}")
    # Always print the full breakdown. A discovery gate that quietly keeps 0 of
    # 400 looks exactly like a healthy run in every other line of this output,
    # and a source that fails silently is invisible until someone reads
    # data/runs.md - which is how ALX Africa stopped being ingested for 3 days.
    print("Location gate: %s | in scope %d of %d"
          % ("ON" if gate_on else "OFF (--no-location-gate)", len(keep), len(jobs)))
    for v in ("keep-sa", "keep-generic", "drop-othercountry", "drop-empty"):
        if verdicts.get(v):
            print("    %-18s %d" % (v, verdicts[v]))
    if readopted:
        print("    %-18s %d  (out of scope now, but already published - kept)"
              % ("published-keep", readopted))
    if gate_on and jobs and not keep:
        print("WARNING: the gate kept NOTHING from a non-empty board. Either this "
              "company lists no South-African or location-neutral role today, or "
              "its location field changed shape. Check before assuming the former.")
    if pruned:
        print(f"Pruned {pruned} out-of-scope raw_jobs row(s) (none backed a published job)")
    print(f"Dropped non-remote (named city location): {dropped_onsite} (RULE 3)")
    print(f"Median description length: {median_desc}")
    if unpublished:
        print(f"Unpublished {unpublished} jobs no longer live")
    print(f"NEXT: python normalise_jobs.py --source {args.source}")
    db.close()


if __name__ == "__main__":
    main()
