"""Build a week of Facebook group posts from the curated database.

WHY THIS EXISTS AND WHAT IT DOES NOT DO
Meta removed every API route into Facebook Groups on 2024-04-22 (the
publish_to_groups permission is gone for all apps, including a group's own
admins). Posting into a group by driving a logged-in browser breaks Facebook's
automation terms and would put Wellington's personal profile at risk - the
account the playbook posts from. So this script prepares; a human posts.
It writes, per week:

  social/queue/<monday>/queue.json   every post: text, first comment, card, group
  social/queue/<monday>/queue.md     the same, readable
  social/queue/<monday>/cards/*.png  1080x1080 question cards

Formats come from social/facebook-engagement-notes-2026-09-24.md and
social/facebook-groups-playbook-2026-09-24.md: one job per post, pay in the
headline as a question, link in the FIRST COMMENT never the body, spaced out.

RULE 3 - NOTHING IN A POST IS WRITTEN BY A MODEL. Every job fact is a DB field
or a verbatim line lifted from the posting's own description (hours,
requirements). No hours are converted, no requirement is paraphrased, no FX
rate is invented (jobs.fx_rate is empty). A field that is missing is left out
of the post, not filled in.

WHICH JOBS QUALIFY (all must hold)
  - published, remote, link_status 200 in the snapshot
  - states a pay figure that build_site.pay_is_plausible() accepts
  - seniority Entry, Mid or unset (Senior/Lead/Executive flopped in the groups)
  - Somewhere rows: on Somewhere's LIVE board and NOT isSourcingUnit. On
    2026-09-26 the 09-25 snapshot published 90 flagged talent-pool rows as
    jobs; they are never posted. Matched on the live flag, never the "SU - "
    title (pipeline-traps s3). If the board cannot be fetched, Somewhere is
    left out entirely rather than trusted.
  - the job page on saremotejobs.co.za answers 200 right now
  - not queued in any of the previous 4 weeks

Usage (repo root, with data/jobs.db restored from origin/main's curated.sql -
never the local jobs.db, which is always behind):
  python scripts/dump_db.py --restore
  python scripts/social_queue.py --week 2026-09-28 [--first-week]

--first-week: no posts in other people's groups (the playbook's week 1 is
comment-only there) and adds the one-off welcome + introduce-yourself posts.

ASCII-only prints (cp1252 rule).
"""
import argparse
import html
import json
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_site import pay_is_plausible, CURRENCY_SYMBOL  # one pay rule, not two

DB = ROOT / "data" / "jobs.db"
QUEUE_DIR = ROOT / "social" / "queue"
FONT_DIR = ROOT / "social" / "fonts"
SITE = "https://saremotejobs.co.za"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
SOMEWHERE_API = ("https://salarycalculator.somewheretypingtest.com"
                 "/api/trpc/jobs.getJobs?input=")

# Groups we post in. Verdicts from the 09-24 playbook: the four competitor-run
# groups (SA Jobs, Mzansi Jobs Hub, Jobs No Experience Needed SA, South Africa
# Jobs Hiring Opportunities) are skipped, EARN MONEY ONLINE SA is answer-only.
GROUPS = {
    "own": {"name": "SA Remote Jobs (our group)", "medium": "own_group"},
    "wfh-remote-sa": {"name": "Work from Home Remote Jobs in SA",
                      "medium": "group"},
    "sa-online-business": {"name": "SA Online Business - WFH & Remote Jobs",
                           "medium": "group"},
    "digital-marketing-sa": {"name": "Digital Marketing Jobs - Remote - "
                                     "Freelancers SA", "medium": "group",
                             "categories": {"marketing-content",
                                            "design-creative"}},
    "sa-career-opps": {"name": "South African Career Opportunities",
                       "medium": "group", "no_links": True},
    # Instagram (@saremotejobs, a Business account linked to the Page). Links
    # in captions and comments are not clickable there: a story's link
    # sticker and the profile's bio link are the only ways out.
    "ig-feed": {"name": "Instagram feed", "medium": "feed",
                "source": "instagram"},
    "ig-story": {"name": "Instagram story", "medium": "story",
                 "source": "instagram"},
}

IG_BIO_LINK = SITE + "/?utm_source=instagram&utm_medium=bio&utm_campaign=profile"
IG_TAGS_BASE = ["#remotejobs", "#remotejobssouthafrica", "#workfromhome",
                "#southafricajobs", "#jobsinsa", "#hiring"]
IG_TAGS_CATEGORY = {
    "sales-business-development": "#salesjobs",
    "admin-virtual-assistance": "#virtualassistant",
    "customer-support": "#customerservicejobs",
    "marketing-content": "#digitalmarketingjobs",
    "design-creative": "#graphicdesignjobs",
    "software-it": "#itjobs",
    "finance-accounting": "#accountingjobs",
    "ai-data-training": "#aitrainingjobs",
}
IG_SIZE = {"feed": (1080, 1350), "story": (1080, 1920)}

SENIORITY_OK = {"Entry", "Mid", None}
# Editorial filters for the GROUP audience only - these jobs stay on the site.
# A title demanding a language few South Africans speak (Volga's "English-
# Chinese Background Required" gigs) filled 3 of 6 slots in the first draft
# queue; a sub-$4/hour rate reads as a scam to a group burned by scams.
FOREIGN_LANG = re.compile(r"\b(german|french|chinese|mandarin|cantonese|viet"
                          r"(namese)?|spanish|portuguese|italian|dutch|"
                          r"japanese|korean|arabic|polish|russian|turkish|"
                          r"thai|hindi|tagalog|swedish|danish|norwegian|"
                          r"finnish|greek|hebrew|czech|hungarian|romanian)\b",
                          re.I)
