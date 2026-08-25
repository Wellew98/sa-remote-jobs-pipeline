"""Render the project's three source docs into one Artifact page.

Generated from the markdown itself, never retyped - a transcription of 1,568
lines is exactly where a wrong figure would enter, and Rule 6 applies to this
page as much as to the site.

    python build_handbook.py
"""
import io
import os
import re
import html as H

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build", "handbook.html")

DOCS = [
    ("rules", "Rules &amp; State", "CLAUDE.md",
     "Who this is for, the hard rules, current verified state, the pipeline, "
     "and the traps that cost real time to find."),
    ("plan", "The Plan", "plan.md",
     "Platform-directory work and the full organic-traffic roadmap, phases 0 to 7."),
    ("pos", "Positioning", os.path.join(".agents", "product-marketing.md"),
     "Audience, differentiation, objections, brand voice. Read first by every "
     "content skill."),
]

INLINE = [
    (re.compile(r"`([^`]+)`"), r"<code>\1</code>"),
    (re.compile(r"\*\*([^*]+)\*\*"), r"<strong>\1</strong>"),
    (re.compile(r"~~([^~]+)~~"), r"<del>\1</del>"),
    (re.compile(r"\[([^\]]+)\]\(([^)]+)\)"), r"<a href=\"\2\">\1</a>"),
    (re.compile(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])"), r"<em>\1</em>"),
]


def inline(s):
    s = H.escape(s, quote=False)
    for pat, rep in INLINE:
        s = pat.sub(rep, s)
    return s


def slug(s):
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:60]


def render(md, prefix):
    """Markdown subset -> HTML. Returns (html, [(level, text, anchor)])."""
    out, toc = [], []
    lines = md.split("\n")
    i = 0
    stack = []          # open list tags
    in_code = False
    code_buf = []

    def close_lists():
        while stack:
            out.append("</%s>" % stack.pop())

    while i < len(lines):
        ln = lines[i]

        if ln.strip().startswith("```"):
            if in_code:
                out.append("<pre><code>%s</code></pre>"
                           % H.escape("\n".join(code_buf)))
                code_buf, in_code = [], False
            else:
                close_lists()
                in_code = True
            i += 1
            continue
        if in_code:
            code_buf.append(ln)
            i += 1
            continue

        # table
        if ln.lstrip().startswith("|") and i + 1 < len(lines) \
                and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            close_lists()
            head = [c.strip() for c in ln.strip().strip("|").split("|")]
            rows, i = [], i + 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append([c.strip() for c in
                             lines[i].strip().strip("|").split("|")])
                i += 1
            out.append('<div class="tw"><table><thead><tr>'
                       + "".join("<th>%s</th>" % inline(c) for c in head)
                       + "</tr></thead><tbody>")
            for r in rows:
                out.append("<tr>" + "".join("<td>%s</td>" % inline(c)
                                            for c in r) + "</tr>")
            out.append("</tbody></table></div>")
            continue

        m = re.match(r"^(#{1,4})\s+(.*)$", ln)
        if m:
            close_lists()
            lvl, txt = len(m.group(1)), inline(m.group(2))
            a = "%s-%s" % (prefix, slug(m.group(2)))
            if lvl <= 3:
                toc.append((lvl, re.sub(r"<[^>]+>", "", txt), a))
            out.append('<h%d id="%s">%s</h%d>' % (lvl, a, txt, lvl))
            i += 1
            continue

        if re.match(r"^\s*---+\s*$", ln):
            close_lists()
            out.append("<hr>")
            i += 1
            continue

        m = re.match(r"^(\s*)([-*])\s+(.*)$", ln)
        if m:
            depth = 1 if len(m.group(1)) >= 2 else 0
            while len(stack) > depth + 1:
                out.append("</%s>" % stack.pop())
            if len(stack) == depth:
                out.append("<ul>")
                stack.append("ul")
            # Join wrapped lines BEFORE inlining. Inlining each line separately
            # leaves bold that spans a wrap point as literal ** - 58 of them.
            buf = [m.group(3)]
            i += 1
            while i < len(lines) and lines[i].startswith("  ") \
                    and lines[i].strip() and not re.match(r"^\s*[-*]\s", lines[i]) \
                    and not lines[i].lstrip().startswith("|"):
                buf.append(lines[i].strip())
                i += 1
            out.append("<li>%s</li>" % inline(" ".join(buf)))
            continue

        m = re.match(r"^(\s*)(\d+)\.\s+(.*)$", ln)
        if m:
            if not stack or stack[-1] != "ol":
                close_lists()
                out.append("<ol>")
                stack.append("ol")
            buf = [m.group(3)]
            i += 1
            while i < len(lines) and lines[i].strip() \
                    and lines[i].startswith("   ") \
                    and not re.match(r"^\s*\d+\.\s", lines[i]):
                buf.append(lines[i].strip())
                i += 1
            out.append("<li>%s</li>" % inline(" ".join(buf)))
            continue

        if ln.lstrip().startswith(">"):
            close_lists()
            buf = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                buf.append(lines[i].lstrip()[1:].strip())
                i += 1
            out.append("<blockquote>%s</blockquote>" % inline(" ".join(buf)))
            continue

        if not ln.strip():
            close_lists()
            i += 1
            continue

        close_lists()
        buf = []
        while i < len(lines) and lines[i].strip() \
                and not re.match(r"^(#{1,4}\s|\s*[-*]\s|\s*\d+\.\s|\s*---+\s*$|```)", lines[i]) \
                and not lines[i].lstrip().startswith(("|", ">")):
            buf.append(lines[i].strip())
            i += 1
        if buf:
            out.append("<p>%s</p>" % inline(" ".join(buf)))

    close_lists()
    return "\n".join(out), toc


