#!/usr/bin/env python3
"""Draw modern versions of the maps printed in the 1978 book (pp. 133-136 of the opening section) as SVG files
for the articles.

    python3 tools/build_article_maps.py     # run after build_map.py (build_site.py calls it)

Inputs:  data/india.geojson (India outline after the Survey of India, with states),
         source/map/konkan-districts.geojson (district boundaries, Census 2011, DataMeet),
         source/map/places.tsv, source/map/families.tsv, data/map.json
Outputs: source/articles/img/map-india.svg        India: undivided Ratnagiri district, Velneshwar and where Gokhales lived in 1978
         source/articles/img/map-ratnagiri.svg    Ratnagiri district as in 1978 (today Ratnagiri + Sindhudurg) with the
                                                  home villages of the घराणी
         source/articles/img/map-dhaulvalli.svg   Dhaulvalli and the places its families moved to
         source/articles/ratnagiri-villages.md    the list of home villages (the book's p. 135), included by the article
The SVGs carry no fonts of their own; build_articles.py inlines them so they use the site's Marathi fonts.
"""
import html, json, math, re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "source/articles/img"

INK, MUTE, LAND, SEA, LINE = "#1d2b3a", "#5f6f82", "#f7f3e8", "#d6e7f3", "#9aa6b5"
GOLD, RED, BLUE = "#e7b85b", "#c2413b", "#1769aa"


