"""
update_pipeline.py — end-to-end automated update for SA Remote Jobs.
Runs: scrape_virtuhire + scrape_workable_search + COMPANY_SCRAPERS (per-company
Ashby/Lever/Greenhouse/Workable-company adapters) -> normalise (DeepSeek)
-> dedupe -> classify -> logos -> build (link health gate inside) -> git push.
Designed to run unattended (cron). Safe to run repeatedly: idempotent by content_hash.

2026-08-19: COMPANY_SCRAPERS added. Before this, only virtuhire and
workable_search were ever re-scraped automatically - every company-specific
scraper (Ashby/Lever/Greenhouse/Workable-company) had proven it could pull
real current data, but nothing ever re-ran them: they went stale after one
manual run, same as the frozen curated-insert data they were built to
replace. This closes that gap - see CLAUDE.md.

Usage:  python update_pipeline.py [--skip-push]
"""
import os, sys, subprocess, argparse, collections
from datetime import datetime, timezone

SCRIPTS = os.path.dirname(os.path.abspath(__file__))  # this file's own dir
BASE = os.path.dirname(SCRIPTS)  # project root (.env, data/, site-output/)
SITE_OUTPUT = os.path.join(BASE, "site-output")

# Per-company scrapers: real per-company ATS adapters (Ashby/Lever/Greenhouse/
# Workable-company), each proven against a live API. Add a new company here
# whenever a new one is built - this is the only place that needs editing.
# Each entry is scraped, then immediately normalised (its own script prints
# "NEXT: python normalise_jobs.py --source X" - this loop is what actually
# does that step, not just prints it).
COMPANY_SCRAPERS = [
    {"name": "Hire Hangar", "script": "scrape_ashby_company.py",
     "args": '--account hirehangar --source hire_hangar --company-slug hire-hangar --company-name "Hire Hangar"',
     "source": "hire_hangar"},
    {"name": "Welo Data", "script": "scrape_lever_company.py",
     "args": '--account weloglobal --source welo_data --company-slug welo-data --company-name "Welo Data"',
     "source": "welo_data"},
    {"name": "Scalesource", "script": "scrape_workable_company.py",
     "args": '--account scalesource-1 --source scalesource --company-slug scalesource --company-name Scalesource',
     "source": "scalesource"},
    {"name": "Hire Overseas", "script": "scrape_workable_company.py",
     "args": '--account hire-overseas --source hire_overseas --company-slug hire-overseas --company-name "Hire Overseas"',
     "source": "hire_overseas"},
    {"name": "ALX Africa", "script": "scrape_greenhouse_company.py",
     "args": '--account alxafrica --source greenhouse_alxafrica --company-slug alx-africa --company-name "ALX Africa"',
     "source": "greenhouse_alxafrica"},
    # Cherry Assistant's Workable board (account "cherry-assistant") exists but
    # is EMPTY - their real listings are on their own Webflow site. The old
    # Workable entry here shared the source name "cherry_assistant", so on the
    # next run its "unpublish anything no longer live" step would have wiped
    # every Cherry Assistant job. Replaced 2026-08-20, do not restore it.
    {"name": "Cherry Assistant", "script": "scrape_cherryassistant.py", "args": "",
     "source": "cherry_assistant"},
    # DECISION 4 (2026-08-22): platforms get a page, not a job feed - so we no
    # longer scrape or normalise their postings. Mercor and Vetto are the only
    # two platform boards that were ever registered here; between them they had
    # produced 430 raw rows for 3 published jobs, every normalisation of which
    # spent free-tier Gemini quota that the agencies actually need. The scrapers
    # themselves are kept - platform_pulse.py will reuse their fetch paths for
    # the live role count that replaces the listings.
    #   removed: Vetto  (scrape_greenhouse_company.py --account vetto)
    #   removed: Mercor (scrape_mercor_v2.py)

    # Added 2026-08-20 with the agency sweep. Registering them here is the
    # whole point - a scraper that nothing schedules goes stale after one
    # manual run, which is the exact failure this list was created to fix.
    {"name": "Assist World", "script": "scrape_lever_company.py",
     "args": '--account assist-world --source assist_world --company-slug assist-world '
             '--company-name "Assist World" --company-kind agency',
     "source": "assist_world"},
    {"name": "Somewhere", "script": "scrape_somewhere.py", "args": "", "source": "somewhere"},
    # Added 2026-08-29 (Wellington's call). These three were the site's only
    # companies with NO scraper at all: legacy hand-inserted rows whose source
    # strings ('greenhouse.io/infuse', 'lever.co/lionbridge', 'greenhouse.io/5ca')
    # matched nothing, frozen at 2026-08-11 and 18 days from being aged out by
    # expire_jobs.py. All three boards were confirmed live before registering:
    # INFUSE 387 postings (6 naming South Africa), 5CA 15 (1), Lionbridge 44 (1).
    # Their 6 existing rows carry synthetic hash source_uids and no raw_jobs
    # backing at all, so migrate_legacy_sources.py re-points them onto these
    # sources first - otherwise each scraper would insert a parallel row and the
    # live URLs would move. See that script.
    # MEASURED 2026-08-30, after their first real CI run. INFUSE's board is
    # country-by-country: `location.name` is a country (Ukraine 19, Poland 17,
    # Georgia 15, ...) and exactly 6 of 387 say "South Africa". The old
    # comma-based remote test kept all 373 comma-free country names, so INFUSE
    # alone spent the whole 250-job NORMALISE_LIMIT and 27 of that run's 96
    # minutes to publish NOTHING (238 came back 'unknown'). It was also the
    # largest single contributor to a normalisation backlog that had grown
    # 1,206 -> 1,811 rows over four runs.
    # The location gate in scrape_greenhouse_company.py now cuts this to 6 rows
    # a night while keeping every posting that names South Africa. Do NOT
    # remove that gate to "get more jobs from INFUSE" - the other 381 are
    # Ukraine, Poland and Georgia, and we measured that they publish zero.
    {"name": "INFUSE", "script": "scrape_greenhouse_company.py",
     "args": '--account infuse --source greenhouse_infuse --company-slug infuse '
             '--company-name "INFUSE" --company-domain infusemedia.com',
     "source": "greenhouse_infuse"},
    {"name": "5CA", "script": "scrape_greenhouse_company.py",
     "args": '--account 5ca --source greenhouse_5ca --company-slug 5ca '
             '--company-name "5CA" --company-domain 5ca.com',
     "source": "greenhouse_5ca"},
    # Lever runs regional instances with no cross-region fallback: Lionbridge is
    # EU-hosted (jobs.eu.lever.co/lionbridge/...) and every guess at the US
    # api.lever.co 404s. Hence --base-url, added to the adapter for this.
    {"name": "Lionbridge", "script": "scrape_lever_company.py",
     "args": '--account lionbridge --base-url https://api.eu.lever.co '
             '--source lever_lionbridge --company-slug lionbridge '
             '--company-name "Lionbridge" --company-domain lionbridge.com',
     "source": "lever_lionbridge"},

    {"name": "RAY AI", "script": "scrape_teamtailor_company.py",
     "args": '--base-url https://careers.getray.ai --source ray_ai --company-slug ray-ai '
             '--company-name "RAY AI" --company-domain getray.ai',
     "source": "ray_ai"},
]

