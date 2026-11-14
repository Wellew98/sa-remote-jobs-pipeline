"""
SA Remote Jobs Site Builder v7
Restructured: directory-based URLs (/companies/slug/, /jobs/slug/, /categories/slug/).
Companies lead. City pages removed. Categories from DB column. Stale files cleaned.
"""
import sqlite3, os, re, shutil, json, ssl, sys, time, random, threading, html as _html
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from concurrent.futures import ThreadPoolExecutor, as_completed

from contextlib import contextmanager
from urllib.parse import urlparse
import guides_content
# The key this build publishes and the key ping_indexnow.py submits have to be
# the same string or every submission is refused. One constant, imported.
from ping_indexnow import INDEXNOW_KEY

# Windows console is cp1252 (see CLAUDE.md). Our own print literals are
# ASCII-only by convention, but JOB TITLES are data we do not control. On
# 2026-08-29 a coconut emoji (U+1F965) in one Workable title raised
# UnicodeEncodeError out of the link gate's own progress print - AFTER the
# checker had obtained 15 real dead verdicts and BEFORE persist_link_verdicts()
# could write them. Every finding was lost and the same links were re-checked
# from scratch the next run, which is one reason the dead-link backlog never
# drained. Degrade an unprintable character instead of killing the build.
try:
    sys.stdout.reconfigure(errors="replace")
    sys.stderr.reconfigure(errors="replace")
except (AttributeError, ValueError):   # non-reconfigurable stream; not fatal
    pass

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

# What the role type actually involves - short and generic on purpose, no
# claim about any specific employer, so it needs no evidence to publish.
# Exists so a /categories/ card carries the same weight as a /platforms/
# card instead of just a heading and a bare number.
CATEGORY_BLURBS = {
    "ai-data-training": "Labelling data, evaluating model output or otherwise helping train "
                        "and check an AI system, usually for an overseas AI company.",
    "admin-virtual-assistance": "Inbox and calendar management, scheduling, data entry and "
                                "day-to-day support for an overseas manager or team.",
    "customer-support": "Answering customer questions by email, chat or phone for an "
                        "overseas company, often on shift rotations.",
    "sales-business-development": "Outreach, lead generation and closing deals for an "
                                  "overseas company&rsquo;s sales pipeline.",
    "marketing-content": "Writing, social media, SEO and campaign work for an overseas "
                         "marketing team.",
    "finance-accounting": "Bookkeeping, accounts payable/receivable and financial "
                          "reporting for an overseas business.",
    "software-it": "Development, QA and technical support roles for an overseas "
                   "engineering team.",
    "design-creative": "Graphic design, video editing and other creative production for "
                       "an overseas brand or team.",
}

# Platform categories live at the top level - /agencies/, not
# /platforms/agencies/. The old /platforms/ hub rendered a single card whose
# children linked out to /companies/*, so it was a click that cost a page and
# owned nothing. main() repoints this at the hub as soon as a second category
# has members; the category URLs never move again when that happens.
#
# Because these sit in the same namespace as everything else, a platform
# category is named for what you JOIN, never for what you do - "support
# platforms", not "customer support", which is already a job category at
# /categories/customer-support/.
PLATFORM_BROWSE = ("/agencies/", "Agencies")

# Which company kinds belong to a platform category before the row has been
# through the content floor.
#
# This exists because `platform_category` is not just a label - it is the
# switch at build_company_page() that hands a company the full platform
# template. Setting it speculatively on the ten agencies that have no
# sa_quote, pay_note or signup_url would give them a page whose eligibility
# section reads "Evidence pending verification" and whose sidebar has no
# sign-up button. Being listed in the directory and having earned the platform
# template are two different questions, so they are answered separately.
PLATFORM_CATEGORY_KINDS = {"agencies": {"agency"}}

# What a company IS, in one word, wherever the site labels one. 'board' was
# added 2026-08-22 for HireSava: it republishes other companies' listings
# rather than placing anyone, so calling it an Agency claimed it finds you work.
# A kind outside PLATFORM_CATEGORY_KINDS keeps its own company page but stops
# appearing in a browse category it does not belong to.
KIND_LABELS = {"agency": "Agency", "platform": "Platform",
               "employer": "Employer", "board": "Job board"}


def in_platform_category(c, cat_slug):
    """True if a company belongs in a platform category's listing."""
    if (col(c, "platform_category") or "") == cat_slug:
        return True
    return (c["kind"] or "") in PLATFORM_CATEGORY_KINDS.get(cat_slug, ())


def company_back_link(comp):
    """Where a company page goes back to: its own platform category when it
    has one, the full directory otherwise. An employer is not an agency, so
    "back to Agencies" would be wrong on Welo Data or TELUS."""
    for cat_slug, (heading, _blurb) in PLATFORM_CATEGORIES.items():
        if in_platform_category(comp, cat_slug):
            short = heading.split(" &")[0]
            return f'<a href="/{cat_slug}/" class="plat-back">&larr; {esc(short)}</a>'
    return '<a href="/companies/" class="plat-back">&larr; All companies</a>'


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


# Google Analytics 4 (added 2026-09-20). Runs alongside Cloudflare Web
# Analytics, not instead of it: CF is cookieless pageviews, GA4 adds sources,
# engagement, Search Console linking and custom events - chiefly apply_click on
# /go/, which CF cannot record (it has no event API). The measurement ID is
# public by design (it ships in every page), so it lives here rather than in
# .env: CI builds the site and has no .env. GA4_MEASUREMENT_ID="" in the
# environment switches it off. GA4 sets cookies, so /privacy/ discloses it -
# change one and you must change the other.
GA4_MEASUREMENT_ID = os.environ.get("GA4_MEASUREMENT_ID", "G-3SBLEGRF9W").strip()


def ga4_tag(send_page_view=True):
    """gtag.js snippet for <head>. /go/ passes send_page_view=False so an apply
    click is counted once, as apply_click, not also as a pageview of a
    redirect page nobody reads."""
    if not GA4_MEASUREMENT_ID:
        return ""
    cfg = "" if send_page_view else ", {send_page_view: false}"
    mid = json.dumps(GA4_MEASUREMENT_ID)
    return (f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA4_MEASUREMENT_ID}"></script>'
            "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
            f"gtag('js',new Date());gtag('config',{mid}{cfg});</script>")


# ── helpers ──
def esc(s):
    if s is None: return ''
    return str(s).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')

def trunc_meta(text, limit=150):
    """Truncate to `limit` chars on a word boundary, never mid-word.

    The four plain [:150] slices this replaces shipped meta descriptions
    reading "...into full-time remote roles at US compan" and "...on their
    own jobs page; cl" - live on Cherry Assistant's and Somewhere's own pages,
    found 2026-09-01 while checking why they aren't ranking. No ellipsis
    either, so a cut sentence looked like the whole one. Mirrors fmt_loc()'s
    word-boundary cut."""
    text = re.sub(r'\s+', ' ', (text or '')).strip()
    if len(text) <= limit:
        return text
    head = text[:limit]
    cut = head.rfind(' ')
    return (head[:cut] if cut > limit // 2 else head).rstrip(' ,.;:') + '…'

LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 140 32" width="140" height="32">
  <defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#533afd"/><stop offset="50%" stop-color="#7c3aed"/><stop offset="100%" stop-color="#a855f7"/></linearGradient></defs>
  <rect x="0" y="2" width="26" height="26" rx="6" fill="url(#lg)"/>
  <text x="13" y="21" text-anchor="middle" font-family="Source Sans 3, sans-serif" font-weight="600" font-size="15" fill="#fff">SA</text>
  <text x="33" y="22" font-family="Source Sans 3, sans-serif" font-weight="300" font-size="17" fill="#061b31" letter-spacing="-0.5">Remote<tspan font-weight="600">Jobs</tspan></text>
</svg>"""

# ── navigation and layout ──
def nav(current_slug=""):
    links = [
        ("/", "Home"), PLATFORM_BROWSE, ("/companies/", "Companies"),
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
    # 5.5: the policy pages gained footer links on 2026-08-26. They had ZERO
    # in-links before, which is why /contact/ had been dropped from the
    # sitemap - a footer link changes that premise (flagged for the report,
    # sitemap re-add is Wellington's call). Visible policy + contact links are
    # also the cheapest E-E-A-T signal there is, and "is this site legitimate
    # or another remote-work scam" is this audience's actual question.
    return f"""<footer class="footer"><div class="container"><div class="footer__grid">
<div><h4>SA Remote Jobs</h4><p>Connecting South Africans with remote work that pays in foreign currency. Apply links are re-checked and dead ones retired.</p></div>
<div><h4>Browse</h4><ul><li><a href="{PLATFORM_BROWSE[0]}">{PLATFORM_BROWSE[1]}</a></li><li><a href="/companies/">Companies</a></li><li><a href="/categories/">Categories</a></li><li><a href="/guides/">Guides</a></li><li><a href="/about/">About</a></li><li><a href="/faq/">FAQ</a></li><li><a href="/outsourcing-to-south-africa/">Outsourcing to South Africa</a></li></ul></div>
<div><h4>Legal</h4><ul><li><a href="/privacy/">Privacy Policy</a></li><li><a href="/terms/">Terms &amp; Conditions</a></li><li><a href="/disclaimer/">Disclaimer</a></li><li><a href="/contact/">Contact</a></li></ul></div>
<div><h4>Contact</h4><p><a href="mailto:hello@saremotejobs.co.za">hello@saremotejobs.co.za</a></p></div>
</div><div class="footer__bottom">&copy; {SITE['year']} SA Remote Jobs.</div></div></footer>"""

BUILD_TS = datetime.now().strftime("%Y%m%d%H%M")

# Social share cards. Until 2026-08-25 no page on the site carried a single
# og: tag, so every link pasted into WhatsApp - which is how this audience
# actually shares things - rendered as a bare grey URL.
#
# One card is used site-wide. Company logos are NOT used as og:image: most are
# scraped favicons 32-64px wide, well under the ~300px minimum for a large
# summary card, and they render as a blurred smear or get dropped entirely.
# Per-page generated cards are a separate job.
OG_IMAGE = "/assets/og-default.jpg"
OG_IMAGE_W, OG_IMAGE_H = 1200, 630
# Describes the one card actually in use (dark purple, SA RemoteJobs mark,
# "Remote work that pays in foreign currency", saremotejobs.co.za) - not a
# generic label, since a screen reader or a WhatsApp preview surfaces this
# text and it has to match what is actually on the image.
OG_IMAGE_ALT = ("SA Remote Jobs logo on a purple background, reading "
                "‘Remote work that pays in foreign currency’")


def page(title, desc, canonical_path, body, extra="", og_image=None,
         og_type="website", robots=None):
    """Render a full page.

    NOTE: title and desc are escaped HERE. Pass raw strings - an already-esc()'d
    string double-escapes and renders as "Finance &amp;amp; Controller".
    """
    t, d = esc(title), esc(desc)
    url = esc(SITE["domain"] + canonical_path)
    img = og_image or OG_IMAGE
    img = esc(img if img.startswith("http") else SITE["domain"] + img)
    dims = ("" if og_image else
            '<meta property="og:image:width" content="%d">'
            '<meta property="og:image:height" content="%d">' % (OG_IMAGE_W, OG_IMAGE_H))
    # Only the shared default card has known, fixed alt text. A future
    # per-page og_image would need its own alt passed alongside it rather
    # than inheriting this one.
    img_alt = esc(OG_IMAGE_ALT) if not og_image else ""
    alt_tags = ('<meta property="og:image:alt" content="%s">'
                '<meta name="twitter:image:alt" content="%s">' % (img_alt, img_alt)
                if img_alt else "")
    social = (
        '<meta property="og:type" content="%s"><meta property="og:site_name" content="%s">'
        '<meta property="og:title" content="%s"><meta property="og:description" content="%s">'
        '<meta property="og:url" content="%s"><meta property="og:image" content="%s">%s%s'
        '<meta property="og:locale" content="en_ZA">'
        '<meta name="twitter:card" content="summary_large_image">'
        '<meta name="twitter:title" content="%s"><meta name="twitter:description" content="%s">'
        '<meta name="twitter:image" content="%s">'
        % (esc(og_type), esc(SITE["name"]), t, d, url, img, dims, alt_tags, t, d, img)
    )
    robots_tag = '<meta name="robots" content="%s">' % esc(robots) if robots else ""
    icons = ('<link rel="icon" href="/favicon.ico" sizes="32x32">'
             '<link rel="icon" href="/icon.svg" type="image/svg+xml">'
             '<link rel="apple-touch-icon" href="/apple-touch-icon.png">'
             '<link rel="manifest" href="/site.webmanifest">')
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{t}</title><meta name="description" content="{d}">
<link rel="canonical" href="{url}"><meta name="theme-color" content="{SITE['brand']}">{robots_tag}
{social}{icons}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@700;800;900&family=Source+Sans+3:wght@300;400;500;600&family=IBM+Plex+Mono:wght@500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css?v={BUILD_TS}">{extra}{ga4_tag()}</head><body>{nav(canonical_path)}{body}{footer()}<script src="/assets/main.js?v={BUILD_TS}"></script>{analytics_tag()}</body></html>"""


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


OLD_POSTING_DAYS = 180


def posting_age_days(posted):
    """Days since the employer posted it, or None if undated/unparseable."""
    if not posted:
        return None
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(posted).strip())
    if not m:
        return None
    try:
        d = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)),
                     tzinfo=timezone.utc)
    except ValueError:
        return None
    return (datetime.now(timezone.utc) - d).days


def age_label(posted):
    """'over 6 months old' for a stale posting, '' for a current one.

    178 published rows were posted more than 180 days ago - 151 of them
    Somewhere's, the oldest 2024-08-06. Their sources still list them, so
    expire_jobs.py correctly leaves them published: they age on last_seen_at,
    which is what "is this still on the board" actually means. But a bare
    '2024-09-27' in a ledger column does not read as a warning to anyone
    skimming, so say it in words. Wellington's call 2026-08-24: warn, do not
    unpublish and do not silently demote.
    """
    days = posting_age_days(posted)
    if days is None or days < OLD_POSTING_DAYS:
        return ""
    if days >= 730:
        return "over 2 years old"
    if days >= 365:
        return "over a year old"
    return "over 6 months old"


def age_flag_html(posted, short=False):
    """The age warning as markup, or '' when the posting is current."""
    label = age_label(posted)
    if not label:
        return ""
    short_label = label.replace("over ", "").replace("a year", "1 yr")                        .replace("2 years", "2 yr").replace("6 months", "6 mo")                        .replace(" old", "")
    text = short_label if short else label
    return (f'<span class="age-flag" title="Posted {esc(fmt_date(posted))} '
            f'&mdash; {esc(label)}">{esc(text)}</span>')


def fmt_loc(evidence, limit=0):
    """Clean raw sa_evidence for display. Evidence strings leak structured
    text like 'LOCATION: , South Africa (Remote)' or 'LOCATION: None, ...'.
    Returns a tidy location label.

    `limit` clamps the result for use in a single-line slot. 17 published
    rows carry evidence over 120 characters and one runs to 1,999 - a board
    that lists every eligible country semicolon-separated. Printed raw into
    the job page's meta line, that one row was a 1,999-character location."""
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
    s = s or "Remote"
    if limit and len(s) > limit:
        # Prefer cutting on a separator so the label ends on a whole place name
        head = s[:limit]
        cut = max(head.rfind(";"), head.rfind(","))
        s = (head[:cut] if cut > limit // 2 else head.rsplit(" ", 1)[0]).strip(" ,;") + "…"
    return s

# Requisition IDs that source boards append to (or prepend to) a job title.
# 252 of 788 published titles carry one, so this shows on the job page H1, in
# every ledger row and in the <title> and JSON-LD. Display layer only - the
# raw title stays in the database.
#
# Deliberately narrow. Digit runs of 5, 10 and 11 are what the sources
# actually emit (251, 1 and 158 rows); runs of 1 and 4 are left alone because
# "Analyst - 2024" and "Support Tier - 2" are real titles, not IDs. Letter
# prefixes are left alone too: "SU - " appears 88 times and looks like noise,
# but "BDR - " and "CFO - " sit in the same column and are real.
TITLE_TRAIL_ID_RE = re.compile(r"\s*[-—–]\s*\d{5,}\s*$")
TITLE_LEAD_ID_RE = re.compile(r"^\s*\d{6,}\s*[-—–]\s*")


def clean_title(title):
    """Strip source-board requisition IDs from a job title for display."""
    t = (title or "").strip()
    t = TITLE_TRAIL_ID_RE.sub("", t)
    t = TITLE_LEAD_ID_RE.sub("", t)
    t = t.strip(" -—–")
    # Never return an empty title: a posting whose whole title was an ID
    # keeps the original rather than rendering a blank heading.
    return t or (title or "").strip()


def seniority_badge_html(seniority):
    if not seniority:
        return ""
    css = " seniority-badge--entry" if seniority == "Entry" else ""
    return f'<span class="seniority-badge{css}">{esc(seniority)}</span>'

def job_card(j, company_link=False):
    title = esc(clean_title(j["title"])[:80])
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
    desc = trunc_meta(desc, 150)
    desc = esc(desc)
    posted = fmt_date(j["posted_at"])

    logo = logo_img_html(j["company_slug"], j["company_name"], 44)

    return f"""<a href="/jobs/{slug}/" class="job-card">
<div class="job-card__top"><div class="job-card__logo">{logo}</div><div class="job-card__head"><div class="job-card__title">{title}</div><div class="job-card__company">{company}</div></div></div>
<div class="job-card__meta"><span>{loc}</span><span>{emp_type}</span>{seniority_badge_html(seniority)}</div>
<div class="job-card__desc">{desc}</div>
<div class="job-card__footer"><span class="job-card__source">{posted}{age_flag_html(j["posted_at"], short=True)}</span><span class="job-card__view">View &rarr;</span></div>
</a>"""

# -- schema.org JSON-LD helpers --
# Google rejects a JobPosting outright when datePosted is not a valid ISO 8601
# date. 193 published rows carry posted_at = NULL (assist_world and
# workable_search never expose a posting date) and shipped "datePosted": ""
# until 2026-08-25. first_seen_at is the honest fallback - the day this site
# first observed the posting.
def iso_date(value):
    """Strict YYYY-MM-DD, or None. fmt_date() passes legacy strings through for
    display; JSON-LD cannot afford that, so this one never guesses."""
    if not value:
        return None
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(value).strip())
    return m.group(0) if m else None


MONTHS = ("January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December")


def long_date(value):
    """'2026-08-24' -> '24 August 2026', or "" when there is no real date.

    Reads through iso_date(), so a legacy or malformed string renders nothing
    rather than a guess - this date is published as a verification claim
    ("Checked against these sources on ..."), and a wrong one is worse than
    an absent one.
    """
    d = iso_date(value)
    if not d:
        return ""
    y, m, day = d.split("-")
    return "%d %s %s" % (int(day), MONTHS[int(m) - 1], y)


# schema.org employmentType is a closed vocabulary; the DB holds free text from
# a dozen different boards. Anything unmapped omits the field rather than
# inventing a value.
EMPLOYMENT_TYPE_MAP = {
    "full-time": "FULL_TIME", "full time": "FULL_TIME", "fulltime": "FULL_TIME",
    "full-time - remote": "FULL_TIME", "permanent": "FULL_TIME",
    "part-time": "PART_TIME", "part time": "PART_TIME",
    "contract": "CONTRACTOR", "contractor": "CONTRACTOR",
    "freelance": "CONTRACTOR", "freelance / independent contractor": "CONTRACTOR",
    "temporary": "TEMPORARY", "internship": "INTERN", "intern": "INTERN",
}

# Ditto baseSalary.unitText. This used to default to "HOUR" whenever the period
# was unknown, which can render a monthly figure as an hourly rate.
SALARY_PERIOD_MAP = {
    "hr": "HOUR", "hour": "HOUR", "hourly": "HOUR",
    "wk": "WEEK", "week": "WEEK", "weekly": "WEEK",
    "mo": "MONTH", "month": "MONTH", "monthly": "MONTH",
    "yr": "YEAR", "year": "YEAR", "yearly": "YEAR", "annual": "YEAR",
    "day": "DAY", "daily": "DAY",
}

# Listings stop rendering MAX_AGE_DAYS after last_seen_at (expire_jobs.py).
# Imported, not copied, so the two can never drift apart.
try:
    from expire_jobs import MAX_AGE_DAYS as JOB_MAX_AGE_DAYS
except Exception:
    JOB_MAX_AGE_DAYS = 21


# (source, last_seen, slug) for published jobs whose 21-day window already
# closed - reported at the end of a build, like IMPLAUSIBLE_PAY.
STALE_VALIDTHROUGH = []

_SA_COUNTRY_IDS = None


def sa_country_job_ids():
    """Job ids whose job_countries rows name South Africa explicitly.

    Cached; read once per build. normalise_jobs.py is the only writer and its
    prompt forbids inferring a country that the posting does not list."""
    global _SA_COUNTRY_IDS
    if _SA_COUNTRY_IDS is None:
        try:
            with sqlite3.connect(DB) as c:
                _SA_COUNTRY_IDS = {r[0] for r in c.execute(
                    "SELECT job_id FROM job_countries WHERE country = 'South Africa'")}
        except sqlite3.Error:
            _SA_COUNTRY_IDS = set()
    return _SA_COUNTRY_IDS


def ld_script(payload):
    """Serialise a JSON-LD block. Escapes '<' so a stray '</script>' inside a
    scraped description cannot terminate the tag early."""
    body = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    return ("\n<script type=\"application/ld+json\">\n%s\n</script>") % body


def breadcrumb_ld(items):
    """BreadcrumbList JSON-LD from (name, path) pairs. Phase 4.3.

    Mirrors the page's own visible navigation - never a trail the page does
    not also offer a human. Values pass through json.dumps inside
    ld_script(); nothing here is esc()'d (ground rule 4)."""
    return ld_script({
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name,
             "item": SITE["domain"] + path}
            for i, (name, path) in enumerate(items)
        ],
    })


def itemlist_ld(name, items):
    """ItemList JSON-LD from (name, path) pairs - Phase 4.4. Cheap markup for
    list-shaped pages; the items are the very cards the page renders."""
    return ld_script({
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": name,
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1,
             "url": SITE["domain"] + path}
            for i, (_name, path) in enumerate(items)
        ],
    })


def faq_block(faqs, heading=None, level=2):
    """(visible_html, faqpage_jsonld) from ONE list of (question, answer).

    One list feeds both renderings. Questions and answers are plain text:
    esc()'d into the page and passed verbatim into the JSON-LD, so the rich
    result and the visible page can never disagree. A second hand-written
    copy for the schema is the shape that lets prose drift away from the data
    it claims to describe.

    ("", "") for an empty list - a post with no FAQ emits no empty heading and
    no FAQPage claiming zero questions."""
    faqs = list(faqs or [])
    if not faqs:
        return "", ""
    hq = "h%d" % level
    hh = "h%d" % (level - 1)
    parts = []
    if heading:
        # Its own class, not just a tag level: the heading has to outrank
        # the questions visually whether it sits above h2s (/faq/) or h3s
        # (a guide), and tag-level sizing alone rendered it smaller than
        # the questions underneath it.
        parts.append('<%s class="faq-block__title">%s</%s>'
                     % (hh, esc(heading), hh))
    for q, a in faqs:
        parts.append("<%s>%s</%s>" % (hq, esc(q), hq))
        parts.append("<p>%s</p>" % esc(a))
    html = '<div class="faq-block">' + "".join(parts) + '</div>'
    ld = ld_script({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faqs
        ],
    })
    return html, ld



