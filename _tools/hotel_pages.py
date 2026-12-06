#!/usr/bin/env python3
"""Builds one page per Fukuoka hotel from _tools/hotels_fukuoka.json.

Run:  py -I _tools/hotel_pages.py   then   py -I _tools/build.py
A hotel gets a page when it has a "slug" in the JSON. A hotel with "page" instead
already has a hand-written article, and other pages link there.
The script also keeps pages.json in step (entries with kind "hotel" and the
"호텔별 정리" group of the fukuoka region).
Official source links and "주의" notes are read from the four area articles.
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "_tools" / "hotels_fukuoka.json").read_text("utf-8"))
CFG_PATH = ROOT / "_tools" / "pages.json"
CFG = json.loads(CFG_PATH.read_text("utf-8"))
URL, NAME = CFG["site"]["url"], CFG["site"]["name"]
AREAS, HOTELS = DATA["areas"], DATA["hotels"]
WRITTEN = "2026-11-30"
CHECKED = "2026-11-29"
GROUP = "호텔별 정리"
# Bloggers' photos used with written permission: slug -> credit, source post, photo groups.
_PHOTOS_PATH = ROOT / "_tools" / "hotel_photos.json"
PHOTOS = json.loads(_PHOTOS_PATH.read_text("utf-8")) if _PHOTOS_PATH.exists() else {}
esc = html.escape
DISCLOSURE = "세시간전 크리에이터 활동을 통해 수익이 발생하는 링크가 포함되어 있습니다. 해당 링크를 통해 상품을 구매할 경우 수수료가 지급됩니다."
UNKNOWN = "공식 페이지에서 확인하지 못함"

AIRPORT = {
    "hakataguchi": "국제선 터미널 6·7번 정류장에서 에어포트 버스를 타면 하카타역 치쿠시구치까지 빠르면 약 15분입니다(현금 400엔, IC·터치결제 380엔, 8:00~21:00). 이 호텔은 반대편인 하카타구치 쪽이라 역 안을 가로질러 나갑니다. 버스가 끊긴 시간에는 무료 연결버스로 국내선 터미널에 가서 지하철을 타면 하카타역까지 5분, 260엔입니다.",
    "chikushiguchi": "국제선 터미널 6·7번 정류장에서 에어포트 버스를 타면 하카타역 치쿠시구치까지 빠르면 약 15분입니다(현금 400엔, IC·터치결제 380엔, 8:00~21:00). 버스가 내리는 곳이 이 호텔과 같은 치쿠시구치 쪽입니다. 버스가 끊긴 시간에는 무료 연결버스로 국내선 터미널에 가서 지하철을 타면 하카타역까지 5분, 260엔입니다.",
    "tenjin": "국제선 터미널 8번 정류장에서 공항특급 에어포트 익스프레스를 타면 니시테츠 텐진 고속버스터미널까지 약 30~40분입니다(현금 500엔, IC 480엔, 8:56~18:44에 하루 17편). 버스 시간이 맞지 않으면 무료 연결버스로 국내선 터미널에 가서 지하철을 타면 텐진역까지 11분, 260엔입니다.",
    "nakasu": "국제선 터미널에서 무료 연결버스(약 10분)로 국내선 터미널에 가서 지하철 공항선을 타면 나카스카와바타역까지 260엔입니다. 나카스카와바타역은 텐진역 한 정거장 전입니다. 캐널시티 쪽 호텔이면 에어포트 버스로 하카타역(약 15분, 현금 400엔)에 가서 약 10~15분 걸어도 됩니다.",
}


def kdate(d):
    y, m, dd = d.split("-")
    return f"{y}년 {int(m)}월 {int(dd)}일"


def norm(s):
    return re.sub(r"[^0-9A-Za-z가-힣]", "", s)


def josa(word, pair):
    """Pick the particle for the last Hangul syllable: pair like "이가", "은는", "을를"."""
    w = re.sub(r"[^0-9A-Za-z가-힣]+$", "", word)
    last = w[-1] if w else ""
    if "가" <= last <= "힣":
        final = (ord(last) - 0xAC00) % 28 != 0
    else:
        final = last in "013678LMNlmn"
    return word + (pair[0] if final else pair[1])


def href(h):
    s = h.get("slug") or h.get("page")
    return f"/{s}/" if s else None


def link(h, label=None):
    u = href(h)
    t = esc(label or h["short"])
    return f'<a href="{u}">{t}</a>' if u else t


def names(hs, n=3):
    return ", ".join(link(x) for x in hs[:n])


def cta(h):
    return (f'<a class="cta" href="https://3ha.in/r/{h["link"]}" rel="sponsored nofollow noopener" target="_blank">'
            f'트립닷컴에서 {esc(h["short"])} 요금 확인하기</a>')


def bed_text(h):
    if h.get("bed_note"):
        return h["bed_note"]
    if h.get("bed"):
        return f'{h["bed"]}cm' + (f'~{h["bed_max"]}cm (객실 타입에 따라 다름)' if h.get("bed_max") else "")
    return h.get("bed_label") or "공식 페이지에 폭이 나와 있지 않음"


def bf_text(h):
    b = h.get("breakfast")
    note = f' ({h["bf_note"]})' if h.get("bf_note") else ""
    if b == 0:
        return "무료" + note
    if b is None:
        return h.get("bf_note") or UNKNOWN
    return f"{b:,}엔" + ("쯤" if h.get("bf_approx") else "") + note


def bf_short(h):
    b = h.get("breakfast")
    if b == 0:
        return "무료"
    if b is None:
        return "미공개"
    return f"{b:,}엔" + ("쯤" if h.get("bf_approx") else "")


def bath_text(h):
    if h.get("bath"):
        hours = h.get("bath_hours")
        return h["bath"] + (f", {hours}" if hours else ", 운영 시간은 " + UNKNOWN)
    if h.get("pool"):
        return "대욕장 없음. " + h["pool"]
    return "없음 (객실 욕실만)"


def time_text(h):
    cin, cout = h.get("cin"), h.get("cout")
    if not cin and not cout:
        return UNKNOWN
    t = f'{cin or "체크인 미확인"} / {cout or "체크아웃 미확인"}'
    if h.get("time_note"):
        t += f' ({h["time_note"]})'
    return t


# ---- facts taken from the area articles --------------------------------------
_area_cache = {}


def area_html(area):
    if area not in _area_cache:
        _area_cache[area] = (ROOT / AREAS[area]["slug"] / "index.html").read_text("utf-8")
    return _area_cache[area]


def area_section(h):
    """(anchor id, list of caution notes) of this hotel's section in its area article.
    The area articles list hotels in the same order as the JSON, one numbered h2 each."""
    text = area_html(h["area"])
    heads = list(re.finditer(r'<h2 id="(s\d+)">(.*?)</h2>', text, flags=re.S))
    numbered = [i for i, m in enumerate(heads) if re.match(r"\s*\d+\.", re.sub(r"<[^>]+>", "", m.group(2)))]
    k = [x for x in HOTELS if x["area"] == h["area"]].index(h)
    if k >= len(numbered):
        return None, []
    i = numbered[k]
    m = heads[i]
    title = norm(re.sub(r"<[^>]+>", "", m.group(2)))
    if norm(h["short"])[:4] not in title and norm(h["name"])[:6] not in title:
        return None, []
    end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
    notes = [re.sub(r"<[^>]+>", "", n).strip()
             for n in re.findall(r"<li><strong>주의:</strong>(.*?)</li>", text[m.end():end], flags=re.S)]
    return m.group(1), notes


def official_links(h):
    """The <li> for this hotel in the area article's source list, as inner HTML."""
    text = area_html(h["area"])
    i = text.rfind("확인한 자료</h2>")
    if i < 0:
        return None
    target = norm(h["name"] + h["short"])
    best, score = None, 0
    for li in re.findall(r"<li>(.*?)</li>", text[i:], flags=re.S):
        plain = re.sub(r"<[^>]+>", "", li)
        label = re.split(r":|공식 홈페이지|객실 안내", plain)[0]
        tokens = [t for t in label.split() if t != "호텔"]
        if tokens and all(norm(t) in target for t in tokens) and len(tokens) > score:
            best, score = li, len(tokens)
    if best is None:
        return None
    return best.split(":", 1)[1].strip() if ":" in re.sub(r"<[^>]+>", "", best).split("공식")[0] and not best.lstrip().startswith("<a") else best