MIN_USD_HOURLY = 4
COMPANY_CAP = 2          # own-group job slots per company per week
SOMEWHERE_CAP = 4        # Somewhere is ~60% of the paid pool; cap it, not ban it
PERIOD_WORDS = {"mo": "a month", "hr": "an hour", "yr": "a year",
                "wk": "a week", "day": "a day"}
CURRENCY_WORDS = {"USD": "US dollars", "GBP": "British pounds",
                  "EUR": "euros", "ZAR": "rand"}
NO_FEES = "No fees to apply. If anyone asks you to pay to get a job, it's a scam."

# --- Non-job posts. Fixed, human-written, rotated by ISO week. None of them
# states a figure about the site or a platform, so none can go stale or false.
QUESTIONS = [
    {"card": "What's stopping you from landing a remote job?",
     "text": "Honest question 👇\nWhat's the biggest thing stopping you from "
             "landing a remote job right now?\n\nA) No laptop or headset yet\n"
             "B) Internet or power cuts\nC) I don't know where to find real "
             "ones\nD) I got scammed before\n\nTell us below. We read every "
             "answer."},
    {"card": "Which hours could you work from home?",
     "text": "Quick one 👇\nIf you got a remote job with an overseas company, "
             "which hours could you actually work?\n\nA) Normal SA office "
             "hours (UK clients)\nB) Afternoon to late night (US East Coast "
             "clients)\nC) Overnight\nD) Any shift, I just need a start\n\n"
             "Comment your letter and why."},
    {"card": "What kind of remote work are you looking for?",
     "text": "Help us post the right jobs 👇\nWhat kind of remote work are "
             "you looking for?\n\nA) Admin / virtual assistant\nB) Customer "
             "support (chat, email, calls)\nC) Sales / appointment setting\n"
             "D) Something else, tell us what\n\nComment below."},
    {"card": "Your best tip for a first remote job?",
     "text": "For everyone still looking 👇\nIf you've worked remotely "
             "before: what's ONE tip you'd give someone applying for their "
             "first remote job?\n\nCV, interviews, equipment, time zones, "
             "anything. Drop it in the comments so others can learn."},
    {"card": "Paid in dollars: how would you want it?",
     "text": "Question for the group 👇\nIf a remote job paid you in US "
             "dollars, how would you want to receive it?\n\nA) Payoneer\n"
             "B) Wise\nC) Straight into my SA bank account\nD) Not sure yet\n\n"
             "Comment your letter. Ask your questions about getting paid "
             "here too."},
    {"card": "Ever been asked to pay for a 'job'?",
     "text": "Be honest 👇\nHave you ever been asked to PAY to get a job? A "
             "'registration fee', 'training kit', 'starter pack'?\n\nShare "
             "what happened (no names needed) so others can spot it next "
             "time."},
]

SCAM_CHECKS = [
    {"card": "3 checks before you apply for any remote job",
     "text": "Before you apply for any \"remote job\" this week, 3 quick "
             "checks 👇\n\n1. You never pay to get a job. No \"registration "
             "fee\", \"training fee\" or \"starter kit\".\n2. Google the "
             "company name + \"careers\". The job should be on their own "
             "website or a real hiring site (Greenhouse, Lever, Workable, "
             "LinkedIn).\n3. A real company doesn't interview you only on "
             "WhatsApp or Telegram.\n\nSave this, and share it with someone "
             "who's job hunting 🙏"},
    {"card": "Red flags in a 'remote job' message",
     "text": "Red flags in a \"remote job\" message 🚩\n\n- They found YOU, "
             "and you never applied\n- The whole interview happens on "
             "WhatsApp or Telegram\n- They want you to buy equipment and "
             "\"get refunded later\"\n- Big money for very little work, "
             "starting today\n- They ask for your ID or bank PIN before any "
             "contract\n\nSee two of these? Walk away. Tag someone who needs "
             "to see this."},
    {"card": "What a real remote hiring process looks like",
     "text": "What a real remote hiring process usually looks like 👇\n\n1. "
             "You apply on the company's own site or a real hiring "
             "platform\n2. A short form or a test task\n3. A video interview "
             "with a named person\n4. A written offer or contract before you "
             "start\n\nNobody real skips straight to \"pay R350 for your "
             "training\". If they do, it's not a job."},
    {"card": "Paying to START is the red flag",
     "text": "Getting paid from overseas: what's normal and what's not 👇\n\n"
             "Normal: a freelance platform takes a cut of what you earn, or "
             "Payoneer/Wise charge a fee when you withdraw.\n\nNot normal: "
             "paying anything upfront to be hired, trained or \"activated\".\n"
             "\nPaying to START is the red flag. Paying a fee on money you "
             "already earned is ordinary."},
]

SKILLS_THREAD = {
    "card": "Comment your skill. We'll reply with jobs.",
    "text": "New week, new remote jobs 💼\n\nComment your main skill below "
            "(admin, customer support, sales, design, writing, IT, "
            "bookkeeping...) and we'll reply with remote jobs open to South "
            "Africans that match it.\n\nNo fees, nothing to sign up for."}

WELCOME_POST = {
    "card": "Welcome to SA Remote Jobs",
    "text": "Welcome to SA Remote Jobs 👋\n\nThis group shares remote jobs "
            "that are open to people living in South Africa, one job per "
            "post, with the pay and a link to the employer's own advert.\n\n"
            "Group rules:\n1. No MLM, \"comment INFO\" or \"DM me for an "
            "opportunity\" posts\n2. No crypto, forex or investment offers\n"
            "3. No job that charges a fee to apply, train or start\n4. One "
            "job per post, with the real company or agency named\n5. Be kind. "
            "Everyone here is trying to get started\n\nPin-worthy: we never "
            "charge anything, and nobody from this group will ever ask you "
            "for money."}