def main():
    bodies, navs, tabs = [], [], []
    for n, (key, label, path, blurb) in enumerate(DOCS):
        full = os.path.join(ROOT, path)
        md = io.open(full, encoding="utf-8").read()
        body, toc = render(md, key)
        active = " on" if n == 0 else ""
        tabs.append('<button class="tab%s" data-t="%s">%s</button>' % (active, key, label))
        links = "".join('<a href="#%s" class="l%d">%s</a>' % (a, l, t)
                        for l, t, a in toc if l >= 2)
        navs.append('<nav class="toc%s" data-p="%s">%s</nav>' % (active, key, links))
        bodies.append(
            '<article class="doc%s" data-p="%s">'
            '<p class="src">%s &middot; %d lines</p>'
            '<p class="blurb">%s</p>%s</article>'
            % (active, key, H.escape(path.replace("\\", "/")),
               len(md.split("\n")), blurb, body))
        print("  %-28s %4d lines -> %6d chars, %d headings"
              % (path, len(md.split("\n")), len(body), len(toc)))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    page = TPL.replace("%TABS%", "".join(tabs)) \
              .replace("%NAVS%", "".join(navs)) \
              .replace("%BODY%", "".join(bodies))
    io.open(OUT, "w", encoding="utf-8", newline="\n").write(page)
    print("wrote %s (%d chars)" % (OUT, len(page)))