def places():
    P = {}
    for line in (ROOT / "source/map/places.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            f = line.split("\t")
            P[f[0]] = {"id": f[0], "en": f[1], "mr": f[2], "region": f[3], "lat": float(f[4]), "lon": float(f[5]), "conf": f[6],
                       "alias": [a for a in (f[7].split("|") if len(f) > 7 else []) if "@" not in a]}
    return P


def lookup(P):
    by = {}
    for p in P.values():
        for k in [p["mr"], p["en"]] + p["alias"]:
            by.setdefault(k.strip(), p)
    return by


def homes(P):
    by = lookup(P)
    out = defaultdict(list)
    for line in (ROOT / "source/map/families.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            fam, home = line.split("\t")[:2]
            if home in by:
                out[by[home]["id"]].append(fam)
    return out


class Proj:
    def __init__(self, lon0, lon1, lat0, lat1, width, pad=0):
        self.lon0, self.lat1 = lon0, lat1
        self.k = width / ((lon1 - lon0) * math.cos(math.radians((lat0 + lat1) / 2)))
        self.c = math.cos(math.radians((lat0 + lat1) / 2))
        self.w, self.h = width, (lat1 - lat0) * self.k

    def xy(self, lon, lat):
        return (lon - self.lon0) * self.c * self.k, (self.lat1 - lat) * self.k


def path(geom, pr):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    d = []
    for poly in polys:
        for ring in poly:
            pts = [pr.xy(x, y) for x, y in ring]
            d.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z")
    return "".join(d)


def esc(s):
    return html.escape(str(s), quote=True)


class Labels:
    """Greedy placement: try right, left, above, below; skip a label that would overlap one already placed."""
    def __init__(self, w, h):
        self.boxes, self.w, self.h = [], w, h

    def place(self, x, y, text, size, r=4, bold=False):
        tw = len(text) * size * (0.52 if re.search(r"[ऀ-ॿ]", text) else 0.55) * (1.08 if bold else 1)
        th = size * 1.15
        cands = ((r + 3, size * .35, "start"), (-r - 3, size * .35, "end"), (0, -r - 4, "middle"), (0, r + size + 1, "middle"),
                 (r + 2, -r, "start"), (-r - 2, -r, "end"), (r + 2, r + size, "start"), (-r - 2, r + size, "end"),
                 (-r - 26, size * .35, "end"), (r + 26, size * .35, "start"))
        for dx, dy, anchor in cands:
            x0 = x + dx - (tw if anchor == "end" else tw / 2 if anchor == "middle" else 0)
            y0 = y + dy - size
            b = (x0, y0, x0 + tw, y0 + th)
            if b[0] < 2 or b[2] > self.w - 2 or b[1] < 2 or b[3] > self.h - 2:
                continue
            if any(not (b[2] < o[0] or b[0] > o[2] or b[3] < o[1] or b[1] > o[3]) for o in self.boxes):
                continue
            self.boxes.append(b)
            return f'<text x="{x + dx:.1f}" y="{y + dy:.1f}" text-anchor="{anchor}" font-size="{size}"{" font-weight=\"700\"" if bold else ""}>{esc(text)}</text>'
        if not bold:
            return ""
        # crowded spot: put an important label further out with a leader line
        for dx, dy, anchor in ((-r - 45, -10, "end"), (-r - 45, 22, "end"), (-r - 70, 6, "end"), (r + 45, -14, "start"), (r + 45, 26, "start"), (0, -r - 34, "middle"), (0, r + 40, "middle")):
            x0 = x + dx - (tw if anchor == "end" else tw / 2 if anchor == "middle" else 0)
            b = (x0, y + dy - size, x0 + tw, y + dy - size + th)
            if b[0] < 2 or b[2] > self.w - 2 or b[1] < 2 or b[3] > self.h - 2:
                continue
            if any(not (b[2] < o[0] or b[0] > o[2] or b[3] < o[1] or b[1] > o[3]) for o in self.boxes):
                continue
            self.boxes.append(b)
            lx, ly = x + dx, y + dy - size * .35
            return (f'<path d="M{x:.1f},{y:.1f}L{lx:.1f},{ly:.1f}" stroke="{INK}" stroke-width=".8" fill="none"/>'
                    f'<text x="{x + dx + (-2 if anchor == "end" else 2 if anchor == "start" else 0):.1f}" y="{y + dy:.1f}" text-anchor="{anchor}" font-size="{size}" font-weight="700">{esc(text)}</text>')
        return ""

    def block(self, x, y, r):
        self.boxes.append((x - r, y - r, x + r, y + r))


def svg(w, h, body, title, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" role="img" aria-labelledby="t d" class="bookmap">'
            f'<title id="t">{esc(title)}</title><desc id="d">{esc(desc)}</desc>'
            f'<style>text{{font-family:Mukta,"Tiro Devanagari Marathi","Noto Sans Devanagari",sans-serif;fill:{INK};paint-order:stroke;stroke:#fff;stroke-width:3px;stroke-linejoin:round}}'
            f'.sea{{fill:{SEA}}}.land{{fill:{LAND};stroke:#55657a;stroke-width:1.2}}.st{{fill:none;stroke:{LINE};stroke-width:.7}}'
            f'.note{{fill:{MUTE};font-size:12px}}</style>{body}</svg>\n')


def legend_box(x, y, rows, w=250):
    h = 14 + 22 * len(rows)
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#fff" fill-opacity=".9" stroke="{LINE}"/>']
    for i, (sym, text) in enumerate(rows):
        cy = y + 18 + 22 * i
        out.append(sym(x + 16, cy) + f'<text x="{x + 32}" y="{cy + 5}" font-size="14">{esc(text)}</text>')
    return "".join(out)

RAIL = "#7a6a55"
# Towns on the book's India map (p. 133). An empty Marathi name is an unlabelled junction the route passes through.
BOOK_TOWNS = {
    "amritsar": ("अमृतसर", 74.87, 31.63), "pathankot": ("पठाणकोट", 75.65, 32.27), "bathinda": ("भटिंडा", 74.95, 30.21),
    "ambala": ("अंबाला", 76.78, 30.38), "kurukshetra": ("कुरुक्षेत्र", 76.85, 29.97), "panipat": ("पानिपत", 76.97, 29.39),
    "delhi": ("दिल्ली", 77.21, 28.64), "ghaziabad": ("गाझियाबाद", 77.44, 28.67), "moradabad": ("मोरादाबाद", 78.77, 28.84),
    "lucknow": ("लखनौ", 80.95, 26.85), "agra": ("आग्रा", 78.01, 27.18), "gwalior": ("ग्वाल्हेर", 78.18, 26.22),
    "jhansi": ("", 78.57, 25.45), "allahabad": ("अलाहाबाद", 81.85, 25.44), "mughalsarai": ("मोगलसराई", 83.12, 25.28),
    "kota": ("कोटा", 75.83, 25.18), "nagda": ("नागदा", 75.42, 23.46), "ratlam": ("रतलाम", 75.04, 23.33),
    "ujjain": ("उज्जैन", 75.78, 23.18), "indore": ("इंदूर", 75.86, 22.72), "bhopal": ("भोपाळ", 77.41, 23.26),
    "itarsi": ("इटारसी", 77.76, 22.61), "jabalpur": ("जबलपूर", 79.94, 23.18), "khandwa": ("खांडवा", 76.35, 21.83),
    "bhusawal": ("भुसावळ", 75.78, 21.05), "chalisgaon": ("चाळीसगाव", 75.01, 20.46), "akola": ("अकोला", 77.0, 20.7),
    "amravati": ("अमरावती", 77.75, 20.93), "nagpur": ("नागपूर", 79.09, 21.15), "raipur": ("रायपूर", 81.63, 21.25),
    "bilaspur": ("बिलासपूर", 82.15, 22.08), "tatanagar": ("टाटानगर", 86.2, 22.8), "kolkata": ("कलकत्ता", 88.36, 22.57),
    "vadodara": ("", 73.18, 22.3), "surat": ("", 72.83, 21.17),
    "kalyan": ("कल्याण", 73.13, 19.24), "mumbai": ("मुंबई", 72.83, 18.94), "pune": ("पुणे", 73.86, 18.52),
    "daund": ("दौंड", 74.58, 18.46), "solapur": ("सोलापूर", 75.91, 17.66), "wadi": ("", 76.98, 17.06),
    "secunderabad": ("सिकंदराबाद", 78.5, 17.44), "kazipet": ("काझीपेट", 79.5, 17.98), "vijayawada": ("विजयवाडा", 80.62, 16.51),
    "miraj": ("मिरज", 74.64, 16.82), "sangli": ("सांगली", 74.58, 16.85), "kolhapur": ("कोल्हापूर", 74.24, 16.7),
    "londa": ("", 74.51, 15.46), "goa": ("गोवा", 73.95, 15.27), "guntakal": ("", 77.37, 15.17), "renigunta": ("", 79.51, 13.64),
    "madras": ("मद्रास", 80.27, 13.08), "bangalore": ("बंगलोर", 77.59, 12.97), "mysore": ("म्हैसूर", 76.64, 12.3),
    "mangalore": ("मंगलोर", 74.86, 12.87), "hassan": ("", 76.1, 13.0), "trichy": ("", 78.69, 10.8), "rameshwaram": ("रामेश्वर", 79.31, 9.29),
    "ratnagiri": ("", 73.31, 16.99), "velneshwar": ("", 73.204, 17.376),
}
BOOK_ROUTES = [
    ["pathankot", "amritsar", "ambala", "kurukshetra", "panipat", "delhi"], ["bathinda", "delhi"],
    ["delhi", "ghaziabad", "moradabad", "lucknow", "mughalsarai", "kolkata"],
    ["delhi", "agra", "gwalior", "jhansi", "bhopal", "itarsi"], ["agra", "kota", "nagda", "ujjain", "bhopal"],
    ["nagda", "ratlam", "vadodara", "surat", "mumbai"], ["ujjain", "indore"], ["agra", "allahabad", "mughalsarai"],
    ["allahabad", "jabalpur", "itarsi", "khandwa", "bhusawal", "chalisgaon", "kalyan", "mumbai"],
    ["bhusawal", "akola", "amravati", "nagpur", "raipur", "bilaspur", "tatanagar", "kolkata"],
    ["nagpur", "kazipet", "vijayawada", "madras"], ["kazipet", "secunderabad", "wadi"],
    ["kalyan", "pune", "daund", "solapur", "wadi", "guntakal", "renigunta", "madras"],
    ["pune", "miraj", "kolhapur"], ["miraj", "sangli"], ["miraj", "londa", "goa"],
    ["madras", "bangalore", "mysore"], ["bangalore", "hassan", "mangalore"], ["madras", "trichy", "rameshwaram"],
]
BOOK_LAST_LEG = [["mumbai", "velneshwar"], ["kolhapur", "ratnagiri", "velneshwar"]]


def map_india(P, M):
    india = json.loads((ROOT / "data/india.geojson").read_text())
    dist = json.loads((ROOT / "source/map/konkan-districts.geojson").read_text())
    pr = Proj(67.5, 97.8, 6.5, 37.3, 760)
    W, H = pr.w, pr.h
    b = [f'<rect class="sea" width="{W:.0f}" height="{H:.0f}"/>']
    for f in india["features"]:
        if f["properties"]["kind"] == "country":
            b.append(f'<path class="land" d="{path(f["geometry"], pr)}"/>')
    for f in india["features"]:
        if f["properties"]["kind"] == "state":
            b.append(f'<path class="st" d="{path(f["geometry"], pr)}"/>')
    for f in dist["features"]:
        if f["properties"]["name"] in ("Ratnagiri", "Sindhudurg"):
            b.append(f'<path d="{path(f["geometry"], pr)}" fill="{GOLD}" stroke="#9a6a10" stroke-width=".8"/>')
    # where family members lived in 1978
    cnt = defaultdict(int)
    for r in M["people"]:
        if r[10] and r[8] >= 0:
            cnt[r[8]] += 1
    L = Labels(W, H)
    mx = max(cnt.values())
    dots = []
    for i, n in sorted(cnt.items(), key=lambda kv: -kv[1]):
        pl = M["places"][i]
        if not (67 < pl[5] < 98 and 6 < pl[4] < 37):
            continue
        x, y = pr.xy(pl[5], pl[4])
        r = 1.6 + 9 * math.sqrt(n / mx)
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{BLUE}" fill-opacity=".55" stroke="#fff" stroke-width=".6"/>')
    dots_at = len(b)
    b += dots
    vx, vy = pr.xy(P["velneshwar"]["lon"], P["velneshwar"]["lat"])
    b.append(f'<path d="M{vx:.1f},{vy - 9:.1f}l2.6,6.2 6.6.5-5 4.3 1.6 6.5-5.8-3.5-5.8 3.5 1.6-6.5-5-4.3 6.6-.5z" fill="{RED}" stroke="#fff" stroke-width="1"/>')
    L.block(vx, vy, 9)
    lab = [L.place(vx, vy, "वेळणेश्वर", 15, 9, True)]
    rx, ry = pr.xy(73.6, 16.4)
    lab.append(L.place(rx + 4, ry, "रत्नागिरी जिल्हा (१९७८)", 13, 6))
    # The book's own map (p. 133) names the towns where Gokhales mainly lived and the railway routes from
    # there towards Velneshwar. Redrawn here on the modern outline; the routes follow the book, the lines are schematic.
    xy = {k: pr.xy(lon, lat) for k, (_, lon, lat) in BOOK_TOWNS.items()}
    rail = []
    for chain in BOOK_ROUTES:
        d = "M" + "L".join(f"{xy[k][0]:.1f},{xy[k][1]:.1f}" for k in chain)
        rail.append(f'<path d="{d}" fill="none" stroke="{RAIL}" stroke-width="2.6" stroke-linejoin="round"/>'
                    f'<path d="{d}" fill="none" stroke="#fff" stroke-width="1.2" stroke-dasharray="4 4" stroke-linejoin="round"/>')
    for chain in BOOK_LAST_LEG:
        d = "M" + "L".join(f"{xy[k][0]:.1f},{xy[k][1]:.1f}" for k in chain)
        rail.append(f'<path d="{d}" fill="none" stroke="{RED}" stroke-width="1.8" stroke-dasharray="5 3"/>')
    b[dots_at:dots_at] = rail
    for k, (mr, lon, lat) in BOOK_TOWNS.items():
        if not mr:
            continue
        x, y = xy[k]
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="#fff" stroke="{INK}" stroke-width="1.3"/>')
        L.block(x, y, 2.6)
    for k, (mr, lon, lat) in BOOK_TOWNS.items():
        if mr:
            lab.append(L.place(*xy[k], mr, 12, 3))
    b += lab
    b.append(legend_box(W - 330, H - 160, [
        (lambda x, y: f'<path d="M{x},{y - 8}l2.4,5.6 6,.5-4.6 3.9 1.5 5.9-5.3-3.2-5.3 3.2 1.5-5.9-4.6-3.9 6-.5z" fill="{RED}"/>', "वेळणेश्वर, गोखले कुलाचे मूळ स्थान"),
        (lambda x, y: f'<rect x="{x - 7}" y="{y - 6}" width="14" height="12" fill="{GOLD}" stroke="#9a6a10"/>', "रत्नागिरी जिल्हा (१९७८ च्या सीमा)"),
        (lambda x, y: f'<circle cx="{x}" cy="{y}" r="6" fill="{BLUE}" fill-opacity=".55"/>', "१९७८ मध्ये हयात गोखले (वर्तुळ = संख्या)"),
        (lambda x, y: f'<path d="M{x - 9},{y}h18" stroke="{RAIL}" stroke-width="2.6"/><path d="M{x - 9},{y}h18" stroke="#fff" stroke-width="1.2" stroke-dasharray="4 4"/><circle cx="{x}" cy="{y}" r="2.6" fill="#fff" stroke="{INK}" stroke-width="1.3"/>', "मूळ ग्रंथातील ठिकाणे व रेल्वे मार्ग"),
        (lambda x, y: f'<path d="M{x - 9},{y}h18" stroke="{RED}" stroke-width="1.8" stroke-dasharray="5 3"/>', "शेवटचा टप्पा: मुंबई / कोल्हापूरहून वेळणेश्वर"),
    ], 318))
    b.append(f'<text class="note" x="{W - 10:.0f}" y="{H - 10:.0f}" text-anchor="end">भारताची सीमा: Survey of India प्रमाणे (DataMeet, CC BY 4.0)</text>')
    return svg(W, H, "".join(b), "भारताचा नकाशा: गोखल्यांची निवासाची प्रमुख ठिकाणे आणि तेथून वेळणेश्वरला जाण्याचा मार्ग",
               "Map of India redrawn from the book: the towns where Gokhales mainly lived, the railway routes from them towards Velneshwar, the undivided Ratnagiri district, and circles showing where family members lived in 1978.")


def ratnagiri_area(dist):
    from_names = [f for f in dist["features"] if f["properties"]["name"] in ("Ratnagiri", "Sindhudurg")]

    def inside(lon, lat):
        for k in range(8):  # coastal villages can fall just outside the simplified coastline: nudge inland
            r = _inside(lon + 0.02 * k, lat)
            if r:
                return r
        return None

    def _inside(lon, lat):
        for f in from_names:
            g = f["geometry"]
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            for poly in polys:
                ring = poly[0]
                c = False
                j = len(ring) - 1
                for i in range(len(ring)):
                    xi, yi = ring[i]
                    xj, yj = ring[j]
                    if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
                        c = not c
                    j = i
                if c:
                    return f["properties"]["name"]
        return None
    return inside


TALUKAS = [("मंडणगड", 73.25, 17.99), ("दापोली", 73.186, 17.758), ("खेड", 73.397, 17.718), ("गुहागर", 73.193, 17.484), ("चिपळूण", 73.516, 17.533),
           ("संगमेश्वर", 73.552, 17.187), ("रत्नागिरी", 73.312, 16.99), ("लांजा", 73.55, 16.86), ("राजापूर", 73.519, 16.654), ("देवगड", 73.38, 16.383),
           ("कणकवली", 73.71, 16.27), ("वैभववाडी", 73.83, 16.5), ("मालवण", 73.468, 16.059), ("कुडाळ", 73.69, 16.01), ("सावंतवाडी", 73.821, 15.905),
           ("वेंगुर्ले", 73.632, 15.861), ("दोडामार्ग", 74.0, 15.75)]

# The book's list of villages with Gokhale households in Ratnagiri district (p. 135), by taluka, in the book's order.
# The second item is the place id in source/map/places.tsv, or None where the village is not placed yet.
BOOK_VILLAGES = [
    ("दापोली", "Dapoli", [("आडे पाडले", "aade"), ("आंजर्ले", "anjarle"), ("मुरुड", "murud-dapoli"), ("गिम्हवणे", "gimhavane"), ("कोळथरे", "kolthare")]),
    ("खेड", "Khed", []),
    ("गुहागर", "Guhagar", [("वेळंदूर", "velandul"), ("पालशेत", "palshet"), ("वेळणेश्वर", "velneshwar")]),
    ("चिपळूण", "Chiplun", [("केतकी", "ketaki-bivali"), ("बिवली", "ketaki-bivali"), ("ताम्हनमळा", "tamhanmala"), ("परशुराम", "parshuram"), ("रावतळे", "ravtale")]),
    ("संगमेश्वर", "Sangameshwar", []),
    ("रत्नागिरी", "Ratnagiri", [("नेवरे", "nevare"), ("केळ्ये माजगाव", "kelye"), ("रत्नागिरी", "ratnagiri"), ("सोमेश्वर", "someshwar"), ("कोळवे", None),
                                ("गोळप", "golap"), ("पावस", "pawas"), ("मावळंगे", "mavlange")]),
    ("राजापूर", "Rajapur", [("आडिवरे", "adivare"), ("नाटे", "nate-rajapur"), ("वाकाळे", None), ("अणसुरे", "ansure"), ("धाऊलवल्ली", "dhaulvalli"),
                            ("वाडामारवेल", "wada-marvel"), ("दळे", "dale"), ("होळी", "holi"), ("कुवेशी", "kuveshi"), ("देवाचे गोठणे", "devache-gothane"),
                            ("केळवडे", None), ("राजापूर", "rajapur"), ("गोवळ", "goval"), ("शेढे", None), ("डोंगर", "dongar"), ("तारळ", "taral"),
                            ("जुवाठी", "juvathi"), ("ओणी", "oni"), ("तळेखाजण", "talekhajan"), ("पूंदावण", None)]),
    ("देवगड", "Devgad", [("विजयदुर्ग", "vijaydurg"), ("गिर्ये", "gire"), ("खोल", "khol"), ("देवगड", "devgad"), ("सौंदळे", None), ("मुटाट", "mutat"),
                          ("बापर्डे", "baparde"), ("मणचे", "manche"), ("पोंभुर्ले", "pombhurle"), ("कोर्ले", "korle")]),
    ("मालवण", "Malvan", [("आचरे", "achare"), ("कांदळ (कांदळगाव)", "kandal")]),
    ("वेंगुर्ले (पेटा)", "Vengurle (peta)", [("दाभोली", "dabholi"), ("वेंगुर्ले", "vengurle")]),
    ("सावंतवाडी", "Sawantwadi", [("बेतोरे", None), ("आजगाव", "ajgaon")]),
]


def map_ratnagiri(P, H_):
    dist = json.loads((ROOT / "source/map/konkan-districts.geojson").read_text())
    inside = ratnagiri_area(dist)
    pr = Proj(72.85, 74.45, 15.55, 18.15, 700)
    W, H = pr.w, pr.h
    b = [f'<rect class="sea" width="{W:.0f}" height="{H:.0f}"/>']
    for f in dist["features"]:
        n = f["properties"]["name"]
        hi = n in ("Ratnagiri", "Sindhudurg")
        b.append(f'<path d="{path(f["geometry"], pr)}" fill="{"#fbf3df" if hi else LAND}" stroke="{"#55657a" if hi else LINE}" stroke-width="{1.4 if hi else .8}"/>')
    L = Labels(W, H)
    lab = []
    for name, x0, y0, sz in (("सातारा", 73.95, 17.75, 13), ("कोल्हापूर", 74.15, 16.75, 13), ("रायगड (कुलाबा)", 73.15, 18.05, 13), ("गोवा", 74.1, 15.6, 13),
                             ("बेळगाव", 74.35, 15.95, 13), ("अरबी समुद्र", 72.95, 16.6, 15)):
        x, y = pr.xy(x0, y0)
        lab.append(f'<text x="{x:.0f}" y="{y:.0f}" font-size="{sz}" fill="{MUTE}" font-style="italic">{esc(name)}</text>')
        L.boxes.append((x - 2, y - sz, x + len(name) * sz * .55, y + 3))
    for name, lon, lat in TALUKAS:
        x, y = pr.xy(lon, lat)
        b.append(f'<rect x="{x - 3:.1f}" y="{y - 3:.1f}" width="6" height="6" fill="#fff" stroke="{INK}" stroke-width="1.2"/>')
        L.block(x, y, 3)
    vil = sorted(((P[pid], fams) for pid, fams in H_.items() if inside(P[pid]["lon"], P[pid]["lat"])), key=lambda v: -len(v[1]))
    for p, fams in vil:
        x, y = pr.xy(p["lon"], p["lat"])
        r = 4 + 3.2 * math.sqrt(len(fams))
        col = RED if p["id"] == "velneshwar" else BLUE
        dash = ' stroke-dasharray="3 2" stroke="#222"' if p["conf"] == "l" else ' stroke="#fff"'
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{col}" fill-opacity=".8"{dash} stroke-width="1.2"/>')
        L.block(x, y, r)
    extra = []
    for _, _, vs in BOOK_VILLAGES:
        for name, pid in vs:
            if pid and pid not in H_ and pid not in [e[1] for e in extra] and inside(P[pid]["lon"], P[pid]["lat"]):
                x, y = pr.xy(P[pid]["lon"], P[pid]["lat"])
                b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="#fff" stroke="{BLUE}" stroke-width="1.6"/>')
                L.block(x, y, 3.6)
                extra.append((name, pid, x, y))
    for p, fams in vil:
        x, y = pr.xy(p["lon"], p["lat"])
        r = 4 + 3.2 * math.sqrt(len(fams))
        t = p["mr"] + (f" ({len(fams)})" if len(fams) > 1 else "")
        lab.append(L.place(x, y, t, 14 if len(fams) > 2 else 12.5, r, len(fams) > 2))
    for name, pid, x, y in extra:
        lab.append(L.place(x, y, name, 11.5, 3.6))
    for name, lon, lat in TALUKAS:
        x, y = pr.xy(lon, lat)
        lab.append(L.place(x, y, name, 12, 3))
    b += lab
    b.append(legend_box(W - 292, 14, [
        (lambda x, y: f'<circle cx="{x}" cy="{y}" r="7" fill="{BLUE}" fill-opacity=".8"/>', "घराण्याचे मूळ गाव (कंसात घराणी)"),
        (lambda x, y: f'<circle cx="{x}" cy="{y}" r="7" fill="{RED}" fill-opacity=".8"/>', "वेळणेश्वर"),
        (lambda x, y: f'<circle cx="{x}" cy="{y}" r="6" fill="none" stroke="#222" stroke-dasharray="3 2"/>', "जागा अंदाजे, निश्चित करायची"),
        (lambda x, y: f'<circle cx="{x}" cy="{y}" r="3.6" fill="#fff" stroke="{BLUE}" stroke-width="1.6"/>', "ग्रंथाच्या यादीतील इतर गोखले वस्ती"),
        (lambda x, y: f'<rect x="{x - 3}" y="{y - 3}" width="6" height="6" fill="#fff" stroke="{INK}"/>', "तालुक्याचे गाव (आजचे)"),
    ], 278))
    b.append(f'<text class="note" x="10" y="{H - 10:.0f}">जिल्हा सीमा: जनगणना २०११ (DataMeet, CC BY 4.0). १९७८ चा रत्नागिरी जिल्हा = आजचे रत्नागिरी व सिंधुदुर्ग जिल्हे.</text>')
    return svg(W, H, "".join(b), "रत्नागिरी जिल्हा (१९७८): गोखले घराण्यांची मूळ गावे",
               "Map of the old Ratnagiri district (today Ratnagiri and Sindhudurg) with the home village of each Gokhale family, sized by the number of families."), vil


def map_dhaulvalli(P, H_):
    dist = json.loads((ROOT / "source/map/konkan-districts.geojson").read_text())
    india = json.loads((ROOT / "data/india.geojson").read_text())
    by = lookup(P)
    fams = [f for f in H_.get("dhaulvalli", [])]
    # where each Dhaulvalli family went: the book's own "then …" notes and the places named in each family's record
    moves = defaultdict(set)
    for line in (ROOT / "source/map/families.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            parts = line.split("\t")
            if parts[0] in fams and len(parts) > 2:
                for w in re.split(r"[,;]|\bthen\b", parts[2]):
                    w = w.strip()
                    if w in by and by[w]["id"] != "dhaulvalli":
                        moves[by[w]["id"]].add(parts[0])
    for fam in fams:
        f = ROOT / f"source/gharane/{fam}/data.json"
        if f.exists():
            for pl in json.loads(f.read_text())["meta"].get("places", [])[:4]:
                if pl in by and by[pl]["id"] != "dhaulvalli":
                    moves[by[pl]["id"]].add(fam)
    pr = Proj(72.0, 77.6, 15.6, 22.5, 760)
    W, H = pr.w, pr.h
    b = [f'<rect class="sea" width="{W:.0f}" height="{H:.0f}"/>']
    for f in india["features"]:
        if f["properties"]["kind"] == "country":
            b.append(f'<path class="land" d="{path(f["geometry"], pr)}"/>')
    for f in india["features"]:
        if f["properties"]["kind"] == "state":
            b.append(f'<path class="st" d="{path(f["geometry"], pr)}"/>')
    for f in dist["features"]:
        if f["properties"]["name"] in ("Ratnagiri", "Sindhudurg"):
            b.append(f'<path d="{path(f["geometry"], pr)}" fill="{GOLD}" fill-opacity=".45" stroke="none"/>')
    d = P["dhaulvalli"]
    dx, dy = pr.xy(d["lon"], d["lat"])
    L = Labels(W, H)
    lines, dots, lab = [], [], []
    for pid, fs in sorted(moves.items(), key=lambda kv: -len(kv[1])):
        p = P[pid]
        if not (72.0 < p["lon"] < 77.6 and 15.6 < p["lat"] < 22.5):
            continue
        x, y = pr.xy(p["lon"], p["lat"])
        mx, my = (dx + x) / 2 + (y - dy) * .15, (dy + y) / 2 - (x - dx) * .15
        lines.append(f'<path d="M{dx:.1f},{dy:.1f}Q{mx:.1f},{my:.1f} {x:.1f},{y:.1f}" fill="none" stroke="{BLUE}" stroke-opacity=".7" stroke-width="{1.2 + .8 * len(fs):.1f}"/>')
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{BLUE}" stroke="#fff" stroke-width="1"/>')
        L.block(x, y, 4.5)
        lab.append((x, y, p["mr"] + " · " + ", ".join(sorted(fs, key=int))))
    b += lines + dots
    b.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="8" fill="{RED}" stroke="#fff" stroke-width="1.5"/>')
    L.block(dx, dy, 8)
    b.append(L.place(dx, dy, "धाऊलवल्ली (ता. राजापूर)", 15, 8, True))
    for x, y, t in lab:
        b.append(L.place(x, y, t, 12.5, 4.5))
    b.append(legend_box(W - 330, 14, [
        (lambda x, y: f'<circle cx="{x}" cy="{y}" r="7" fill="{RED}"/>', "धाऊलवल्ली"),
        (lambda x, y: f'<path d="M{x - 9},{y}h18" stroke="{BLUE}" stroke-width="3"/>', "घराणे पुढे जेथे गेले (अंक = घराणे क्र.)"),
    ], 316))
    b.append(f'<text class="note" x="10" y="{H - 10:.0f}">उत्तर भारतात गेलेली घराणी (उदा. अटधार, ग्वाल्हेर) नकाशाबाहेर आहेत.</text>')
    return svg(W, H, "".join(b), "धाऊलवल्ली आणि तेथून निघालेली गोखले घराणी",
               "Map showing Dhaulvalli in Rajapur taluka and lines to the places where the families that came from Dhaulvalli settled.")


# ---- p. 136: the village plan of Dhaulvalli, redrawn from the book's hand-drawn sketch ----
# Coordinates are pixel positions on the book's page (scan-maps/copy-p173.png), so the plan keeps the sketch's layout.
# It is a sketch, not a survey: nothing here is to scale.
DV_ROADS = [  # (points, kind)  kind: main road / village lane
    ([(415, 343), (470, 368), (512, 396), (545, 410), (620, 418), (720, 432), (820, 447), (945, 463)], "main"),
    ([(545, 410), (530, 460), (512, 520), (494, 590), (478, 640), (455, 705), (425, 770), (380, 830), (300, 900), (210, 975), (128, 1055)], "main"),
    ([(522, 505), (538, 580), (552, 650), (560, 712), (562, 760)], "lane"),
    ([(489, 630), (515, 670), (540, 712), (556, 750), (562, 768)], "lane"),
    ([(562, 768), (556, 830), (545, 880), (530, 930), (505, 1000), (478, 1060), (450, 1110), (400, 1152), (345, 1176), (285, 1196)], "lane"),
]
DV_STREAMS = [
    [(580, 470), (584, 540), (590, 620), (588, 690), (600, 720), (637, 748), (700, 655), (790, 560)],
    [(975, 825), (880, 852), (780, 888), (680, 918), (620, 940), (575, 965), (532, 1004), (510, 1060), (496, 1106)],
    [(610, 740), (598, 790), (585, 830), (580, 870), (560, 910), (545, 960), (536, 1000)],
]
# the creek: north bank from the frame edge to where the stream comes in, the stream's banks down to the frame,
# then the south bank (Jaitapur side) back to the frame edge
DV_CREEK = [(118, 1250), (178, 1232), (232, 1190), (274, 1214), (300, 1208), (382, 1190), (436, 1160), (496, 1106),
            (470, 1160), (454, 1202), (460, 1262), (490, 1310), (508, 1418), (337, 1418), (330, 1360), (322, 1298), (298, 1262),
            (268, 1244), (220, 1274), (160, 1304), (118, 1370)]
DV_ISLAND = [(388, 1380), (400, 1366), (420, 1372), (434, 1392), (424, 1408), (400, 1410), (386, 1398)]
DV_PATH = [(262, 1262), (290, 1222), (312, 1192), (360, 1172), (412, 1150), (450, 1118), (478, 1080), (500, 1022), (520, 960),
           (540, 900), (556, 850), (568, 790), (578, 730), (586, 680), (590, 634)]
DV_WADIS = {  # number: (x, y) of the dot on the sketch
    1: (523, 955), 2: (519, 925), 3: (540, 925), 4: (546, 898), 5: (568, 935), 6: (607, 870), 7: (630, 835), 8: (594, 905),
    9: (612, 812), 10: (655, 770), 11: (560, 752), 12: (554, 690), 13: (600, 655), 14: (585, 695), 15: (588, 628), 16: (543, 621),
    17: (565, 548), 18: (530, 800),
}
DV_NAMES = ["विश्वेश्वर", "काळे वठार", "लिंगायतवठार", "नवलादेवी", "दसुरेवाडी", "तेलीवाडी", "गुरववाडी", "दळवीवाडी", "पैलतडकर (गोखले)",
            "भाठले आंबेलकरवाडी", "जाखादेवी", "भाबलेवाडी", "ब्राह्मणदेव", "घडम", "वरचे वठार (गोखले)", "पोकळेवाडी", "आंबेलकरवाडी",
            "मधले वठार (गोखले)"]
DV_STAGE = {5: 2, 9: 3, 15: 3, 18: 3}  # second and third stages of Gokhale settlement; the first is at पारवाडी
DV_PLACES = [("भालवली", 640, 382, "start"), ("कुंभारवाडी", 560, 462, "end"), ("जोगवाडी", 612, 462, "start"), ("पारवाडी", 400, 1104, "end"),
             ("जैतापूर", 225, 1300, "middle"), ("जुने जैतापूर", 412, 1352, "middle"), ("तर बंदर", 238, 1172, "end")]


def map_dhaulvalli_plan():
    k = .74
    X = lambda x: (x - 112) * k + 8
    Y = lambda y: (y - 318) * k + 8
    pts = lambda ps: " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in ps)
    MW, H, W = X(705), Y(1420), 780
    b = [f'<rect width="{W}" height="{H + 8:.0f}" fill="#fff"/>',
         f'<clipPath id="dvclip"><rect x="8" y="8" width="{MW - 8:.0f}" height="{H - 8:.0f}"/></clipPath>',
         f'<rect x="8" y="8" width="{MW - 8:.0f}" height="{H - 8:.0f}" fill="{LAND}"/><g clip-path="url(#dvclip)">',
         f'<polygon points="{pts(DV_CREEK)}" fill="{SEA}" stroke="#7aa7c7" stroke-width="1.2"/>',
         f'<polygon points="{pts(DV_ISLAND)}" fill="{LAND}" stroke="#7aa7c7" stroke-width="1.2"/>']
    for st in DV_STREAMS:
        b.append(f'<polyline points="{pts(st)}" fill="none" stroke="#5b95c2" stroke-width="1.6" stroke-linejoin="round"/>')
    for ps, kind in DV_ROADS:
        w = 7 if kind == "main" else 5
        b.append(f'<polyline points="{pts(ps)}" fill="none" stroke="#8a7a62" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'
                 f'<polyline points="{pts(ps)}" fill="none" stroke="#fffdf6" stroke-width="{w - 2.6:.1f}" stroke-linejoin="round" stroke-linecap="round"/>')
    b.append(f'<polyline points="{pts(DV_PATH)}" fill="none" stroke="{RED}" stroke-width="2.2" stroke-dasharray="6 4"/>')
    b.append(f'<polyline points="{pts([(408, 1107), (430, 1140)])}" fill="none" stroke="{RED}" stroke-width="2.2" stroke-dasharray="4 3"/>')
    b.append(f'</g><rect x="8" y="8" width="{MW - 8:.0f}" height="{H - 8:.0f}" fill="none" stroke="{LINE}"/>')
    ax, ay = X(500), Y(1022)
    b.append(f'<path d="M{ax - 5:.1f},{ay + 6:.1f}L{ax + 1:.1f},{ay - 7:.1f}L{ax + 6:.1f},{ay + 7:.1f}z" fill="{RED}"/>')
    L = Labels(W, H)
    lab = []
    for txt, x, y, rot in (("मुसाकाजी–राजापूर रस्ता", 420, 790, -58), ("← आडिवऱ्याकडे", 448, 384, 27), ("राजापूरकडे →", 640, 405, 7),
                           ("मुसाकाजीकडे ↙", 175, 1015, -40), ("खाडी", 175, 1265, 0)):
        lab.append(f'<text x="{X(x):.1f}" y="{Y(y):.1f}" font-size="12" fill="{MUTE}" font-style="italic" text-anchor="middle" transform="rotate({rot} {X(x):.1f} {Y(y):.1f})">{esc(txt)}</text>')
    for txt, x, y, rot in (("जांभार नाडी", 556, 1060, -70), ("मारवेल नाडी", 478, 1225, -70)):
        lab.append(f'<text x="{X(x):.1f}" y="{Y(y):.1f}" font-size="11" fill="#3f7fb0" text-anchor="middle" transform="rotate({rot} {X(x):.1f} {Y(y):.1f})">{esc(txt)}</text>')
    for txt, x, y in (("फाटा क्र. १", 520, 500), ("फाटा क्र. २", 486, 630)):
        b.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="2.5" fill="{INK}"/>')
        lab.append(f'<text x="{X(x) - 7:.1f}" y="{Y(y) + 4:.1f}" font-size="11" text-anchor="end">{esc(txt)}</text>')
    for txt, x, y, anc in DV_PLACES:
        b.append(f'<circle cx="{X(x + (6 if anc == "end" else -6 if anc == "start" else 0)):.1f}" cy="{Y(y) - 4:.1f}" r="2.2" fill="{INK}"/>' if txt not in ("जैतापूर", "जुने जैतापूर", "तर बंदर", "पारवाडी") else "")
        lab.append(f'<text x="{X(x):.1f}" y="{Y(y):.1f}" font-size="12.5" text-anchor="{anc}">{esc(txt)}</text>')
    # Gokhale settlements
    fx, fy = X(408), Y(1107)
    b.append(f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="7" fill="{RED}" stroke="#fff" stroke-width="1.5"/>')
    for n, (x, y) in DV_WADIS.items():
        x, y = X(x), Y(y)
        st = DV_STAGE.get(n)
        if st == 2:
            b.append(f'<rect x="{x - 6:.1f}" y="{y - 6:.1f}" width="12" height="12" fill="{GOLD}" stroke="#7a5200" stroke-width="1.4"/>')
        elif st == 3:
            b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="#fff" stroke="{BLUE}" stroke-width="2"/><circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{BLUE}"/>')
        else:
            b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="#fff" stroke="{INK}" stroke-width="1.3"/>')
        L.block(x, y, 7 if st else 3.4)
    for n, (x, y) in DV_WADIS.items():
        st = DV_STAGE.get(n)
        lab.append(L.place(X(x), Y(y), str(n).translate(str.maketrans("0123456789", "०१२३४५६७८९")), 12 if st else 11, 7 if st else 3.4, bool(st)))
    b += lab
    # compass
    b.append(f'<g transform="translate(34 40)"><path d="M0,-22L8,6L0,0L-8,6z" fill="{INK}"/><text x="0" y="22" font-size="13" text-anchor="middle" font-weight="700">उ</text></g>')
    # side panel: title, legend, list
    px = MW + 22
    side = [f'<text x="{px}" y="34" font-size="19" font-weight="700">धाऊळवल्ली गावाचा नकाशा</text>',
            f'<text x="{px}" y="54" class="note">मूळ ग्रंथातील (पृ. १३६) रेखाटनावरून नव्याने काढलेला; प्रमाणात नाही.</text>']
    rows = [(lambda x, y: f'<circle cx="{x}" cy="{y}" r="7" fill="{RED}"/>', "गोखल्यांची पहिली वस्ती (पारवाडी)"),
            (lambda x, y: f'<rect x="{x - 6}" y="{y - 6}" width="12" height="12" fill="{GOLD}" stroke="#7a5200"/>', "दुसऱ्या टप्प्यातील वस्ती"),
            (lambda x, y: f'<circle cx="{x}" cy="{y}" r="7" fill="#fff" stroke="{BLUE}" stroke-width="2"/><circle cx="{x}" cy="{y}" r="3" fill="{BLUE}"/>', "तिसऱ्या टप्प्यातील वस्ती"),
            (lambda x, y: f'<path d="M{x - 10},{y}h20" stroke="{RED}" stroke-width="2.2" stroke-dasharray="6 4"/>', "वस्तीचा मार्ग (जैतापूर बंदरातून)"),
            (lambda x, y: f'<path d="M{x - 10},{y}h20" stroke="#8a7a62" stroke-width="6"/><path d="M{x - 10},{y}h20" stroke="#fffdf6" stroke-width="3.4"/>', "रस्ता"),
            (lambda x, y: f'<path d="M{x - 10},{y}h20" stroke="#5b95c2" stroke-width="1.6"/>', "नदी / नाला")]
    for i, (sym, t) in enumerate(rows):
        cy = 86 + 24 * i
        side.append(sym(px + 10, cy) + f'<text x="{px + 28}" y="{cy + 5}" font-size="13.5">{esc(t)}</text>')
    y0 = 86 + 24 * len(rows) + 22
    side.append(f'<text x="{px}" y="{y0}" font-size="14" font-weight="700">वाड्या</text>')
    for i, name in enumerate(DV_NAMES, 1):
        cy = y0 + 8 + 21 * i
        st = DV_STAGE.get(i)
        side.append(f'<text x="{px + 22}" y="{cy}" font-size="13" text-anchor="end" font-weight="{700 if st else 400}">{str(i).translate(str.maketrans("0123456789", "०१२३४५६७८९"))}</text>'
                    f'<text x="{px + 32}" y="{cy}" font-size="13"{" font-weight=\"700\"" if st else ""}>{esc(name)}</text>')
    b += side
    return svg(W, H + 8, "".join(b), "धाऊळवल्ली गावाचा नकाशा (मूळ ग्रंथ, पृ. १३६)",
               "Sketch plan of Dhaulvalli village redrawn from the book: roads from Jaitapur creek, the eighteen numbered wadis, the first Gokhale settlement at Parwadi, "
               "the second at Dasurewadi, and the third at Pailtadkar, Varche Vathar and Madhle Vathar, with the route of settlement from Jaitapur harbour.")


def main():
    P = places()
    M = json.loads((ROOT / "data/map.json").read_text())
    H_ = homes(P)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "map-india.svg").write_text(map_india(P, M), encoding="utf-8")
    s, vil = map_ratnagiri(P, H_)
    which = ratnagiri_area(json.loads((ROOT / "source/map/konkan-districts.geojson").read_text()))
    (OUT / "map-ratnagiri.svg").write_text(s, encoding="utf-8")
    (OUT / "map-dhaulvalli.svg").write_text(map_dhaulvalli(P, H_), encoding="utf-8")
    (OUT / "map-dhaulvalli-plan.svg").write_text(map_dhaulvalli_plan(), encoding="utf-8")
    fam_names = {}
    for f in (ROOT / "source/gharane").iterdir():
        if (f / "data.json").exists():
            m = json.loads((f / "data.json").read_text())["meta"]
            fam_names[m["number"]] = m.get("title_mr") or m.get("village_mr", "")
    home_of = {p["id"]: fams for p, fams in vil}
    link = lambda fams: ", ".join(f"[{n}](tree.html#{n})" for n in sorted(fams, key=int))
    listed = {pid for _, _, vs in BOOK_VILLAGES for _, pid in vs if pid}
    mr = ["| तालुका | ग्रंथातील गावे (पृ. १३५) | मूळ गाव असलेली घराणी |", "|---|---|---|"]
    en = ["| Taluka | Villages in the book's list (p. 135) | Families whose home village it is |", "|---|---|---|"]
    for tmr, ten, vs in BOOK_VILLAGES:
        if not vs:
            mr.append(f"| {tmr} | (यादीत गाव नाही) | |")
            en.append(f"| {ten} | (none listed) | |")
            continue
        names_mr = ", ".join(f"{str(i).translate(str.maketrans('0123456789', '०१२३४५६७८९'))}. {n}" for i, (n, _) in enumerate(vs, 1))
        names_en = ", ".join(f"{i}. {n}" + (f" ({P[pid]['en']})" if pid else "") for i, (n, pid) in enumerate(vs, 1))
        seen, fl = set(), []
        for n, pid in vs:
            if pid in home_of and pid not in seen:
                seen.add(pid)
                fl.append(f"{n}: {link(home_of[pid])}")
        mr.append(f"| {tmr} | {names_mr} | {'; '.join(fl)} |")
        en.append(f"| {ten} | {names_en} | {'; '.join(fl)} |")
    others = [(p, fams) for p, fams in vil if p["id"] not in listed]
    if others:
        mr.append("| यादीबाहेरील मूळ गावे | " + ", ".join(p["mr"] + (" *" if p["conf"] == "l" else "") for p, _ in sorted(others, key=lambda v: v[0]["mr"])) + " | "
                  + "; ".join(f"{p['mr']}: {link(f)}" for p, f in sorted(others, key=lambda v: v[0]["mr"])) + " |")
        en.append("| Home villages not in the list | " + ", ".join(f"{p['en']} ({p['mr']})" + (" *" if p["conf"] == "l" else "") for p, _ in sorted(others, key=lambda v: v[0]["en"])) + " | "
                  + "; ".join(f"{p['mr']}: {link(f)}" for p, f in sorted(others, key=lambda v: v[0]["en"])) + " |")
    (ROOT / "source/articles/ratnagiri-villages.md").write_text("\n".join(mr) + "\n", encoding="utf-8")
    (ROOT / "source/articles/ratnagiri-villages.en.md").write_text("\n".join(en) + "\n", encoding="utf-8")
    print(f"article maps: 4 SVGs, {len(vil)} home villages in the old Ratnagiri district")


if __name__ == "__main__":
    main()