# ---- page body ----------------------------------------------------------------
def rank_lines(h):
    out = []
    beds = [x for x in HOTELS if x.get("bed")]
    if h.get("bed"):
        r = 1 + sum(1 for x in beds if x["bed"] > h["bed"])
        same = sum(1 for x in beds if x["bed"] == h["bed"])
        out.append(f'<li><strong>더블 침대 폭:</strong> 가장 작은 더블 기준 {h["bed"]}cm로, 폭을 공개한 {len(beds)}곳 가운데 '
                   + ("가장 넓습니다. " if r == 1 and same == 1 else f'{"공동 " if same > 1 else ""}{r}번째로 넓습니다. ')
                   + '(<a href="/fukuoka-hotel-bed-width/">침대 폭 비교표</a>)</li>')
    else:
        out.append(f'<li><strong>더블 침대 폭:</strong> 공식 페이지에 cm 숫자가 없어 순위를 매기지 못했습니다. '
                   f'폭을 공개한 호텔은 29곳 가운데 {len(beds)}곳입니다. (<a href="/fukuoka-hotel-bed-width/">침대 폭 비교표</a>)</li>')
    priced = [x for x in HOTELS if x.get("breakfast") is not None]
    b = h.get("breakfast")
    if b is not None:
        r = 1 + sum(1 for x in priced if x["breakfast"] < b)
        out.append(f'<li><strong>조식 가격:</strong> {bf_short(h)}으로, 가격을 확인한 {len(priced)}곳 가운데 싼 순서로 {r}번째입니다. '
                   f'(<a href="/fukuoka-hotel-breakfast-checkout/">조식·체크아웃 비교표</a>)</li>'.replace("무료으로", "무료로"))
    baths = [x for x in HOTELS if x.get("bath")]
    onsen = [x for x in baths if x.get("bath_kind") == "onsen"]
    if h.get("bath"):
        kind = f"천연온천은 이 호텔을 포함해 {len(onsen)}곳입니다" if h.get("bath_kind") == "onsen" \
            else f"그중 천연온천은 {len(onsen)}곳이고 이 호텔은 일반 대욕장입니다"
        out.append(f'<li><strong>대욕장:</strong> 29곳 가운데 대욕장이 있는 {len(baths)}곳에 듭니다. {kind}. '
                   f'(<a href="/fukuoka-hotels-with-public-bath/">대욕장 호텔 비교</a>)</li>')
    else:
        out.append(f'<li><strong>대욕장:</strong> 없습니다. 29곳 가운데 대욕장이 있는 곳은 {len(baths)}곳입니다. '
                   f'(<a href="/fukuoka-hotels-with-public-bath/">대욕장 호텔 비교</a>)</li>')
    late = [x for x in HOTELS if x.get("cout") == "12:00"]
    if h.get("cout"):
        if h["cout"] == "12:00":
            out.append(f'<li><strong>체크아웃:</strong> 12:00입니다. 29곳 가운데 가장 늦은 {len(late)}곳에 듭니다.</li>')
        elif h["cout"] == "10:00":
            early = [x for x in HOTELS if x.get("cout") == "10:00"]
            out.append(f'<li><strong>체크아웃:</strong> 10:00입니다. 29곳 가운데 가장 이른 {len(early)}곳에 듭니다. 대부분은 11:00입니다.</li>')
        else:
            out.append(f'<li><strong>체크아웃:</strong> {h["cout"]}입니다. 가장 흔한 시간입니다. 12:00인 곳은 {len(late)}곳입니다.</li>')
    return "<ul>\n" + "\n".join(out) + "\n</ul>"


