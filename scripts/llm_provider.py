"""llm_provider.py — the one place every LLM call in this pipeline goes through.

WHY THIS EXISTS
DeepSeek's price rose to 0.014 / 0.44 / 1.32 per M tokens (cache hit / miss /
output) at peak, and the project has under $2 of credit. Every provider below
speaks the same OpenAI-shaped chat-completions API, so one code path with
different base URLs covers all of them.

THE MONEY RULE - read before changing anything here
Wellington holds $5 of credit he wants left ALONE. A paid provider is therefore
unreachable unless the caller passes allow_paid=True. When the free tiers are
exhausted this raises LLMUnavailable and the run stops with rows left for
tomorrow. It must never quietly spend money. Do not "helpfully" default
allow_paid to True.

WHAT IS ACTUALLY FREE (measured 2026-08-22, not assumed)
  Gemini    free tier confirmed - 15 calls moved no balance      <- PRIMARY
  Cerebras  BILLS REAL CREDIT on this account: 33 calls took
            $5.00 -> $4.98. Marked paid, unreachable by default.
Cerebras was originally configured as the free primary on the strength of its
published 1M-tokens/day free tier. That was an assumption about this account,
and it was wrong. The lesson is in the price tables below: a provider entry of
(0,0,0) makes the cost report print "free" no matter what is being charged, so
nothing is priced at zero any more.

Both are paced through pacing.HostPacer rather than a second hand-rolled
limiter, so a nightly batch stays inside whatever per-minute cap applies.

CONTEXT: measured across all 2569 raw_jobs, p99 is 3743 tokens and exactly ONE
row exceeds 8K. That row is truncated and the truncation is logged, never
silently dropped.

ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import json
import os
import re
import random
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from pacing import HostPacer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class LLMUnavailable(RuntimeError):
    """Every permitted provider refused. The caller should stop, not guess."""


def load_env():
    """Read .env into os.environ without third-party deps. Idempotent.

    Done here so any script that calls complete() works when run directly.
    Before this, normalise_jobs.py needed the key exported by hand and said so
    in its docstring - a footgun that only bit people running it outside
    update_pipeline.py.
    """
    env_path = os.path.join(ROOT, ".env")
    if not os.path.exists(env_path):
        return
    for line in open(env_path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


# Prices per 1M tokens: (cache_hit_in, cache_miss_in, output).
# DeepSeek's are the CURRENT peak rates. The old 0.0028/0.14/0.28 hard-coded in
# normalise_jobs.py understated every cost this pipeline ever printed by ~4x,
# including the "459 jobs for $0.18" line in CLAUDE.md.
PROVIDERS = [
    # CHAIN ORDERED BY REAL MEASURED QUOTA, not by model prestige.
    # From the project's own rate-limit page, 2026-08-22:
    #
    #   Gemini 3.5 / 3.1 Flash Lite   15 RPM   250K TPM   500 RPD   <- workhorses
    #   Gemma 4 31B                   30 RPM    16K TPM  14400 RPD  <- deep reserve
    #   Every Flash model              5 RPM   250K TPM     20 RPD  <- near useless
    #
    # The flash models allow TWENTY requests a day. Leading with gemini-3.6-flash
    # is what produced 24 failures in the first bake-off. Two Flash Lite buckets
    # give 1,000 calls/day against a steady need of ~150; Gemma adds 14,400 more
    # for clearing a backlog. Flash sits last as a token reserve.
    #
    # Priced at Google's paid rate, never zero: a zero price makes the cost line
    # print "free" whatever is really happening, which is how a $0.02 Cerebras
    # charge went unnoticed.
    {
        "name": "gemini-lite-35",
        "env_key": "GEMINI_API_KEY",
        "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "model": "gemini-3.5-flash-lite",
        "paid": False,
        "context": 1000000,
        # 15 RPM allowed; 4.5s keeps us at ~13 with room for jitter.
        "pace": {"generativelanguage.googleapis.com": (1, 4.5)},
        "price": (0.0, 0.30, 2.50),
        "billable": "no - free tier, 500 requests/day",
    },
    {
        "name": "gemini-lite-31",
        "env_key": "GEMINI_API_KEY",
        "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "model": "gemini-3.1-flash-lite",
        "paid": False,
        "context": 1000000,
        "pace": {"generativelanguage.googleapis.com": (1, 4.5)},
        "price": (0.0, 0.30, 2.50),
        "billable": "no - free tier, 500 requests/day",
    },
    {
        # 14,400 requests/day, but only 16K TPM - the token cap binds long before
        # the request cap. At ~1,600 tokens a job that is ~10/min, so 6s.
        # Gemma also ignores response_format and always emits a <thought>
        # preamble; extract_json() above is what makes it usable.
        "name": "gemma-31b",
        "env_key": "GEMINI_API_KEY",
        "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "model": "gemma-4-31b-it",
        "paid": False,
        "context": 128000,
        "pace": {"generativelanguage.googleapis.com": (1, 6.0)},
        "price": (0.0, 0.0, 0.0),
        "billable": "no - free tier, 14400 requests/day",
        "no_response_format": True,
        "max_tokens": 2000,
    },
    {
        "name": "gemini-flash-36",
        "env_key": "GEMINI_API_KEY",
        "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "model": "gemini-3.6-flash",
        "paid": False,
        "context": 1000000,
        "pace": {"generativelanguage.googleapis.com": (1, 12.0)},
        "price": (0.0, 0.30, 2.50),
        "billable": "no - free tier, only 20 requests/day",
    },
    {
        "name": "cerebras",
        "env_key": "CEREBRAS_API_KEY",
        "url": "https://api.cerebras.ai/v1/chat/completions",
        "model": "gpt-oss-120b",
        "paid": True,
        "context": 8192,
        # 5 requests/minute = one every 12s, serialised.
        "pace": {"api.cerebras.ai": (1, 12.0)},
        # CONFIRMED BILLING 2026-08-22. This account draws on paid credit, not
        # the free 1M-tokens/day tier: 33 calls moved the balance $5.00 -> $4.98
        # while 15 Gemini calls in the same window cost nothing. Marked paid so
        # it is unreachable without an explicit --allow-paid. The price below is
        # an ESTIMATE from list rates, not an invoice - do not quote it as fact.
        "price": (0.0, 0.25, 0.69),
        "billable": "yes - confirmed against this account",
    },
    {
        "name": "deepseek",
        "env_key": "DEEPSEEK_API_KEY",
        "url": "https://api.deepseek.com/chat/completions",
        "model": "deepseek-v4-flash",
        "paid": True,                      # unreachable without allow_paid
        "context": 65536,
        "pace": {"api.deepseek.com": (5, 0.0)},
        "price": (0.014, 0.44, 1.32),      # peak; off-peak is half
        "billable": "yes",
        # v4 defaults to thinking on and wastes ~90% of tokens. Mandatory.
        "extra_body": {"thinking": {"type": "disabled"}},
    },
]

USER_AGENT = "SARemoteJobsBot/1.0 (+https://saremotejobs.co.za)"

RETRY_STATUSES = (429, 500, 502, 503, 504)
RETRIES_PER_PROVIDER = 2

# Hard ceiling on calls per process. Not a rate limit - a blast radius. Whatever
# goes wrong, one run cannot make more than this many requests. Raise it
# deliberately with set_call_budget() when a large backfill genuinely needs it.
CALL_BUDGET = [400]
CALLS_MADE = [0]


def set_call_budget(n):
    CALL_BUDGET[0] = int(n)


def calls_made():
    return CALLS_MADE[0]

_PACERS = {}


def _pacer(p):
    if p["name"] not in _PACERS:
        _PACERS[p["name"]] = HostPacer(p["pace"], default=(1, 0.0))
    return _PACERS[p["name"]]


def extract_json(content):
    """Pull the JSON object out of a model reply.

    Gemma ignores response_format entirely and always prefixes its answer with a
    <thought> block; some models wrap the object in ```json fences. Both produce
    perfectly good JSON that json.loads() refuses because of what sits in front
    of it. Stripping the wrapper is not leniency about content - the object still
    has to parse, and the verbatim-quote check still has to pass.
    """
    if not content:
        raise ValueError("empty response")
    text = re.sub(r"<thought>.*?</thought>", "", content, flags=re.S)
    text = re.sub(r"<thought>.*", "", text, flags=re.S)      # unterminated
    text = re.sub(r"^\s*```(?:json)?|```\s*$", "", text.strip(), flags=re.M)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON object in response")
    return json.loads(m.group(0))


def estimate_tokens(text):
    """Rough but consistent: 4 characters per token. Only used to decide
    whether a payload needs truncating, never for billing."""
    return len(text) // 4


def available(allow_paid=False):
    """Providers that have a key present and are permitted to run."""
    load_env()
    out = []
    for p in PROVIDERS:
        if p["paid"] and not allow_paid:
            continue
        if os.environ.get(p["env_key"]):
            out.append(p)
    return out


def _post(provider, system, user, temperature, max_tokens, timeout):
    body = {
        "model": provider["model"],
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "response_format": {"type": "json_object"},
        "temperature": temperature,
        "stream": False,
    }
    if provider.get("no_response_format"):
        body.pop("response_format", None)
    mt = max_tokens or provider.get("max_tokens")
    if mt:
        body["max_tokens"] = mt
    body.update(provider.get("extra_body", {}))

    req = Request(
        provider["url"],
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": "Bearer %s" % os.environ[provider["env_key"]],
            "Content-Type": "application/json",
            # Cerebras sits behind Cloudflare, which answers Python's default
            # "Python-urllib/3.x" with 403 error 1010 before the request ever
            # reaches the API. Identifying ourselves is required there and is
            # the polite default everywhere else.
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    with _pacer(provider).slot(provider["url"]):
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))


def cost_usd(provider, usage):
    """Dollars for one call. Free providers return 0.0 by construction."""
    hit_p, miss_p, out_p = provider["price"]
    hit = usage.get("prompt_cache_hit_tokens", 0)
    miss = usage.get("prompt_cache_miss_tokens", 0)
    if not hit and not miss:                      # providers without cache stats
        miss = usage.get("prompt_tokens", 0)
    out = usage.get("completion_tokens", 0)
    return (hit / 1e6) * hit_p + (miss / 1e6) * miss_p + (out / 1e6) * out_p


def complete(system, user, temperature=0, max_tokens=None, allow_paid=False,
             only=None, timeout=90):
    """Run one completion through the first provider that answers.

    Returns (content, meta). meta carries provider, model, usage, cost_usd,
    truncated and the per-provider attempt log - callers write meta["provider"]
    into the run log so it is visible which tier actually served the work.

    Raises LLMUnavailable when every permitted provider refuses. That is a stop
    signal, not something to paper over: the rows stay unnormalised and the next
    run picks them up.
    """
    providers = available(allow_paid)
    if only:
        providers = [p for p in providers if p["name"] in only]
    if not providers:
        raise LLMUnavailable(
            "No usable provider. Keys present: %s. Add CEREBRAS_API_KEY and "
            "GEMINI_API_KEY to .env, or pass allow_paid=True to use DeepSeek."
            % (", ".join(p["env_key"] for p in PROVIDERS
                         if os.environ.get(p["env_key"])) or "none"))

    if CALLS_MADE[0] >= CALL_BUDGET[0]:
        raise LLMUnavailable(
            "call budget reached (%d). Nothing further will be sent. Raise it "
            "with set_call_budget() only if you mean to." % CALL_BUDGET[0])

    attempts = []
    for provider in providers:
        # Truncate only for providers that actually need it, and say so.
        payload = user
        truncated = 0
        budget = provider["context"] - estimate_tokens(system) - 512
        if estimate_tokens(payload) > budget:
            keep = budget * 4
            truncated = len(payload) - keep
            payload = payload[:keep]

        for attempt in range(RETRIES_PER_PROVIDER + 1):
            try:
                CALLS_MADE[0] += 1
                data = _post(provider, system, payload, temperature,
                             max_tokens, timeout)
                usage = data.get("usage", {}) or {}
                content = data["choices"][0]["message"].get("content", "")
                return content, {
                    "provider": provider["name"],
                    "model": provider["model"],
                    "paid": provider["paid"],
                    "usage": usage,
                    "cost_usd": cost_usd(provider, usage),
                    "truncated_chars": truncated,
                    "attempts": attempts,
                }
            except HTTPError as e:
                detail = e.read().decode("utf-8", errors="replace")[:200]
                attempts.append("%s HTTP %s" % (provider["name"], e.code))
                if e.code in RETRY_STATUSES and attempt < RETRIES_PER_PROVIDER:
                    wait = (attempt + 1) * 3
                    try:
                        wait = min(30, max(wait, int(e.headers.get("Retry-After", 0))))
                    except (TypeError, ValueError):
                        pass
                    time.sleep(wait + random.uniform(0, 1.5))
                    continue
                attempts[-1] += ": %s" % detail
                break                      # fall through to the next provider
            except Exception as e:
                attempts.append("%s error: %s" % (provider["name"], e))
                break

    raise LLMUnavailable("All permitted providers failed: %s" % "; ".join(attempts))