# Tier-C long tail (CLAUDE.md item 10 / seo audit 08-30). A company page with
# no researched write-up AND one or two roles is a near-empty grid: the audit
# scored these ~20/100 for citation readiness against ~85 for a floored page.
# They are not deleted - some carry a real job, and a few may be landed on
# directly - they are asked not to compete for crawl attention.
#
# platform_category IS the floor: it is only ever set when every floor field is
# present, and it is also the switch that sends a company to build_platform_page
# instead. So a floored page can never be thin here, by construction.
#
# NO HYSTERESIS, deliberately. Measured across the bot's own 09-08 and 09-13
# snapshots: 5 of 555 companies crossed this line in five days, and every
# crossing was real inventory turnover (tydeco 5->2, huble 2->4), not jitter to
# smooth away. A page that is down to two roles IS thin that day. If the churn
# ever does become a problem, the cheap fix needs no new column: widen the count
# to include jobs retired in the last ~30 days, which decays on its own.
THIN_PAGE_MIN_JOBS = 3
THIN_COMPANY_PAGES = []  # filled at build time, reported in the run log


def thin_company_page(comp, jobs):
    """Should this company page be noindex,follow?

    THE ONLY PLACE THIS RULE LIVES. Two callers need the same answer -
    build_company_page() emits the robots tag, and the sitemap loop drops the
    URL - and a noindex page left in the sitemap is a "Submitted URL marked
    noindex" error in Search Console, which is a worse signal on a young domain
    than the thin page was. That is the same reasoning the absorbed-category
    branch of the sitemap already states: listing a URL you have told Google to
    ignore is a crawl error.

    `jobs` is the RENDERED list (published + remote), not companies.job_count,
    which counts every published row including non-remote ones. They agree on
    today's data; they are not the same query."""
    if col(comp, "platform_category"):
        return False
    return len(jobs) < THIN_PAGE_MIN_JOBS


def company_crumbs(comp):
    """Breadcrumb (name, path) pairs for ANY company page - floored or not.

    Shared because there are two company page builders, not one:
    build_platform_page() renders a floored company and build_company_page()
    renders everything else. Phase 4.3 was written into the first and missed
    the second, so 56 of 73 company pages shipped with no BreadcrumbList at
    all. Same split, same bug shape, as the five card render paths already in
    CLAUDE.md's hard-won list. Keep this the ONLY place the trail is built.

    The trail mirrors company_back_link(), which is the link the page already
    shows a human - never a path the reader is not also offered."""
    m = re.search(r'href="([^"]+)"', company_back_link(comp))
    items = [("Home", "/")]
    if m:
        items.append(("All platforms" if "/companies/" not in m.group(1)
                      else "All companies", m.group(1)))
    items.append((comp["name"] or "", "/companies/%s/" % comp["slug"]))
    return items


def category_chip_links(jobs, minimum=2):
    """Chip links to the job categories a company's roles actually sit in, or
    "" when fewer than `minimum` categories are represented. Phase 5.3.

    Excludes ABSORBED_JOB_CATS. An absorbed category still has a CATEGORY_LABELS
    entry but no page - /categories/ai-data-training/ 301s to /ai-training/ -
    so linking it sends a reader through a redirect. The original filter tested
    only `in CATEGORY_LABELS` while its comment claimed absorbed ones were
    excluded; it never fired because no company both carried ai-data-training
    roles and spanned two categories, but it was one scrape away from doing so.
    Same rule as category_slice_link(): never link what is not built."""
    counts = {}
    for x in jobs:
        cslug = x["category"]
        if cslug and cslug in CATEGORY_LABELS and cslug not in ABSORBED_JOB_CATS:
            counts[cslug] = counts.get(cslug, 0) + 1
    if len(counts) < minimum:
        return ""
    return "".join(
        '<a href="/categories/%s/" class="chip">%s <i>%d</i></a>'
        % (cs, esc(CATEGORY_LABELS[cs]), n)
        for cs, n in sorted(counts.items(), key=lambda kv: -kv[1]))


def whatsapp_share_link(text, url):
    """wa.me share URL. Phase 7.1 - this audience shares via WhatsApp, so give
    the page a button that opens a prefilled message. Text stays plain (wa.me
    encodes nothing itself); quote() makes it a safe query value."""
    from urllib.parse import quote
    return "https://wa.me/?text=" + quote(f"{text} {url}")


THIN_JOB_LD = []  # (slug, title) - job_ld_json() emitted nothing because the
# scraped description was under 300 chars. Reported at the end of a build,
# like IMPLAUSIBLE_PAY - the gate itself is correct (Google can reject a
# JobPosting outright for a too-short description) but was a silent no-op
# until 2026-08-25, so a source scraping thin descriptions quietly lost its
# whole Google Jobs footprint with nothing in the build log to show it.


def job_ld_json(j):
    """JobPosting markup for Google Jobs.

    Every value comes from a DB column - nothing here is inferred. Fields are
    OMITTED, never guessed, when the data is missing: a posting carrying a
    wrong employmentType or an invented locality is worse than one without the
    field at all.
    """
    desc = j["description"] or ""
    if len(desc) < 300:
        THIN_JOB_LD.append((j["slug"] or "", (j["title"] or "")[:60]))
        return ""

    # datePosted is required by Google. Fall back to the day we first saw the
    # posting; with neither date, emit no markup rather than a broken block.
    posted = iso_date(j["posted_at"]) or iso_date(j["first_seen_at"])
    if not posted:
        return ""

    # Not esc()'d: this is JSON inside a script tag, not HTML. Escaping here
    # put literal "&amp;" into the structured data.
    ld = {
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": clean_title(j["title"]),
        "description": desc[:5000],
        "datePosted": posted,
        "hiringOrganization": {"@type": "Organization", "name": j["company_name"]},
        # The job query only ever selects workplace_type = 'remote'.
        "jobLocationType": "TELECOMMUTE",
        # Applications happen on the employer's own site, never here.
        "directApply": False,
    }

    # applicantLocationRequirements decides whether Google shows the posting to
    # a searcher in South Africa - so it is tempting to hardcode. It is NOT
    # hardcoded, because 22 published rows are sa_eligibility='global' and carry
    # no South Africa row at all: asserting the country on those would be
    # synthesising a claim the data does not make, which is the Rule 1 line.
    #
    # job_countries is written by normalise_jobs.py under its "may ONLY contain
    # countries explicitly listed in the posting, never infer" prompt rule, so
    # a row there is sourced by construction. Where it is absent the key is
    # omitted, which Google reads as "no geographic restriction" - correct for a
    # globally-open role.
    #
    # Only South Africa is emitted, never the full list: job_countries holds 198
    # distinct free-text values on published rows including "LATAM" (37) and
    # "Latin America" (45), which are not countries. Normalising that vocabulary
    # is a separate job; understating the list costs nothing here, while shipping
    # a bad country name is a false claim.
    if j["id"] in sa_country_job_ids():
        ld["applicantLocationRequirements"] = {"@type": "Country",
                                               "name": "South Africa"}
    # No jobLocation. It used to be fmt_loc(sa_evidence) in addressLocality -
    # free-text evidence, sometimes the literal word "Remote", once 1,999
    # characters of semicolon-separated countries. TELECOMMUTE plus
    # applicantLocationRequirements is the correct shape for a remote role.

    # validThrough: the date this listing actually stops rendering here, since
    # expire_jobs.py unpublishes anything not re-observed in MAX_AGE_DAYS. It
    # is a fact about this site, not a claim about the employer's deadline.
    # A degraded scraper pushes this into the past and Google drops the posting
    # - which is the honest outcome when nothing can confirm the job is open.
    last_seen = iso_date(j["last_seen_at"])
    if last_seen:
        expires = datetime.strptime(last_seen, "%Y-%m-%d") + timedelta(days=JOB_MAX_AGE_DAYS)
        if expires.date() > datetime.now().date():
            ld["validThrough"] = expires.strftime("%Y-%m-%dT23:59:59+02:00")  # SAST
        else:
            # A published job whose expiry has already passed means expire_jobs
            # deliberately SKIPPED it: degraded_sources() refuses to age out a
            # source whose scraper is broken, because a broken scraper and a
            # closed job are different things. expire_jobs runs before
            # build_site, so this is the only way to reach here.
            #
            # We genuinely do not know when such a listing expires. A past date
            # tells Google it is dead while the site still shows it; a future
            # one claims a freshness nothing confirmed. Omit, and let Google
            # fall back to its own age-out - the same position as before this
            # field existed. Recorded, not silent: a scraper broken for three
            # weeks is exactly the failure this codebase keeps rediscovering.
            STALE_VALIDTHROUGH.append((j["source"] or "(none)", last_seen, j["slug"]))

    if j["source"] and j["source_uid"]:
        ld["identifier"] = {"@type": "PropertyValue",
                            "name": j["source"], "value": str(j["source_uid"])}

    emp = EMPLOYMENT_TYPE_MAP.get((j["employment_type"] or "").strip().lower())
    if emp:
        ld["employmentType"] = emp

    domain = (j["company_domain"] or "").strip()
    if domain:
        ld["hiringOrganization"]["sameAs"] = (
            domain if domain.startswith("http") else "https://%s" % domain)
    logo = LOGO_MAP.get(j["company_slug"])
    if logo:
        ld["hiringOrganization"]["logo"] = "%s/assets/logos/%s" % (
            SITE["domain"], logo["file"])

    # baseSalary goes through the SAME gate as the visible pay string. It did
    # not until 2026-08-25, and the divergence was live: a job rendering
    # "$15-$27+ Per Completed Task" (fmt_pay correctly printed nothing, because
    # pay_is_plausible rejects $15/month) still told Google minValue 15,
    # maxValue 27, unitText MONTH. A figure the page refuses to print must not
    # reach the structured data either - and no currency is ever assumed.
    period = SALARY_PERIOD_MAP.get((j["salary_period"] or "").strip().lower())
    if (j["salary_min"] and j["salary_currency"] and period
            and pay_is_plausible(j["salary_min"], j["salary_currency"],
                                 j["salary_period"])):
        ld["baseSalary"] = {
            "@type": "MonetaryAmount",
            "currency": j["salary_currency"],
            "value": {"@type": "QuantitativeValue",
                      "minValue": j["salary_min"],
                      "maxValue": j["salary_max"] or j["salary_min"],
                      "unitText": period},
        }

    return ld_script(ld)


# ── APPLY-CLICK TRACKING ──
# Cloudflare Web Analytics counts pageviews and has no custom-event API, so an
# outbound apply click is invisible to it. Routing apply buttons through
# /go/{slug}/ turns each click into a pageview we can read per job and per
# company — which is the only way to answer whether anyone actually clicks
# through to Micro1 or Mercor, and therefore whether referral revenue is
# possible at all. These pages are noindex and Disallow'd in robots.txt, and
# they are never added to the sitemap.
GO_DELAY_MS = 600  # long enough for the deferred beacon to fire before we leave
GO_MAX_MS = 1500   # hard cap on the wait for GA4's apply_click to be sent


def build_go_page(j):
    """Interstitial that records the click, then hands off to the employer."""
    target = j["apply_url"] or "/"
    title = esc(clean_title(j["title"]))
    company = esc(j["company_name"])
    href = esc(target)
    js_target = json.dumps(target)
    # json.dumps does not escape "</", so a title containing "</script>" would
    # close the tag early. Escape "<" for every value placed inside <script>.
    js_target = js_target.replace("<", "\\u003c")
    js_slug = json.dumps(j["slug"] or "").replace("<", "\\u003c")
    js_company = json.dumps(j["company_name"] or "").replace("<", "\\u003c")
    js_title = json.dumps(clean_title(j["title"]) or "").replace("<", "\\u003c")
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<meta name="robots" content="noindex,nofollow">
<title>Opening {company} &mdash; SA Remote Jobs</title>
{ga4_tag(send_page_view=False)}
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
<script>(function(){{
var t0=Date.now(),gone=false;
function go(){{if(gone)return;gone=true;location.replace({js_target});}}
// Leave once GA4 confirms the hit, but never before GO_DELAY_MS (the CF beacon
// needs it) and never later than GO_MAX_MS (a blocked or slow gtag.js must not
// strand the visitor here).
function sent(){{setTimeout(go,Math.max(0,{GO_DELAY_MS}-(Date.now()-t0)));}}
if(typeof gtag==="function"){{gtag("event","apply_click",{{
job_slug:{js_slug},company_name:{js_company},job_title:{js_title},
link_url:{js_target},transport_type:"beacon",event_callback:sent,event_timeout:{GO_MAX_MS}}});}}
else{{sent();}}
setTimeout(go,{GO_MAX_MS});
}})();</script>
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

# Budget exhausted before we got to this link. Like UNREACHABLE it is NOT a
# verdict: the job stays published and nothing is written, it simply goes to the
# front of tomorrow's queue (select_links_to_check orders never-verified first).
SKIPPED = -2

# Wall-clock ceiling for the whole link sweep. Workable is paced at one request
# at a time and answers 429 to anything it dislikes, and THROTTLE_RETRIES then
# waits up to ~20s per attempt - so a host that has decided to punish this IP
# can cost ~80s for a single link. Measured 2026-08-29: a 42-link sweep was
# still running after 15 minutes for exactly that reason. Without a ceiling the
# gate can eat an entire nightly run (timeout-minutes: 120), and a cancelled run
# saves no cache and loses all its work - the 08-22->08-24 deadlock. Checking
# fewer links than planned is fine; not finishing the run is not.
# Raised 480 -> 900 on 2026-09-01 alongside the HOST_LIMITS widening below: a
# slower Workable pace needs more room to finish the same 40-link cap inside
# one run, and the 08-31 run only used 378 of its 480s, so the ceiling was
# never what limited that run - this raise is headroom for the new pace, not a
# fix by itself. The 120-minute job has ~74 minutes of slack to give.
LINK_CHECK_BUDGET_SECONDS = 900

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
    # Widened 1.5 -> 3.0 on 2026-08-29. 1.6s spacing was measured drawing a
    # solid block of 429s. Spacing alone does not fix it (12s still throttled
    # once tripped) - HOST_CHECK_CAP below is the real control - but a slower
    # pace makes tripping the limit less likely in the first place.
    #
    # Widened again 3.0 -> 5.0 on 2026-09-01. The 08-31 run maxed the 40-link
    # cap at 3.0s and still got 14 of 41 back UNREACHABLE (kept, not a real
    # verdict) - CLAUDE.md's open item read that as "raise the budget so more
    # links get checked", but the run finished in 378 of its 480s: it was never
    # short on time, 3.0s just was not slow enough to keep this cap under
    # Workable's limit. HOST_CHECK_CAP is NOT the lever here either - raising
    # the count of requests to a host already throttling a third of them just
    # buys more 429s, not more verdicts. Unproven: there is no fresh measurement
    # yet that 5.0s clears the block. Read the next run's "Alive/Dead/
    # Unreachable" line before touching this again - if unreachable is still a
    # similar fraction of the jobs.workable.com/apply.workable.com attempts,
    # the limit is not rate-based and this change did nothing.
    "jobs.workable.com":  (1, 5.0),
    "apply.workable.com": (1, 5.0),
}
HOST_DEFAULT = (6, 0.0)


# The pacer itself now lives in pacing.py so llm_provider.py can reuse it for
# Cerebras's 5-requests-a-minute free tier instead of growing a second copy.
# The host limits above stay here - they are the link checker's policy, not the
# mechanism.
from pacing import HostPacer


# How long a clean verdict is trusted before the link is re-checked.
LINK_RECHECK_DAYS = 5

# Hard ceiling on how many links we ask ONE host for in a single run.
# Measured 2026-08-29: probing 51 unverified apply URLs at 1.6s spacing drew a
# solid block of 429s from Workable after roughly 29 answers, and re-probing the
# throttled ones at 12s spacing WITH retries still returned 429 - the penalty
# outlives the burst that caused it by a long way. So the lever that works here
# is VOLUME, not spacing: ask for few enough that the limit is never tripped,
# and the answers mean something. Hosts not listed are uncapped.
HOST_CHECK_CAP = {
    "jobs.workable.com": 40,
    "apply.workable.com": 40,
}


def select_links_to_check(jobs):
    """Split jobs into (to_check, trusted) for this run's link gate.

    WHY THIS EXISTS. The gate used to check every published link every night.
    With ~890 jobs, most of them already known healthy, the scarce Workable
    budget was spent re-confirming links that were fine - tripping the rate
    limit early, after which every remaining check came back 429. A 429 is not a
    verdict: check_links() keeps the job published and persist_link_verdicts()
    writes nothing. So a job Workable always throttles NEVER got a verdict,
    never accumulated a dead streak, and therefore never retired, however long
    it had been gone. Measured on the 2026-08-29 data: 51 published jobs had
    never once been verified, and five of them were confirmed dead by hand
    (Chemin, Cloudlinux x2, ReWorks, TydeCo).

    Spending the budget backlog-first is what breaks that loop. Priority:
      0. anything with a dead streak already running - it is one confirmed
         verdict away from retiring, so it must never be skipped;
      1. never verified at all - the backlog that caused this bug;
      2. verified longest ago, oldest first;
      3. verified cleanly within LINK_RECHECK_DAYS - skipped this run.

    A skipped job keeps rendering on its last known verdict, which is always an
    ALIVE one: anything whose last verdict was dead has a non-zero streak and so
    lands in priority 0 and is always re-checked. No job renders on a stale dead
    verdict.
    """
    now = datetime.now(timezone.utc)

    def checked_age_days(row):
        stamp = row["link_checked_at"]
        if not stamp:
            return None
        try:
            when = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(
                tzinfo=timezone.utc)
        except (ValueError, TypeError):
            return None
        return (now - when).total_seconds() / 86400.0

    ranked = []
    for j in jobs:
        streak = j["link_dead_streak"] or 0
        age = checked_age_days(j)
        if streak > 0:
            ranked.append((0, 0.0, j))
        elif j["link_status"] is None or age is None:
            ranked.append((1, 0.0, j))
        elif age >= LINK_RECHECK_DAYS:
            ranked.append((2, -age, j))          # oldest first
        # else: fresh and clean - not a candidate at all this run.

    ranked.sort(key=lambda t: (t[0], t[1]))

    to_check, used = [], {}
    for _rank, _key, j in ranked:
        host = urlparse(j["apply_url"] or "").netloc.lower()
        cap = HOST_CHECK_CAP.get(host)
        if cap is not None:
            if used.get(host, 0) >= cap:
                continue                          # over budget for this host
            used[host] = used.get(host, 0) + 1
        to_check.append(j)

    check_ids = {j["id"] for j in to_check}
    trusted = [j for j in jobs if j["id"] not in check_ids]

    print(f"Link gate: {len(to_check)} to check, {len(trusted)} on a recent "
          f"clean verdict (recheck after {LINK_RECHECK_DAYS}d)")
    if used:
        print("  per-host budget used: "
              + ", ".join(f"{h}={n}/{HOST_CHECK_CAP[h]}" for h, n in sorted(used.items())))
    return to_check, trusted


def check_links(jobs, verdicts=None):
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

    # Limits passed explicitly: with the pacer in its own module a bare
    # HostPacer() would silently fall back to the module default and stop
    # pacing Workable - the exact regression that published three 410 Gone jobs.
    pacer = HostPacer(HOST_LIMITS, HOST_DEFAULT)
    deadline = time.monotonic() + LINK_CHECK_BUDGET_SECONDS

    def fetch(url, method, timeout):
        """One request. Returns an HTTP status, or UNREACHABLE for a network
        fault. Retries a rate-limit answer instead of believing it: 429 is the
        board saying 'ask me later', not 'this job is fine'. Treating it as a
        pass published three roles that were already 410 Gone."""
        for attempt in range(THROTTLE_RETRIES + 1):
            if time.monotonic() > deadline:
                return SKIPPED        # out of budget mid-retry; not a verdict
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
        if time.monotonic() > deadline:
            return j, SKIPPED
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

    print(f"Checking {len(jobs)} apply URLs (budget {LINK_CHECK_BUDGET_SECONDS}s)...")
    alive, dead, unreachable, out_of_budget = [], [], [], []
    with ThreadPoolExecutor(max_workers=CHECK_WORKERS) as pool:
        futures = {pool.submit(check, j): j for j in jobs}
        for f in as_completed(futures):
            j, status = f.result()
            if verdicts is not None:
                verdicts[j["id"]] = status
            if status == SKIPPED:
                out_of_budget.append(j)
            elif status in (UNREACHABLE, 429, 503):
                unreachable.append(j)
            elif status in (404, 410, 0):
                dead.append(j)
            else:
                alive.append(j)

    if out_of_budget:
        print(f"  BUDGET: {len(out_of_budget)} link(s) not reached in "
              f"{LINK_CHECK_BUDGET_SECONDS}s - kept, and first in line next run.")

    # Circuit breaker: if most checks never reached a server, the fault is
    # this machine's connection, not the job boards. Skip the gate entirely
    # rather than deleting the whole site from a local network blip.
    # Budget-skipped links are excluded from this test: running out of time is
    # not evidence of a broken connection.
    if jobs and len(unreachable) > max(1, (len(jobs) - len(out_of_budget))) // 2:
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
    return [j for j in jobs if j["id"] not in dead_ids]


# Never publish a near-empty site: if almost nothing survives the gate, the
# fault is far more likely to be ours than every board's at once.
#
# This floor used to live at the end of check_links(), which was correct only
# while that function was handed EVERY published job. Since the gate became
# budgeted (see select_links_to_check) it is handed ~40, so a normal run with a
# dozen genuinely dead links tripped a "fewer than 40 survive" abort - killing
# the build BEFORE persist_link_verdicts() could write the verdicts it had just
# spent minutes obtaining. The floor is a whole-site check, so it belongs where
# the whole site is known.
MIN_PUBLISHABLE_JOBS = 40


def enforce_job_floor(jobs):
    if len(jobs) < MIN_PUBLISHABLE_JOBS:
        print(f"FATAL: Only {len(jobs)} jobs survive the link gate "
              f"(min {MIN_PUBLISHABLE_JOBS}). Aborting.")
        raise SystemExit(1)
    return jobs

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
    kind_badge = KIND_LABELS.get(kind, "")
    logo = logo_img_html(slug, name, 44)
    if count:
        count_html = f'{count} <span class="company-card__count-label">jobs</span>'
    elif col(c, "intake_open") == 0:
        count_html = '<span class="company-card__count-label">Registrations closed</span>'
    else:
        # A sign-up platform (Prolific, Upwork, Superprof...) never has a job
        # feed to begin with - "0 jobs" reads like the platform is dead rather
        # than like what it is, a place you join instead of apply to.
        count_html = '<span class="company-card__count-label">Sign-up open</span>'
    return f"""<a href="/companies/{slug}/" class="company-card">
<div class="company-card__logo-wrap">{logo}</div>
<div class="company-card__body">
<div class="company-card__name">{name}</div>
<div class="company-card__meta"><span class="company-card__badge">{kind_badge}</span></div>
</div>
<div class="company-card__count">{count_html}</div>
</a>"""

