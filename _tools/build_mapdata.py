"""Turn raw Overpass JSON into a compact drawing file: python build_mapdata.py out.json lat0 raw1.json [raw2.json ...] -- labels.json"""
import json, math, sys, pathlib

out_path, lat0 = sys.argv[1], float(sys.argv[2])
KEEP_TUNNEL = "--tunnels" in sys.argv
if KEEP_TUNNEL:
    sys.argv.remove("--tunnels")
sep = sys.argv.index("--")
raws, label_file = sys.argv[3:sep], sys.argv[sep + 1]
LABELS = json.loads(pathlib.Path(label_file).read_text("utf-8"))   # {"w123": ["라벨", priority] ...}
MX = 111320 * math.cos(math.radians(lat0)); MY = 110540
CLS = {"motorway": 0, "motorway_link": 0, "trunk": 1, "trunk_link": 1, "primary": 1, "primary_link": 1, "secondary": 1,
       "tertiary": 2, "unclassified": 3, "residential": 3, "living_street": 3, "pedestrian": 4}


def pt(g):
    return (round(g["lon"] * MX), round(-g["lat"] * MY))


def simp(p, tol):
    if len(p) < 3:
        return p
    a, b = p[0], p[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    best, bi = 0, 0
    for i in range(1, len(p) - 1):
        d = abs((p[i][0] - a[0]) * dy - (p[i][1] - a[1]) * dx) / L if (dx or dy) else math.hypot(p[i][0] - a[0], p[i][1] - a[1])
        if d > best:
            best, bi = d, i
    if best <= tol:
        return [a, b]
    return simp(p[:bi + 1], tol)[:-1] + simp(p[bi:], tol)


def stitch(ways):
    """join open ways that share end points into longer chains / rings"""
    ways = [list(w) for w in ways if len(w) > 1]
    out = []
    while ways:
        cur = ways.pop()
        grew = True
        while grew and cur[0] != cur[-1]:
            grew = False
            for i, w in enumerate(ways):
                if w[0] == cur[-1]:
                    cur += w[1:]
                elif w[-1] == cur[-1]:
                    cur += w[-2::-1]
                elif w[-1] == cur[0]:
                    cur = w[:-1] + cur
                elif w[0] == cur[0]:
                    cur = w[:0:-1] + cur
                else:
                    continue
                ways.pop(i); grew = True
                break
        out.append(cur)
    return out


seen = set()
roads = {i: [] for i in range(5)}
rail, water, parks, coast, marks, exits = [], [], [], [], {}, []
for raw in raws:
    for e in json.loads(pathlib.Path(raw).read_text("utf-8"))["elements"]:
        key = e["type"][0] + str(e["id"])
        if key in seen:
            continue
        seen.add(key)
        t = e.get("tags", {})
        geom = [pt(g) for g in e.get("geometry", [])] if e["type"] == "way" else []
        if key in LABELS:
            if e["type"] == "node":
                marks[key] = {"ko": LABELS[key][0], "pri": LABELS[key][1], "at": pt(e)}
            else:
                if e["type"] == "relation":
                    rings = stitch([[pt(g) for g in m["geometry"]] for m in e.get("members", []) if m.get("role") != "inner" and m.get("geometry")])
                    geom = max(rings, key=len) if rings else []
                if not geom:
                    continue
                g = simp(geom, 1.5)
                marks[key] = {"ko": LABELS[key][0], "pri": LABELS[key][1], "poly": g,
                              "at": (round(sum(p[0] for p in g) / len(g)), round(sum(p[1] for p in g) / len(g)))}
        if e["type"] == "node":
            if t.get("railway") == "subway_entrance":
                exits.append([*pt(e), t.get("ref", "")])
            continue
        if "highway" in t and t["highway"] in CLS:
            if t.get("tunnel") or t.get("indoor") or t.get("covered") == "yes" and t["highway"] == "pedestrian" and False:
                continue
            if t.get("layer", "0").startswith("-") or t.get("level", "0").startswith("-"):
                continue
            if t["highway"] == "pedestrian" and t.get("area") == "yes":
                continue
            roads[CLS[t["highway"]]].append(simp(geom, 2))
        elif t.get("railway") in ("rail", "subway", "light_rail", "monorail"):
            if (KEEP_TUNNEL or not t.get("tunnel")) and t.get("service") not in ("yard", "siding", "spur"):
                rail.append(simp(geom, 3))
        elif t.get("natural") == "coastline":
            coast.append(geom)
        elif t.get("natural") == "water" or t.get("waterway") == "riverbank":
            if e["type"] == "way":
                water.append(simp(geom, 3))
            else:
                outer = [[pt(g) for g in m["geometry"]] for m in e.get("members", []) if m.get("role") != "inner" and m.get("geometry")]
                water += [simp(r, 3) for r in stitch(outer) if len(r) > 3]
        elif t.get("leisure") == "park":
            if e["type"] == "way":
                parks.append(simp(geom, 3))
            else:
                outer = [[pt(g) for g in m["geometry"]] for m in e.get("members", []) if m.get("role") != "inner" and m.get("geometry")]
                parks += [simp(r, 3) for r in stitch(outer) if len(r) > 3]

for k, v in LABELS.items():   # "@lat,lon" entries are plain points
    if k.startswith("@"):
        la, lo = map(float, k[1:].split(","))
        marks[k] = {"ko": v[0], "pri": v[1], "at": pt({"lat": la, "lon": lo})}

# sea: coastline chains closed far to the north (Hakata Bay lies north of the city)
sea = []
for ch in stitch(coast):
    ch = simp(ch, 4)
    if ch[0] != ch[-1]:
        north = min(p[1] for p in ch) - 6000
        ch = ch + [(ch[-1][0], north), (ch[0][0], north)]
    sea.append(ch)

flat = lambda ls: [[c for p in l for c in p] for l in ls if len(l) > 1]
data = {"lat0": lat0, "roads": [flat(roads[i]) for i in range(5)], "rail": flat(rail), "water": flat(water), "sea": flat(sea),
        "parks": flat(parks), "marks": list(marks.values()), "exits": exits}
pathlib.Path(out_path).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), "utf-8")
print(out_path, pathlib.Path(out_path).stat().st_size, "bytes;", {k: len(v) for k, v in data.items() if isinstance(v, list)}, "missing labels:", [k for k in LABELS if k not in marks])
