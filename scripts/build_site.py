"""
SA Remote Jobs Site Builder v7
Restructured: directory-based URLs (/companies/slug/, /jobs/slug/, /categories/slug/).
Companies lead. City pages removed. Categories from DB column. Stale files cleaned.
"""
import sqlite3, os, re, shutil, json, ssl, sys, time, random, threading, html as _html
from datetime import datetime, timedelta
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from concurrent.futures import ThreadPoolExecutor, as_completed

from contextlib import contextmanager
from urllib.parse import urlparse
import guides_content

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # scripts/ -> project root
DB = os.path.join(ROOT, "data", "jobs.db")
OUT_DIR = os.path.join(ROOT, "site-output")
SITE = {
    "name": "SA Remote Jobs",
    "domain": "https://saremotejobs.co.za",
    "brand": "#533afd",
    "brand_dark": "#4434d4",
    "brand_deep": "#1c1e54",
    "year": 2026,
}
CATEGORY_LABELS = {
    "ai-data-training": "AI & Data Training",
    "admin-virtual-assistance": "Admin & Virtual Assistance",
    "customer-support": "Customer Support",
    "sales-business-development": "Sales & Business Development",
    "marketing-content": "Marketing & Content",
    "finance-accounting": "Finance & Accounting",
    "software-it": "Software & IT",
    "design-creative": "Design & Creative",
}
CATEGORY_SLUGS = list(CATEGORY_LABELS.keys())