TPL = r"""<title>SA Remote Jobs Handbook</title>
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;700;800&family=Source+Sans+3:wght@300;400;600&family=IBM+Plex+Mono:wght@400;500;600&display=swap">
<style>
:root{--paper:#f6f5f9;--card:#fff;--ink:#15131e;--mut:#5f5973;--line:#e4e1ec;--line2:#cdc8dc;
 --brand:#533afd;--deep:#241f5c;--acc:#f6f3ff;--warn:#8c4708;--warn-bg:#fbefe0}
@media(prefers-color-scheme:dark){:root:not([data-theme="light"]){
 --paper:#0e0c14;--card:#17141f;--ink:#eae7f4;--mut:#a49dba;--line:#272233;--line2:#3b3450;
 --brand:#a091ff;--deep:#cfc6ff;--acc:#1c1830;--warn:#f0b268;--warn-bg:#37250f}}
:root[data-theme="dark"]{--paper:#0e0c14;--card:#17141f;--ink:#eae7f4;--mut:#a49dba;
 --line:#272233;--line2:#3b3450;--brand:#a091ff;--deep:#cfc6ff;--acc:#1c1830;
 --warn:#f0b268;--warn-bg:#37250f}
*{box-sizing:border-box;margin:0;padding:0}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{background:var(--paper);color:var(--ink);font-family:'Source Sans 3',system-ui,sans-serif;
 font-size:16.5px;line-height:1.6;-webkit-font-smoothing:antialiased;padding-bottom:60px}
.bar{position:sticky;top:0;z-index:30;background:var(--paper);border-bottom:1px solid var(--line);
 padding-top:max(10px,env(safe-area-inset-top))}
.bar .in{max-width:820px;margin:0 auto;padding:0 16px}
.bar h1{font-family:Archivo,sans-serif;font-size:17px;font-weight:800;letter-spacing:-.03em;
 padding-bottom:9px}
.tabs{display:flex;gap:5px;overflow-x:auto;padding-bottom:9px;-ms-overflow-style:none;scrollbar-width:none}
.tabs::-webkit-scrollbar{display:none}
.tab{flex:none;font-family:'IBM Plex Mono',monospace;font-size:11.5px;font-weight:600;
 letter-spacing:.06em;text-transform:uppercase;padding:7px 12px;border-radius:6px;border:1px solid var(--line2);
 background:transparent;color:var(--mut);cursor:pointer;-webkit-tap-highlight-color:transparent}
.tab.on{background:var(--brand);border-color:var(--brand);color:#fff}
.wrap{max-width:820px;margin:0 auto;padding:0 16px}
.toc{display:none;margin:16px 0 6px;padding:13px 15px;background:var(--acc);
 border:1px solid var(--line);border-radius:9px}
.toc.on{display:block}
.toc a{display:block;color:var(--ink);text-decoration:none;font-size:14.5px;padding:4px 0;
 border-bottom:1px solid transparent}
.toc a.l3{padding-left:14px;font-size:13.5px;color:var(--mut)}
.doc{display:none;padding-top:8px}
.doc.on{display:block}
.src{font-family:'IBM Plex Mono',monospace;font-size:11.5px;color:var(--mut);letter-spacing:.05em;
 text-transform:uppercase;margin-top:18px}
.blurb{color:var(--mut);font-size:16px;margin:6px 0 4px;max-width:60ch}
h1,h2,h3,h4{font-family:Archivo,sans-serif;letter-spacing:-.024em;line-height:1.2;text-wrap:balance}
h1{font-size:27px;font-weight:800;margin:26px 0 6px}
h2{font-size:22px;font-weight:700;margin:34px 0 8px;padding-top:20px;border-top:2px solid var(--line2)}
h3{font-size:18px;font-weight:600;margin:24px 0 5px}
h4{font-size:16px;font-weight:600;margin:18px 0 4px;color:var(--mut)}
p{margin:11px 0;max-width:66ch}
ul,ol{margin:11px 0 11px 21px;max-width:66ch}
li{margin:6px 0}li::marker{color:var(--line2)}
ul ul{margin:5px 0 5px 16px}
code{font-family:'IBM Plex Mono',monospace;font-size:.85em;background:var(--acc);
 padding:1.5px 5px;border-radius:3px;color:var(--deep);word-break:break-word}
pre{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:13px;
 overflow-x:auto;margin:13px 0}
pre code{background:none;padding:0;font-size:12.5px;line-height:1.6;color:var(--ink)}
hr{border:0;border-top:1px solid var(--line);margin:26px 0}
del{color:var(--mut)}
blockquote{border-left:3px solid var(--brand);padding:8px 14px;margin:14px 0;
 background:var(--card);color:var(--mut);border-radius:0 6px 6px 0}
a{color:var(--brand)}
strong{font-weight:600}
.tw{overflow-x:auto;margin:14px 0;border:1px solid var(--line);border-radius:8px;background:var(--card)}
table{border-collapse:collapse;width:100%;font-size:14.5px}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-family:'IBM Plex Mono',monospace;font-size:11px;font-weight:600;letter-spacing:.07em;
 text-transform:uppercase;color:var(--mut);white-space:nowrap}
tr:last-child td{border-bottom:0}
td code{font-size:.8em}
.foot{margin-top:44px;padding-top:18px;border-top:2px solid var(--line2);
 font-family:'IBM Plex Mono',monospace;font-size:12px;color:var(--mut);line-height:1.75}
</style>
<div class="bar"><div class="in"><h1>SA Remote Jobs Handbook</h1>
<div class="tabs">%TABS%</div></div></div>
<div class="wrap">%NAVS%%BODY%
<p class="foot">Generated from CLAUDE.md, plan.md and .agents/product-marketing.md in the
sa-remote-jobs-pipeline repo. A snapshot, not a live mirror &mdash; the repo is the source of truth.</p>
</div>
<script>
document.querySelectorAll('.tab').forEach(function(b){b.addEventListener('click',function(){
 var t=b.getAttribute('data-t');
 document.querySelectorAll('.tab').forEach(function(x){x.classList.toggle('on',x===b);});
 document.querySelectorAll('.doc,.toc').forEach(function(x){
   x.classList.toggle('on',x.getAttribute('data-p')===t);});
 window.scrollTo(0,0);});});
</script>
"""

if __name__ == "__main__":
    main()
