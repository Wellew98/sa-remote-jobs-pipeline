"""Read-only Search Console reporter for saremotejobs.co.za.

Complements the audit's indexation re-run (claude-seo's gsc_inspect.py, which
batches URL Inspection over seo/data/inspection-urls.txt). The PERFORMANCE side
was scripted nowhere, and it is what found the two 2026-08-31 findings: that all
20 employer queries land on /companies/ rather than on any company page, and
that the query distribution looks automated rather than human.

NOT part of update_pipeline.py. The 2026-08-29 nightly run took 1h36m against
timeout-minutes: 120, and a cancelled run saves no cache - adding a stage to
that budget is how the 08-22 -> 08-24 deadlock happened.

Credentials live outside the repo, in ~/.config/claude-seo/. Nothing here
prints or writes a key.

Usage:
    py -3 scripts/gsc_report.py --queries --pages
    py -3 scripts/gsc_report.py --join --since 90
    py -3 scripts/gsc_report.py --inspect https://saremotejobs.co.za/companies/

ASCII-only in print() - the Windows console is cp1252 under Task Scheduler.
Query strings are NOT our text, so stdout is reconfigured to replace anything
that will not encode: a single emoji in a job title has already killed one run
after it had done its work but before it could write the results.
"""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.stdout.reconfigure(errors="replace")

CONFIG = os.path.expanduser("~/.config/claude-seo/google-api.json")
DEFAULT_PROPERTY = "sc-domain:saremotejobs.co.za"
SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
API = "https://searchconsole.googleapis.com"

_creds = None


def credentials():
    """Service-account credentials. Imported lazily so --help works without
    google-auth installed."""
    global _creds
    if _creds is None:
        from google.oauth2 import service_account
        with open(CONFIG, encoding="utf-8") as fh:
            cfg = json.load(fh)
        _creds = service_account.Credentials.from_service_account_file(
            cfg["service_account_path"], scopes=[SCOPE])
    return _creds


def token():
    import google.auth.transport.requests as gtr
    creds = credentials()
    creds.refresh(gtr.Request())
    return creds.token


def prop():
    with open(CONFIG, encoding="utf-8") as fh:
        return json.load(fh).get("default_property", DEFAULT_PROPERTY)


def post(url, body):
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + token(),
                 "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        print("HTTP %s: %s" % (exc.code, exc.read().decode()[:400]))
        return {}


def analytics(dimensions, start, end, limit=200):
    url = "%s/webmasters/v3/sites/%s/searchAnalytics/query" % (
        API, urllib.parse.quote(prop(), safe=""))
    return post(url, {"startDate": start, "endDate": end,
                      "dimensions": dimensions, "rowLimit": limit}).get("rows") or []


def dates(since):
    end = dt.date.today()
    return (end - dt.timedelta(days=since)).isoformat(), end.isoformat()


def show(dim, label, start, end, limit=200):
    rows = analytics([dim], start, end, limit)
    total = sum(r["impressions"] for r in rows)
    print("\n=== %s : %d rows, %d impressions ===" % (label, len(rows), total))
    if not rows:
        print("   (no rows - Search Console reports nothing for this range)")
        return
    for r in rows:
        print("   impr=%-5s clicks=%-4s ctr=%-6.2f pos=%-5.1f  %s"
              % (r["impressions"], r["clicks"], r["ctr"] * 100,
                 r["position"], r["keys"][0][:88]))


def join(start, end, limit=500):
    """Which query earned an impression on which page.

    This is the cross that matters. Totals by page and totals by query each
    look reasonable on their own; only the join shows that the page carrying
    the impressions is not the page anyone assumed.
    """
    rows = analytics(["page", "query"], start, end, limit)
    agg = {}
    for r in rows:
        page, query = r["keys"]
        agg.setdefault(page, []).append((r["impressions"], r["position"], query))
    print("\n=== PAGE x QUERY : %d pairs ===" % len(rows))
    if not rows:
        print("   (no rows)")
        return
    for page, items in sorted(agg.items(), key=lambda kv: -sum(i for i, _, _ in kv[1])):
        print("\n%s   [%d impressions, %d queries]"
              % (page, sum(i for i, _, _ in items), len(items)))
        for imp, pos, query in sorted(items, reverse=True):
            print("     %-4s pos=%-5.1f %s" % (imp, pos, query[:88]))


def inspect(urls):
    endpoint = "%s/v1/urlInspection/index:inspect" % API
    print("\n=== URL INSPECTION ===")
    for url in urls:
        data = post(endpoint, {"inspectionUrl": url, "siteUrl": prop()})
        result = data.get("inspectionResult") or {}
        index = result.get("indexStatusResult") or {}
        rich = result.get("richResultsResult") or {}
        types = [t.get("richResultType") for t in (rich.get("detectedItems") or [])]
        print("  %s" % url)
        print("     verdict=%s | coverage=%s" % (index.get("verdict"),
                                                 index.get("coverageState")))
        print("     crawled=%s" % index.get("lastCrawlTime"))
        print("     rich=%s %s" % (rich.get("verdict"), types or "(none detected)"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--queries", action="store_true", help="top queries")
    ap.add_argument("--pages", action="store_true", help="pages earning impressions")
    ap.add_argument("--countries", action="store_true", help="impressions by country")
    ap.add_argument("--devices", action="store_true", help="impressions by device")
    ap.add_argument("--join", action="store_true", help="page x query cross")
    ap.add_argument("--inspect", nargs="+", metavar="URL", help="indexation per URL")
    ap.add_argument("--since", type=int, default=28, help="days back (default 28)")
    args = ap.parse_args()

    wanted = any([args.queries, args.pages, args.countries, args.devices,
                  args.join, args.inspect])
    if not wanted:
        ap.print_help()
        return 0

    start, end = dates(args.since)
    print("property: %s" % prop())
    print("range   : %s -> %s (%d days)" % (start, end, args.since))
    print("NOTE: Search Console lags roughly 2 days; the last day or two will")
    print("      read as zero even when it is not.")

    totals = analytics([], start, end)
    if totals:
        row = totals[0]
        print("\nTOTALS  clicks=%s impressions=%s ctr=%.2f%% avg position=%.1f"
              % (row["clicks"], row["impressions"], row["ctr"] * 100, row["position"]))
    else:
        print("\nTOTALS  no data in range")

    if args.queries:
        show("query", "QUERIES", start, end)
    if args.pages:
        show("page", "PAGES", start, end)
    if args.countries:
        show("country", "COUNTRIES", start, end, 50)
    if args.devices:
        show("device", "DEVICES", start, end, 10)
    if args.join:
        join(start, end)
    if args.inspect:
        inspect(args.inspect)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
