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
import os, sys, subprocess, argparse
from datetime import datetime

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
    {"name": "Vetto", "script": "scrape_greenhouse_company.py",
     "args": '--account vetto --source greenhouse_vetto --company-slug vetto --company-name Vetto',
     "source": "greenhouse_vetto"},
    # Cherry Assistant's Workable board (account "cherry-assistant") exists but
    # is EMPTY - their real listings are on their own Webflow site. The old
    # Workable entry here shared the source name "cherry_assistant", so on the
    # next run its "unpublish anything no longer live" step would have wiped
    # every Cherry Assistant job. Replaced 2026-08-20, do not restore it.
    {"name": "Cherry Assistant", "script": "scrape_cherryassistant.py", "args": "",
     "source": "cherry_assistant"},
    {"name": "Mercor", "script": "scrape_mercor_v2.py", "args": "", "source": "mercor_v2"},

    # Added 2026-08-20 with the agency sweep. Registering them here is the
    # whole point - a scraper that nothing schedules goes stale after one
    # manual run, which is the exact failure this list was created to fix.
    {"name": "Assist World", "script": "scrape_lever_company.py",
     "args": '--account assist-world --source assist_world --company-slug assist-world '
             '--company-name "Assist World" --company-kind agency',
     "source": "assist_world"},
    {"name": "Somewhere", "script": "scrape_somewhere.py", "args": "", "source": "somewhere"},
    {"name": "RAY AI", "script": "scrape_teamtailor_company.py",
     "args": '--base-url https://careers.getray.ai --source ray_ai --company-slug ray-ai '
             '--company-name "RAY AI" --company-domain getray.ai',
     "source": "ray_ai"},
]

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
    print(f"\n>>> {cmd}")
    r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    print(r.stdout[-3000:] if r.stdout else "")
    if r.returncode != 0:
        print(f"!!! FAILED ({r.returncode}): {r.stderr[-2000:]}")
        return False
    return True

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-push", action="store_true")
    args = ap.parse_args()

    load_env()

    if not os.environ.get("DEEPSEEK_API_KEY"):
        print("ERROR: DEEPSEEK_API_KEY missing (check .env). Aborting.")
        sys.exit(1)

    print(f"=== SA REMOTE JOBS UPDATE — {datetime.now().strftime('%Y-%m-%d %H:%M')} ===")

    ok = True

    # 1. Scrape sources that have working scrapers
    if os.path.exists(os.path.join(SCRIPTS, "scrape_virtuhire.py")):
        ok &= run(f"{sys.executable} scrape_virtuhire.py")
    else:
        print("scrape_virtuhire.py missing — skipping")

    # 1b. Workable's cross-customer search — the supply engine. Covers the
    # other 43+ companies discovered this way, not just VirtuHire.
    if os.path.exists(os.path.join(SCRIPTS, "scrape_workable_search.py")):
        ok &= run(f"{sys.executable} scrape_workable_search.py")
    else:
        print("scrape_workable_search.py missing — skipping")

    # 2. Normalise anything new or changed (DeepSeek, thinking disabled)
    if os.path.exists(os.path.join(SCRIPTS, "normalise_virtuhire.py")):
        ok &= run(f"{sys.executable} normalise_virtuhire.py")

    if os.path.exists(os.path.join(SCRIPTS, "normalise_jobs.py")):
        ok &= run(f"{sys.executable} normalise_jobs.py --source workable_search")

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
        ok &= run(cmd)
        ok &= run(f"{sys.executable} normalise_jobs.py --source {c['source']}")

    # 2b. Dedupe safety net — workable_search reposts the same job under
    # multiple IDs (per region/team). See CLAUDE.md "Known data quirks".
    if os.path.exists(os.path.join(SCRIPTS, "dedupe_jobs.py")):
        ok &= run(f"{sys.executable} dedupe_jobs.py")

    # 3. Category classification for any unclassified published jobs
    if os.path.exists(os.path.join(SCRIPTS, "classify_categories.py")):
        ok &= run(f"{sys.executable} classify_categories.py")

    # 4. Refresh company logos
    if os.path.exists(os.path.join(SCRIPTS, "fetch_logos.py")):
        ok &= run(f"{sys.executable} fetch_logos.py")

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

    print("\n=== PIPELINE COMPLETE ===")

if __name__ == "__main__":
    main()