def company_card_featured(c, entry_count=0):
    """Spotlight card for Verified companies — homepage + directory top
    section. Carries the stamp, a description excerpt, and an entry-level
    chip when this company has entry-level roles live."""
    name = esc(c["name"])
    slug = c["slug"]
    kind = c["kind"] or ""
    count = c["job_count"]
    kind_badge = KIND_LABELS.get(kind, "")
    logo = logo_img_html(slug, name, 52)
    desc = excerpt(c["description"] if "description" in c.keys() else "", 110)
    chip = f'<span class="chip">{entry_count} entry-level</span>' if entry_count else ""
    if count:
        count_html = f'{count} <span class="company-card__count-label">jobs</span>'
    elif col(c, "intake_open") == 0:
        count_html = '<span class="company-card__count-label">Registrations closed</span>'
    elif kind == "platform":
        # A sign-up platform never has a job feed to begin with - "0 jobs"
        # reads like it's dead rather than like what it is.
        count_html = '<span class="company-card__count-label">Sign-up open</span>'
    else:
        # Agency/board/employer with nothing live right now - real, not an
        # error, so say that rather than print a bare zero.
        count_html = '<span class="company-card__count-label">No live roles</span>'
    return f"""<a href="/companies/{slug}/" class="company-card company-card--featured">
<span class="stamp">{STAMP_SVG}Verified</span>
<div class="company-card__logo-wrap">{logo}</div>
<div class="company-card__name">{name}</div>
<div class="company-card__meta"><span class="company-card__badge">{kind_badge}</span></div>
{desc and f'<p class="company-card__excerpt">{esc(desc)}</p>' or '<p class="company-card__excerpt">&nbsp;</p>'}
<div class="company-card__footer-row"><span class="company-card__count">{count_html}</span>{chip}</div>
</a>"""

# ── PAGE BUILDERS ──

CURRENCY_SYMBOL = {"ZAR": "R", "USD": "$", "EUR": "€", "GBP": "£", "AUD": "A$", "CAD": "C$"}


# Floors and ceilings a real wage sits inside, per currency and period. Not a
# judgement about what a job should pay - a trap for figures whose magnitude
# says the parser lost something. "$80-$150K/yr" was stored as 80-150 and
# published on the site as "$80 - 150/yr"; the K had been dropped. Printing a
# figure that wrong is worse than printing nothing, so an implausible one
# renders as "Not published" and is reported at build time for repair.
PAY_SANITY = {
    "ZAR": {"yr": (60000, None), "mo": (2000, None), "hr": (None, 2000)},
    None:  {"yr": (12000, None), "mo": (200, None),  "hr": (None, 400)},
}


def pay_is_plausible(lo, cur, period):
    limits = PAY_SANITY.get(cur, PAY_SANITY[None]).get(period)
    if not limits:
        return True  # no period stated, or a period we set no bound for
    floor, ceiling = limits
    if floor is not None and lo < floor:
        return False
    return not (ceiling is not None and lo > ceiling)


IMPLAUSIBLE_PAY = []  # (slug, title, rendered) - reported at the end of a build


def fmt_pay(j):
    """A single pay string, or None when the posting does not state one.
    Never guesses a currency: a figure with no currency attached is not a
    figure we are willing to print. Nor is one whose magnitude is impossible
    for its own period."""
    lo = j["salary_min"]
    hi = j["salary_max"] if "salary_max" in j.keys() else None
    cur = j["salary_currency"]
    if not lo or not cur:
        return None
    if not pay_is_plausible(lo, cur, j["salary_period"]):
        IMPLAUSIBLE_PAY.append((j["slug"], (j["title"] or "")[:60],
                                "%s %s-%s /%s" % (cur, lo, hi, j["salary_period"])))
        return None
    sym = CURRENCY_SYMBOL.get(cur, cur + " ")
    per = {"mo": "/mo", "yr": "/yr", "hr": "/hr"}.get(j["salary_period"], "")
    def n(v):
        return "{:,.0f}".format(v).replace(",", " ")
    body = n(lo) if (not hi or hi == lo) else "{} – {}".format(n(lo), n(hi))
    return "{}{}<em>{}</em>".format(sym, body, per)


def roles_label(c, job_count):
    """What a card says where a role count would go. ONE state machine, shared,
    because this exact text has been wrong in a different render path every
    time it was "fixed" - see CLAUDE.md's entry on the five card paths.

    Order matters and is not arbitrary. `sa_accepted == 0` is a permanent no
    for South Africa (Prolific) and outranks everything: a card offering
    "Sign-up open" over a platform whose own page says South Africans cannot
    join contradicts the site on the site. `intake_open == 0` is the temporary
    version (Way With Words). Only then does kind decide the verb - you sign up
    to a platform, you apply to an agency."""
    if job_count:
        return "%d open role%s" % (job_count, "s" if job_count != 1 else "")
    if col(c, "sa_accepted") == 0:
        return "Not open to South Africa"
    if col(c, "intake_open") == 0:
        return "Registrations closed"
    if (c["kind"] or "") == "platform":
        return "Sign-up open"
    return "No live roles"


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
    elif col(c, "intake_open") == 0:
        foot = '<span class="ent-card__none">Registrations closed</span>'
    elif kind == "platform":
        foot = '<span class="ent-card__none">Sign-up open</span>'
    else:
        foot = '<span class="ent-card__none">No live roles</span>'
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
        esc(fmt_loc(j["sa_evidence"], limit=64)),
        esc(j["employment_type"] or ""),
    ] if x)
    return f"""<a href="/jobs/{j['slug']}/" class="role-row">
<div class="role-row__main"><div class="role-row__title">{esc(clean_title(j['title'])[:90])}</div>
<div class="role-row__meta">{meta}</div></div>
{seniority_badge_html(j['seniority'] if 'seniority' in j.keys() else None)}
{pay_html}
</a>"""

ROLELIST_HEAD = '<div class="rolelist__head"><span>Role</span><span>Level</span><span>Pay</span></div>'

def rolelist_html(rows_html):
    """Wraps already-rendered role_row() html in a .rolelist band with its
    column header. Single call site so every place that renders this list
    gets the same header row - the .ledger bands next to these on the same
    pages have always had one (CLAUDE.md's coverage-not-presence lesson:
    a page-level piece of markup added to one render path is not "done"
    until every call site routes through it)."""
    return f'<div class="rolelist">{ROLELIST_HEAD}{rows_html}</div>'


def ledger_row(j, show_pay=False):
    """Recent postings render as a record rather than a fourth grid of cards.

    `show_pay` puts the figure under the role title rather than in a fifth
    column: the row is a four-column grid that collapses to two on a phone,
    and a fifth cell wrecks that. Category pages turn it on - 30 of the 66
    software roles state a figure, and the old card grid showed none of them.
    """
    sen = j["seniority"] if "seniority" in j.keys() else None
    lvl_cls = " ledger__lvl--entry" if sen == "Entry" else ""
    pay = fmt_pay(j) if show_pay else None
    return f"""<a href="/jobs/{j['slug']}/" class="ledger__row">
<span class="ledger__role"><span class="ledger__title">{esc(clean_title(j['title'])[:70])}</span>
{pay and f'<span class="ledger__pay">{pay}</span>' or ''}</span>
<span class="ledger__co">{esc((j['company_name'] or '')[:32])}</span>
<span class="ledger__lvl{lvl_cls}">{esc(sen or '')}</span>
<span class="ledger__date">{fmt_date(j['posted_at'])}{age_flag_html(j['posted_at'], short=True)}</span>
</a>"""


def build_home(jobs, companies, categories, guide_posts):
    total = len(jobs)
    company_count = len(companies)

    # ── Organization + WebSite JSON-LD (Phase 4.2) ──
    # The precondition for "SA Remote Jobs" resolving as a brand entity.
    # Deliberately NO SearchAction potentialAction: there is no on-site search,
    # and declaring one would be a fabrication of its own kind.
    home_ld = ld_script([
        {"@context": "https://schema.org", "@type": "Organization",
         "name": SITE["name"], "url": SITE["domain"] + "/",
         "logo": SITE["domain"] + "/assets/icon-512.png",
         "email": "hello@saremotejobs.co.za"},
        {"@context": "https://schema.org", "@type": "WebSite",
         "name": SITE["name"], "url": SITE["domain"] + "/"},
    ])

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

    posts = guide_posts[:2]
    guides_html = "".join(f"""<a href="/guides/{p['slug']}/" class="guide-card">
<div class="guide-card__date">{p['date']}</div>
<h3 class="guide-card__title">{esc(p['title'])}</h3>
<p class="guide-card__excerpt">{esc(p['excerpt'])}</p>
</a>""" for p in posts)

    # Browse by platform category. Rendered from the database and skipping
    # empty categories, so it is correct today with one category and correct
    # later with nine - no second edit. Held back entirely until a second
    # category has members, because one lone card reads as thin rather than
    # as a start. Sits second-to-last, just above the guides band (Wellington,
    # 2026-08-28: reverted the 08-26 move to under the hero, and dropped the
    # separate "Join, don't apply" AI Training section entirely - too much
    # stacked right under the fold).
    cat_blocks = []
    for cat_slug, (heading, _blurb) in PLATFORM_CATEGORIES.items():
        members = [c for c in companies if in_platform_category(c, cat_slug)]
        if not members:
            continue
        # Must match the hub's count, absorbed roles included - AI Training's
        # 9 roles belong to Lionbridge/Volga/Welo Data, not to the four
        # zero-job platforms themselves, so summing member job_count alone
        # silently printed 0 here while the hub correctly said 9.
        member_slugs = {c["slug"] for c in members}
        absorbed = PLATFORM_CAT_ABSORBS.get(cat_slug)
        n_roles = sum(1 for j in jobs if j["company_slug"] in member_slugs
                     or (absorbed and j["category"] == absorbed))
        platform_word = f"{len(members)} platform{'s' if len(members) != 1 else ''}"
        count_text = (f"{platform_word} &middot; {n_roles} role{'s' if n_roles != 1 else ''}"
                      if n_roles else platform_word)
        cat_blocks.append(f"""<a href="/{cat_slug}/" class="cat-card">
<h3>{esc(heading)}</h3><div class="cat-card__count">{count_text}</div></a>""")
    cat_section = ""
    if len(cat_blocks) > 1:
        cat_section = f"""<section class="section section--alt"><div class="container">
<div class="sec-head"><div class="sec-head__text"><h2>Browse by platform category</h2>
<p>Every platform checked against its own site before it appears here.</p></div>
<a href="/platforms/" class="sec-head__link">All categories &rarr;</a></div>
<div class="cat-grid">{''.join(cat_blocks)}</div>
<p class="job-fineprint" style="margin-top:18px">Looking by role type instead?
{' &middot; '.join('<a href="/categories/%s/">%s</a>' % (s, esc(CATEGORY_LABELS[s])) for s in CATEGORY_SLUGS if s not in ABSORBED_JOB_CATS and categories.get(s, 0) >= 3)}</p>
</div></section>"""

    body = f"""<section class="hero"><div class="hero__inner">
<div class="hero__lead">
<span class="eyebrow">Checked against primary sources</span>
<h1>Remote work that actually takes South Africans</h1>
<p>Platforms and agencies checked one by one against their own sites &mdash; who they take, what they pay, and how the money reaches you.</p>
<div class="hero__cta"><a href="{PLATFORM_BROWSE[0]}" class="btn btn--primary btn--lg">Start with the {verified_count} verified platforms &rarr;</a></div>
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
<a href="{PLATFORM_BROWSE[0]}" class="startbar__item"><span class="startbar__tag">Or</span>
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
{rolelist_html(entry_rows)}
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
                "/", body, extra=home_ld)


def plain_description(j):
    """The stored description as plain text. Scraped HTML is double-encoded
    (Greenhouse especially), so unescape and strip twice."""
    desc = j["description"] or ""
    for _ in range(2):
        desc = _html.unescape(desc)
        desc = re.sub(r'<[^>]+>', '\n', desc)
    return re.sub(r'\n{3,}', '\n\n', desc).strip()


# A posting line that is a field rather than prose: "Employment Type: Contract".
# Bounded on both sides - an unbounded key matches the first clause of any
# sentence containing a colon, and an unbounded value swallows whole sections.
POSTING_FIELD_RE = re.compile(r"^([A-Z][A-Za-z0-9 /&'’-]{2,40}):[ \t]+(\S.{0,120})$")
POSTING_HEAD_RE = re.compile(r"^([A-Z][A-Za-z0-9 /&'’,-]{2,60}):$")
POSTING_BULLET_RE = re.compile(r"^[-*•·–]\s+(.*)$")
# Some boards write section headings with no trailing colon at all - "The
# Opportunity", "Engagement", "Location" - and those rendered as body
# paragraphs, which is the exact thing this function exists to stop. A short
# unpunctuated line of a few words is a heading; anything longer is prose.
POSTING_BARE_HEAD_RE = re.compile(r"^([A-Z][A-Za-z0-9 /&'’-]{2,44})$")


def format_posting(text):
    """Render a scraped posting as HTML blocks.

    The old page printed the whole thing inside white-space:pre-wrap, which
    doubled the height of every job page: a board that puts a blank line
    between each field turned into 4,800px of mostly whitespace, and the
    posting's own headings were indistinguishable from its body text.

    Three conservative rules, no per-source parsing - anything that does not
    match falls through to a paragraph, so a posting we have never seen
    degrades to what it was before rather than to something wrong.
    """
    out, para, items = [], [], []
    last_bare = None  # the most recent colon-less heading emitted

    def flush_para():
        if para:
            out.append("<p>%s</p>" % esc(" ".join(para)))
            del para[:]

    def flush_items():
        if items:
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % esc(x) for x in items))
            del items[:]

    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            flush_items(); flush_para(); continue
        m = POSTING_BULLET_RE.match(line)
        if m:
            flush_para(); items.append(m.group(1).strip()); continue
        flush_items()
        m = POSTING_HEAD_RE.match(line)
        if m:
            flush_para(); out.append("<h3>%s</h3>" % esc(m.group(1).strip())); continue
        m = POSTING_FIELD_RE.match(line)
        if m and not m.group(2).rstrip().endswith("."):
            # Its own block, never merged into the paragraph above - adjacent
            # field lines with no blank line between them are common. The
            # full-stop test rejects prose that merely contains a colon:
            # "Put plainly: we are hiring a finance executive ... ." is a
            # sentence, and a field value never ends in a full stop.
            flush_para()
            out.append('<p class="posting__field"><b>%s</b><span>%s</span></p>'
                       % (esc(m.group(1).strip()), esc(m.group(2).strip())))
            continue
        m = POSTING_BARE_HEAD_RE.match(line)
        # Two short lines in a row are a label and its answer, not two
        # headings - "Reports To" / "The Principal". Only the first is a
        # heading; the second is the content it introduces.
        if m and len(line.split()) <= 6 and not out[-1:] == [last_bare]:
            flush_para()
            last_bare = "<h3>%s</h3>" % esc(line)
            out.append(last_bare)
            continue
        para.append(line)
    flush_items(); flush_para()
    return "".join(out)


def guide_lastmod(post):
    """The honest lastmod for a guide URL: when it was last checked, else
    when it was published.

    Until 2026-09-06 this was the publish date and nothing else, so editing a
    body moved no date anywhere and a crawler had no reason to come back.
    Precedence, never max() and never the build clock - the same rule
    company_own_lastmod() follows, for the same reason."""
    return iso_date(post.get("updated")) or iso_date(post["date"])


GUIDE_LINKS_MAX = 3


def related_guides_for(guide_posts, platform_category, limit=GUIDE_LINKS_MAX):
    """Up to `limit` guides for a job page, most specific first.

    The selection used to be every guide with topic == "general", unbounded.
    That was three links against four posts and read fine; against a finished
    guides section it is twenty-odd links stapled to the bottom of all ~1,100
    job pages, which is a worse page for a reader and a diluted internal-link
    signal for a crawler. A guide written for this company's own platform
    kind comes first, then the general ones, newest first within each because
    get_posts() already sorts that way - so the choice is deterministic and
    the same job page does not reshuffle its links between builds."""
    cat = (platform_category or "").strip()
    ordered = ([g for g in guide_posts if cat and g.get("topic") == cat]
               + [g for g in guide_posts if g.get("topic") == "general"])
    out, seen = [], set()
    for g in ordered:
        if g["slug"] in seen:
            continue
        seen.add(g["slug"])
        out.append(g)
        if len(out) >= limit:
            break
    return out



def build_job_page(j, siblings=(), guide_posts=()):
    """A job page is a record, not an article.

    The database holds a clean summary (787 of 788 rows), a parsed pay figure,
    the pay sentence verbatim, the eligibility quote, a level, a type and a
    date. Those are fields, and they are the trustworthy part of the page. The
    scraped description is the least trustworthy part and the bulk of the
    height - median 2,946 characters, longest 16,010 - so it sits underneath,
    folded, still in the DOM and still whole in the JSON-LD.

    Layout is the platform page's: main column plus sticky sidebar. The old
    page put Apply at y=300 of a 4,829px document and never brought it back.
    """
    ld = job_ld_json(j)
    # page() escapes the <title> and meta description itself. Escaping here
    # too turned "Finance & Controller" into "Finance &amp;amp; Controller"
    # in the browser tab, so keep a raw copy for those two slots.
    title_raw = clean_title(j["title"])
    title = esc(title_raw)
    company = esc(j["company_name"])
    company_slug = j["company_slug"] or ""
    slug = j["slug"] or ""
    desc_clean = plain_description(j)
    summary = (col(j, "summary") or "").strip()
    # Two uses, two lengths. The sidebar row is a slot, not a prose line, so a
    # long value is dropped there rather than truncated mid-phrase - the
    # eligibility section below quotes it in full either way.
    loc_full = fmt_loc(j["sa_evidence"])
    loc = esc(loc_full) if len(loc_full) <= 32 else ""
    emp_type = j["employment_type"] or ""
    seniority = col(j, "seniority")
    posted = fmt_date(j["posted_at"])
    # When WE last confirmed the listing, which is not when the employer posted
    # it. These were the same variable until 2026-08-24, so every job page
    # dated its own verification to posted_at - one Somewhere role re-scraped
    # on 2026-08-22 told the reader "we checked it on 2024-09-27", and the 192
    # rows with no posted_at degraded to "on publication". last_seen_at is the
    # scraper re-observing the row; link_checked_at is the link gate. Both are
    # on the row already (the jobs query is SELECT j.*).
    checked = (fmt_date(col(j, "last_seen_at"))
               or fmt_date(col(j, "link_checked_at")))
    sa_elig = j["sa_eligibility"] or "global"
    evidence = (j["sa_evidence"] or "").strip()
    pay = fmt_pay(j)
    # Regression test flagged as open in Phase 1: every baseSalary in the
    # JobPosting JSON-LD must correspond to a page that actually renders a
    # pay figure - that divergence shipped live once already (a job telling
    # Google "$15-$27/month" while the page correctly printed nothing) and is
    # invisible to a screenshot, this site's normal way of checking a page.
    # ld and fmt_pay share the same pay_is_plausible() gate on the same raw
    # salary_period, so this should never fire; if it does, the two have
    # drifted apart in code and the build stops rather than shipping the
    # mismatch.
    if "baseSalary" in ld and not pay:
        raise SystemExit(
            "%s: JobPosting JSON-LD carries a baseSalary but the page itself "
            "renders no pay figure. job_ld_json() and fmt_pay() have drifted "
            "apart - never tell Google a figure the page does not show."
            % (slug or j["title"]))
    pay_note = (col(j, "salary_note") or "").strip()
    category = j["category"] or ""
    cat_label = CATEGORY_LABELS.get(category, "")
    # Point at the platform category when this job's category was absorbed, so
    # no internal link lands on a redirect.
    cat_href = ("/%s/" % ABSORBED_JOB_CATS[category]) if category in ABSORBED_JOB_CATS \
        else "/categories/%s/" % category
    company_desc = (col(j, "company_desc") or "").strip()
    company_kind = KIND_LABELS.get(j["company_kind"] or "", "")

    # ── eligibility: the quote, not a coloured pill ──
    # This is the site's whole reason to exist and it used to render as a
    # 4px pill reading "Open to South Africa" with the evidence nowhere on
    # the page. Rule 2 means nothing publishes without evidence, so there is
    # always something to show.
    # Two kinds of evidence, and the page must not pretend they are the same.
    # 458 published rows prove eligibility from the board's structured location
    # field rather than a sentence, and presenting that as a pull-quote produced
    # "quotes" reading 'South Africa' - or 'LOCATION: , South Africa (Remote)',
    # stray comma and all. Both are acceptable evidence (the location field is
    # the employer's own structured answer); only the wording differs.
    basis = col(j, "evidence_basis") or "quote"
    if basis == "location_field":
        elig_lead = ("The employer&rsquo;s own job board lists this role&rsquo;s "
                     "eligible location as:")
        elig_body = (f'<p class="floor-listed">{esc(fmt_loc(evidence))}</p>'
                     if evidence else "")
        elig_foot = ("Taken from the structured location field on the "
                     "employer&rsquo;s job board, not from the wording of the "
                     f"advert, when we last checked it on {checked}."
                     if checked else
                     "Taken from the structured location field on the "
                     "employer&rsquo;s job board, not from the wording of the advert.")
    else:
        if sa_elig == "explicit":
            elig_lead = ("This posting names South Africa itself. Here is the line, "
                         "exactly as it appears on the employer&rsquo;s own page:")
        else:
            elig_lead = ("This posting is open globally rather than naming South Africa "
                         "specifically, so confirm before you spend time on it. What it says:")
        elig_body = (f'<blockquote class="floor-quote">{esc(evidence_excerpt(evidence))}</blockquote>'
                     if evidence else "")
        elig_foot = (f"Quoted from the posting when we last checked it on {checked}."
                     if checked else "Quoted from the posting.")

    elig_html = f"""<div class="floor-block" id="eligibility">
<h2>Can a South African apply?</h2>
<p>{elig_lead}</p>
{elig_body}
<p class="job-fineprint">{elig_foot}
Employers change eligibility without notice &mdash; the employer&rsquo;s page is the authority, not this one.</p>
</div>"""

    # ── pay: the figure, then the sentence it came from ──
    # Printing the source sentence under the parsed figure is the guard
    # against the R30,000-R100,000+ USD misparse: a reader can see what the
    # posting actually said and does not have to trust our parser.
    if pay:
        pay_body = f"""<div class="pay-observed">
<div class="pay-observed__label">As advertised</div>
<div class="pay-observed__figure"><strong>{pay}</strong></div></div>"""
        if pay_note:
            pay_body += f'<p class="job-fineprint">The posting states it as: &ldquo;{esc(pay_note[:300])}&rdquo;</p>'
    elif pay_note:
        pay_body = (f'<blockquote class="floor-quote">{esc(pay_note[:300])}</blockquote>'
                    '<p class="job-fineprint">No figure we could read as a number, so it is quoted as written.</p>')
    else:
        pay_body = ('<p>Not published. This posting states no figure, and we do not estimate one. '
                    'Ask during the first conversation.</p>')
    pay_html = f'<div class="floor-block" id="pay"><h2>What it pays</h2>{pay_body}</div>'

    # ── the posting itself, folded ──
    posting_html = format_posting(desc_clean)
    # Thin-space thousands, matching fmt_pay - "1 240 words", not "1,240"
    words = "{:,}".format(len(desc_clean.split())).replace(",", " ")
    full_html = ""
    if posting_html:
        full_html = f"""<div class="floor-block" id="posting">
<h2>The full posting</h2>
<p>Reproduced from the employer&rsquo;s own listing, unedited.</p>
<details class="rolefold rolefold--posting">
<summary>Read the posting in full &middot; {words} words {CHEVRON_SVG}</summary>
<div class="rolefold__body posting">{posting_html}</div>
</details></div>"""

    # ── more from this company ──
    more_html = ""
    others = [s for s in siblings if s["slug"] != slug][:4]
    if others:
        more_html = f"""<div class="floor-block" id="more">
