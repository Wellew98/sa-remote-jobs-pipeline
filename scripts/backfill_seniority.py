"""
backfill_seniority.py — one-time (rerunnable) DeepSeek classification pass
for jobs.seniority where it's NULL.

normalise_jobs.py already classifies seniority for every job it normalises
going forward (ALLOWED_SENIORITY validated), but rows normalised before that
field existed - or where the model returned null - are stuck at NULL. This
is needed so "entry-level Tier A roles" can be surfaced reliably; without it
"entry-level" can't be shown at all for ~46% of published jobs.

Same model/config as the rest of the pipeline: deepseek-v4-flash, thinking
disabled, JSON mode, temperature 0. Classification only - does not touch
sa_eligibility, description, or any other already-validated field.

Usage: python scripts/backfill_seniority.py [--limit N] [--dry-run] [--all]
  --all classifies unpublished jobs too (default: published only, matches
  the 109-job gap this script exists to close).
ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import json, sqlite3, os, sys, argparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")

API_KEY = os.environ.get("DEEPSEEK_API_KEY")
BASE_URL = "https://api.deepseek.com"
MODEL = "deepseek-v4-flash"

ALLOWED_SENIORITY = {"Entry", "Mid", "Senior", "Lead", "Executive"}

SYSTEM_PROMPT = """You classify the seniority level of a job posting. Return ONLY valid JSON:
{"seniority": "Entry"|"Mid"|"Senior"|"Lead"|"Executive"|null}

"Entry"     No prior professional experience required, or explicitly junior/
            graduate/trainee/intern-level, 0-1 years.
"Mid"       Some professional experience expected (roughly 2-5 years), an
            individual contributor role with no seniority qualifier.
"Senior"    Explicitly senior, or clearly requires deep/extensive experience
            (5+ years) for an individual-contributor role.
"Lead"      Leads a team or function but is not the most senior executive
            role at the company (Team Lead, Manager, Head of X where X is
            one function).
"Executive" C-level, VP, Director-of-the-whole-company, or founder-facing
            executive-support roles.
null        Cannot be determined from the text. Do not guess."""


def call_deepseek(posting_text):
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
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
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

    if not API_KEY:
        print("FAIL: DEEPSEEK_API_KEY not set")
        sys.exit(1)

    db = sqlite3.connect(DB_PATH)
    where = "seniority IS NULL" if args.all else "seniority IS NULL AND is_published=1"
    rows = db.execute(f"SELECT id, title, description FROM jobs WHERE {where}").fetchall()
    if args.limit:
        rows = rows[:args.limit]

    print(f"Classifying seniority for {len(rows)} jobs {'(all)' if args.all else '(published only)'} "
          f"{'DRY-RUN' if args.dry_run else ''}...")

    updated = 0
    errors = 0
    dist = {}
    usage_total = {"prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 0, "completion_tokens": 0}

    for i, (jid, title, desc) in enumerate(rows):
        text = f"TITLE: {title}\n\nDESCRIPTION:\n{desc or ''}"[:6000]
        content, usage, err = call_deepseek(text)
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

        sen = parsed.get("seniority")
        if sen is not None and sen not in ALLOWED_SENIORITY:
            print(f"  [{jid}] Invalid seniority '{sen}', skipping")
            errors += 1
            continue

        dist[sen] = dist.get(sen, 0) + 1
        if usage:
            for k in usage_total:
                usage_total[k] += usage.get(k, 0)

        if sen and not args.dry_run:
            db.execute("UPDATE jobs SET seniority=? WHERE id=?", (sen, jid))
            updated += 1
        elif sen:
            updated += 1  # count for dry-run reporting

        if (i + 1) % 25 == 0:
            if not args.dry_run:
                db.commit()
            print(f"  [{i+1}/{len(rows)}] updated={updated} errors={errors}")

    if not args.dry_run:
        db.commit()

    hit = usage_total["prompt_cache_hit_tokens"]
    miss = usage_total["prompt_cache_miss_tokens"]
    ct = usage_total["completion_tokens"]
    cost = (hit / 1e6) * 0.0028 + (miss / 1e6) * 0.14 + (ct / 1e6) * 0.28

    print(f"\n{'='*60}")
    print(f"SENIORITY BACKFILL {'DRY-RUN ' if args.dry_run else ''}COMPLETE")
    print(f"  Attempted: {len(rows)}  Updated: {updated}  Errors: {errors}")
    print(f"  Distribution: {dist}")
    print(f"  DeepSeek cost: ${cost:.6f}")
    db.close()


if __name__ == "__main__":
    main()
