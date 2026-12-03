#!/usr/bin/env python3
"""Render source/articles/*.md (listed in source/articles/index.json) to data/articles/.
A small Markdown subset: [text](url) links, #/##/### headings, paragraphs, - and 1. lists, | tables |, > quotes,
---, ![alt](src), **bold**, *italic*, _italic_. Output: data/articles/index.json and <slug>.html fragments, plus en/ and mr/ versions (see LANGS)."""
import html, json, os, re, shutil, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dates import month_year  # month and year only, never the day

ROOT = Path(__file__).resolve().parent.parent
SRC, DST = ROOT / "source" / "articles", ROOT / "data" / "articles"

ESC = {"*": "&#42;", "_": "&#95;", "#": "#", "-": "-", ".": ".", "!": "!", "|": "|", "[": "[", "]": "]", "(": "(", ")": ")", "+": "+", "\\": "\\", "`": "`"}

PERSON = re.compile(r"tree\.html#[^:/]+:[^/]+$")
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
        if PERSON.match(u):  # a person's profile in the family tree (added by link_people)
            ext = ' class="pl" title="Open in the family tree · वंशावळीत पाहा"'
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

PEOPLE = {}  # source/articles/people.json: per article, the way a person is named in it -> "<family>:<person id>"
_LETTER = r"[\w\u0900-\u097F]"

def link_people(md, slug):
    """Link people named in an article to their profiles in the family tree (tree.html#<family>:<id>).
    Names come from source/articles/people.json. Each person is linked once per ## section, at the first mention;
    headings, images and existing links are left alone."""
    names = PEOPLE.get(slug)
    if not names:
        return md
    order = sorted(names, key=len, reverse=True)
    pats = {n: re.compile(r"(?<!" + _LETTER + r")" + re.escape(n) + r"(?!" + _LETTER + r")") for n in order}
    done, out = set(), []
    for ln in md.split("\n"):
        if ln.startswith("## "):
            done = set()
        if not ln.strip() or ln.startswith("#") or ln.lstrip().startswith("![") or ln.startswith("{{"):
            out.append(ln); continue
        keep = []
        def hold(t):
            keep.append(t)
            return f"\x01{len(keep) - 1}\x01"
        ln = re.sub(r"\[[^\]]*\]\([^)]*\)", lambda m: hold(m.group(0)), ln)
        for n in order:
            ref = names[n]
            m = None if ref in done else pats[n].search(ln)
            if m:
                ln = ln[:m.start()] + hold(f"[{n}](tree.html#{ref})") + ln[m.end():]
                done.add(ref)
        ln = re.sub(r"\x01(\d+)\x01", lambda m: keep[int(m.group(1))], ln)
        out.append(ln)
    return "\n".join(out)

ALT = {}  # source/articles/alt.json: alt text for uncaptioned images, loaded in main()

def render(md, slug):
    out, toc, used = [], [], set()
    # {{include file.md}} pulls in a generated fragment (e.g. the village list written by build_article_maps.py)
    md = re.sub(r"^\{\{include ([\w./-]+)\}\}$", lambda m: (SRC / m.group(1)).read_text().rstrip() if (SRC / m.group(1)).exists() else "", md, flags=re.M)
    lines = md.split("\n")
    i = 0
    def flush_para(buf):
        if buf:
            out.append("<p>" + "<br>".join(inline(x) for x in buf) + "</p>")
    buf = []
    icon = ""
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
                out.append(f"<h{lvl} id=\"{hid}\" class=\"mr\">{icon}{inline(t)}</h{lvl}>")
            icon = ""
            i += 1; continue
        if ln.strip() == "---":
            flush_para(buf); buf = []; out.append("<hr>"); i += 1; continue
        m = re.match(r"^!\[(.*?)\]\((.*?)\)$", ln.strip())
        if m:
            flush_para(buf); buf = []
            # an untitled SVG icon (file name containing "icon") right before a heading sits on the heading's line
            nxt = next((x for x in lines[i + 1:] if x.strip()), "")
            if not m.group(1) and "icon" in m.group(2) and m.group(2).endswith(".svg") and (SRC / m.group(2)).exists() and re.match(r"^#{2,3} ", nxt):
                icon = (SRC / m.group(2)).read_text()
                i += 1; continue
            if m.group(2).endswith(".svg") and (SRC / m.group(2)).exists():
                # maps drawn by build_article_maps.py: inline them so their Marathi labels use the page's fonts
                cap = f"<figcaption class=\"mr\">{inline(m.group(1))}</figcaption>" if m.group(1) else ""
                out.append(f"<figure class=\"map\">{(SRC / m.group(2)).read_text()}{cap}</figure>")
                i += 1; continue
            src = f"data/articles/{m.group(2)}" if not m.group(2).startswith("http") else m.group(2)
            cap = f"<figcaption class=\"mr\">{inline(m.group(1))}</figcaption>" if m.group(1) else ""
            alt = m.group(1) or ALT.get(m.group(2), "")
            enh = enhanced(m.group(2))
            if enh:  # restored copy made by tools/restore_photos.py: show it, link to the scan
                note = "<span class=\"restored\">Restored and coloured by computer, not the original photograph · <a href=\"" + html.escape(src) + "\">see the original scan</a> · <a href=\"/correct.html?n=" + html.escape(urllib.parse.quote("Photo: " + os.path.basename(src))) + "\">suggest a correction</a></span>"
                cap = cap.replace("</figcaption>", "<br>" + note + "</figcaption>") if cap else f"<figcaption>{note}</figcaption>"
                src = f"data/articles/{enh}"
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

