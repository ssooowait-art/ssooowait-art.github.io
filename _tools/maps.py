"""Location maps drawn as inline SVG from OpenStreetMap data.

  py -I _tools/maps.py     puts/refreshes the <!--map--> block in the hand-written articles
  hotel_pages.py imports hotel_figures() for the generated per-hotel pages.

geo.json            stations, subway lines and hotel coordinates
map_<region>.json   streets, water, parks, landmark buildings (built from Overpass by build_mapdata.py)
Distances are straight-line metres between coordinates.
"""
import json, math, pathlib, re, html

ROOT = pathlib.Path(__file__).resolve().parent.parent
GEO = json.loads((ROOT / "_tools" / "geo.json").read_text("utf-8"))
ST, HT = GEO["stations"], GEO["hotels"]
BASE = json.loads((ROOT / "_tools" / "map_fukuoka.json").read_text("utf-8"))
esc = html.escape
W, H = 360, 270
MX = 111320 * math.cos(math.radians(BASE["lat0"]))
MY = 110540

LINES = [("kuko", ["airport", "higashihie", "hakata", "gion", "nakasu", "tenjin", "akasaka", "ohori", "tojinmachi", "nishijin", "fujisaki"]),
         ("nanakuma", ["hakata", "kushida", "tenjinminami", "watanabe", "yakuin"])]
NEAR = ["hakata", "gion", "nakasu", "tenjin", "tenjinminami", "kushida", "nishitetsu", "watanabe", "akasaka", "higashihie",
        "nishijin", "tojinmachi"]
MAIN = ["hakata", "gion", "nakasu", "tenjin", "tenjinminami", "kushida", "higashihie", "nishitetsu", "akasaka", "watanabe"]
ROAD_M = [14, 20, 11, 6, 4]          # drawn width in metres per road class
ROAD_MIN = [1.6, 2.0, 1.2, 0.7, 0.5]  # and the least width in px


def xy(p):
    return (p["lon"] * MX, -p["lat"] * MY)


def dist(a, b):
    ax, ay = xy(a); bx, by = xy(b)
    return math.hypot(ax - bx, ay - by)


def fmt(m):
    if m < 950:
        return f"약 {max(50, round(m / 50) * 50)}m"
    return f"약 {m / 1000:.1f}km"


def nearest(p):
    k = min(NEAR, key=lambda s: dist(p, ST[s]))
    return k, dist(p, ST[k])


