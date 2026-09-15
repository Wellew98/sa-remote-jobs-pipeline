"""Tell IndexNow which pages are NEW, after the site has actually deployed.

IndexNow is a push protocol: instead of waiting to be crawled, we post a list
of URLs and the participating engines fetch them. Bing, Yandex, Seznam and
Naver consume it. GOOGLE DOES NOT - they trialled it and never adopted it, so
nothing in this file moves anything in Google. It was added because Bing
Webmaster Tools flagged it (2026-09-15) on a property with almost no crawl of
the site yet, not because it answers the guides-not-indexed problem.

Three things here are not obvious and each one is a way to get this wrong.

1. WHY ONLY ADDED FILES, NEVER MODIFIED ONES.
   Every page carries site-wide counters in its nav and footer, so a nightly
   rebuild rewrites essentially the whole site. Measured over the last three
   nightly commits in the site repo: 1,455 / 1,460 / 1,439 files modified,
   against 14 / 0 / 46 added. Submitting the modified set would push ~1,450
   URLs every night and call it "changed content". That is what a spam filter
   is for, and IndexNow's own guidance is to send new and genuinely updated
   URLs only. So this reads git status letters: A (added) and R (renamed), and
   ignores M entirely. New job pages, new company pages and new guides are
   exactly what we want Bing to hear about, and that is 14-46 a night.

2. WHY IT RUNS AFTER THE PUSH, AND POLLS BEFORE POSTING.
   The key file has to be fetchable at its published location or the
   submission is thrown away. Measured against the live endpoint on
   2026-09-15, BEFORE the key file existed: it answered 202, not 403. So the
   refusal is not synchronous - the endpoint accepts the list and validates
   the key later, when it goes to crawl. That makes the failure mode worse,
   not better: a submission posted while the key file is missing looks
   successful in our log and is silently discarded at their end.
   The site is a separate repo deployed by Cloudflare Pages ON PUSH, so at
   the moment update_pipeline.py finishes pushing, the key file is committed
   but not yet served. Polling the real URL until it answers with the key is
   what makes the 202 mean something. A blind sleep would be guessing; this
   verifies (Rule 4).

3. WHY THE FETCH SETS A USER-AGENT.
   saremotejobs.co.za 403s the default Python urllib UA. A key-file check
   without one fails in a way that looks exactly like the key file missing.

Nothing here is allowed to fail the pipeline. The site is already live and
correct by the time this runs; a search engine not being notified is worth a
warning, never a red run.

Usage:
  python ping_indexnow.py                 # new URLs from the site repo's last commit
  python ping_indexnow.py --seed          # every durable (non-job) URL, one-time
  python ping_indexnow.py --dry-run       # print what would be sent, send nothing
"""

import os, sys, json, time, argparse, subprocess
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_OUTPUT = os.path.join(ROOT, "site-output")

HOST = "saremotejobs.co.za"
BASE = "https://saremotejobs.co.za"

# Published at BASE/<key>.txt by build_site.py, which is the only reason this
# constant lives in a module both files can import. It is NOT a secret - the
# protocol requires it to be world-readable at that URL - so it belongs in the
# repo rather than in .env, where a missing value would silently disable this.
INDEXNOW_KEY = "c498d6b0461bbaadce50195be90d46bc"
KEY_URL = "%s/%s.txt" % (BASE, INDEXNOW_KEY)

ENDPOINT = "https://api.indexnow.org/indexnow"

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

# A guard, not a target. If the added-file detection ever goes wrong the way
# the modified set would, this stops us posting the entire site by accident.
MAX_URLS = 1000

KEY_WAIT_SECONDS = 300
KEY_POLL_EVERY = 15


def page_url(path):
    """site-output relative path -> public URL, matching the build's own shape."""
    path = path.replace(os.sep, "/")
    if not path.endswith(".html"):
        return None
    if path == "index.html":
        return BASE + "/"
    if path.endswith("/index.html"):
        return "%s/%s/" % (BASE, path[:-len("/index.html")])
    return "%s/%s" % (BASE, path)


