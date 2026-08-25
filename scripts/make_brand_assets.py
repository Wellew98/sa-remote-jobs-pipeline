"""make_brand_assets.py - generate the favicon set and the Open Graph card.

NOT part of the pipeline. Run by hand when the brand changes; the outputs are
committed to the SITE repo (site-output/), which is a different git repo from
this one. See CLAUDE.md.

    C:/Users/DELL/AppData/Local/Python/bin/python.exe scripts/make_brand_assets.py

Needs the Playwright interpreter, not the pipeline venv - same as shoot.py.
Rendering the artwork in a real browser keeps it identical to the inline
LOGO_SVG the site already ships, instead of a second hand-drawn copy that
drifts.

Writes into site-output/:
    favicon.ico            32 + 16 px, referenced by every page since 08-25
    icon.svg               vector, modern browsers prefer it
    apple-touch-icon.png   180 px, iOS home screen
    site.webmanifest       192 + 512 px icons
    assets/og-default.png  1200x630 share card (WhatsApp, LinkedIn, X)

ASCII-only prints - Windows console is cp1252.
"""
import asyncio
import io
import os

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site-output")

BRAND = "#533afd"
BRAND_MID = "#7c3aed"
BRAND_LIGHT = "#a855f7"
DEEP = "#1c1e54"

# The mark, square. Same gradient and letterforms as LOGO_SVG in build_site.py.
ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0%%" stop-color="%s"/><stop offset="50%%" stop-color="%s"/><stop offset="100%%" stop-color="%s"/>
</linearGradient></defs>
<rect width="64" height="64" rx="14" fill="url(#g)"/>
<text x="32" y="43" text-anchor="middle" font-family="Source Sans 3, Segoe UI, sans-serif"
 font-weight="600" font-size="34" fill="#fff">SA</text>
</svg>""" % (BRAND, BRAND_MID, BRAND_LIGHT)

# 1200x630. Deliberately carries no counts or figures - a share card is cached
# by WhatsApp and Facebook for a long time, and a stale "836 jobs" on a card
# nobody can re-render is exactly the drift Rule 6 exists to prevent.
OG_HTML = """<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@700;800;900&family=Source+Sans+3:wght@300;400;600&display=swap" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{width:1200px;height:630px;font-family:'Source Sans 3',sans-serif;
 background:linear-gradient(135deg,%(deep)s 0%%,#2d2a7a 45%%,%(brand)s 100%%);
 color:#fff;display:flex;flex-direction:column;justify-content:space-between;
 padding:72px 80px;position:relative;overflow:hidden}
.glow{position:absolute;width:760px;height:760px;border-radius:50%%;
 background:radial-gradient(circle,rgba(168,85,247,.42) 0%%,rgba(168,85,247,0) 68%%);
 right:-230px;top:-290px}
.mark{display:flex;align-items:center;gap:18px;position:relative}
.badge{width:60px;height:60px;border-radius:14px;
 background:linear-gradient(135deg,%(brand)s,%(light)s);
 display:flex;align-items:center;justify-content:center;
 font-weight:600;font-size:29px;letter-spacing:-.5px}
.wordmark{font-size:29px;font-weight:300;letter-spacing:-.4px}
.wordmark b{font-weight:600}
h1{font-family:Archivo,sans-serif;font-weight:800;font-size:72px;line-height:1.06;
 letter-spacing:-2.2px;max-width:19ch;position:relative}