# --- Registry self-check (added 2026-08-26) ---------------------------------
# A scraper that exists on disk but appears in no schedule goes stale after one
# manual run while the pipeline keeps reporting healthy - that has happened
# twice, which is why COMPANY_SCRAPERS exists at all. This turns the
# convention into an assertion: every scripts/scrape_*.py must be scheduled by
# COMPANY_SCRAPERS or one of the fixed stages run in main(), or be explicitly
# RETIRED with a reason. Runs at import so it fails fast, before any scraping.
RETIRED_SCRAPERS = {
    # Both Mercor scrapers retired per DECISION 4 (2026-08-22): platforms get a
    # page, not a job feed, so their boards are not scraped any more. The files
    # stay on disk (their fetch paths are reusable); these entries are what
    # keeps them from failing the check. Found unscheduled by this very check
    # on its first run - v2 had been silently idle since 08-22.
    "scrape_mercor.py",
    "scrape_mercor_v2.py",
}
_FIXED_STAGES = {"scrape_virtuhire.py", "scrape_workable_search.py",
                 "scrape_workable_companies.py"}

def registry_self_check():
    import glob
    on_disk = {os.path.basename(p) for p in glob.glob(
        os.path.join(SCRIPTS, "scrape_*.py"))}
    scheduled = _FIXED_STAGES | {c["script"] for c in COMPANY_SCRAPERS}
    unscheduled = on_disk - scheduled - RETIRED_SCRAPERS
    if unscheduled:
        raise SystemExit(
            "REGISTRY SELF-CHECK FAILED: these scrapers exist on disk but are "
            "in neither COMPANY_SCRAPERS nor the fixed stages nor RETIRED - "
            "they would silently go stale: " + ", ".join(sorted(unscheduled)))
    print(f"Registry self-check: {len(on_disk)} scrapers on disk, "
          f"{len(scheduled)} scheduled, {len(RETIRED_SCRAPERS)} retired. OK.")