INTRO_THREAD = {
    "card": "Introduce yourself 👋",
    "text": "Introduce yourself 👇\n\nComment with:\n- The work you're "
            "looking for (admin, support, sales, design...)\n- Your "
            "experience, even if it's none yet\n- Your setup: laptop? stable "
            "internet? headset?\n\nIt helps us post jobs that fit this "
            "group, and helps you get noticed."}

GROUP_SETUP = {
    "name": "SA Remote Jobs - Work From Home Jobs for South Africans",
    "privacy": "Public (so posts show up in Facebook search)",
    "link_to_page": "On Facebook, open the SA Remote Jobs Page and create "
                    "the group from there (Page > Groups > Create group), so "
                    "it shows on the Page and you can post as the Page.",
    "description": "Remote jobs open to people living in South Africa, "
                   "shared one job per post with the pay and the link to the "
                   "real advert. Admin, customer support, sales, marketing, "
                   "design and more. Run by saremotejobs.co.za, a free site "
                   "that checks each job is actually open to South Africans. "
                   "We never charge anything, and nobody here will ask you "
                   "for money.",
    "questions": ["What kind of remote work are you looking for?",
                  "Do you have a laptop and stable internet? (Yes / No / "
                  "Working on it)",
                  "Do you agree to the group rules? (No MLM, crypto or "
                  "paid 'opportunities')"],
    "rules": [("No MLM or 'comment INFO' posts",
               "No network marketing, 'DM me for an opportunity' or "
               "email-harvesting posts."),
              ("No crypto, forex or investment offers", ""),
              ("No job that charges a fee",
               "Any post asking members to pay to apply, train or start "
               "is removed."),
              ("One job per post",
               "Name the real company or agency and link its own advert."),
              ("Be kind", "Everyone here is trying to get started.")],
}


# ---------------------------------------------------------------- helpers

def clean_text(raw):
    """Posting HTML -> plain lines. Greenhouse double-encodes, so unescape
    twice (pipeline-traps s1)."""
    t = html.unescape(html.unescape(raw or ""))
    t = re.sub(r"(?i)<li[^>]*>", "\n• ", t)
    t = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</h\d>|<p[^>]*>|</div>", "\n", t)
    t = re.sub(r"<[^>]+>", "", t)
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in t.split("\n")]
    return [ln for ln in lines if ln]


def cut(s, n):
    s = s.strip()
    if len(s) <= n:
        return s
    return s[:n].rsplit(" ", 1)[0].rstrip(",;:-") + "…"


HOURS_RE = re.compile(r"^(working hours[^:]*|work(ing)? schedule|schedule|"
                      r"shift|hours|time ?zone)\s*:\s*(.+)$", re.I)


def verbatim_hours(lines):
    """The advert's own hours line, quoted, or None. Never converted to SA
    time - a wrong conversion is worse than none."""
    for ln in lines:
        m = HOURS_RE.match(ln)
        if m and len(m.group(3)) >= 4:
            return cut(m.group(3), 90)
    return None


# Named zones we will convert, and only when the advert gives BOTH an explicit
# clock range and one of these names. Converted for the post's own date with
# the tz database, so US/UK clock changes are handled rather than assumed.
ZONES = [(r"\b(eastern|EST|EDT|ET)\b", "America/New_York"),
         (r"\b(central|CST|CDT|CT)\b(?!\s*european)", "America/Chicago"),
         (r"\b(mountain|MST|MDT)\b", "America/Denver"),
         (r"\b(pacific|PST|PDT|PT)\b", "America/Los_Angeles"),
         (r"\b(GMT|BST|UK time|London)\b", "Europe/London"),
         (r"\b(CET|CEST|central european)\b", "Europe/Berlin")]
RANGE_RE = re.compile(r"(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m\.?\s*(?:-|–|to)\s*"
                      r"(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m\.?", re.I)


def sa_time(hours, on_day):
    """'15:00–23:00 SA time' for an explicit range in a named zone, else None."""
    if not hours:
        return None
    m = RANGE_RE.search(hours)
    if not m:
        return None
    zone = next((z for pat, z in ZONES if re.search(pat, hours, re.I)), None)
    if not zone:
        return None
    from zoneinfo import ZoneInfo
    src, sa = ZoneInfo(zone), ZoneInfo("Africa/Johannesburg")
    out = []
    for h, mi, ap in ((m.group(1), m.group(2), m.group(3)),
                      (m.group(4), m.group(5), m.group(6))):
        h = int(h) % 12 + (12 if ap.lower() == "p" else 0)
        t = datetime(on_day.year, on_day.month, on_day.day, h, int(mi or 0),
                     tzinfo=src).astimezone(sa)
        out.append(t.strftime("%H:%M"))
    return "%s–%s SA time" % tuple(out)


REQ_HEAD = re.compile(r"(requirements|qualifications|what you('ll| will)? "
                      r"need|must[- ]haves?|who you are|what we're looking "
                      r"for|skills (and|&) experience)\s*:?\s*$", re.I)


def verbatim_requirements(lines, limit=3):
    """Up to 3 bullet lines from under the advert's requirements heading,
    verbatim (trimmed). Empty when the advert has no such section."""
    for i, ln in enumerate(lines):
        if REQ_HEAD.search(ln) and len(ln) < 60:
            out = []
            for nxt in lines[i + 1:i + 15]:
                if nxt.startswith(("•", "-", "*", "–")):
                    item = re.sub(r"\s+:", ":", nxt.lstrip("•-*– ").strip())
                    if len(item) > 3:
                        out.append(short_req(item))
                elif out:
                    break  # the list ended
                if len(out) == limit:
                    break
            if out:
                return out
    return []


