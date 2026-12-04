"""Re-typeset the ContextCon Inspiration Guide (Google Docs HTML export) in Meko brand style.

Usage (from repo root):
  python3 -I banners/inspiration-guide/build_guide.py <source.html> [pages.json]
Writes banners/inspiration-guide/guide-body.html. Content is kept verbatim; only the
Google Docs styling is replaced. pages.json (optional) holds the page number each
inspiration starts on, for the contents page.
"""
import html
import json
import os
import re
import sys
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup, NavigableString, Tag

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1]
PAGES = json.load(open(sys.argv[2])) if len(sys.argv) > 2 and os.path.exists(sys.argv[2]) else {}

raw = open(SRC, encoding="utf-8").read()
css = re.search(r"<style[^>]*>(.*?)</style>", raw, re.S).group(1)


def classes_with(prop):
    return set(re.findall(r"\.(c\d+)\{[^}]*" + prop, css))


MONO = classes_with(r'font-family:"?Courier New')
BOLD = classes_with(r"font-weight:700")
ITAL = classes_with(r"font-style:italic")

soup = BeautifulSoup(raw, "html.parser")
body = soup.body


def real_href(href):
    if href and "google.com/url" in href:
        q = parse_qs(urlparse(href).query).get("q")
        if q:
            return q[0]
    return href


def esc(t):
    return html.escape(t.replace("\xa0", " "), quote=False)


PH = re.compile(r"(\[[^\[\]\n]{0,120}\])")


def text_inline(node, in_code=False):
    """Render inline content of a block element to clean HTML."""
    out = []
    for ch in node.children:
        if isinstance(ch, NavigableString):
            t = esc(str(ch))
            if not in_code:
                t = PH.sub(r'<span class="ph">\1</span>', t)
            out.append(t)
        elif isinstance(ch, Tag):
            if ch.name == "br":
                out.append("<br>")
            elif ch.name == "a":
                href = real_href(ch.get("href"))
                inner = text_inline(ch, in_code)
                out.append(f'<a href="{html.escape(href or "", quote=True)}">{inner}</a>' if href else inner)
            elif ch.name == "span":
                cls = set(ch.get("class") or [])
                is_mono = bool(cls & MONO)
                inner = text_inline(ch, in_code or is_mono)
                if not inner.strip():
                    out.append(inner)
                    continue
                if is_mono and not in_code:
                    inner = f"<code>{inner}</code>"
                if cls & BOLD:
                    inner = f"<strong>{inner}</strong>"
                if cls & ITAL:
                    inner = f"<em>{inner}</em>"
                out.append(inner)
            else:
                out.append(text_inline(ch, in_code))
    return "".join(out)


def plain(el):
    return " ".join(el.get_text(" ").replace("\xa0", " ").split())


def is_code_table(t):
    if len(t.find_all("td")) != 1:
        return False
    tot = len(t.get_text())
    mono = sum(len(x.get_text()) for x in t.find_all("span") if set(x.get("class") or []) & MONO)
    return tot > 0 and mono / tot > 0.6


def render_list(el):
    tag = el.name
    items = "".join(f"<li>{text_inline(li.find('p') or li) if li.find('p') else text_inline(li)}</li>"
                    for li in el.find_all("li", recursive=False) if plain(li))
    return f"<{tag}>{items}</{tag}>" if items.strip() else ""


def render_cell(td):
    parts = []
    for ch in td.children:
        if not isinstance(ch, Tag):
            continue
        if ch.name == "p":
            t = text_inline(ch)
            if plain(ch):
                parts.append(f"<p>{t}</p>")
        elif ch.name in ("ul", "ol"):
            parts.append(render_list(ch))
        elif ch.name == "table":
            parts.append(render_table(ch))
        elif ch.name in ("h1", "h2", "h3", "h4"):
            parts.append(f"<p class='cellh'>{text_inline(ch)}</p>")
    return "".join(parts)


def render_table(t):
    if is_code_table(t):
        lines = [p.get_text().replace("\xa0", " ") for p in t.find_all("p")]
        while lines and not lines[-1].strip():
            lines.pop()
        return '<pre class="code">' + esc("\n".join(lines)) + "</pre>"
    rows = t.find_all("tr", recursive=False) or t.find_all("tr")
    ncols = max(len(r.find_all("td", recursive=False)) for r in rows)
    if len(rows) == 1 and ncols == 1:
        return f'<div class="box">{render_cell(rows[0].find("td"))}</div>'
    if len(rows) == 1:  # side-by-side panels (key features, stack, assumptions)
        cells = "".join(f'<div class="panel">{render_cell(td)}</div>' for td in rows[0].find_all("td", recursive=False))
        return f'<div class="panels n{ncols}">{cells}</div>'
    out = ['<table class="grid">']
    for i, r in enumerate(rows):
        tag = "th" if i == 0 else "td"
        cells = "".join(f"<{tag}>{render_cell(td)}</{tag}>" for td in r.find_all("td", recursive=False))
        out.append(f"<tr>{cells}</tr>")
    out.append("</table>")
    return "".join(out)