def fit_lines(h):
    peers = [x for x in HOTELS if x["area"] == h["area"] and x is not h]
    area = AREAS[h["area"]]["name"]
    good, care = [], []
    w = h["walk"]
    if "직결" in w or "30초" in w or "약 1분" in w or "안 (" in w:
        good.append(f"<strong>역에서 가까운 곳:</strong> {esc(w)}입니다. 짐이 많거나 비 오는 날 이동이 짧습니다.")
    if h.get("bed") and h["bed"] >= 160:
        good.append(f'<strong>2인이 한 침대:</strong> 가장 작은 더블도 {h["bed"]}cm입니다. 이 사이트는 2인이 한 침대를 쓸 때 160cm 이상을 권합니다.')
    elif h.get("bed_max") and h["bed_max"] >= 160:
        good.append(f'<strong>2인이 한 침대:</strong> 상위 객실을 고르면 {h["bed_max"]}cm 침대가 있습니다. 가장 작은 더블은 {h["bed"]}cm입니다.')
    if h.get("bath"):
        k = "천연온천" if h.get("bath_kind") == "onsen" else "대욕장"
        good.append(f"<strong>{k}:</strong> {esc(josa(h['bath'], '이가'))} 있습니다." + (f" 운영 시간은 {esc(h['bath_hours'])}입니다." if h.get("bath_hours") else ""))
    if h.get("pool"):
        good.append(f"<strong>수영장·스파:</strong> {esc(h['pool'])}.")
    b = h.get("breakfast")
    if b == 0:
        good.append("<strong>조식 무료:</strong> 뷔페 조식이 숙박 요금에 들어 있습니다.")
    elif b is not None and b <= 2000:
        good.append(f"<strong>조식이 싼 곳:</strong> {bf_short(h)}입니다. 29곳의 조식은 무료부터 4,000엔까지입니다.")
    if h.get("cout") == "12:00":
        good.append("<strong>늦은 체크아웃:</strong> 12:00까지 방을 쓸 수 있습니다.")
    if h.get("cin") == "14:00":
        good.append("<strong>이른 체크인:</strong> 14:00부터 들어갈 수 있습니다. 대부분은 15:00입니다.")

    wide = sorted([x for x in peers if (x.get("bed") or 0) >= 160], key=lambda x: -x["bed"])
    if h.get("bed") and h["bed"] < 160 and not (h.get("bed_max") and h["bed_max"] >= 160):
        alt = f" {area}에서 더블이 160cm 이상인 곳은 {names(wide)}입니다." if wide else ""
        care.append(f'<strong>2인이 한 침대를 쓴다면:</strong> 더블 {h["bed"]}cm는 좁을 수 있습니다. 트윈({esc(h["twin"])})을 보거나 다른 호텔과 비교하세요.{alt}')
    if not h.get("bed") and not h.get("bed_label"):
        care.append("<strong>침대 폭:</strong> 공식 페이지에 cm 숫자가 없습니다. 2인이 한 침대를 쓴다면 예약 전에 객실 타입의 침대 종류를 확인하세요.")
    bath_peers = [x for x in peers if x.get("bath")]
    if not h.get("bath"):
        alt = f" {area}에서 대욕장이 있는 곳은 {names(bath_peers)}입니다." if bath_peers else f" {area}의 비교 대상 호텔에는 대욕장이 있는 곳이 없습니다."
        care.append("<strong>대욕장을 원한다면:</strong> 이 호텔에는 없습니다." + alt)
    if h.get("bath_note"):
        care.append(f"<strong>대욕장 이용:</strong> {esc(h['bath_note'])}.")
    if h.get("bath") and not h.get("bath_hours"):
        care.append("<strong>대욕장 시간:</strong> 공식 페이지에서 운영 시간을 확인하지 못했습니다.")
    if h.get("cout") == "10:00":
        care.append("<strong>체크아웃이 10:00:</strong> 마지막 날 아침이 바쁩니다. 대부분의 호텔은 11:00입니다.")
    if b is not None and b >= 3300:
        cheap = sorted([x for x in peers if x.get("breakfast") is not None and x["breakfast"] <= 2500], key=lambda x: x["breakfast"])
        alt = f" {area}에서 조식이 2,500엔 이하인 곳은 {names(cheap)}입니다." if cheap else ""
        care.append(f"<strong>조식 값:</strong> {bf_short(h)}으로 비싼 편입니다. 밖에서 먹을 계획이면 조식 없는 요금을 고르세요.{alt}")
    if b is None:
        care.append("<strong>조식 값:</strong> 공개된 가격을 확인하지 못했습니다. 조식 포함 요금과 미포함 요금의 차이를 예약 화면에서 비교하세요.")
    if h.get("bf_approx"):
        care.append("<strong>조식 값:</strong> 공식 페이지가 아니라 예약 사이트에서 본 금액이라 실제와 다를 수 있습니다.")
    if h.get("bf_note") and "부터" in h["bf_note"] and "년" in h["bf_note"]:
        care.append(f"<strong>조식 인상 예정:</strong> {esc(h['bf_note'])}.")
    if not h.get("cin") or not h.get("cout"):
        care.append("<strong>체크인·체크아웃 시간:</strong> 공식 페이지에서 확인하지 못한 항목이 있습니다. 예약 화면에서 확인하세요.")
    return good, care


