"""
DeepSeek setup verification.

Run this BEFORE starting the pipeline build. It confirms:
  1. Your API key works
  2. The model name 'deepseek-v4-flash' is valid on your account
  3. JSON output mode works (the pipeline depends on it)
  4. Thinking mode is off (extraction doesn't need it and it costs tokens)
  5. Roughly what a call costs

No installs needed — standard library only.

Setup — do NOT paste your key into any file:

  Windows (PowerShell):   $env:DEEPSEEK_API_KEY = "sk-..."
  Windows (cmd):          set DEEPSEEK_API_KEY=sk-...
  Mac/Linux:              export DEEPSEEK_API_KEY="sk-..."

Then:  python test_deepseek.py      (or:  py test_deepseek.py)
"""

import json
import os
import sys
import urllib.error
import urllib.request

API_KEY = os.environ.get("DEEPSEEK_API_KEY")
if not API_KEY:
    print("FAIL: DEEPSEEK_API_KEY is not set in your environment.")
    print("      Set it first (see the instructions at the top of this file).")
    sys.exit(1)

print(f"Key loaded: {API_KEY[:7]}...{API_KEY[-4:]}  (never paste the full key anywhere)\n")

BASE_URL = "https://api.deepseek.com"
MODEL = "deepseek-v4-flash"

# A deliberately awkward test posting: it says "Remote" but names a US-only
# restriction. A correct extraction returns "excluded", NOT "global".
TEST_POSTING = """
Job Title: Senior Support Engineer
Location: Remote
About the role: We are hiring a Senior Support Engineer to join our distributed
team. This is a fully remote position. Applicants must be authorised to work in
the United States. Salary: $85,000 - $110,000 per year.
"""

SYSTEM_PROMPT = """You extract structured data from job postings. Return ONLY valid JSON.

Assess whether a person living in SOUTH AFRICA can apply for and legally hold this role.

Return: {"title": string, "sa_eligibility": "explicit"|"global"|"unknown"|"excluded", "sa_evidence": string}

RULES:
- "explicit" = text names South Africa or Africa among eligible locations
- "global" = states worldwide/anywhere remote AND no country restriction found anywhere
- "unknown" = cannot determine. THIS IS THE DEFAULT.
- "excluded" = restricted to regions excluding South Africa (US-only, EU-only, work authorisation in a specific non-SA country)
- DEFAULT TO "unknown". Absence of a restriction is NOT evidence of eligibility.
- sa_evidence MUST be a VERBATIM quote from the posting. Never paraphrase."""

payload = {
    "model": MODEL,
    "messages": [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": TEST_POSTING},
    ],
    "response_format": {"type": "json_object"},
    "temperature": 0,
    "stream": False,
}

print(f"Calling {MODEL} ...\n")

req = urllib.request.Request(
    f"{BASE_URL}/chat/completions",
    data=json.dumps(payload).encode("utf-8"),
    headers={
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    },
    method="POST",
)

try:
    with urllib.request.urlopen(req, timeout=90) as resp:
        body = resp.read().decode("utf-8")
except urllib.error.HTTPError as e:
    code = e.code
    detail = e.read().decode("utf-8", errors="replace")[:800]
    print(f"FAIL: HTTP {code}")
    print(detail)
    print()
    if code == 401:
        print("  -> Key rejected. Check it was copied correctly.")
    elif code == 402:
        print("  -> Insufficient balance. Top up on the DeepSeek platform.")
    elif code == 400:
        print("  -> Bad request. The model name may have changed.")
        print("     Check https://api-docs.deepseek.com/quick_start/pricing")
    elif code == 429:
        print("  -> Rate limited. Wait and retry.")
    sys.exit(1)
except urllib.error.URLError as e:
    print(f"FAIL: could not reach the API — {e.reason}")
    sys.exit(1)

data = json.loads(body)
msg = data["choices"][0]["message"]
content = msg.get("content", "")

# V4 defaults to thinking mode; for extraction we want it off.
thinking = msg.get("reasoning_content")
print(f"Thinking mode active: {'YES - see note below' if thinking else 'no (good)'}")

print("\nRaw response:")
print(content)

print("\nParsed:")
try:
    parsed = json.loads(content)
    print(json.dumps(parsed, indent=2))
except json.JSONDecodeError as e:
    print(f"FAIL: response was not valid JSON — {e}")
    sys.exit(1)

# --- the substantive check -------------------------------------------------
elig = parsed.get("sa_eligibility")
print("\n" + "=" * 62)
if elig == "excluded":
    print("PASS: model correctly returned 'excluded'.")
    print("      It saw 'Remote' but caught the US work-authorisation clause.")
elif elig == "unknown":
    print("ACCEPTABLE: returned 'unknown' — conservative, which is the safe")
    print("            direction. 'excluded' would have been sharper.")
else:
    print(f"WARNING: returned '{elig}' — this is the failure mode that put 25")
    print("         US jobs on the live site. The prompt needs tightening")
    print("         before the pipeline is trusted. Report this.")
print("=" * 62)

# --- cost ------------------------------------------------------------------
u = data.get("usage", {})
pt, ct = u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
hit = u.get("prompt_cache_hit_tokens", 0)
miss = u.get("prompt_cache_miss_tokens", pt - hit)

cost = (hit / 1e6) * 0.0028 + (miss / 1e6) * 0.14 + (ct / 1e6) * 0.28

print(f"\nTokens  in={pt} (cache hit {hit}, miss {miss})  out={ct}")
print(f"Cost this call: ${cost:.8f}")
print(f"Projected for 200 jobs: ${cost * 200:.4f}  (~R{cost * 200 * 18:.2f})")
print("\nPrices per DeepSeek's pricing page as at 2026-08-12. They have")
print("warned of a significant increase — re-check before scaling up.")

if thinking:
    print("\nNOTE: thinking mode was on. For extraction it adds cost and latency")
    print("      with no benefit. Check DeepSeek's current docs for the")
    print("      parameter to disable it, and set it in the pipeline.")

print("\nSetup verified. Hand PIPELINE_PROOF_SPEC.md to your executor.")