def short_req(item, n=150):
    """Keep a requirement verbatim but short: whole item if it fits, else up
    to its first sentence or clause break, else a word-boundary cut."""
    if len(item) <= n:
        return item.rstrip(".")
    for sep in (". ", "; "):  # sentence breaks only: a comma or dash can
        head = item.split(sep)[0]  # sit inside a bracket or a phrase
        if 25 <= len(head) <= n:
            return head.rstrip(".")
    return cut(item, n)


def clean_title(t):
    t = re.sub(r"\s+", " ", t or "").strip()
    t = re.sub(r"[\s\-–|]*\b\d{4,}\s*$", "", t)             # trailing job code
    t = re.sub(r"(?i)\s*[\(\[][^)\]]*(remote|south africa|\bSA\b|latam|job "
               r"code|contract)[^)\]]*[\)\]]", "", t)
    prev = None
    while prev != t:  # "... | Remote | South Africa" has two suffixes
        prev = t
        t = re.sub(r"(?i)\s*[-–|]\s*(remote|south africa|sa)\s*$", "", t)
    return t.strip(" -–|")


def article(title):
    first = title.split()[0].strip("(/") if title.split() else ""
    if first.isupper() and len(first) > 1:      # acronyms: "an SDR", "a VA"
        return "an" if first[0] in "AEFHILMNORSX" else "a"
    return "an" if first[:1].lower() in "aeiou" else "a"


def card_title(t):
    t = clean_title(t)
    if len(t) > 32:
        t = re.split(r"\s[-–|]\s|,|\(", t)[0].strip()
    return t


def money(v):
    if v is None:
        return None
    return "{:,.0f}".format(v) if float(v).is_integer() else "{:,.2f}".format(v)


def pay_phrase(j):
    """('$1,000–$1,500', 'a month') or None. build_site's plausibility rule
    decides, so the post can never print a figure the site refuses to."""
    lo, hi, cur, per = (j["salary_min"], j["salary_max"],
                        j["salary_currency"], j["salary_period"])
    if not lo or not cur or not pay_is_plausible(lo, cur, per):
        return None
    sym = CURRENCY_SYMBOL.get(cur, cur + " ")
    body = sym + money(lo)
    if hi and hi != lo:
        body += "–" + sym + money(hi)
    return body, PERIOD_WORDS.get(per, "")


def utm(url, group, kind, day):
    q = urllib.parse.urlencode({
        "utm_source": GROUPS[group].get("source", "facebook"),
        "utm_medium": GROUPS[group]["medium"],
        "utm_campaign": group, "utm_content": "%s-%s" % (kind, day)})
    return url + ("&" if "?" in url else "?") + q


def http_status(url, follow=True):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,*/*;q=0.8"})
    opener = urllib.request.build_opener() if follow else \
        urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=25) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return None  # unreachable is NOT a verdict (pipeline-traps s4)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def somewhere_live():
    """(live_uids, sourcing_unit_uids) from Somewhere's own board, or None."""
    jobs, cursor = [], 1
    try:
        for _ in range(60):
            payload = {"json": {"query": "", "limit": 100, "cursor": cursor}}
            url = SOMEWHERE_API + urllib.parse.quote(json.dumps(payload))
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            for attempt in range(3):  # the endpoint drops the odd request
                try:
                    with urllib.request.urlopen(req, timeout=40) as r:
                        page = json.load(r)["result"]["data"]["json"]
                    break
                except (urllib.error.URLError, TimeoutError):
                    if attempt == 2:
                        raise
                    time.sleep(5 * (attempt + 1))
            jobs += page.get("jobs") or []
            cursor = page.get("nextCursor")
            if cursor is None:
                break
            time.sleep(0.5)
    except Exception as e:
        print("  WARNING: Somewhere board fetch failed (%s: %s) - Somewhere "
              "left out of this week" % (type(e).__name__, str(e)[:80]))
        return None
    uid = lambda j: str(j.get("slug") or j.get("id"))
    return ({uid(j) for j in jobs},
            {uid(j) for j in jobs if j.get("isSourcingUnit") is True})


def recently_queued(week_start):
    seen = set()
    for d in QUEUE_DIR.glob("*/queue.json"):
        try:
            wk = date.fromisoformat(d.parent.name)
        except ValueError:
            continue
        if week_start - timedelta(days=28) <= wk < week_start:
            for p in json.loads(d.read_text(encoding="utf-8"))["posts"]:
                seen.update(p.get("job_slugs", []))
    return seen


# ---------------------------------------------------------------- pool