# ── analytics ──
def load_env():
    """Read .env without third-party deps. Same pattern as update_pipeline.py."""
    env_path = os.path.join(ROOT, ".env")
    if os.path.exists(env_path):
        for line in open(env_path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_env()

# Cloudflare Web Analytics. Two ways to turn it on, and only ONE may be used or
# every pageview is counted twice:
#   (a) Cloudflare dashboard > Pages > sa-remote-jobs > Settings > Web Analytics
#       > Enable. Cloudflare injects the beacon itself. Leave CF_ANALYTICS_TOKEN
#       unset in that case. This is the default and needs no key here.
#   (b) Put CF_ANALYTICS_TOKEN=<beacon token> in .env and the build injects it.
#       Only needed if the site is ever served from somewhere other than Pages.
# With neither set, the build is unchanged and no beacon ships.
CF_ANALYTICS_TOKEN = os.environ.get("CF_ANALYTICS_TOKEN", "").strip()


def analytics_tag():
    if not CF_ANALYTICS_TOKEN:
        return ""
    return ('<script defer src="https://static.cloudflareinsights.com/beacon.min.js" '
            f"data-cf-beacon='{json.dumps({'token': CF_ANALYTICS_TOKEN})}'></script>")


# ── helpers ──
def esc(s):
    if s is None: return ''
    return str(s).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')

LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 140 32" width="140" height="32">
  <defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#533afd"/><stop offset="50%" stop-color="#7c3aed"/><stop offset="100%" stop-color="#a855f7"/></linearGradient></defs>
  <rect x="0" y="2" width="26" height="26" rx="6" fill="url(#lg)"/>
  <text x="13" y="21" text-anchor="middle" font-family="Source Sans 3, sans-serif" font-weight="600" font-size="15" fill="#fff">SA</text>
  <text x="33" y="22" font-family="Source Sans 3, sans-serif" font-weight="300" font-size="17" fill="#061b31" letter-spacing="-0.5">Remote<tspan font-weight="600">Jobs</tspan></text>
</svg>"""

# ── navigation and layout ──
def nav(current_slug=""):
    links = [
        ("/", "Home"), ("/platforms/", "Platforms"), ("/companies/", "Companies"),
        ("/categories/", "Categories"), ("/guides/", "Guides"), ("/about/", "About"),
    ]
    lis = '\n'.join(
        f'<li><a href="{h}" class="{"active" if current_slug.rstrip("/") == h.rstrip("/") else ""}">{l}</a></li>'
        for h, l in links
    )
    return f"""<header class="header"><div class="header__inner">
<a href="/" class="header__logo">{LOGO_SVG}</a>
<button class="header__toggle" id="navtoggle" aria-label="Menu"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/></svg></button>
<ul class="header__nav" id="navlinks">{lis}</ul>
</div></header>"""

def footer():
    return f"""<footer class="footer"><div class="container"><div class="footer__grid">
<div><h4>SA Remote Jobs</h4><p>Connecting South Africans with remote work that pays in foreign currency. Every apply link checked before publishing.</p></div>
<div><h4>Browse</h4><ul><li><a href="/companies/">Companies</a></li><li><a href="/categories/">Categories</a></li><li><a href="/guides/">Guides</a></li><li><a href="/about/">About</a></li><li><a href="/faq/">FAQ</a></li></ul></div>
<div><h4>Contact</h4><p><a href="mailto:hello@saremotejobs.co.za">hello@saremotejobs.co.za</a></p></div>
</div><div class="footer__bottom">&copy; {SITE['year']} SA Remote Jobs.</div></div></footer>"""

BUILD_TS = datetime.now().strftime("%Y%m%d%H%M")

def page(title, desc, canonical_path, body, extra=""):
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE['domain']}{canonical_path}"><meta name="theme-color" content="{SITE['brand']}">
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@700;800;900&family=Source+Sans+3:wght@300;400;500;600&family=IBM+Plex+Mono:wght@500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css?v={BUILD_TS}">{extra}</head><body>{nav(canonical_path)}{body}{footer()}<script src="/assets/main.js?v={BUILD_TS}"></script>{analytics_tag()}</body></html>"""

def load_logo_map():
    """Read logos.json written by fetch_logos.py. Returns {slug: {file,w,h}}."""
    path = os.path.join(OUT_DIR, "assets", "logos", "logos.json")
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return {}

LOGO_MAP = load_logo_map()

def logo_img_html(slug, name, size=44):
    """Local company logo with initials fallback. Small native logos render at native size (crisp)."""
    initials = esc((name or "?")[:2].upper())
    entry = LOGO_MAP.get(slug) if slug else None
    if entry:
        fname = entry["file"]
        native_w = entry.get("w", size)
        # If the native image is small, show it at native size to stay crisp
        display = f' style="max-width:{native_w}px;max-height:{native_w}px"' if native_w < size else ""
        return (f'<img class="clogo" src="/assets/logos/{fname}?v={BUILD_TS}" alt="{initials}" '
                f'loading="lazy" width="{size}" height="{size}"{display}>'
                f'<div class="clogo-fallback" style="display:none">{initials}</div>')
    return f'<div class="clogo-fallback" style="display:flex">{initials}</div>'

def fmt_date(posted):
    """Normalise to ISO date. Legacy values like 'Aug 8, 2026' stay readable."""
    if not posted:
        return ""
    posted = str(posted).strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", posted)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    # Legacy format "Aug 8, 2026" — keep as-is, no truncation
    return posted

def fmt_loc(evidence):
    """Clean raw sa_evidence for display. Evidence strings leak structured
    text like 'LOCATION: , South Africa (Remote)' or 'LOCATION: None, ...'.
    Returns a tidy location label."""
    if not evidence:
        return "Remote"
    s = str(evidence).strip()
    # Strip the structured field prefix the LLM sometimes quotes
    s = re.sub(r'^location\s*:\s*', '', s, flags=re.IGNORECASE)
    # Fix empty-city artifacts: ', South Africa' → 'South Africa'
    s = re.sub(r'^\s*,\s*', '', s)
    # Strip 'None' city tokens
    s = re.sub(r'^none\s*,\s*', '', s, flags=re.IGNORECASE)
    s = re.sub(r'^\s*,\s*', '', s)
    s = re.sub(r'\s+', ' ', s).strip(' ,')
    return s or "Remote"

def seniority_badge_html(seniority):
    if not seniority:
        return ""
    css = " seniority-badge--entry" if seniority == "Entry" else ""
    return f'<span class="seniority-badge{css}">{esc(seniority)}</span>'

def job_card(j, company_link=False):
    title = esc((j["title"] or "")[:80])
    company = esc((j["company_name"] or "")[:40])
    loc = esc(fmt_loc(j["sa_evidence"]))
    emp_type = esc(j["employment_type"] or "Contract")
    seniority = j["seniority"] if "seniority" in j.keys() else None
    slug = j["slug"] or ""
    # Descriptions may be double-encoded (entities stored as text). Unescape first,
    # strip tags, unescape again, strip again, then truncate and escape.
    desc = j["description"] or ""
    for _ in range(2):
        desc = _html.unescape(desc)
        desc = re.sub(r'<[^>]+>', ' ', desc)
    desc = re.sub(r'\s+', ' ', desc).strip()[:150]
    desc = esc(desc)
    posted = fmt_date(j["posted_at"])

    logo = logo_img_html(j["company_slug"], j["company_name"], 44)

    return f"""<a href="/jobs/{slug}/" class="job-card">
<div class="job-card__top"><div class="job-card__logo">{logo}</div><div class="job-card__head"><div class="job-card__title">{title}</div><div class="job-card__company">{company}</div></div></div>
<div class="job-card__meta"><span>{loc}</span><span>{emp_type}</span>{seniority_badge_html(seniority)}</div>
<div class="job-card__desc">{desc}</div>
<div class="job-card__footer"><span class="job-card__source">{posted}</span><span class="job-card__view">View &rarr;</span></div>
</a>"""

def job_ld_json(j):
    desc = j["description"] or ""
    if len(desc) < 300:
        return ""
    title = esc(j["title"])
    org = esc(j["company_name"])
    loc = esc(fmt_loc(j["sa_evidence"]))
    emp_type = j["employment_type"] or ""
    posted = fmt_date(j["posted_at"])
    apply_url = esc(j["apply_url"] or "")
    ld = {
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": title,
        "description": desc[:5000],
        "datePosted": posted,
        "hiringOrganization": {"@type": "Organization", "name": org},
        "jobLocation": {"@type": "Place", "address": {"@type": "PostalAddress", "addressLocality": loc}},
        "employmentType": emp_type,
    }
    if j["salary_min"]:
        ld["baseSalary"] = {
            "@type": "MonetaryAmount",
            "currency": j["salary_currency"] or "USD",
            "value": {"@type": "QuantitativeValue", "minValue": j["salary_min"],
                       "maxValue": j["salary_max"] or j["salary_min"],
                       "unitText": j["salary_period"] or "HOUR"}
        }
    return f'\n<script type="application/ld+json">\n{json.dumps(ld, ensure_ascii=False)}\n</script>'

# ── APPLY-CLICK TRACKING ──
# Cloudflare Web Analytics counts pageviews and has no custom-event API, so an
# outbound apply click is invisible to it. Routing apply buttons through
# /go/{slug}/ turns each click into a pageview we can read per job and per
# company — which is the only way to answer whether anyone actually clicks
# through to Micro1 or Mercor, and therefore whether referral revenue is
# possible at all. These pages are noindex and Disallow'd in robots.txt, and
# they are never added to the sitemap.
GO_DELAY_MS = 600  # long enough for the deferred beacon to fire before we leave


def build_go_page(j):
    """Interstitial that records the click, then hands off to the employer."""
    target = j["apply_url"] or "/"
    title = esc(j["title"])
    company = esc(j["company_name"])
    href = esc(target)
    js_target = json.dumps(target)
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<meta name="robots" content="noindex,nofollow">
<title>Opening {company} &mdash; SA Remote Jobs</title>
<noscript><meta http-equiv="refresh" content="0;url={href}"></noscript>
<style>
body{{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;
background:#f8fafc;font-family:'Source Sans 3',-apple-system,Segoe UI,sans-serif;color:#1c1e54}}
.go{{max-width:420px;padding:32px;text-align:center}}
.go h1{{font-size:1.05rem;font-weight:500;margin:0 0 6px}}
.go p{{color:#64748b;font-size:0.9rem;margin:0 0 20px}}
.go a{{color:#533afd}}
.sp{{width:26px;height:26px;margin:0 auto 20px;border:3px solid #e2e8f0;
border-top-color:#533afd;border-radius:50%;animation:s 0.7s linear infinite}}
@keyframes s{{to{{transform:rotate(360deg)}}}}
</style></head><body>
<div class="go"><div class="sp"></div>
<h1>Taking you to {company}</h1>
<p>{title}</p>
<p style="font-size:0.85rem">Not moving? <a href="{href}" rel="noopener nofollow">Open the application page</a>.</p>
</div>
<script>setTimeout(function(){{location.replace({js_target});}},{GO_DELAY_MS});</script>
{analytics_tag()}
</body></html>"""


# ── LINK HEALTH ──
# A network-level failure (DNS, timeout, refused) is NOT evidence a link is
# dead. Only the server actually answering 404/410 is. The 2026-08-19 08:00
# run proved why this distinction matters: the machine lost DNS, every check
# raised getaddrinfo, all 240 jobs were marked DEAD and the build aborted at
# "Only 0 survive". Status codes below: -1 means "could not reach the network",
# never "the posting is gone".
UNREACHABLE = -1

# Workable throttles a fast sweep and answers 429, which the checker used to
# read as "alive" - it published three roles that were already 410 Gone. The
# cure is per-host pacing plus backoff: one strict board must not be able to
# throttle its way past the gate. Hosts not listed run at the default pace.
CHECK_WORKERS = 12
THROTTLE_RETRIES = 4
HOST_LIMITS = {                       # host: (max concurrent, min seconds between starts)
    # Workable answers 429 to anything faster than roughly one request a
    # second. Serialised with a 1.5s gap it gives real verdicts; at 2/0.6s it
    # still throttled 71 of 80 and hid a 410 among them. ~2 min for the host.
    "jobs.workable.com":  (1, 1.5),
    "apply.workable.com": (1, 1.5),
}
HOST_DEFAULT = (6, 0.0)


class HostPacer:
    """Keeps each host inside its own concurrency and spacing budget."""

    def __init__(self):
        self._sems = {}
        self._gaps = {}
        self._lock = threading.Lock()

    def _for(self, host):
        with self._lock:
            if host not in self._sems:
                cap, gap = HOST_LIMITS.get(host, HOST_DEFAULT)
                self._sems[host] = (threading.Semaphore(cap), gap, threading.Lock(), [0.0])
            return self._sems[host]

    @contextmanager
    def slot(self, url):
        host = urlparse(url).netloc
        sem, gap, lock, last = self._for(host)
        sem.acquire()
        try:
            if gap:
                with lock:
                    wait = last[0] + gap - time.monotonic()
                    if wait > 0:
                        time.sleep(wait)
                    last[0] = time.monotonic()
            yield
        finally:
            sem.release()


def check_links(jobs):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

    def is_network_error(exc):
        """True when we never got an answer from a server at all."""
        if isinstance(exc, HTTPError):
            return False          # a server replied; that is a real verdict
        if isinstance(exc, (TimeoutError, ConnectionError)):
            return True
        if isinstance(exc, URLError):
            return True           # DNS (gaierror), refused, TLS, no route
        return isinstance(exc, OSError)

    pacer = HostPacer()

    def fetch(url, method, timeout):
        """One request. Returns an HTTP status, or UNREACHABLE for a network
        fault. Retries a rate-limit answer instead of believing it: 429 is the
        board saying 'ask me later', not 'this job is fine'. Treating it as a
        pass published three roles that were already 410 Gone."""
        for attempt in range(THROTTLE_RETRIES + 1):
            try:
                req = Request(url, method=method, headers={'User-Agent': 'Mozilla/5.0'})
                with pacer.slot(url):
                    resp = urlopen(req, timeout=timeout, context=ctx)
                return resp.status
            except HTTPError as e:
                if e.code in (429, 503) and attempt < THROTTLE_RETRIES:
                    wait = attempt * 2 + 2
                    try:
                        wait = min(20, max(wait, int(e.headers.get("Retry-After", 0))))
                    except (TypeError, ValueError):
                        pass
                    time.sleep(wait + random.uniform(0, 1.5))
                    continue
                return e.code
            except Exception as e:
                return UNREACHABLE if is_network_error(e) else 0
        return 429

    def check(j):
        url = j["apply_url"]
        # HEAD first; some servers (jobs.workable.com/view, t.mercor.com) 404
        # on HEAD while serving GET fine. Fall back to GET before declaring dead.
        status = fetch(url, 'HEAD', 12)
        if status in (404, 410, 405, 501):
            status = fetch(url, 'GET', 15)
        return j, status

    # Design iteration only. The sweep is paced per host and takes minutes;
    # a layout change does not need it. Never use this for a deploy build -
    # the whole point of the gate is that a dead apply link never ships.
    if "--skip-links" in sys.argv:
        print("SKIPPING link check (--skip-links) - do not deploy this build")
        return list(jobs)

    print(f"Checking {len(jobs)} apply URLs...")
    alive, dead, unreachable = [], [], []
    with ThreadPoolExecutor(max_workers=CHECK_WORKERS) as pool:
        futures = {pool.submit(check, j): j for j in jobs}
        for f in as_completed(futures):
            j, status = f.result()
            if status in (UNREACHABLE, 429, 503):
                unreachable.append(j)
            elif status in (404, 410, 0):
                dead.append(j)
            else:
                alive.append(j)

    # Circuit breaker: if most checks never reached a server, the fault is
    # this machine's connection, not the job boards. Skip the gate entirely
    # rather than deleting the whole site from a local network blip.
    if jobs and len(unreachable) > len(jobs) // 2:
        print(f"  NETWORK UNAVAILABLE: {len(unreachable)}/{len(jobs)} checks could not "
              f"reach any server (DNS/connection failure).")
        print("  Skipping link-health gate this run; keeping all jobs as-is.")
        return list(jobs)

    # Per the standing policy: real 404/410 is dead, connection errors are
    # alive-but-flagged. Unreachable jobs stay published and get retried
    # on the next run.
    print(f"  Alive: {len(alive)} | Dead: {len(dead)} | Unreachable: {len(unreachable)}")
    for j in dead:
        print(f"  DEAD: {j['title'][:60]} | {j['apply_url'][:80]}")
    for j in unreachable[:10]:
        print(f"  UNREACHABLE (kept): {j['title'][:50]} | {j['apply_url'][:70]}")
    if len(unreachable) > 10:
        print(f"  ... and {len(unreachable) - 10} more unreachable (kept)")

    # Rebuild by filtering the original list, not by concatenating the two
    # buckets: as_completed() returns in completion order, and build_home's
    # round-robin relies on the query's posted_at DESC ordering being intact.
    dead_ids = {j["id"] for j in dead}
    survivors = [j for j in jobs if j["id"] not in dead_ids]
    if len(survivors) < 40:
        print(f"FATAL: Only {len(survivors)} survive (min 40). Aborting.")
        raise SystemExit(1)
    return survivors

STAMP_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>'

def is_verified(c_or_tier):
    """Accepts either a company row or a raw tier string."""
    tier = c_or_tier
    if hasattr(c_or_tier, "keys"):
        tier = c_or_tier["tier"] if "tier" in c_or_tier.keys() else None
    return (tier or "").upper() == "A"

def verified_badge_html(tier):
    """The stamp — public label for what used to render as 'Tier A'.
    Tier B/C never get a badge at all; there is nothing to claim about them."""
    if not is_verified(tier):
        return ""
    return f'<span class="stamp">{STAMP_SVG}Verified</span>'

def excerpt(text, length=100):
    text = (text or "").strip()
    if len(text) <= length:
        return text
    cut = text[:length].rsplit(" ", 1)[0]
    return cut.rstrip(",.;:") + "…"

def company_card(c):
    """Compact row card — used for the Platforms and All Other Companies
    sections, where there's no verification claim to make and often no
    description to show."""
    name = esc(c["name"])
    slug = c["slug"]
    kind = c["kind"] or ""
    count = c["job_count"]
    kind_badge = {"agency": "Agency", "platform": "Platform", "employer": "Employer"}.get(kind, "")
    logo = logo_img_html(slug, name, 44)
    return f"""<a href="/companies/{slug}/" class="company-card">
<div class="company-card__logo-wrap">{logo}</div>
<div class="company-card__body">
<div class="company-card__name">{name}</div>
<div class="company-card__meta"><span class="company-card__badge">{kind_badge}</span></div>
</div>
<div class="company-card__count">{count} <span class="company-card__count-label">jobs</span></div>
</a>"""

def company_card_featured(c, entry_count=0):
    """Spotlight card for Verified companies — homepage + directory top
    section. Carries the stamp, a description excerpt, and an entry-level
    chip when this company has entry-level roles live."""
    name = esc(c["name"])
    slug = c["slug"]
    kind = c["kind"] or ""
    count = c["job_count"]
    kind_badge = {"agency": "Agency", "platform": "Platform", "employer": "Employer"}.get(kind, "")
    logo = logo_img_html(slug, name, 52)
    desc = excerpt(c["description"] if "description" in c.keys() else "", 110)
    chip = f'<span class="chip">{entry_count} entry-level</span>' if entry_count else ""
    return f"""<a href="/companies/{slug}/" class="company-card company-card--featured">
<span class="stamp">{STAMP_SVG}Verified</span>
<div class="company-card__logo-wrap">{logo}</div>
<div class="company-card__name">{name}</div>
<div class="company-card__meta"><span class="company-card__badge">{kind_badge}</span></div>
{desc and f'<p class="company-card__excerpt">{esc(desc)}</p>' or '<p class="company-card__excerpt">&nbsp;</p>'}
<div class="company-card__footer-row"><span class="company-card__count">{count} <span class="company-card__count-label">jobs</span></span>{chip}</div>
</a>"""

# ── PAGE BUILDERS ──

CURRENCY_SYMBOL = {"ZAR": "R", "USD": "$", "EUR": "€", "GBP": "£", "AUD": "A$", "CAD": "C$"}


def fmt_pay(j):
    """A single pay string, or None when the posting does not state one.
    Never guesses a currency: a figure with no currency attached is not a
    figure we are willing to print."""
    lo = j["salary_min"]
    hi = j["salary_max"] if "salary_max" in j.keys() else None
    cur = j["salary_currency"]
    if not lo or not cur:
        return None
    sym = CURRENCY_SYMBOL.get(cur, cur + " ")
    per = {"mo": "/mo", "yr": "/yr", "hr": "/hr"}.get(j["salary_period"], "")
    def n(v):
        return "{:,.0f}".format(v).replace(",", " ")
    body = n(lo) if (not hi or hi == lo) else "{} – {}".format(n(lo), n(hi))
    return "{}{}<em>{}</em>".format(sym, body, per)


def ent_card(c, entry_count=0, job_count=None):
    """One card for anything with a logo and a name - platform, agency or
    employer. Replaces the three that grew separately. The stamp sits in the
    flow beside the logo; absolutely positioning it top-right is what forced
    company names to wrap early and left every row of the grid ragged."""
    name = esc(c["name"])
    slug = c["slug"]
    n = c["job_count"] if job_count is None else job_count
    kind = c["kind"] or ""
    kind_badge = {"agency": "Agency", "platform": "Platform",
                  "employer": "Employer"}.get(kind, "")
    desc = excerpt(c["description"] if "description" in c.keys() else "", 130)
    diff = difficulty_badge_html(col(c, "difficulty"))
    stamp = verified_badge_html(col(c, "tier"))
    tags = ""
    if kind_badge:
        tags += '<span class="company-card__badge">%s</span>' % kind_badge
    tags += diff
    if n:
        foot = ('<span class="ent-card__count">%d <span>role%s</span></span>'
                % (n, "" if n == 1 else "s"))
        if entry_count:
            foot += '<span class="chip">%d entry-level</span>' % entry_count
    else:
        foot = '<span class="ent-card__none">Sign-up open</span>'
    return f"""<a href="/companies/{slug}/" class="ent-card">
<div class="ent-card__top"><div class="ent-card__logo">{logo_img_html(slug, c['name'], 52)}</div>{stamp}</div>
<h3>{name}</h3>
{tags and f'<div class="ent-card__tags">{tags}</div>' or ''}
<p class="ent-card__desc">{esc(desc)}</p>
<div class="ent-card__foot">{foot}</div>
</a>"""


def role_row(j):
    """A role as a list row. Same four facts as the card, same order:
    title, where you must be, level, pay. Pay is never omitted - 'Not
    published' is information a job seeker needs."""
    pay = fmt_pay(j)
    pay_html = (f'<div class="role-row__pay">{pay}</div>' if pay
                else '<div class="role-row__pay role-row__pay--none">Not published</div>')
    meta = " &middot; ".join(x for x in [
        esc((j["company_name"] or "")[:40]),
        esc(fmt_loc(j["sa_evidence"])[:64]),
        esc(j["employment_type"] or ""),
    ] if x)
    return f"""<a href="/jobs/{j['slug']}/" class="role-row">
<div class="role-row__main"><div class="role-row__title">{esc((j['title'] or '')[:90])}</div>
<div class="role-row__meta">{meta}</div></div>
{seniority_badge_html(j['seniority'] if 'seniority' in j.keys() else None)}
{pay_html}
</a>"""


def ledger_row(j):
    """Recent postings render as a record rather than a fourth grid of cards."""
    sen = j["seniority"] if "seniority" in j.keys() else None
    lvl_cls = " ledger__lvl--entry" if sen == "Entry" else ""
    return f"""<a href="/jobs/{j['slug']}/" class="ledger__row">
<span class="ledger__title">{esc((j['title'] or '')[:70])}</span>
<span class="ledger__co">{esc((j['company_name'] or '')[:32])}</span>
<span class="ledger__lvl{lvl_cls}">{esc(sen or '')}</span>
<span class="ledger__date">{fmt_date(j['posted_at'])}</span>
</a>"""


def build_home(jobs, companies, categories):
    total = len(jobs)
    company_count = len(companies)

    verified = [c for c in companies if is_verified(c)]
    verified_count = len(verified)

    entry_counts = {}
    for j in jobs:
        if j["seniority"] == "Entry":
            entry_counts[j["company_slug"]] = entry_counts.get(j["company_slug"], 0) + 1
    entry_total = sum(entry_counts.values())
    paid_total = sum(1 for j in jobs if j["salary_min"] and j["salary_currency"])

    # Verified platforms, most inventory first, six on the page.
    spotlight = sorted(verified, key=lambda c: -(c["job_count"] or 0))[:6]
    ent_html = "".join(ent_card(c, entry_counts.get(c["slug"], 0)) for c in spotlight)

    # Entry-level roles at verified companies. Roles that state a figure come
    # first: for this reader the number is the whole point.
    verified_slugs = {c["slug"] for c in verified}
    entry_pool = [j for j in jobs if j["seniority"] == "Entry" and j["company_slug"] in verified_slugs]
    entry_pool.sort(key=lambda j: (0 if (j["salary_min"] and j["salary_currency"]) else 1))
    entry_rows = "".join(role_row(j) for j in entry_pool[:5])

    # Recent postings, diversified across companies so one big scrape cannot
    # fill the whole list.
    cutoff = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
    recent = [j for j in jobs if j["posted_at"] and j["posted_at"] >= cutoff]
    by_company = {}
    for j in recent:
        by_company.setdefault(j["company_slug"], []).append(j)
    latest = []
    while by_company and len(latest) < 6:
        progressed = False
        for slug in list(by_company.keys()):
            if len(latest) >= 6:
                break
            if by_company[slug]:
                latest.append(by_company[slug].pop(0))
                progressed = True
            else:
                del by_company[slug]
        if not progressed:
            break
    ledger_html = "".join(ledger_row(j) for j in latest)

    posts = guides_content.get_posts()[:2]
    guides_html = "".join(f"""<a href="/guides/{p['slug']}/" class="guide-card">
<div class="guide-card__date">{p['date']}</div>
<h3 class="guide-card__title">{esc(p['title'])}</h3>
<p class="guide-card__excerpt">{esc(p['excerpt'])}</p>
</a>""" for p in posts)

    # Browse by platform category. Rendered from the database and skipping
    # empty categories, so it is correct today with one category and correct
    # later with nine - no second edit. Held back entirely until a second
    # category has members, because one lone card at the top of the homepage
    # reads as thin rather than as a start.
    cat_blocks = []
    for cat_slug, (heading, _blurb) in PLATFORM_CATEGORIES.items():
        members = [c for c in companies if (col(c, "platform_category") or "") == cat_slug]
        if not members:
            continue
        n_roles = sum(c["job_count"] or 0 for c in members)
        cat_blocks.append(f"""<a href="/platforms/{cat_slug}/" class="cat-card">
<h3>{esc(heading)}</h3><div class="cat-card__count">{len(members)} platforms &middot; {n_roles} roles</div></a>""")
    cat_section = ""
    if len(cat_blocks) > 1:
        cat_section = f"""<section class="section section--alt"><div class="container">
<div class="sec-head"><div class="sec-head__text"><h2>Browse by platform category</h2>
<p>Every platform checked against its own site before it appears here.</p></div>
<a href="/platforms/" class="sec-head__link">All categories &rarr;</a></div>
<div class="cat-grid">{''.join(cat_blocks)}</div></div></section>"""

    body = f"""<section class="hero"><div class="hero__inner">
<div class="hero__lead">
<span class="eyebrow">Checked against primary sources</span>
<h1>Remote work that actually takes South Africans</h1>
<p>Platforms and agencies checked one by one against their own sites &mdash; who they take, what they pay, and how the money reaches you.</p>
<div class="hero__cta"><a href="/platforms/" class="btn btn--primary btn--lg">Start with the {verified_count} verified platforms &rarr;</a>
<a href="/about/" class="btn btn--ghost btn--lg">How this works</a></div>
</div>
<div class="hero__record"><h2>On the record today</h2>
<div class="rec-row rec-row--verified"><span>Verified platforms</span><strong>{verified_count}</strong></div>
<div class="rec-row"><span>Open roles</span><strong>{total}</strong></div>
<div class="rec-row"><span>No experience needed</span><strong>{entry_total}</strong></div>
<div class="rec-row"><span>With a pay figure</span><strong>{paid_total}</strong></div>
</div></div></section>

<section class="startbar"><div class="startbar__inner">
<a href="/companies/#verified" class="startbar__item startbar__item--go"><span class="startbar__tag">Start here</span>
<div class="startbar__title">No experience yet</div><div class="startbar__sub">{entry_total} roles that say so outright &rarr;</div></a>
<a href="/platforms/" class="startbar__item"><span class="startbar__tag">Or</span>
<div class="startbar__title">Join a platform instead</div><div class="startbar__sub">Sign up once, they find the work &rarr;</div></a>
<a href="/guides/" class="startbar__item"><span class="startbar__tag">Or</span>
<div class="startbar__title">Read first</div><div class="startbar__sub">How the money reaches a SA account &rarr;</div></a>
</div></section>

<section class="section"><div class="container">
<div class="sec-head"><div class="sec-head__text">{verified_count and verified_badge_html('A') or ''}
<h2>{verified_count} platforms we checked by hand</h2>
<p>Each one read against its own site: a quote saying South Africans are taken, what it pays, and how you get in. Nothing here is scraped from a directory.</p></div>
<a href="/companies/" class="sec-head__link">All {company_count} companies &rarr;</a></div>
<div class="ent-grid">{ent_html}</div>
</div></section>

{f'''<section class="section section--alt"><div class="container">
<div class="sec-head"><div class="sec-head__text"><span class="eyebrow">No experience required</span>
<h2>Where to start with no track record</h2>
<p>{entry_total} roles across the verified platforms say outright that they take beginners.</p></div>
<a href="/companies/#verified" class="sec-head__link">All {entry_total} &rarr;</a></div>
<div class="rolelist">{entry_rows}</div>
</div></section>''' if entry_rows else ''}

{f'''<section class="section"><div class="container">
<div class="sec-head"><div class="sec-head__text"><span class="eyebrow eyebrow--brand">Last 30 days</span>
<h2>Added recently</h2><p>Every apply link is re-checked on each build.</p></div>
<a href="/categories/" class="sec-head__link">Browse by category &rarr;</a></div>
<div class="ledger"><div class="ledger__row ledger__head"><span>Role</span><span>Platform</span><span>Level</span><span style="text-align:right">Posted</span></div>
{ledger_html}</div>
</div></section>''' if ledger_html else ''}

{cat_section}

<section class="section section--alt"><div class="container"><div class="guides-band">
<div class="guides-band__intro"><h2>Read before you apply</h2>
<p>What the platforms will not tell you about pay, tax and getting through a screening.</p>
<a href="/guides/" class="sec-head__link">All guides &rarr;</a></div>
<div class="guides-band__cards">{guides_html}</div>
</div></div></section>"""

    return page("Remote Jobs South Africa | SA Remote Jobs",
                f"{total} remote jobs open to South Africans, from {verified_count} platforms "
                f"checked by hand. {entry_total} need no experience.",
                "/", body)


def build_job_page(j):
    ld = job_ld_json(j)
    title = esc(j["title"])
    company = esc(j["company_name"])
    company_slug = j["company_slug"] or ""
    desc = j["description"] or "No description available."
    # Descriptions may be double-encoded; unescape/strip twice, then format
    for _ in range(2):
        desc = _html.unescape(desc)
        desc = re.sub(r'<[^>]+>', '\n', desc)
    desc_clean = re.sub(r'\n{3,}', '\n\n', desc).strip()
    loc = esc(fmt_loc(j["sa_evidence"]))
    emp_type = esc(j["employment_type"] or "")
    posted = fmt_date(j["posted_at"])
    apply_url = esc(j["apply_url"] or "#")
    sa_elig = j["sa_eligibility"] or "global"
    category = j["category"] or ""
    cat_label = CATEGORY_LABELS.get(category, "")

    eligibility_badge = ""
    if sa_elig == "explicit":
        eligibility_badge = '<span style="background:#dcfce7;color:#166534;padding:4px 10px;border-radius:4px;font-size:0.85rem">Open to South Africa</span>'
    elif sa_elig == "global":
        eligibility_badge = '<span style="background:#fef3c7;color:#92400e;padding:4px 10px;border-radius:4px;font-size:0.85rem">Global remote — confirm eligibility</span>'

    report_link = f'<p style="margin-top:16px;font-size:0.85rem;color:#94a3b8"><a href="mailto:hello@saremotejobs.co.za?subject=Expired%20job%3A%20{esc(title)}">Report this job as expired</a></p>'

    body = f"""<section class="section"><div class="container" style="max-width:800px">
<p style="margin-bottom:8px"><a href="/companies/{company_slug}/" style="color:var(--brand);font-size:0.9rem">&larr; Back to {esc(company)}</a></p>
<h1 style="font-size:2rem;margin-bottom:8px">{title}</h1>
<div style="display:flex;gap:12px;align-items:center;margin-bottom:16px;flex-wrap:wrap">
<a href="/companies/{company_slug}/" style="font-weight:500;color:var(--brand);text-decoration:none">{company}</a>
<span style="color:var(--body)">{loc}</span>
<span style="color:var(--body)">{emp_type}</span>
{cat_label and f'<a href="/categories/{category}/" style="font-size:0.85rem;color:var(--body);background:var(--bg-alt);padding:2px 8px;border-radius:4px">{cat_label}</a>' or ''}
{eligibility_badge}
</div>
<div style="margin-bottom:24px"><a href="/go/{esc(j['slug'])}/" class="btn btn--primary btn--lg" target="_blank" rel="noopener nofollow">Apply on Employer Site &rarr;</a></div>
<div class="prose" style="max-width:100%"><p style="white-space:pre-wrap;line-height:1.7">{esc(desc_clean)}</p></div>
<div style="margin-top:32px;padding:16px;background:var(--bg-alt);border-radius:var(--radius);border:1px solid var(--line)">
<p style="font-size:0.88rem;color:var(--body);margin:0"><strong>Disclaimer:</strong> SA Remote Jobs is a job aggregator, not the employer. Always confirm requirements and eligibility directly on the employer's career page before applying. We check apply links before publishing but cannot guarantee a listing remains active.</p>
</div>
{report_link}
</div></section>"""
    return page(f"{title} at {company} | SA Remote Jobs",
                f"Apply for {title} at {company}. {desc_clean[:150]}...",
                f"/jobs/{j['slug']}/", body, extra=ld)

def build_category_page(slug, jobs):
    label = CATEGORY_LABELS.get(slug, slug)
    all_html = ''.join(job_card(j, company_link=True) for j in jobs)
    body = f"""<section class="section"><div class="container">
<h1 style="font-size:2rem;margin-bottom:6px">{label}</h1>
<p style="color:var(--body);margin-bottom:20px">{len(jobs)} remote positions for South Africans in {label.lower()}.</p>
<div class="job-grid">{all_html}</div>
</div></section>"""
    return page(f"{label} Remote Jobs — South Africa | SA Remote Jobs",
                f"Browse {len(jobs)}+ {label.lower()} remote jobs for South Africans. Foreign currency pay.",
                f"/categories/{slug}/", body)

def sort_entry_first(jobs):
    """Tier A pages surface entry-level roles first, not raw date order."""
    entry = [j for j in jobs if j["seniority"] == "Entry"]
    rest = [j for j in jobs if j["seniority"] != "Entry"]
    return entry, rest

def col(row, name, default=None):
    """Safe column access - platform fields are new and not every query
    selects them."""
    try:
        return row[name] if name in row.keys() else default
    except (IndexError, KeyError):
        return default


DIFFICULTY_LABELS = {
    "easy":   ("Open to beginners", "No experience needed to get started."),
    "medium": ("Some experience needed", "Expect a screening or vetting step."),
    "hard":   ("Competitive", "Selective intake - a strong track record helps."),
}


def difficulty_badge_html(difficulty):
    key = (difficulty or "").strip().lower()
    if key not in DIFFICULTY_LABELS:
        return ""
    label, _ = DIFFICULTY_LABELS[key]
    return f'<span class="difficulty-chip difficulty-chip--{key}">{esc(label)}</span>'


CHEVRON_SVG = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" '
               'stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>')


def pay_buckets(jobs):
    """Group stated figures by currency AND period. Never mix them: doing so
    published 'ZAR 80 - 100,000 per month' on the Somewhere page, where the 80
    was a USD hourly rate. Returns the largest bucket and how many rows sit
    outside it."""
    figs = [j for j in jobs if j["salary_min"] and j["salary_currency"]]
    if not figs:
        return None, None, [], 0
    buckets = {}
    for j in figs:
        buckets.setdefault((j["salary_currency"], j["salary_period"]), []).append(j)
    (cur, period), rows = max(buckets.items(), key=lambda kv: len(kv[1]))
    return cur, period, rows, len(figs) - len(rows)


def pctile(vals, q):
    v = sorted(vals)
    k = (len(v) - 1) * q
    f = int(k)
    return v[f] if f + 1 >= len(v) else v[f] + (v[f + 1] - v[f]) * (k - f)


def build_platform_page(comp, jobs):
    """Platform page built to the approved content floor: what it is, whether a
    South African can join, what it pays, how the money reaches you, how hard
    it is to get in, how to sign up, then the roles.

    Two things the v3 layout fixes. The page was an 820px column alone in a
    1440px window, so half the viewport was empty and the sign-up scrolled out
    of reach - it now has a sticky sidebar. And every role was printed in full,
    which made Somewhere 51,000px tall; entry-level now shows in full and the
    rest fold behind a <details>, so all of them stay in the DOM and in the
    sitemap while the page stays readable.
    """
    name = esc(comp["name"])
    slug = comp["slug"]
    tier = col(comp, "tier")
    domain = comp["domain"] or ""
    kind = comp["kind"] or "employer"
    kind_badge = {"agency": "Agency", "platform": "Platform",
                  "employer": "Employer"}.get(kind, kind.title())

    desc = comp["description"] or ""
    sa_quote = col(comp, "sa_quote") or ""
    pay_note = col(comp, "pay_note") or ""
    payment = comp["payment_methods"] or ""
    difficulty = col(comp, "difficulty") or ""
    signup = col(comp, "signup_url") or comp["referral_url"] or ""
    _, diff_note = DIFFICULTY_LABELS.get(difficulty.lower(), ("", ""))
    diff_label, _ = DIFFICULTY_LABELS.get(difficulty.lower(), ("", ""))

    try:
        urls = json.loads(comp["evidence_urls"] or "[]")
    except (ValueError, TypeError):
        urls = []
    evidence_html = "".join(
        f'<li><a href="{esc(u)}" target="_blank" rel="noopener">{esc(u)}</a></li>' for u in urls)

    entry, rest = sort_entry_first(jobs)

    # Observed pay, only where a researched note has not already said it
    # better. A raw min-max is worthless here: one mis-parsed row drags the
    # Somewhere range to $600-100,000, so quote a 10th-90th band instead.
    cur, period, rows, outside = pay_buckets(jobs)
    observed = ""
    if rows and not pay_note:
        floors = [j["salary_min"] for j in rows]
        lo, hi = pctile(floors, 0.10), pctile(floors, 0.90)
        per = {"mo": "per month", "yr": "per year", "hr": "per hour"}.get(period, "")
        band = f"{cur} {lo:,.0f}" if lo == hi else f"{cur} {lo:,.0f} &ndash; {hi:,.0f}"
        extra = (f" A further {outside} quote in another currency or period." if outside else "")
        observed = f"""<div class="pay-observed">
<div class="pay-observed__label">Observed in the roles we list</div>
<div class="pay-observed__figure"><strong>{band}</strong>
<span>{per}, across the {len(rows)} of {len(jobs)} roles that state a figure. Middle 80%.{extra}</span></div></div>"""

    # Sidebar "typical pay" - the median of the dominant bucket, labelled as a
    # median. Never the raw maximum, which is always an outlier.
    if rows:
        med = pctile([j["salary_min"] for j in rows], 0.50)
        per_short = {"mo": "/mo", "yr": "/yr", "hr": "/hr"}.get(period, "")
        sym = CURRENCY_SYMBOL.get(cur, cur + " ")
        pay_stat = f'<strong>{sym}{med:,.0f}{per_short}</strong>'
        pay_label = "Median advertised"
    else:
        pay_stat = '<em>Set by employer</em>'
        pay_label = "Pay"

    # ── roles ──
    if jobs:
        if entry:
            roles_body = f"""<div class="roles__tag"><b>No experience required</b><i>{len(entry)}</i></div>
<div class="job-grid">{''.join(job_card(j) for j in entry)}</div>"""
            if rest:
                roles_body += f"""<details class="rolefold">
<summary>Show the other {len(rest)} role{'s' if len(rest) != 1 else ''} {CHEVRON_SVG}</summary>
<div class="rolefold__body"><div class="roles__tag"><b class="is-plain">Everything else</b><i>{len(rest)}</i></div>
<div class="job-grid">{''.join(job_card(j) for j in rest)}</div></div></details>
<p class="rolefold__note">All {len(jobs)} stay on this page and in the sitemap &mdash; folding is display only.</p>"""
        else:
            roles_body = f'<div class="job-grid">{"".join(job_card(j) for j in jobs)}</div>'
        roles_html = f"""<section class="roles" id="roles">
<div class="roles__head"><h2>Open roles</h2><span class="roles__count">{len(jobs)} live today</span></div>
<p class="roles__note">Entry-level first, in full. Everything else is folded away so this page stays readable.</p>
{roles_body}</section>"""
    else:
        roles_html = f"""<section class="roles" id="roles">
<div class="roles__head"><h2>Open roles</h2><span class="roles__count">None listed with us</span></div>
<div class="platform-empty">
<p><strong>Nothing open here right now &mdash; and that is normal.</strong> {name} is a platform you
join, not a queue you wait in. Roles come and go faster than we re-check them, so an empty list here
does not mean an empty board there.</p>
<p style="margin-top:10px">Sign up directly and you will be considered as roles come in.</p>
</div></section>"""

    toc = ['<li><a href="#eligibility">Can a South African join?</a></li>',
           '<li><a href="#pay">What it pays</a></li>']
    if payment:
        toc.append('<li><a href="#money">How the money reaches you</a></li>')
    if diff_note:
        toc.append('<li><a href="#entry">How hard is it to get in?</a></li>')
    toc.append(f'<li><a href="#roles">Open roles{f" ({len(jobs)})" if jobs else ""}</a></li>')

    side_cta = ""
    if signup:
        side_cta = f"""<a href="{esc(signup)}" class="btn btn--primary" target="_blank" rel="noopener">Sign up on {name} &rarr;</a>
<p class="side-note">You apply on {name}&rsquo;s own site. We are not the employer and never charge you.</p>"""

    body = f"""<div class="plat-wrap">
<div class="plat-main">
<a href="/platforms/agencies/" class="plat-back">&larr; Agencies &amp; Talent Platforms</a>
<div class="plat-head">
<div class="plat-head__logo">{logo_img_html(slug, comp['name'], 62)}</div>
<div class="plat-head__body"><h1>{name}</h1>
<div class="plat-head__tags">{verified_badge_html(tier)}<span class="company-card__badge">{kind_badge}</span>{difficulty_badge_html(difficulty)}
{domain and f'<span class="plat-domain">{esc(domain)}</span>' or ''}</div></div>
</div>

<p class="plat-intro">{esc(desc)}</p>

<div class="floor-block" id="eligibility">
<h2>Can a South African join?</h2>
{sa_quote and f'<blockquote class="floor-quote">{esc(sa_quote)}</blockquote>' or ''}
{evidence_html and f'<p class="floor-label">Checked against</p><ul class="floor-links">{evidence_html}</ul>' or '<p>Evidence pending verification.</p>'}
</div>

<div class="floor-block" id="pay">
<h2>What it pays</h2>
<p>{esc(pay_note) if pay_note else 'Not published by this company.'}</p>
{observed}
</div>

{payment and f'<div class="floor-block" id="money"><h2>How the money reaches you</h2><p>{esc(payment)}</p></div>' or ''}

{diff_note and f'<div class="floor-block" id="entry"><h2>How hard is it to get in?</h2><p>{esc(diff_note)}</p></div>' or ''}

{roles_html}
</div>

<aside class="plat-side">
<div class="side-card"><h2>At a glance</h2>
<div class="side-stat"><span>Open roles</span>{f'<strong>{len(jobs)}</strong>' if jobs else '<em>None today</em>'}</div>
<div class="side-stat side-stat--verified"><span>No experience needed</span>{f'<strong>{len(entry)}</strong>' if entry else '<em>&mdash;</em>'}</div>
<div class="side-stat"><span>{pay_label}</span>{pay_stat}</div>
<div class="side-stat"><span>Getting in</span>{difficulty_badge_html(difficulty) or '<em>Not stated</em>'}</div>
{side_cta}
</div>
<div class="side-toc"><h2 style="font-family:var(--font-mono);font-size:0.68rem;font-weight:600;letter-spacing:0.12em;text-transform:uppercase;color:var(--body);margin-bottom:9px">On this page</h2>
<ul>{''.join(toc)}</ul></div>
</aside>
</div>"""

    meta = desc[:150] if desc else f"{comp['name']} hires South Africans for remote work."
    return page(f"{name} &mdash; Remote Jobs for South Africans | SA Remote Jobs",
                meta, f"/companies/{slug}/", body)


def build_company_page(comp, jobs):
    """Build company page. Only if company has description (the §4a floor)."""
    if col(comp, "platform_category"):
        return build_platform_page(comp, jobs)

    name = esc(comp["name"])
    desc = comp["description"] or ""
    kind = comp["kind"] or "employer"
    tier = comp["tier"] if "tier" in comp.keys() else None
    evidence_urls = comp["evidence_urls"] or "[]"
    sa_acc = comp["sa_accepted"]
    payment = comp["payment_methods"] or ""
    referral = comp["referral_url"] or ""
    domain = comp["domain"] or ""

    # Aggregated stats from jobs
    salaries = []
    categories_seen = set()
    for j in jobs:
        if j["salary_currency"]:
            s = f'{j["salary_currency"]} {j["salary_min"] or "" or ""}'
            if s not in salaries and j["salary_min"]:
                salaries.append(s)
        if j["category"]:
            categories_seen.add(j["category"])

    kind_badge = {"agency": "Agency", "platform": "Platform", "employer": "Employer"}.get(kind, kind.title())

    # Determine if this company meets the page floor
    has_page = bool(desc and len(desc) > 50)

    verified_html = verified_badge_html(tier)
    is_tier_a = is_verified(tier)

    def roles_section_html():
        """Verified companies surface entry-level roles in their own
        subsection, above the rest, instead of raw date order."""
        if not is_tier_a:
            return f'<div class="job-grid">{"".join(job_card(j) for j in jobs)}</div>'
        entry, rest = sort_entry_first(jobs)
        if not entry:
            return f'<div class="job-grid">{"".join(job_card(j) for j in jobs)}</div>'
        html = (f'<h3 style="font-size:1.05rem;margin-bottom:10px;color:var(--body)">'
                f'Entry-Level Roles ({len(entry)})</h3>'
                f'<div class="job-grid">{"".join(job_card(j) for j in entry)}</div>')
        if rest:
            html += (f'<h3 style="font-size:1.05rem;margin:28px 0 10px;color:var(--body)">'
                      f'Other Open Roles ({len(rest)})</h3>'
                      f'<div class="job-grid">{"".join(job_card(j) for j in rest)}</div>')
        return html

    # If no page-floor, redirect to jobs listing
    if not has_page:
        body = f"""<section class="section"><div class="container">
<h1 style="font-size:2rem;margin-bottom:4px">{name}</h1>
<span style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">{verified_html}<span class="company-card__badge">{kind_badge}</span>
{domain and f'<span style="color:var(--body);font-family:var(--font-mono);font-size:0.85rem">{domain}</span>' or ''}</span>
{referral and f'<div style="margin-top:16px"><a href="{esc(referral)}" class="btn btn--primary" target="_blank" rel="noopener">View on {name} &rarr;</a></div>' or ''}
<h2 style="font-size:1.3rem;margin-top:24px">Open Roles ({len(jobs)})</h2>
{roles_section_html()}
</div></section>"""
    else:
        evidence_html = ""
        try:
            urls = json.loads(evidence_urls)
            if urls:
                evidence_html = '<ul style="list-style:disc;padding-left:20px">' + ''.join(f'<li><a href="{esc(u)}" target="_blank" rel="noopener">{esc(u)}</a></li>' for u in urls) + '</ul>'
        except: pass

        body = f"""<section class="section"><div class="container" style="max-width:800px">
<h1 style="font-size:2rem;margin-bottom:4px">{name}</h1>
<span style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">{verified_html}<span class="company-card__badge">{kind_badge}</span>
{domain and f'<span style="color:var(--body);font-family:var(--font-mono);font-size:0.85rem">{domain}</span>' or ''}</span>
<div class="prose" style="margin-top:16px"><p>{esc(desc)}</p></div>

<h2 style="font-size:1.3rem;margin-top:24px">Evidence They Hire South Africans</h2>
{evidence_html or '<p style="color:var(--body)">Evidence pending verification.</p>'}

{payment and f'<div style="margin-top:20px"><h2 style="font-size:1.3rem">How You Get Paid</h2><p style="color:var(--body)">{esc(payment)}</p></div>' or ''}
{salaries and f'<div style="margin-top:20px"><h2 style="font-size:1.3rem">Observed Pay Ranges</h2><p style="color:var(--body)">{", ".join(salaries[:10])}</p></div>' or ''}

{referral and f'<div style="margin-top:24px"><a href="{esc(referral)}" class="btn btn--primary btn--lg" target="_blank" rel="noopener">Apply / Sign Up on {name} &rarr;</a></div>' or ''}

<h2 style="font-size:1.3rem;margin-top:32px">Open Roles ({len(jobs)})</h2>
{roles_section_html()}
</div></section>"""

    return page(f"{name} — Remote Jobs for South Africans | SA Remote Jobs",
                f"{name} hires South Africans for remote work. {len(jobs)} open roles. {'Foreign currency pay.' if salaries else ''}",
                f"/companies/{comp['slug']}/", body)

# Three sections, named for what they actually are to a visitor — not a
# trust ranking. "Verified" is the only one that makes a claim; the other
# two are honest about being unresearched groupings (a platform category,
# and everything else).
DIR_SECTIONS = [
    ("A", "verified", "Verified Companies",
     "Individually researched — real evidence they hire South Africans, how pay works, and a genuine application route."),
    ("B", "platforms", "AI Training & Freelance Platforms",
     "Global AI-training and freelance platforms open to South African signups."),
    ("C", "all-other", "All Other Companies",
     "Every other company with at least one live South Africa-eligible role, sourced automatically and not yet individually checked."),
]

PLATFORM_CATEGORIES = {
    "agencies": ("Agencies & Talent Platforms",
                 "They find the work for you. You apply once, they match you to a role at an "
                 "overseas company, and they are paid by the employer &mdash; never by you."),
}


def platform_card(c, job_count):
    """Card for the category index. Leads with the two things a beginner
    actually needs: how hard it is to get in, and whether there is work now."""
    diff = col(c, "difficulty") or ""
    roles = (f'<span class="platform-card__stat">{job_count} open role{"s" if job_count != 1 else ""}</span>'
             if job_count else '<span class="platform-card__stat platform-card__stat--none">Sign-up open</span>')
    return f"""<a href="/companies/{c['slug']}/" class="platform-card">
<div class="platform-card__head">{logo_img_html(c['slug'], c['name'], 40)}
<div><h3>{esc(c['name'])}</h3>{difficulty_badge_html(diff)}</div></div>
<p class="platform-card__desc">{esc(excerpt(c['description'] or '', 150))}</p>
<div class="platform-card__foot">{roles}<span class="platform-card__more">View &rarr;</span></div>
</a>"""


def build_platform_category_page(cat_slug, companies, jobs):
    heading, blurb = PLATFORM_CATEGORIES[cat_slug]
    members = [c for c in companies if (col(c, "platform_category") or "") == cat_slug]
    members.sort(key=lambda c: -(c["job_count"] or 0))
    counts = {c["slug"]: sum(1 for j in jobs if j["company_slug"] == c["slug"]) for c in members}
    total = sum(counts.values())
    cards = ''.join(platform_card(c, counts[c["slug"]]) for c in members)
    body = f"""<section class="section"><div class="container">
<p style="margin-bottom:10px"><a href="/platforms/" style="color:var(--brand);font-size:0.9rem">&larr; All categories</a></p>
<h1 style="font-size:2.1rem;margin-bottom:8px">{heading}</h1>
<p style="color:var(--body);max-width:660px;margin-bottom:26px">{blurb}</p>
<p style="font-family:var(--font-mono);color:var(--body);margin-bottom:20px">{len(members)} platforms &middot; {total} open roles</p>
<div class="platform-grid">{cards}</div>
</div></section>"""
    return page(f"{heading} Hiring South Africans | SA Remote Jobs",
                f"{len(members)} agencies and talent platforms that place South Africans in remote roles with overseas companies.",
                f"/platforms/{cat_slug}/", body)


def build_platforms_index(companies, jobs):
    blocks = ""
    for cat_slug, (heading, blurb) in PLATFORM_CATEGORIES.items():
        members = [c for c in companies if (col(c, "platform_category") or "") == cat_slug]
        if not members:
            continue
        n = sum(1 for j in jobs if any(j["company_slug"] == c["slug"] for c in members))
        blocks += f"""<a href="/platforms/{cat_slug}/" class="cat-card">
<h3>{heading}</h3><div class="cat-card__count">{len(members)} platforms &middot; {n} roles</div></a>"""
    body = f"""<section class="section"><div class="container">
<h1 style="font-size:2.1rem;margin-bottom:8px">Where South Africans Find Remote Work</h1>
<p style="color:var(--body);max-width:680px;margin-bottom:28px">Every platform here has been checked
against its own site: whether South Africans can join, what it pays, and how the money reaches you.
Pick a category to start.</p>
<div class="cat-grid">{blocks}</div>
</div></section>"""
    return page("Remote Work Platforms for South Africans | SA Remote Jobs",
                "Browse platforms and agencies that hire South Africans for remote work, by category.",
                "/platforms/", body)


def build_companies_index(companies):
    by_tier = {"A": [], "B": [], "C": []}
    for c in companies:
        t = c["tier"] if "tier" in c.keys() else None
        by_tier.setdefault((t or "C").upper() if (t or "C").upper() in by_tier else "C", []).append(c)

    sections_html = ""
    for tier, anchor, heading, blurb in DIR_SECTIONS:
        group = by_tier.get(tier) or []
        if not group:
            continue
        if tier == "A":
            # Entry-level chip omitted here — this index has no per-job data,
            # just company_row.job_count. The homepage spotlight (which has
            # the full jobs list) shows the chip; this listing doesn't need it.
            cards = ''.join(company_card_featured(c) for c in group)
            grid_class = "company-spotlight"
        else:
            cards = ''.join(company_card(c) for c in group)
            grid_class = "company-grid"
        sections_html += f"""<div class="dir-section" id="{anchor}">
<div class="dir-section__head"><h2>{heading} <span style="font-family:var(--font-mono);font-weight:400;color:var(--body);font-size:1rem">({len(group)})</span></h2><p>{blurb}</p></div>
<div class="{grid_class}">{cards}</div>
</div>"""

    body = f"""<section class="section"><div class="container">
<h1 style="font-size:2rem;margin-bottom:6px">Companies Hiring South Africans</h1>
<p style="color:var(--body);margin-bottom:28px;max-width:680px">{len(companies)} companies that hire South Africans for remote work, paying in foreign currency. Companies we've individually verified sit up top; everything else is sourced automatically and grouped by what kind of listing it is.</p>
{sections_html}
</div></section>"""
    return page(f"Companies Hiring Remote Workers in South Africa | SA Remote Jobs",
                f"Browse {len(companies)} companies that hire South Africans for remote work. Foreign currency pay, remote positions.",
                "/companies/", body)

def build_categories_index(categories):
    items = ''.join(
        f'<a href="/categories/{s}/" class="cat-card"><h3>{CATEGORY_LABELS[s]}</h3><div class="cat-card__count">{categories.get(s, 0)} jobs</div></a>'
        for s in CATEGORY_SLUGS if categories.get(s, 0) >= 3
    )
    body = f"""<section class="section"><div class="container">
<h1 style="font-size:2rem;margin-bottom:6px">Browse by Category</h1>
<p style="color:var(--body);margin-bottom:20px">Find remote jobs for South Africans by role type.</p>
<div class="cat-grid">{items}</div>
</div></section>"""
    return page(f"Remote Job Categories — South Africa | SA Remote Jobs",
                f"Browse remote jobs by category: AI training, software, marketing, finance, design & more.",
                "/categories/", body)

def build_about():
    body = """<section class="section"><div class="container"><div class="prose" style="max-width:800px">
<h1 style="font-size:2rem">About SA Remote Jobs</h1>
<p>We built SA Remote Jobs because finding legitimate remote work as a South African is frustrating. Most global job boards are flooded with positions restricted to the US or EU — even when they say "remote."</p>
<p>We curate listings from companies that demonstrably hire in South Africa and pay in foreign currency. We check every apply link before publishing and use AI-assisted research to verify SA eligibility.</p>
<h2>How We Make Money</h2>
<p>SA Remote Jobs is free for job seekers. Some apply links carry referral codes from AI training platforms. Employers can also contact us to feature their positions.</p>
<p>Contact: <a href="mailto:hello@saremotejobs.co.za">hello@saremotejobs.co.za</a></p>
</div></div></section>"""
    return page("About SA Remote Jobs", "SA Remote Jobs connects South Africans with verified remote work paying foreign currency. No paywall, no sign-up.", "/about/", body)

def build_static(slug, title, content):
    body = f'<section class="section"><div class="container"><div class="prose" style="max-width:800px">{content}</div></div></section>'
    return page(f"{title} | SA Remote Jobs", f"{title} — SA Remote Jobs", f"/{slug}/", body)

def build_guides_index():
    posts = guides_content.get_posts()
    cards = ''.join(f"""<a href="/guides/{p['slug']}/" class="guide-card">
<div class="guide-card__date">{p['date']}</div>
<h3 class="guide-card__title">{esc(p['title'])}</h3>
<p class="guide-card__excerpt">{esc(p['excerpt'])}</p>
<div class="guide-card__more">Read &rarr;</div>
</a>""" for p in posts)
    body = f"""<section class="section"><div class="container">
<h1 style="font-size:2rem;margin-bottom:6px">Guides</h1>
<p style="color:var(--body);margin-bottom:28px">How remote work actually works for South Africans — eligibility, pay and platforms, verified.</p>
<div class="guide-grid">{cards}</div>
</div></section>"""
    return page("Guides — Remote Work for South Africans | SA Remote Jobs",
                "Practical guides on remote work for South Africans: which platforms accept SA applicants, what pay is real, and how it works.",
                "/guides/", body)

def build_guide_page(post):
    body = f"""<section class="section"><div class="container" style="max-width:800px">
<p style="margin-bottom:8px"><a href="/guides/" style="color:var(--brand);font-size:0.9rem">&larr; All guides</a></p>
<h1 style="font-size:2rem;margin-bottom:4px">{esc(post['title'])}</h1>
<p style="color:#94a3b8;font-size:0.9rem;margin-bottom:24px">{post['date']}</p>
<div class="prose" style="max-width:100%">{post['body']}</div>
</div></section>"""
    return page(f"{esc(post['title'])} | SA Remote Jobs Guides",
                post['excerpt'],
                f"/guides/{post['slug']}/", body)

def build_sitemap(slugs):
    today = datetime.now().strftime("%Y-%m-%d")
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for slug, prio in slugs:
        lines.append(f'  <url><loc>{SITE["domain"]}{slug}</loc><lastmod>{today}</lastmod><priority>{prio}</priority></url>')
    lines.append('</urlset>')
    return '\n'.join(lines)

def build_redirects(job_slugs, old_categories, old_cities):
    """Generate _redirects for Cloudflare Pages — all 301 permanent."""
    lines = [
        "# RESTRUCTURE: old flat URLs → new directory URLs (301 permanent)",
        "/jobs.html                    /categories/",
        "/jobs/                        /categories/",
        "/jobs                         /categories/",
        "/categories.html              /categories/",
        "/cities.html                  /categories/",
        "/guides.html                  /guides/",
        "/blog.html                    /guides/",
        "/about.html                   /about/",
        "/contact.html                 /contact/",
        "/faq.html                     /faq/",
        "/disclaimer.html              /disclaimer/",
        "/privacy-policy.html          /privacy/",
        "/terms-conditions.html        /terms/",
    ]
    # Old category redirects
    for old_slug, new_slug in [
        ("ai-data-training", "ai-data-training"),
        ("customer-service", "customer-support"),
        ("design-creative", "design-creative"),
        ("finance-accounting", "finance-accounting"),
        ("it-development", "software-it"),
        ("marketing-sales", "marketing-content"),
        ("remote-jobs", None),
    ]:
        if new_slug:
            lines.append(f"/category-{old_slug}.html       /categories/{new_slug}/")
        else:
            lines.append(f"/category-{old_slug}.html       /categories/")
    # City redirects
    for city_slug in old_cities:
        lines.append(f"/city-{city_slug}.html          /categories/")
    # Individual job redirects (old .html → new /)
    for slug in job_slugs:
        lines.append(f"/jobs/{slug}.html           /jobs/{slug}/")
    # Doorway pages
    for page in [
        "customer-service", "data-entry-and-admin", "design-and-creative",
        "it-and-development", "marketing-and-sales", "finance-and-accounting",
        "services", "service-areas",
    ]:
        lines.append(f"/{page}.html                  /jobs/")
    return '\n'.join(lines) + '\n'

# ═══════════════════════ MAIN ═══════════════════════
def main():
    # ── Load data ──
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row

    jobs = db.execute("""
        SELECT j.*, c.name as company_name, c.slug as company_slug, c.kind as company_kind,
               c.domain as company_domain, c.referral_url, c.description as company_desc
        FROM jobs j
        JOIN companies c ON c.id = j.company_id
        WHERE j.is_published = 1
          AND j.workplace_type = 'remote'
          AND COALESCE(c.blocked, 0) = 0
        ORDER BY j.posted_at DESC
    """).fetchall()
    print(f"Loaded {len(jobs)} jobs from DB")

    # Tier A companies show even at zero live jobs - Decision 4 ("companies
    # lead, jobs are the freshness layer") applies most to exactly the
    # companies researched carefully enough to be Tier A in the first place
    # (Somewhere has no scrapeable board at all; RAY AI, Globaltize etc. are
    # profile-only until a board/live req appears). Tier B/C stay gated on
    # job_count>0 so the directory doesn't fill with zero-job noise.
    companies = db.execute("""
        SELECT c.*, COUNT(j.id) as job_count
        FROM companies c
        LEFT JOIN jobs j ON j.company_id = c.id AND j.is_published = 1
        WHERE COALESCE(c.blocked, 0) = 0
        GROUP BY c.id
        HAVING job_count > 0 OR c.tier = 'A'
        ORDER BY job_count DESC
    """).fetchall()

    # Category distribution
    cat_dist = {}
    for j in jobs:
        cat = j["category"]
        if cat and cat in CATEGORY_SLUGS:
            cat_dist[cat] = cat_dist.get(cat, 0) + 1

    db.close()

    # ── Link health gate ──
    jobs = check_links(jobs)

    # ── Clear output directory (fix stale-file bug) ──
    if os.path.exists(OUT_DIR):
        # Remove all HTML files but keep .git
        for root, dirs, files in os.walk(OUT_DIR):
            if '.git' in dirs:
                dirs.remove('.git')
            for f in files:
                if f.endswith('.html') or f.endswith('.xml') or f == '_redirects' or f == 'robots.txt':
                    os.remove(os.path.join(root, f))
    print("Cleared old output files")

    os.makedirs(OUT_DIR, exist_ok=True)

    # ── Build pages ──
    pages = {}
    sitemap_slugs = [("/", "1.0"), ("/companies/", "0.9"), ("/categories/", "0.8"),
                     ("/guides/", "0.8"), ("/about/", "0.6"), ("/faq/", "0.5"), ("/contact/", "0.5")]

    # Home
    pages["index.html"] = build_home(jobs, companies, cat_dist)

    # Individual job pages (no /jobs/ index — replaced by company/category browsing)
    for j in jobs:
        slug = j["slug"] or ""
        if slug:
            os.makedirs(os.path.join(OUT_DIR, "jobs", slug), exist_ok=True)
            pages[f"jobs/{slug}/index.html"] = build_job_page(j)
            sitemap_slugs.append((f"/jobs/{slug}/", "0.7"))
            # Tracked apply redirect. Deliberately absent from the sitemap.
            os.makedirs(os.path.join(OUT_DIR, "go", slug), exist_ok=True)
            pages[f"go/{slug}/index.html"] = build_go_page(j)

    # Company pages
    # Platform categories - the new primary browse. Company pages keep their
    # existing /companies/{slug}/ URLs so nothing that is already indexed moves.
    os.makedirs(os.path.join(OUT_DIR, "platforms"), exist_ok=True)
    pages["platforms/index.html"] = build_platforms_index(companies, jobs)
    sitemap_slugs.append(("/platforms/", "0.9"))
    for cat_slug in PLATFORM_CATEGORIES:
        if not any((col(c, "platform_category") or "") == cat_slug for c in companies):
            continue
        os.makedirs(os.path.join(OUT_DIR, "platforms", cat_slug), exist_ok=True)
        pages[f"platforms/{cat_slug}/index.html"] = build_platform_category_page(cat_slug, companies, jobs)
        sitemap_slugs.append((f"/platforms/{cat_slug}/", "0.8"))

    os.makedirs(os.path.join(OUT_DIR, "companies"), exist_ok=True)
    pages["companies/index.html"] = build_companies_index(companies)
    for comp in companies:
        comp_jobs = [j for j in jobs if j["company_slug"] == comp["slug"]]
        os.makedirs(os.path.join(OUT_DIR, "companies", comp["slug"]), exist_ok=True)
        pages[f"companies/{comp['slug']}/index.html"] = build_company_page(comp, comp_jobs)
        sitemap_slugs.append((f"/companies/{comp['slug']}/", "0.7"))

    # Category pages
    os.makedirs(os.path.join(OUT_DIR, "categories"), exist_ok=True)
    pages["categories/index.html"] = build_categories_index(cat_dist)
    for slug in CATEGORY_SLUGS:
        cat_jobs = [j for j in jobs if j["category"] == slug]
        if cat_jobs:
            os.makedirs(os.path.join(OUT_DIR, "categories", slug), exist_ok=True)
            pages[f"categories/{slug}/index.html"] = build_category_page(slug, cat_jobs)
            sitemap_slugs.append((f"/categories/{slug}/", "0.7"))

    # Guides (blog)
    os.makedirs(os.path.join(OUT_DIR, "guides"), exist_ok=True)
    pages["guides/index.html"] = build_guides_index()
    for post in guides_content.get_posts():
        os.makedirs(os.path.join(OUT_DIR, "guides", post["slug"]), exist_ok=True)
        pages[f"guides/{post['slug']}/index.html"] = build_guide_page(post)
        sitemap_slugs.append((f"/guides/{post['slug']}/", "0.7"))

    # Static pages
    for s, t in [("about","About"),("faq","FAQ"),("contact","Contact"),
                  ("privacy","Privacy Policy"),("terms","Terms & Conditions"),("disclaimer","Disclaimer")]:
        os.makedirs(os.path.join(OUT_DIR, s), exist_ok=True)
        pages[f"{s}/index.html"] = build_static(s, t, f"<h1>{t}</h1><p>Contact us at <a href=\"mailto:hello@saremotejobs.co.za\">hello@saremotejobs.co.za</a></p>")

    # About page (more detailed)
    pages["about/index.html"] = build_about()

    # Sitemap
    pages["sitemap.xml"] = build_sitemap(sitemap_slugs)

    # _redirects
    job_slugs = [j["slug"] for j in jobs if j["slug"]]
    old_cities = ["cape-town", "johannesburg", "pretoria", "durban", "stellenbosch", "remote-anywhere"]
    old_cats = CATEGORY_SLUGS
    pages["_redirects"] = build_redirects(job_slugs, old_cats, old_cities)

    # robots.txt
    # /go/ is the tracked apply redirect. Crawling it would inflate click counts
    # and hand crawlers a pile of thin redirect pages.
    pages["robots.txt"] = (f"User-agent: *\nAllow: /\nDisallow: /go/\n"
                           f"Sitemap: {SITE['domain']}/sitemap.xml\n")

    # 404
    pages["404.html"] = page("Page Not Found | SA Remote Jobs", "Page not found", "/404.html",
        '<section class="section" style="text-align:center"><div class="container"><h1>404</h1><p>Page not found.</p><a href="/" class="btn btn--primary">Go Home</a></div></section>')

    # Write all pages
    for path, content in pages.items():
        full = os.path.join(OUT_DIR, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w', encoding='utf-8') as f:
            f.write(content)

    # Stats
    html_count = sum(1 for p in pages if p.endswith('.html'))
    job_page_count = sum(1 for p in pages if 'jobs/' in p and p.endswith('.html'))
    company_page_count = sum(1 for p in pages if 'companies/' in p and p.endswith('.html'))
    cat_page_count = sum(1 for p in pages if 'categories/' in p and p.endswith('.html'))
    guide_page_count = sum(1 for p in pages if 'guides/' in p and p.endswith('.html'))

    print(f"Built {len(pages)} files ({html_count} HTML pages)")
    print(f"  Home: 1 | Job pages: {job_page_count} | Companies: {company_page_count} | Categories: {cat_page_count} | Guides: {guide_page_count}")
    print(f"  Sitemap: {len(sitemap_slugs)} URLs | _redirects: written | robots.txt: written")
    print(f"Jobs: {len(jobs)} | Companies: {len(companies)} | Categories: {len([s for s in CATEGORY_SLUGS if cat_dist.get(s,0)])}")

if __name__ == "__main__":
    main()