def peer_table(h):
    rows = []
    for x in HOTELS:
        if x["area"] != h["area"]:
            continue
        nm = f"<strong>{esc(x['short'])}</strong> (이 글)" if x is h else link(x)
        bed = (f'{x["bed"]}~{x["bed_max"]}cm' if x.get("bed_max") else f'{x["bed"]}cm') if x.get("bed") else (x.get("bed_label") or "미공개")
        bath = "천연온천" if x.get("bath_kind") == "onsen" else ("대욕장" if x.get("bath") else "없음")
        rows.append(f"<tr><td>{nm}</td><td>{esc(x['walk'])}</td><td>{esc(x['dbl'])}</td><td>{esc(bed)}</td>"
                    f"<td>{bath}</td><td>{bf_short(x)}</td><td>{x.get('cout') or '미확인'}</td></tr>")
    head = "".join(f"<th>{c}</th>" for c in ["호텔", "역에서", "더블 객실", "더블 침대 폭", "대욕장", "조식(성인)", "체크아웃"])
    return f'<div class="table-wrap"><table>\n<thead><tr>{head}</tr></thead>\n<tbody>\n' + "\n".join(rows) + "\n</tbody>\n</table></div>"


import importlib.util
_spec = importlib.util.spec_from_file_location("maps", pathlib.Path(__file__).with_name("maps.py"))
maps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(maps)


