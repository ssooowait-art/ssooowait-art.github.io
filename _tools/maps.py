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
HT = GEO["hotels"]
esc = html.escape
W, H = 360, 270
MY = 110540
ROAD_M = [14, 20, 11, 6, 4]          # drawn width in metres per road class
ROAD_MIN = [1.6, 2.0, 1.2, 0.7, 0.5]  # and the least width in px
_base = {}


def use(region):
    """switch the module to one region: its stations, lines and base map"""
    global ST, BASE, LINES, NEAR, MAIN, CORE, REFS, MX, REGION
    r = GEO["regions"][region]
    if region not in _base:
        _base[region] = json.loads((ROOT / "_tools" / f"map_{r.get('base', region)}.json").read_text("utf-8"))
    REGION, BASE, ST = region, _base[region], r["stations"]
    LINES = r.get("lines", [])
    NEAR = r.get("near", list(ST))
    MAIN = r.get("main", list(ST))
    CORE = r.get("core", MAIN)
    REFS = r.get("refs", [])
    MX = 111320 * math.cos(math.radians(BASE["lat0"]))


use("fukuoka")


def xy(p):
    return (p["lon"] * MX, -p["lat"] * MY)


def dist(a, b):
    ax, ay = xy(a); bx, by = xy(b)
    return math.hypot(ax - bx, ay - by)


def fmt(m):
    if m < 950:
        return f"약 {max(50, round(m / 50) * 50)}m"
    return f"약 {m / 1000:.1f}km" if m < 10000 else f"약 {round(m / 1000)}km"


def nearest(p):
    k = min(NEAR, key=lambda s: dist(p, ST[s]))
    return k, dist(p, ST[k])


def figure(pins, frame=None, show=None, minspan=500, note="", lead="", region="fukuoka", dots=False, link=()):
    """pins: [(hotel key, label)]. frame: station keys that must be inside the picture.
    show: station keys to draw (default: the central stations). minspan: least width of the picture in metres."""
    use(region)
    if frame is None:
        frame = REFS
    single = len(pins) == 1 and not dots
    pts = [xy(HT[p[0]]) for p in pins] + [xy(ST[s]) for s in frame]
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

    def big(f, px):
        return (max(f[0::2]) - min(f[0::2]) + max(f[1::2]) - min(f[1::2])) * sc >= px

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
        show = MAIN if detail else CORE
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(", ".join(p[1] for p in pins) or "후쿠오카 시내")} 위치 지도">']
    if BASE.get("land"):
        o.append(f'<rect class="m-water" width="{W}" height="{H}"/>')
        o.append('<path class="m-landp" d="' + "".join(d(f, True) for f in BASE["land"] if vis(f)) + '"/>')
    for a, b in link:
        pa, pb = P(ST[a]), P(ST[b])
        o.append(f'<line class="m-link" x1="{pa[0]:.1f}" y1="{pa[1]:.1f}" x2="{pb[0]:.1f}" y2="{pb[1]:.1f}"/>')
    for cls, key in (("m-water", "sea"), ("m-water", "water"), ("m-park", "parks")):
        ds = "".join(d(f, True) for f in BASE[key] if vis(f) and big(f, 4))
        if ds:
            o.append(f'<path class="{cls}" d="{ds}"/>')
    for c in ((4, 3, 2, 1, 0) if detail else (2, 1, 0) if sc >= 0.06 else (1, 0)):
        ds = "".join(d(f) for f in BASE["roads"][c] if vis(f))
        if ds:
            o.append(f'<path class="m-r m-r{c}" stroke-width="{max(ROAD_MIN[c], ROAD_M[c] * sc):.1f}" d="{ds}"/>')
    ds = "".join(d(f) for f in BASE["rail"] if vis(f) and big(f, 6 if sc < 0.08 else 0))
    if ds:
        o.append(f'<path class="m-rail" d="{ds}"/>')
    marks = [m for m in BASE["marks"] if inside(T(*m["at"]), 2) and (detail or m["pri"] <= 1 or not m["ko"])]
    ds = "".join(d([c for p in m["poly"] for c in p], True) for m in marks if m.get("poly"))
    if ds:
        o.append(f'<path class="m-bld" d="{ds}"/>')
    for name, keys in LINES:
        if all(k in ST for k in keys):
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
    busy = [(a - (3 if dots else 7), b - (3 if dots else 7), a + (3 if dots else 7), b + (3 if dots else 7)) for a, b in (P(HT[p[0]]) for p in pins)]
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
    ap = P(ST["airport"]) if "airport" in ST and REGION == "fukuoka" else (0, 0)
    if REGION == "fukuoka" and not inside(ap) and inside(P(ST["hakata"])):
        hk, hh = P(ST["hakata"]), P(ST["higashihie"])
        ey = hk[1] + (hh[1] - hk[1]) * (W - 6 - hk[0]) / (hh[0] - hk[0])
        if 10 < ey < H:
            o.append(f'<text class="m-mut" x="{W - 5}" y="{ey - 5:.1f}" text-anchor="end">공항 →</text>')
    placed = []
    for i, (k, label, *num) in enumerate(pins, 1):
        i = num[0] if num else i
        tx, ty = P(HT[k])
        px, py = tx, ty
        if dots:
            o.append(f'<circle class="m-pin" cx="{px:.1f}" cy="{py:.1f}" r="3.2"/>')
            continue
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
    bar = next(b for b in (100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000) if b * sc >= 45)
    walk = {100: "걸어서 1~2분", 200: "걸어서 약 3분", 500: "걸어서 약 6~7분", 1000: "걸어서 약 13분", 2000: "걸어서 약 25분"}.get(bar, "")
    unit = f'{bar if bar < 1000 else bar // 1000}{"m" if bar < 1000 else "km"}{" · " + walk if walk else ""}'
    o.append(f'<rect class="m-plate" x="5" y="{H - 28}" width="{max(bar * sc, tw(unit, 9)) + 10:.0f}" height="24" rx="4"/>')
    o.append(f'<path class="m-bar" d="M10 {H - 12}v4h{bar * sc:.1f}v-4"/>')
    o.append(f'<text class="m-mut" x="10" y="{H - 16}">{unit}</text>')
    o.append("</svg>")

    if single:
        p = HT[pins[0][0]]
        nk, nd = nearest(p)
        parts = [f'{ST[s]["ko"]} {fmt(dist(p, ST[s]))}' for s in REFS]
        if nk not in REFS:
            parts.insert(0, f'{ST[nk]["ko"]} {fmt(nd)}')
        cap = lead or (f'{esc(pins[0][1])}에서 직선거리로 ' + ", ".join(parts) + "입니다. 점선 원은 호텔에서 같은 거리를 이은 선입니다.")
        lst = ""
    elif pins and not dots:
        cap = lead or "번호는 아래 목록의 호텔입니다."
        rows = []
        for i, (k, label, *num) in enumerate(pins, 1):
            nk, nd = nearest(HT[k])
            extra = "" if not REFS or nk == REFS[0] else f', {ST[REFS[0]]["ko"]} {fmt(dist(HT[k], ST[REFS[0]]))}'
            rows.append(f'<li value="{num[0] if num else i}">{esc(label)}: {ST[nk]["ko"]} {fmt(nd)}{extra}</li>')
        lst = '\n<ol class="map-list">\n' + "\n".join(rows) + "\n</ol>"
    else:
        cap, lst = lead, ""
    if link:
        return ('<figure class="map">' + chr(10) + chr(10).join(o) + chr(10) + f'<figcaption>{cap} 점선은 두 역을 곧게 이은 선이고 실제 철도 노선과는 다릅니다. '
                '해안선 자료: Natural Earth.</figcaption>' + chr(10) + '</figure>')
    cap += (" " + note if note else "") + (' 거리는 역 가운데까지의 직선거리라서 실제로 걷는 길은 더 깁니다. 지도 자료 © <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap</a> 기여자.')
    return f'<figure class="map">\n' + "\n".join(o) + lst + f"\n<figcaption>{cap}</figcaption>\n</figure>"


def station_gap(a, b, region="fukuoka"):
    use(region)
    return fmt(dist(ST[a], ST[b]))


def hotel_figures(key, label):
    """Two maps for one hotel: the streets around it, then the city centre with the main stations."""
    use("fukuoka")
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


def all_pins(bath=False):
    d = json.loads((ROOT / "_tools" / "hotels_fukuoka.json").read_text("utf-8"))
    return [(h.get("slug") or ("forza1" if h["short"].endswith("1") else "forza2"), h["short"]) for h in d["hotels"] if h.get("bath") or not bath]


