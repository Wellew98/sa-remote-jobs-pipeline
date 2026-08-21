"""
Fetch the best available logo for each company at build time.
Priority: direct site files > unavatar.io (aggregates brand logos) > DuckDuckGo > Google favicon.
Saves to site-output/assets/logos/{slug}.{ext} and writes logos.json for build_site.py.
"""
import json, os, ssl, struct, sqlite3, sys, time
import urllib.request

ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # scripts/ -> project root
DB = os.path.join(BASE, "data", "jobs.db")
LOGOS_DIR = os.path.join(BASE, "site-output", "assets", "logos")

MIN_GOOD = 48  # minimum native width considered acceptable

# Hand-picked brand logos. The favicon sweep below is a guess, and it gets a
# company's mark wrong often enough to matter: Cherry Assistant's favicon.ico
# is a generic black triangle, assistworld.com 403s every bot, and sites that
# show CLIENT logos in the header (Somewhere, Huble, Tyk) will happily hand you
# Phillips 66 instead of their own mark. Anything listed here wins outright and
# is never re-guessed. Verified by eye on 2026-08-21.
LOGO_OVERRIDES = {
    # favicon.ico is a black triangle; this is the real cherry monogram
    "cherry-assistant": "https://cherryassistant.com/apple-touch-icon-256.png",
    # assistworld.com returns 403 to bots; this is their own logo, via Lever
    "assist-world": "https://lever-client-logos.s3.us-west-2.amazonaws.com/"
                    "3775f04a-abf5-4147-bcf8-b32b6fb574fc-1755301304516.png",
    "hire-overseas": "https://cdn.prod.website-files.com/676b0413c934338d80c90c2a/"
                     "67733b380341c194686366b4_webclip.png",
    # site favicon is the leaf alone; the webmenu logo is white-on-dark
    "tyk-technologies": "https://tyk.io/wp-content/uploads/2025/05/Tyk-site-favicon.svg",
    # utopia.png was a blank 48px file
    "utopia": "https://utopia-living.com/images/favicon.svg",
}

def fetch(url, timeout=10):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout, context=ssl_ctx) as r:
            data = r.read(500_000)
            if len(data) < 300:
                return None
            return data
    except Exception:
        return None

def img_info(data):
    """Return (fmt, width, height) or None."""
    if data is None:
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", data[16:24])
        return ("png", w, h)
    if data[:4] == b"\x00\x00\x01\x00":  # ICO
        n, = struct.unpack("<H", data[4:6])
        best = 0
        for i in range(min(n, 10)):
            e = data[6 + i*16:6 + i*16 + 16]
            if len(e) < 8:
                break
            best = max(best, e[0] or 256)
        return ("ico", best, best)
    if data[:6] in (b"GIF87a", b"GIF89a"):
        w, h = struct.unpack("<HH", data[6:10])
        return ("gif", w, h)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        w, h = struct.unpack("<HH", data[26:30])
        return ("webp", w, h)
    if data[:2] == b"BM":
        w, h = struct.unpack("<ii", data[18:26])
        return ("bmp", w, h)
    if data.lstrip()[:4] == b"<svg" or b"<svg" in data[:300]:
        return ("svg", 256, 256)
    return None

def candidates(domain):
    return [
        f"https://{domain}/apple-touch-icon.png",
        f"https://{domain}/apple-touch-icon-precomposed.png",
        f"https://{domain}/favicon-96x96.png",
        f"https://{domain}/favicon-64x64.png",
        f"https://{domain}/favicon-32x32.png",
        f"https://{domain}/favicon.svg",
        f"https://{domain}/favicon.png",
        f"https://{domain}/favicon.ico",
        f"https://unavatar.io/{domain}",
        f"https://icons.duckduckgo.com/ip3/{domain}.ico",
        f"https://www.google.com/s2/favicons?domain={domain}&sz=256",
    ]

def main():
    force = "--force" in sys.argv
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))

    mapping_path = os.path.join(LOGOS_DIR, "logos.json")
    existing = {}
    if os.path.exists(mapping_path):
        try:
            with open(mapping_path) as f:
                existing = json.load(f)
        except Exception:
            existing = {}
        # Freshness check keeps routine runs fast. It used to mean a company
        # added after the last sweep never got a logo at all, so --force and
        # --only exist to override it.
        age_hours = (time.time() - os.path.getmtime(mapping_path)) / 3600
        if age_hours < 168 and not force and not only:
            missing = [s for s in company_slugs() if s not in existing]
            if not missing:
                print("Logos fresh (%.0fh old) - skipping" % age_hours)
                return
            print("Logos %.0fh old but %d company(s) have no entry - fetching those"
                  % (age_hours, len(missing)))
            only = set(missing)

    db = sqlite3.connect(DB)
    rows = db.execute("SELECT slug, name, domain FROM companies "
                      "WHERE domain IS NOT NULL AND domain != ''").fetchall()
    db.close()
    if only:
        rows = [r for r in rows if r[0] in only]
        print("Fetching %d company(s): %s" % (len(rows), ", ".join(sorted(only))))

    os.makedirs(LOGOS_DIR, exist_ok=True)
    mapping = dict(existing)
    good = small = none = 0

    for slug, name, domain in rows:
        best = None  # (fmt, w, h, data)

        pick = LOGO_OVERRIDES.get(slug)
        if pick:
            data = fetch(pick, timeout=20)
            info = img_info(data)
            if info:
                best = (info[0], info[1], info[2], data)
                print("  %-28s override" % slug)
            else:
                print("  %-28s OVERRIDE FAILED, falling back to favicon guess" % slug)

        if best is None:
            if not domain or "." not in domain:
                mapping[slug] = None
                none += 1
                continue
            for url in candidates(domain):
                data = fetch(url)
                info = img_info(data)
                if not info:
                    continue
                fmt, w, h = info
                if best is None or w > best[1]:
                    best = (fmt, w, h, data)
                if w >= 256:
                    break

        if best:
            fmt, w, h, data = best
            fname = f"{slug}.{fmt}"
            with open(os.path.join(LOGOS_DIR, fname), "wb") as f:
                f.write(data)
            mapping[slug] = {"file": fname, "w": w, "h": h}
            good += 1 if w >= MIN_GOOD else 0
            small += 0 if w >= MIN_GOOD else 1
        else:
            mapping[slug] = None
            none += 1

    # Only prune when we swept everything; a targeted run must not delete the
    # logos it did not look at.
    if not only:
        keep = {m["file"] for m in mapping.values() if m}
        for f in os.listdir(LOGOS_DIR):
            if f != "logos.json" and f not in keep:
                os.remove(os.path.join(LOGOS_DIR, f))

    with open(mapping_path, "w") as f:
        json.dump(mapping, f, indent=2)

    print("Logos: %d good (>=48px native), %d small (<48px native), %d none -> initials"
          % (good, small, none))


def company_slugs():
    """Slugs that actually appear on the site - published jobs or verified."""
    db = sqlite3.connect(DB)
    rows = db.execute("""SELECT co.slug FROM companies co
        WHERE EXISTS (SELECT 1 FROM jobs j WHERE j.company_id = co.id AND j.is_published = 1)
           OR UPPER(COALESCE(co.tier, '')) = 'A'""").fetchall()
    db.close()
    return [r[0] for r in rows]


if __name__ == "__main__":
    main()