<h2>More from {company}</h2>
{rolelist_html(''.join(role_row(o) for o in others))}
<p class="job-fineprint"><a href="/companies/{company_slug}/">See everything {company} has open &rarr;</a></p>
</div>"""

    # ── worth reading first ──
    # Until 2026-08-25 no job, company or category page linked to a guide at
    # all - 821 pages worth of internal links thrown away. "general" reaches
    # every job page; a company's own platform_category additionally surfaces
    # the guide written for that platform kind (so far just ai-training).
    company_platform_category = col(j, "company_platform_category") or ""
    related_guides = related_guides_for(guide_posts, company_platform_category)
    guides_html = ""
    if related_guides:
        items = "".join(f'<li><a href="/guides/{g["slug"]}/">{esc(g["title"])}</a></li>'
                        for g in related_guides)
        guides_html = f"""<div class="floor-block" id="related-reading">
<h2>Worth reading first</h2>
<ul class="guide-links">{items}</ul>
</div>"""

    # ── sidebar ──
    spec = [("Pay", f"<strong>{pay}</strong>" if pay else "<em>Not published</em>"),
            ("Level", f"<strong>{esc(seniority)}</strong>" if seniority else "<em>Not stated</em>"),
            ("Type", f"<strong>{esc(emp_type)}</strong>" if emp_type else "<em>Not stated</em>"),
            ("Posted", (f"<strong>{posted}</strong>{age_flag_html(j['posted_at'])}"
                        if posted else "<em>Unknown</em>"))]
    if loc:
        spec.insert(3, ("Where", f"<strong>{loc}</strong>"))
    spec_html = "".join(
        f'<div class="side-stat"><span>{k}</span>{v}</div>' for k, v in spec)

    about_html = ""
    if company_desc:
        about_html = f"""<div class="side-card"><h2>About {company}</h2>
<p class="side-about">{esc(excerpt(company_desc, 150))}</p>
<a href="/companies/{company_slug}/" class="btn btn--ghost">How {company} works &rarr;</a></div>"""

    body = f"""<div class="plat-wrap">
<div class="plat-main">
<a href="/companies/{company_slug}/" class="plat-back">&larr; {company}</a>
<div class="plat-head plat-head--job">
<div class="plat-head__logo">{logo_img_html(company_slug, j['company_name'], 62)}</div>
<div class="plat-head__body"><h1 class="job-title">{title}</h1>
<div class="plat-head__tags"><a href="/companies/{company_slug}/" class="job-co">{company}</a>
{company_kind and f'<span class="company-card__badge">{company_kind}</span>' or ''}
{seniority_badge_html(seniority)}
{cat_label and f'<a href="{cat_href}" class="job-cat">{cat_label}</a>' or ''}</div></div>
</div>

{summary and f'<p class="plat-intro">{esc(summary)}</p>' or ''}

{elig_html}
{pay_html}
{full_html}
{more_html}
{guides_html}

<p class="job-fineprint job-report">SA Remote Jobs is a directory, not the employer, and never charges you.
<a href="mailto:hello@saremotejobs.co.za?subject=Expired%20job%3A%20{esc(title)}">Report this role as expired</a>.</p>
</div>

<aside class="plat-side">
<div class="side-card"><h2>This role</h2>
{spec_html}
<a href="/go/{esc(slug)}/" class="btn btn--primary" target="_blank" rel="noopener nofollow">Apply on {company} &rarr;</a>
<p class="side-note">You apply on the employer&rsquo;s own site. We check every link before publishing.</p>
</div>
{about_html}
</aside>
</div>"""

    meta_desc = summary or desc_clean
    company_raw = j["company_name"] or ""

    # ── BreadcrumbList (Phase 4.3) ── mirrors the page's own visible links:
    # Home > Company is the back-link at the top; the category chip is shown
    # when the job has one. JSON-LD only; visible breadcrumbs are 5.6 and
    # need CSS in the site repo first.
    crumb_items = [("Home", "/"), (company_raw, f"/companies/{company_slug}/")]
    if cat_label:
        crumb_items.append((cat_label, cat_href))
    ld += breadcrumb_ld(crumb_items)

    # ── WhatsApp share (Phase 7.1) ── this audience shares jobs in WhatsApp
    # groups; give that behaviour a button instead of a bare pasted URL.
    share_url = SITE["domain"] + f"/jobs/{slug}/"
    share_text = f"{title_raw} at {company_raw} - remote work open to South Africans:"
    share_btn = (f'<a href="{esc(whatsapp_share_link(share_text, share_url))}" '
                 f'class="btn btn--ghost wa-share" target="_blank" '
                 f'rel="noopener">Share on WhatsApp</a>')

    body = body.replace(
        '<p class="side-note">You apply on the employer&rsquo;s own site. We check every link before publishing.</p>',
        f'<p class="side-note">You apply on the employer&rsquo;s own site. We check every link before publishing.</p>\n{share_btn}')

    return page(f"{title_raw} at {company_raw} | SA Remote Jobs",
                trunc_meta(f"{title_raw} at {company_raw}. {meta_desc}", 155),
                f"/jobs/{slug}/", body, extra=ld)


def build_category_page(slug, jobs):
    """Entry-level in full as rows, everything else as a ledger.

    66 identical cards in a 3-up grid was 7,809px of undifferentiated page -
    the same "cards of equal weight, so nothing routes anybody" failure the
    homepage was rebuilt to fix. Three of the eight categories have no
    entry-level roles at all (software-it has zero), so the first band has to
    disappear cleanly rather than render an empty box.
    """
    label = CATEGORY_LABELS.get(slug, slug)
    entry, rest = sort_entry_first(jobs)
    with_pay = sum(1 for x in jobs if x["salary_min"] and x["salary_currency"])

    stats = [f"{len(jobs)} role{'s' if len(jobs) != 1 else ''}"]
    stats.append(f"{len(entry)} open to beginners" if entry else "none entry-level today")
    stats.append(f"{with_pay} state a figure" if with_pay else "none state a figure")

    # ── Slice links (Phase 6.1-6.3 wiring) ── routed through
    # category_slice_link() so a link can only ever point at a page the gate
    # will actually build. Rendered as a plain line under the heading; no new
    # CSS required.
    slice_links = []
    for ss, sl, _p, _d in CATEGORY_SLICE_DEFS:
        href = category_slice_link(slug, ss)
        if href:
            n = SLICE_INVENTORY.get((slug, ss), 0)
            slice_links.append(f'<a href="{href}">{esc(sl)} ({n})</a>')
    slices_html = (" &middot; ".join(slice_links)) if slice_links else ""

    # ── Populated platform categories (Phase 5.4) ── what lifts those pages
    # off their near-zero in-link counts. Deliberately-empty /support-platforms/
    # has no page and must never be linked.
    platform_links = []
    for pc_slug, (pc_heading, _b) in PLATFORM_CATEGORIES.items():
        pc_path = f"/{pc_slug}/"
        # A category page exists only when main() built one; mirror that check
        # cheaply by asking whether any company lands in it.
        # in_platform_category needs company rows; they arrive via jobs' company
        # kind, so use the same global the hub uses - PLATFORM_CAT_POPULATED.
        if pc_path in PLATFORM_CAT_POPULATED:
            short = pc_heading.split(" &")[0]
            platform_links.append(f'<a href="{pc_path}">{esc(short)}</a>')
    platforms_html = " &middot; ".join(platform_links)

    bands = ""
    if entry:
        bands += f"""<div class="cat-band">
<div class="roles__tag"><b>No experience required</b><i>{len(entry)}</i></div>
{rolelist_html(''.join(role_row(x) for x in entry))}
<p class="job-fineprint">Every role here is open to South Africans. Pay is shown wherever the posting states one.</p>
</div>"""
    ledger_jobs = rest if entry else jobs
    if ledger_jobs:
        heading = "Everything else" if entry else "All roles"
        bands += f"""<div class="cat-band">
<div class="roles__tag"><b class="is-plain">{heading}</b><i>{len(ledger_jobs)}</i></div>
<div class="ledger">
<div class="ledger__row ledger__head"><span>Role</span><span>Company</span><span>Level</span><span>Posted</span></div>
{''.join(ledger_row(x, show_pay=True) for x in ledger_jobs)}</div>
</div>"""

    body = f"""<section class="section"><div class="container">
<div class="sec-head"><div class="sec-head__text">
<h1>{label}</h1>
<p class="cat-stats">{' &middot; '.join(stats)}</p>
{slices_html and f'<p class="cat-stats cat-slices">{slices_html}</p>' or ''}
</div><a href="/categories/" class="sec-head__link">All categories &rarr;</a></div>
{bands}
{platforms_html and f'<p class="job-fineprint" style="margin-top:26px">Also browse the platforms for this kind of work: {platforms_html}</p>' or ''}
</div></section>"""
    # 4.4: the items are exactly the cards/rows this page renders.
    ld = itemlist_ld(f"{label} remote jobs for South Africans",
                     [(x["title"] or "", f"/jobs/{x['slug']}/") for x in jobs[:50]])
    # 4.3: mirrors the page's own "All categories" link. ld_script() returns a
    # complete <script> block, so the two concatenate.
    ld += breadcrumb_ld([("Home", "/"), ("All categories", "/categories/"),
                         (label, f"/categories/{slug}/")])
    return page(f"{label} Remote Jobs — South Africa | SA Remote Jobs",
                f"{len(jobs)} remote {label} roles open to South Africans, {with_pay} with pay published.",
                f"/categories/{slug}/", body, extra=ld)

def sort_entry_first(jobs):
    """Tier A pages surface entry-level roles first, not raw date order."""
    entry = [j for j in jobs if j["seniority"] == "Entry"]
    rest = [j for j in jobs if j["seniority"] != "Entry"]
    return entry, rest


# ── Category slices (Phase 6.1-6.3) ─────────────────────────────────────────
# /categories/{slug}/entry-level/, /with-pay/, /part-time/. The >= MIN gate is
# what keeps these from being doorway pages: a slice exists only while real
# inventory backs it, and vanishes when the inventory drops - same mechanism as
# build_categories_index()'s >= 3. ai-data-training is excluded outright: it is
# an ABSORBED_JOB_CAT whose page 301s to /ai-training/, so a live slice under it
# would hang off a redirect.
SLICE_MIN = 5
CATEGORY_SLICE_DEFS = [
    # Label changed "Entry-Level" -> "No Experience Needed" 2026-09-01. The
    # 08-31 keyword study measured demand on the "no experience" phrasing, not
    # "entry-level": these 7 pages said "Entry-Level" twelve times and "no
    # experience" twice, backwards from where the ~1,780/month theme actually
    # sits. Slug stays "entry-level" - these pages are already indexed, and
    # changing the URL would need redirects for no reason; only the visible
    # label (H1, title, meta description, breadcrumb) moves.
    ("entry-level", "No Experience Needed",
     lambda j: j["seniority"] == "Entry",
     "roles that say outright they take people with no experience"),
    ("with-pay", "With Pay Published",
     lambda j: bool(j["salary_min"] and j["salary_currency"]),
     "roles where the posting states an actual figure"),
    ("part-time", "Part-Time",
     lambda j: j["employment_type"] == "Part-time",
     "advertised as part-time - students and second-income friendly"),
]
# Absorbed cats never get slices even if a count clears the gate. ABSORBED_JOB_CATS
# is defined further down (line ~2247) next to PLATFORM_CAT_ABSORBS, so the filter
# below resolves it lazily at call time instead of at import.
def _slice_eligible_cats():
    return [s for s in CATEGORY_SLUGS if s not in ABSORBED_JOB_CATS]
# Populated by main() before any page renders; category_slice_link() reads it.
SLICE_INVENTORY = {}
# Paths of platform-category pages that actually got built this run (e.g.
# "/agencies/"). 5.4 links read this so nothing can link an unbuilt page -
# /support-platforms/ is deliberately empty and must never be linked.
PLATFORM_CAT_POPULATED = set()


def category_slice_inventory(jobs):
    """{(cat_slug, slice_slug): count} over published jobs. main() uses this to
    decide which slice pages exist; recomputed every build so a slice that
    falls below the gate simply stops being built."""
    inv = {}
    for s in _slice_eligible_cats():
        cat_jobs = [j for j in jobs if j["category"] == s]
        if not cat_jobs:
            continue
        for slice_slug, _label, pred, _desc in CATEGORY_SLICE_DEFS:
            n = sum(1 for j in cat_jobs if pred(j))
            if n:
                inv[(s, slice_slug)] = n
    return inv


def category_slice_link(slug, slice_slug):
    """The URL of a slice page, or None when inventory does not clear the gate.
    Callers MUST route links through this so nothing on the site can link a
    slice that will not be built."""
    n = SLICE_INVENTORY.get((slug, slice_slug))
    return f"/categories/{slug}/{slice_slug}/" if (n or 0) >= SLICE_MIN else None


def build_category_slice_page(slug, slice_slug, jobs):
    label = CATEGORY_LABELS.get(slug, slug)
    # defs are (slug, label, pred, desc)
    for ss, sl, sd, sde in CATEGORY_SLICE_DEFS:
        if ss == slice_slug:
            slice_label, pred, desc = sl, sd, sde
            break

    h1 = f"{slice_label} {label} Remote Jobs"

    with_pay = sum(1 for x in jobs if x["salary_min"] and x["salary_currency"])
    entry, rest = sort_entry_first(jobs)

    bands = ""
    if entry:
        bands += f"""<div class="cat-band">
<div class="roles__tag"><b>No experience required</b><i>{len(entry)}</i></div>
{rolelist_html(''.join(role_row(x) for x in entry))}
<p class="job-fineprint">Every role here is open to South Africans. Pay is shown wherever the posting states one.</p>
</div>"""
    ledger_jobs = rest if entry else jobs
    if ledger_jobs:
        heading = "Everything else" if entry else f"All {len(ledger_jobs)} roles"
        bands += f"""<div class="cat-band">
<div class="roles__tag"><b class="is-plain">{heading}</b><i>{len(ledger_jobs)}</i></div>
<div class="ledger">
<div class="ledger__row ledger__head"><span>Role</span><span>Company</span><span>Level</span><span>Posted</span></div>
{''.join(ledger_row(x, show_pay=True) for x in ledger_jobs)}</div>
</div>"""

    body = f"""<section class="section"><div class="container">
<p style="margin-bottom:10px"><a href="/categories/{slug}/" style="color:var(--brand);font-size:0.9rem">&larr; {esc(label)}</a></p>
<h1 style="font-size:2rem;margin-bottom:8px">{esc(h1)}</h1>
<p style="color:var(--body);max-width:660px;margin-bottom:20px">{esc(label)} remote work {desc} &mdash; all open to South Africans.</p>
<p class="cat-stats">{len(jobs)} role{'s' if len(jobs) != 1 else ''} &middot; {with_pay} state a figure</p>
{bands}
</div></section>"""
    # 4.3 + 4.4: the trail mirrors this page's own back-link to its parent
    # category, and the list is the rows it renders.
    ld = itemlist_ld(f"{slice_label} {label} remote jobs for South Africans",
                     [(x["title"] or "", f"/jobs/{x['slug']}/") for x in jobs[:50]])
    ld += breadcrumb_ld([("Home", "/"), ("All categories", "/categories/"),
                         (label, f"/categories/{slug}/"),
                         (slice_label, f"/categories/{slug}/{slice_slug}/")])
    return page(f"{h1} — South Africa | SA Remote Jobs",
                f"{len(jobs)} {slice_label.lower()} remote {label} roles open to South Africans, {with_pay} with pay published.",
                f"/categories/{slug}/{slice_slug}/", body, extra=ld)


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


# content.md M-1: a one-line, grade 7-8 answer above the evidence-dense quote
# in each floor block, on the 36 floored pages only. Eligibility and entry
# are derived here, not stored - they come straight from sa_accepted /
# intake_open / difficulty, the exact fields that already gate the CTA and
# the empty-roles state on the same page, so there is no new fact to get
# wrong. Pay and payment-rail prose has no such structure to derive a
# one-liner from; those come from companies.pay_bottom_line /
# money_bottom_line instead, written per company against its own pay_note /
# payment_methods, NULL until a company has one (see migrate_db.py).
BOTTOM_LINE_DIFFICULTY = {
    "easy":   "Easy to get in &mdash; most people who apply get through.",
    "medium": "Takes some effort &mdash; expect a screening step.",
    "hard":   "Hard to get in &mdash; expect a competitive, multi-step process.",
}


def eligibility_bottom_line_html(name, sa_accepted, intake_open):
    if sa_accepted == 0:
        text = f"No &mdash; {name} does not currently accept people living in South Africa."
    elif intake_open == 0:
        text = (f"Yes, but not right now &mdash; {name} accepts South Africans, though it "
                "isn't taking new applications at the moment.")
    else:
        text = f"Yes &mdash; South Africans can join {name}."
    return f'<p class="bottom-line"><strong>Bottom line:</strong> {text}</p>'


def difficulty_bottom_line_html(difficulty):
    text = BOTTOM_LINE_DIFFICULTY.get((difficulty or "").strip().lower())
    if not text:
        return ""
    return f'<p class="bottom-line"><strong>Bottom line:</strong> {text}</p>'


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
    kind_badge = KIND_LABELS.get(kind, kind.title())

    desc = comp["description"] or ""
    sa_quote = col(comp, "sa_quote") or ""
    pay_note = col(comp, "pay_note") or ""
    payment = comp["payment_methods"] or ""
    difficulty = col(comp, "difficulty") or ""
    signup = col(comp, "signup_url") or comp["referral_url"] or ""
    _, diff_note = DIFFICULTY_LABELS.get(difficulty.lower(), ("", ""))
    # A researched intake beats the generic label every time. "Expect a
    # screening or vetting step" is true of half the internet; micro1's actual
    # four steps, named in their own words, are what a reader can act on.
    diff_note = (col(comp, "intake_note") or "").strip() or diff_note
    diff_label, _ = DIFFICULTY_LABELS.get(difficulty.lower(), ("", ""))

    # content.md M-1: plain-language leads. Eligibility is always mechanical
    # value-add (the quote below it is the long sourced version). Entry only
    # gets one when a real intake_note exists - without it, diff_note IS
    # already the generic one-liner (DIFFICULTY_LABELS' own text), so a
    # second generic sentence stacked on top would be the exact padding
    # Wellington flags, not a plain-language lead for something denser below.
    elig_bl = eligibility_bottom_line_html(name, col(comp, "sa_accepted"),
                                            col(comp, "intake_open"))
    entry_bl = difficulty_bottom_line_html(difficulty) if (col(comp, "intake_note") or "").strip() else ""
    pay_bl_text = (col(comp, "pay_bottom_line") or "").strip()
    pay_bl = (f'<p class="bottom-line"><strong>Bottom line:</strong> {esc(pay_bl_text)}</p>'
              if pay_bl_text else "")
    money_bl_text = (col(comp, "money_bottom_line") or "").strip()
    money_bl = (f'<p class="bottom-line"><strong>Bottom line:</strong> {esc(money_bl_text)}</p>'
                if money_bl_text else "")

    try:
        urls = json.loads(comp["evidence_urls"] or "[]")
    except (ValueError, TypeError):
        urls = []
    evidence_html = "".join(
        f'<li><a href="{esc(u)}" target="_blank" rel="noopener">{esc(u)}</a></li>' for u in urls)

    # geo.md finding 2: the page's whole value is "this answer was true when we
    # checked", and nothing on it said when. companies.verified_at now carries
    # the hand-written research date from backfill_platforms.py (it used to be
    # stamped with today on every nightly run, which is why this could not be
    # published before).
    #
    # NOT "[Platform]'s own site", which is what geo.md proposed: 15 of the
    # evidence URLs across 10 platforms are not on the platform's own domain -
    # Appen cites crowdgen.com, Toloka cites mindrift.ai, TELUS cites a South
    # African jobs aggregator. "These sources" is true of all 37 and points at
    # the list directly below it.
    # <time datetime> as well as the prose: this is the one date on the page an
    # answer engine most wants machine-readable, and .floor-label is uppercase
    # mono - fine for "CHECKED AGAINST", shouty across a whole sentence - so the
    # date renders normal-case via .floor-label time in the site repo's CSS.
    checked_iso = iso_date(col(comp, "verified_at"))
    checked_on = long_date(col(comp, "verified_at"))
    checked_label = (
        f'Checked against these sources on <time datetime="{checked_iso}">{checked_on}</time>'
        if checked_on else "Checked against")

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
        # Two empty states, because the reassuring one is a lie on a platform
        # that does not accept South Africans. Prolific IS a queue you wait in -
        # saying otherwise directly contradicted its own eligibility section on
        # the same page.
        if col(comp, "sa_accepted") == 0:
            empty_body = f"""<p><strong>We list no roles here, and that is the point.</strong>
{name} is not currently open to people living in South Africa &mdash; read the section above
before you spend time on it.</p>
<p style="margin-top:10px">Nothing stops you registering, but expect to wait rather than to start.</p>"""
        elif col(comp, "intake_open") == 0:
            empty_body = f"""<p><strong>We list no roles here, because there is nowhere to send you yet.</strong>
{name} accepts South Africans, but is not taking new applications right now &mdash; read
&ldquo;How hard is it to get in?&rdquo; above.</p>
<p style="margin-top:10px">Nothing to sign up for today. Check back once registrations reopen.</p>"""
        else:
            empty_body = f"""<p><strong>Nothing open here right now &mdash; and that is normal.</strong> {name} is a platform you
join, not a queue you wait in. Roles come and go faster than we re-check them, so an empty list here
does not mean an empty board there.</p>
<p style="margin-top:10px">Sign up directly and you will be considered as roles come in.</p>"""
        roles_html = f"""<section class="roles" id="roles">
<div class="roles__head"><h2>Open roles</h2><span class="roles__count">None listed with us</span></div>
<div class="platform-empty">
{empty_body}
</div></section>"""

    toc = ['<li><a href="#eligibility">Can a South African join?</a></li>',
           '<li><a href="#pay">What it pays</a></li>']
    if payment:
        toc.append('<li><a href="#money">How the money reaches you</a></li>')
    if diff_note:
        toc.append('<li><a href="#entry">How hard is it to get in?</a></li>')
    toc.append(f'<li><a href="#roles">Open roles{f" ({len(jobs)})" if jobs else ""}</a></li>')

    # ── BreadcrumbList (Phase 4.3) ── shared with build_company_page().
    ld_extra = breadcrumb_ld(company_crumbs(comp))

    # ── This platform's jobs by category (Phase 5.3) ── Somewhere spans 8
    # categories; a reader on its page had no route into any of them. Here it
    # is a sidebar card; the pre-floor template has no sidebar and renders the
    # same chips inline - see build_company_page().
    links = category_chip_links(jobs)
    browse_html = (f'<div class="side-card"><h2>Browse these roles</h2>'
                   f'<div class="cat-chips">{links}</div></div>') if links else ""

    # ── WhatsApp share (Phase 7.1) ──
    share_btn = ('<a href="%s" class="btn btn--ghost wa-share" target="_blank" '
                 'rel="noopener">Share on WhatsApp</a>') % esc(
                     whatsapp_share_link(
                         f"{comp['name']} - checked for South African remote workers:",
                         SITE["domain"] + f"/companies/{slug}/"))

    side_cta = ""
    if signup:
        # Do not offer "Sign up" where signing up is not what happens. On a
        # platform closed to South African residents the honest button is the
        # waitlist, and the note has to say so rather than implying a route in.
        # Two independent doors, not one: sa_accepted is about WHO can ever
        # apply (Prolific - a permanent no for South Africa). intake_open is
        # about WHETHER applications are open THIS WEEK (Way With Words - a
        # real yes that is temporarily shut). Checking only the first one kept
        # printing a live "Sign up" button over a form that was not accepting
        # sign-ups; caught by screenshotting the built page, not by any DB check.
        if col(comp, "sa_accepted") == 0:
            cta_label = f"Join the {name} waitlist &rarr;"
            cta_note = (f"{name} does not currently accept people living in South Africa. "
                        "You can register, but expect a wait. We are not the employer and "
                        "never charge you.")
        elif col(comp, "intake_open") == 0:
            cta_label = f"{name} &mdash; registrations closed"
            cta_note = (f"{name} accepts South Africans, but is not taking new applications "
                        "right now. Check back, or read why on the right. We are not the "
                        "employer and never charge you.")
        else:
            cta_label = f"Sign up on {name} &rarr;"
            cta_note = (f"You apply on {name}&rsquo;s own site. We are not the employer "
                        "and never charge you.")
        side_cta = f"""<a href="{esc(signup)}" class="btn btn--primary" target="_blank" rel="noopener">{cta_label}</a>