def photo_section(h):
    """Numbered sections with labelled photo strips, for hotels that have permitted photos."""
    p = PHOTOS.get(h["slug"])
    if not p:
        return []
    from PIL import Image
    credit = (f'<figcaption>사진: {esc(p["credit"])} 님 블로그(<a href="{esc(p["source"])}" rel="noopener">원문 보기</a>), 허락 받아 사용</figcaption>')
    out = []
    for i, s in enumerate(p["sections"], 1):
        out.append(f'<h2><span class="no">{i:02d}.</span> {esc(s["h"])} <small>{esc(s["sub"])}</small></h2>')
        for blk in s["blocks"]:
            if "p" in blk:
                out.append(f'<p>{esc(blk["p"])}</p>')
                continue
            fig = ['<figure class="shots">']
            for row in blk["shots"]:
                cells = []
                for n, tag, alt in row:
                    w, ht = Image.open(ROOT / "images" / f'{p["prefix"]}{n}.jpg').size
                    cells.append(f'<div class="shot" style="--r:{w / ht:.3f}"><img src="../images/{p["prefix"]}{n}.jpg" width="{w}" height="{ht}" '
                                 f'alt="{esc(p["alt"])} {esc(alt)}" loading="lazy" decoding="async"><span class="ptag">{esc(tag)}</span></div>')
                fig.append(f'<div class="{"strip one" if len(row) == 1 else "strip"}">\n' + "\n".join(cells) + "\n</div>")
            out.append("\n".join(fig) + "\n" + credit + "\n</figure>")
    return out


def photo_intro(h):
    """Hero collage, key points and the photo note that open a page with permitted photos."""
    p = PHOTOS.get(h["slug"])
    if not p:
        return "", "", ""
    c = p["collage"]
    hero = (f'<figure>\n<img src="../images/{c["file"]}" width="1206" height="906" alt="{esc(p["alt"])} {esc(c["alt"])}" fetchpriority="high" decoding="async">\n'
            f'<figcaption>{esc(c["cap"])} 사진: {esc(p["credit"])} 님 블로그(<a href="{esc(p["source"])}" rel="noopener">원문 보기</a>), 허락 받아 사용</figcaption>\n</figure>\n\n')
    points = '<ul class="points">\n' + "\n".join(f"<li>{esc(x)}</li>" for x in p["points"]) + "\n</ul>\n\n"
    note = f' 사진은 실제로 묵은 {esc(p["credit"])} 님이 찍은 것을 허락받아 실었고, 사진마다 오른쪽 위에 무엇을 찍은 것인지 적었습니다.'
    return hero, points, note