def load_pool(db, week_start):
    db.row_factory = sqlite3.Row
    rows = db.execute("""
        SELECT j.*, c.name AS company, c.kind AS company_kind
        FROM jobs j JOIN companies c ON c.id = j.company_id
        WHERE j.is_published = 1 AND j.workplace_type = 'remote'
          AND j.link_status = 200 AND j.salary_min IS NOT NULL
        ORDER BY (j.seniority = 'Entry') DESC, j.first_seen_at DESC""").fetchall()
    skipped = {"seniority": 0, "pay": 0, "sourcing_unit": 0,
               "off_board": 0, "recent": 0, "somewhere_unverified": 0}
    sw = somewhere_live()
    recent = recently_queued(week_start)
    pool = []
    for r in rows:
        j = dict(r)
        if j["seniority"] not in SENIORITY_OK:
            skipped["seniority"] += 1
            continue
        if not pay_phrase(j):
            skipped["pay"] += 1
            continue
        if FOREIGN_LANG.search(j["title"] or ""):
            skipped["foreign_language"] = skipped.get("foreign_language", 0) + 1
            continue
        if (j["salary_currency"] == "USD" and j["salary_period"] == "hr"
                and j["salary_min"] < MIN_USD_HOURLY):
            skipped["low_hourly"] = skipped.get("low_hourly", 0) + 1
            continue
        if j["source"] == "somewhere":
            if sw is None:
                skipped["somewhere_unverified"] += 1
                continue
            live, su = sw
            if j["source_uid"] in su:
                skipped["sourcing_unit"] += 1
                continue
            if j["source_uid"] not in live:
                skipped["off_board"] += 1
                continue
        if j["slug"] in recent:
            skipped["recent"] += 1
            continue
        pool.append(j)
    print("  Candidate rows: %d  kept: %d  skipped: %s"
          % (len(rows), len(pool), skipped))
    return pool, skipped


def confirm_live(j, checked):
    """Our job page must answer 200 now (no redirect: a retired job 301s).
    The employer link is checked too, but an unreachable one is recorded,
    not treated as dead."""
    if j["slug"] in checked:
        return checked[j["slug"]]
    page = http_status("%s/jobs/%s/" % (SITE, j["slug"]), follow=False)
    apply_ = http_status(j["apply_url"]) if page == 200 else None
    if "workable.com" in (j["apply_url"] or ""):
        time.sleep(3)  # Workable throttles hard (pipeline-traps s4)
    ok = page == 200 and apply_ not in (404, 410)
    checked[j["slug"]] = (ok, page, apply_)
    return checked[j["slug"]]


class Picker:
    """Hands out distinct live jobs. Own-group rotation: no company on two
    consecutive days, and a weekly cap per company across the single posts
    AND the roundup (COMPANY_CAP, SOMEWHERE_CAP)."""

    def __init__(self, pool):
        self.pool, self.used, self.checked = pool, set(), {}
        self.last_company, self.per_company = None, {}

    def take(self, want=lambda j: True, own=False, rotate=True):
        for j in self.pool:
            if j["slug"] in self.used or not want(j):
                continue
            if rotate and j["company"] == self.last_company:
                continue
            cap = SOMEWHERE_CAP if j["source"] == "somewhere" else COMPANY_CAP
            if own and self.per_company.get(j["company"], 0) >= cap:
                continue
            ok, page, apply_ = confirm_live(j, self.checked)
            if not ok:
                print("  skip %s: page %s apply %s" % (j["slug"][:60], page, apply_))
                self.used.add(j["slug"])  # never offer it again this run
                continue
            self.used.add(j["slug"])
            j["_apply_status"] = apply_
            if rotate:
                self.last_company = j["company"]
            if own:
                self.per_company[j["company"]] = \
                    self.per_company.get(j["company"], 0) + 1
            return j
        return None


# ---------------------------------------------------------------- posts

def company_line(j):
    if j["company_kind"] == "agency":
        return "Hiring through %s (recruitment agency)" % j["company"]
    return "Company: %s" % j["company"]


def job_post(j, group, day):
    amount, per = pay_phrase(j)
    lines_ = clean_text(j["description"])
    title = clean_title(j["title"])
    hours = verbatim_hours(lines_)
    reqs = verbatim_requirements(lines_)
    level = {"Entry": "Entry level",
             "Mid": "Some experience needed (mid-level)"}.get(j["seniority"])
    per_s = (" " + per) if per else ""
    body = ["Can you work from home as %s %s for %s%s? 👇"
            % (article(title), title, amount, per_s),
            "",
            "📌 %s" % title,
            "🏢 %s" % company_line(j),
            "💰 %s%s (pay quoted in %s)" % (amount, per_s,
                                             CURRENCY_WORDS.get(j["salary_currency"],
                                                                j["salary_currency"])),
            "📍 Remote, open to people living in South Africa"]
    note = (j["salary_note"] or "").strip()
    if note and len(note) <= 140:
        # salary_note is the normaliser's reading of the advert (the site shows
        # it as "The posting states it as"), not always a verbatim line - so
        # no quote marks here.
        body.insert(5, "💬 Pay note: %s" % note)
    if hours:
        sa = sa_time(hours, date.fromisoformat(day))
        body.append("🕘 Hours on the advert: \"%s\"%s"
                    % (hours, (" = " + sa) if sa else ""))
    if j["employment_type"]:
        body.append("📝 %s" % j["employment_type"])
    if level:
        body.append("🎓 %s" % level)
    if reqs:
        body += ["", "The advert asks for:"] + ["- %s" % r for r in reqs]
    body += ["", NO_FEES, "", "Link in comments 👇"]
    url = utm("%s/jobs/%s/" % (SITE, j["slug"]), group, "job", day)
    return {
        "type": "job", "group": group,
        "text": "\n".join(body),
        "first_comment": "Full details + the employer's own apply link: " + url,
        "card": {"kind": "job", "title": card_title(j["title"]),
                 "pay": amount + (" " + per if per else "")},
        "job_slugs": [j["slug"]],
        "facts": {"company": j["company"], "pay": amount + per_s,
                  "seniority": j["seniority"], "hours_quote": hours,
                  "pay_note": j["salary_note"],
                  "requirements_quoted": reqs,
                  "apply_url": j["apply_url"],
                  "apply_status_now": j.get("_apply_status"),
                  "first_seen": (j["first_seen_at"] or "")[:10]},
    }