<p class="side-note">{cta_note}</p>"""

    body = f"""<div class="plat-wrap plat-wrap--split">
<div class="plat-main">
{company_back_link(comp)}
<div class="plat-head">
<div class="plat-head__logo">{logo_img_html(slug, comp['name'], 62)}</div>
<div class="plat-head__body"><h1>{name}</h1>
<div class="plat-head__tags">{verified_badge_html(tier)}<span class="company-card__badge">{kind_badge}</span>{difficulty_badge_html(difficulty)}
{domain and f'<span class="plat-domain">{esc(domain)}</span>' or ''}</div></div>
</div>

<p class="plat-intro">{esc(desc)}</p>

<div class="floor-block" id="eligibility">
<h2>Can a South African join?</h2>
{elig_bl}
{sa_quote and f'<blockquote class="floor-quote">{esc(sa_quote)}</blockquote>' or ''}
{evidence_html and f'<p class="floor-label">{checked_label}</p><ul class="floor-links">{evidence_html}</ul>' or '<p>Evidence pending verification.</p>'}
</div>

<div class="floor-block" id="pay">
<h2>What it pays</h2>
{pay_bl}
<p>{esc(pay_note) if pay_note else 'Not published by this company.'}</p>
{observed}
</div>

{payment and f'<div class="floor-block" id="money"><h2>How the money reaches you</h2>{money_bl}<p>{esc(payment)}</p></div>' or ''}

{diff_note and f'<div class="floor-block" id="entry"><h2>How hard is it to get in?</h2>{entry_bl}<p>{esc(diff_note)}</p></div>' or ''}
</div>

<aside class="plat-side">
<div class="side-card"><h2>At a glance</h2>
<div class="side-stat"><span>Open roles</span>{f'<strong>{len(jobs)}</strong>' if jobs else '<em>None today</em>'}</div>
<div class="side-stat side-stat--verified"><span>No experience needed</span>{f'<strong>{len(entry)}</strong>' if entry else '<em>&mdash;</em>'}</div>
<div class="side-stat"><span>{pay_label}</span>{pay_stat}</div>
<div class="side-stat"><span>Getting in</span>{difficulty_badge_html(difficulty) or '<em>Not stated</em>'}</div>
{side_cta}
{share_btn}
</div>
{browse_html}
<div class="side-toc"><h2 style="font-family:var(--font-mono);font-size:0.68rem;font-weight:600;letter-spacing:0.12em;text-transform:uppercase;color:var(--body);margin-bottom:9px">On this page</h2>
<ul>{''.join(toc)}</ul></div>
</aside>
</div>

<div class="plat-roles">{roles_html}</div>"""

    meta = trunc_meta(desc, 150) if desc else f"{comp['name']} hires South Africans for remote work."

    # ── FAQPage JSON-LD (Phase 4.1) ──
    # Built from the SAME variables that rendered the blocks above, in THIS
    # function - never re-queried. That is the structural guarantee that the
    # markup cannot claim anything the page does not show (the Rule 6 line).
    # A Q/A pair ships only when its block actually renders: payment and
    # diff_note are conditional in the body, so they are conditional here too.
    faq = [(
        "Can a South African join " + (comp["name"] or "") + "?",
        sa_quote or ("We list no statement from " + (comp["name"] or "")
                     + " about South Africa. Read the sources we checked."),
    )]
    if pay_note:
        faq.append(("What does " + (comp["name"] or "") + " pay?", pay_note))
    else:
        faq.append(("What does " + (comp["name"] or "") + " pay?",
                    "Not published by this company."))
    if payment:
        faq.append(("How do you get paid by " + (comp["name"] or "") + "?", payment))
    if diff_note:
        faq.append(("How hard is it to get into " + (comp["name"] or "") + "?", diff_note))
    # dateModified carries the same date the visible line shows, from the same
    # variable - an answer engine weighting recency on a time-sensitive
    # eligibility claim reads this, and it must not be able to disagree with
    # what the reader sees. Omitted entirely when there is no real date.
    faq_payload = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faq
        ],
    }
    if iso_date(col(comp, "verified_at")):
        faq_payload["dateModified"] = iso_date(col(comp, "verified_at"))
    faq_ld = ld_script(faq_payload)

    return page(f"{comp['name']} — Remote Jobs for South Africans | SA Remote Jobs",
                meta, f"/companies/{slug}/", body,
                extra=ld_extra + faq_ld)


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
        if not jobs:
            # An empty job-grid with a "(0)" heading above it looks broken,
            # not honest - say what's actually true instead. This is the
            # pre-floor template (no platform_category), so none of the
            # sa_accepted/intake_open nuance from build_platform_page applies
            # here - just "you join this" vs "you'd apply, nothing to apply to".
            if kind == "platform":
                return (f'<p style="color:var(--body)"><strong>Nothing open here right now.</strong> '
                        f'{name} is a platform you join, not a queue you wait in &mdash; sign up '
                        f'directly and you will be considered as roles come in.</p>')
            return (f'<p style="color:var(--body)"><strong>No live roles right now.</strong> '
                    f'Check back, or apply directly on their own site.</p>')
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

    # ── This company's jobs by category (Phase 5.3) ── Same chips as a floored
    # platform page, but this template has no sidebar, so they render inline
    # above the roles. VirtuHire (83 roles across 7 categories) and Hire Hangar
    # (69 across 7) are the reason: both are pre-floor, so the sidebar-only
    # version reached neither.
    chip_links = category_chip_links(jobs)
    browse_html = (f'<div style="margin-top:24px"><h2 style="font-size:1.3rem">Browse these roles</h2>'
                   f'<div class="cat-chips" style="margin-top:10px">{chip_links}</div></div>'
                   ) if chip_links else ""

    # If no page-floor, redirect to jobs listing
    if not has_page:
        body = f"""<section class="section"><div class="container">
{company_back_link(comp)}
<h1 style="font-size:2rem;margin-bottom:4px">{name}</h1>
<span style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">{verified_html}<span class="company-card__badge">{kind_badge}</span>
{domain and f'<span style="color:var(--body);font-family:var(--font-mono);font-size:0.85rem">{domain}</span>' or ''}</span>
{referral and f'<div style="margin-top:16px"><a href="{esc(referral)}" class="btn btn--primary" target="_blank" rel="noopener">View on {name} &rarr;</a></div>' or ''}
{browse_html}
<h2 style="font-size:1.3rem;margin-top:24px">Open Roles{f" ({len(jobs)})" if jobs else ""}</h2>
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
{company_back_link(comp)}
<h1 style="font-size:2rem;margin-bottom:4px">{name}</h1>
<span style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">{verified_html}<span class="company-card__badge">{kind_badge}</span>
{domain and f'<span style="color:var(--body);font-family:var(--font-mono);font-size:0.85rem">{domain}</span>' or ''}</span>
<div class="prose" style="margin-top:16px"><p>{esc(desc)}</p></div>

<h2 style="font-size:1.3rem;margin-top:24px">Evidence They Hire South Africans</h2>
{evidence_html or '<p style="color:var(--body)">Evidence pending verification.</p>'}

{payment and f'<div style="margin-top:20px"><h2 style="font-size:1.3rem">How You Get Paid</h2><p style="color:var(--body)">{esc(payment)}</p></div>' or ''}
{salaries and f'<div style="margin-top:20px"><h2 style="font-size:1.3rem">Observed Pay Ranges</h2><p style="color:var(--body)">{", ".join(salaries[:10])}</p></div>' or ''}

{referral and f'<div style="margin-top:24px"><a href="{esc(referral)}" class="btn btn--primary btn--lg" target="_blank" rel="noopener">Apply / Sign Up on {name} &rarr;</a></div>' or ''}
{browse_html}
<h2 style="font-size:1.3rem;margin-top:32px">Open Roles{f" ({len(jobs)})" if jobs else ""}</h2>
{roles_section_html()}
</div></section>"""

    # BreadcrumbList (Phase 4.3) - the SAME helper build_platform_page() uses.
    # This branch shipped without it: 56 of 73 company pages had no breadcrumb
    # because the markup was added to the floored builder only.
    return page(f"{name} — Remote Jobs for South Africans | SA Remote Jobs",
                f"{name} hires South Africans for remote work."
                f"{f' {len(jobs)} open roles.' if jobs else ''} {'Foreign currency pay.' if salaries else ''}",
                f"/companies/{comp['slug']}/", body,
                extra=breadcrumb_ld(company_crumbs(comp)),
                robots="noindex,follow" if thin_company_page(comp, jobs) else None)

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
    "ai-training": ("AI Training Platforms",
                    "You join the platform, not a company. They match you to AI training and "
                    "evaluation work &mdash; paid by the task or by the hour, project to project "
                    "rather than as a job."),
    # ---- Declared but not yet researched (Wellington, 2026-08-23) ----
    # These render as "not checked yet" cards on the hub and have NO page of
    # their own: main() only builds a category that has members, so a card that
    # linked anywhere would 404 - the exact trap Prolific found. They become
    # real the moment a researched platform is filed against one.
    #
    # Named for what you JOIN, per the rule at the top of this file. That is why
    # customer support is "support-platforms" and not "customer-support", which
    # is already a job category at /categories/customer-support/.
    "testing": ("Testing & Research Platforms",
                "You are paid to try things and answer questions &mdash; usability tests, "
                "surveys and research studies, priced per study rather than per hour."),
    "microtask": ("Microtask Platforms",
                  "Short, self-serve tasks you pick up as they appear: search rating, image "
                  "and audio labelling, small verification jobs. Paid per task."),
    "transcription": ("Transcription & Writing Platforms",
                      "You are paid per audio minute or per word to transcribe, caption or "
                      "write. Work is claimed from a queue rather than assigned."),
    "tutoring": ("Tutoring Platforms",
                 "You teach or tutor online, usually setting your own rate and hours. The "
                 "platform brings the students and takes a cut."),
    "support-platforms": ("Support Platforms",
                          "You join a support provider that staffs customer service for other "
                          "companies, working their queues on a shift or a roster."),
    "freelance-marketplaces": ("Freelance Marketplaces",
                               "You list your own services and bid for work. The platform "
                               "handles the contract and the payment, and takes a fee."),
    "developer-platforms": ("Developer Platforms",
                            "Vetted talent networks for engineers. You pass a technical screen "
                            "once, then they match you to longer-term contract roles."),
}

# The one platform category that also owns a job category.
#
# ai-training is named for what you DO, breaking the naming rule at the top of
# this file ("named for what you JOIN, never for what you do"). So it landed on
# the same topic as the ai-data-training JOB category and the two pages competed
# for it - /categories/ai-data-training/ showed nine scraped rows from Lionbridge,
# Volga and Welo Data, none of them the four platforms, while /ai-training/ showed
# the platforms and claimed "0 open roles". The job category now redirects here
# and its roles render underneath the platform cards.
#
# This stays a one-entry map on purpose. The other planned categories - Testing
# and Microtask - have no job-category counterpart and cannot acquire one, because
# CATEGORY_LABELS is a closed list of eight. Do not generalise it until something
# actually needs it.
PLATFORM_CAT_ABSORBS = {"ai-training": "ai-data-training"}
# Reverse lookup: job category -> the platform category that now owns it.
ABSORBED_JOB_CATS = {v: k for k, v in PLATFORM_CAT_ABSORBS.items()}


def platform_card(c, job_count):
    """Card for the category index. Leads with the two things a beginner
    actually needs: how hard it is to get in, and whether there is work now."""
    diff = col(c, "difficulty") or ""
    # Text via the shared roles_label(); this card also serves /agencies/, where
    # members are matched on kind rather than the platform_category floor, and
    # it previously offered Prolific a "Sign-up open" its own page contradicts.
    label = roles_label(c, job_count)
    cls = ("platform-card__stat" if job_count
           else "platform-card__stat platform-card__stat--none")
    roles = f'<span class="{cls}">{label}</span>'
    return f"""<a href="/companies/{c['slug']}/" class="platform-card">
<div class="platform-card__head">{logo_img_html(c['slug'], c['name'], 40)}
<div><h3>{esc(c['name'])}</h3>{difficulty_badge_html(diff)}</div></div>
<p class="platform-card__desc">{esc(excerpt(c['description'] or '', 150))}</p>
<div class="platform-card__foot">{roles}<span class="platform-card__more">View &rarr;</span></div>
</a>"""


def build_platform_category_page(cat_slug, companies, jobs):
    heading, blurb = PLATFORM_CATEGORIES[cat_slug]
    members = [c for c in companies if in_platform_category(c, cat_slug)]
    # Live roles first. Among agencies with none, the ones we have actually
    # researched lead, so a zero-role card that says something sits above a
    # zero-role card that cannot.
    members.sort(key=lambda c: (-(c["job_count"] or 0), not col(c, "platform_category"),
                                (c["name"] or "").lower()))
    counts = {c["slug"]: sum(1 for j in jobs if j["company_slug"] == c["slug"]) for c in members}
    cards = ''.join(platform_card(c, counts[c["slug"]]) for c in members)

    # Roles from the absorbed job category. Selected by job CATEGORY, not by
    # platform membership: these are employers hiring for this kind of work, not
    # the platforms themselves. Counting only members is why this page read
    # "0 open roles" while nine AI jobs sat on a duplicate page.
    absorbed = PLATFORM_CAT_ABSORBS.get(cat_slug)
    cat_jobs = [j for j in jobs if j["category"] == absorbed] if absorbed else []
    # A platform that is also an employer would otherwise be counted twice.
    member_slugs = {c["slug"] for c in members}
    total = sum(counts.values()) + sum(1 for j in cat_jobs if j["company_slug"] not in member_slugs)

    roles_band = ""
    if cat_jobs:
        # Same three helpers the job-category page uses, so the band is
        # indistinguishable from every other job list on the site.
        entry, rest = sort_entry_first(cat_jobs)
        roles_band = '<section class="section section--alt"><div class="container">'
        roles_band += ('<div class="sec-head"><div class="sec-head__text"><h2>Also hiring now</h2>'
                       '<p>Employers with an opening today for this kind of work. The platforms '
                       'above take you on directly; these are individual roles.</p></div></div>')
        if entry:
            roles_band += f"""<div class="cat-band">
<div class="roles__tag"><b>No experience required</b><i>{len(entry)}</i></div>
{rolelist_html(''.join(role_row(x) for x in entry))}</div>"""
        ledger_jobs = rest if entry else cat_jobs
        if ledger_jobs:
            roles_band += f"""<div class="cat-band">
<div class="roles__tag"><b class="is-plain">{"Everything else" if entry else "All roles"}</b><i>{len(ledger_jobs)}</i></div>
<div class="ledger">
<div class="ledger__row ledger__head"><span>Role</span><span>Company</span><span>Level</span><span>Posted</span></div>
{''.join(ledger_row(x, show_pay=True) for x in ledger_jobs)}</div></div>"""
        roles_band += "</div></section>"

    any_open = any(col(c, "intake_open") != 0 for c in members)
    # A category with nothing live isn't missing anything - these are
    # sign-up platforms, not job boards, so "no roles listed today" reads
    # like a gap. Just say whether you can join right now.
    roles_label = (f"{total} open role{'s' if total != 1 else ''}" if total
                   else "sign-up open" if any_open
                   else "registrations closed")
    body = f"""<section class="section"><div class="container">
<p style="margin-bottom:10px"><a href="/platforms/" style="color:var(--brand);font-size:0.9rem">&larr; All platforms</a></p>
<h1 style="font-size:2.1rem;margin-bottom:8px">{heading}</h1>
<p style="color:var(--body);max-width:660px;margin-bottom:26px">{blurb}</p>
<p style="font-family:var(--font-mono);color:var(--body);margin-bottom:20px">{len(members)} platform{'s' if len(members) != 1 else ''} &middot; {roles_label}</p>
<div class="platform-grid">{cards}</div>
</div></section>{roles_band}"""
    # 4.4: the platform cards are the list.
    ld = itemlist_ld(heading, [(c["name"] or "", f"/companies/{c['slug']}/") for c in members])
    # 4.3: mirrors the page's own "All platforms" link above. Added 09-01 -
    # this builder had none while build_category_page() (the /categories/
    # sibling) has had one since Phase 4.3; a live coverage grep found all 8
    # of these pages emitting zero, not a partial-coverage bug.
    ld += breadcrumb_ld([("Home", "/"), ("All platforms", "/platforms/"),
                         (heading, f"/{cat_slug}/")])
    # "X Hiring South Africans" carries the same employer/job-seeker ambiguity
    # that mis-filed /companies/ with Google. "You can join" is the site's own
    # framing and has no employer reading. Feeds the 8 built category pages
    # (support-platforms has no members, so no page); /platforms/ is a separate
    # builder whose title was already job-seeker intent.
    return page(f"{heading} You Can Join From South Africa | SA Remote Jobs",
                f"{len(members)} platform{'s' if len(members) != 1 else ''} South Africans can join "
                f"for this kind of remote work, checked against their own sites.",
                f"/{cat_slug}/", body, extra=ld)


def build_platforms_index(companies, jobs):
    blocks = ""
    pending = ""
    for cat_slug, (heading, blurb) in PLATFORM_CATEGORIES.items():
        members = [c for c in companies if in_platform_category(c, cat_slug)]
        if not members:
            # Declared but not yet researched. Deliberately a div, not a link:
            # main() builds no page for a category with no members, so anything
            # clickable here would 404. Says what is true - we have not checked
            # these yet - rather than implying an empty category is a finished one.
            pending += f"""<div class="cat-card cat-card--pending">
<h3>{heading}</h3><p class="cat-card__desc">{blurb}</p>
<div class="cat-card__count">Not checked yet</div></div>"""
            continue
        # Must match what the category page itself counts, absorbed roles
        # included, or the hub advertises "0 roles" for a page showing nine.
        member_slugs = {c["slug"] for c in members}
        absorbed = PLATFORM_CAT_ABSORBS.get(cat_slug)
        n = sum(1 for j in jobs if j["company_slug"] in member_slugs
                or (absorbed and j["category"] == absorbed))
        platform_word = f"{len(members)} platform{'s' if len(members) != 1 else ''}"
        # These are sign-up platforms, not job boards - a category where none
        # of them currently list a role isn't missing anything, so say just
        # the platform count rather than advertise "0 roles".
        count_text = f"{platform_word} &middot; {n} role{'s' if n != 1 else ''}" if n else platform_word
        blocks += f"""<a href="/{cat_slug}/" class="cat-card">
<h3>{heading}</h3><p class="cat-card__desc">{blurb}</p>
<div class="cat-card__count">{count_text}</div></a>"""

    # Built separately: an f-string cannot nest another triple-quoted f-string.
    pending_section = ""
    if pending:
        pending_section = f"""<div class="pending-head"><h2>Categories we are still checking</h2>
<p>Named, not yet researched. Nothing is listed under one of these until we have read the
platform&rsquo;s own site and can say whether a South African can join, what it pays and how
the money reaches you. An empty shelf beats a guess.</p></div>
<div class="cat-grid cat-grid--pending">{pending}</div>"""

    body = f"""<section class="section"><div class="container">
<h1 style="font-size:2.1rem;margin-bottom:8px">Where South Africans Find Remote Work</h1>
<p style="color:var(--body);max-width:680px;margin-bottom:28px">Every platform here has been checked
against its own site: whether South Africans can join, what it pays, and how the money reaches you.
Pick a category to start.</p>
<div class="cat-grid">{blocks}</div>
{pending_section}
</div></section>"""
    return page("Remote Work Platforms for South Africans | SA Remote Jobs",
                "Browse platforms and agencies that hire South Africans for remote work, by category.",
                "/platforms/", body)


def build_outsourcing_page(companies, jobs):
    """The one employer-facing page on a job-seeker site.

    Built 2026-08-31 on measured demand, not on a hunch. Search Console
    24-28 Aug recorded 20 employer queries ("hire remote staff south africa")
    and DataForSEO then found 17 of those 20 have NO measurable search volume
    in South Africa or the UK - that traffic was rank-tracking tooling, not
    buyers. What IS real sits in different vocabulary:

        south africa outsourcing      300/mo   KD 0
        outsourcing to south africa   300/mo   KD 4
        bpo south africa              220/mo   KD 3-6

    Hence the URL. See seo/findings/queries.md and
    seo/results-employer-2026-08-31.csv for the full measurement.

    RULE 6 DISCIPLINE. Every figure here is rendered from a database column -
    the agency's own description, its live role count. Nothing is asserted
    about what an agency charges, what a client saves, or what a salary
    "should" be, because exactly ONE of the twelve agency records carries a
    client-side price and eleven do not. A comparison table would be eleven
    fabrications and one fact. Do not add per-company prose here: that is the
    guides_content.py failure mode, where hand-written copy bypassed every
    Rule 1/2 gate the pipeline enforces.
    """
    agencies = [c for c in companies if (col(c, "kind") or "") == "agency"]
    counts = {c["slug"]: sum(1 for j in jobs if j["company_slug"] == c["slug"])
              for c in agencies}
    # Agencies actually placing people lead; among the rest, the ones we have
    # researched sit above the ones we have not.
    agencies.sort(key=lambda c: (-(counts[c["slug"]] or 0),
                                 not col(c, "platform_category"),
                                 (c["name"] or "").lower()))
    placing = sum(1 for c in agencies if counts[c["slug"]])
    total_roles = sum(counts.values())

    rows = ""
    for c in agencies:
        n = counts[c["slug"]]
        roles = (f'<span class="platform-card__stat">{n} live role{"s" if n != 1 else ""}</span>'
                 if n else
                 '<span class="platform-card__stat platform-card__stat--none">'
                 'no roles listed today</span>')
        rows += f"""<a href="/companies/{c['slug']}/" class="platform-card">
<div class="platform-card__head">{logo_img_html(c['slug'], c['name'], 40)}
<div><h3>{esc(c['name'])}</h3></div></div>
<p class="platform-card__desc">{esc(excerpt(c['description'] or '', 190))}</p>
<div class="platform-card__foot">{roles}<span class="platform-card__more">View &rarr;</span></div>
</a>"""

    body = f"""<section class="section"><div class="container">
<h1 style="font-size:2.1rem;margin-bottom:8px">Outsourcing to South Africa</h1>
<p style="color:var(--body);max-width:680px;margin-bottom:18px">This site is a
directory for South Africans looking for remote work. This page is the same
information read from the other side: the {len(agencies)} agencies we track that
place South African staff with companies abroad, and what each one is actually
doing right now.</p>
<p style="font-family:var(--font-mono);color:var(--body);margin-bottom:26px">{len(agencies)} agencies
&middot; {placing} with live roles &middot; {total_roles} open role{'s' if total_roles != 1 else ''}</p>
<div class="platform-grid">{rows}</div>
</div></section>

