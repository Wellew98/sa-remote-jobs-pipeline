"""Keyword difficulty for the employer terms that showed real volume.

Runs only on the survivors of the search-volume pass - 13 keywords - in both
South Africa and the United Kingdom. Cheap ($0.01 a batch) but decisive: a
no-backlink domain cannot rank a difficulty-60 term whatever the volume.
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request

sys.stdout.reconfigure(errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
VOL_IN = os.path.join(HERE, "raw_search_volume_employer_2026-08-31.json")
RAW_OUT = os.path.join(HERE, "raw_difficulty_employer_2026-08-31.json")
LEDGER = os.path.join(HERE, "data", "dataforseo-spend-ledger.json")
ENDPOINT = "https://api.dataforseo.com/v3/dataforseo_labs/google/bulk_keyword_difficulty/live"
LOCATIONS = ["South Africa", "United Kingdom"]


def credentials():
    with open(os.path.expanduser("~/.claude/settings.json"), encoding="utf-8") as fh:
        env = json.load(fh)["mcpServers"]["dataforseo"]["env"]
    return env["DATAFORSEO_USERNAME"], env["DATAFORSEO_PASSWORD"]


def survivors():
    with open(VOL_IN, encoding="utf-8") as fh:
        payload = json.load(fh)
    keep = {}
    for task in payload.get("tasks") or []:
        if task.get("status_code") != 20000:
            continue
        loc = (task.get("data") or {}).get("location_name")
        for row in task.get("result") or []:
            if row.get("search_volume"):
                keep.setdefault(row["keyword"], {})[loc] = row["search_volume"]
    return keep


def main():
    vol = survivors()
    kws = sorted(vol)
    print("survivors with volume in at least one country: %d" % len(kws))

    user, password = credentials()
    token = base64.b64encode(("%s:%s" % (user, password)).encode()).decode()
    merged = {"tasks": []}
    for loc in LOCATIONS:
        body = [{"keywords": kws, "location_name": loc, "language_code": "en"}]
        req = urllib.request.Request(
            ENDPOINT, data=json.dumps(body).encode(),
            headers={"Authorization": "Basic " + token,
                     "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                merged["tasks"].extend(json.loads(resp.read().decode()).get("tasks") or [])
        except urllib.error.HTTPError as exc:
            print("HTTP %s: %s" % (exc.code, exc.read().decode()[:400]))
            return 1

    with open(RAW_OUT, "w", encoding="utf-8") as fh:
        json.dump(merged, fh, indent=1)

    ledger_rows = []
    diff = {}
    for task in merged["tasks"]:
        loc = (task.get("data") or {}).get("location_name", "?")
        if task.get("status_code") != 20000:
            print("%s : TASK FAILED (%s %s) - NOT a zero"
                  % (loc, task.get("status_code"), task.get("status_message")))
            continue
        if task.get("cost"):
            ledger_rows.append({
                "endpoint": "dataforseo_labs/google/bulk_keyword_difficulty/live",
                "cost": task["cost"],
                "note": "employer difficulty - %s" % loc})
        for item in (task.get("result") or [{}])[0].get("items") or []:
            diff.setdefault(item["keyword"], {})[loc] = item.get("keyword_difficulty")

    print("\n%-42s %-9s %-9s %-6s %-6s" % ("KEYWORD", "vol ZA", "vol UK", "KD ZA", "KD UK"))
    print("-" * 80)
    rows = sorted(kws, key=lambda k: -(vol[k].get("South Africa", 0) + vol[k].get("United Kingdom", 0)))
    for k in rows:
        print("%-42s %-9s %-9s %-6s %-6s" % (
            k[:42],
            vol[k].get("South Africa", "-"),
            vol[k].get("United Kingdom", "-"),
            diff.get(k, {}).get("South Africa", "-"),
            diff.get(k, {}).get("United Kingdom", "-")))

    if os.path.exists(LEDGER):
        with open(LEDGER, encoding="utf-8") as fh:
            existing = json.load(fh)
    else:
        existing = []
    existing.extend(ledger_rows)
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(existing, fh, indent=1)
    print("\nledger: %d calls, $%.4f total spent"
          % (len(existing), sum(float(e.get("cost") or 0) for e in existing)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
