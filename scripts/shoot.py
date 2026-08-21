"""Screenshot the built site. Dev tool, not part of the pipeline.

Serves site-output/ over HTTP (every href is root-relative, so file:// renders
unstyled) and captures each page shape at desktop and phone widths with
Playwright. Also reports horizontal overflow per page, which is the single
most common mobile defect and is invisible in a full-page screenshot.

    python scripts/shoot.py                 # all shapes, both widths
    python scripts/shoot.py --only home     # one shape
    python scripts/shoot.py --tag baseline  # name the run

Needs the Playwright interpreter, not the pipeline venv:
    C:/Users/DELL/AppData/Local/Python/bin/python.exe scripts/shoot.py
"""
import argparse
import functools
import http.server
import json
import os
import socketserver
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site-output"
PORT = 8123

# One entry per page SHAPE, not per page. Adding a tenth agency does not need
# a tenth entry here; a new kind of layout does.
SHAPES = [
    ("home",          "/",                          "homepage"),
    ("platform-many", "/companies/somewhere/",      "platform page, 427 roles"),
    ("platform-zero", "/companies/hiresava/",       "platform page, zero roles"),
    ("platform-cat",  "/agencies/",                 "platform category index"),
    ("companies",     "/companies/",                "companies directory"),
    ("category",      "/categories/software-it/",   "job category"),
    ("job",           None,                         "single job page"),
    ("guides",        "/guides/",                   "guides index"),
    ("notfound",      "/404.html",                  "404"),
]

VIEWPORTS = [
    ("desktop", dict(viewport={"width": 1440, "height": 900}, device_scale_factor=1)),
    ("mobile",  dict(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                     is_mobile=True, has_touch=True,
                     user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                                "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")),
]


def pick_job_path():
    """Any real job page. Slugs are content-hashed, so it cannot be hardcoded."""
    jobs = SITE / "jobs"
    if not jobs.is_dir():
        return None
    for d in sorted(jobs.iterdir()):
        if (d / "index.html").exists():
            return "/jobs/%s/" % d.name
    return None


def serve(port=PORT):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler,
                                directory=str(SITE))
    handler.log_message = lambda *a, **k: None
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", port), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def shoot(page, url, out, folds=0):
    page.goto(url, wait_until="networkidle", timeout=60000)
    # Archivo and Source Sans 3 come from Google Fonts. Shooting before they
    # land captures system fallbacks and misrepresents the typography.
    page.evaluate("() => document.fonts.ready")
    page.wait_for_timeout(250)
    if folds:
        # Top N screenfuls only. A 12,000px full-page phone shot scaled to fit
        # is unreadable; the top of the page is what needs judging anyway.
        vp = page.viewport_size
        h = min(vp["height"] * folds, page.evaluate("document.documentElement.scrollHeight"))
        page.screenshot(path=str(out), clip={"x": 0, "y": 0, "width": vp["width"], "height": h})
    else:
        page.screenshot(path=str(out), full_page=True)
    return page.evaluate("""() => ({
        overflow: Math.max(0, document.documentElement.scrollWidth - window.innerWidth),
        // html{overflow-x:hidden} hides real overflow from scrollWidth, so
        // measure the offenders directly instead of trusting the document.
        wide: [...document.querySelectorAll('body *')]
            .filter(el => el.getBoundingClientRect().right > window.innerWidth + 1)
            .slice(0, 5)
            .map(el => (el.tagName + '.' + (el.className || '')).slice(0, 60)
                 + ' +' + Math.round(el.getBoundingClientRect().right - window.innerWidth) + 'px'),
        height: document.documentElement.scrollHeight,
        h1: (document.querySelector('h1') || {}).innerText || '',
        h1font: document.querySelector('h1')
            ? getComputedStyle(document.querySelector('h1')).fontFamily : '',
        title: document.title
    })""")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.environ.get("SHOOT_OUT", ""))
    ap.add_argument("--tag", default="shot")
    ap.add_argument("--only", default="")
    ap.add_argument("--folds", type=int, default=0,
                    help="capture only the top N screenfuls instead of the full page")
    ap.add_argument("--port", type=int, default=PORT,
                    help="port to serve on. Change it when another server is "
                         "already on the default, e.g. one left running for review")
    ap.add_argument("--path", default="",
                    help="shoot one arbitrary URL path instead of the shape list, "
                         "e.g. --path /jobs/some-slug/ - job pages vary far more "
                         "than the first one alphabetically shows")
    args = ap.parse_args()

    if not SITE.is_dir():
        sys.exit("site-output/ not found - run build_site.py first")

    out_dir = Path(args.out) if args.out else ROOT / ".shots"
    out_dir = out_dir / args.tag
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.path:
        shapes = [("custom", args.path, args.path)]
    else:
        shapes = [s for s in SHAPES if not args.only or s[0] == args.only]
        if not shapes:
            sys.exit("no shape matching --only %s" % args.only)

    from playwright.sync_api import sync_playwright

    httpd = serve(args.port)
    print("serving %s on http://127.0.0.1:%d" % (SITE, args.port))
    report = {}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for vp_name, vp_args in VIEWPORTS:
                ctx = browser.new_context(**vp_args)
                page = ctx.new_page()
                for key, path, label in shapes:
                    if path is None:
                        path = pick_job_path()
                        if path is None:
                            print("  SKIP %-14s no job pages built" % key)
                            continue
                    url = "http://127.0.0.1:%d%s" % (args.port, path)
                    out = out_dir / ("%s.%s.png" % (key, vp_name))
                    try:
                        info = shoot(page, url, out, folds=args.folds)
                    except Exception as exc:
                        print("  FAIL %-14s %-8s %s" % (key, vp_name, exc))
                        continue
                    info.update(path=path, label=label, file=out.name)
                    report.setdefault(key, {})[vp_name] = info
                    flag = "  OVERFLOW %dpx" % info["overflow"] if info["overflow"] else ""
                    if info["wide"]:
                        flag += "  WIDE: " + "; ".join(info["wide"])
                    print("  ok   %-14s %-8s %5dpx tall%s"
                          % (key, vp_name, info["height"], flag))
                ctx.close()
            browser.close()
    finally:
        httpd.shutdown()

    (out_dir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("wrote %d shots to %s" % (sum(len(v) for v in report.values()), out_dir))

    bad = [(k, v) for k, vs in report.items() for v in vs.values()
           if v["overflow"] or v["wide"]]
    if bad:
        print("horizontal overflow on %d view(s):" % len(bad))
        for k, v in bad:
            print("  %s %s +%dpx %s" % (k, v["file"], v["overflow"], "; ".join(v["wide"])))


if __name__ == "__main__":
    main()