<section class="section section--alt"><div class="container">
<div class="sec-head"><div class="sec-head__text"><h2>What this page does not tell you</h2>
<p>Worth saying plainly, because most pages on this subject imply otherwise.</p></div></div>
<p style="color:var(--body);max-width:680px;margin-bottom:14px">We do not publish
what these agencies charge. One of the {len(agencies)} states a client-side figure
anywhere we can quote it, and eleven do not, so any fee table on this page would
be one fact and eleven guesses. Ask each agency directly.</p>
<p style="color:var(--body);max-width:680px;margin-bottom:14px">We also do not
rank them, take a commission on placements, or run an enquiry form. The role
counts above are what we can verify: postings each agency had open when the site
last rebuilt.</p>
<p style="color:var(--body);max-width:680px">What each agency page does carry is
the evidence we hold on it &mdash; who it places, how people are paid, and the
quote from its own site that we checked. <a href="/companies/">Browse all
companies</a>.</p>
</div></section>"""

    ld = itemlist_ld("Agencies placing South African remote staff",
                     [(c["name"] or "", f"/companies/{c['slug']}/") for c in agencies])
    return page("Outsourcing to South Africa | SA Remote Jobs",
                f"The {len(agencies)} agencies placing South African remote staff with "
                f"companies abroad, and how many roles each has open now. No fees, "
                f"no rankings, no enquiry form.",
                "/outsourcing-to-south-africa/", body, extra=ld)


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
<h1 style="font-size:2rem;margin-bottom:6px">Who hires South Africans for remote work</h1>
<p style="color:var(--body);margin-bottom:28px;max-width:680px">{len(companies)} companies you can apply to from South Africa, paying in foreign currency. Companies we've individually verified sit up top; everything else is sourced automatically and grouped by what kind of listing it is.</p>
{sections_html}
<p style="color:var(--body);font-size:0.92rem;margin-top:34px;padding-top:18px;border-top:1px solid var(--line)">
Hiring rather than job-hunting? <a href="/outsourcing-to-south-africa/">Outsourcing to South Africa</a>
lists the same agencies from the client side.</p>
</div></section>"""
    # 4.4: the directory as a list of its member pages.
    ld = itemlist_ld("Companies hiring South Africans for remote work",
                     [(c["name"] or "", f"/companies/{c['slug']}/") for c in companies[:100]])
    # Title is job-seeker intent by measurement, not preference. Search Console
    # 24-28 Aug: this page took 48 of the site's 53 impressions, and 20 of the
    # 21 queries behind them were employers wanting to hire South Africans
    # ("hire remote staff south africa"), 38 of 48 from the UK. The old title,
    # "Companies Hiring Remote Workers in South Africa", parses both ways and
    # Google took the employer reading. "Companies that hire" is the
    # job-seeker phrasing; "apply to" in the description disambiguates it.
    return page("Companies That Hire South Africans for Remote Work | SA Remote Jobs",
                f"{len(companies)} companies you can apply to from South Africa. "
                f"Foreign currency pay, remote only, each checked against its own site.",
                "/companies/", body, extra=ld)

def build_categories_index(categories):
    # Absorbed slugs are skipped: their page 301s to the platform category that
    # owns the topic, and an index that links to a redirect is a dead click.
    items = ''.join(
        f'<a href="/categories/{s}/" class="cat-card"><h3>{CATEGORY_LABELS[s]}</h3>'
        f'<p class="cat-card__desc">{CATEGORY_BLURBS.get(s, "")}</p>'
        f'<div class="cat-card__count">{categories.get(s, 0)} jobs</div></a>'
        for s in CATEGORY_SLUGS
        if categories.get(s, 0) >= 3 and s not in ABSORBED_JOB_CATS
    )
    body = f"""<section class="section"><div class="container">
<h1 style="font-size:2rem;margin-bottom:6px">Browse by Category</h1>
<p style="color:var(--body);margin-bottom:20px">Find remote jobs for South Africans by role type.</p>
<div class="cat-grid">{items}</div>
</div></section>"""
    # 4.4 + 4.3: the items are the very cards rendered above, and the trail is
    # the two-step one this hub actually sits on. Kept consistent with the
    # individual category pages rather than left as the one gap in the set.
    listed = [s for s in CATEGORY_SLUGS
              if categories.get(s, 0) >= 3 and s not in ABSORBED_JOB_CATS]
    ld = itemlist_ld("Remote job categories open to South Africans",
                     [(CATEGORY_LABELS[s], f"/categories/{s}/") for s in listed])
    ld += breadcrumb_ld([("Home", "/"), ("All categories", "/categories/")])
    return page(f"Remote Job Categories — South Africa | SA Remote Jobs",
                f"Browse remote jobs by category: AI training, software, marketing, finance, design & more.",
                "/categories/", body, extra=ld)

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

# The visible FAQ and its FAQPage schema are generated from THIS ONE list.
# Answers are plain text, never HTML: they are esc()'d into the page and
# passed verbatim into the JSON-LD, so the two can never disagree. Keeping a
# second hand-written copy for the schema is the shape that let a guide's
# prose drift away from the data it claimed to describe.
#
# Every answer here is checked against what the pipeline actually does. Note
# in particular that this page does NOT repeat the /about/ claim that every
# apply link is checked before publishing - the link gate is budgeted and
# cannot promise that, which is why the footer was reworded in August.
SITE_FAQ = [
    ("What is SA Remote Jobs?",
     "A directory of platforms and companies a South African can join to get "
     "remote work paid in foreign currency. Each platform has its own page "
     "explaining who it accepts, what it pays and how you get paid — whether "
     "or not it has roles open today."),
    ("Does it cost anything?",
     "No. There is no paywall, no account to create and no mailing list. You "
     "can use every page on this site without giving us anything."),
    ("Do I apply through this site?",
     "No. Every apply button sends you to the employer's or platform's own "
     "page, and you apply there. We never handle your CV, your details or "
     "your application."),
    ("How do you decide a platform accepts South Africans?",
     "A platform is only listed as accepting South Africans when we can point "
     "to a published statement saying so, quoted word for word from the "
     "source. We do not guess from a job title, and we do not infer it from "
     "the word “remote” — most global boards say “remote” and mean the US or "
     "EU. Platform pages show the sources we checked and the date we checked "
     "them."),
    ("Do all these jobs pay in foreign currency?",
     "Most do, and that is the point of the site. Some pay in rands, and we "
     "list those too when the work is genuinely remote and open to South "
     "Africans — a good rand-paying remote job is still a good job. Each page "
     "tells you which it is."),
    ("How often is this updated?",
     "The site rebuilds every night. New listings are picked up, apply links "
     "are re-checked, and dead ones are retired. Anything we have not seen on "
     "its source for %d days comes down automatically." % JOB_MAX_AGE_DAYS),
    ("Why does a platform page show no open roles?",
     "Because platform pages are not job ads. Most of these platforms let you "
     "sign up and build a profile whenever you like, then match you to work "
     "as it comes in. The page tells you how to join and what to expect; open "
     "roles, where they exist, are a bonus on top."),
    ("Do you vet the employers?",
     "No, and we would rather say so plainly. What we verify is narrower: "
     "that a source published something saying South Africans are eligible, "
     "and that the apply link was working. We do not audit companies, confirm "
     "they pay on time, or guarantee that a listing is still open. Do your "
     "own checks before handing over documents or starting work."),
    ("How do you make money?",
     "Some outbound links carry a referral code, which may earn us a "
     "commission if you sign up. It costs you nothing and never changes what "
     "we list or how we rank it — a platform cannot pay to appear here, and we "
     "do not take a cut of anything you earn."),
    ("Something is wrong — a dead link, or a platform that no longer takes "
     "South Africans.",
     "Tell us at hello@saremotejobs.co.za and we will fix or remove it. "
     "Corrections from people who actually applied are the most useful thing "
     "we get."),
]


def build_faq():
    # The same renderer the guides use, so the site has ONE FAQPage
    # implementation rather than two that can drift apart.
    blocks, ld = faq_block(SITE_FAQ, level=2)
    body = ('<section class="section"><div class="container">'
            '<div class="prose" style="max-width:800px">'
            '<h1 style="font-size:2rem">Frequently asked questions</h1>'
            '%s</div></div></section>' % blocks)
    return page(
        "FAQ | SA Remote Jobs",
        "How SA Remote Jobs verifies which platforms accept South Africans, "
        "what it costs (nothing), and how listings are kept current.",
        "/faq/", body, extra=ld)


def build_terms():
    body = """<section class="section"><div class="container"><div class="prose" style="max-width:800px">
<h1 style="font-size:2rem">Terms &amp; Conditions</h1>
<p class="job-fineprint">Last updated 6 September 2026</p>
<p>By using saremotejobs.co.za you agree to what follows. If you do not, please do not use the site.</p>
<h2 style="font-size:1.15rem">What this site is</h2>
<p>SA Remote Jobs is a directory. We collect and organise publicly available information about platforms and companies that hire remotely and accept South Africans. We are not an employer, a recruiter, an agency or your representative, and we are not party to any agreement you enter into with a platform or employer.</p>
<h2 style="font-size:1.15rem">Free to use</h2>
<p>The site is free for job seekers, provided as-is, with no guarantee that it will be available or uninterrupted. We may change, add or remove any part of it at any time.</p>
<h2 style="font-size:1.15rem">Accuracy</h2>
<p>We work from what platforms and employers publish, and we quote their eligibility statements rather than paraphrase them. Even so, information goes out of date: a platform can close to South Africans, change its rates, or take a role down without telling anyone. We do not warrant that anything here is current, complete or correct, and you should confirm the details on the platform's own site before relying on them.</p>
<h2 style="font-size:1.15rem">No guarantee of work</h2>
<p>Nothing here is an offer of employment or a promise that you will be accepted, hired or paid. Listing a platform is not an endorsement of it.</p>
<h2 style="font-size:1.15rem">Referral links</h2>
<p>Some outbound links carry a referral code that may earn us a commission if you sign up. This costs you nothing, and it does not influence what we list, what we say about it, or the order things appear in. Payment cannot buy a listing on this site.</p>
<h2 style="font-size:1.15rem">Using our content</h2>
<p>The writing, research, structure and design of this site belong to us. You are welcome to link to any page. You may not copy the site or scrape it wholesale to rebuild it elsewhere. Job details and company information originate with the employers and platforms concerned and belong to them.</p>
<h2 style="font-size:1.15rem">Acceptable use</h2>
<p>Do not attempt to disrupt the site, break into it, or hammer it with automated requests.</p>
<h2 style="font-size:1.15rem">Liability</h2>
<p>To the extent the law allows, we are not liable for any loss arising from your use of this site or from your dealings with any platform or employer found through it &mdash; including lost income, unpaid work, or information you choose to give a third party.</p>
<h2 style="font-size:1.15rem">Governing law</h2>
<p>These terms are governed by the laws of the Republic of South Africa.</p>
<h2 style="font-size:1.15rem">Contact</h2>
<p><a href="mailto:hello@saremotejobs.co.za">hello@saremotejobs.co.za</a></p>
</div></div></section>"""
    return page(
        "Terms & Conditions | SA Remote Jobs",
        "The terms covering use of SA Remote Jobs: what the directory is, what "
        "it does not promise, and how referral links work.",
        "/terms/", body)


def build_disclaimer():
    body = """<section class="section"><div class="container"><div class="prose" style="max-width:800px">
<h1 style="font-size:2rem">Disclaimer</h1>
<p class="job-fineprint">Last updated 6 September 2026</p>
<h2 style="font-size:1.15rem">We do not vet employers</h2>
<p>We verify a narrow thing: that a platform or employer has published a statement indicating South Africans are eligible, and that the apply link worked when we last checked it. We do not investigate whether a company treats people well, pays on time, or is what it claims to be. Listing here is not a character reference.</p>
<h2 style="font-size:1.15rem">Check before you commit</h2>
<p>Before sending identity documents, signing anything, or starting unpaid work, look the company up independently. Search its name alongside words like &ldquo;review&rdquo; and &ldquo;scam&rdquo;, find out where it is registered, and see whether anyone else has worked for it.</p>
<h2 style="font-size:1.15rem">Money going the wrong way</h2>
<p>Be careful with anyone who wants money from you before you have earned any. A fee to be considered, to be &ldquo;verified&rdquo;, to receive training you did not ask for, or to release wages you have already worked for is the clearest warning sign there is.</p>
<p>A platform taking a percentage of what you have already been paid is a different thing and is entirely ordinary &mdash; that is how most freelance marketplaces work. Some legitimate platforms also sell credits to bid on work. The distinction that matters is whether money leaves your pocket before any work has come in.</p>
<h2 style="font-size:1.15rem">Pay figures</h2>
<p>Rates shown here are what the platform or employer published at the time we recorded them. They are not offers, they are frequently ranges, and actual pay depends on the work, your experience and the client. Currency conversions move daily. Treat every figure as an indication, not a promise.</p>
<h2 style="font-size:1.15rem">Eligibility can change</h2>
<p>A platform open to South Africans today can close tomorrow, often without an announcement. Our platform pages show the date we last checked and the sources we checked against, so you can see how fresh that finding is and confirm it yourself.</p>
<h2 style="font-size:1.15rem">Not professional advice</h2>
<p>Nothing on this site is legal, financial, tax or immigration advice. Working for a foreign company from South Africa has tax and regulatory implications, and how you are classified &mdash; employee, contractor, freelancer &mdash; affects them. Speak to a qualified professional about your own situation.</p>
<h2 style="font-size:1.15rem">Referral links</h2>
<p>Some outbound links carry a referral code that may earn us a commission at no cost to you. It does not affect what we list or what we say about it.</p>
<h2 style="font-size:1.15rem">Report a problem</h2>
<p>If something here is wrong, or a platform has treated you badly, tell us at <a href="mailto:hello@saremotejobs.co.za">hello@saremotejobs.co.za</a>. We would rather remove a listing than leave a bad one up.</p>
</div></div></section>"""
    return page(
        "Disclaimer | SA Remote Jobs",
        "What SA Remote Jobs does and does not verify, how to spot a job scam, "
        "and why pay figures here are indications rather than offers.",
        "/disclaimer/", body)


def build_contact():
    body = """<section class="section"><div class="container"><div class="prose" style="max-width:800px">
<h1 style="font-size:2rem">Contact</h1>
<p>One address reaches us, and a person reads it: <a href="mailto:hello@saremotejobs.co.za">hello@saremotejobs.co.za</a></p>
<h2 style="font-size:1.15rem">Reporting a problem with a listing</h2>
<p>This is the most useful mail we get. If an apply link is dead, a platform has stopped accepting South Africans, or something we have written about a platform is wrong, tell us and we will fix or remove it. If you applied yourself and it went badly, say so &mdash; we would rather pull a listing than leave a bad one up.</p>
<h2 style="font-size:1.15rem">Employers and platforms</h2>
<p>If you hire South Africans remotely and are not listed here, write to us with a link to the page on your own site that states who is eligible. We publish eligibility only when we can quote a published statement, so that page is the thing we need.</p>
<h2 style="font-size:1.15rem">Corrections and data requests</h2>
<p>Requests to see, correct or delete personal information go to the same address. See our <a href="/privacy/">Privacy Policy</a> for what we hold, which is very little.</p>
<h2 style="font-size:1.15rem">What we cannot do</h2>
<p>We are a directory, not a recruiter. We cannot pass your CV to an employer, put in a word for you, check on an application, or tell you why one was rejected &mdash; we have no relationship with the companies listed and no access to their systems. Applications are made on their sites and handled entirely by them.</p>
</div></div></section>"""
    return page(
        "Contact | SA Remote Jobs",
        "How to reach SA Remote Jobs: report a dead link or a platform that "
        "has closed to South Africans, or ask about your data.",
        "/contact/", body)


def build_privacy():
    # Every claim here is checked against what the site actually does: no
    # accounts, no forms, no CV uploads, no browser storage in main.js. If
    # that changes - or GA4_MEASUREMENT_ID / CF_ANALYTICS_TOKEN / the Google
    # Fonts link change - this page must change with it.
    body = """<section class="section"><div class="container"><div class="prose" style="max-width:800px">
<h1 style="font-size:2rem">Privacy Policy</h1>
<p class="job-fineprint">Last updated 20 September 2026</p>
<h2 style="font-size:1.15rem">Who is responsible</h2>
<p>SA Remote Jobs (saremotejobs.co.za) is run by Wellington Phiri, who is the responsible party for personal information processed through this site under the Protection of Personal Information Act, 2013 (POPIA), and its Information Officer. Contact: <a href="mailto:hello@saremotejobs.co.za">hello@saremotejobs.co.za</a>.</p>
<h2 style="font-size:1.15rem">What we do not collect</h2>
<p>There are no accounts, sign-ups, application forms or CV uploads on this site. When you apply for a job or join a platform, you do it on that company&rsquo;s own site, under its own privacy policy &mdash; we never see what you send them.</p>
<h2 style="font-size:1.15rem">Visitor analytics</h2>
<p>We use two analytics services to understand how the site is used: which pages are read, how people arrive, and which listings get clicked.</p>
<ul>
<li><strong>Google Analytics 4</strong> (Google LLC). It sets first-party cookies (named <code>_ga</code> and <code>_ga_&hellip;</code>) that recognise a returning browser, and records the pages you view, the site that referred you, your device and browser type, and an approximate location derived from your IP address. When you click an &ldquo;Apply&rdquo; button, we record which listing and which company you were sent to. Google states that Google Analytics 4 does not log or store IP addresses. We keep this data for up to 14 months and do not use it for advertising.</li>
<li><strong>Cloudflare Web Analytics</strong> (Cloudflare, Inc.). It counts page views without cookies and without identifying individual visitors.</li>
</ul>
<p>You can block or delete cookies in your browser settings, or install Google&rsquo;s <a href="https://tools.google.com/dlpage/gaoptout" rel="noopener">Analytics opt-out add-on</a>. The site works the same either way.</p>
<h2 style="font-size:1.15rem">Hosting and fonts</h2>
<p>The site is served by Cloudflare, which processes your IP address to deliver pages and protect the site from abuse. Fonts are loaded from Google Fonts, so your browser sends its IP address to Google when a page loads.</p>
<h2 style="font-size:1.15rem">If you email us</h2>
<p>We keep your email address and message only for as long as we need to answer you or act on what you reported, and we do not add you to any mailing list.</p>
<h2 style="font-size:1.15rem">Information leaving South Africa</h2>
<p>Google and Cloudflare process data on servers outside South Africa. We rely on their published data-protection terms for that processing.</p>
<h2 style="font-size:1.15rem">Your rights</h2>
<p>You may ask what personal information we hold about you, and ask us to correct or delete it, by writing to <a href="mailto:hello@saremotejobs.co.za">hello@saremotejobs.co.za</a>. If you are not satisfied with our response, you can complain to the <a href="https://inforegulator.org.za/" rel="noopener">Information Regulator</a>.</p>
<h2 style="font-size:1.15rem">Other sites</h2>
<p>Listings link to employers and platforms we do not control. Their privacy practices are their own; read their policies before you share anything with them.</p>
<h2 style="font-size:1.15rem">Changes</h2>
<p>If what we collect changes, this page changes with it and the date at the top moves.</p>
</div></div></section>"""
    return page(
        "Privacy Policy | SA Remote Jobs",
        "What SA Remote Jobs collects (very little), the analytics it uses, "
        "and how to ask about or delete your information under POPIA.",
        "/privacy/", body)


def build_static(slug, title, content):
    body = f'<section class="section"><div class="container"><div class="prose" style="max-width:800px">{content}</div></div></section>'
    return page(f"{title} | SA Remote Jobs", f"{title} — SA Remote Jobs", f"/{slug}/", body)

GUIDE_TOKEN_RE = re.compile(r"\{\{(\w+)\}\}")


def compute_guide_tokens(jobs, companies, cat_dist):
    """Every number a guide names about the board itself, computed here from
    the same jobs/companies/cat_dist this build already loaded - nothing is
    queried twice, nothing is typed.

    This exists because a guide's numbers used to be typed once and never
    touched again. The 2026-08-24 rewrite fixed a fabricated figure and
    still shipped "830 listings" as a hand-written snapshot; the very next
    day the DB read 821 locally and 836 live, and plan.md flagged it as
    already drifting. A typed number cannot help but go stale between one
    session and the next - it has no way to hear about a night's scrape.
    A computed one cannot go stale; it is read fresh on every build.
    """
    total = len(jobs)
    with_pay = [j for j in jobs if j["salary_min"] and j["salary_currency"]]
    now = datetime.now()
    tokens = {
        "total_published": str(total),
        "with_pay_count": str(len(with_pay)),
        "without_pay_count": str(total - len(with_pay)),
        # Portable day-of-month with no leading zero - %-d is glibc-only and
        # %#d is the Windows equivalent; this runs on both (Windows Task
        # Scheduler is the pipeline's backup runner).
        "build_date_long": "%d %s %d" % (now.day, now.strftime("%B"), now.year),
    }
    for slug in CATEGORY_SLUGS:
        tokens["cat_%s" % slug.replace("-", "_")] = str(cat_dist.get(slug, 0))
    company_counts = {}
    for j in jobs:
        company_counts[j["company_slug"]] = company_counts.get(j["company_slug"], 0) + 1
    for comp in companies:
        tokens["company_jobs_%s" % comp["slug"].replace("-", "_")] = str(
            company_counts.get(comp["slug"], 0))

    # Dominant pay buckets across the whole board, not one platform - same
    # percentile method as pay_buckets()/pctile() on a platform page, so a
    # reader comparing this guide to a company page sees the same kind of
    # number computed the same way.
    usd_mo = [j["salary_min"] for j in with_pay
              if j["salary_currency"] == "USD" and j["salary_period"] == "mo"]
    zar_mo = [j["salary_min"] for j in with_pay
              if j["salary_currency"] == "ZAR" and j["salary_period"] == "mo"]
    if usd_mo:
        tokens["usd_mo_count"] = str(len(usd_mo))
        tokens["usd_mo_median"] = "{:,.0f}".format(pctile(usd_mo, 0.5))
        tokens["usd_mo_p10"] = "{:,.0f}".format(pctile(usd_mo, 0.1))
        tokens["usd_mo_p90"] = "{:,.0f}".format(pctile(usd_mo, 0.9))
        tokens["usd_mo_max"] = "{:,.0f}".format(max(usd_mo))
    if zar_mo:
        tokens["zar_mo_count"] = str(len(zar_mo))
        tokens["zar_mo_min"] = "{:,.0f}".format(min(zar_mo))
        tokens["zar_mo_max"] = "{:,.0f}".format(max(zar_mo))
        tokens["zar_mo_median"] = "{:,.0f}".format(pctile(zar_mo, 0.5))

    # ── Wave 1 money-cluster tokens ──────────────────────────────────────
    # Which currency the board actually pays in. Rand pay is allowed here and
    # the site says so; these let a guide state the split instead of implying
    # everything is dollars.
    by_cur = {}
    for j in with_pay:
        by_cur[j["salary_currency"]] = by_cur.get(j["salary_currency"], 0) + 1
    tokens["pay_usd_count"] = str(by_cur.get("USD", 0))
    tokens["pay_zar_count"] = str(by_cur.get("ZAR", 0))
    tokens["pay_other_count"] = str(
        sum(n for c, n in by_cur.items() if c not in ("USD", "ZAR")))

    # The researched platform set: a company is only counted here if it holds
    # a verbatim published eligibility quote, which is the same bar Rule 1
    # sets for naming one in prose. Counting every row in `companies` would
    # quietly include the ~300 that were never researched at all.
    researched = [c for c in companies if (col(c, "sa_quote") or "").strip()]
    tokens["platforms_researched"] = str(len(researched))
    with_rails = [c for c in researched
                  if (col(c, "payment_methods") or "").strip()]
    tokens["platforms_with_payment_methods"] = str(len(with_rails))

    def _rail(*words):
        # Whole-word matching, done by tokenising rather than with a word-boundary 
        # regex: "wise" must not match "otherwise" or "likewise", and a
        # payment-rail count that quietly counts prose is exactly the kind of
        # number that reads plausible and is wrong. Written without escapes
        # on purpose - the first version of this line shipped a literal
        # backspace byte where a word-boundary escape was intended and silently counted zero.
        n = 0
        for c in with_rails:
            text = (col(c, "payment_methods") or "").lower()
            padded = " " + " ".join(re.findall("[a-z0-9]+", text)) + " "
            if any((" " + w + " ") in padded for w in words):
                n += 1
        return str(n)

    tokens["platforms_paypal"] = _rail("paypal")
    tokens["platforms_payoneer"] = _rail("payoneer")
    tokens["platforms_wise"] = _rail("wise")
    # Deel is deliberately counted alongside the rails but described
    # in the guide as something else: it is a contracting and payroll
    # layer, not a way money moves. Counting it here and explaining
    # the difference in prose beats leaving a reader to assume the
    # platform "pays through Deel" the way it pays through PayPal.
    tokens["platforms_deel"] = _rail("deel")
    tokens["platforms_bank_transfer"] = _rail("bank transfer", "bank deposit",
                                              "direct deposit", "eft")

    return tokens