def text_post(kind, item, group, day, link=None):
    p = {"type": kind, "group": group, "text": item["text"],
         "first_comment": None, "card": {"kind": kind, "title": item["card"]},
         "job_slugs": []}
    if link and not GROUPS[group].get("no_links"):
        p["first_comment"] = link
    return p


def roundup_post(jobs, group, day):
    lines_ = ["%d remote jobs open to South Africans this week 👇" % len(jobs), ""]
    comment = ["Links (full details + each employer's own apply link):"]
    for i, j in enumerate(jobs, 1):
        amount, per = pay_phrase(j)
        lines_.append("%d. %s: %s%s" % (i, clean_title(j["title"]), amount,
                                        (" " + per) if per else ""))
        comment.append("%d. %s" % (i, utm("%s/jobs/%s/" % (SITE, j["slug"]),
                                          group, "roundup", day)))
    lines_ += ["", "All remote, all open to people in South Africa. " + NO_FEES,
               "", "Links in comments 👇"]
    return {"type": "roundup", "group": group, "text": "\n".join(lines_),
            "first_comment": "\n".join(comment),
            "card": {"kind": "roundup",
                     "title": "%d remote jobs open to South Africans this week"
                              % len(jobs)},
            "job_slugs": [j["slug"] for j in jobs]}


def ig_tags(category=None, extra=()):
    tags = list(IG_TAGS_BASE)
    if category in IG_TAGS_CATEGORY:
        tags.append(IG_TAGS_CATEGORY[category])
    return " ".join(tags + list(extra))


def ig_job_posts(fb, j, day):
    """A feed post and a same-day story for a job already chosen for the
    Facebook group. The caption reuses the Facebook body line for line (same
    facts, same sources) minus the 'link in comments' ending, which does
    nothing on Instagram."""
    body = fb["text"].split("\n")
    body = [ln for ln in body if ln.strip() != "Link in comments 👇"]
    while body and not body[-1].strip():
        body.pop()
    body += ["", "👉 Direct link: see today's story. Every open job: link in bio "
                 "(saremotejobs.co.za).", "", ig_tags(j["category"])]
    feed = {"type": "ig_job", "group": "ig-feed", "text": "\n".join(body),
            "first_comment": None,
            "card": dict(fb["card"], size="feed"),
            "job_slugs": fb["job_slugs"], "facts": fb["facts"]}
    url = utm("%s/jobs/%s/" % (SITE, j["slug"]), "ig-story", "job", day)
    story = {"type": "ig_story", "group": "ig-story",
             "text": "Post the image as a story, add a Link sticker with the "
                     "link below, and set the sticker text to \"Apply here\". "
                     "Place it in the empty space under the pay.",
             "first_comment": url, "link_label": "Link for the sticker",
             "card": dict(fb["card"], kind="story", size="story"),
             "job_slugs": fb["job_slugs"]}
    return feed, story


def ig_carousel(jobs, day):
    n = len(jobs)
    slides = [{"kind": "roundup", "size": "feed",
               "title": "%d remote jobs open to South Africans this week" % n,
               "eyebrow": "SWIPE  →"}]
    lines_ = ["%d remote jobs open to South Africans this week 👇" % n, ""]
    for i, j in enumerate(jobs, 1):
        amount, per = pay_phrase(j)
        slides.append({"kind": "job", "size": "feed",
                       "title": card_title(j["title"]),
                       "pay": amount + (" " + per if per else ""),
                       "eyebrow": "JOB %d OF %d  ·  OPEN TO SOUTH AFRICA" % (i, n)})
        lines_.append("%d. %s: %s%s" % (i, clean_title(j["title"]), amount,
                                        (" " + per) if per else ""))
    slides.append({"kind": "ig_end", "size": "feed",
                   "title": "All %d are on our site. Tap the link in our bio." % n})
    lines_ += ["", "All remote, all open to people in South Africa. " + NO_FEES,
               "", "👉 Find them all: link in bio (saremotejobs.co.za).",
               "Save this post so you can come back to it.", "",
               ig_tags(extra=("#jobsearch",))]
    return {"type": "ig_carousel", "group": "ig-feed", "text": "\n".join(lines_),
            "first_comment": None, "slides": slides,
            "card": slides[0], "job_slugs": [j["slug"] for j in jobs]}


def ig_scam(item):
    text = item["text"].replace("Save this, and share it with someone who's "
                                "job hunting 🙏",
                                "Save this, and send it to someone who's job "
                                "hunting 🙏")
    return {"type": "ig_scam", "group": "ig-feed",
            "text": text + "\n\n" + ig_tags(extra=("#jobscams", "#staysafe")),
            "first_comment": None,
            "card": {"kind": "scam", "title": item["card"], "size": "feed"},
            "job_slugs": []}