def figure(pins, frame=("hakata", "tenjin"), show=None, minspan=500, note="", lead=""):
    """pins: [(hotel key, label)]. frame: station keys that must be inside the picture.
    show: station keys to draw (default: the central stations). minspan: least width of the picture in metres."""
    single = len(pins) == 1
    pts = [xy(HT[k]) for k, _ in pins] + [xy(ST[s]) for s in frame]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    pad = max(x1 - x0, y1 - y0, minspan) * 0.16 + 50
    x0 -= pad; x1 += pad; y0 -= pad * 1.1; y1 += pad * 1.1
    sc = min(W / max(x1 - x0, minspan), H / max(y1 - y0, minspan * H / W))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    vx0, vx1, vy0, vy1 = cx - W / 2 / sc, cx + W / 2 / sc, cy - H / 2 / sc, cy + H / 2 / sc

    def T(x, y):
        return ((x - cx) * sc + W / 2, (y - cy) * sc + H / 2)

    def P(p):
        return T(*xy(p))

    def inside(q, m=4):
        return m <= q[0] <= W - m and m <= q[1] <= H - m

    def vis(f, m=40):
        xs, ys = f[0::2], f[1::2]
        return max(xs) >= vx0 - m and min(xs) <= vx1 + m and max(ys) >= vy0 - m and min(ys) <= vy1 + m

    def d(f, close=False):
        q = []
        for i in range(0, len(f), 2):
            a = T(f[i], f[i + 1])
            if not q or abs(a[0] - q[-1][0]) + abs(a[1] - q[-1][1]) > 1.2 or i == len(f) - 2:
                q.append(a)
        if len(q) < 2:
            return ""
        s = "M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in q)
        return s + ("Z" if close else "")

    detail = sc >= 0.2
    if show is None:
        show = MAIN if detail else ["hakata", "gion", "nakasu", "tenjin", "tenjinminami", "kushida"]
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(", ".join(l for _, l in pins) or "후쿠오카 시내")} 위치 지도">']
    for cls, key in (("m-water", "sea"), ("m-water", "water"), ("m-park", "parks")):
        ds = "".join(d(f, True) for f in BASE[key] if vis(f))
        if ds:
            o.append(f'<path class="{cls}" d="{ds}"/>')
    for c in ((4, 3, 2, 1, 0) if detail else (2, 1, 0) if sc >= 0.06 else (1, 0)):
        ds = "".join(d(f) for f in BASE["roads"][c] if vis(f))
        if ds:
            o.append(f'<path class="m-r m-r{c}" stroke-width="{max(ROAD_MIN[c], ROAD_M[c] * sc):.1f}" d="{ds}"/>')
    ds = "".join(d(f) for f in BASE["rail"] if vis(f))
    if ds:
        o.append(f'<path class="m-rail" d="{ds}"/>')
    marks = [m for m in BASE["marks"] if inside(T(*m["at"]), 2) and (detail or m["pri"] <= 1 or not m["ko"])]
    ds = "".join(d([c for p in m["poly"] for c in p], True) for m in marks if m.get("poly"))
    if ds:
        o.append(f'<path class="m-bld" d="{ds}"/>')
    for name, keys in LINES:
        o.append(f'<polyline class="m-{name}" points="' + " ".join(f"{P(ST[k])[0]:.1f},{P(ST[k])[1]:.1f}" for k in keys) + '"/>')
    if single:
        hx, hy = P(HT[pins[0][0]])
        for r in ((200, 400) if sc > 0.3 else (500, 1000) if sc > 0.09 else (1000, 3000)):
            o.append(f'<circle class="m-ring" cx="{hx:.1f}" cy="{hy:.1f}" r="{r * sc:.1f}"/>')
            tx, ty = hx + r * sc * 0.71, hy + r * sc * 0.71
            if 12 < ty < H - 22 and tx < W - 14:
                o.append(f'<text class="m-mut" x="{tx + 3:.1f}" y="{ty + 8:.1f}">{r if r < 1000 else r // 1000}{"m" if r < 1000 else "km"}</text>')

    # label placement: every name keeps clear of pins, dots and names already placed
    def tw(s, size):
        return sum(size if ord(c) > 0x2000 else size * 0.58 for c in s)

    def tbox(x, y, anc, s, size):
        w = tw(s, size)
        l = x if anc == "start" else x - w if anc == "end" else x - w / 2
        return (l, y - size * 0.85, l + w, y + size * 0.2)

    def free(bx, own=None):
        return (bx[0] >= 2 and bx[2] <= W - 2 and bx[1] >= 2 and bx[3] <= H - (24 if bx[0] < 150 else 3)
                and all(bx[2] < c[0] or bx[0] > c[2] or bx[3] < c[1] or bx[1] > c[3] for c in busy if c != own))

    CAND = ((0, -7, "middle"), (0, 14, "middle"), (7, 3.5, "start"), (-7, 3.5, "end"),
            (6, -6, "start"), (-6, -6, "end"), (6, 13, "start"), (-6, 13, "end"))
    busy = [(a - 7, b - 7, a + 7, b + 7) for a, b in (P(HT[k]) for k, _ in pins)]
    if single:
        px, py = P(HT[pins[0][0]])
        hanc = "start" if px < W * 0.3 else ("end" if px > W * 0.7 else "middle")
        hlx = px + (8 if hanc == "start" else -8 if hanc == "end" else 0)
        hly = py - 12 if py > 26 else py + 20
        busy.append(tbox(hlx, hly, hanc, pins[0][1], 11.5))
    drawn = [(k, s, P(s)) for k, s in ST.items() if k in show and not s.get("landmark") and inside(P(s))]
    busy += [(q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4) for _, _, q in drawn]
    lab = []
    for k, s, q in drawn:
        first = tuple(s.get("lab", CAND[0]))
        own = (q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4)
        for dx, dy, anc in (first, *CAND, first):
            if free(tbox(q[0] + dx, q[1] + dy, anc, s["ko"], 10), own):
                break
        busy.append(tbox(q[0] + dx, q[1] + dy, anc, s["ko"], 10))
        lab.append(f'<circle class="m-st" cx="{q[0]:.1f}" cy="{q[1]:.1f}" r="3.4"/>')
        lab.append(f'<text class="m-stl" x="{q[0] + dx:.1f}" y="{q[1] + dy:.1f}" text-anchor="{anc}">{esc(s["ko"])}</text>')
    for m in sorted((m for m in marks if m["ko"]), key=lambda m: m["pri"]):
        q = T(*m["at"])
        dot = not m.get("poly")
        cands = ((5, 3, "start"), (-5, 3, "end"), (0, -5, "middle"), (0, 11, "middle")) if dot else \
                ((0, 3, "middle"), (0, -5, "middle"), (0, 11, "middle"), (5, 3, "start"), (-5, 3, "end"))
        for dx, dy, anc in cands:
            bx = tbox(q[0] + dx, q[1] + dy, anc, m["ko"], 8.5)
            if free(bx):
                busy.append(bx)
                if dot:
                    lab.append(f'<circle class="m-dot" cx="{q[0]:.1f}" cy="{q[1]:.1f}" r="1.8"/>')
                lab.append(f'<text class="m-bl" x="{q[0] + dx:.1f}" y="{q[1] + dy:.1f}" text-anchor="{anc}">{esc(m["ko"])}</text>')
                break
    o += lab
    ap = P(ST["airport"])
    if not inside(ap) and inside(P(ST["hakata"])):
        hk, hh = P(ST["hakata"]), P(ST["higashihie"])
        ey = hk[1] + (hh[1] - hk[1]) * (W - 6 - hk[0]) / (hh[0] - hk[0])
        if 10 < ey < H:
            o.append(f'<text class="m-mut" x="{W - 5}" y="{ey - 5:.1f}" text-anchor="end">공항 →</text>')
    placed = []
    for i, (k, label) in enumerate(pins, 1):
        tx, ty = P(HT[k])
        px, py = tx, ty
        if single:
            o.append(f'<circle class="m-pin" cx="{px:.1f}" cy="{py:.1f}" r="6"/>')
            o.append(f'<text class="m-pinl" x="{hlx:.1f}" y="{hly:.1f}" text-anchor="{hanc}">{esc(label)}</text>')
            continue
        for _ in range(40):
            hit = [(a, b) for a, b in placed if math.hypot(px - a, py - b) < 13]
            if not hit:
                break
            a, b = hit[0]
            ang = math.atan2(py - b, px - a) if (px, py) != (a, b) else i
            px += math.cos(ang) * 4; py += math.sin(ang) * 4
        placed.append((px, py))
        if (px, py) != (tx, ty):
            o.append(f'<line class="m-lead" x1="{tx:.1f}" y1="{ty:.1f}" x2="{px:.1f}" y2="{py:.1f}"/>')
        o.append(f'<circle class="m-pin" cx="{px:.1f}" cy="{py:.1f}" r="6.5"/>')
        o.append(f'<text class="m-num" x="{px:.1f}" y="{py + 3.3:.1f}" text-anchor="middle">{i}</text>')
    bar = next(b for b in (100, 200, 500, 1000, 2000) if b * sc >= 45)
    walk = {100: "걸어서 1~2분", 200: "걸어서 약 3분", 500: "걸어서 약 6~7분", 1000: "걸어서 약 13분", 2000: "걸어서 약 25분"}[bar]
    unit = f'{bar if bar < 1000 else bar // 1000}{"m" if bar < 1000 else "km"} · {walk}'
    o.append(f'<rect class="m-plate" x="5" y="{H - 28}" width="{max(bar * sc, tw(unit, 9)) + 10:.0f}" height="24" rx="4"/>')
    o.append(f'<path class="m-bar" d="M10 {H - 12}v4h{bar * sc:.1f}v-4"/>')
    o.append(f'<text class="m-mut" x="10" y="{H - 16}">{unit}</text>')
    o.append("</svg>")

    if single:
        p = HT[pins[0][0]]
        nk, nd = nearest(p)
        parts = [f'{ST[s]["ko"]} {fmt(dist(p, ST[s]))}' for s in ("hakata", "tenjin")]
        if nk not in ("hakata", "tenjin"):
            parts.insert(0, f'{ST[nk]["ko"]} {fmt(nd)}')
        cap = lead or (f'{esc(pins[0][1])}에서 직선거리로 ' + ", ".join(parts) + "입니다. 점선 원은 호텔에서 같은 거리를 이은 선입니다.")
        lst = ""
    elif pins:
        cap = lead or "번호는 아래 목록의 호텔입니다."
        rows = []
        for k, label in pins:
            nk, nd = nearest(HT[k])
            extra = "" if nk == "hakata" else f', 하카타역 {fmt(dist(HT[k], ST["hakata"]))}'
            rows.append(f'<li>{esc(label)}: {ST[nk]["ko"]} {fmt(nd)}{extra}</li>')
        lst = '\n<ol class="map-list">\n' + "\n".join(rows) + "\n</ol>"
    else:
        cap, lst = lead, ""
    cap += (" " + note if note else "") + (' 거리는 역 가운데까지의 직선거리라서 실제로 걷는 길은 더 깁니다. 지도 자료 © <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap</a> 기여자.')
    return f'<figure class="map">\n' + "\n".join(o) + lst + f"\n<figcaption>{cap}</figcaption>\n</figure>"


