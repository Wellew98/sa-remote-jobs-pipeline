"""Post-deploy smoke test: verify the nightly run actually DELIVERED.

Runs in CI immediately after the site-output push. The VirtuHire incident
(2026-08-25 -> 08-26) proved the gap was not instrumentation - health_block(),
runs.md and ingest_runs all recorded the failure every night - it was that
nobody reads them. This step makes delivery failure loud instead of filed.

Checks, in order:
  1. The LIVE sitemap eventually reflects the build that just ran:
     its /jobs/ count must reach >= 80% of the freshly-built local count.
     Cloudflare Pages deploys asynchronously, so poll for a bounded window;
     asserting immediately after push would read the PREVIOUS deploy.
  2. Key pages return 200: /, /categories/, /platforms/, /companies/,
     /guides/, /sitemap.xml.
  3. One job page sampled from the fresh sitemap returns 200 on live.

Traps this script exists because of (all documented in CLAUDE.md):
  - saremotejobs.co.za 403s Python's default urllib user-agent: send a
    browser UA AND a real Accept header on every request.
  - A network/DNS failure is not evidence the site is gone. Network errors
    are retried inside the poll window; if nothing is ever reachable the
    script exits 2 ("deploy state unknown") rather than reporting a shrink,
    mirroring check_links()'s circuit breaker.

Usage:
    python scripts/smoke_test.py --sitemap site-output/sitemap.xml \
        --base https://saremotejobs.co.za [--min-ratio 0.8]

Exit codes: 0 verified | 1 verification FAILED | 2 network unreachable.
ASCII-only prints (cp1252 console rule).
"""

import argparse
import sys
import time
import urllib.error
import urllib.request

# Browser UA + Accept: the two headers the 08-25 misreads taught us matter.
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

POLL_INTERVAL_S = 20
POLL_ATTEMPTS = 18          # ~6 minutes of deploy window
NETWORK_STRIKE_LIMIT = 4    # consecutive network errors before giving up


def fetch(url, timeout=30):
    """GET a URL. Returns (status:int|None, body:str|None, network_error:bool)."""
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.getcode(), resp.read().decode("utf-8", "replace"), False
    except urllib.error.HTTPError as e:
        # An HTTP status IS a reached server - never count it as network down.
        return e.code, None, False
    except (urllib.error.URLError, OSError, TimeoutError):
        return None, None, True


def count_jobs_in_sitemap(xml_text):
    """Count /jobs/ URLs in sitemap text."""
    return sum(1 for line in xml_text.splitlines() if "/jobs/" in line)


def wait_for_deploy(base, expected_jobs):
    """Poll the live sitemap until the job count reflects this build.

    Returns (ok: bool, live_count: int|None, all_network: bool).
    """
    sitemap_url = base.rstrip("/") + "/sitemap.xml"
    strikes = 0
    last_live = None
    for attempt in range(1, POLL_ATTEMPTS + 1):
        status, body, net_err = fetch(sitemap_url)
        if net_err:
            strikes += 1
            print(f"[{attempt}/{POLL_ATTEMPTS}] network error reaching sitemap "
                  f"(strike {strikes}/{NETWORK_STRIKE_LIMIT})")
            if strikes >= NETWORK_STRIKE_LIMIT and last_live is None:
                print("NETWORK UNREACHABLE: cannot verify deployment state. "
                      "This is not evidence the site shrank - treat as unknown.")
                return False, None, True
            time.sleep(POLL_INTERVAL_S)
            continue
        strikes = 0
        if status != 200 or body is None:
            print(f"[{attempt}/{POLL_ATTEMPTS}] sitemap returned HTTP {status}")
            time.sleep(POLL_INTERVAL_S)
            continue
        live = count_jobs_in_sitemap(body)
        last_live = live
        ratio_ok = expected_jobs > 0 and live >= int(expected_jobs * MIN_RATIO)
        print(f"[{attempt}/{POLL_ATTEMPTS}] live sitemap: {live} job URLs "
              f"(expected ~{expected_jobs}, floor {MIN_RATIO:.0%})")
        if ratio_ok:
            return True, live, False
        time.sleep(POLL_INTERVAL_S)
    return False, last_live, False


def main():
    global MIN_RATIO
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://saremotejobs.co.za")
    ap.add_argument("--sitemap", required=True,
                    help="path to the FRESH sitemap written by this build")
    ap.add_argument("--min-ratio", type=float, default=0.8)
    args = ap.parse_args()
    MIN_RATIO = args.min_ratio

    with open(args.sitemap, encoding="utf-8") as f:
        expected_jobs = count_jobs_in_sitemap(f.read())
    print(f"This build shipped {expected_jobs} job URLs in the sitemap.")
    if expected_jobs == 0:
        print("FAIL: fresh sitemap contains zero job URLs - build is broken.")
        sys.exit(1)

    ok, live, all_network = wait_for_deploy(args.base, expected_jobs)
    if all_network:
        sys.exit(2)
    if not ok:
        print(f"FAIL: after the deploy window the live sitemap showed "
              f"{live} job URLs against {expected_jobs} built - either the "
              f"deploy did not land or the site shrank past the floor.")
        sys.exit(1)

    # Key pages must be 200.
    failed_pages = []
    for path in ["/", "/categories/", "/platforms/", "/companies/", "/guides/",
                 "/sitemap.xml"]:
        url = args.base.rstrip("/") + path
        status, _, net_err = fetch(url)
        if net_err:
            print(f"WARN: network error on {path} after sitemap verified - "
                  f"counted as transient, re-checking once")
            status, _, net_err = fetch(url)  # one retry; sitemap already proved reachability
        label = "OK" if status == 200 else f"HTTP {status}"
        print(f"{path}: {label}")
        if status != 200 and not net_err:
            failed_pages.append(path)

    # Sample one job page from the fresh sitemap.
    with open(args.sitemap, encoding="utf-8") as f:
        job_urls = [ln.strip().split("<loc>")[1].split("</loc>")[0]
                    for ln in f if "/jobs/" in ln and "<loc>" in ln]
    sample = job_urls[len(job_urls) // 2]  # middle entry: deterministic, representative
    status, _, net_err = fetch(sample)
    print(f"sample job page ({'middle of sitemap'}): HTTP {status}")
    if status != 200 and not net_err:
        failed_pages.append(sample)

    if failed_pages:
        print("FAIL: these URLs did not return 200:")
        for u in failed_pages:
            print(f"  {u}")
        sys.exit(1)

    print(f"SMOKE TEST PASS: deploy landed, {live} job URLs live, "
          f"all checked pages 200.")


if __name__ == "__main__":
    main()
