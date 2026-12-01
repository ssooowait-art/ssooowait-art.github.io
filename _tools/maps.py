"""Small location sketches ("약도") drawn as inline SVG from coordinates in geo.json.

  py -I _tools/maps.py     puts/refreshes the <!--map--> block in the hand-written articles
  hotel_pages.py imports figure() for the generated per-hotel pages.

Distances are straight-line metres between coordinates (OpenStreetMap / GSI address search).
"""
import json, math, pathlib, re, html

ROOT = pathlib.Path(__file__).resolve().parent.parent
GEO = json.loads((ROOT / "_tools" / "geo.json").read_text("utf-8"))
ST, HT = GEO["stations"], GEO["hotels"]
esc = html.escape
W, H = 360, 250
LAT0 = 33.59
MX = 111320 * math.cos(math.radians(LAT0))
MY = 110540

LINES = [("kuko", ["airport", "higashihie", "hakata", "gion", "nakasu", "tenjin", "akasaka", "ohori", "tojinmachi", "nishijin", "fujisaki"]),
         ("nanakuma", ["hakata", "kushida", "tenjinminami", "watanabe", "yakuin"])]
# stations that count as "the nearest station"
NEAR = ["hakata", "gion", "nakasu", "tenjin", "tenjinminami", "kushida", "nishitetsu", "watanabe", "akasaka", "higashihie",
        "nishijin", "tojinmachi"]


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