def build_page(h):
    slug, name, short = h["slug"], h["name"], h["short"]
    area = AREAS[h["area"]]
    anchor, notes = area_section(h)
    links = official_links(h)
    detail = f'/{area["slug"]}/' + (f"#{anchor}" if anchor else "")
    good, care = fit_lines(h)

    has_bath = bool(h.get("bath"))
    bits = [f'{h["walk"]}', f'더블 {h["dbl"]}']
    if h.get("bed"):
        bits.append(f'침대 폭 {h["bed"]}cm' + (f'~{h["bed_max"]}cm' if h.get("bed_max") else ""))
    bits.append(h["bath"] if has_bath else "대욕장 없음")
    bits.append("조식 " + bf_short(h))
    if h.get("cin") and h.get("cout"):
        bits.append(f'체크인 {h["cin"]}·체크아웃 {h["cout"]}')
    lead = ", ".join(bits)

    aka = h.get("aka") or []  # other Korean spellings people search for
    title = f"{name}" + (f" ({aka[0]})" if aka else "") + ": 객실 크기·침대 폭·대욕장·조식 가격 정리 (2026)"
    h1 = f"{name}" + (f" ({aka[0]})" if aka else "") + ": 객실 크기·침대 폭·대욕장·조식"
    desc = (f"{name}" + (f"({', '.join(aka)})" if aka else "") + "의 위치, 객실 크기, 더블 침대 폭, 대욕장, 조식 가격, 체크인·체크아웃 시간을 공식 자료 기준으로 정리했습니다. "
            f"{lead}. 후쿠오카 호텔 29곳 가운데 어디쯤인지, {area['name']}의 다른 호텔과 무엇이 다른지도 비교합니다.")
    summary = (f"<strong>{esc(name)}: {esc(lead)}.</strong> "
               f"{esc(area['name'])} 지역 호텔이고, 아래에 후쿠오카 시내 호텔 29곳과 비교한 순위와 같은 지역의 다른 호텔을 함께 적었습니다.")

    if aka:
        facts_head = f"<h2>{esc(short)} 한눈에 보기</h2>\n<p class=\"meta\">다른 표기: {esc(' · '.join(aka))}</p>"
    else:
        facts_head = "<h2>한눈에 보기</h2>"
    facts = [("지역", f'<a href="/{area["slug"]}/">{esc(area["name"])}</a>'),
             ("역에서", esc(h["walk"])),
             ("더블 객실", esc(h["dbl"])),
             ("더블 침대 폭", esc(bed_text(h))),
             ("트윈 객실", esc(h["twin"])),
             ("대욕장", esc(bath_text(h))),
             ("조식 (성인 1인)", esc(bf_text(h))),
             ("체크인 / 체크아웃", esc(time_text(h)))]
    fact_table = ('<div class="table-wrap"><table>\n<thead><tr><th>항목</th><th>내용</th></tr></thead>\n<tbody>\n'
                  + "\n".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in facts) + "\n</tbody>\n</table></div>")

    hero, points, photo_note = photo_intro(h)
    og_image = f'{URL}/images/{PHOTOS[slug]["collage"]["file"]}' if slug in PHOTOS else f"{URL}/images/hakata-exit-square.jpg"
    map_fig = maps.hotel_figures(slug, short)
    sections = photo_section(h)
    if sections:
        sections.insert(1, map_fig)
    body = [
        *sections,
        facts_head, fact_table, *([] if sections else [map_fig]),
        f'<p class="meta">객실 크기와 침대 폭은 가장 작은 더블 기준입니다. 객실 타입별 설명은 <a href="{detail}">{esc(area["name"])} 호텔 비교의 이 호텔 항목</a>에 있습니다.</p>',
        cta(h),
        "<h2>후쿠오카 호텔 29곳 가운데 어디쯤인가</h2>",
        "<p>하카타역, 텐진, 나카스·캐널시티의 호텔 29곳을 같은 기준으로 놓고 본 위치입니다.</p>",
        rank_lines(h),
    ]
    if good:
        body += ["<h2>이런 분께 맞습니다</h2>", "<ul>\n" + "\n".join(f"<li>{g}</li>" for g in good) + "\n</ul>"]
    care_all = care + [f"<strong>주의:</strong> {esc(n)}" for n in notes]
    if care_all:
        body += ["<h2>예약 전에 확인할 점</h2>", "<ul>\n" + "\n".join(f"<li>{c}</li>" for c in care_all) + "\n</ul>"]
    body += [
        f"<h2>{esc(area['name'])}의 다른 호텔과 비교</h2>", peer_table(h),
        f'<p class="meta">조건을 눌러 29곳을 걸러 보려면 <a href="/fukuoka-hotel-finder/">후쿠오카 호텔 찾기</a>를 쓰세요.</p>',
        "<h2>후쿠오카 공항에서 가는 법</h2>",
        f"<p>{AIRPORT[h['area']]}</p>",
        '<p>정류장 위치와 시간표는 <a href="/fukuoka-airport-to-hakata-tenjin/">후쿠오카 공항 국제선에서 하카타역·텐진 가는 법</a>에 정리했습니다.</p>',
        "<h2>숙박세</h2>",
        '<p>후쿠오카시 호텔은 1인 1박 숙박요금이 2만 엔 미만이면 200엔, 2만 엔 이상이면 500엔의 숙박세가 붙습니다. 예약 사이트 결제 금액에 들어 있지 않으면 호텔에서 따로 냅니다. 자세한 내용은 <a href="/japan-accommodation-tax/">일본 숙박세 정리</a>를 보세요.</p>',
        cta(h),
    ]

    if h.get("cin") and h.get("cout"):
        a_time = f'체크인은 {h["cin"]}, 체크아웃은 {h["cout"]}입니다.' + (f' ({h["time_note"]})' if h.get("time_note") else "")
    else:
        a_time = "공식 페이지에서 확인하지 못한 항목이 있습니다. " + f'체크인 {h.get("cin") or "미확인"}, 체크아웃 {h.get("cout") or "미확인"}입니다. 예약 화면에서 확인하세요.'
    if has_bath:
        a_bath = f'있습니다. 시설은 {h["bath"]}, ' + (f'운영 시간은 {h["bath_hours"]}입니다.' if h.get("bath_hours") else "운영 시간은 공식 페이지에서 확인하지 못했습니다.")
        if h.get("bath_note"):
            a_bath += f' {h["bath_note"]}.'
    else:
        a_bath = "대욕장은 없습니다." + (f' 대신 {josa(h["pool"], "이가")} 있습니다.' if h.get("pool") else " 객실 욕실을 씁니다.")
    b = h.get("breakfast")
    a_bf = ("뷔페 조식이 숙박 요금에 포함되어 있습니다." if b == 0 else
            "공개된 조식 가격을 확인하지 못했습니다. 조식 포함 요금과 미포함 요금의 차이를 예약 화면에서 확인하세요." if b is None else
            f"성인 1인 {bf_short(h)}입니다" + (f' ({h["bf_note"]}).' if h.get("bf_note") else "."))
    a_bed = (f"{bed_text(h)}입니다. 트윈은 {h['twin']}입니다." if h.get("bed") else
             f"공식 페이지에 cm 숫자가 나와 있지 않습니다. 더블 객실은 {h['dbl']}, 트윈은 {h['twin']}입니다.")
    faq = [(f"{short}의 체크인·체크아웃 시간은?", a_time),
           (f"{short}에 대욕장이 있나요?", a_bath),
           (f"{short}의 조식 가격은?", a_bf),
           (f"{short}의 더블 침대 폭은?", a_bed),
           (f"{short}의 위치는?", f'{h["walk"]}입니다. {area["name"]} 지역에 있습니다.')]

    hotel_ld = {"@type": "Hotel", "name": name, "address": {"@type": "PostalAddress", "addressLocality": "후쿠오카시", "addressCountry": "JP"}}
    if h.get("cin"):
        hotel_ld["checkinTime"] = h["cin"]
    if h.get("cout"):
        hotel_ld["checkoutTime"] = h["cout"]
    graph = [
        {"@type": "Article", "headline": title, "datePublished": WRITTEN, "dateModified": WRITTEN,
         "inLanguage": "ko", "mainEntityOfPage": f"{URL}/{slug}/", "about": hotel_ld,
         "author": {"@type": "Organization", "name": NAME}},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
    ]
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    faq_html = "<h2>자주 묻는 질문</h2>\n" + "\n".join(f"<h3>{esc(q)}</h3>\n<p>{esc(a)}</p>" for q, a in faq)
    src = [f'<li>{esc(short)} 자료: {links}</li>' if links else "",
           f'<li><a href="{detail}">{esc(area["name"])} 호텔 비교</a>: 이 글의 숫자를 확인해 적어 둔 글입니다.</li>']
    sources = ("<h2>확인한 자료</h2>\n<ul>\n" + "\n".join(s for s in src if s) + "\n</ul>\n"
               '<p class="meta">요금·운영 시간은 바뀔 수 있습니다. 예약 전에 호텔 공식 페이지에서 최신 정보를 확인하세요.</p>')

    page = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{URL}/{slug}/">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{esc(NAME)}">