def hotel_figures(key, label):
    """Two maps for one hotel: the streets around it, then the city centre with the main stations."""
    nk, _ = nearest(HT[key])
    close = figure([(key, label)], frame=(nk,), minspan=760,
                   lead=f'{esc(label)} 주변 지도입니다. 골목과 가까운 역, 주요 건물을 표시했습니다. 점선 원은 호텔에서 200m, 400m입니다.')
    wide = figure([(key, label)])
    return close + "\n" + wide


def area_pins(area):
    d = json.loads((ROOT / "_tools" / "hotels_fukuoka.json").read_text("utf-8"))
    out = []
    for h in d["hotels"]:
        if h["area"] == area:
            out.append((h.get("slug") or ("forza1" if h["short"].endswith("1") else "forza2"), h["short"]))
    return out


FORZA = [("forza1", "포르자 치쿠시구치 1"), ("forza2", "포르자 치쿠시구치 2")]
PRINCE = [("prince", "프린스 호텔 모모치하마")]
BOTH = [("hilton", "힐튼 후쿠오카 시호크"), ("prince", "프린스 호텔 모모치하마")]
MOMOCHI = dict(frame=("hakata", "tenjin", "nishijin", "tojinmachi"), show=["hakata", "tenjin", "nishijin", "tojinmachi"])
MOMO_NEAR = dict(frame=("nishijin", "tojinmachi"), show=["nishijin", "tojinmachi", "fujisaki"], minspan=1500)
# slug -> ([(pins, figure options)], text the block goes right after; None = just before the table of contents)
PAGES = {
    "hakata-station-hakataguchi-hotels": ([(lambda: area_pins("hakataguchi"), dict(frame=("hakata", "gion", "kushida")))], None),
    "hakata-station-chikushiguchi-hotels": ([(lambda: area_pins("chikushiguchi"), dict(frame=("hakata",)))], None),
    "fukuoka-tenjin-hotels": ([(lambda: area_pins("tenjin"), dict(frame=("tenjin", "tenjinminami", "nishitetsu", "akasaka")))], None),
    "fukuoka-nakasu-canal-city-hotels": ([(lambda: area_pins("nakasu"), dict(frame=("nakasu", "kushida", "gion", "hakata")))], None),
    "hotel-forza-hakata-chikushiguchi-1-vs-2": ([(lambda: FORZA, dict(frame=("hakata",)))], "위치와 입구 <small>치쿠시구치에서 걸어서 약 1분</small></h2>\n"),
    "hotel-forza-hakata-chikushiguchi-2": ([(lambda: FORZA, dict(frame=("hakata",)))], None),
    "fukuoka-prince-hotel-momochihama": ([(lambda: PRINCE, dict(MOMO_NEAR, lead="프린스 호텔 모모치하마 주변 지도입니다. 가장 가까운 지하철역인 니시진역도 직선거리로 약 1.4km라서 보통 버스를 탑니다.")),
                                          (lambda: PRINCE, MOMOCHI)], "위치와 가는 법 <small>후쿠오카 타워 바로 옆</small></h2>\n"),
    "fukuoka-momochi-hotels": ([(lambda: BOTH, MOMO_NEAR), (lambda: BOTH, MOMOCHI)], None),
}


def put(slug):
    figs, after = PAGES[slug]
    path = ROOT / slug / "index.html"
    t = re.sub(r"<!--map-->.*?<!--/map-->\n?", "", path.read_text("utf-8"), flags=re.S)
    block = "<!--map-->" + "\n".join(figure(pins(), **opt) for pins, opt in figs) + "<!--/map-->\n"
    i = t.index(after) + len(after) if after else t.index("<!--toc-->")
    path.write_text(t[:i] + block + t[i:], "utf-8", newline="\n")
    return len(block)


if __name__ == "__main__":
    for s in PAGES:
        print(s, put(s), "bytes")
