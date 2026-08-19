"""
discover_ats.py - turn a list of company names into a ranked scraper backlog.

Input:  data/r4a_companies.txt  (one slug per line - 364 company leads pulled
        from Remote4Africa's public /companies sitemap on 2026-08-13)
Output: data/ats_candidates.csv (every hit, sorted by SA relevance)
        plus an ASCII summary on stdout

WHY THIS EXISTS
We have one real pipeline (VirtuHire, Workable). Every additional company needs
a board we can scrape at source, because rule 1 says SA eligibility must come
from a verbatim quote in the source text - never from an aggregator's card.

Remote4Africa gives us company NAMES for free but paywalls their job lists, so
this script goes to each company's own ATS instead. Workable, Greenhouse, Lever,
Ashby, Recruitee and SmartRecruiters all expose public JSON job boards with no
auth. If a company is on one of them, we can scrape it with the pattern that
already works.

WHAT IT DOES NOT DO
It does not set sa_eligibility. It counts how many live roles *mention* South
Africa so we know where to point the DeepSeek normaliser next. Keyword counting
is a prioritisation signal here, never a publishing decision. See RULES §1.

Usage:  python discover_ats.py [--limit N] [--only slug1,slug2]
ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""

import csv, json, os, sys, time, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT = os.path.join(ROOT, "data", "r4a_companies.txt")
OUTPUT = os.path.join(ROOT, "data", "ats_candidates.csv")

UA = "Mozilla/5.0 (compatible; saremotejobs-discovery/1.0; +https://saremotejobs.co.za)"
TIMEOUT = 8
PAUSE = 0.15    # polite pacing - these are free public endpoints, do not hammer
WORKERS = 12    # one company per worker; a serial sweep of 364 takes hours

# Signals that a role is reachable from South Africa. Counted, never trusted.
SA_TERMS = ("south africa", "southafrica", "cape town", "johannesburg",
            "durban", "pretoria", "gauteng", " za ", "(za)")
GLOBAL_TERMS = ("worldwide", "anywhere in the world", "global", "remote - global",
                "any location", "work from anywhere", "emea", "africa")


def fetch(url):
    """Return decoded body or None. Never raises."""
    try:
        req = Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        with urlopen(req, timeout=TIMEOUT) as r:
            if r.status != 200:
                return None
            return r.read().decode("utf-8", errors="replace")
    except (HTTPError, URLError, TimeoutError, OSError):
        return None


def slug_variants(slug):
    """R4A slugs are not ATS tokens. Try the obvious transforms."""
    base = slug.strip().lower()
    out = [base, base.replace("-", ""), base.replace("-", "_")]
    # drop common corporate suffixes that ATS tokens usually omit
    for suffix in ("-inc", "-llc", "-ltd", "-limited", "-group", "-africa",
                   "-global", "-international", "-technologies", "-technology"):
        if base.endswith(suffix):
            trimmed = base[: -len(suffix)]
            out += [trimmed, trimmed.replace("-", "")]
    # DELIBERATELY NOT first-token-only. Tried it 2026-08-13 and
    # "arch-retail-systems" (SA retail software) matched Ashby token "arch",
    # a San Francisco HVAC-AI startup with every role On-Site in SF. Short
    # tokens collide across unrelated companies and poison the backlog.
    seen, uniq = set(), []
    for v in out:
        if v and v not in seen and len(v) > 2:
            seen.add(v)
            uniq.append(v)
    return uniq


# --- one probe per ATS provider -------------------------------------------
# Each returns (job_count, [text_blobs]) or None if this company is not there.

def probe_workable(token):
    body = fetch("https://apply.workable.com/api/v1/widget/accounts/%s" % token)
    if not body:
        return None
    try:
        data = json.loads(body)
    except ValueError:
        return None
    jobs = data.get("jobs") or []
    if not jobs:
        return None
    return len(jobs), ["%s %s %s" % (j.get("title", ""), j.get("location", ""),
                                     j.get("country", "")) for j in jobs]


def probe_greenhouse(token):
    # content=true so we score the full description, not just the location string
    body = fetch("https://boards-api.greenhouse.io/v1/boards/%s/jobs?content=true" % token)
    if not body:
        return None
    try:
        data = json.loads(body)
    except ValueError:
        return None
    jobs = data.get("jobs") or []
    if not jobs:
        return None
    return len(jobs), ["%s %s %s" % (j.get("title", ""),
                                     (j.get("location") or {}).get("name", ""),
                                     (j.get("content") or "")[:4000]) for j in jobs]


def probe_lever(token):
    body = fetch("https://api.lever.co/v0/postings/%s?mode=json" % token)
    if not body:
        return None
    try:
        jobs = json.loads(body)
    except ValueError:
        return None
    if not isinstance(jobs, list) or not jobs:
        return None
    return len(jobs), ["%s %s %s" % (j.get("text", ""),
                                     (j.get("categories") or {}).get("location", ""),
                                     (j.get("descriptionPlain") or "")[:4000]) for j in jobs]


def probe_ashby(token):
    body = fetch("https://api.ashbyhq.com/posting-api/job-board/%s" % token)
    if not body:
        return None
    try:
        data = json.loads(body)
    except ValueError:
        return None
    jobs = data.get("jobs") or []
    if not jobs:
        return None
    return len(jobs), ["%s %s %s %s" % (j.get("title", ""), j.get("location", ""),
                                        j.get("workplaceType", ""),
                                        (j.get("descriptionPlain") or "")[:4000])
                       for j in jobs]


def probe_recruitee(token):
    body = fetch("https://%s.recruitee.com/api/offers/" % token)
    if not body:
        return None
    try:
        data = json.loads(body)
    except ValueError:
        return None
    jobs = data.get("offers") or []
    if not jobs:
        return None
    return len(jobs), ["%s %s %s" % (j.get("title", ""), j.get("location", ""),
                                     j.get("country", "")) for j in jobs]


def probe_smartrecruiters(token):
    body = fetch("https://api.smartrecruiters.com/v1/companies/%s/postings" % token)
    if not body:
        return None
    try:
        data = json.loads(body)
    except ValueError:
        return None
    jobs = data.get("content") or []
    if not jobs:
        return None
    blobs = []
    for j in jobs:
        loc = j.get("location") or {}
        blobs.append("%s %s %s" % (j.get("name", ""), loc.get("city", ""),
                                   loc.get("country", "")))
    return len(jobs), blobs


PROVIDERS = [
    ("workable", probe_workable),
    ("greenhouse", probe_greenhouse),
    ("lever", probe_lever),
    ("ashby", probe_ashby),
    ("recruitee", probe_recruitee),
    ("smartrecruiters", probe_smartrecruiters),
]

BOARD_URL = {
    "workable": "https://apply.workable.com/%s/",
    "greenhouse": "https://boards.greenhouse.io/%s",
    "lever": "https://jobs.lever.co/%s",
    "ashby": "https://jobs.ashbyhq.com/%s",
    "recruitee": "https://%s.recruitee.com/",
    "smartrecruiters": "https://jobs.smartrecruiters.com/%s",
}


ONSITE_TERMS = ("onsite", "on-site", "in-person", "in person", "hybrid",
                "days per week in", "days a week in")


def score(blobs):
    """Count roles mentioning SA, reading as worldwide, and reading as on-site.

    On-site count is a warning flag: a board that is mostly office roles is a
    poor pipeline target no matter how many jobs it has. See RULES section 3.
    """
    sa = sum(1 for b in blobs if any(t in b.lower() for t in SA_TERMS))
    glob = sum(1 for b in blobs if any(t in b.lower() for t in GLOBAL_TERMS))
    onsite = sum(1 for b in blobs if any(t in b.lower() for t in ONSITE_TERMS))
    return sa, glob, onsite


def main():
    limit = None
    only = None
    offset = 0
    out_path = OUTPUT
    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a == "--limit" and i + 1 < len(args):
            limit = int(args[i + 1])
        if a == "--offset" and i + 1 < len(args):
            offset = int(args[i + 1])
        if a == "--out" and i + 1 < len(args):
            out_path = args[i + 1]
        if a == "--only" and i + 1 < len(args):
            only = [s.strip() for s in args[i + 1].split(",")]

    if not os.path.exists(INPUT):
        print("FAIL: %s not found" % INPUT)
        return 1

    with open(INPUT, encoding="utf-8") as f:
        slugs = [ln.strip() for ln in f if ln.strip()]
    if only:
        slugs = [s for s in slugs if s in only]
    if offset:
        slugs = slugs[offset:]
    if limit:
        slugs = slugs[:limit]

    print("=== ATS DISCOVERY ===")
    print("Companies to probe: %d" % len(slugs))
    print("Providers: %s" % ", ".join(p for p, _ in PROVIDERS))
    print("")

    def probe_company(slug):
        """Try every token variant against every provider. First hit wins."""
        for token in slug_variants(slug):
            for pname, probe in PROVIDERS:
                result = probe(token)
                time.sleep(PAUSE)
                if result:
                    count, blobs = result
                    sa, glob, onsite = score(blobs)
                    return {
                        "company": slug,
                        "ats": pname,
                        "token": token,
                        "board_url": BOARD_URL[pname] % token,
                        "open_jobs": count,
                        "sa_mentions": sa,
                        "global_mentions": glob,
                        "onsite_flags": onsite,
                    }
        return None

    rows = []
    done = 0
    lock = threading.Lock()
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = {pool.submit(probe_company, s): s for s in slugs}
        for fut in as_completed(futures):
            slug = futures[fut]
            try:
                found = fut.result()
            except Exception as e:
                found = None
                print("  ERROR %s: %s" % (slug, e))
            with lock:
                done += 1
                if found:
                    rows.append(found)
                    print("  [%3d/%3d] HIT  %-30s %-15s jobs=%-4d sa=%-3d global=%d"
                          % (done, len(slugs), slug, found["ats"], found["open_jobs"],
                             found["sa_mentions"], found["global_mentions"]), flush=True)
                else:
                    print("  [%3d/%3d] --   %s" % (done, len(slugs), slug), flush=True)

    # Rank: SA mentions first, then global-open roles, then raw volume.
    rows.sort(key=lambda r: (r["sa_mentions"], r["global_mentions"], r["open_jobs"]),
              reverse=True)

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["company", "ats", "token", "board_url",
                                          "open_jobs", "sa_mentions",
                                          "global_mentions", "onsite_flags"])
        w.writeheader()
        w.writerows(rows)

    print("")
    print("=== SUMMARY ===")
    print("Probed:            %d" % len(slugs))
    print("Boards found:      %d" % len(rows))
    print("With SA mentions:  %d" % sum(1 for r in rows if r["sa_mentions"] > 0))
    print("Total open jobs:   %d" % sum(r["open_jobs"] for r in rows))
    print("Written to:        %s" % out_path)
    print("")
    print("TOP 15 BY SA RELEVANCE")
    print("%-30s %-15s %6s %5s %7s %7s" % ("COMPANY", "ATS", "JOBS", "SA", "GLOBAL", "ONSITE"))
    for r in rows[:15]:
        print("%-30s %-15s %6d %5d %7d %7d" % (r["company"][:30], r["ats"],
                                               r["open_jobs"], r["sa_mentions"],
                                               r["global_mentions"], r["onsite_flags"]))
    print("")
    print("NEXT: pick from the top of the CSV, point scrape_virtuhire.py's pattern")
    print("at that board, then normalise. Do NOT publish on sa_mentions alone -")
    print("that is a prioritisation signal, not evidence. See RULES section 1.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