def render_guide_tokens(text, tokens):
    """Substitute {{token}} against computed values. A token this function
    cannot resolve is a Rule 4 stub - guides_content.py referenced a stat
    compute_guide_tokens() does not produce - and fails the build instead of
    shipping literal brace text to a reader."""
    def sub(m):
        key = m.group(1)
        if key not in tokens:
            raise SystemExit(
                "Guide token {{%s}} has no computed value. Add it to "
                "compute_guide_tokens() or fix the token name in "
                "guides_content.py - never ship literal {{%s}} to a reader."
                % (key, key))
        return tokens[key]
    return GUIDE_TOKEN_RE.sub(sub, text)


def guide_posts_rendered(jobs, companies, cat_dist):
    """The one place a guide's title/excerpt/body/FAQ is read for rendering.
    Every call site (home, the guides index, an individual guide page) goes
    through this, so there is no path left that can render a guide without
    its tokens substituted - FAQ answers included, since an answer quoting a
    board-wide count has exactly the same way of going stale as the body."""
    tokens = compute_guide_tokens(jobs, companies, cat_dist)
    def rendered(p):
        return dict(
            p,
            title=render_guide_tokens(p["title"], tokens),
            excerpt=render_guide_tokens(p["excerpt"], tokens),
            body=render_guide_tokens(p["body"], tokens),
            faqs=[(render_guide_tokens(q, tokens),
                   render_guide_tokens(ans, tokens))
                  for q, ans in (p.get("faqs") or [])],
        )
    return [rendered(p) for p in guides_content.get_posts()]


GUIDE_HREF_RE = re.compile(r'href="(/[^"#?]*)', re.I)


def validate_guide_refs(guide_posts, companies, pages):
    """Two gates on hand-written guide prose, run against the built output.

    Guide bodies are raw HTML strings, so every internal link in one is typed
    by hand and nothing re-checks it afterwards. This is also the one place
    the pipeline's evidence rules do not reach: Rule 1 is enforced by the
    normaliser for job rows, but a sentence in a guide bypasses all of it.
    That is not hypothetical - two live guides once named seven platforms
    with no eligibility evidence in the database at all, and invented a
    "$50-$200 per hour" range for micro1 whose 26 rows carry no pay figure.

    Gate 1: every internal link resolves to a page this build actually wrote.
    Gate 2: every /companies/<slug>/ a guide links to holds a verbatim
            sa_quote - the same bar Rule 1 sets for naming a platform in
            prose. A company with no quote is one nobody researched, and a
            guide pointing a reader at it is making a claim the site cannot
            back.

    Fails the build. A broken guide link is cheap to fix now and invisible
    once it is live."""
    built = set()
    for path in pages:
        if path.endswith("/index.html"):
            built.add("/" + path[:-len("index.html")])
        elif path == "404.html":
            built.add("/404.html")
    quotes = {c["slug"]: (col(c, "sa_quote") or "").strip() for c in companies}

    problems = []
    for post in guide_posts:
        where = "/guides/%s/" % post["slug"]
        for href in GUIDE_HREF_RE.findall(post["body"]):
            target = href if href.endswith("/") else href + "/"
            if target not in built:
                problems.append(
                    "%s links to %s, which this build does not write."
                    % (where, href))
                continue
            m = re.match(r"^/companies/([^/]+)/$", target)
            if m:
                slug = m.group(1)
                if not quotes.get(slug):
                    problems.append(
                        "%s links to /companies/%s/, which holds no verbatim "
                        "sa_quote. Rule 1: if you cannot quote it, do not "
                        "point a reader at it as though we checked it."
                        % (where, slug))
    if problems:
        raise SystemExit(
            "Guide reference check failed:\n  - " + "\n  - ".join(problems))
    return True



def build_guides_index(posts):
    def card(p):
        return f"""<a href="/guides/{p['slug']}/" class="guide-card">
<div class="guide-card__date">{long_date(p['date']) or esc(p['date'])}</div>
<h3 class="guide-card__title">{esc(p['title'])}</h3>
<p class="guide-card__excerpt">{esc(p['excerpt'])}</p>
<div class="guide-card__more">Read &rarr;</div>
</a>"""

    # Grouped by section, in guides_content.SECTION_ORDER. One flat grid of
    # newest-first cards stops working well before this section is finished -
    # at twenty-odd posts the fourth-oldest is simply never seen. Sections are
    # editorial and deliberately NOT the same field as "topic", which has to
    # keep matching a companies.platform_category value for job-page linking.
    groups = []
    for section in guides_content.SECTION_ORDER:
        in_section = [p for p in posts if p.get("section") == section]
        if in_section:
            groups.append((section, in_section))
    # A post whose section is unknown cannot happen (validate() rejects it),
    # but if one ever did, showing it beats silently dropping it.
    placed = {p["slug"] for _s, ps in groups for p in ps}
    orphans = [p for p in posts if p["slug"] not in placed]
    if orphans:
        groups.append(("More guides", orphans))

    if len(groups) > 1:
        sections_html = "".join(
            '<h2 class="guide-section__title">%s</h2><div class="guide-grid">%s</div>'
            % (esc(name), "".join(card(p) for p in ps))
            for name, ps in groups)
    else:
        sections_html = '<div class="guide-grid">%s</div>' % "".join(
            card(p) for _n, ps in groups for p in ps)

    body = f"""<section class="section"><div class="container">
<h1 style="font-size:2rem;margin-bottom:6px">Guides</h1>
<p style="color:var(--body);margin-bottom:28px">How remote work actually works for South Africans &mdash; eligibility, pay and platforms, verified.</p>
{sections_html}
</div></section>"""
    # 4.4 + 4.3: the index emitted no JSON-LD of any kind until 2026-09-06.
    # The ItemList items are the very cards rendered above, in the same order.
    ld = itemlist_ld("Guides", [(p["title"], "/guides/%s/" % p["slug"])
                                for _n, ps in groups for p in ps])
    ld += breadcrumb_ld([("Home", "/"), ("Guides", "/guides/")])
    return page("Guides — Remote Work for South Africans | SA Remote Jobs",
                "Practical guides on remote work for South Africans: which platforms accept SA applicants, what pay is real, and how it works.",
                "/guides/", body, extra=ld)

def build_guide_page(post):
    faq_html, faq_ld = faq_block(post.get("faqs") or [],
                                 heading="Common questions", level=3)

    # Published, and separately when a human last checked the post against
    # its sources. "updated" is optional and hand-written; it is NOT derived
    # from a file mtime, a git date or the build clock. Three date columns in
    # this codebase have already shipped as "when a script last ran" while
    # claiming to mean "when this last changed", so an absent updated date
    # renders nothing and emits no dateModified rather than guessing.
    published = long_date(post["date"])
    updated = long_date(post.get("updated"))
    dateline = "Published %s" % published if published else ""
    if updated and updated != published:
        dateline += " &middot; checked again on %s" % updated

    body = f"""<section class="section"><div class="container" style="max-width:800px">
<p style="margin-bottom:8px"><a href="/guides/" style="color:var(--brand);font-size:0.9rem">&larr; All guides</a></p>
<h1 style="font-size:2rem;margin-bottom:4px">{esc(post['title'])}</h1>
<p class="job-fineprint" style="margin-bottom:24px">{dateline}</p>
<div class="prose" style="max-width:100%">{post['body']}{faq_html}</div>
</div></section>"""
    # NOT esc()'d: page() escapes the title itself. The esc() that used to be
    # here double-escaped, and would have rendered the first guide title
    # containing an "&" as "&amp;amp;" in the tab and the share card.
    blog = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post["title"],
        "description": post["excerpt"],
        "datePublished": iso_date(post["date"]),
        "url": SITE["domain"] + "/guides/%s/" % post["slug"],
        "author": {"@type": "Organization", "name": SITE["name"],
                   "url": SITE["domain"]},
        "publisher": {"@type": "Organization", "name": SITE["name"],
                      "url": SITE["domain"],
                      "logo": {"@type": "ImageObject",
                               "url": SITE["domain"] + "/assets/icon-512.png"}},
    }
    if iso_date(post.get("updated")):
        blog["dateModified"] = iso_date(post["updated"])
    ld = ld_script(blog)
    ld += faq_ld
    # 4.3: mirrors the page's own "All guides" link above. Added 09-01 - a
    # live coverage grep found all 4 guide pages emitting no BreadcrumbList
    # at all, a page type never wired up rather than a partial-coverage bug.
    ld += breadcrumb_ld([("Home", "/"), ("Guides", "/guides/"),
                         (post["title"], "/guides/%s/" % post["slug"])])
    # trunc_meta, not the raw excerpt: all four live guides were shipping
    # descriptions of 171-237 characters into a ~155 character window, so
    # Google truncated every one of them mid-sentence. The helper existed for
    # exactly this and this call site simply never used it.
    return page(f"{post['title']} | SA Remote Jobs Guides",
                trunc_meta(post['excerpt']),
                f"/guides/{post['slug']}/", body,
                extra=ld, og_type="article")

def build_sitemap(slugs):
    """slugs is (path, priority, lastmod).

    lastmod is the real date the underlying content last changed - for a job,
    jobs.content_changed_at, which only moves when the row's normalised values
    differ from what was stored; for a company/category page, the newest such
    date among the things it lists, plus when something last left it. Callers
    compute all of that (see the block above the page build in main); this
    function only ever writes what it is given.

    It is worth knowing what this replaced, because the first attempt at the
    fix looked like a fix and was not. Until 2026-08-25 every entry carried
    the build date - 89% of the sitemap claiming a change every night. The
    2026-08-25 fix moved it to jobs.last_seen_at, which mark_seen() stamps
    every night a scraper still sees the posting listed, so 96% of entries
    still carried today. Only a column that means "the content differed" can
    do this job."""
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for slug, prio, lastmod in slugs:
        lines.append(f'  <url><loc>{SITE["domain"]}{slug}</loc><lastmod>{lastmod}</lastmod><priority>{prio}</priority></url>')
    lines.append('</urlset>')
    return '\n'.join(lines)

def build_redirects(job_slugs, old_categories, old_cities):
    """Generate _redirects for Cloudflare Pages — all 301 permanent.

    Retired platform listings deliberately get NO rule here. They were
    unpublished on 2026-08-22 and 301ing them to their platform page cost 78
    rules pointing at URLs that have never been visited - the site has no
    traffic and is not indexed. They 404, which is the correct answer for a
    URL nobody has ever requested.
    """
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
        # Platform categories moved to the top level 2026-08-21, so the old
        # nested URL redirects rather than 404s.
        "/platforms/agencies/          /agencies/",
    ]
    # /platforms/ is BOTH a retired URL and, once a second category is
    # populated, the live browse hub. Emitting the rule unconditionally shadows
    # the hub: Cloudflare answers the redirect and the page never renders. That
    # shipped on 2026-08-23 and took the nav item, the homepage hero CTA and the
    # startbar with it - every one of them points at PLATFORM_BROWSE. Only send
    # /platforms/ away when nothing is being built there.
    if PLATFORM_BROWSE[0] != "/platforms/":
        lines.append("/platforms/                   /agencies/")
    # A job category absorbed by a platform category no longer has a page.
    for job_cat, plat_cat in ABSORBED_JOB_CATS.items():
        lines.append(f"/categories/{job_cat}/     /{plat_cat}/")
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
            # Resolve through an absorption rather than emitting a chain: this
            # rule pointed at /categories/ai-data-training/, which now redirects
            # again. Two hops loses PageRank and Google reports it as an error.
            target = ("/%s/" % ABSORBED_JOB_CATS[new_slug]) if new_slug in ABSORBED_JOB_CATS \
                else "/categories/%s/" % new_slug
            lines.append(f"/category-{old_slug}.html       {target}")
        else:
            lines.append(f"/category-{old_slug}.html       /categories/")
    # City redirects
    for city_slug in old_cities:
        lines.append(f"/city-{city_slug}.html          /categories/")
    # Individual job redirects (old .html → new /)
    for slug in job_slugs:
        lines.append(f"/jobs/{slug}.html           /jobs/{slug}/")
    # Doorway pages. These used to point at /jobs/, which itself redirects to
    # /categories/ - a 301-into-a-301 chain on all 8 of them, found 2026-08-25
    # by checking the deployed _redirects for any target that is also a
    # source. Point at the real destination directly.
    for page in [
        "customer-service", "data-entry-and-admin", "design-and-creative",
        "it-and-development", "marketing-and-sales", "finance-and-accounting",
        "services", "service-areas",
    ]:
        lines.append(f"/{page}.html                  /categories/")
    # Cloudflare defaults an unqualified _redirects line to 302, so despite
    # the docstring every redirect this site has served was temporary. A 302
    # tells Google the old URL is still the canonical one, which means the
    # whole .html-to-directory restructure passed on no link equity and the
    # old URLs stayed indexed. The status code has to be explicit.
    return '\n'.join(l if l.startswith("#") else l.rstrip() + " 301"
                     for l in lines) + '\n'


def build_headers():
    """Cloudflare Pages custom response headers. No _headers file existed
    before 2026-08-25 - every response left security headers to the
    platform default and every static asset served with no cache policy at
    all, so a repeat visitor re-downloaded style.css and main.js on every
    page.

    style.css and main.js are always requested with a ?v=<build timestamp>
    query string (see page()), so caching them as immutable is safe: a
    content change always arrives at a new URL, never the same one. Logos
    and the OG card are not cache-busted and change rarely, so they get a
    short revalidating policy instead. /go/ is the tracked apply redirect -
    caching it would let a stale click get counted against a link that has
    since failed the gate.

    /jobs/* is pinned explicitly because job pages are the only pages this
    site ever DELETES. Cloudflare Pages caches assets per data centre with a
    one-week TTL ("assets have a TTL of one week ... if you do a new deploy,
    the assets could exist in that data center up to one week"), so a page
    removed by a deploy can keep answering 200 from that cache for days. That
    is a ghost listing - the exact thing this site promises not to have. On
    2026-11-14 four pages retired the night before still answered 200 with
    `Cache-Control: public, s-maxage=604800`, `Age:` and `X-Robots-Tag:
    noindex`, while the same path on the pages.dev origin was a clean 404.
    An explicit short s-maxage bounds that to a minute instead of a week. It
    cannot evict a copy already cached - only the TTL can - so a 200 with
    those headers is a cache leftover to wait out, not a build failure.
    """
    return """/*
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: geolocation=(), microphone=(), camera=()

/assets/style.css
  Cache-Control: public, max-age=31536000, immutable

/assets/main.js
  Cache-Control: public, max-age=31536000, immutable

/assets/logos/*
  Cache-Control: public, max-age=86400, must-revalidate

/assets/og-default.jpg
  Cache-Control: public, max-age=86400, must-revalidate

# Job pages are deleted when a posting closes, and Pages' per-data-centre
# asset cache otherwise keeps serving the removed HTML for up to a week.
/jobs/*
  Cache-Control: public, max-age=0, s-maxage=60, must-revalidate

/go/*
  Cache-Control: no-store
"""

# ═══════════════════════ MAIN ═══════════════════════
def evidence_excerpt(evidence, limit=600):
    """Quote the part of the evidence that actually proves the point.

    Some boards list every eligible country alphabetically. Truncating that at
    600 characters produced a page reading "This posting names South Africa
    itself. Here is the line:" followed by a list ending at Ethiopia - the
    reader is promised South Africa and shown text that appears to contradict
    it. Centre the window on the mention instead, and mark both ends so it is
    visibly an extract rather than the whole sentence.
    """
    text = re.sub(r"\s+", " ", (evidence or "").strip())
    if len(text) <= limit:
        return text
    m = (re.search(r"south\s+africa", text, re.I)
         # \b, written so it survives editing: this line shipped a
         # literal backspace byte here, so the africa fallback never
         # matched and long evidence fell through to blunt truncation -
         # the exact thing this function exists to prevent.
         or re.search(r"\bafrica\b", text, re.I))
    if not m:
        return text[:limit].rsplit(" ", 1)[0] + " ..."
    half = limit // 2
    start = max(0, m.start() - half)
    end = min(len(text), m.end() + half)
    out = text[start:end]
    if start:
        out = "... " + out.split(" ", 1)[-1]
    if end < len(text):
        out = out.rsplit(" ", 1)[0] + " ..."
    return out


DEAD_STREAK_TO_UNPUBLISH = 2


def persist_link_verdicts(db, verdicts):
    """Write what the link check actually found, and retire links dead twice.

    One 404 can be a blip - a board mid-deploy, a CDN hiccup, a URL that briefly
    404s on HEAD. Two consecutive confirmed dead verdicts is not a blip. Counting
    the streak is what lets the site unpublish honestly instead of re-checking
    the same corpses every night and quietly rendering 777 of 788 rows.

    Network faults (UNREACHABLE), 429 and 503 are NOT verdicts and reset nothing:
    a throttled board must not be able to age a job out.
    """
    if not verdicts:
        return
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    dead = alive = retired = 0
    for job_id, status in verdicts.items():
        if status in (UNREACHABLE, 429, 503, SKIPPED):
            continue                       # no information; leave the row alone
        if status in (404, 410, 0):
            db.execute("""UPDATE jobs SET link_status=?, link_checked_at=?,
                          link_dead_streak = COALESCE(link_dead_streak,0) + 1
                          WHERE id=?""", (status, stamp, job_id))
            dead += 1
        else:
            db.execute("""UPDATE jobs SET link_status=?, link_checked_at=?,
                          link_dead_streak = 0 WHERE id=?""", (status, stamp, job_id))
            alive += 1
    # retired_at / content_changed_at: a job coming off the site changes every
    # page that listed it, and the per-URL lastmod below cannot see that from
    # the rows it still renders - the row is gone from them. retired_REASON
    # stays NULL; that column records a human decision and drives the 301
    # logic in build_redirects(), which an automatic retirement must not enter.
    cur = db.execute("""UPDATE jobs SET is_published = 0, retired_at = ?,
                        content_changed_at = ?
                        WHERE is_published = 1 AND link_dead_streak >= ?""",
                     (stamp, stamp, DEAD_STREAK_TO_UNPUBLISH))
    retired = cur.rowcount
    db.commit()
    print("  Link verdicts written: %d alive, %d dead" % (alive, dead))
    if retired:
        print("  Unpublished %d job(s) whose apply link has now been dead "
              "%d runs running" % (retired, DEAD_STREAK_TO_UNPUBLISH))