def build_week(pool, week_start, first_week):
    iso = week_start.isocalendar()[1]
    q1, q2 = QUESTIONS[(2 * iso) % len(QUESTIONS)], QUESTIONS[(2 * iso + 1) % len(QUESTIONS)]
    scam = SCAM_CHECKS[iso % len(SCAM_CHECKS)]
    pk = Picker(pool)
    days = [week_start + timedelta(days=i) for i in range(7)]
    d = [x.isoformat() for x in days]
    site_home = utm(SITE + "/", "own", "skills", d[0])
    plan = []  # (day_index, time, post)

    if first_week:
        plan.append((0, "07:00", text_post("welcome", WELCOME_POST, "own", d[0])))
        plan.append((0, "18:00", text_post("intro", INTRO_THREAD, "own", d[0])))
    else:
        plan.append((0, "18:00", text_post("skills", SKILLS_THREAD, "own", d[0],
                                           "Browse everything open right now: "
                                           + site_home)))
    # One own-group job post a day except Friday (roundup day).
    for i in (0, 1, 2, 3, 5, 6):
        j = pk.take(own=True)
        if j:
            fb = job_post(j, "own", d[i])
            plan.append((i, "07:30", fb))
            feed, story = ig_job_posts(fb, j, d[i])
            plan.append((i, "18:30", feed))
            plan.append((i, "18:35", story))
        else:
            print("  WARNING: no job left for own-group %s" % d[i])
    plan.append((1, "19:00", text_post("question", q1, "own", d[1])))
    plan.append((3, "19:00", text_post("scam", scam, "own", d[3])))
    plan.append((3, "12:00", ig_scam(scam)))
    plan.append((5, "19:00", text_post("question", q2, "own", d[5])))
    round_jobs = []
    for _ in range(5):
        j = pk.take(own=True, rotate=False)
        if j:
            round_jobs.append(j)
    if round_jobs:
        plan.append((4, "12:00", roundup_post(round_jobs, "own", d[4])))
        plan.append((4, "18:30", ig_carousel(round_jobs, d[4])))

    if not first_week:
        # Max one post per outside group per week, on different days.
        for i, g, want in [
                (1, "wfh-remote-sa", lambda j: True),
                (3, "sa-online-business", lambda j: True),
                (5, "digital-marketing-sa",
                 lambda j: j["category"] in GROUPS["digital-marketing-sa"]["categories"])]:
            j = pk.take(want=want, rotate=False)
            if j:
                plan.append((i, "12:30", job_post(j, g, d[i])))
            else:
                print("  no qualifying job for %s this week" % g)
        other_q = QUESTIONS[(2 * iso + 2) % len(QUESTIONS)]
        plan.append((2, "12:30", text_post("question", other_q, "sa-career-opps", d[2])))

    plan.sort(key=lambda x: (x[0], x[1]))
    posts = []
    for n, (i, t, p) in enumerate(plan, 1):
        p["id"] = "%s-%02d" % (d[i], n)
        p["day"], p["time"] = d[i], t
        p["group_name"] = GROUPS[p["group"]]["name"]
        posts.append(p)
    return posts


# ---------------------------------------------------------------- cards

BRAND, DEEP, LIGHT, WHITE = "#5b3df5", "#191140", "#c7bbfb", "#ffffff"


def font(size, weight=800, family="Archivo"):
    from PIL import ImageFont
    path = FONT_DIR / ("Archivo.ttf" if family == "Archivo" else "SourceSans3.ttf")
    try:
        f = ImageFont.truetype(str(path), size)
        try:
            axes = f.get_variation_axes()
            f.set_variation_by_axes([weight if a["name"] in (b"Weight", "Weight")
                                     else a["default"] for a in axes])
        except Exception:
            pass
        return f
    except OSError:
        for fb in ("C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/"
                   "dejavu/DejaVuSans-Bold.ttf"):
            try:
                return ImageFont.truetype(fb, size)
            except OSError:
                continue
        return ImageFont.load_default()


def wrap(draw, text, f, width):
    words, lines_, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=f) <= width:
            cur = trial
        else:
            if cur:
                lines_.append(cur)
            cur = w
    if cur:
        lines_.append(cur)
    return lines_


def fit(draw, text, width, max_h, start, weight=800, min_size=44):
    size = start
    while size >= min_size:
        f = font(size, weight)
        ls = wrap(draw, text, f, width)
        too_wide = any(draw.textlength(ln, font=f) > width for ln in ls)
        if len(ls) * size * 1.12 <= max_h and not too_wide:
            return f, ls, size
        size -= 4
    f = font(min_size, weight)
    return f, wrap(draw, text, f, width), min_size