def new_urls_from_last_commit():
    """URLs for pages ADDED (or renamed into place) by the site repo's HEAD commit.

    Deliberately not --name-only: the letter is the whole point. See note 1.
    """
    try:
        out = subprocess.run(
            ["git", "diff", "--name-status", "HEAD~1", "HEAD"],
            cwd=SITE_OUTPUT, capture_output=True, text=True, timeout=120)
    except Exception as e:
        print("IndexNow: could not read the site repo's last commit (%s)" % e)
        return []
    if out.returncode != 0:
        print("IndexNow: git diff failed in site-output - %s"
              % (out.stderr or "").strip()[:200])
        return []

    urls = []
    for line in out.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status = parts[0]
        # A rename lists old and new paths; the new one is the live URL.
        path = parts[-1]
        if not (status.startswith("A") or status.startswith("R")):
            continue
        # /go/ is Disallow'd in robots.txt - never ask an engine to fetch one.
        if path.startswith("go/") or path == "404.html":
            continue
        u = page_url(path)
        if u:
            urls.append(u)
    return urls


def durable_urls():
    """Every non-job URL in the built sitemap: home, guides, companies, hubs.

    The seed set. Job pages are excluded deliberately - there are ~1,290 of
    them, they churn, and they are not what a cold property should be told
    about first.
    """
    sm = os.path.join(SITE_OUTPUT, "sitemap.xml")
    if not os.path.exists(sm):
        print("IndexNow: no built sitemap at %s" % sm)
        return []
    import re
    xml = open(sm, encoding="utf-8").read()
    urls = re.findall(r"<loc>([^<]+)</loc>", xml)
    return [u for u in urls if "/jobs/" not in u]


def key_file_live(timeout=15):
    """True once BASE/<key>.txt serves the key itself."""
    req = Request(KEY_URL, headers={"User-Agent": UA,
                                    "Accept": "text/plain,*/*"})
    try:
        with urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace").strip() == INDEXNOW_KEY
    except (HTTPError, URLError, OSError):
        return False


def wait_for_key_file():
    """Cloudflare Pages deploys after the push; give it time, then give up.

    Giving up is not a failure. The key file stays committed, so the next run
    finds it already live and that run's submission goes through.
    """
    deadline = time.time() + KEY_WAIT_SECONDS
    while True:
        if key_file_live():
            return True
        if time.time() >= deadline:
            return False
        print("IndexNow: key file not served yet, waiting %ds" % KEY_POLL_EVERY)
        time.sleep(KEY_POLL_EVERY)


def submit(urls):
    payload = json.dumps({
        "host": HOST,
        "key": INDEXNOW_KEY,
        "keyLocation": KEY_URL,
        "urlList": urls,
    }).encode("utf-8")
    req = Request(ENDPOINT, data=payload, method="POST",
                  headers={"Content-Type": "application/json; charset=utf-8",
                           "User-Agent": UA})
    try:
        with urlopen(req, timeout=60) as r:
            print("IndexNow: submitted %d URL(s) - HTTP %d %s"
                  % (len(urls), r.status,
                     "accepted, key validation pending" if r.status == 202 else "ok"))
            return True
    except HTTPError as e:
        # Documented: 400 bad request, 403 key not valid, 422 URLs do not
        # match the host, 429 too many. In practice a bad key came back 202
        # (see note 2), so a clean response here is not proof of acceptance.
        body = ""
        try:
            body = e.read().decode("utf-8", "replace")[:300]
        except Exception:
            pass
        print("IndexNow: endpoint refused the submission - HTTP %d %s"
              % (e.code, body))
        return False
    except (URLError, OSError) as e:
        print("IndexNow: could not reach the endpoint (%s)" % e)
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", action="store_true",
                    help="submit every durable (non-job) URL instead of the new ones")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    urls = durable_urls() if args.seed else new_urls_from_last_commit()

    if not urls:
        print("IndexNow: nothing new to submit")
        return 0

    if len(urls) > MAX_URLS:
        print("IndexNow: %d URLs is past the %d sanity cap - submitting nothing. "
              "Check what marked that many pages as added."
              % (len(urls), MAX_URLS))
        return 0

    print("IndexNow: %d URL(s) to submit" % len(urls))
    for u in urls[:10]:
        print("  %s" % u)
    if len(urls) > 10:
        print("  ... and %d more" % (len(urls) - 10))

    if args.dry_run:
        print("IndexNow: --dry-run, nothing sent")
        return 0

    if not wait_for_key_file():
        print("IndexNow: %s never came back with the key inside %ds. "
              "Nothing submitted; the next run will retry."
              % (KEY_URL, KEY_WAIT_SECONDS))
        return 0

    submit(urls)
    return 0


if __name__ == "__main__":
    sys.exit(main())