def health_block(db_path):
    """End-of-build health report - what a person needs to see before deploying.

    Reads ingest_runs, not the build's own counters, because the interesting
    failures are upstream: a source that fetched nothing, one the guard held
    back, one no longer being scraped at all. A build cannot detect those by
    looking at the rows it was handed - a collapsed source looks exactly like a
    small source once the DB is loaded.

    Silent about anything healthy. A wall of "ok" trains people to skip it.

    ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
    """
    import sqlite3 as _sq
    from datetime import datetime as _dt, timezone as _tz, timedelta as _td
    try:
        db = _sq.connect("file:%s?mode=ro" % db_path.replace("\\", "/"), uri=True)
    except _sq.OperationalError:
        return
    db.row_factory = _sq.Row
    have = {r[0] for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    if "ingest_runs" not in have:
        db.close()
        return

    latest = {}
    for r in db.execute("""SELECT source, status, fetched, unpublished, note, started_at
                           FROM ingest_runs ORDER BY id ASC"""):
        latest[r["source"]] = r

    problems = []
    for src, r in sorted(latest.items()):
        if r["status"] != "ok":
            problems.append(("%s: %s" % (src, r["status"].upper()),
                             r["note"] or "no note recorded"))
        elif not r["fetched"]:
            problems.append(("%s: fetched 0" % src,
                             "scraper ran and returned nothing"))
        else:
            hist = [x[0] for x in db.execute(
                """SELECT fetched FROM ingest_runs WHERE source=? AND status='ok'
                   ORDER BY id DESC LIMIT 7""", (src,)) if x[0]]
            if len(hist) >= 3:
                hist_sorted = sorted(hist)
                med = hist_sorted[len(hist_sorted) // 2]
                if med and r["fetched"] < med * 0.40:
                    problems.append(
                        ("%s: fetched %d, median %d" % (src, r["fetched"], med),
                         "under 40% of its recent median - check the source"))

    # A source whose last run is old is not failing, it is absent - which no
    # per-run status can report, because no run happened to carry the status.
    stale = []
    cutoff = (_dt.now(_tz.utc) - _td(days=3)).isoformat()
    for src, r in sorted(latest.items()):
        if (r["started_at"] or "") < cutoff:
            stale.append((src, (r["started_at"] or "?")[:10]))

    dead = db.execute("""SELECT COUNT(*) FROM jobs
                         WHERE is_published=1 AND link_status='DEAD'""").fetchone()[0]
    streak = db.execute("""SELECT COUNT(*) FROM jobs
                           WHERE is_published=1 AND COALESCE(link_dead_streak,0) > 0
                        """).fetchone()[0]
    nolink = db.execute("""SELECT COUNT(*) FROM jobs
                           WHERE is_published=1 AND link_status IS NULL""").fetchone()[0]
    ageing = db.execute("""SELECT COUNT(*) FROM jobs WHERE is_published=1
                           AND last_seen_at IS NOT NULL AND last_seen_at < ?""",
                        ((_dt.now(_tz.utc) - _td(days=14)).isoformat(),)).fetchone()[0]
    db.close()

    if not (problems or stale or dead or streak or nolink or ageing):
        print("HEALTH: all sources ok, all published links verified.")
        return

    print("")
    print("HEALTH ---------------------------------------------------------")
    for head, why in problems:
        print("  %-42s %s" % (head, why))
    for src, when in stale:
        print("  %-42s last ingest %s - is it still scheduled?"
              % ("%s: no run in 3 days" % src, when))
    if dead:
        print("  %-42s rendered anyway until a 2nd dead verdict"
              % ("%d published job(s) with a DEAD link" % dead))
    if streak:
        print("  %-42s one more dead verdict unpublishes them"
              % ("%d published job(s) on a dead-link streak" % streak))
    if nolink:
        print("  %-42s built with --skip-links, or never checked"
              % ("%d published job(s) with no link verdict" % nolink))
    if ageing:
        print("  %-42s expire_jobs retires at 21 days"
              % ("%d published job(s) unseen for 14+ days" % ageing))
    print("----------------------------------------------------------------")



def main():
    # ── Load data ──
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row

    jobs = db.execute("""
        SELECT j.*, c.name as company_name, c.slug as company_slug, c.kind as company_kind,
               c.domain as company_domain, c.referral_url, c.description as company_desc,
               c.platform_category as company_platform_category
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
            -- A company that has earned the content floor ALWAYS gets a page.
            -- platform_category is only set when every floor field is present,
            -- so this is the site's own statement that the page stands on its
            -- own without jobs - which is the entire point of a platform page.
            -- Prolific found this: tier B, zero jobs, full floor, and the build
            -- silently wrote no page at all. micro1, Mercor and AfterQuery only
            -- escaped because retired listings happen to point at them.
            OR c.platform_category IS NOT NULL
            OR EXISTS (
            -- A company we 301 retired listings TO must keep its page, or the
            -- redirect lands on a 404. Retiring the 39 platform listings took
            -- all 7 platforms to job_count 0, and without this clause the
            -- build silently dropped every page those redirects point at.
            SELECT 1 FROM jobs jr
            WHERE jr.company_id = c.id AND jr.retired_reason IS NOT NULL)
        ORDER BY job_count DESC
    """).fetchall()

    # Category distribution
    cat_dist = {}
    for j in jobs:
        cat = j["category"]
        if cat and cat in CATEGORY_SLUGS:
            cat_dist[cat] = cat_dist.get(cat, 0) + 1

    # ── Link health gate ──
    # The connection stays OPEN across the gate now. It used to close here, so
    # every verdict the checker produced was thrown away - which is exactly why
    # link_status was NULL on 708 of 788 rows and why the DB count and the live
    # count never agreed.
    #
    # Checking is now BUDGETED rather than exhaustive - see
    # select_links_to_check() for why checking all ~890 every night is what
    # stopped dead Workable links from ever retiring. Jobs not checked this run
    # keep rendering on their last verdict, which is always an alive one.
    verdicts = {}
    to_check, trusted = select_links_to_check(jobs)
    checked_alive = check_links(to_check, verdicts)
    persist_link_verdicts(db, verdicts)

    # Filter the ORIGINAL list rather than concatenating the two buckets:
    # build_home()'s round-robin relies on the query's posted_at DESC ordering
    # being intact (same reason check_links() rebuilds by filtering).
    keep_ids = {j["id"] for j in checked_alive} | {j["id"] for j in trusted}
    jobs = enforce_job_floor([j for j in jobs if j["id"] in keep_ids])

    # When a job last came OFF a listing page. The per-URL lastmod below reads
    # content_changed_at across the jobs a page renders, which by construction
    # cannot see a removal - the removed row is not in that set any more. These
    # two maps are the other half of it. Read here because the connection is
    # about to close, and over ALL retired rows regardless of is_published,
    # since that is exactly the population the rendered set excludes.
    retired_by_company = dict(db.execute("""
        SELECT c.slug, MAX(j.retired_at) FROM jobs j
        JOIN companies c ON c.id = j.company_id
        WHERE j.retired_at IS NOT NULL GROUP BY c.slug""").fetchall())
    retired_by_category = dict(db.execute("""
        SELECT category, MAX(retired_at) FROM jobs
        WHERE retired_at IS NOT NULL AND category IS NOT NULL
        GROUP BY category""").fetchall())

    db.close()

    # ── Clear output directory (fix stale-file bug) ──
    pruned = 0
    if os.path.exists(OUT_DIR):
        # Remove all HTML files but keep .git
        for root, dirs, files in os.walk(OUT_DIR):
            if '.git' in dirs:
                dirs.remove('.git')
            for f in files:
                if (f.endswith('.html') or f.endswith('.xml') or f == '_redirects'
                        or f == '_headers' or f == 'robots.txt'):
                    os.remove(os.path.join(root, f))
        # Deleting the file left the folder. 367 empty jobs/<slug>/ directories
        # had accumulated that way - invisible to git (it does not track empty
        # directories, which is why `git status` read clean while `git clean -nd`
        # listed 519) but enough to make `ls jobs/ | wc -l` disagree with the
        # published count and send an audit chasing phantom stale pages.
        for root, dirs, files in os.walk(OUT_DIR, topdown=False):
            if '.git' in root.split(os.sep):
                continue
            if root == OUT_DIR:
                continue
            try:
                if not os.listdir(root):
                    os.rmdir(root)
                    pruned += 1
            except OSError:
                pass
    print("Cleared old output files%s"
          % (" (+%d empty director%s pruned)" % (pruned, "y" if pruned == 1 else "ies")
             if pruned else ""))

    os.makedirs(OUT_DIR, exist_ok=True)

    # ── Where "browse platforms" points ──
    # Settled before any page renders: nav(), the homepage hero and every job
    # page read PLATFORM_BROWSE. The hub earns a page only once there is more
    # than one category to hub - with one it was a single card standing
    # between the reader and the thing they wanted.
    global PLATFORM_BROWSE
    populated = [cs for cs in PLATFORM_CATEGORIES
                 if any(in_platform_category(c, cs) for c in companies)]
    if len(populated) > 1:
        PLATFORM_BROWSE = ("/platforms/", "Platforms")
    elif populated:
        PLATFORM_BROWSE = ("/%s/" % populated[0],
                           PLATFORM_CATEGORIES[populated[0]][0].split(" &")[0])
    print("Platform browse: %s (%s) | %d populated categor%s"
          % (PLATFORM_BROWSE[0], PLATFORM_BROWSE[1], len(populated),
             "y" if len(populated) == 1 else "ies"))

    # ── Per-URL lastmod, from real data instead of the build clock ──
    # A sitemap that says every URL changed last night, every night, is one
    # Google learns to ignore. This has now been got wrong twice, so the
    # history matters:
    #
    #   until 2026-08-25  every URL stamped with the build date - 89% of the
    #                     sitemap claiming a change on a night it had not.
    #   2026-08-25        switched to jobs.last_seen_at, believing that was
    #                     "the only honest last-changed date a job page has".
    #                     It is not a content date at all: mark_seen() stamps
    #                     it every night a scraper still SEES the posting, so
    #                     1,078 of 1,115 published rows carried yesterday and
    #                     1,228 of 1,275 URLs still said "changed last night".
    #                     The same bug, one column further along.
    #   2026-09-02        jobs.content_changed_at (this) - written by
    #                     normalise_jobs.py only when a row's normalised
    #                     values actually differ from what was stored, and by
    #                     the two retirement paths when a live job comes down.
    #
    # The fallback chain is the honest answer for a row predating the column:
    # we have no record of it changing, so the date it was posted (or, for the
    # 539 published rows with no posted_at, the day this site first saw it) is
    # the most recent change we can actually attest to. Never the build date,
    # which is the claim that started all this.
    #
    # A company/category/platform-category page moves when the newest thing on
    # it moved - or when something LEFT it, which the rendered set cannot show,
    # hence retired_by_*. A company with no jobs at all (258 of them: the
    # hand-researched platform pages) has no job dates to inherit and used to
    # fall through newest([]) straight back to the build date; it now reports
    # when its own row was last touched. platform_pulse.py is not in the
    # nightly pipeline, so those stamps are stable hand edits, not a clock.
    #
    # Hub pages (home, the index pages) aggregate everything below them, so
    # they take the newest date anything they aggregate carries - true when
    # the board moves, and honest when it does not. /about/ and /faq/ are
    # hand-written copy with no tracked edit date and still use the build
    # date: a known, deliberately-scoped-out inaccuracy on 2 URLs.
    build_date = datetime.now().strftime("%Y-%m-%d")
    def job_lastmod(job):
        return (iso_date(col(job, "content_changed_at"))
                or iso_date(col(job, "posted_at"))
                or iso_date(col(job, "first_seen_at"))
                or build_date)
    job_lastmods = {j["id"]: job_lastmod(j) for j in jobs}
    def newest(dates):
        # Drops the Nones a missing verified_at/retired_at leaves behind.
        real = [d for d in dates if d]
        return max(real) if real else build_date
    def company_own_lastmod(comp):
        # When this company's own researched content was last checked - the
        # date for a page whose content is the floor rather than a job feed.
        #
        # THIS USED TO max() OVER updated_at AND WAS THE lastmod BUG ONE TABLE
        # OVER: backfill_platforms.py stamps updated_at with datetime.now() on
        # every nightly pass, so all 37 platform pages claimed the build date
        # and the 13 hubs that aggregate them inherited it - 50 of 1,293 URLs.
        # It escaped the item-1 verification because that test restored a
        # snapshot into a scratch tree and never RAN the stamping script.
        #
        # PRECEDENCE, NOT max(). updated_at is still honest for the 354
        # zero-job companies backfill never touches (measured on the snapshot:
        # a real 2026-08-13..08-31 spread) and is the only date they have. It
        # lies only on the 37 rows backfill rewrites - which are exactly the
        # rows that now carry a hand-written verified_at. So verified_at wins
        # outright where it exists; max() would take the clock straight back.
        # open_roles_checked_at is NULL on all 37 today, kept because it is
        # the right column the day something starts writing it.
        return (iso_date(col(comp, "verified_at"))
                or iso_date(col(comp, "open_roles_checked_at"))
                or iso_date(col(comp, "updated_at")))
    company_lastmod = {
        comp["slug"]: newest([job_lastmods[j["id"]] for j in jobs
                              if j["company_slug"] == comp["slug"]]
                             + [iso_date(retired_by_company.get(comp["slug"])),
                                company_own_lastmod(comp)])
        for comp in companies
    }
    category_lastmod = {
        slug: newest([job_lastmods[j["id"]] for j in jobs if j["category"] == slug]
                     + [iso_date(retired_by_category.get(slug))])
        for slug in CATEGORY_SLUGS
    }
    company_platform_cat = {c["slug"]: col(c, "platform_category") for c in companies}
    # A platform-category page lists COMPANIES, not just their jobs - most of
    # them have no jobs at all - so it takes the newest of its companies own
    # dates too, selected the same way the page selects them.
    platform_cat_lastmod = {
        cat_slug: newest([job_lastmods[j["id"]] for j in jobs
                          if company_platform_cat.get(j["company_slug"]) == cat_slug]
                         + [company_lastmod[c["slug"]] for c in companies
                            if in_platform_category(c, cat_slug)])
        for cat_slug in PLATFORM_CATEGORIES
    }
    # The newest change anywhere on the board, for the hub pages.
    board_lastmod = newest(list(job_lastmods.values())
                           + list(company_lastmod.values()))

    # Guides, with every {{token}} substituted against this same jobs/
    # companies/cat_dist - computed once, used by home, the guides index and
    # every individual guide page, so none of them can render a stale or
    # unsubstituted figure.
    guide_posts = guide_posts_rendered(jobs, companies, cat_dist)

    # ── Build pages ──
    # Slice inventory (Phase 6.1-6.3) is computed once here and read through
    # category_slice_link(), so a card can never link a slice the gate will
    # not build.
    SLICE_INVENTORY.clear()
    SLICE_INVENTORY.update(category_slice_inventory(jobs))

    pages = {}
    # Each hub takes the newest date among the pages it lists, not the build
    # clock. Hand-written pages have no tracked edit date anywhere in the DB, so
    # they carry the date their copy was last edited, typed by hand below and
    # changed when the copy changes. /about/ is the one still on the build clock:
    # nobody recorded when its text was last touched, and back-dating it from a
    # git blame would over-report freshness the same way deriving verified_at
    # from "when did this field last change" did. It stays named in OPEN.
    static_edited = "2026-09-06"  # FAQ, contact, terms, disclaimer written today
    sitemap_slugs = [("/", "1.0", board_lastmod),
                     ("/companies/", "0.9", newest(list(company_lastmod.values()))),
                     ("/categories/", "0.8", newest(list(category_lastmod.values()))),
                     # updated-or-date: a guide re-checked against its sources has
                     # genuinely changed, and its publish date alone can never say so.
                     ("/guides/", "0.8", newest([guide_lastmod(g) for g in guide_posts])),
                     ("/about/", "0.6", build_date),
                     ("/faq/", "0.5", static_edited),
                     ("/contact/", "0.4", static_edited),
                     ("/terms/", "0.3", static_edited),
                     ("/disclaimer/", "0.3", static_edited)]
    # /contact/ dropped 2026-08-25: 0 in-links from any built page, so it was
    # a sitemap entry inviting a crawl of a page nothing on the site ever
    # points at. It still builds and still serves - just not advertised as
    # worth indexing until something links to it.

    # Home
    pages["index.html"] = build_home(jobs, companies, cat_dist, guide_posts)

    # Individual job pages (no /jobs/ index — replaced by company/category browsing)
    # Siblings feed the "More from {company}" block. Grouped once here rather
    # than scanned per job: 788 jobs against 788 would be 620,000 comparisons.
    by_company = {}
    for j in jobs:
        by_company.setdefault(j["company_slug"], []).append(j)
    for group in by_company.values():
        # Two stable passes, because the two keys sort in opposite directions:
        # newest first within each level, entry-level ahead of everything else.
        group.sort(key=lambda x: x["posted_at"] or "", reverse=True)
        group.sort(key=lambda x: x["seniority"] != "Entry")

    for j in jobs:
        slug = j["slug"] or ""
        if slug:
            os.makedirs(os.path.join(OUT_DIR, "jobs", slug), exist_ok=True)
            pages[f"jobs/{slug}/index.html"] = build_job_page(
                j, by_company.get(j["company_slug"], ()), guide_posts)
            sitemap_slugs.append((f"/jobs/{slug}/", "0.7", job_lastmods[j["id"]]))
            # Tracked apply redirect. Deliberately absent from the sitemap.
            os.makedirs(os.path.join(OUT_DIR, "go", slug), exist_ok=True)
            pages[f"go/{slug}/index.html"] = build_go_page(j)

    # Platform categories - the primary browse, at the top level. Company
    # pages keep their existing /companies/{slug}/ URLs so nothing already
    # indexed moves.
    PLATFORM_CAT_POPULATED.update("/%s/" % cs for cs in populated)
    for cat_slug in populated:
        os.makedirs(os.path.join(OUT_DIR, cat_slug), exist_ok=True)
        pages[f"{cat_slug}/index.html"] = build_platform_category_page(cat_slug, companies, jobs)
        sitemap_slugs.append((f"/{cat_slug}/", "0.9", platform_cat_lastmod[cat_slug]))

    if len(populated) > 1:
        os.makedirs(os.path.join(OUT_DIR, "platforms"), exist_ok=True)
        pages["platforms/index.html"] = build_platforms_index(companies, jobs)
        sitemap_slugs.append(("/platforms/", "0.9", newest([platform_cat_lastmod[cs] for cs in populated])))

    # Company pages

    os.makedirs(os.path.join(OUT_DIR, "companies"), exist_ok=True)
    pages["companies/index.html"] = build_companies_index(companies)

    # The employer-facing view of the same agencies. Built on measured demand
    # (see build_outsourcing_page); linked from /companies/ so it is not an
    # orphan, and given its own sitemap entry because on a domain where 28 of
    # 92 sampled URLs are still unknown to Google, discovery is the constraint.
    agency_slugs = [c["slug"] for c in companies if (col(c, "kind") or "") == "agency"]
    if agency_slugs:
        os.makedirs(os.path.join(OUT_DIR, "outsourcing-to-south-africa"), exist_ok=True)
        pages["outsourcing-to-south-africa/index.html"] = build_outsourcing_page(companies, jobs)
        sitemap_slugs.append(("/outsourcing-to-south-africa/", "0.6",
                              newest([company_lastmod[s] for s in agency_slugs
                                      if s in company_lastmod])))
    for comp in companies:
        comp_jobs = [j for j in jobs if j["company_slug"] == comp["slug"]]
        os.makedirs(os.path.join(OUT_DIR, "companies", comp["slug"]), exist_ok=True)
        pages[f"companies/{comp['slug']}/index.html"] = build_company_page(comp, comp_jobs)
        # A thin page is still BUILT and still linked from /companies/ - it is
        # noindex,follow, not gone. It just leaves the sitemap, because
        # submitting a URL we have told Google not to index is a crawl error.
        if thin_company_page(comp, comp_jobs):
            THIN_COMPANY_PAGES.append(comp["slug"])
            continue
        sitemap_slugs.append((f"/companies/{comp['slug']}/", "0.7", company_lastmod[comp["slug"]]))

    # Category pages
    os.makedirs(os.path.join(OUT_DIR, "categories"), exist_ok=True)
    pages["categories/index.html"] = build_categories_index(cat_dist)
    for slug in CATEGORY_SLUGS:
        # An absorbed category has no page of its own - the platform category
        # renders its roles and the URL 301s there. It is left out of the
        # sitemap too: listing a URL that redirects is a crawl error.
        if slug in ABSORBED_JOB_CATS:
            continue
        cat_jobs = [j for j in jobs if j["category"] == slug]
        if cat_jobs:
            os.makedirs(os.path.join(OUT_DIR, "categories", slug), exist_ok=True)
            pages[f"categories/{slug}/index.html"] = build_category_page(slug, cat_jobs)
            sitemap_slugs.append((f"/categories/{slug}/", "0.7", category_lastmod[slug]))
            # Slices (Phase 6.1-6.3): built only when inventory clears the gate,
            # and each parent page links its own slices (5.x) so none are orphans.
            for slice_slug, _sl, pred, _sde in CATEGORY_SLICE_DEFS:
                n = SLICE_INVENTORY.get((slug, slice_slug), 0)
                if n >= SLICE_MIN:
                    slice_jobs = [x for x in cat_jobs if pred(x)]
                    os.makedirs(os.path.join(OUT_DIR, "categories", slug, slice_slug),
                                exist_ok=True)
                    pages[f"categories/{slug}/{slice_slug}/index.html"] = \
                        build_category_slice_page(slug, slice_slug, slice_jobs)
                    sitemap_slugs.append(
                        (f"/categories/{slug}/{slice_slug}/", "0.6",
                         newest([job_lastmods[x["id"]] for x in slice_jobs])))

    # Guides (blog)
    os.makedirs(os.path.join(OUT_DIR, "guides"), exist_ok=True)
    pages["guides/index.html"] = build_guides_index(guide_posts)
    for post in guide_posts:
        os.makedirs(os.path.join(OUT_DIR, "guides", post["slug"]), exist_ok=True)
        pages[f"guides/{post['slug']}/index.html"] = build_guide_page(post)
        sitemap_slugs.append((f"/guides/{post['slug']}/", "0.7", guide_lastmod(post) or build_date))

    # Static pages. Until 2026-09-06 every one of these was built from a single
    # placeholder string - an <h1> and "Contact us at ..." - so /faq/, /contact/,
    # /privacy/, /terms/ and /disclaimer/ all shipped the same eight words of
    # body copy. Only /about/ was overwritten with real content afterwards, which
    # is why the bug survived: the one page anyone opened to check looked fine.
    # Bing Webmaster Tools found it, not us.
    for s in ("about", "faq", "contact", "privacy", "terms", "disclaimer"):
        os.makedirs(os.path.join(OUT_DIR, s), exist_ok=True)

    pages["about/index.html"] = build_about()
    pages["faq/index.html"] = build_faq()
    pages["contact/index.html"] = build_contact()
    pages["terms/index.html"] = build_terms()
    pages["disclaimer/index.html"] = build_disclaimer()

    # Responsible party and Information Officer named by Wellington 2026-09-20
    # (both him). Written when GA4 went in: GA4 sets cookies, so the policy has
    # to say so. Still NOT in the sitemap - a judgement call, add it if wanted.
    pages["privacy/index.html"] = build_privacy()

    # Sitemap
    pages["sitemap.xml"] = build_sitemap(sitemap_slugs)

    # _redirects
    job_slugs = [j["slug"] for j in jobs if j["slug"]]
    old_cities = ["cape-town", "johannesburg", "pretoria", "durban", "stellenbosch", "remote-anywhere"]
    old_cats = CATEGORY_SLUGS
    pages["_redirects"] = build_redirects(job_slugs, old_cats, old_cities)

    # _headers
    pages["_headers"] = build_headers()

    # robots.txt
    # /go/ is the tracked apply redirect. Crawling it would inflate click counts
    # and hand crawlers a pile of thin redirect pages.
    pages["robots.txt"] = (f"User-agent: *\nAllow: /\nDisallow: /go/\n"
                           f"Sitemap: {SITE['domain']}/sitemap.xml\n")

    # IndexNow key file. The protocol requires the key to be fetchable at
    # /<key>.txt with the key as its whole body; ping_indexnow.py checks this
    # URL before it submits anything, because a submission made while the key
    # is missing comes back 202 and is discarded later, at crawl time, with
    # nothing in our log to say so. Written every build rather than by hand:
    # the clear-output step above deletes .html/.xml/_redirects/_headers/
    # robots.txt and would spare a stray .txt, but "survives because nobody
    # listed it" is not a guarantee, and a key file that quietly disappears
    # takes the submissions with it.
    pages[f"{INDEXNOW_KEY}.txt"] = INDEXNOW_KEY

    # 404
    pages["404.html"] = page("Page Not Found | SA Remote Jobs", "Page not found", "/404.html",
        '<section class="section" style="text-align:center"><div class="container"><h1>404</h1><p>Page not found.</p><a href="/" class="btn btn--primary">Go Home</a></div></section>')

    # Hand-written guide prose is the one place the pipeline's evidence
    # gates do not reach. Check it against what this build actually wrote,
    # before anything is written to disk.
    validate_guide_refs(guide_posts, companies, pages)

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
    print(f"  Thin company pages (noindex,follow, out of sitemap): "
          f"{len(THIN_COMPANY_PAGES)}")
    print(f"  Sitemap: {len(sitemap_slugs)} URLs | _redirects: written | _headers: written | robots.txt: written")
    if IMPLAUSIBLE_PAY:
        seen = sorted(set(IMPLAUSIBLE_PAY))
        print("WARNING: %d job(s) have a pay figure too small or large to be "
              "real for their period. Shown as 'Not published' rather than "
              "published wrong. Fix the row, do not relax the check:" % len(seen))
        for slug, title, fig in seen[:10]:
            print("  %-46s %-22s %s" % (title, fig, slug))
    if THIN_JOB_LD:
        seen = sorted(set(THIN_JOB_LD))
        print("WARNING: %d job(s) got NO JobPosting markup at all - description "
              "under 300 chars, which Google can reject outright. Correct to "
              "omit rather than pad the description artificially:" % len(seen))
        for slug, title in seen:
            print("  %-46s %s" % (title, slug))
    if STALE_VALIDTHROUGH:
        by_source = {}
        for source, last_seen, _slug in STALE_VALIDTHROUGH:
            count, oldest = by_source.get(source, (0, last_seen))
            by_source[source] = (count + 1, min(oldest, last_seen))
        print("WARNING: %d published job(s) are past the %d-day window and were "
              "NOT aged out, so a source's scraper is degraded. They ship with "
              "no validThrough rather than an expiry date already in the past. "
              "Check ingest_runs / data/runs.md for the source:"
              % (len(STALE_VALIDTHROUGH), JOB_MAX_AGE_DAYS))
        for source in sorted(by_source, key=lambda k: -by_source[k][0]):
            count, oldest = by_source[source]
            print("  %-28s %4d job(s)   oldest last_seen %s" % (source[:28], count, oldest))
    print(f"Jobs: {len(jobs)} | Companies: {len(companies)} | Categories: {len([s for s in CATEGORY_SLUGS if cat_dist.get(s,0)])}")

    health_block(DB)

if __name__ == "__main__":
    main()
