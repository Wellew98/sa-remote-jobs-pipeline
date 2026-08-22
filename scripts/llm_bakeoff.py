"""llm_bakeoff.py — measure a candidate model against the incumbent before switching.

WHY
DeepSeek's price rose and the project moved to free tiers. Switching the model
that decides SA eligibility is not something to do on faith, so this measures it
first. The database already holds thousands of postings DeepSeek has normalised;
that is a ready-made comparison set costing nothing to reuse.

WHAT IT IS NOT
This reports AGREEMENT, not accuracy. DeepSeek's stored answer is the incumbent,
not ground truth - it has been wrong before (see the "Remote (Global)" rows in
CLAUDE.md). A disagreement is a prompt to go and look, not proof the candidate is
wrong. Hand-check a sample of disagreements before trusting any number here.

The safe direction: the verbatim validator rejects a paraphrased quote, so a
weaker model loses YIELD, not integrity. Watch "validator pass" as closely as
"eligibility agreement".

Usage:
  python llm_bakeoff.py --limit 40
  python llm_bakeoff.py --limit 40 --providers cerebras,gemini
  python llm_bakeoff.py --limit 20 --source somewhere --show-disagreements

ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import argparse
import json
import sqlite3
import time

import llm_provider
import normalise_jobs as N


def sample(db, limit, source=None):
    """Rows that already have a normalised counterpart, spread across sources."""
    sql = """SELECT r.id, r.source, r.source_uid, r.payload,
                    j.sa_eligibility, j.is_published, j.salary_min, j.salary_currency
             FROM raw_jobs r JOIN jobs j ON j.raw_job_id = r.id
             WHERE j.sa_eligibility IS NOT NULL"""
    params = []
    if source:
        sql += " AND r.source = ?"
        params.append(source)
    # Deterministic spread rather than the first N of one source.
    sql += " ORDER BY (r.id * 2654435761) % 1000003 LIMIT ?"
    params.append(limit)
    return db.execute(sql, params).fetchall()


def run_one(provider_name, posting_text, allow_paid):
    t0 = time.monotonic()
    try:
        content, meta = llm_provider.complete(
            N.SYSTEM_PROMPT, posting_text, temperature=0,
            allow_paid=allow_paid, only=[provider_name])
    except Exception as e:
        return {"error": "call: %s" % str(e)[:120], "secs": time.monotonic() - t0}
    out = {"secs": time.monotonic() - t0, "meta": meta}
    try:
        out["parsed"] = json.loads(content)
    except json.JSONDecodeError as e:
        out["error"] = "json: %s" % e
        return out
    ok, reason = N.validate(out["parsed"], posting_text)
    out["valid"] = ok
    out["reason"] = reason
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=30)
    ap.add_argument("--source", default=None)
    ap.add_argument("--providers", default="cerebras,gemini")
    ap.add_argument("--allow-paid", action="store_true",
                    help="include PAID providers. Off by default.")
    ap.add_argument("--show-disagreements", action="store_true")
    args = ap.parse_args()

    llm_provider.load_env()
    names = [n.strip() for n in args.providers.split(",") if n.strip()]
    usable = {p["name"] for p in llm_provider.available(allow_paid=args.allow_paid)}
    missing = [n for n in names if n not in usable]
    if missing:
        print("SKIPPING (no key, or paid and --allow-paid not set): %s" % ", ".join(missing))
        names = [n for n in names if n in usable]
    if not names:
        raise SystemExit("No usable providers.")

    db = sqlite3.connect(N.DB_PATH)
    rows = sample(db, args.limit, args.source)
    print("Comparing %d postings against the incumbent stored answer." % len(rows))
    print("Providers: %s\n" % ", ".join(names))

    stats = {n: {"parse_fail": 0, "call_fail": 0, "invalid": 0, "elig_match": 0,
                 "pub_match": 0, "n": 0, "returned": 0, "secs": 0.0, "tin": 0,
                 "tout": 0, "cost": 0.0, "diffs": [], "errors": []} for n in names}

    for i, (rid, source, uid, payload, inc_elig, inc_pub, inc_sal, inc_cur) in enumerate(rows, 1):
        raw = json.loads(payload)
        posting_text = N.build_posting_text(raw)
        for n in names:
            s = stats[n]
            s["n"] += 1
            r = run_one(n, posting_text, args.allow_paid)
            s["secs"] += r["secs"]
            m = r.get("meta") or {}
            u = m.get("usage") or {}
            s["tin"] += u.get("prompt_tokens", 0)
            s["tout"] += u.get("completion_tokens", 0)
            s["cost"] += m.get("cost_usd", 0.0)
            if r.get("error"):
                s["call_fail" if r["error"].startswith("call") else "parse_fail"] += 1
                s["errors"].append(r["error"][:150])
                continue
            s["returned"] += 1
            if not r.get("valid"):
                s["invalid"] += 1
            got = r["parsed"].get("sa_eligibility")
            if got == inc_elig:
                s["elig_match"] += 1
            else:
                s["diffs"].append((source, uid, inc_elig, got,
                                   (r["parsed"].get("sa_evidence") or "")[:70]))
            # publishable = eligible AND the validator let it through
            cand_pub = 1 if (got in ("explicit", "global") and r.get("valid")) else 0
            if cand_pub == (1 if inc_pub else 0):
                s["pub_match"] += 1
        if i % 10 == 0:
            print("  ...%d/%d" % (i, len(rows)))

    print("\n" + "=" * 74)
    print("%-14s %5s %6s %7s %9s %8s %7s %8s" % (
        "provider", "sent", "got", "failed", "elig-agr", "pub-agr", "sec/job", "cost"))
    for n in names:
        s = stats[n]
        # Agreement is measured over calls that RETURNED. Dividing by attempts
        # mixes "the model disagreed" with "the request never landed", and the
        # first run of this harness reported 30% when the real figure among
        # answered calls was 75%.
        got = max(s["returned"], 1)
        d = max(s["n"], 1)
        print("%-14s %5d %6d %7d %8.0f%% %7.0f%% %7.1f %8s" % (
            n, s["n"], s["returned"], s["call_fail"] + s["parse_fail"],
            100.0 * s["elig_match"] / got, 100.0 * s["pub_match"] / got,
            s["secs"] / d,
            "free" if s["cost"] == 0 else "$%.4f est" % s["cost"]))
        print("               invalid (failed the verbatim check): %d of %d returned"
              % (s["invalid"], s["returned"]))
        print("               tokens/job: in=%d out=%d"
              % (s["tin"] / got, s["tout"] / got))
        if s["errors"]:
            from collections import Counter
            for msg, c in Counter(e.split(":")[0] for e in s["errors"]).most_common(3):
                print("               FAILED x%d: %s" % (c, msg[:90]))

    for n in names:
        d = stats[n]["diffs"]
        if not d:
            continue
        print("\n%s disagreed with the incumbent on %d of %d:" % (n, len(d), stats[n]["n"]))
        show = d if args.show_disagreements else d[:8]
        for source, uid, inc, got, ev in show:
            print("  %-18s %-38s %-9s -> %-9s %s" % (source[:18], uid[:38], inc, got, ev))
        if len(d) > len(show):
            print("  ... %d more (--show-disagreements)" % (len(d) - len(show)))

    print("\nAgreement is not accuracy. Read the disagreements before trusting this.")
    db.close()


if __name__ == "__main__":
    main()