HEAD_NUM = re.compile(r"^\s*\d+\.\s*")
MAIN = {"Team Details", "Problem Statement", "Solution Summary", "Technical Approach & Implementation",
        "Innovation", "Architecture & Methodology", "Results & Metrics", "Prototype Demonstration"}
CTA_TEXT = "Start Building on Meko! Submit your project here!"


def heading_html(el):
    for br in el.find_all("br"):
        br.decompose()
    h = text_inline(el).strip()
    return re.sub(r"^((?:<[^>]+>)*)\s*\d+\.\s*", r"\1", h)


def cta(el):
    links = []
    for a in el.find_all("a"):
        href = real_href(a.get("href"))
        if href and plain(a):
            cls = "btn" if not links else "btn ghost"
            links.append(f'<a class="{cls}" href="{html.escape(href, quote=True)}">{esc(plain(a))} &rarr;</a>')
    return f'<div class="cta">{"".join(links)}</div>' if links else ""


def render_block(el):
    t = HEAD_NUM.sub("", plain(el))
    if not t:
        return ""
    if t == CTA_TEXT:
        return cta(el)
    if t in MAIN and el.name in ("h1", "h2", "h3", "p"):
        return f"<h2>{heading_html(el)}</h2>"
    if el.name in ("h1", "h2", "h3", "h4"):
        level = {"h1": "h2", "h2": "h3", "h3": "h4", "h4": "h5"}[el.name]
        return f"<{level}>{heading_html(el)}</{level}>"
    if el.name == "p":
        return f"<p>{text_inline(el)}</p>"
    if el.name in ("ul", "ol"):
        return render_list(el)
    if el.name == "table":
        return render_table(el)
    return ""


# ---- split into the eight inspirations ----
blocks = [el for el in body.children if isinstance(el, Tag)]
starts = [i for i, el in enumerate(blocks) if re.fullmatch(r"Inspiration #0\d", plain(el))]
sections = []
for n, s in enumerate(starts):
    e = starts[n + 1] if n + 1 < len(starts) else len(blocks)
    sections.append(blocks[s:e])

INSP = []
body_html = []
for idx, sec in enumerate(sections, 1):
    texts = [plain(el) for el in sec]
    theme = next(t for t in texts if t.startswith("Theme"))
    theme_name = theme.split(":", 1)[1].strip()
    idea = next(t for t in texts if t.startswith("Idea Name:")).split(":", 1)[1].strip()
    ii = texts.index(next(t for t in texts if t.startswith("Idea Name:")))
    tagline = texts[ii + 1]
    notes = [t for t in texts[ii + 2:ii + 4] if t.startswith(("For education", "Synthetic data"))]
    skip = ii + 2 + len(notes)
    INSP.append(dict(n=idx, theme=theme_name, idea=idea, tagline=tagline, notes=notes))
    note_html = "".join(f'<p class="disc">{esc(t)}</p>' for t in notes)
    body_html.append(f'''
<section class="insp" id="insp-{idx}">
  <header class="opener">
    <div class="op-tex" aria-hidden="true"></div>
    <div class="op-in">
      <p class="op-k"><span>Inspiration {idx:02d}</span><span class="dot">·</span><span>Theme {idx}</span></p>
      <p class="op-theme">{esc(theme_name)}</p>
      <h1 class="op-idea">{esc(idea)}</h1>
      <p class="op-tag">{esc(tagline)}</p>
      {note_html}
    </div>
  </header>
  <div class="content">''')
    for el in sec[skip:]:
        body_html.append(render_block(el))
    body_html.append("</div></section>")

toc = "".join(f'''
  <li><span class="t-n">{d["n"]:02d}</span>
    <span class="t-b"><span class="t-theme">Theme {d["n"]} · {esc(d["theme"])}</span>
      <span class="t-idea">{esc(d["idea"])}</span><span class="t-tag">{esc(d["tagline"])}</span></span>
    <span class="t-p">{PAGES.get(str(d["n"]), "")}</span></li>''' for d in INSP)

MEKO = re.search(r'<div class="logo">(.*?)</div>',
                 open(os.path.join(HERE, "..", "contextcon-banner-1504x380.html")).read(), re.S).group(1)

page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>ContextCon inspiration guide</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:ital,wght@0,400;0,500;0,600;0,700;1,400&family=Roboto+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="guide.css">
</head>
<body>
<section class="toc">
  <div class="toc-head">
    <div class="toc-meko">{MEKO}</div>
    <p class="toc-k">ContextCon · Inspiration guide</p>
    <h1>Contents</h1>
    <p class="toc-lede">Eight sample projects, one for each ContextCon theme, to show what you can build on Meko.</p>
  </div>
  <ol class="toc-list">{toc}</ol>
</section>
{"".join(body_html)}
</body>
</html>
'''
open(os.path.join(HERE, "guide-body.html"), "w", encoding="utf-8").write(page)
json.dump(INSP, open(os.path.join(HERE, "inspirations.json"), "w"), indent=1)
print("sections", len(INSP), [d["idea"] for d in INSP])