def figure(pins, frame=("hakata", "tenjin"), show=None, note=""):
    """pins: [(hotel key, label)]. frame: station keys that must be inside the picture.
    show: station keys to draw (default: the main central stations)."""
    if show is None:
        show = ["hakata", "gion", "nakasu", "tenjin", "tenjinminami", "kushida", "canal", "higashihie"]
    single = len(pins) == 1
    pts = [xy(HT[k]) for k, _ in pins] + [xy(ST[s]) for s in frame]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    pad = max(x1 - x0, y1 - y0, 500) * 0.16 + 60
    x0 -= pad; x1 += pad; y0 -= pad * 1.15; y1 += pad * 1.15
    sc = min(W / (x1 - x0), H / (y1 - y0))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

    def P(p):
        x, y = xy(p)
        return ((x - cx) * sc + W / 2, (y - cy) * sc + H / 2)

    def inside(q, m=4):
        return m <= q[0] <= W - m and m <= q[1] <= H - m

    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(", ".join(l for _, l in pins))} 위치 약도">']
    for name, keys in LINES:
        d = " ".join(f"{P(ST[k])[0]:.1f},{P(ST[k])[1]:.1f}" for k in keys)
        o.append(f'<polyline class="m-{name}" points="{d}"/>')
    # distance rings round a single hotel
    if single:
        hx, hy = P(HT[pins[0][0]])
        for r in ((500, 1000) if sc > 0.09 else (1000, 3000)):
            o.append(f'<circle class="m-ring" cx="{hx:.1f}" cy="{hy:.1f}" r="{r * sc:.1f}"/>')
            tx, ty = hx + r * sc * 0.71, hy + r * sc * 0.71
            if 12 < ty < H - 22 and tx < W - 14:
                o.append(f'<text class="m-mut" x="{tx + 3:.1f}" y="{ty + 8:.1f}" text-anchor="start">{r if r < 1000 else r // 1000}{"m" if r < 1000 else "km"}</text>')
    # boxes that station names must keep clear of: pins, the hotel name, station dots, names already placed
    def tw(s, size):
        return sum(size if ord(c) > 0x2000 else size * 0.58 for c in s)

    def tbox(x, y, anc, s, size):
        w = tw(s, size)
        l = x if anc == "start" else x - w if anc == "end" else x - w / 2
        return (l, y - size * 0.85, l + w, y + size * 0.2)

    busy = [(a - 7, b - 7, a + 7, b + 7) for a, b in (P(HT[k]) for k, _ in pins)]
    if single:
        px, py = P(HT[pins[0][0]])
        up = py > 26
        hanc = "start" if px < W * 0.3 else ("end" if px > W * 0.7 else "middle")
        hlx = px + (8 if hanc == "start" else -8 if hanc == "end" else 0)
        hly = py - 12 if up else py + 20
        busy.append(tbox(hlx, hly, hanc, pins[0][1], 11.5))
    drawn = [(k, s, P(s)) for k, s in ST.items() if k in show and inside(P(s))]
    busy += [(q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4) for _, _, q in drawn]
    # stations and landmarks
    for k, s, q in drawn:
        first = tuple(s.get("lab", [0, -7, "middle"]))
        name = s["ko"]
        for dx, dy, anc in (first, (0, -7, "middle"), (0, 14, "middle"), (7, 3.5, "start"), (-7, 3.5, "end"),
                            (6, -6, "start"), (-6, -6, "end"), (6, 13, "start"), (-6, 13, "end"), first):
            bx = tbox(q[0] + dx, q[1] + dy, anc, name, 10)
            if bx[0] >= 2 and bx[2] <= W - 2 and bx[1] >= 2 and bx[3] <= H - 24 + (22 if bx[0] > 130 else 0) and                all(bx[2] < c[0] or bx[0] > c[2] or bx[3] < c[1] or bx[1] > c[3] for c in busy if c != (q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4)):
                break
        busy.append(tbox(q[0] + dx, q[1] + dy, anc, name, 10))
        o.append(f'<circle class="m-st{" m-lm" if s.get("landmark") else ""}" cx="{q[0]:.1f}" cy="{q[1]:.1f}" r="3.4"/>')
        o.append(f'<text class="m-stl" x="{q[0] + dx:.1f}" y="{q[1] + dy:.1f}" text-anchor="{anc}">{esc(name)}</text>')
    # airport direction
    ap = P(ST["airport"])
    if not inside(ap) and inside(P(ST["hakata"])):
        hk, hh = P(ST["hakata"]), P(ST["higashihie"])
        t = (W - 6 - hk[0]) / (hh[0] - hk[0]) if hh[0] != hk[0] else 0
        ey = hk[1] + (hh[1] - hk[1]) * t
        if 0 < ey < H:
            o.append(f'<text class="m-mut" x="{W - 5}" y="{ey - 5:.1f}" text-anchor="end">공항 →</text>')
    # hotel pins (pushed apart when they would overlap)
    placed = []
    for i, (k, label) in enumerate(pins, 1):
        tx, ty = P(HT[k])
        px, py = tx, ty
        if not single:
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
        else:
            o.append(f'<circle class="m-pin" cx="{px:.1f}" cy="{py:.1f}" r="6"/>')
            anc, lx, ly = hanc, hlx, hly
            o.append(f'<text class="m-pinl" x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anc}">{esc(label)}</text>')
    # scale bar
    bar = next(b for b in (200, 500, 1000, 2000) if b * sc >= 45)
    walk = {200: "걸어서 약 3분", 500: "걸어서 약 6~7분", 1000: "걸어서 약 13분", 2000: "걸어서 약 25분"}[bar]
    o.append(f'<path class="m-bar" d="M10 {H - 12}v4h{bar * sc:.1f}v-4"/>')
    o.append(f'<text class="m-mut" x="10" y="{H - 16}">{bar if bar < 1000 else bar // 1000}{"m" if bar < 1000 else "km"} · {walk}</text>')
    o.append("</svg>")

    if single:
        p = HT[pins[0][0]]
        nk, nd = nearest(p)
        parts = [f'{ST[s]["ko"]} {fmt(dist(p, ST[s]))}' for s in ("hakata", "tenjin")]
        if nk not in ("hakata", "tenjin"):
            parts.insert(0, f'{ST[nk]["ko"]} {fmt(nd)}')
        cap = f'{esc(pins[0][1])}에서 직선거리로 ' + ", ".join(parts) + "입니다. 원은 호텔에서 같은 거리를 이은 선입니다."
        lst = ""
    else:
        cap = "번호는 아래 목록의 호텔입니다."
        rows = []
        for k, label in pins:
            nk, nd = nearest(HT[k])
            extra = "" if nk == "hakata" else f', 하카타역 {fmt(dist(HT[k], ST["hakata"]))}'
            rows.append(f'<li>{esc(label)}: {ST[nk]["ko"]} {fmt(nd)}{extra}</li>')
        lst = '\n<ol class="map-list">\n' + "\n".join(rows) + "\n</ol>"
    cap += (" " + note if note else "") + (' 거리는 역 가운데까지의 직선거리라서 실제로 걷는 길은 더 깁니다. 지도 자료 © <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap</a> 기여자.')
    return f'<figure class="map">\n' + "\n".join(o) + lst + f"\n<figcaption>{cap}</figcaption>\n</figure>"