h1 em{font-style:normal;color:#c9b6ff}
.foot{display:flex;align-items:center;justify-content:space-between;position:relative}
.tag{font-size:26px;font-weight:300;color:rgba(255,255,255,.82);letter-spacing:-.2px}
.url{font-family:'IBM Plex Mono',ui-monospace,monospace;font-size:22px;font-weight:500;
 color:rgba(255,255,255,.62);letter-spacing:-.3px}
.rule{position:absolute;left:0;right:0;top:-30px;height:1px;background:rgba(255,255,255,.16)}
</style></head><body>
<div class="glow"></div>
<div class="mark"><div class="badge">SA</div><div class="wordmark">Remote<b>Jobs</b></div></div>
<h1>Remote work that pays in <em>foreign currency</em>.</h1>
<div class="foot"><div class="rule"></div>
<div class="tag">Platform by platform, checked for South Africans</div>
<div class="url">saremotejobs.co.za</div>
</div></body></html>""" % {"deep": DEEP, "brand": BRAND, "light": BRAND_LIGHT}


async def shoot(page, html, width, height, path):
    await page.set_viewport_size({"width": width, "height": height})
    await page.set_content(html, wait_until="networkidle")
    await page.wait_for_timeout(350)  # let webfonts settle before the capture
    await page.screenshot(path=path, type="png")
    print("  wrote %-34s %d x %d  %.0f KB"
          % (os.path.relpath(path, ROOT), width, height,
             os.path.getsize(path) / 1024))


async def main():
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)

    svg_path = os.path.join(OUT, "icon.svg")
    with io.open(svg_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(ICON_SVG)
    print("  wrote %-34s vector" % os.path.relpath(svg_path, ROOT))

    icon_html = ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
                 "<link href='https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@600&display=swap' rel='stylesheet'>"
                 "<style>*{margin:0;padding:0}html,body{width:100%;height:100%}"
                 "svg{width:100%;height:100%;display:block}</style></head><body>"
                 + ICON_SVG + "</body></html>")

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(device_scale_factor=1)

        og_png = os.path.join(OUT, "assets", "_og-tmp.png")
        await shoot(page, OG_HTML, 1200, 630, og_png)
        await shoot(page, icon_html, 180, 180,
                    os.path.join(OUT, "apple-touch-icon.png"))
        png512 = os.path.join(OUT, "assets", "icon-512.png")
        png192 = os.path.join(OUT, "assets", "icon-192.png")
        await shoot(page, icon_html, 512, 512, png512)
        await shoot(page, icon_html, 192, 192, png192)
        await browser.close()

    # JPEG, not PNG, for the share card. WhatsApp silently drops a preview
    # image much over ~300 KB, and the gradient renders as a 418 KB PNG but a
    # 52 KB JPEG with no visible difference. Photographic compression suits a
    # gradient; the icons stay PNG because flat colour and sharp edges do not.
    og = os.path.join(OUT, "assets", "og-default.jpg")
    Image.open(og_png).convert("RGB").save(
        og, "JPEG", quality=90, optimize=True, progressive=True)
    os.remove(og_png)
    print("  wrote %-34s 1200 x 630  %.0f KB"
          % (os.path.relpath(og, ROOT), os.path.getsize(og) / 1024))

    # A real multi-resolution .ico. Browsers still ask for /favicon.ico by
    # convention even when a link rel="icon" is present.
    ico = os.path.join(OUT, "favicon.ico")
    Image.open(png512).resize((64, 64), Image.LANCZOS).save(
        ico, format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    print("  wrote %-34s 16/32/48  %.1f KB"
          % (os.path.relpath(ico, ROOT), os.path.getsize(ico) / 1024))

    manifest = (
        '{\n  "name": "SA Remote Jobs",\n  "short_name": "SA Remote Jobs",\n'
        '  "start_url": "/",\n  "display": "standalone",\n'
        '  "background_color": "#ffffff",\n  "theme_color": "%s",\n'
        '  "icons": [\n'
        '    { "src": "/assets/icon-192.png", "sizes": "192x192", "type": "image/png" },\n'
        '    { "src": "/assets/icon-512.png", "sizes": "512x512", "type": "image/png" }\n'
        '  ]\n}\n' % BRAND)
    mpath = os.path.join(OUT, "site.webmanifest")
    with io.open(mpath, "w", encoding="utf-8", newline="\n") as f:
        f.write(manifest)
    print("  wrote %-34s" % os.path.relpath(mpath, ROOT))


if __name__ == "__main__":
    print("Generating brand assets into site-output/ ...")
    asyncio.run(main())
    print("Done. These live in the SITE repo - commit and push site-output/ too.")
