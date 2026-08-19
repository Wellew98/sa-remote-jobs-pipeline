"""
backfill_workplace_type.py — one-time (rerunnable) DeepSeek classification
pass for jobs.workplace_type where it's NULL, followed by RULE 3 enforcement.

Why this exists (CLAUDE.md OPEN TASKS, Task 2): 77 published jobs have
workplace_type=NULL. Root cause: scripts/scrape_mercor.py and a family of
now-superseded curated-insert scripts write straight into `jobs` with
is_published=1, bypassing normalise_jobs.py's LLM pipeline (and its strict
`publishable = eligible and workplace_type=='remote'` gate) entirely. RULE 3
("never publish an on-site or hybrid role") has therefore never actually been
checked for these 77 rows — they only look "published" because build_site.py
line ~797 has a bug that treats NULL workplace_type as equivalent to remote
(fixed separately, after this script runs clean — see plan).

This script classifies workplace_type from whatever text exists (title +
description + sa_evidence), then in the SAME PASS applies RULE 3: anything
that doesn't come back 'remote' gets unpublished. This is expected, by
design, to unpublish the majority of the affected rows — most of them carry
a single generated sentence with no work-arrangement language at all
(Mercor/Micro1's boilerplate), so the honest answer is "cannot determine",
which RULE 3 treats as not-safe-to-publish, exactly like normalise_jobs.py
already does for every other source.

Usage: python scripts/backfill_workplace_type.py [--limit N] [--dry-run] [--all]
  --all classifies unpublished NULL rows too (default: published only, since
  those are the only rows currently live in violation).
ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import json, sqlite3, os, sys, argparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(SCRIPTS)
DB_PATH = os.path.join(BASE, "data", "jobs.db")

BASE_URL = "https://api.deepseek.com"
MODEL = "deepseek-v4-flash"

ALLOWED_WORKPLACE = {"remote", "hybrid", "onsite"}  # null is also a valid model answer

SYSTEM_PROMPT = """You classify the work arrangement of a job posting. Return ONLY valid JSON:
{"workplace_type": "remote"|"hybrid"|"onsite"|null}

"remote"  The text explicitly states the role is fully remote / distributed /
          work-from-anywhere, with no requirement to be present at an office.
"hybrid"  The text requires some in-office presence alongside remote work.
"onsite"  The text requires being physically present at a specific office or
          location as the norm.
null      Cannot be determined from the text. DO NOT GUESS. A short, generic
          description that never mentions a work arrangement is null, not
          "remote" by default — silence is not evidence of remote."""


def load_env():
    env_path = os.path.join(BASE, ".env")
    if os.path.exists(env_path):
        for line in open(env_path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def call_deepseek(api_key, posting_text):
    req_body = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": posting_text},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0,
        "stream": False,
        "thinking": {"type": "disabled"},
    }
    req = Request(
        f"{BASE_URL}/chat/completions",
        data=json.dumps(req_body).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except HTTPError as e:
        return None, None, f"HTTP {e.code}: {e.read().decode('utf-8', errors='replace')[:200]}"
    except Exception as e:
        return None, None, f"Request error: {e}"
    msg = data["choices"][0]["message"]
    return msg.get("content", ""), data.get("usage", {}), None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--all", action="store_true", help="include unpublished jobs too")
    args = ap.parse_args()

    load_env()
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        print("FAIL: DEEPSEEK_API_KEY not set (checked .env)")
        sys.exit(1)

    db = sqlite3.connect(DB_PATH)
    where = "workplace_type IS NULL" if args.all else "workplace_type IS NULL AND is_published=1"
    rows = db.execute(f"""
        SELECT j.id, j.title, j.description, j.sa_evidence, c.name
        FROM jobs j JOIN companies c ON c.id = j.company_id
        WHERE {where}
    """).fetchall()
    if args.limit:
        rows = rows[:args.limit]

    print(f"Classifying workplace_type for {len(rows)} jobs {'(all)' if args.all else '(published only)'} "
          f"{'DRY-RUN' if args.dry_run else ''}...")

    dist = {"remote": 0, "hybrid": 0, "onsite": 0, None: 0}
    errors = 0
    unpublished = 0
    by_company_unpublished = {}
    usage_total = {"prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 0, "completion_tokens": 0}

    for i, (jid, title, desc, evidence, company) in enumerate(rows):
        text = f"TITLE: {title}\n\nDESCRIPTION:\n{desc or ''}\n\nSA_EVIDENCE:\n{evidence or ''}"[:6000]
        content, usage, err = call_deepseek(api_key, text)
        if err:
            print(f"  [{jid}] ERROR: {err}")
            errors += 1
            continue
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            print(f"  [{jid}] JSON parse error: {content[:100]}")
            errors += 1
            continue

        wtype = parsed.get("workplace_type")
        if wtype is not None and wtype not in ALLOWED_WORKPLACE:
            print(f"  [{jid}] Invalid workplace_type '{wtype}', treating as null")
            wtype = None

        dist[wtype] = dist.get(wtype, 0) + 1
        if usage:
            for k in usage_total:
                usage_total[k] += usage.get(k, 0)

        if not args.dry_run:
            db.execute("UPDATE jobs SET workplace_type=? WHERE id=?", (wtype, jid))
            if wtype != "remote":
                db.execute("UPDATE jobs SET is_published=0 WHERE id=? AND is_published=1", (jid,))
        if wtype != "remote":
            unpublished += 1
            by_company_unpublished[company] = by_company_unpublished.get(company, 0) + 1

        if (i + 1) % 25 == 0:
            if not args.dry_run:
                db.commit()
            print(f"  [{i+1}/{len(rows)}] dist={dist}")

    if not args.dry_run:
        db.commit()

    hit = usage_total["prompt_cache_hit_tokens"]
    miss = usage_total["prompt_cache_miss_tokens"]
    ct = usage_total["completion_tokens"]
    cost = (hit / 1e6) * 0.0028 + (miss / 1e6) * 0.14 + (ct / 1e6) * 0.28

    print(f"\n{'='*60}")
    print(f"WORKPLACE_TYPE BACKFILL {'DRY-RUN ' if args.dry_run else ''}COMPLETE")
    print(f"  Attempted: {len(rows)}  Errors: {errors}")
    print(f"  Classified as: remote={dist.get('remote',0)} hybrid={dist.get('hybrid',0)} "
          f"onsite={dist.get('onsite',0)} null/cannot-determine={dist.get(None,0)}")
    print(f"  Unpublished as a result (RULE 3): {unpublished}  {'(would be, dry-run)' if args.dry_run else ''}")
    if by_company_unpublished:
        print("  Unpublished by company:")
        for c, n in sorted(by_company_unpublished.items(), key=lambda x: -x[1]):
            print(f"    {c}: {n}")
    print(f"  DeepSeek cost: ${cost:.6f}")

    pub_dist = db.execute("SELECT workplace_type, COUNT(*) FROM jobs WHERE is_published=1 GROUP BY 1").fetchall()
    print(f"\n  Post-run published workplace_type distribution: {dict(pub_dist)}")
    total_pub = db.execute("SELECT COUNT(*) FROM jobs WHERE is_published=1").fetchone()[0]
    print(f"  Total published: {total_pub}")
    db.close()


if __name__ == "__main__":
    main()