registry_self_check()


def load_env():
    """Load DEEPSEEK_API_KEY from .env without third-party deps."""
    env_path = os.path.join(BASE, ".env")
    if os.path.exists(env_path):
        for line in open(env_path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

def run(cmd, cwd=SCRIPTS):
    """Run one stage, streaming its output as it happens.

    This used to be subprocess.run(capture_output=True), which holds everything
    until the child exits. On GitHub Actions that made the first seventy minutes
    of a run appear at a single timestamp, so a pipeline that was quietly
    grinding through 837 normalisations looked identical to one that had hung -
    and the 90-minute cancellation gave no clue where it died. A long stage has
    to report while it is running or an unattended run cannot be diagnosed at
    all. stderr is merged so a traceback lands in sequence with the output that
    preceded it, and the tail is kept so a failure still prints a summary.
    """
    print(f"\n>>> {cmd}", flush=True)
    tail = collections.deque(maxlen=40)
    # PYTHONUNBUFFERED is the other half of streaming. Reading the child's
    # pipe line by line achieves nothing while the child itself block-buffers,
    # which CPython does whenever stdout is a pipe rather than a terminal.
    # Without this, build_site.py sat silent through its entire twenty-minute
    # link check and looked hung - the same symptom this function was written
    # to cure, one layer down.
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    proc = subprocess.Popen(cmd, shell=True, cwd=cwd, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            bufsize=1, env=env)
    for line in proc.stdout:
        line = line.rstrip()
        tail.append(line)
        print(line, flush=True)
    code = proc.wait()
    if code != 0:
        print(f"!!! FAILED ({code}); last {len(tail)} line(s) above", flush=True)
        return False
    return True


# Sources that failed this pass. A failure is recorded and the run CONTINUES.
# Before 2026-08-22 every step did `ok &= run(cmd)`, so a single 500 from one
# company's board stopped the other ~780 healthy jobs from ever reaching the
# site. One broken source is a bad day for that source, not for the site.
FAILED_SOURCES = {}


def ping_indexnow():
    """Tell Bing (and Yandex/Seznam/Naver) about the pages this run ADDED.

    Called only after a successful push, because the key file IndexNow
    validates against is served by Cloudflare Pages from that push - see
    ping_indexnow.py for why it polls before posting. Google ignores IndexNow
    entirely, so this changes nothing there.

    THIS PATH IS LOCAL RUNS ONLY. The nightly workflow invokes this file with
    --skip-push and does its own pushing, so nothing under that flag runs in
    CI; daily.yml calls scripts/ping_indexnow.py as its own step after
    "Publish the site". Wiring it only here would have read correctly and
    never once fired on the machine that matters. If you move this call,
    move that step too.

    Never gated. The site is already live and correct by the time this runs;
    a search engine not hearing about it is a warning, not a failed run.
    """
    if not run(f"{sys.executable} ping_indexnow.py"):
        print("WARNING: IndexNow submission failed - the site is deployed, "
              "only the notification did not go out")


def run_source(name, source, cmd):
    """Run one source's step. Records failure, never aborts the pipeline."""
    if not run(cmd):
        FAILED_SOURCES[source] = name
        print("--- %s failed; continuing with the other sources ---" % name)
        return False
    return True


def normalise_limit_arg():
    """Per-source cap on LLM normalisation, from NORMALISE_LIMIT. '' = no cap.

    A run that is cancelled part-way loses everything: on GitHub Actions the
    cache only saves on a job that finishes, so a timeout throws away both the
    normalisation work and the database that would have made tomorrow cheap.
    Capping the rows per source means the run always reaches the end, and any
    backlog drains over successive days instead of being retried from scratch
    every night. normalise_jobs.py already has --limit; this just supplies it.
    """
    raw = (os.environ.get("NORMALISE_LIMIT") or "").strip()
    if not raw:
        return ""
    try:
        n = int(raw)
    except ValueError:
        print("NORMALISE_LIMIT=%r is not a number - ignoring" % raw)
        return ""
    return " --limit %d" % n if n > 0 else ""


def write_runs_md():
    """Human-readable run log, committed to the repo.

    This is the whole alerting story, by choice: no external service, no signup,
    no credential. If a source stopped returning anything, it is in this file
    the next morning.
    """
    import sqlite3
    db_path = os.path.join(BASE, "data", "jobs.db")
    if not os.path.exists(db_path):
        return
    db = sqlite3.connect(db_path)
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                      "AND name='ingest_runs'").fetchone():
        db.close()
        return
    runs = db.execute("SELECT DISTINCT run_id FROM ingest_runs "
                      "ORDER BY run_id DESC LIMIT 30").fetchall()
    out = ["# Pipeline run log", "",
           "Newest first, last 30 runs. Written by `update_pipeline.py`.",
           "`degraded` means a guard refused to act on a fetch that looked "
           "broken - see `pipeline_guard.py`.", ""]
    for (rid,) in runs:
        rows = db.execute("SELECT source, fetched, stored, unchanged, "
                          "unpublished, status, note FROM ingest_runs "
                          "WHERE run_id=? ORDER BY source", (rid,)).fetchall()
        bad = [r for r in rows if r[5] not in ("ok", "running")]
        out.append("## %s%s" % (rid, "   **%d degraded**" % len(bad) if bad else ""))
        out.append("")
        out.append("| source | fetched | stored | unchanged | unpublished | status |")
        out.append("|---|---:|---:|---:|---:|---|")
        for src, f, st, un, up, status, note in rows:
            out.append("| %s | %s | %s | %s | %s | %s |" % (src, f, st, un, up, status))
        for src, f, st, un, up, status, note in rows:
            if note:
                out.append("")
                out.append("- **%s**: %s" % (src, note))
        out.append("")
    path = os.path.join(BASE, "data", "runs.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(chr(10).join(out) + chr(10))
    db.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-push", action="store_true")
    ap.add_argument("--build-only", action="store_true",
                    help="Rebuild and deploy the site WITHOUT touching the "
                         "database. For markup or editorial changes only.")
    args = ap.parse_args()

    load_env()

    # One id for the whole pass, so ingest_runs and data/runs.md can be read as
    # a run rather than a pile of unrelated rows. pipeline_guard picks this up.
    run_stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    os.environ["PIPELINE_RUN_ID"] = run_stamp

    # Inference now goes through llm_provider: free tiers first, and nothing
    # paid is reachable without --allow-paid. The old check demanded a DeepSeek
    # key and aborted without one, which would now stop a perfectly good free run.
    # Placed BEFORE the llm_provider gate on purpose: this path runs
    # migrate_db and build_site only, neither of which makes an LLM call.
    # Requiring GEMINI_API_KEY to re-render HTML would be wrong, and it
    # aborted the first real test of this flag.
    # BUILD-ONLY. A markup or editorial change needs build_site.py and
    # nothing else: measured 2026-09-01, a full run is ~45 minutes of which
    # ~34 is scraping and LLM work that only feeds the database. This is ~7.
    #
    # It skips every scrape, normalise, dedupe, classify, logo, backfill and
    # dump stage, and expire_jobs.py with them.
    #
    # EXPIRY IS THE ONE SKIP THAT IS A CORRECTNESS FIX, NOT A SPEED-UP.
    # expire_jobs unpublishes on a stored timestamp alone -
    #     WHERE is_published = 1 AND last_seen_at < <21 days ago>
    # - and last_seen_at only advances when a scraper calls mark_seen(). A
    # build-only run scrapes nothing, so no timestamp moves, and any job
    # already near the 21-day line would be retired on no new evidence at all.
    # Its cascade guard does not help: that reads the newest ingest_runs row
    # per source, a build-only run writes none, so it sees yesterday ok and
    # proceeds. Same shape as the RAY AI bug and the 5CA gate regression -
    # see the pipeline-traps skill.
    #
    # Nothing is lost by skipping it. Expiry is a judgement that needs fresh
    # scrape evidence; the nightly makes it with real evidence. The one risk
    # is a long run of build-only deploys with no nightly in between, which
    # would let stale listings sit - but a broken nightly is its own alarm.
    #
    # The link gate inside build_site.py is deliberately KEPT. It is what
    # makes the published set honest, and 258 published jobs carry no verdict.
    if args.build_only:
        print("=== BUILD-ONLY: no scrape, no normalise, no expire. "
              "The database is not modified. ===")
        ok = run(f"{sys.executable} migrate_db.py")
        ok &= run(f"{sys.executable} build_site.py")
        if not ok:
            print("")
            print("=== BUILD-ONLY RUN FAILED - nothing pushed ===")
            sys.exit(1)
        if not args.skip_push:
            msg = f"Rebuild {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            pushed = run(f'git add -A && git commit -m "{msg}" && git push origin master',
                         cwd=SITE_OUTPUT)
            if not pushed:
                print("git push failed - site built locally but not deployed")
                sys.exit(2)
            ping_indexnow()
        print("")
        print("=== BUILD-ONLY COMPLETE ===")
        return

    sys.path.insert(0, SCRIPTS)
    import llm_provider
    providers = llm_provider.available(allow_paid=False)
    if not providers:
        print("ERROR: no free LLM provider configured (GEMINI_API_KEY). Aborting.")
        sys.exit(1)
    print(f"=== SA REMOTE JOBS UPDATE - {datetime.now().strftime('%Y-%m-%d %H:%M')} ===")
    print("LLM providers (free only): %s"
          % ", ".join(p["name"] for p in providers))

    ok = True

    # 0. Schema first. A run may start from a database rebuilt by
    #    dump_db.py --restore (this is how GitHub Actions cold-starts), and that
    #    database must be migrated before anything reads it.
    ok &= run(f"{sys.executable} migrate_db.py")

    # 0b. Identity repair for the three companies adopted on 2026-08-29 (INFUSE,
    # 5CA, Lionbridge). Must run BEFORE their scrapers below: their legacy rows
    # carry synthetic source_uids, so without this each adapter inserts a
    # parallel row and the same job goes live twice at two URLs. Idempotent - a
    # migrated database prints "Nothing to migrate" - and it never touches slug,
    # so no live URL moves. Not gated: a failure here means possible duplicates,
    # which dedupe_jobs.py still catches, not a reason to withhold the site.
    if os.path.exists(os.path.join(SCRIPTS, "migrate_legacy_sources.py")):
        if not run(f"{sys.executable} migrate_legacy_sources.py"):
            print("WARNING: legacy source migration failed - INFUSE/5CA/"
                  "Lionbridge may publish duplicate rows this run")

    # 1. Scrape sources that have working scrapers
    if os.path.exists(os.path.join(SCRIPTS, "scrape_virtuhire.py")):
        run_source("VirtuHire", "virtuhire", f"{sys.executable} scrape_virtuhire.py")
    else:
        print("scrape_virtuhire.py missing — skipping")

    # 1b. Workable's cross-customer search — the supply engine. Covers the
    # other 43+ companies discovered this way, not just VirtuHire.
    if os.path.exists(os.path.join(SCRIPTS, "scrape_workable_search.py")):
        run_source("Workable search", "workable_search",
                   f"{sys.executable} scrape_workable_search.py")
    else:
        print("scrape_workable_search.py missing — skipping")

    # 1b2. Per-company refresh for the companies that ONLY ever arrived through
    # the search above. The search asks a fixed list of SA-flavoured phrases, so
    # a company is re-confirmed only while one of its postings happens to match
    # one of them - measured 2026-08-29, 25 of those 61 companies had not been
    # re-confirmed that day and three not since 08-13. They were coasting on
    # stale rows until expire_jobs.py aged them out. This asks the same index
    # about each company BY NAME, keeping identity (source, source_uid)
    # unchanged so normalise_jobs.py updates the row it already has and no URL
    # moves. Runs BEFORE the normalise below so anything new it finds is
    # normalised the same night rather than waiting a day.
    if os.path.exists(os.path.join(SCRIPTS, "scrape_workable_companies.py")):
        run_source("Workable per-company", "workable_search_bycompany",
                   f"{sys.executable} scrape_workable_companies.py")
    else:
        print("scrape_workable_companies.py missing — skipping")

    # 2. Normalise anything new or changed (DeepSeek, thinking disabled)
    if os.path.exists(os.path.join(SCRIPTS, "normalise_virtuhire.py")):
        run_source("VirtuHire normalise", "virtuhire",
                   f"{sys.executable} normalise_virtuhire.py")

    if os.path.exists(os.path.join(SCRIPTS, "normalise_jobs.py")):
        run_source("Workable search normalise", "workable_search",
                   f"{sys.executable} normalise_jobs.py --source workable_search"
                   + normalise_limit_arg())

    # 1c. Per-company scrapers (Ashby/Lever/Greenhouse/Workable-company) -
    # real ATS adapters for specific companies, run + normalised in the same
    # daily pass so they actually refresh instead of going stale after one
    # manual run. See COMPANY_SCRAPERS above.
    for c in COMPANY_SCRAPERS:
        script_path = os.path.join(SCRIPTS, c["script"])
        if not os.path.exists(script_path):
            print(f"\n--- SKIP {c['name']}: {c['script']} not found ---")
            continue
        print(f"\n--- {c['name']} ({c['source']}) ---")
        cmd = f"{sys.executable} {c['script']}" + (f" {c['args']}" if c["args"] else "")
        if run_source(c["name"], c["source"], cmd):
            run_source(c["name"] + " normalise", c["source"],
                       f"{sys.executable} normalise_jobs.py --source {c['source']}"
                       + normalise_limit_arg())

    # 2b. Dedupe safety net — workable_search reposts the same job under
    # multiple IDs (per region/team). See CLAUDE.md "Known data quirks".
    if os.path.exists(os.path.join(SCRIPTS, "dedupe_jobs.py")):
        ok &= run(f"{sys.executable} dedupe_jobs.py")

    # 3. Category classification for any unclassified published jobs
    if os.path.exists(os.path.join(SCRIPTS, "classify_categories.py")):
        if not run(f"{sys.executable} classify_categories.py"):
            print("WARNING: category classification failed - some jobs will be "
                  "uncategorised. Not a reason to withhold the site.")

    # 4. Refresh company logos
    if os.path.exists(os.path.join(SCRIPTS, "fetch_logos.py")):
        if not run(f"{sys.executable} fetch_logos.py"):
            print("WARNING: logo refresh failed - existing logos still render.")

    # 3b. One-off identity repair for the scrape_teamtailor_company.py
    # source_uid bug (fixed 2026-08-27, see identifier_value() there): the
    # already-published rows built under the corrupted identity were never
    # corrected, so every rescrape since the fix created a fresh, correctly-
    # identified duplicate of the same posting instead of recognising it -
    # left alone, the same job eventually goes live twice under two
    # different URLs. Idempotent (a clean run just prints "Nothing to fix"),
    # touches only source_uid/slug/raw_job_id, no LLM calls. Left as a
    # permanent step rather than run-once-and-remove: it costs nothing when
    # there is nothing to do, and it would also catch this same bug shape on
    # any future company that ends up on the Teamtailor adapter.
    if os.path.exists(os.path.join(SCRIPTS, "fix_ray_ai_source_uid.py")):
        if not run(f"{sys.executable} fix_ray_ai_source_uid.py"):
            print("WARNING: source_uid repair failed - some RAY AI rows may "
                  "still carry the corrupted identity or a duplicate")

    # 4a. Platform content floor backfill. A closed, hand-researched list
    # (scripts/backfill_platforms.py's PLATFORMS) that INSERTs a bare company
    # row when a platform was found by research rather than by a scraper, then
    # UPDATEs the floor fields on it - idempotent, no LLM calls, touches only
    # the companies table. Added 2026-08-28 because this list existed for two
    # days without a way to reach the bot's own database: it only ever ran
    # against a local jobs.db, on a machine the bot's GitHub Actions runner
    # does not share, so 19 researched platforms (Preply, italki, Toptal, the
    # nine agencies...) sat committed on main but 404ing live. Its own
    # validate() aborts loudly if an entry is missing a Rule-1 field - that is
    # a real content-floor violation, worth knowing about, but not a reason to
    # withhold a site that otherwise built clean, so it warns rather than
    # gates like classify_categories/fetch_logos below.
    if os.path.exists(os.path.join(SCRIPTS, "backfill_platforms.py")):
        if not run(f"{sys.executable} backfill_platforms.py"):
            print("WARNING: platform content floor backfill failed - some "
                  "platform pages may still 404 or lack the floor template")

    # 4b. Snapshot the curated tables to text so git versions them.
    # data/jobs.db is gitignored binary, so without this step the only copy of
    # the normalised layer is one file on one machine. It ran from the repo
    # root until the 2026-08-20 cleanup moved every script into scripts/ and
    # nothing re-pointed it, so the export silently stopped four days before
    # anyone noticed. Running it here means it cannot go stale again.
    #
    # Deliberately not gated: a failed snapshot is worth shouting about, but
    # it is not a reason to withhold a site that built and passed its links.
    if os.path.exists(os.path.join(SCRIPTS, "dump_db.py")):
        if not run(f"{sys.executable} dump_db.py"):
            print("WARNING: DB snapshot failed - data/curated.sql is now stale")

    # 4c. Age out anything no source has re-confirmed. Runs AFTER every scraper,
    # so a job confirmed live this morning is not expired by this morning's
    # clock, and it skips sources whose latest run was degraded or failed - a
    # broken scraper must never be mistaken for a closed job.
    if os.path.exists(os.path.join(SCRIPTS, "expire_jobs.py")):
        if not run(f"{sys.executable} expire_jobs.py"):
            print("WARNING: expiry step failed - stale jobs may still be listed")

    # 4d. The run log, written whether or not the build succeeds. This is the
    # whole alerting story: no service, no signup, readable the next morning.
    write_runs_md()

    if FAILED_SOURCES:
        print("")
        print("--- %d source(s) failed this run: %s ---"
              % (len(FAILED_SOURCES), ", ".join(sorted(FAILED_SOURCES.values()))))
        print("Continuing: the remaining sources still build and deploy.")

    # 5. Build the site (link health gate inside; aborts if <40 alive)
    ok &= run(f"{sys.executable} build_site.py")

    if not ok:
        print("\n=== PIPELINE FAILED — nothing pushed ===")
        sys.exit(1)

    # 6. Commit and push site-output -> Cloudflare Pages
    if not args.skip_push:
        commit_msg = f"Auto-update {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        pushed = run(f"git add -A && git commit -m \"{commit_msg}\" && git push origin master", cwd=SITE_OUTPUT)
        if not pushed:
            print("git push failed — site built locally but not deployed")
            sys.exit(2)
        ping_indexnow()

    print("\n=== PIPELINE COMPLETE ===")

if __name__ == "__main__":
    main()