<meta property="og:title" content="{esc(name)} 정리 (2026)">
<meta property="og:description" content="{esc(lead)}">
<meta property="og:url" content="{URL}/{slug}/">
<meta property="og:locale" content="ko_KR">
<meta property="og:image" content="{og_image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/style.css">
<script type="application/ld+json">
{ld}
</script>
</head>
<body>
<header class="site"><a href="/">{esc(NAME)}</a></header>
<main>
<article>
<p class="disclosure">{DISCLOSURE}</p>

<h1>{esc(h1)}</h1>
<p class="meta">{kdate(WRITTEN)} 작성 · 정보 확인일 {kdate(CHECKED)}</p>

{hero}<p class="summary">{summary}</p>

{points}<p>직접 숙박한 후기가 아니라 호텔 공식 홈페이지를 확인해 정리한 글입니다. 공식 정보를 확인하지 못한 항목은 그렇게 적었습니다.{photo_note}</p>

{chr(10).join(body)}

{faq_html}

{sources}
</article>
</main>
<footer class="site">{esc(NAME)}</footer>
<script data-goatcounter="https://hakata-note.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
</body>
</html>
"""
    out = ROOT / slug
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(page, "utf-8", newline="\n")
    return anchor, bool(links), len(notes)


def link_area_articles(done):
    """Put a link to each hotel's own page right under its heading in the area article."""
    for area, conf in AREAS.items():
        path = ROOT / conf["slug"] / "index.html"
        text = re.sub(r'\n?<p class="meta hotel-page-link">.*?</p>', "", path.read_text("utf-8"))
        _area_cache[area] = text
        for h in done:
            if h["area"] != area:
                continue
            anchor, _ = area_section(h)
            if not anchor:
                print("no section for", h["slug"])
                continue
            m = re.search(rf'<h2 id="{anchor}">.*?</h2>', text, flags=re.S)
            line = (f'\n<p class="meta hotel-page-link"><a href="/{h["slug"]}/">{esc(h["short"])}만 따로 보기</a>: '
                    f'후쿠오카 호텔 29곳 가운데 순위와 대안 호텔</p>')
            text = text[:m.end()] + line + text[m.end():]
            _area_cache[area] = text
        path.write_text(text, "utf-8", newline="\n")


def register(done):
    pages = CFG["pages"]
    for h in done:
        blurb = ", ".join(x for x in [h["walk"], "더블 " + h["dbl"],
                                      "대욕장" if h.get("bath") else "", "조식 " + bf_short(h)] if x)
        pages[h["slug"]] = {"card": h["name"], "blurb": blurb[:70], "kind": "hotel",
                            "ogcard": True, "badge": h["short"]}
    region = next(r for r in CFG["regions"] if r["id"] == "fukuoka")
    group = next((g for g in region["groups"] if g["name"] == GROUP), None)
    if group is None:
        group = {"name": GROUP, "list": True, "pages": []}
        region["groups"].append(group)
    group["pages"] = [h["slug"] for h in done]
    CFG_PATH.write_text(json.dumps(CFG, ensure_ascii=False, indent=2) + "\n", "utf-8", newline="\n")


if __name__ == "__main__":
    done = [h for h in HOTELS if h.get("slug")]
    for h in done:
        anchor, links, notes = build_page(h)
        print(h["slug"], "| section", anchor or "NOT FOUND", "| official links", "yes" if links else "NO", "| notes", notes)
    register(done)
    link_area_articles(done)
    print(len(done), "hotel pages written")
