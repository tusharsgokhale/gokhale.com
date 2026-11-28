#!/usr/bin/env python3
"""Render source/articles/*.md (listed in source/articles/index.json) to data/articles/.
A small Markdown subset: [text](url) links, #/##/### headings, paragraphs, - and 1. lists, | tables |, > quotes,
---, ![alt](src), **bold**, *italic*, _italic_. Output: data/articles/index.json and <slug>.html fragments."""
import html, json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, DST = ROOT / "source" / "articles", ROOT / "data" / "articles"

ESC = {"*": "&#42;", "_": "&#95;", "#": "#", "-": "-", ".": ".", "!": "!", "|": "|", "[": "[", "]": "]", "(": "(", ")": ")", "+": "+", "\\": "\\", "`": "`"}

LINK = re.compile(r"\[([^\]]+)\]\(((?:https?://|#|[\w.-]+\.html)[^)\s]*)\)")

def inline(s):
    # [text](url) links: pulled out first so URL characters never meet the bold/italic rules
    links = []
    def keep(m):
        links.append((m.group(1), m.group(2)))
        return f"\x00{len(links) - 1}\x00"
    s = LINK.sub(keep, s)
    s = _inline(s)
    def put(m):
        t, u = links[int(m.group(1))]
        ext = ' target="_blank" rel="noopener"' if u.startswith("http") else ""
        return f'<a href="{html.escape(u)}"{ext}>{_inline(t)}</a>'
    return re.sub(r"\x00(\d+)\x00", put, s)

def _inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\\([*_#\-.!|\[\]()+\\`])", lambda m: ESC[m.group(1)], s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", s)
    s = re.sub(r"(?<![\w])_(?!\s)(.+?)(?<!\s)_(?![\w])", r"<i>\1</i>", s)
    return s

def slugify(t, used):
    base = re.sub(r"[^\wऀ-ॿ]+", "-", t.lower()).strip("-")[:60] or "s"
    s, i = base, 2
    while s in used:
        s, i = f"{base}-{i}", i + 1
    used.add(s)
    return s

ALT = {}  # source/articles/alt.json: alt text for uncaptioned images, loaded in main()

def render(md, slug):
    out, toc, used = [], [], set()
    lines = md.split("\n")
    i = 0
    def flush_para(buf):
        if buf:
            out.append("<p>" + "<br>".join(inline(x) for x in buf) + "</p>")
    buf = []
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            flush_para(buf); buf = []; i += 1; continue
        m = re.match(r"^(#{1,3}) (.*)", ln)
        if m:
            flush_para(buf); buf = []
            lvl, t = len(m.group(1)), m.group(2)
            if lvl == 1:
                out.append(f"<h1 class=\"mr\">{inline(t)}</h1>")
            else:
                hid = slugify(t, used)
                if lvl == 2:
                    toc.append({"id": hid, "title": t})
                out.append(f"<h{lvl} id=\"{hid}\" class=\"mr\">{inline(t)}</h{lvl}>")
            i += 1; continue
        if ln.strip() == "---":
            flush_para(buf); buf = []; out.append("<hr>"); i += 1; continue
        m = re.match(r"^!\[(.*?)\]\((.*?)\)$", ln.strip())
        if m:
            flush_para(buf); buf = []
            src = f"data/articles/{m.group(2)}" if not m.group(2).startswith("http") else m.group(2)
            cap = f"<figcaption class=\"mr\">{inline(m.group(1))}</figcaption>" if m.group(1) else ""
            alt = m.group(1) or ALT.get(m.group(2), "")
            out.append(f"<figure><img src=\"{html.escape(src)}\" alt=\"{html.escape(alt)}\" loading=\"lazy\">{cap}</figure>")
            i += 1; continue
        if ln.startswith("|"):
            flush_para(buf); buf = []
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            h = "<div class=\"tw\"><table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in rows[0]) + "</tr></thead><tbody>"
            h += "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
            out.append(h + "</tbody></table></div>"); continue
        if ln.startswith(">"):
            flush_para(buf); buf = []
            q = []
            while i < len(lines) and lines[i].startswith(">"):
                q.append(inline(lines[i][1:].strip())); i += 1
            out.append("<blockquote class=\"mr\">" + "<br>".join(q) + "</blockquote>"); continue
        m = re.match(r"^(\s*)(-|\d+\.) (.*)", ln)
        if m:
            flush_para(buf); buf = []
            tag = "ol" if m.group(2)[0].isdigit() else "ul"
            items = []
            while i < len(lines) and re.match(r"^\s*(-|\d+\.) ", lines[i]):
                items.append(inline(re.sub(r"^\s*(-|\d+\.) ", "", lines[i]))); i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{x}</li>" for x in items) + f"</{tag}>"); continue
        # every source line is its own paragraph (the translations are written one paragraph per line)
        flush_para(buf); buf = [ln]; flush_para(buf); buf = []
        i += 1
    flush_para(buf)
    return "\n".join(out), toc

def main():
    if not (SRC / "index.json").exists():
        return 0
    if DST.exists():
        shutil.rmtree(DST)
    DST.mkdir(parents=True)
    idx = json.loads((SRC / "index.json").read_text())
    if (SRC / "alt.json").exists():
        ALT.update(json.loads((SRC / "alt.json").read_text()))
    for a in idx:
        md = (SRC / f"{a['slug']}.md").read_text()
        body, toc = render(md, a["slug"])
        (DST / f"{a['slug']}.html").write_text(body)
        a["toc"] = toc
        a["words"] = len(re.findall(r"\S+", md))
        imgs = set(re.findall(r"!\[[^\]]*\]\(([^)h][^)]*)\)", md))
        for im in imgs:
            d = DST / im
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(SRC / im, d)
    (DST / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=1))
    print(f"articles: {len(idx)}")
    return len(idx)

if __name__ == "__main__":
    main()
