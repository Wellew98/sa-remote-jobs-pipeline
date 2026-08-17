"""Probe candidate logo URLs for each company domain, report resolution."""
import json, sqlite3, os, ssl, urllib.request

ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "jobs.db")

CANDIDATES = [
    "apple-touch-icon.png",
    "apple-touch-icon-precomposed.png",
    "favicon-96x96.png",
    "favicon-64x64.png",
    "favicon-32x32.png",
    "favicon.svg",
    "favicon.png",
    "favicon.ico",
]

def probe(url, timeout=8):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout, context=ssl_ctx) as resp:
            data = resp.read(300_000)
            if len(data) < 500:
                return None
            return data
    except Exception:
        return None

def img_info(data):
    # Try PNG/ICO via magic bytes + dimensions
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        import struct
        w, h = struct.unpack(">II", data[16:24])
        return ("PNG", w, h, len(data))
    if data[:4] == b"\x00\x00\x01\x00":  # ICO
        import struct
        n, = struct.unpack("<H", data[4:6])
        best_w = 0
        for i in range(min(n, 10)):
            entry = data[6 + i * 16:6 + i * 16 + 16]
            if len(entry) < 8:
                break
            w = entry[0] or 256
            best_w = max(best_w, w)
        return ("ICO", best_w, best_w, len(data))
    if data[:6] in (b"GIF87a", b"GIF89a"):
        import struct
        w, h = struct.unpack("<HH", data[6:10])
        return ("GIF", w, h, len(data))
    if data[:2] == b"BM":
        import struct
        w, h = struct.unpack("<ii", data[18:26])
        return ("BMP", w, h, len(data))
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        import struct
        w, h = struct.unpack("<HH", data[26:30])
        return ("WEBP", w, h, len(data))
    return ("UNKNOWN", 0, 0, len(data))

def main():
    db = sqlite3.connect(DB)
    companies = db.execute("SELECT slug, name, domain FROM companies WHERE domain IS NOT NULL AND domain != ''").fetchall()
    db.close()

    results = {}
    for slug, name, domain in companies:
        if not domain or "." not in domain:
            results[slug] = None
            continue
        found = None
        for path in CANDIDATES:
            url = f"https://{domain}/{path}"
            data = probe(url)
            if data:
                fmt, w, h, size = img_info(data)
                if w >= 64:
                    found = {"url": url, "fmt": fmt, "w": w, "h": h, "bytes": size}
                    break
        results[slug] = found

    for slug, r in sorted(results.items()):
        if r:
            print(f"GOOD  {slug:32s} {r['url']}  ({r['w']}x{r['h']} {r['fmt']} {r['bytes']}b)")
        else:
            print(f"NONE  {slug}")

    with open("logo_probe.json", "w") as f:
        json.dump(results, f, indent=2)
    print("\nSaved logo_probe.json")

if __name__ == "__main__":
    main()
