"""http_client.py - one place every scraper's outbound request goes.

WHY THIS EXISTS
Every scraper sent "User-Agent: Mozilla/5.0". We were pretending to be a browser
on boards we depend on, which gives an operator who wants to talk to us no way
to find us and nothing to allow-list. This sends a real name and a URL.

The risk of identifying yourself is that somebody refuses you. Measured
2026-08-22 against all eight hosts we scrape - Lever, Ashby, Greenhouse, both
Workable endpoints, Somewhere's tRPC, Cherry Assistant's Webflow site and
Mercor - every one answered SARemoteJobsBot exactly as it answered the browser
string. So nothing needed the fallback on the day it was written. It is here
because a board can start refusing at any time, and a scraper that returns zero
gets its source marked degraded rather than fixed.

On a 403 the request is retried once with the browser string, that host is
remembered for the rest of the process, and ua_note() reports it so the
downgrade shows up in data/runs.md instead of being invisible.

ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import urllib.request as _u
from urllib.error import HTTPError
from urllib.parse import urlsplit

BOT_UA = "SARemoteJobsBot/1.0 (+https://saremotejobs.co.za)"
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36")

# host -> "bot" | "browser", for this process only. Deliberately not persisted:
# a board that refused us yesterday should be asked again today, politely.
_UA_USED = {}


def _host(url):
    return urlsplit(url).netloc or "?"


def urlopen(req, timeout=30, context=None):
    """urlopen(Request) identifying as the bot, falling back to a browser on 403.

    Takes a Request rather than a URL so each scraper keeps its own headers -
    Somewhere needs a Referer, the JSON APIs need an Accept, and losing those
    here would break them in ways a UA change should not.
    """
    url = req.full_url
    host = _host(url)
    kw = {"timeout": timeout}
    if context is not None:
        kw["context"] = context

    if _UA_USED.get(host) != "browser":
        req.add_unredirected_header("User-Agent", BOT_UA)
        try:
            resp = _u.urlopen(req, **kw)
            _UA_USED.setdefault(host, "bot")
            return resp
        except HTTPError as e:
            if e.code != 403:
                raise
            print("  %s refused %s (403); retrying as a browser" % (host, BOT_UA))

    retry = _u.Request(url, data=req.data, method=req.get_method())
    for k, v in req.header_items():
        retry.add_unredirected_header(k, v)
    retry.add_unredirected_header("User-agent", BROWSER_UA)
    resp = _u.urlopen(retry, **kw)
    _UA_USED[host] = "browser"
    return resp


def ua_note():
    """Summary for ingest_runs.note - only interesting when something downgraded."""
    downgraded = sorted(h for h, ua in _UA_USED.items() if ua == "browser")
    return "ua=browser:" + ",".join(downgraded) if downgraded else None
