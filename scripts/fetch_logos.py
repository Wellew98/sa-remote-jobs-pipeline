"""
Fetch the best available logo for each company at build time.
Priority: direct site files > unavatar.io (aggregates brand logos) > DuckDuckGo > Google favicon.
Saves to site-output/assets/logos/{slug}.{ext} and writes logos.json for build_site.py.
"""
import json, os, ssl, struct, sqlite3, time
import urllib.request

ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # scripts/ -> project root
DB = os.path.join(BASE, "data", "jobs.db")
LOGOS_DIR = os.path.join(BASE, "site-output", "assets", "logos")

MIN_GOOD = 48  # minimum native width considered acceptable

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
    # Freshness check: skip if logos were fetched recently (routine runs stay fast)
    mapping_path = os.path.join(LOGOS_DIR, "logos.json")
    if os.path.exists(mapping_path):
        age_hours = (time.time() - os.path.getmtime(mapping_path)) / 3600
        if age_hours < 168:  # 7 days
            print(f"Logos fresh ({age_hours:.0f}h old) — skipping")
            return

    db = sqlite3.connect(DB)
    rows = db.execute("SELECT slug, name, domain FROM companies WHERE domain IS NOT NULL AND domain != ''").fetchall()
    db.close()

    os.makedirs(LOGOS_DIR, exist_ok=True)
    mapping = {}
    good = 0
    small = 0
    none = 0

    for slug, name, domain in rows:
        if not domain or "." not in domain:
            mapping[slug] = None
            none += 1
            continue
        best = None  # (fmt, w, h, data)
        for url in candidates(domain):
            data = fetch(url)
            info = img_info(data)
            if not info:
                continue
            fmt, w, h = info
            if best is None or w > best[1]:
                best = (fmt, w, h, data)
            if w >= 256:  # excellent, stop
                break
        if best:
            fmt, w, h, data = best
            fname = f"{slug}.{fmt}"
            with open(os.path.join(LOGOS_DIR, fname), "wb") as f:
                f.write(data)
            mapping[slug] = {"file": fname, "w": w, "h": h}
            if w >= MIN_GOOD:
                good += 1
            else:
                small += 1
        else:
            mapping[slug] = None
            none += 1

    # Clean old logo files not in the new mapping
    keep = {m["file"] for m in mapping.values() if m}
    for f in os.listdir(LOGOS_DIR):
        if f not in keep:
            os.remove(os.path.join(LOGOS_DIR, f))

    with open(os.path.join(LOGOS_DIR, "logos.json"), "w") as f:
        json.dump(mapping, f, indent=2)

    print(f"Logos: {good} good (>=48px native), {small} small (<48px native), {none} none -> initials fallback")
    for slug, m in sorted(mapping.items()):
        if m:
            print(f"  {slug:28s} {m['file']:40s} {m['w']}x{m['h']}")
        else:
            print(f"  {slug:28s} INITIALS FALLBACK")

if __name__ == "__main__":
    main()
