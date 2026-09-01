"""Employer-demand measurement - one DataForSEO call, two locations.

Written 2026-08-31 to gate the /hire-south-africans/ decision. The MCP tool
truncates its result array at 10 rows, so this goes to the REST endpoint
directly, the same way the 106-keyword job-seeker batch was run.

Credentials come from ~/.claude/settings.json (mcpServers.dataforseo.env),
which is where the official installer puts them. They are never printed.

ASCII-only in prints - the Windows console is cp1252.
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request

sys.stdout.reconfigure(errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
KEYWORDS_FILE = os.path.join(HERE, "keywords_employer.txt")
RAW_OUT = os.path.join(HERE, "raw_search_volume_employer_2026-08-31.json")
LEDGER = os.path.join(HERE, "data", "dataforseo-spend-ledger.json")
ENDPOINT = "https://api.dataforseo.com/v3/keywords_data/google_ads/search_volume/live"
LOCATIONS = ["South Africa", "United Kingdom"]


def credentials():
    path = os.path.expanduser("~/.claude/settings.json")
    with open(path, encoding="utf-8") as fh:
        settings = json.load(fh)
    env = settings["mcpServers"]["dataforseo"]["env"]
    return env["DATAFORSEO_USERNAME"], env["DATAFORSEO_PASSWORD"]


def keywords():
    out = []
    with open(KEYWORDS_FILE, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#"):
                out.append(line)
    return out


def main():
    kws = keywords()
    print("keywords: %d" % len(kws))
    print("locations: %s" % ", ".join(LOCATIONS))

    # The live endpoint rejects a multi-task body with
    # "You can set only one task at a time" - and that rejection costs $0 and
    # returns result: None, which reads exactly like a genuine zero. One
    # request per location, and each task's status_code is checked below.
    user, password = credentials()
    token = base64.b64encode(("%s:%s" % (user, password)).encode()).decode()
    # Re-running must not re-bill a location that already came back 20000.
    # Each successful task is $0.09; the whole balance is under a dollar.
    done = {}
    if os.path.exists(RAW_OUT):
        with open(RAW_OUT, encoding="utf-8") as fh:
            for task in (json.load(fh).get("tasks") or []):
                if task.get("status_code") == 20000:
                    done[(task.get("data") or {}).get("location_name")] = task

    merged = {"tasks": []}
    for loc in LOCATIONS:
        if loc in done:
            print("skip %s - already fetched, reusing saved task (no charge)" % loc)
            merged["tasks"].append(done[loc])
            continue
        body = [{"keywords": kws, "location_name": loc, "language_code": "en"}]
        req = urllib.request.Request(
            ENDPOINT,
            data=json.dumps(body).encode(),
            headers={"Authorization": "Basic " + token,
                     "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                payload = json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            print("HTTP %s: %s" % (exc.code, exc.read().decode()[:400]))
            return 1
        merged["tasks"].extend(payload.get("tasks") or [])
        merged["status_code"] = payload.get("status_code")
    payload = merged
    payload["cost"] = sum(float(t.get("cost") or 0) for t in payload["tasks"])

    with open(RAW_OUT, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1)
    print("raw saved: %s" % os.path.basename(RAW_OUT))

    print("\nstatus: %s  cost: $%s" % (payload.get("status_code"),
                                       payload.get("cost")))

    ledger_rows = []
    for task in payload.get("tasks") or []:
        data = task.get("data") or {}
        loc = data.get("location_name", "?")
        rows = task.get("result") or []
        cost = task.get("cost")
        if cost and loc not in done:
            ledger_rows.append({
                "endpoint": "keywords_data/google_ads/search_volume/live",
                "cost": cost,
                "note": "employer demand check - %s" % loc,
            })
        if task.get("status_code") != 20000:
            print("\n" + "=== %s : TASK FAILED (%s %s) - NOT a zero ==="
                  % (loc, task.get("status_code"), task.get("status_message")))
            continue
        withvol = [r for r in rows if r.get("search_volume")]
        total = sum(r["search_volume"] for r in withvol)
        print("\n=== %s : %d rows, %d with volume, %d total searches/mo, cost $%s ==="
              % (loc, len(rows), len(withvol), total, cost))
        for r in sorted(withvol, key=lambda r: -r["search_volume"]):
            print("   %-6s cpc=%-6s comp=%-8s %s"
                  % (r["search_volume"], r.get("cpc"),
                     r.get("competition"), r["keyword"]))
        if not withvol:
            print("   (no Google Ads volume on any of the %d keywords)" % len(rows))

    if os.path.exists(LEDGER):
        with open(LEDGER, encoding="utf-8") as fh:
            existing = json.load(fh)
    else:
        existing = []
    existing.extend(ledger_rows)
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(existing, fh, indent=1)
    spent = sum(float(e.get("cost") or 0) for e in existing)
    print("\nledger updated: %d calls, $%.4f total spent" % (len(existing), spent))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