def render_card(card, out_path):
    """Square 1080 for Facebook, 1080x1350 (4:5) for the Instagram feed,
    1080x1920 for stories. Stories keep clear of Instagram's own UI (about
    250px at the top, 340px at the bottom) and leave an empty band under the
    pay for the link sticker."""
    from PIL import Image, ImageDraw
    W, H = IG_SIZE.get(card.get("size"), (1080, 1080))
    pad = 84
    story = card["kind"] == "story"
    job = card["kind"] in ("job", "story")
    img = Image.new("RGB", (W, H), BRAND if job else DEEP)
    dr = ImageDraw.Draw(img)
    eyebrow = card.get("eyebrow") or {
        "job": "REMOTE JOB  ·  OPEN TO SOUTH AFRICA",
        "story": "REMOTE JOB  ·  OPEN TO SOUTH AFRICA",
        "roundup": "THIS WEEK'S REMOTE JOBS",
        "scam": "STAY SAFE",
        "question": "QUESTION FOR THE GROUP",
        "skills": "THIS WEEK",
        "welcome": "SA REMOTE JOBS",
        "intro": "SA REMOTE JOBS",
        "ig_end": "SA REMOTE JOBS"}.get(card["kind"], "SA REMOTE JOBS")
    y0 = 250 if story else pad
    yb = H - 340 if story else H - pad
    dr.text((pad, y0), eyebrow, font=font(34, 700, "Source"), fill=LIGHT)
    top, bottom = y0 + 110, yb - 110       # the space between eyebrow/footer
    if story:
        bottom -= 300                       # the link sticker's band
    inner = W - 2 * pad
    title = re.sub(r"[^\u0000-\u2FFF]", "", card["title"]).strip()  # no emoji
    if job:
        # The pay is the hook (engagement notes, pattern 2), so it gets the
        # biggest type on the card; the question sits above it.
        amount, _, per = card["pay"].partition(" ")
        q = "Can you work from home as %s %s for" % (article(title), title)
        f, ls, size = fit(dr, q, inner, 330 if H == 1080 else 440,
                          76 if H == 1080 else 84, min_size=48)
        asize = 124 if H == 1080 else 136
        while asize > 56:
            af = font(asize, 900)
            if dr.textlength(amount, font=af) <= inner - 64:
                break
            asize -= 6
        per_f = font(64 if H == 1080 else 72, 800)
        box_h = int(asize * 1.35)
        block = len(ls) * int(size * 1.12) + 30 + box_h + 18 + 72
        y = top + max(0, (bottom - top - block) // 2)
        for ln in ls:
            dr.text((pad, y), ln, font=f, fill=WHITE)
            y += int(size * 1.12)
        y += 30
        tw = dr.textlength(amount, font=af)
        dr.rounded_rectangle((pad, y, pad + tw + 64, y + box_h), radius=26,
                             fill=WHITE)
        dr.text((pad + 32, y + box_h // 2), amount, font=af, fill=DEEP,
                anchor="lm")
        y += box_h + 18
        dr.text((pad, y), (per + "?") if per else "?", font=per_f, fill=LIGHT)
        if story:
            dr.text((pad, bottom + 40), "Tap the link below to apply",
                    font=font(44, 700, "Source"), fill=WHITE)
    else:
        f, ls, size = fit(dr, title, inner, bottom - top - 40, 116, min_size=56)
        block = 14 + 36 + len(ls) * int(size * 1.12)
        y = top + max(0, (bottom - top - block) // 2)
        dr.rectangle((pad, y, pad + 96, y + 14), fill=BRAND)
        y += 50
        for ln in ls:
            dr.text((pad, y), ln, font=f, fill=WHITE)
            y += int(size * 1.12)
    foot = font(34, 600, "Source")
    dr.line((pad, yb - 70, W - pad, yb - 70), fill=LIGHT, width=2)
    dr.text((pad, yb - 44), "No fees to apply. Ever.", font=foot, fill=WHITE)
    site = "saremotejobs.co.za"
    dr.text((W - pad - dr.textlength(site, font=foot), yb - 44), site,
            font=foot, fill=LIGHT)
    img.save(out_path, optimize=True)


# ---------------------------------------------------------------- output

def write_md(posts, skipped, out, week_start, first_week):
    L = ["# Facebook + Instagram queue: week of %s" % week_start.isoformat(), "",
         "Generated %s by scripts/social_queue.py. Every job fact is a DB field "
         "or a verbatim quote from the advert. **Re-open the job before "
         "posting** if it's more than a day or two after generation."
         % datetime.now().strftime("%Y-%m-%d %H:%M"), "",
         "Skipped from the pool: %s" % skipped, ""]
    if first_week:
        L += ["**Week 1: no posts in other people's groups.** Comment only: "
              "5-10 useful replies a day in the 4 open groups.", ""]
    for p in posts:
        L += ["## %s %s  |  %s  |  %s" % (p["day"], p["time"], p["group_name"],
                                          p["type"]), "",
              "Image: %s" % ", ".join("`%s`" % c for c in
                                      p.get("card_files") or [p["card_file"]]),
              "", "```", p["text"], "```", ""]
        if p["first_comment"]:
            L += [p.get("link_label", "First comment") + ":", "```",
                  p["first_comment"], "```", ""]
    (out / "queue.md").write_text("\n".join(L), encoding="utf-8")


def write_page(out):
    """index.html: the queue as a page with copy buttons, cards and a
    posted/comments tracker. Published as a claude.ai artifact with the
    cards alongside; the tracker writes to the artifact's db (log/<post id>)
    so the next queue can be judged against real numbers."""
    tpl = (ROOT / "social" / "queue_page_template.html").read_text(encoding="utf-8")
    data = (out / "queue.json").read_text(encoding="utf-8").replace("</", "<\\/")
    (out / "index.html").write_text(tpl.replace("/*QUEUE_JSON*/", data),
                                    encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--week", required=True, help="Monday, YYYY-MM-DD")
    ap.add_argument("--first-week", action="store_true")
    a = ap.parse_args()
    week_start = date.fromisoformat(a.week)
    if week_start.weekday() != 0:
        sys.exit("--week must be a Monday")
    if not DB.exists():
        sys.exit("No data/jobs.db - restore it from origin/main first "
                 "(python scripts/dump_db.py --restore)")
    db = sqlite3.connect(DB)
    print("Building queue for week of %s" % week_start)
    pool, skipped = load_pool(db, week_start)
    posts = build_week(pool, week_start, a.first_week)
    out = QUEUE_DIR / week_start.isoformat()
    (out / "cards").mkdir(parents=True, exist_ok=True)
    for p in posts:
        if p.get("slides"):
            p["card_files"] = []
            for k, sl in enumerate(p["slides"], 1):
                name = "cards/%s-%d.png" % (p["id"], k)
                render_card(sl, out / name)
                p["card_files"].append(name)
            p["card_file"] = p["card_files"][0]
        else:
            render_card(p["card"], out / "cards" / (p["id"] + ".png"))
            p["card_file"] = "cards/%s.png" % p["id"]
    (out / "queue.json").write_text(json.dumps(
        {"week": week_start.isoformat(), "generated": datetime.now().isoformat(
            timespec="seconds"), "first_week": a.first_week,
         "skipped": skipped, "group_setup": GROUP_SETUP if a.first_week else None,
         "instagram": {"bio_link": IG_BIO_LINK},
         "posts": posts}, indent=2, ensure_ascii=False), encoding="utf-8")
    write_md(posts, skipped, out, week_start, a.first_week)
    write_page(out)
    print("Wrote %d posts to %s" % (len(posts), out))


if __name__ == "__main__":
    main()