# Language versions. Each article has a mixed text (<slug>.md, as first published) and may have
# en/<slug>.md and mr/<slug>.md. "orig" in index.json says which language the mixed text is mostly in.
# Missing versions: the original language falls back to the mixed text; English articles that only
# keep names in Devanagari get an automatic English version with the names in English letters.
LANGS = ("en", "mr")

def auto_en(md, title=None):
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from translit import tr
    over = json.loads((SRC / "names-en.json").read_text()) if (SRC / "names-en.json").exists() else {}
    def run(m):
        t = m.group(0)
        return over.get(t) or " ".join(over.get(w) or tr(w) for w in t.split(" "))
    if title:
        md = re.sub(r"^# .*$", lambda m: "# " + title, md, count=1, flags=re.M)
    return re.sub(r"[\u0900-\u097F]+(?: [\u0900-\u097F]+)*", run, md)

def enhanced(im):
    """Path (relative to source/articles) of the restored copy of an image, if there is one."""
    if im.startswith("http") or im.endswith(".svg"):
        return None
    e = Path(im).parent / "enhanced" / (Path(im).stem + ".jpg")
    return e.as_posix() if (SRC / e).is_file() else None


def copy_imgs(md):
    for im in set(re.findall(r"!\[[^\]]*\]\(([^)h][^)]*)\)", md)):
        for f in [im] + ([enhanced(im)] if enhanced(im) else []):
            d = DST / f
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(SRC / f, d)

def main():
    if not (SRC / "index.json").exists():
        return 0
    if DST.exists():
        shutil.rmtree(DST)
    DST.mkdir(parents=True)
    for l in LANGS:
        (DST / l).mkdir()
    idx = json.loads((SRC / "index.json").read_text())
    if (SRC / "alt.json").exists():
        ALT.update(json.loads((SRC / "alt.json").read_text()))
    if (SRC / "people.json").exists():
        PEOPLE.update({k: v for k, v in json.loads((SRC / "people.json").read_text()).items() if not k.startswith("_")})
    for a in idx:
        md = link_people(month_year((SRC / f"{a['slug']}.md").read_text()), a["slug"])
        body, toc = render(md, a["slug"])
        (DST / f"{a['slug']}.html").write_text(body)
        a["toc"] = toc
        a["words"] = len(re.findall(r"\S+", md))
        copy_imgs(md)
        a["langs"] = {}
        if a.get("summary") and "summary_en" not in a:
            a["summary_en"] = auto_en(a["summary"])
        for l in LANGS:
            f = SRC / l / f"{a['slug']}.md"
            if f.exists():
                lmd, how = link_people(month_year(f.read_text()), a["slug"]), "full"
            elif l == "en" and a.get("orig") == "en":
                lmd, how = auto_en(md, a.get("title_en")), "auto"
            elif a.get("orig") == l:
                lmd, how = md, "orig"
            else:
                continue
            lbody, ltoc = render(lmd, a["slug"])
            (DST / l / f"{a['slug']}.html").write_text(lbody.replace('src="data/articles/', 'src="data/articles/'))
            copy_imgs(lmd)
            a["langs"][l] = how
            a[f"toc_{l}"] = ltoc
            a[f"words_{l}"] = len(re.findall(r"\S+", lmd))
    (DST / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=1))
    print(f"articles: {len(idx)}; " + ", ".join(f"{l}: {sum(1 for a in idx if l in a['langs'])}" for l in LANGS))
    return len(idx)

if __name__ == "__main__":
    main()