CENTER = "하카타역에서 텐진역까지는 직선거리로 " + station_gap("hakata", "tenjin") + ", 나카스카와바타역은 그 사이에 있습니다."
FORZA = [("forza1", "포르자 치쿠시구치 1"), ("forza2", "포르자 치쿠시구치 2")]
PRINCE = [("prince", "프린스 호텔 모모치하마")]
BOTH = [("hilton", "힐튼 후쿠오카 시호크"), ("prince", "프린스 호텔 모모치하마")]
HILTON = [("hilton", "힐튼 후쿠오카 씨호크")]
MITSUI_GION = [("mitsui-gion", "미쓰이 가든 호텔 기온")]
FAMILY = [("hilton", "힐튼 씨호크"), ("prince", "프린스 모모치하마"), ("miyako-hotel-hakata", "미야코 하카타"), ("the-blossom-hakata-premier", "블러섬 프리미어"), ("canal-city-fukuoka-washington-hotel", "캐널시티 워싱턴"), ("dormy-inn-premium-hakata-canal-city", "도미인 캐널시티")]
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
    "hilton-fukuoka-sea-hawk": ([(lambda: HILTON, dict(MOMO_NEAR, lead="힐튼 후쿠오카 씨호크 주변 지도입니다. 가장 가까운 지하철역인 도진마치역도 직선거리로 약 1.1km라서 보통 버스를 탑니다.")),
                                 (lambda: HILTON, MOMOCHI)], "위치와 가는 법 <small>돔 바로 옆, 버스 정류장에서 1분</small></h2>\n"),
    "mitsui-garden-hotel-fukuoka-gion": ([(lambda: MITSUI_GION, dict(frame=("gion",), minspan=760, lead="미쓰이 가든 호텔 기온 주변 지도입니다. 골목과 가까운 역, 주요 건물을 표시했습니다. 점선 원은 호텔에서 200m, 400m입니다.")),
                                          (lambda: MITSUI_GION, dict(frame=("gion", "kushida", "hakata", "nakasu")))], "위치와 가는 법 <small>하카타역에서 걸어서 약 7분</small></h2>\n"),
    "fukuoka-momochi-hotels": ([(lambda: BOTH, MOMO_NEAR), (lambda: BOTH, MOMOCHI)], None),
    "hakata-gion-hotels": ([(lambda: [("mitsui-gion", "미쓰이 가든 기온"), ("torifito", "토리피토 하카타 기온"), ("bouncee", "BOUNCEE by RIHGA"), ("tabigoya", "TABIGOYA 하카타 기온"), ("daiwa-gion", "다이와 로이넷 하카타 기온"), ("daiwa-reisen", "다이와 로이넷 하카타 레이센 PREMIER")],
                             dict(frame=("gion", "kushida", "hakata", "nakasu")))], None),
    "fukuoka-capsule-hotels": ([(lambda: [("9h-nakasu", "나인아워즈 나카스카와바타역"), ("9h-hakata", "나인아워즈 하카타역"), ("hearts", "HEARTS 캡슐호텔&스파 하카타"), ("firstcabin", "퍼스트 캐빈 하카타"), ("millennials", "더 밀레니얼즈 후쿠오카"), ("grandcabin", "그랜드 캐빈 텐진미나미")],
                                 dict(frame=("hakata", "nakasu", "yakuin")))], None),
    "fukuoka-new-hotels-2026": ([(lambda: [("one-fukuoka-hotel", "원 후쿠오카 호텔", 1), ("band", "밴드 호텔 하카타", 2), ("baselayer", "BASE LAYER HOTEL", 4), ("knot", "THE KNOT 텐진", 5), ("canal-city-fukuoka-washington-hotel", "캐널시티 워싱턴 호텔", 6), ("bouncee", "BOUNCEE by RIHGA", 7), ("tabigoya", "TABIGOYA 하카타 기온", 8)],
                                  dict(frame=("hakata", "tenjin"), note="3번 프린스 호텔 모모치하마는 텐진역에서 서쪽으로 약 4.5km 떨어져 있어 이 지도 밖입니다."))], None),
    "osaka-namba-hotels": ([(lambda: [("o-apa-namba", "APA 난바역전 타워"), ("o-keihan-namba", "게이한 난바 그란데"), ("o-monterey-grasmere", "몬터레이 그라스미어"), ("o-namba-oriental", "난바 오리엔탈"), ("o-cross", "크로스 호텔 오사카"), ("o-fraser", "프레이저 레지던스 난카이"), ("o-royal-classic", "로열 클래식 오사카"), ("o-swissotel", "스위스호텔 난카이")],
                             dict(region="namba", frame=("nankai", "metro", "jr")))], None),
    "shinsaibashi-hotels": ([(lambda: [("o-ssb-nikko", "호텔 닛코 오사카", 3), ("o-ssb-gate", "더 게이트 호텔 오사카", 4), ("o-ssb-candeo", "칸데오 오사카 신사이바시", 5), ("o-ssb-del", "DEL style 오사카 신사이바시", 6), ("o-ssb-justsleep", "저스트 슬립 오사카 신사이바시", 7)],
                              dict(region="namba", frame=("shinsaibashi",), lead="신사이바시역 주변 지도입니다. 번호는 글의 소제목 번호입니다."))], "</figure>\n"),
    "osaka-umeda-hotels": ([(lambda: [("o-apa-umeda", "APA 우메다역 타워"), ("o-intergate", "인터게이트 오사카 우메다"), ("o-vischio", "비스키오 오사카"), ("o-respire", "한큐 레스파이어"), ("o-gran-respire", "한큐 그란 레스파이어"), ("o-canopy", "캐노피 by 힐튼"), ("o-granvia", "그란비아 오사카"), ("o-station-hotel", "오사카 스테이션 호텔")],
                             dict(region="umeda", frame=("jr", "hankyu", "higashi")))], None),
    "yufuin-ryokan": ([(lambda: [("y-sansuikan", "유후인 산스이칸", 1), ("y-shuhokan", "유후인 호텔 슈호칸", 2), ("y-makibanoie", "마키바노이에", 3), ("y-tamanoyu", "유후인 다마노유", 4), ("y-kamenoi", "가메노이 벳소", 6)], dict(region="yufuin", frame=("yufuin",), lead="유후인역에서 긴린코 호수까지의 마을 지도입니다. 번호는 글의 숙소 번호입니다.")),
                        (lambda: [("y-sansuikan", "유후인 산스이칸", 1), ("y-shuhokan", "유후인 호텔 슈호칸", 2), ("y-makibanoie", "마키바노이에", 3), ("y-tamanoyu", "유후인 다마노유", 4), ("y-hanayoshi", "하나요시", 5), ("y-kamenoi", "가메노이 벳소", 6), ("y-murata", "산소 무라타", 7), ("y-countryroad", "컨트리로드 유스호스텔", 8)], dict(region="yufuin", frame=("yufuin",), lead="숙소 8곳 전체 지도입니다. 5번, 7번, 8번은 마을에서 떨어져 있습니다.", note="8번은 번지 중심 좌표라 실제 위치와 조금 다를 수 있습니다."))], None),
    "fukuoka-ryokan": ([(lambda: [("r-daimaru", "다이마루 벳소", 1), ("r-daikanso", "다이칸소", 2), ("r-ivy", "아이비 호텔 지쿠시노", 3)],
                         dict(region="futsukaichi", frame=("jr", "nishitetsu"), lead="후츠카이치 온천 지도입니다. 번호는 글의 숙소 번호입니다.")),
                        (lambda: [("r-taisenkaku", "다이센카쿠", 4), ("r-onoya", "호텔 파렌스 오노야", 5)],
                         dict(region="harazuru", frame=("oishi",), lead="하라즈루 온천 지도입니다. 번호는 글의 숙소 번호입니다.",
                              note="6번 롯포칸과 7번 하라즈루노마이는 정확한 좌표를 확인하지 못해 지도에 넣지 않았습니다."))], "후츠카이치 온천 가는 법</h2>\n"),
    "daimaru-besso-futsukaichi": ([(lambda: [("r-daimaru", "다이마루 벳소")],
                                    dict(region="futsukaichi", frame=("jr", "nishitetsu"), lead="JR 후츠카이치역·니시테쓰 후츠카이치역과 다이마루 벳소 위치입니다."))],
                                  "<small>하카타역에서 쾌속 약 15분</small></h2>\n"),
    "ninehours-hakata-station": ([(lambda: [("9h-hakata", "나인아워즈 하카타역")],
                                   dict(frame=("hakata",), lead="하카타역과 나인아워즈 하카타역 위치입니다. 하카타구치(서쪽) 쪽에 있습니다."))],
                                 "<small>하카타역 니시21 출구 3분</small></h2>\n"),
    "usj-january-hours-2027": ([(lambda: [("o-park-front", "더 파크 프런트 호텔"), ("o-kintetsu", "긴테츠 유니버설 시티"), ("o-keihan-tower", "게이한 유니버설 타워"), ("o-singulari", "더 싱귤라리 호텔"), ("o-port-vita", "유니버설 포트 비타"), ("o-port", "유니버설 포트"), ("o-liber", "리베르 호텔 오사카")],
                                 dict(region="usj", frame=("city", "sakurajima"), lead="유니버설시티역·사쿠라지마역과 USJ 근처 호텔 위치입니다."))],
                               "<small>20시 폐장 뒤 걸어서 돌아오기</small></h2>\n"),
    "usj-february-hours-2027": ([(lambda: [("o-park-front", "더 파크 프런트 호텔"), ("o-kintetsu", "긴테츠 유니버설 시티"), ("o-keihan-tower", "게이한 유니버설 타워"), ("o-singulari", "더 싱귤라리 호텔"), ("o-port-vita", "유니버설 포트 비타"), ("o-port", "유니버설 포트"), ("o-liber", "리베르 호텔 오사카")],
                                 dict(region="usj", frame=("city", "sakurajima"), lead="유니버설시티역·사쿠라지마역과 USJ 근처 호텔 위치입니다."))],
                               "<small>19~21시 폐장 뒤 걸어서 돌아오기</small></h2>\n"),
    "osaka-where-to-stay": ([(lambda: [], dict(region="osaka", frame=("umeda", "namba", "usj", "tennoji"), show=["umeda", "namba", "usj", "tennoji", "shinsaibashi", "nishikujo", "kyobashi"],
                              lead="오사카 시내 지도입니다. JR 오사카역(우메다)에서 난바역까지 직선거리로 " + station_gap("umeda", "namba", "osaka") + ", 유니버설시티역까지 " + station_gap("umeda", "usj", "osaka") + "입니다."))], None),
    "hakata-to-dazaifu": ([(lambda: [], dict(region="kyushu", frame=("hakata", "dazaifu"), show=["hakata", "dazaifu"], link=[("hakata", "dazaifu")], minspan=20000,
                 lead="하카타역에서 다자이후역까지 직선거리로 " + station_gap("hakata", "dazaifu", "kyushu") + "입니다."))], None),
    "hakata-to-yufuin": ([(lambda: [], dict(region="kyushu", frame=("hakata", "yufuin"), show=["hakata", "yufuin"], link=[("hakata", "yufuin")], minspan=20000,
                 lead="하카타역에서 유후인역까지 직선거리로 " + station_gap("hakata", "yufuin", "kyushu") + "입니다."))], None),
    "hakata-to-beppu": ([(lambda: [], dict(region="kyushu", frame=("hakata", "beppu"), show=["hakata", "beppu"], link=[("hakata", "beppu")], minspan=20000,
                 lead="하카타역에서 벳푸역까지 직선거리로 " + station_gap("hakata", "beppu", "kyushu") + "입니다."))], None),
    "hakata-to-kumamoto": ([(lambda: [], dict(region="kyushu", frame=("hakata", "kumamoto"), show=["hakata", "kumamoto"], link=[("hakata", "kumamoto")], minspan=20000,
                 lead="하카타역에서 구마모토역까지 직선거리로 " + station_gap("hakata", "kumamoto", "kyushu") + "입니다."))], None),
    "hakata-to-nagasaki": ([(lambda: [], dict(region="kyushu", frame=("hakata", "nagasaki"), show=["hakata", "nagasaki"], link=[("hakata", "nagasaki")], minspan=20000,
                 lead="하카타역에서 나가사키역까지 직선거리로 " + station_gap("hakata", "nagasaki", "kyushu") + "입니다."))], None),
    "jr-kyushu-rail-pass-worth-it": ([(lambda: [], dict(region="kyushu", frame=("hakata", "beppu", "kumamoto", "nagasaki"), show=["hakata", "yufuin", "beppu", "kumamoto", "nagasaki", "kokura"],
                 link=[("hakata", "yufuin"), ("hakata", "beppu"), ("hakata", "kumamoto"), ("hakata", "nagasaki")],
                 lead="하카타역에서 직선거리로 유후인역 " + station_gap("hakata", "yufuin", "kyushu") + ", 벳푸역 " + station_gap("hakata", "beppu", "kyushu") + ", 구마모토역 " + station_gap("hakata", "kumamoto", "kyushu") + ", 나가사키역 " + station_gap("hakata", "nagasaki", "kyushu") + "입니다."))], None),
    "kansai-airport-to-namba": ([(lambda: [], dict(region="kansai", frame=("kix", "namba", "umeda"), show=["kix", "namba", "umeda"], link=[("kix", "namba")], minspan=20000,
                 lead="간사이공항역에서 난카이 난바역까지 직선거리로 " + station_gap("kix", "namba", "kansai") + "입니다."))], None),
    "kansai-airport-to-umeda": ([(lambda: [], dict(region="kansai", frame=("kix", "namba", "umeda"), show=["kix", "namba", "umeda"], link=[("kix", "umeda")], minspan=20000,
                 lead="간사이공항역에서 JR 오사카역까지 직선거리로 " + station_gap("kix", "umeda", "kansai") + "입니다."))], "세 가지 방법 <small>한눈에 비교</small></h2>\n"),
    "osaka-usj-hotels": ([(lambda: [("o-park-front", "더 파크 프런트 호텔"), ("o-kintetsu", "긴테츠 유니버설 시티"), ("o-keihan-tower", "게이한 유니버설 타워"), ("o-singulari", "더 싱귤라리 호텔"), ("o-port-vita", "유니버설 포트 비타"), ("o-port", "유니버설 포트"), ("o-liber", "리베르 호텔 오사카")],
                           dict(region="usj", frame=("city", "sakurajima")))], None),
    "beppu-onsen-hotels": ([(lambda: [("b-amanek", "아마네쿠 벳푸 유라리", 1), ("b-kamenoi", "가메노이 호텔 벳푸", 2), ("b-shiragiku", "호텔 시라기쿠", 3), ("b-bokai", "유사이노야도 보카이", 4), ("b-suginoi", "스기노이 호텔", 5)],
                             dict(region="beppu", frame=("beppu",), lead="벳푸역 주변과 스기노이 호텔 지도입니다. 번호는 글의 숙소 번호입니다.",
                                  note="6번 산소 간나와엔과 7번 ANA 인터컨티넨탈은 북쪽 간나와 지역에 있고, 정확한 좌표를 확인하지 못해 지도에 넣지 않았습니다."))], None),
    "hotel-hankyu-respire-osaka": ([(lambda: [("o-respire", "한큐 레스파이어 오사카")],
                                     dict(region="umeda", frame=("jr",), lead="호텔 한큐 레스파이어 오사카와 오사카역 주변 지도입니다. 호텔은 오사카역 북동쪽 요도바시 우메다 타워에 있습니다."))],
                                   "위치와 가는 법 <small>JR 오사카역에서 약 3분</small></h2>\n"),
    "cross-hotel-osaka": ([(lambda: [("o-cross", "크로스호텔 오사카")],
                            dict(region="namba", frame=("metro",), minspan=900, lead="크로스호텔 오사카와 난바역 주변 지도입니다. 호텔은 도톤보리 강 북쪽에 있습니다."))],
                          "위치와 가는 법 <small>난바역 14번 출구에서 3분</small></h2>\n"),
    "hotel-nikko-osaka": ([(lambda: [("o-ssb-nikko", "호텔 닛코 오사카")],
                            dict(region="namba", frame=("shinsaibashi",), lead="호텔 닛코 오사카와 신사이바시역 주변 지도입니다. 호텔은 미도스지 서쪽, 역 8번 출구와 이어져 있습니다."))],
                          "위치와 가는 법 <small>신사이바시역 8번 출구 직결</small></h2>\n"),
    "suginoi-hotel-beppu": ([(lambda: [("b-suginoi", "스기노이 호텔")],
                              dict(region="beppu", frame=("beppu",), lead="벳푸역과 스기노이 호텔 위치 지도입니다. 호텔은 역 서쪽 산 중턱에 있어 무료 셔틀이나 택시로 갑니다."))],
                            "위치와 가는 법 <small>벳푸역에서 무료 셔틀로 약 10분</small></h2>\n"),
    "fukuoka-airport-to-hakata-tenjin": ([(lambda: [], dict(frame=("airport", "hakata", "tenjin"), show=["airport", "higashihie", "hakata", "gion", "nakasu", "tenjin"], lead="후쿠오카공항역에서 직선거리로 하카타역 " + station_gap("airport", "hakata") + ", 텐진역 " + station_gap("airport", "tenjin") + "입니다. 지하철역은 국내선 터미널에 있습니다."))], None),
    "hakata-chikushiguchi-to-fukuoka-airport": ([(lambda: [], dict(frame=("airport", "hakata", "tenjin"), show=["airport", "higashihie", "hakata", "gion", "nakasu", "tenjin"], lead="후쿠오카공항역에서 직선거리로 하카타역 " + station_gap("airport", "hakata") + ", 텐진역 " + station_gap("airport", "tenjin") + "입니다. 지하철역은 국내선 터미널에 있습니다."))], None),
    "fukuoka-christmas-market": ([(lambda: [("x-cityhall", "시청 서쪽 광장", 2), ("x-chuo-park", "텐진 중앙공원", 3), ("x-kihinkan", "귀빈관 앞", 4), ("x-daimyo-gc", "다이묘 가든시티", 5), ("x-passage", "파사주 광장", 6)],
                                   dict(frame=("tenjin", "nakasu", "tenjinminami"), lead="텐진 일대 회장 다섯 곳의 지도입니다. 번호는 위 표의 회장 번호입니다. 1번 하카타역 앞 광장은 하카타역 하카타구치 바로 앞, 7번 모모치하마는 후쿠오카 타워 앞이라 이 지도 밖에 있습니다.", note="2번은 시청 건물 좌표로, 회장은 그 서쪽 광장입니다."))], "텐진 일대 다섯 곳 <small>걸어서 이어 보기</small></h2>\n"),
    "fukuoka-new-year-opening-hours": ([(lambda: [("forza1", "포르자 치쿠시구치 1"), ("route-inn-hakata-ekimae-hakataguchi", "루트인 하카타에키마에"), ("jr-kyushu-hotel-blossom-hakata-chuo", "블러섬 하카타 중앙")], dict(frame=("hakata",), lead="하카타역과 이 글의 호텔 세 곳 지도입니다. 아뮤플라자와 하카타 한큐는 역 서쪽(하카타구치), 데이토스는 역 동쪽(치쿠시구치) 건물입니다."))], "연말연시에 묵기 편한 곳 <small>하카타역 근처</small></h2>\n"),
    "candeo-hotels-osaka-shinsaibashi": ([(lambda: [("o-ssb-candeo", "칸데오 오사카 신사이바시")],
                                           dict(region="namba", frame=("shinsaibashi", "metro"), lead="칸데오 호텔스 오사카 신사이바시와 주변 역 지도입니다. 호텔은 신사이바시역과 난바역 사이, 미도스지 큰길가에 있습니다."))],
                                         "위치와 가는 법 <small>신사이바시역·난바역 걸어서 5분</small></h2>\n"),
    "yufuin-sansuikan": ([(lambda: [("y-sansuikan", "유후인 산스이칸")],
                           dict(region="yufuin", frame=("yufuin",), lead="유후인 산스이칸과 유후인역 주변 지도입니다. 숙소는 역 남쪽에 있습니다."))],
                         "위치와 가는 법 <small>유후인역에서 걸어서 약 8분</small></h2>\n"),
    "hotel-granvia-osaka": ([(lambda: [("o-granvia", "호텔 그란비아 오사카")],
                              dict(region="umeda", frame=("jr",), lead="호텔 그란비아 오사카와 오사카역 주변 지도입니다. 호텔은 JR 오사카역 남쪽 건물에 있습니다."))],
                            "위치와 가는 법 <small>JR 오사카역 직결, 프런트 19층</small></h2>\n"),
    "osaka-station-hotel": ([(lambda: [("o-station-hotel", "오사카 스테이션 호텔")],
                              dict(region="umeda", frame=("jr",), lead="오사카 스테이션 호텔과 오사카역 주변 지도입니다. 호텔은 JR 오사카역 서쪽의 JP 타워 오사카에 있습니다."))],
                            "위치와 가는 법 <small>JR 오사카역 서쪽 개찰구 직결</small></h2>\n"),
    "swissotel-nankai-osaka": ([(lambda: [("o-swissotel", "스위스호텔 난카이 오사카")],
                                 dict(region="namba", frame=("nankai", "metro"), lead="스위스호텔 난카이 오사카와 난바역 주변 지도입니다. 호텔은 난카이 난바역 건물 위에 있습니다."))],
                               "위치와 가는 법 <small>난카이 3층 북쪽 개찰구에서 약 2분</small></h2>\n"),
    "with-the-style-fukuoka": ([(lambda: [("f-with-the-style", "위드 더 스타일 후쿠오카", 1), ("f-hakata-green-1", "하카타 그린 호텔 1호관", 2)],
                                dict(frame=("hakata",), lead="위드 더 스타일 후쿠오카와 하카타역 지쿠시구치 주변 지도입니다. 06번에서 비교한 하카타 그린 호텔 1호관도 함께 표시했습니다."))],
                              "위치와 가는 법 <small>하카타역 지쿠시구치에서 6분</small></h2>\n"),
    "hotel-il-palazzo-fukuoka": ([(lambda: [("f-il-palazzo", "호텔 일 팔라조", 1), ("mitsui-garden-hotel-fukuoka-nakasu", "미쓰이 가든 나카스", 2)],
                                  dict(frame=("tenjin", "nakasu"), lead="호텔 일 팔라조와 나카스·텐진 주변 지도입니다. 07번에서 비교한 미쓰이 가든 호텔 후쿠오카 나카스도 함께 표시했습니다."))],
                                "위치와 가는 법 <small>나카스 야타이 1분, 캐널시티 5분</small></h2>\n"),
    "hakata-green-hotel": ([(lambda: [("f-hakata-green-1", "하카타 그린 호텔 1호관", 1), ("f-hakata-green-annex", "하카타 그린 호텔 아넥스", 2), ("koko-hakata-shinkansenguchi", "KOKO 하카타 신칸센구치", 3)],
                            dict(frame=("hakata",), lead="하카타 그린 호텔 1호관·아넥스와 하카타역 지쿠시구치 주변 지도입니다. 08번에서 언급한 KOKO HOTEL 하카타 신칸센구치도 함께 표시했습니다."))],
                          "위치와 가는 법 <small>하카타역 지쿠시구치에서 1분</small></h2>\n"),
    "koko-hotel-hakata-shinkansenguchi": ([(lambda: [("koko-hakata-shinkansenguchi", "KOKO 하카타 신칸센구치"), ("apa-hotel-hakataeki-chikushiguchi", "아파 치쿠시구치")] + FORZA,
                                            dict(frame=("hakata",), lead="KOKO HOTEL 하카타 신칸센구치와 하카타역 치쿠시구치 주변 지도입니다. 아래 07번에서 비교한 아파 호텔과 호텔 포르자도 함께 표시했습니다."))],
                                          "위치와 가는 법 <small>치쿠시구치 도보 4분, 지하철 동6 출구 2분</small></h2>\n"),
    "dormy-inn-hakata-gion": ([(lambda: [("dormy-hakata-gion", "도미인 하카타 기온"), ("dormy-inn-premium-hakata-canal-city", "도미인 PREMIUM 캐널시티마에"), ("daiwa-gion", "다이와 로이넷 기온")],
        dict(frame=("gion", "kushida", "hakata"), lead="도미인 하카타 기온과 기온역·하카타역 주변 지도입니다. 아래 07번에서 비교한 도미인 PREMIUM 캐널시티마에와 다이와 로이넷 하카타 기온도 함께 표시했습니다."))],
        "위치와 가는 법 <small>기온역 3번 출구 1분, 하카타역 걸어서 10분</small></h2>\n"),
    "sutton-hotel-hakata-city": ([(lambda: [("sutton-hakata-city", "서튼 호텔 하카타 시티"), ("via-inn-hakataguchi-ekimae", "비아인 하카타구치"), ("nishitetsu-hotel-croom-hakata", "크룸 하카타")],
        dict(frame=("hakata",), lead="서튼 호텔 하카타 시티와 하카타역 하카타구치 주변 지도입니다. 아래 07번에서 비교한 비아인 하카타구치 에키마에와 니시테츠 호텔 크룸 하카타도 함께 표시했습니다."))],
        "위치와 가는 법 <small>하카타구치에서 걸어서 5~7분</small></h2>\n"),
    "hotel-new-otani-hakata": ([(lambda: [("newotani-hakata", "호텔 뉴오타니 하카타"), ("the-gate-hotel-fukuoka", "더 게이트 호텔"), ("candeo-hotels-fukuoka-tenjin", "칸데오 텐진")],
        dict(frame=("watanabe", "tenjin", "hakata"), lead="호텔 뉴오타니 하카타와 와타나베도리역·텐진·하카타역 주변 지도입니다. 아래 07번에서 비교한 더 게이트 호텔 후쿠오카와 칸데오 호텔스 후쿠오카 텐진도 함께 표시했습니다."))],
        "위치와 가는 법 <small>와타나베도리역 1분, 하카타역에서 지하철 5분</small></h2>\n"),
    "daiwa-roynet-hakata-gion": ([(lambda: [("daiwa-gion", "다이와 로이넷 하카타 기온"), ("daiwa-reisen", "레이센 PREMIER"), ("mitsui-gion", "미쓰이 가든 기온")],
                                   dict(frame=("gion", "kushida", "hakata"), lead="다이와 로이넷 호텔 하카타 기온과 기온역·하카타역 주변 지도입니다. 같은 계열의 레이센 PREMIER와 미쓰이 가든 호텔 기온도 함께 표시했습니다."))],
                                 "위치와 가는 법 <small>기온역 3번 출구 약 1분, 공항에서 지하철 약 8분</small></h2>\n"),
    "osaka-winter-illumination": ([(lambda: [("ox-kitamido", "미도스지 (기타미도 부근)", 1), ("ox-publichall", "중앙공회당", 2), ("ox-grandfront", "그랜드 프런트 오사카", 3), ("ox-skybldg", "우메다 스카이빌딩", 4), ("ox-nambaparks", "난바 파크스", 5), ("ox-tenshiba", "덴노지 덴시바", 6)],
                                    dict(region="osaka", frame=("umeda", "tennoji"), show=["umeda", "honmachi", "namba", "tennoji"], lead="2026년 오사카 일루미네이션 여섯 곳의 지도입니다. 번호는 아래 표의 회장 순서이고, 미도스지는 약 4km 구간 가운데 기타미도 부근을 찍었습니다."))],
                                  "회장별 기간·시간·가는 법 <small>6곳, 번호는 지도와 같은 순서</small></h2>\n"),
    "the-park-front-hotel-usj": ([(lambda: [("o-park-front", "더 파크 프런트 호텔")],
                                   dict(region="usj", frame=("city",), lead="더 파크 프런트 호텔과 유니버설시티역 주변 지도입니다. 호텔은 역과 USJ 정문 사이에 있습니다."))],
                                 "위치와 가는 법 <small>유니버설시티역에서 왼쪽으로 1분</small></h2>\n"),
    "hotel-liber-osaka": ([(lambda: [("o-liber", "리베르 호텔 오사카")],
                            dict(region="usj", frame=("city", "sakurajima"), lead="리베르 호텔 오사카와 사쿠라지마역·유니버설시티역 주변 지도입니다. 호텔은 사쿠라지마역 바로 옆에 있습니다."))],
                          "위치와 가는 법 <small>사쿠라지마역 1분, USJ 약 13분</small></h2>\n"),
    "osaka-christmas-market": ([(lambda: [("ox-skybldg", "우메다 스카이빌딩", 1), ("ox-hankyu", "한큐 우메다 본점", 2), ("ox-tenshiba", "덴노지 덴시바", 3), ("ox-nakanoshima", "나카노시마 공원", 4)],
                                 dict(region="osaka", frame=("umeda", "tennoji"), show=["umeda", "tennoji", "namba"], lead="2026년 오사카 크리스마스 마켓 네 곳의 지도입니다. 번호는 위 표의 회장 순서입니다."))],
                               "회장별 기간·시간·머그컵 <small>한눈에 보는 표</small></h2>\n"),
    "canopy-by-hilton-osaka-umeda": ([(lambda: [("o-canopy", "캐노피 바이 힐튼 오사카 우메다")],
                                       dict(region="umeda", frame=("jr", "hankyu"), lead="캐노피 바이 힐튼 오사카 우메다와 오사카역·우메다역 주변 지도입니다. 호텔은 오사카역 북쪽 그랑 그린 오사카 북관에 있습니다."))],
                                     "위치와 건물 <small>그랑 그린 오사카 북관 1층, 10~25층</small></h2>\n"),
    "hotel-hankyu-gran-respire-osaka": ([(lambda: [("o-gran-respire", "한큐 그란 레스파이어 오사카")],
        dict(region="umeda", frame=("jr", "hankyu",), lead="호텔 한큐 그란 레스파이어 오사카와 오사카역·우메다역 주변 지도입니다. 호텔은 오사카역 북서쪽 그랑 그린 오사카 남관에 있습니다."))],
        "위치와 가는 법 <small>JR 오사카역 우메키타 지하 출구 약 4분</small></h2>\n"),
    "apa-hotel-namba-ekimae-tower": ([(lambda: [("o-apa-namba", "아파호텔 난바역전 타워")],
        dict(region="namba", frame=("nankai", "metro"), lead="아파호텔 난바역전 타워와 난바역 주변 지도입니다. 호텔은 JR 난바역·OCAT 바로 옆, 난바역 서쪽에 있습니다."))],
        "위치와 가는 법 <small>JR 난바역 1분, 지하철 30번 출구 2분</small></h2>\n"),
    "namba-oriental-hotel": ([(lambda: [("o-namba-oriental", "난바 오리엔탈 호텔")],
        dict(region="namba", frame=("nankai", "metro"), lead="난바 오리엔탈 호텔과 난바역 주변 지도입니다. 호텔은 난카이 난바역 북동쪽 센니치마에 상점가 안에 있습니다."))],
        "위치와 가는 법 <small>센니치마에 상점가 안, 프런트 3층</small></h2>\n"),
    "yufuin-winter-weather": ([(lambda: [("y-sansuikan", "유후인 산스이칸", 1), ("y-tamanoyu", "유후인 다마노유", 2), ("y-kamenoi", "가메노이 벳소", 3)],
        dict(region="yufuin", frame=("yufuin",), lead="유후인역에서 긴린코 호수까지의 마을 지도입니다. 번호는 아래 표의 숙소 순서입니다."))],
        "겨울에 료칸 고르는 법 <small>역에서 가깝게, 또는 호숫가에</small></h2>\n"),
    "yufuin-beppu-parents-route": ([(lambda: [("b-shiragiku", "호텔 시라기쿠", 1), ("b-kamenoi", "가메노이 호텔 벳푸", 2)],
        dict(region="beppu", frame=("beppu",), lead="숙소 두 곳과 벳푸역 위치입니다. 36번 버스는 호텔 시라기쿠 앞을 지나 역 서쪽 출구에 닿습니다. 번호는 표의 숙소 순서입니다.",
             note="간나와의 지옥과 지옥찜 공방은 이 지도 북쪽 밖에 있습니다."))],
        "숙소 고르기 <small>벳푸역 서쪽 1박</small></h2>\n"),
    "yufuin-to-beppu": ([(lambda: [("b-shiragiku", "호텔 시라기쿠", 1), ("b-kamenoi", "가메노이 호텔 벳푸", 2), ("b-suginoi", "스기노이 호텔", 3)],
        dict(region="beppu", frame=("beppu",), lead="벳푸역 주변 지도입니다. 36번 버스는 역 서쪽 출구에 닿습니다. 번호는 아래 표의 숙소 순서입니다."))],
        "벳푸에 내려서 묵을 곳 <small>벳푸역 서쪽 출구 기준</small></h2>\n"),
    "beppu-jigoku-meguri": ([(lambda: [("b-shiragiku", "호텔 시라기쿠", 1), ("b-suginoi", "스기노이 호텔", 2)],
        dict(region="beppu", frame=("beppu",), lead="벳푸역 주변 지도입니다. 지옥행 버스는 역 서쪽 출구에서 떠납니다.",
             note="간나와의 지옥 7곳과 ANA 인터컨티넨탈, 산소 간나와엔은 이 지도 북쪽 밖에 있습니다."))],
        "어디에 묵을까 <small>간나와 또는 벳푸역</small></h2>\n"),
    "universal-port-vs-vita": ([(lambda: [("o-port", "호텔 유니버설 포트", 1), ("o-port-vita", "유니버설 포트 비타", 2)],
        dict(region="usj", frame=("city",), lead="유니버설시티역과 두 호텔의 위치입니다. 두 호텔은 역 남쪽에 이웃해 있습니다."))],
        "위치와 가는 길 <small>역은 비타, 파크는 같음</small></h2>\n"),
    "apa-hotel-osaka-umeda-eki-tower": ([(lambda: [("o-apa-umeda", "아파호텔 우메다역 타워")],
        dict(region="umeda", frame=("jr", "higashi"), lead="아파호텔 오사카 우메다역 타워와 우메다 주변 지도입니다. 호텔은 히가시우메다역 남쪽, JR 오사카역 남동쪽 소네자키에 있습니다."))],
        "위치와 가는 법 <small>히가시우메다역 4번 출구에서 3분</small></h2>\n"),
    "hotel-intergate-osaka-umeda": ([(lambda: [("o-intergate", "인터게이트 오사카 우메다")],
        dict(region="umeda", frame=("nishi", "jr"), lead="호텔 인터게이트 오사카 우메다와 오사카역 주변 지도입니다. 호텔은 니시우메다역 남서쪽에 있습니다."))],
        "위치와 가는 법 <small>니시우메다역 10번 출구에서 약 3분</small></h2>\n"),
    "hotel-shiragiku-beppu": ([(lambda: [("b-shiragiku", "호텔 시라기쿠")],
        dict(region="beppu", frame=("beppu",), lead="벳푸역과 호텔 시라기쿠 위치 지도입니다. 호텔은 역 서쪽에 있습니다."))],
        "위치와 가는 법 <small>벳푸역 서쪽 출구에서 약 7분</small></h2>\n"),
    "amanek-beppu-yulare": ([(lambda: [("b-amanek", "아마넥 벳푸 유라리")],
        dict(region="beppu", frame=("beppu",), lead="벳푸역과 아마넥 벳푸 유라리 위치 지도입니다. 호텔은 역 동쪽에 있습니다."))],
        "위치와 가는 법 <small>벳푸역 동쪽 출구에서 약 3분</small></h2>\n"),
    "hotel-vischio-osaka": ([(lambda: [("o-vischio", "호텔 비스키오 오사카")],
        dict(region="umeda", frame=("jr", "hankyu"), lead="호텔 비스키오 오사카와 오사카역·우메다역 주변 지도입니다. 호텔은 오사카역 북쪽 그랜드 프런트 오사카 북관 맞은편에 있습니다."))],
        "위치와 가는 법 <small>JR 오사카역 북쪽 5분</small></h2>\n"),
    "the-gate-hotel-osaka": ([(lambda: [("o-ssb-gate", "더 게이트 호텔 오사카")],
        dict(region="namba", frame=("shinsaibashi",), lead="더 게이트 호텔 오사카와 신사이바시역 주변 지도입니다. 호텔은 미도스지 동쪽, 역 북쪽 1번 출구와 이어져 있습니다."))],
        "위치와 가는 법 <small>신사이바시역 1번 출구 직결</small></h2>\n"),
    "del-style-osaka-shinsaibashi": ([(lambda: [("o-ssb-del", "DEL style 오사카 신사이바시")],
        dict(region="namba", frame=("shinsaibashi",), lead="DEL style 오사카 신사이바시와 신사이바시역 주변 지도입니다. 호텔은 역 1번 출구에서 북쪽으로 약 3분입니다."))],
        "위치와 가는 법 <small>신사이바시역 1번 출구 약 3분</small></h2>\n"),
    "fukuoka-where-to-stay": ([(lambda: [], dict(frame=("hakata", "tenjin", "nakasu"), lead="후쿠오카 시내 중심부 지도입니다. " + CENTER))], None),
    "fukuoka-3-days-itinerary-where-to-stay": ([(lambda: [], dict(frame=("hakata", "tenjin", "nakasu"), lead="숙소 후보 지역인 하카타역, 나카스, 텐진의 위치입니다. " + CENTER))], None),
    "fukuoka-yatai-guide": ([(lambda: [], dict(frame=("nakasu", "tenjin", "tenjinminami", "kushida"), lead="야타이가 모여 있는 나카스와 텐진 일대 지도입니다."))], None),
    "fukuoka-hotel-finder": ([(lambda: all_pins(), dict(dots=True, lead="주황 점이 이 글의 호텔 29곳입니다. " + CENTER))], None),
    "fukuoka-hotel-bed-width": ([(lambda: all_pins(), dict(dots=True, lead="주황 점이 이 글의 호텔 29곳입니다. " + CENTER))], None),
    "fukuoka-hotel-breakfast-checkout": ([(lambda: all_pins(), dict(dots=True, lead="주황 점이 이 글의 호텔 29곳입니다. " + CENTER))], None),
    "fukuoka-hotels-with-public-bath": ([(lambda: all_pins(bath=True), dict())], None),
    "fukuoka-family-hotels": ([(lambda: FAMILY, dict(MOMOCHI, lead="이 글의 호텔 6곳 위치입니다. 모모치 두 곳은 해변 옆이고, 나머지 네 곳은 하카타역과 캐널시티 근처입니다."))], None),
    "fukuoka-parents-3-days-route": ([(lambda: [("miyako-hotel-hakata", "미야코 하카타"), ("route-inn-hakata-ekimae-hakataguchi", "루트인 하카타구치")],
                                       dict(frame=("hakata", "kushida", "nakasu"), lead="1박째 숙소 후보와 3일차에 가는 쿠시다 신사·나카스 쪽 위치입니다. " + CENTER)),
                                      (lambda: [("y-sansuikan", "유후인 산스이칸")],
                                       dict(region="yufuin", frame=("yufuin",), lead="2박째 숙소 산스이칸과 유후인역 주변 지도입니다. 숙소는 역 남쪽에 있습니다."))],
                                     "숙소 두 곳 <small>하카타역 1박 + 유후인 1박</small></h2>\n"),
    "fukuoka-yufuin-kids-route": ([(lambda: [("miyako-hotel-hakata", "미야코 하카타"), ("canal-city-fukuoka-washington-hotel", "캐널시티 워싱턴")],
                                    dict(frame=("hakata", "kushida", "nakasu"), lead="1박째 미야코 호텔 하카타와 3박째 캐널시티 워싱턴 호텔, 4일차에 가는 나카스카와바타역(호빵맨 박물관) 위치입니다. " + CENTER)),
                                   (lambda: [("y-sansuikan", "유후인 산스이칸"), ("y-makibanoie", "마키바노이에")],
                                    dict(region="yufuin", frame=("yufuin",), lead="2박째 숙소 후보 두 곳과 유후인역 위치입니다. 두 곳 모두 역에서 남동쪽으로 걸어가는 방향에 있습니다."))],
                                  "숙소 세 곳 <small>하카타역 1박 + 유후인 1박 + 캐널시티 1박</small></h2>\n"),
    "fukuoka-kids-3-days-route": ([(lambda: [("miyako-hotel-hakata", "미야코 하카타"), ("canal-city-fukuoka-washington-hotel", "캐널시티 워싱턴")],
                                    dict(frame=("hakata", "kushida", "nakasu"), lead="숙소 후보 두 곳과 1일차에 가는 나카스카와바타역(호빵맨 박물관)·쿠시다진자마에역(캐널시티) 위치입니다. " + CENTER))],
                                  "숙소 고르기 <small>하카타역 2박, 아이 나이별로</small></h2>\n"),
    "yufuin-couple-1-night-route": ([(lambda: [("y-musoen", "무소엔"), ("y-yasuha", "야스하"), ("y-murata", "산소 무라타")],
                                      dict(region="yufuin", frame=("yufuin",), lead="료칸 후보 세 곳과 유후인역 위치입니다. 무소엔은 역 남쪽 언덕, 야스하와 산소 무라타는 역 북동쪽에 있고, 세 곳 모두 역에서 차로 갑니다."))],
                                    "료칸 고르기 <small>유후인 1박, 세 곳 비교</small></h2>\n"),
    "fukuoka-couple-yufuin-route": ([(lambda: [("hotel-okura-fukuoka", "호텔 오쿠라"), ("grand-hyatt-fukuoka", "그랜드 하얏트")],
                                      dict(frame=("hakata", "kushida", "nakasu"), lead="1박째 숙소 후보 두 곳과 1일차에 걸어서 가는 쿠시다 신사·캐널시티, 나카스 쪽 위치입니다. " + CENTER)),
                                     (lambda: [("y-hanayoshi", "하나요시"), ("y-kamenoi", "가메노이 벳소")],
                                      dict(region="yufuin", frame=("yufuin",), lead="2박째 료칸 후보 두 곳과 유후인역 위치입니다. 가메노이 벳소는 긴린코 호숫가에 있고, 하나요시는 역에서 송영 버스로 갑니다."))],
                                    "숙소 두 곳 <small>나카스 1박 + 유후인 료칸 1박</small></h2>\n"),
    "fukuoka-kids-1-night-route": ([(lambda: [("miyako-hotel-hakata", "미야코 하카타"), ("hotel-nikko-fukuoka", "호텔 닛코"), ("canal-city-fukuoka-washington-hotel", "캐널시티 워싱턴")],
                                    dict(frame=("hakata", "kushida", "nakasu"), lead="숙소 후보 세 곳과 하카타역·쿠시다진자마에역 위치입니다. 두 역 모두 나나쿠마선이라 동식물원·과학관까지 갈아타지 않습니다. " + CENTER))],
                                  "숙소 한 곳 <small>하카타역 1박, 가족 객실 위주</small></h2>\n"),
    "fukuoka-3-generation-route": ([(lambda: [("hilton", "힐튼 후쿠오카 시호크"), ("prince", "프린스 모모치하마"), ("canal-city-fukuoka-washington-hotel", "캐널시티 워싱턴")],
                                     dict(frame=("hakata", "kushida", "ohori", "tojinmachi", "nishijin"), show=["hakata", "kushida", "tenjin", "ohori", "tojinmachi", "nishijin"], lead="숙소 후보 세 곳과 2일차 오호리코엔역, 3일차 쿠시다진자마에역 위치입니다. 1·2번은 모모치 해변, 3번은 하카타 쪽입니다."))],
                                   "숙소 한 곳에 2박 <small>5~6명이 나눠 자는 방법</small></h2>\n"),
    "fukuoka-solo-1-night-route": ([(lambda: [("route-inn-hakata-ekimae-hakataguchi", "루트인 하카타구치"), ("nishitetsu-hotel-croom-hakata", "크룸 하카타"), ("apa-hotel-hakataeki-chikushiguchi", "아파 치쿠시구치"), ("dormy-inn-premium-hakata-canal-city", "도미인 캐널시티")],
                                     dict(frame=("hakata", "kushida", "nakasu"), lead="숙소 후보 네 곳과 1일차에 걸어서 가는 캐널시티·쿠시다 신사, 나카스 쪽 위치입니다. " + CENTER))],
                                   "숙소 한 곳 <small>하카타역 1박, 1인 객실 위주</small></h2>\n"),
    "fukuoka-food-3-days-route": ([(lambda: [("mitsui-garden-hotel-fukuoka-nakasu", "미쓰이 가든 나카스"), ("dormy-inn-premium-hakata-canal-city", "도미인 캐널시티"), ("candeo-hotels-fukuoka-tenjin", "칸데오 텐진")],
                                    dict(frame=("tenjin", "nakasu", "kushida"), lead="숙소 후보 세 곳과 나카스·텐진·캐널시티 쪽 위치입니다. " + CENTER))],
                                  "숙소 한 곳 <small>나카스·텐진 2박, 트윈룸 위주</small></h2>\n"),
    "fukuoka-new-year-eve-events": ([(lambda: [("nishitetsu-hotel-croom-hakata", "크룸 하카타"), ("mitsui-garden-hotel-fukuoka-nakasu", "미쓰이 가든 나카스"), ("candeo-hotels-fukuoka-tenjin", "칸데오 텐진"), ("hilton", "힐튼 시호크")],
                                      dict(MOMOCHI, lead="이 글의 숙소 네 곳과 하카타역·텐진역·모모치 쪽 역 위치입니다. " + CENTER))],
                                    "일정별 숙소 고르기 <small>밤에 걸어서 돌아올 수 있는 동네</small></h2>\n"),
    "fukuoka-new-year-route": ([(lambda: [("nishitetsu-hotel-croom-hakata-gion", "크룸 하카타 기온"), ("dormy-inn-premium-hakata-canal-city", "도미인 캐널시티"), ("miyako-hotel-hakata", "미야코 하카타")],
                                 dict(frame=("hakata", "kushida", "nakasu"), lead="숙소 후보 세 곳과 걸어서 가는 쿠시다 신사·캐널시티, 한 정거장 떨어진 하카타역 위치입니다. " + CENTER))],
                               "숙소 고르기 <small>쿠시다 신사 앞 2박</small></h2>\n"),
    "fukuoka-rainy-day-route": ([(lambda: [("miyako-hotel-hakata", "미야코 하카타"), ("hotel-okura-fukuoka", "호텔 오쿠라"), ("canal-city-fukuoka-washington-hotel", "캐널시티 워싱턴"), ("dormy-inn-premium-hakata-canal-city", "도미인 캐널시티")],
                                  dict(frame=("hakata", "tenjin", "nakasu", "kushida"), lead="숙소 후보 네 곳과 이 일정이 지나는 하카타역·나카스카와바타·캐널시티·텐진 위치입니다. " + CENTER))],
                                "숙소 고르기 <small>역·건물과 바로 이어진 곳</small></h2>\n"),
    "fukuoka-shopping-route": ([(lambda: [("solaria-nishitetsu-hotel-fukuoka", "솔라리아 니시테츠"), ("the-gate-hotel-fukuoka", "더 게이트"), ("jr-kyushu-hotel-blossom-hakata-chuo", "블러섬 하카타 중앙")],
                                  dict(frame=("hakata", "tenjin", "nakasu"), lead="숙소 후보 세 곳과 이 일정이 지나는 텐진·하카타역 위치입니다. 도스 프리미엄 아울렛은 지도 밖(사가현 도스시)에 있습니다. " + CENTER))],
                                "숙소 고르기 <small>텐진 1박, 짐 맡기기 쉬운 곳</small></h2>\n"),
    "dazaifu-yanagawa-day-route": ([(lambda: [("solaria-nishitetsu-hotel-fukuoka", "솔라리아 니시테츠"), ("candeo-hotels-fukuoka-tenjin", "칸데오 텐진"), ("nishitetsu-grand-hotel", "니시테츠 그랜드"), ("nishitetsu-hotel-croom-hakata", "크룸 하카타")],
                                  dict(frame=("hakata", "tenjin"), lead="숙소 후보 네 곳 위치입니다. 세 곳은 아침 특급을 타는 니시테츠 후쿠오카(텐진)역 가까이, 한 곳은 하카타역에 있습니다. 다자이후와 야나가와는 지도 밖(남쪽)에 있습니다. " + CENTER))],
                                "숙소 고르기 <small>텐진 1박, 아침 특급 타기 좋은 곳</small></h2>\n"),
    "fukuoka-winter-3-days-route": ([(lambda: [("dormy-inn-premium-hakata-canal-city", "도미인 캐널시티"), ("mitsui-garden-hotel-fukuoka-nakasu", "미쓰이 가든 나카스"), ("route-inn-hakata-ekimae-hakataguchi", "루트인 하카타구치")],
                                  dict(frame=("hakata", "nakasu", "kushida"), lead="숙소 후보 세 곳과 첫날 저녁에 걷는 캐널시티·나카스, 둘째 날 저녁의 하카타역 위치입니다. 다자이후와 후쓰카이치 온천은 지도 밖(남쪽)에 있습니다. " + CENTER))],
                                "숙소 고르기 <small>천연온천 대욕장, 걸어서 돌아올 수 있는 곳</small></h2>\n"),
    "fukuoka-nagasaki-route": ([(lambda: [("jr-kyushu-hotel-blossom-hakata-chuo", "블러섬 하카타 중앙"), ("nishitetsu-hotel-croom-hakata", "크룸 하카타"), ("miyako-hotel-hakata", "미야코 하카타")],
                                  dict(frame=("hakata", "gion", "kushida"), lead="둘째 날 밤에 묵는 하카타역 숙소 후보 세 곳과 셋째 날 가는 쿠시다 신사 쪽(기온역) 위치입니다. 나가사키는 지도 밖(하카타역에서 직선거리로 약 106km)에 있습니다. " + CENTER))],
                                "숙소 고르기 <small>1박은 나가사키역 앞, 1박은 하카타구치</small></h2>\n"),
    "fukuoka-transit-pass": ([(lambda: [], dict(frame=("hakata", "tenjin", "nakasu"), lead="지하철 공항선이 지나는 후쿠오카 시내 중심부 지도입니다. " + CENTER))], None),
    "fukuoka-budget-hotels": ([(lambda: [("route-inn-hakata-ekimae-hakataguchi", "루트인 하카타구치"), ("nishitetsu-hotel-croom-hakata", "크룸 하카타"), ("apa-hotel-hakataeki-chikushiguchi", "아파 치쿠시구치"), ("richmond-hotel-hakata-ekimae", "리치먼드 하카타"), ("hotel-mystays-fukuoka-tenjin", "마이스테이즈 텐진"), ("candeo-hotels-fukuoka-tenjin", "칸데오 텐진")],
                                dict(frame=("hakata", "tenjin"), lead="이 글의 호텔 6곳 위치입니다. 네 곳은 하카타역 양쪽, 두 곳은 텐진에 있습니다. " + CENTER))], None),
    "fukuoka-hotel-parking": ([(lambda: [("route-inn-hakata-ekimae-hakataguchi", "루트인 하카타구치"), ("hotel-nikko-fukuoka", "호텔 닛코"), ("miyako-hotel-hakata", "미야코 하카타"), ("dormy-inn-premium-hakata-canal-city", "도미인 캐널시티"), ("canal-city-fukuoka-washington-hotel", "캐널시티 워싱턴"), ("hotel-okura-fukuoka", "호텔 오쿠라"), ("solaria-nishitetsu-hotel-fukuoka", "솔라리아 니시테츠")],
                                dict(frame=("hakata", "tenjin"), lead="글에 나오는 호텔 중 7곳의 위치입니다. 나머지 호텔은 비교표의 지역을 참고하세요. " + CENTER))], None),
    "fukuoka-shopping-guide": ([(lambda: [], dict(frame=("hakata", "tenjin", "nakasu"), lead="쇼핑 코스 두 곳인 텐진과 하카타역, 그 사이 나카스(캐널시티) 위치입니다. " + CENTER))], None),
    "fukuoka-shopping-8-spots": ([(lambda: [], dict(frame=("hakata", "tenjin", "nakasu", "watanabe"), show=["hakata", "gion", "nakasu", "tenjin", "tenjinminami", "kushida", "watanabe"], lead="시내 쇼핑 4곳이 모인 텐진(원빌·지하상가), 하카타역(JR 하카타시티), 쿠시다진자마에역(캐널시티), 와타나베도리역(야나기바시 시장) 위치입니다. 라라포트(다케시타역), 다자이후, 도스 아울렛은 이 지도 밖입니다."))], None),
    "fukuoka-sakura-2027": ([(lambda: [], dict(frame=("tenjin", "akasaka", "ohori"), show=["tenjin", "akasaka", "ohori", "tojinmachi"], lead="시내 벚꽃 명소가 모인 텐진 서쪽 지도입니다. 마이즈루공원은 아카사카역·오호리공원역 사이, 니시공원은 오호리공원 북쪽에 있습니다."))], None),
    "fukuoka-coin-laundry": ([(lambda: [], dict(frame=("hakata", "tenjin", "nakasu"), lead="코인세탁방을 찾는 기준이 되는 하카타·나카스·텐진 위치입니다. " + CENTER))], None),
    "fukuoka-airport-lounge": ([(lambda: [], dict(frame=("airport", "hakata", "tenjin"), show=["airport", "higashihie", "hakata", "gion", "nakasu", "tenjin"], lead="후쿠오카공항역에서 직선거리로 하카타역 " + station_gap("airport", "hakata") + ", 텐진역 " + station_gap("airport", "tenjin") + "입니다. 지하철역은 국내선 터미널에 있습니다."))], None),
    "fukuoka-sim-wifi": ([(lambda: [], dict(frame=("airport", "hakata", "tenjin"), show=["airport", "higashihie", "hakata", "gion", "nakasu", "tenjin"], lead="무료 와이파이가 있는 후쿠오카공항역·하카타역·텐진역 위치입니다."))], None),
    "osaka-transport-pass": ([(lambda: [], dict(region="osaka", frame=("umeda", "namba", "usj", "tennoji"), show=["umeda", "namba", "usj", "tennoji", "shinsaibashi"], lead="패스를 쓰며 다니는 오사카 시내 주요 역 지도입니다."))], None),
    "kitakyushu-day-trip": ([(lambda: [], dict(region="kyushu", frame=("hakata", "kokura"), show=["hakata", "kokura"], link=[("hakata", "kokura")], minspan=20000, lead="하카타역에서 고쿠라역까지 직선거리로 " + station_gap("hakata", "kokura", "kyushu") + "입니다."))], None),
    "hotel-keihan-namba-grande": ([(lambda: [("o-keihan-namba", "호텔 게이한 난바 그란데")],
        dict(region="namba", frame=("nankai", "metro"), lead="호텔 게이한 난바 그란데와 난바역 주변 지도입니다. 호텔은 난카이 난바역 남쪽, 난바파크스 남쪽에 있습니다."))],
        "위치와 가는 법 <small>난카이 난바역 남쪽 개찰구 약 6분</small></h2>\n"),
    "monterey-grasmere-osaka": ([(lambda: [("o-monterey-grasmere", "호텔 몬테레이 그라스미어 오사카")],
        dict(region="namba", frame=("jr", "nankai"), show=["jr", "metro", "nankai", "nipponbashi", "shinsaibashi"], lead="호텔과 난바 주변 역 위치입니다. 호텔은 JR 난바역 바로 옆, 난카이 난바역에서는 북서쪽에 있습니다."))],
        "난바역에서 가는 법 <small>노선마다 출구가 다릅니다</small></h2>\n"),
    "kamenoi-hotel-beppu": ([(lambda: [("b-kamenoi", "카메노이 호텔 벳푸")],
        dict(region="beppu", frame=("beppu",), lead="벳푸역과 카메노이 호텔 벳푸 위치 지도입니다. 호텔은 역 남동쪽 주오마치에 있습니다."))],
        "위치와 가는 법 <small>JR 벳푸역 걸어서 약 5분</small></h2>\n"),
    "fraser-residence-nankai-osaka": ([(lambda: [("o-fraser", "프레이저 레지던스 난카이 오사카")],
        dict(region="namba", frame=("nankai", "metro"), lead="프레이저 레지던스 난카이 오사카와 난바역 주변 지도입니다. 호텔은 난카이 난바역 서쪽 난바나카 교차로 옆에 있습니다."))],
        "위치와 가는 법 <small>난바역 걸어서 3~5분</small></h2>\n"),
    "hotel-royal-classic-osaka": ([(lambda: [("o-royal-classic", "호텔 로열 클래식 오사카")],
        dict(region="namba", frame=("nankai", "metro"), lead="호텔 로열 클래식 오사카와 난바역 주변 지도입니다. 호텔은 지하철 난바역 12번 출구 바로 위에 있습니다."))],
        "위치와 가는 법 <small>지하철 난바역 12번 출구 직결</small></h2>\n"),
    "osaka-toka-ebisu-2027": ([(lambda: [("o-imamiya-ebisu", "이마미야 에비스 신사"), ("o-keihan-namba", "호텔 게이한 난바 그란데")],
        dict(region="namba", frame=("nankai", "metro"), lead="이마미야 에비스 신사와 난바역 주변 지도입니다. 신사는 난카이 난바역 남쪽, 호텔 게이한 난바 그란데보다 더 남쪽에 있습니다."))],
        "가는 법 <small>난카이 이마미야에비스역에서 바로</small></h2>\n"),
    "toyoko-inn-hakata": ([(lambda: [("f-toyoko-gion", "에키마에 기온", 1), ("f-toyoko-hakataguchi", "하카타구치 에키마에", 2), ("f-toyoko-bt", "버스터미널 마에", 3), ("f-toyoko-minami", "에키 미나미", 4), ("f-toyoko-nishinakasu", "니시 나카스", 5), ("f-toyoko-tenjin", "후쿠오카 텐진", 6)],
        dict(frame=("hakata", "gion", "nakasu", "tenjin"), show=["hakata", "gion", "nakasu", "tenjin", "tenjinminami", "kushida"], lead="토요코인 하카타·텐진 지점 6곳의 위치입니다. 2번과 3번은 하카타 버스터미널 옆에 나란히 있습니다."))],
        "위치 <small>어느 역을 많이 쓰나</small></h2>\n"),
    "yufuin-new-year-opening-hours": ([(lambda: [("y-sansuikan", "유후인 산스이칸", 1), ("y-shuhokan", "호텔 슈호칸", 2), ("y-kamenoi", "가메노이 벳소", 3)],
        dict(region="yufuin", frame=("yufuin",), lead="유후인역에서 긴린코 호수까지의 마을 지도입니다. 관광안내소는 유후인역 바로 옆이고, 번호는 아래 숙소 순서입니다."))],
        "일정과 숙소 <small>1월 1일을 어떻게 보낼까</small></h2>\n"),
    "dormy-inn-osaka": ([(lambda: [("o-dormy-premium-namba", "도미인 프리미엄 난바", 1), ("o-dormy-annex", "난바 아넥스", 2), ("o-nono-namba", "온야도 노노 난바", 3)],
        dict(region="namba", frame=("nipponbashi", "metro", "shinsaibashi"), lead="난바 쪽 도미인 3곳과 닛폰바시역·난바역·신사이바시역 위치입니다. 타니마치는 이 지도에서 북동쪽으로 벗어난 곳에 있습니다."))],
        "위치와 가는 법 <small>난바역보다 닛폰바시역이 가깝습니다</small></h2>\n"),
    "hotel-resol-trinity-hakata": ([(lambda: [("f-resol", "호텔 레솔 트리니티 하카타"), ("mitsui-garden-hotel-fukuoka-nakasu", "미쓰이 가든 나카스"), ("dormy-inn-premium-hakata-canal-city", "도미인 PREMIUM 캐널시티마에"), ("f-il-palazzo", "호텔 일 팔라조")],
        dict(frame=("nakasu", "tenjin", "kushida"), lead="호텔 레솔 트리니티 하카타와 나카스 주변 지도입니다. 08번에서 비교한 호텔 세 곳도 함께 표시했습니다."))],
        "위치와 가는 법 <small>하카타역이 아니라 나카스입니다</small></h2>\n"),
    "nishitetsu-inn-fukuoka-tenjin": ([(lambda: [("f-nnr-inn-fukuoka", "니시테츠 인 후쿠오카", 1), ("f-nnr-inn-tenjin", "니시테츠 인 텐진", 2)],
        dict(frame=("nakasu", "tenjin", "tenjinminami"), show=["nakasu", "tenjin", "tenjinminami", "nishitetsu", "watanabe"], lead="두 호텔과 텐진·나카스 주변 역 위치입니다. 1번은 텐진과 나카스 사이, 2번은 텐진 남쪽입니다."))],
        "위치와 가는 법 <small>텐진역이냐 텐진미나미역이냐</small></h2>\n"),
    "royal-park-canvas-fukuoka-nakasu": ([(lambda: [("f-royalpark-canvas", "더 로얄 파크 캔버스"), ("mitsui-garden-hotel-fukuoka-nakasu", "미쓰이 가든 나카스"), ("f-resol", "호텔 레솔 트리니티 하카타"), ("dormy-inn-premium-hakata-canal-city", "도미인 PREMIUM 캐널시티마에")],
        dict(frame=("nakasu", "tenjin", "kushida"), lead="더 로얄 파크 캔버스 후쿠오카 나카스와 나카스 주변 지도입니다. 글 끝에서 비교한 호텔 세 곳도 함께 표시했습니다."))],
        "위치와 가는 법 <small>공항에서 갈아타지 않고 9분</small></h2>\n"),
    "super-hotel-hakata": ([(lambda: [("f-super-premier", "슈퍼호텔 프리미어 하카타역", 1), ("f-super-inn", "슈퍼호텔 Inn 하카타", 2)],
        dict(frame=("hakata", "gion", "nakasu"), show=["hakata", "gion", "nakasu", "kushida"], lead="하카타역과 슈퍼호텔 2곳의 위치입니다. 1번은 하카타역 남쪽, 2번은 나카스카와바타역 북동쪽 고후쿠마치에 있습니다."))],
        "위치와 가는 법 <small>하카타역이냐 고후쿠마치역이냐</small></h2>\n"),
    "yufuin-day-onsen": ([(lambda: [("y-musoen", "무소엔", 1), ("y-yasuha", "야스하", 2), ("y-tsukanoma", "쓰카노마", 3), ("y-sansuikan", "산스이칸", 4), ("y-otomaru", "오토마루 온천관", 5), ("y-yunotsubo-onsen", "유노쓰보 온천", 6), ("y-yufudake-onsen", "유후다케 온천", 7)],
        dict(region="yufuin", frame=("yufuin",), lead="유후인역과 당일 온천 7곳의 위치입니다. 산스이칸·오토마루·유노쓰보는 역 쪽 마을 안에 있고, 무소엔은 남쪽, 야스하와 쓰카노마는 북쪽 언덕에 있습니다."))],
        "8곳 한눈에 비교 <small>요금과 접수 시간</small></h2>\n"),
    "hotel-keihan-universal-tower": ([(lambda: [("o-keihan-tower", "호텔 케이한 유니버셜 타워"), ("o-park-front", "더 파크 프런트 호텔"), ("o-liber", "리베르 호텔 오사카")],
        dict(region="usj", frame=("city", "sakurajima"), lead="호텔 케이한 유니버셜 타워와 유니버설시티역 위치입니다. 글에서 함께 소개한 호텔 두 곳도 표시했습니다."))],
        "가는 법 <small>역에서 로손 모퉁이, 프런트는 4층</small></h2>\n"),
    "yufuin-yasuha": ([(lambda: [("y-yasuha", "유후인 야스하")],
        dict(region="yufuin", frame=("yufuin",), lead="JR 유후인역과 야스하 위치입니다. 료칸은 역 북쪽 언덕 위 가와카미 지역에 있습니다."))],
        "가는 법과 무료 픽업 <small>전날까지 신청</small></h2>\n"),
    "yufuin-shuhokan": ([(lambda: [("y-shuhokan", "유후인 호텔 슈호칸")],
        dict(region="yufuin", frame=("yufuin",), lead="JR 유후인역과 슈호칸 위치입니다. 호텔은 역 북쪽 가와카미 지역에 있고, 공식 안내로 걸어서 12분입니다."))],
        "가는 법 <small>역에서 걸어서 12분, 송영 없음</small></h2>\n"),
    "singulari-hotel-usj": ([(lambda: [("o-singulari", "더 싱귤러리 호텔"), ("o-keihan-tower", "호텔 케이한 유니버셜 타워")],
        dict(region="usj", frame=("city", "sakurajima"), lead="더 싱귤러리 호텔과 유니버설시티역 위치입니다. 06번에서 함께 소개한 호텔 케이한 유니버셜 타워도 표시했습니다."))],
        "위치와 가는 법 <small>유니버설시티역 직결</small></h2>\n"),
    "torifito-hakata-gion": ([(lambda: [("torifito", "토리피토 하카타 기온")],
        dict(frame=("gion", "kushida", "hakata", "nakasu"), lead="토리피토 하카타 기온과 기온역·구시다진자마에역·하카타역 위치입니다. 호텔 안내로 기온역 2번 출구에서 걸어서 약 5분입니다."))],
        "위치와 가는 법 <small>기온역 2번 출구에서 5분</small></h2>\n"),
    "band-hotel-hakata": ([(lambda: [("band", "밴드호텔 하카타"), ("mitsui-garden-hotel-fukuoka-nakasu", "미쓰이 가든 나카스")],
        dict(frame=("nakasu", "kushida", "tenjin"), lead="밴드호텔 하카타와 주변 역 위치입니다. 06번에서 소개한 미쓰이 가든 호텔 나카스도 함께 표시했습니다. 거리는 직선거리입니다."))],
        "위치 <small>하루요시, 나카스 남쪽 강 건너편</small></h2>\n"),
    "fukuoka-bus-fare-2027": ([(lambda: [("solaria-nishitetsu-hotel-fukuoka", "솔라리아 니시테츠 (텐진 버스센터 위)"), ("nishitetsu-hotel-croom-hakata", "크룸 하카타")],
        dict(frame=("airport", "hakata", "tenjin"), show=["airport", "higashihie", "hakata", "gion", "nakasu", "tenjin"], lead="텐진~하카타역(150엔 구간)과 공항 국제선 버스가 오가는 시내 중심부입니다. 06번에서 소개한 버스터미널 근처 호텔 두 곳도 표시했습니다. 거리는 직선거리입니다."))],
        "공항버스·다자이후 버스 <small>현금 +30엔, 캐시리스 +20엔</small></h2>\n"),
    "bouncee-by-rihga-hakata": ([(lambda: [("bouncee", "BOUNCEE by RIHGA"), ("torifito", "토리피토 하카타 기온")],
        dict(frame=("gion", "kushida", "hakata", "nakasu"), lead="BOUNCEE by RIHGA와 쿠시다진자마에역·기온역·하카타역 위치입니다. 06번에서 소개한 토리피토 하카타 기온도 함께 표시했습니다. 거리는 직선거리입니다."))],
        "위치와 가는 법 <small>쿠시다진자마에역 5번 출구 1분</small></h2>\n"),
    "onyado-nono-namba": ([(lambda: [("o-nono-namba", "온야도 노노 난바"), ("o-dormy-premium-namba", "도미인 프리미엄 난바")],
        dict(region="namba", frame=("nipponbashi", "metro", "shinsaibashi"), lead="온야도 노노 난바와 닛폰바시역·난바역 위치입니다. 07번에서 소개한 도미인 프리미엄 난바도 함께 표시했습니다. 거리는 직선거리입니다."))],
        "위치와 가는 법 <small>닛폰바시역 6번 출구 1분</small></h2>\n"),
    "yufuin-musoen": ([(lambda: [("y-musoen", "무소엔"), ("y-yasuha", "유후인 야스하")],
        dict(region="yufuin", frame=("yufuin",), lead="JR 유후인역과 무소엔 위치입니다. 무소엔은 역 남쪽 언덕 위에 있습니다. 07번에서 소개한 야스하도 함께 표시했습니다. 거리는 직선거리입니다."))],
        "위치와 가는 법 <small>송영 없음, 택시 약 5분</small></h2>\n"),
    "kamenoi-besso-yufuin": ([(lambda: [("y-kamenoi", "카메노이 벳소")],
        dict(region="yufuin", frame=("yufuin",), lead="JR 유후인역과 카메노이 벳소 위치입니다. 카메노이 벳소는 긴린코 호숫가에 있습니다. 거리는 직선거리입니다."))],
        "위치와 가는 법 <small>유후인역 택시 약 5분</small></h2>\n"),
    "the-knot-fukuoka-tenjin": ([(lambda: [("knot", "THE KNOT 텐진")],
        dict(frame=("tenjin", "akasaka"), show=["tenjin", "akasaka", "nishitetsu"], lead="THE KNOT FUKUOKA Tenjin과 아카사카역·텐진역 위치입니다. 호텔은 두 역 사이 다이묘 1초메에 있습니다. 거리는 직선거리입니다."))],
        "위치와 가는 법 <small>아카사카역 5번 출구 약 4분</small></h2>\n"),
    "base-layer-hotel-fukuoka": ([(lambda: [("baselayer", "BASE LAYER HOTEL")],
        dict(frame=("watanabe", "yakuin"), show=["watanabe", "yakuin", "tenjinminami"], lead="BASE LAYER HOTEL FUKUOKA와 와타나베도리역·야쿠인역 위치입니다. 거리는 직선거리입니다."))],
        "위치와 가는 법 <small>와타나베도리역 7분</small></h2>\n"),
    "yufuin-makibanoie": ([(lambda: [("y-makibanoie", "마키바노이에")],
        dict(region="yufuin", frame=("yufuin",), lead="JR 유후인역과 마키바노이에 위치입니다. 거리는 직선거리입니다."))],
        "위치와 가는 법 <small>유후인역에서 걸어서 8~15분</small></h2>\n"),
    "yufuin-tamanoyu": ([(lambda: [("y-tamanoyu", "타마노유")],
        dict(region="yufuin", frame=("yufuin",), lead="JR 유후인역과 타마노유 위치입니다. 타마노유는 유노쓰보 거리에서 골목으로 들어간 곳에 있습니다."))],
        "위치와 가는 법 <small>유노쓰보 거리에서 골목 안쪽</small></h2>\n"),
    "first-cabin-hakata": ([(lambda: [("firstcabin", "퍼스트 캐빈 하카타")],
        dict(lead="퍼스트 캐빈 하카타와 가까운 지하철역 위치입니다. 나카스카와바타역 4번 출구와 바로 이어집니다."))],
        "위치와 가는 법 <small>나카스카와바타역 4번 출구 직결</small></h2>\n"),
    "osaka-sakura-2027": ([(lambda: [("ox-osakajo", "오사카성", 1), ("ox-sakuranomiya", "사쿠라노미야역 (강가 벚꽃길)", 2), ("ox-mint", "조폐국", 3)],
        dict(region="osaka", frame=("umeda", "kyobashi"), show=["umeda", "honmachi", "kyobashi"], lead="오사카 시내 벚꽃 명소 세 곳의 위치입니다. 번호는 위 표의 순서이고, 만박기념공원은 북쪽으로 멀리 있어 넣지 않았습니다."))],
        "하루 동선 <small>강가 → 조폐국 → 오사카성</small></h2>\n"),
    "sansou-murata-yufuin": ([(lambda: [("y-murata", "산소 무라타"), ("y-shuhokan", "유후인 호텔 슈호칸")],
        dict(region="yufuin", frame=("yufuin",), lead="JR 유후인역과 산소 무라타 위치입니다. 06번에서 소개한 슈호칸도 함께 표시했습니다. 거리는 직선거리입니다."))],
        "위치와 송영 <small>가와카미, 유후인 안 무료 송영</small></h2>\n"),
    "yufuin-tsukanoma": ([(lambda: [("y-tsukanoma", "유후인 츠카노마"), ("y-yasuha", "유후인 야스하")],
        dict(region="yufuin", frame=("yufuin",), lead="JR 유후인역과 츠카노마 위치입니다. 츠카노마는 역 북쪽 가와카미 언덕에 있습니다. 07번에서 소개한 야스하도 함께 표시했습니다. 거리는 직선거리입니다."))],
        "가는 법과 체크인 <small>중심부에서 차로 5분, 걸으면 오르막</small></h2>\n"),
    "kyushu-parents-5-days-route": ([(lambda: [("y-sansuikan", "유후인 산스이칸")],
        dict(region="yufuin", frame=("yufuin",), lead="2박째 유후인 산스이칸과 JR 유후인역 위치입니다. 거리는 직선거리입니다.")),
        (lambda: [("b-kamenoi", "가메노이 호텔 벳푸", 1), ("b-shiragiku", "호텔 시라기쿠", 2)],
        dict(region="beppu", frame=("beppu",), lead="3박째 벳푸 숙소 두 곳과 JR 벳푸역 위치입니다. 1번은 표의 3박째 A, 2번은 B입니다.",
             note="간나와의 지옥과 지옥찜 공방은 이 지도 북쪽 밖에 있습니다."))],
        "숙소 고르기 <small>네 밤 모두 역이나 정류장 가까이</small></h2>\n"),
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
