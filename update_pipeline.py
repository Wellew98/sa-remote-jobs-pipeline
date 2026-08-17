"""
update_pipeline.py — end-to-end automated update for SA Remote Jobs.
Runs: scrapers -> normalise (DeepSeek) -> link health -> logos -> build -> git push.
Designed to run unattended (cron). Safe to run repeatedly: idempotent by content_hash.

Usage:  python update_pipeline.py [--skip-push]
"""
import os, sys, subprocess, argparse
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
SITE_OUTPUT = os.path.join(BASE, "site-output")

def load_env():
    """Load DEEPSEEK_API_KEY from .env without third-party deps."""
    env_path = os.path.join(BASE, ".env")
    if os.path.exists(env_path):
        for line in open(env_path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

def run(cmd, cwd=BASE):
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
    if os.path.exists(os.path.join(BASE, "scrape_virtuhire.py")):
        ok &= run(f"{sys.executable} scrape_virtuhire.py")
    else:
        print("scrape_virtuhire.py missing — skipping")

    # 2. Normalise anything new or changed (DeepSeek, thinking disabled)
    if os.path.exists(os.path.join(BASE, "normalise_virtuhire.py")):
        ok &= run(f"{sys.executable} normalise_virtuhire.py")

    # 3. Category classification for any unclassified published jobs
    if os.path.exists(os.path.join(BASE, "classify_categories.py")):
        ok &= run(f"{sys.executable} classify_categories.py")

    # 4. Refresh company logos
    if os.path.exists(os.path.join(BASE, "fetch_logos.py")):
        ok &= run(f"{sys.executable} fetch_logos.py")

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