def area_pins(area):
    d = json.loads((ROOT / "_tools" / "hotels_fukuoka.json").read_text("utf-8"))
    out = []
    for h in d["hotels"]:
        if h["area"] == area:
            out.append((h.get("slug") or ("forza1" if h["short"].endswith("1") else "forza2"), h["short"]))
    return out


CENTER = ["hakata", "gion", "nakasu", "tenjin", "tenjinminami", "kushida", "canal", "watanabe", "akasaka"]
FORZA = [("forza1", "포르자 치쿠시구치 1"), ("forza2", "포르자 치쿠시구치 2")]
MOMOCHI = dict(frame=("hakata", "tenjin", "nishijin", "tojinmachi", "tower"),
               show=["hakata", "tenjin", "nishijin", "tojinmachi"])
# slug -> (pins, figure options, text the block goes right after; None = just before the table of contents)
PAGES = {
    "hakata-station-hakataguchi-hotels": (lambda: area_pins("hakataguchi"), dict(frame=("hakata", "gion", "kushida")), None),
    "hakata-station-chikushiguchi-hotels": (lambda: area_pins("chikushiguchi"), dict(frame=("hakata",)), None),
    "fukuoka-tenjin-hotels": (lambda: area_pins("tenjin"), dict(frame=("tenjin", "tenjinminami", "nishitetsu", "akasaka"), show=["tenjin", "tenjinminami", "nishitetsu", "akasaka", "nakasu"]), None),
    "fukuoka-nakasu-canal-city-hotels": (lambda: area_pins("nakasu"), dict(frame=("nakasu", "kushida", "gion", "hakata"), show=["nakasu", "kushida", "gion", "hakata", "canal"]), None),
    "hotel-forza-hakata-chikushiguchi-1-vs-2": (lambda: FORZA, dict(frame=("hakata",)), "위치와 입구 <small>치쿠시구치에서 걸어서 약 1분</small></h2>\n"),
    "hotel-forza-hakata-chikushiguchi-2": (lambda: FORZA, dict(frame=("hakata",)), None),
    "fukuoka-prince-hotel-momochihama": (lambda: [("prince", "프린스 호텔 모모치하마")], MOMOCHI, "위치와 가는 법 <small>후쿠오카 타워 바로 옆</small></h2>\n"),
    "fukuoka-momochi-hotels": (lambda: [("hilton", "힐튼 후쿠오카 시호크"), ("prince", "프린스 호텔 모모치하마")], MOMOCHI, None),
}


def put(slug):
    pins, opt, after = PAGES[slug]
    path = ROOT / slug / "index.html"
    t = re.sub(r"<!--map-->.*?<!--/map-->\n?", "", path.read_text("utf-8"), flags=re.S)
    block = "<!--map-->" + figure(pins(), **opt) + "<!--/map-->\n"
    if after:
        i = t.index(after) + len(after)
    else:
        i = t.index("<!--toc-->")
    path.write_text(t[:i] + block + t[i:], "utf-8", newline="\n")


if __name__ == "__main__":
    for s in PAGES:
        put(s)
    print("maps in", len(PAGES), "articles")
