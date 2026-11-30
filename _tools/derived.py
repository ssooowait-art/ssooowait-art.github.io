#!/usr/bin/env python3
"""Builds the "compare by one criterion" pages from _tools/hotels_fukuoka.json.

Run:  py -I _tools/derived.py   then   py -I _tools/build.py
Every number here comes from the four Fukuoka hotel articles, so update the
JSON when those articles change.
"""
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "_tools" / "hotels_fukuoka.json").read_text("utf-8"))
SITE = json.loads((ROOT / "_tools" / "pages.json").read_text("utf-8"))["site"]
URL, NAME = SITE["url"], SITE["name"]
AREAS, HOTELS = DATA["areas"], DATA["hotels"]
WRITTEN = "2026-11-30"
CHECKED = "2026-11-29"
esc = html.escape
DISCLOSURE = "세시간전 크리에이터 활동을 통해 수익이 발생하는 링크가 포함되어 있습니다. 해당 링크를 통해 상품을 구매할 경우 수수료가 지급됩니다."


def kdate(d):
    y, m, dd = d.split("-")
    return f"{y}년 {int(m)}월 {int(dd)}일"


def aff(h, label=None):
    return (f'<a href="https://3ha.in/r/{h["link"]}" rel="sponsored nofollow noopener" target="_blank">'
            f'{esc(label or "요금 확인")}</a>')


def nm(h):
    """Hotel name linked to its own page (hotel_pages.py) or its hand-written article."""
    page = h.get("slug") or h.get("page")
    return f'<a href="/{page}/">{esc(h["short"])}</a>' if page else esc(h["short"])


def cta(h, extra=""):
    return (f'<a class="cta" href="https://3ha.in/r/{h["link"]}" rel="sponsored nofollow noopener" target="_blank">'
            f'트립닷컴에서 {esc(h["short"])} 요금 확인하기{esc(extra)}</a>')


def area_link(h):
    a = AREAS[h["area"]]
    return f'<a href="/{a["slug"]}/">{esc(a["name"])}</a>'


def table(head, rows):
    th = "".join(f"<th>{c}</th>" for c in head)
    body = "\n".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="table-wrap"><table>\n<thead><tr>{th}</tr></thead>\n<tbody>\n{body}\n</tbody>\n</table></div>'


def sources():
    items = "".join(f'<li><a href="/{a["slug"]}/">{esc(a["name"])} 호텔 비교</a>: 호텔별 공식 페이지 링크가 글 끝에 있습니다.</li>'
                    for a in AREAS.values())
    return ('<h2>확인한 자료</h2>\n<p>이 글의 숫자는 아래 네 글에서 호텔 공식 홈페이지를 확인해 적은 내용을 한 표로 모은 것입니다. '
            '공식 정보가 없어 예약 사이트를 쓴 항목은 표에 따로 적었습니다.</p>\n<ul>' + items + '</ul>\n'
            '<p class="meta">요금·운영 시간은 바뀔 수 있습니다. 예약 전에 호텔 공식 페이지에서 최신 정보를 확인하세요.</p>')


def write(slug, title, h1, desc, og_title, og_desc, image, summary, body, faq, item_names):
    graph = [
        {"@type": "Article", "headline": title, "datePublished": WRITTEN, "dateModified": WRITTEN,
         "image": [f"{URL}/images/{image}"], "inLanguage": "ko", "mainEntityOfPage": f"{URL}/{slug}/",
         "author": {"@type": "Organization", "name": NAME}},
        {"@type": "ItemList", "name": h1, "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n} for i, n in enumerate(item_names)]},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
    ]
    faq_html = "<h2>자주 묻는 질문</h2>\n" + "\n".join(f"<h3>{esc(q)}</h3>\n<p>{esc(a)}</p>" for q, a in faq)
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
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
<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(og_desc)}">
<meta property="og:url" content="{URL}/{slug}/">
<meta property="og:locale" content="ko_KR">
<meta property="og:image" content="{URL}/images/{image}">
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

<p class="summary">{summary}</p>

<p>직접 숙박한 후기가 아니라, 각 호텔 공식 홈페이지를 확인해 정리한 지역별 비교 글 네 편의 숫자를 기준 하나로 다시 모은 글입니다. 호텔별 자세한 설명은 표의 지역 링크에서 볼 수 있습니다.</p>

{body}

{faq_html}

{sources()}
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


# ---- 1. public baths ---------------------------------------------------------
def page_baths():
    baths = [h for h in HOTELS if h.get("bath")]
    onsen = [h for h in baths if h["bath_kind"] == "onsen"]
    pools = [h for h in HOTELS if h.get("pool")]
    order = {"hakataguchi": 0, "chikushiguchi": 1, "tenjin": 2, "nakasu": 3}
    baths.sort(key=lambda h: order[h["area"]])
    rows = [[f'{nm(h)}<br>{aff(h)}', area_link(h),
             "천연온천" if h["bath_kind"] == "onsen" else "대욕장",
             esc(h["bath"]), esc(h.get("bath_hours") or "공식 안내에서 확인 못 함"), esc(h["walk"])] for h in baths]
    body = ["<h2>한눈에 비교</h2>",
            table(["호텔", "지역", "종류", "시설", "운영 시간", "역에서"], rows),
            '<p class="meta">운영 시간은 각 호텔 공식 안내 기준입니다. 청소·점검으로 쉬는 날이 있을 수 있습니다.</p>',
            "<h2>목적별로 고르기</h2>", "<ul>",
            "<li><strong>천연온천:</strong> " + ", ".join(esc(h["short"]) for h in onsen) + ". 호텔 이름이나 공식 안내에 천연온천이라고 적은 곳입니다.</li>",
            "<li><strong>노천탕:</strong> 크룸 하카타(노천탕), 아파 호텔 치쿠시구치(노천탕), 칸데오 후쿠오카 텐진(옥상 노천탕), 크룸 하카타 기온(반노천탕), 미야코 호텔 하카타(옥상 온천 수영장).</li>",
            "<li><strong>사우나:</strong> 크룸 하카타, 블러섬 하카타 프리미어, 미야코 호텔 하카타, 원 후쿠오카 호텔(냉탕·외기욕 테라스), 칸데오, 도미인 프리미엄(냉탕).</li>",
            "<li><strong>가성비:</strong> 루트인(조식 무료), 칸데오(조식 1,650엔), 아파 호텔(조식 1,850엔부터).</li>",
            "<li><strong>늦은 밤·이른 아침:</strong> 도미인 프리미엄은 15:00부터 다음 날 10:00까지 열고(사우나만 1:00~5:00 쉼), 칸데오의 탕은 15:00~11:00입니다.</li>",
            "<li><strong>넓은 객실도 함께:</strong> 미야코 호텔 하카타(전 객실 30㎡ 이상), 원 후쿠오카 호텔(35㎡부터), 블러섬 하카타 프리미어(더블 21~24㎡).</li>",
            "</ul>"]
    n = 0
    for key, a in AREAS.items():
        hs = [h for h in baths if h["area"] == key]
        if not hs:
            continue
        body.append(f'<h2>{esc(a["name"])}의 대욕장 호텔</h2>')
        for h in hs:
            n += 1
            body.append(f'<h3>{n}. {esc(h["name"])}</h3>')
            li = [f'<li><strong>시설:</strong> {esc(h["bath"])}.</li>']
            if h.get("bath_hours"):
                li.append(f'<li><strong>운영 시간:</strong> {esc(h["bath_hours"])}.</li>')
            li.append(f'<li><strong>위치:</strong> {esc(h["walk"])}.</li>')
            bf = "무료" if h["breakfast"] == 0 else ("공개 가격 없음" if h["breakfast"] is None else
                                                   ("약 " if h.get("bf_approx") else "") + f'{h["breakfast"]:,}엔')
            li.append(f'<li><strong>객실·조식:</strong> 가장 작은 2인 객실 {esc(h["dbl"])}'
                      + (f' ({h["bed"]}cm)' if h.get("bed") else "") + f', 조식 {bf}.</li>')
            if h.get("bath_note"):
                li.append(f'<li><strong>알아둘 점:</strong> {esc(h["bath_note"])}.</li>')
            body.append("<ul>" + "".join(li) + "</ul>")
            body.append(cta(h))
        body.append(f'<p>이 지역의 다른 호텔과 함께 보려면 <a href="/{a["slug"]}/">{esc(a["name"])} 호텔 비교</a>를 보세요.</p>')
    body.append("<h2>대욕장은 없지만 수영장·스파가 있는 호텔</h2>")
    body.append("<ul>" + "".join(f'<li><strong>{esc(h["short"])}</strong> ({area_link(h)}): {esc(h["pool"])}. {aff(h)}</li>' for h in pools) + "</ul>")
    body.append("<h2>대욕장을 쓸 때 확인할 것</h2>")
    body.append("""<ul>
<li><strong>문신:</strong> 블러섬 하카타 프리미어는 문신이 있으면 대욕장을 쓸 수 없다고 안내합니다. 다른 호텔도 규정이 다르니 예약 전에 공식 안내를 확인하세요.</li>
<li><strong>아이와 함께:</strong> 블러섬 하카타 프리미어는 기저귀를 떼지 않은 아이는 이용할 수 없고, 미야코 호텔 하카타의 야외 시설은 19시부터 성인만 이용합니다.</li>
<li><strong>건물 확인:</strong> 아파 호텔 하카타에키 치쿠시구치는 대욕장이 CENTRAL 동에만 있습니다.</li>
<li><strong>새벽 휴장:</strong> 많은 곳이 새벽 1~2시에 닫고 5~6시에 다시 엽니다. 밤늦게 도착하는 날은 운영 시간을 먼저 보세요.</li>
</ul>""")
    faq = [
        ("후쿠오카 시내에 천연온천이 있는 호텔은 어디인가요?",
         "하카타역 하카타구치의 루트인 하카타에키마에와 크룸 하카타, 치쿠시구치의 미야코 호텔 하카타(옥상), 캐널시티 앞 도미인 프리미엄 하카타 캐널시티마에가 천연온천 대욕장을 운영합니다."),
        ("텐진에 대욕장이 있는 호텔은?",
         "텐진역과 바로 이어지는 원 후쿠오카 호텔에 대욕장·사우나·냉탕이 있고, 텐진역에서 약 9분 거리인 칸데오 호텔스 후쿠오카 텐진에 옥상 노천탕과 사우나가 있습니다."),
        ("대욕장이 있으면서 조식이 저렴한 호텔은?",
         "루트인 하카타에키마에는 조식이 무료이고, 칸데오 후쿠오카 텐진은 1,650엔, 아파 호텔 하카타에키 치쿠시구치는 사전 예약 1,850엔입니다."),
        ("나카스 야타이 근처에서 대욕장이 있는 호텔은?",
         "미쓰이 가든 호텔 후쿠오카 나카스(13층 대욕장), 도미인 프리미엄 하카타 캐널시티마에(천연온천·사우나), 크룸 하카타 기온(반노천탕)이 있습니다."),
    ]
    write("fukuoka-hotels-with-public-bath",
          f"후쿠오카 대욕장·온천 있는 호텔 {len(baths)}곳: 하카타역·텐진·나카스 비교 (2026)",
          f"후쿠오카 대욕장·온천 있는 호텔 {len(baths)}곳: 하카타역·텐진·나카스 비교",
          f"후쿠오카 시내에서 대욕장이나 천연온천이 있는 호텔 {len(baths)}곳을 지역, 노천탕·사우나 유무, 운영 시간, 역까지 거리, 조식 가격으로 비교했습니다. 천연온천은 루트인·크룸 하카타·미야코·도미인 프리미엄 네 곳입니다.",
          f"후쿠오카 대욕장·온천 있는 호텔 {len(baths)}곳 비교 (2026)",
          "천연온천 4곳과 노천탕·사우나 있는 호텔을 운영 시간·역 거리로 비교",
          "chikushi-exit-square-east.jpg",
          f"<strong>후쿠오카 시내 호텔 29곳 중 대욕장이 있는 곳은 {len(baths)}곳이고, 그중 천연온천은 루트인 하카타에키마에, 크룸 하카타, 미야코 호텔 하카타, 도미인 프리미엄 캐널시티마에 네 곳입니다.</strong> 가성비는 루트인(조식 무료), 넓은 방과 옥상 온천은 미야코, 텐진역 직결은 원 후쿠오카 호텔, 야타이 근처는 미쓰이 가든 나카스를 먼저 보세요.",
          "\n".join(body), faq, [h["name"] for h in baths])


# ---- 2. bed width --------------------------------------------------------------
def page_beds():
    known = sorted([h for h in HOTELS if h.get("bed")], key=lambda h: (-h["bed"], -(h.get("bed_max") or h["bed"])))
    unknown = [h for h in HOTELS if not h.get("bed")]

    def width(h):
        if h.get("bed_max"):
            return f'{h["bed"]}~{h["bed_max"]}cm'
        return f'{h["bed"]}cm'
    rows = [[f'{nm(h)}<br>{aff(h)}', f"<strong>{width(h)}</strong>", esc(h["dbl"]),
             esc(h.get("bed_note") or ("객실 타입에 따라 다름" if h.get("bed_max") else "가장 작은 더블 기준")), area_link(h)] for h in known]
    urows = [[f'{nm(h)}<br>{aff(h)}', esc(h.get("bed_label") or "미공개"), esc(h["dbl"]), area_link(h)] for h in unknown]
    wide = [h for h in known if h["bed"] >= 160]
    opt = [h for h in known if h["bed"] < 160 and (h.get("bed_max") or 0) >= 160]
    narrow = [h for h in known if (h.get("bed_max") or h["bed"]) < 160]
    trows = [[esc(h["short"]), esc(h["twin"]), area_link(h)] for h in HOTELS if "cm" in h["twin"]]
    body = [
        "<h2>왜 침대 폭을 봐야 하나</h2>",
        "<p>일본 호텔은 같은 '더블룸'이라도 침대 폭이 140cm인 곳과 180cm인 곳이 섞여 있습니다. 이름도 기준이 제각각이라, 루트인은 140cm 침대를 '세미더블'이라고 부르고, 미야코 호텔 하카타의 킹은 200cm, 포르자 치쿠시구치 1의 킹은 180cm입니다. 그래서 객실 이름보다 cm 숫자를 직접 확인하는 편이 안전합니다.</p>",
        "<p>이 사이트는 <strong>2인이 한 침대를 쓴다면 160cm 이상</strong>을 기준으로 봅니다. 140cm는 혼자 쓰기에는 넉넉하지만 성인 둘이 쓰기에는 좁게 느껴질 수 있습니다.</p>",
        "<h2>더블 침대 폭 비교 (넓은 순)</h2>",
        table(["호텔", "더블 침대 폭", "객실 크기", "기준", "지역"], rows),
        '<p class="meta">각 호텔 공식 객실 안내 기준입니다. 범위로 적은 곳은 객실 타입에 따라 폭이 다릅니다.</p>',
        "<h2>2인이 한 침대를 쓴다면</h2>", "<ul>",
        "<li><strong>가장 작은 더블도 160cm 이상:</strong> " + ", ".join(f'{esc(h["short"])}({width(h)})' for h in wide) + ".</li>",
        "<li><strong>상위 객실을 고르면 160cm 이상:</strong> " + ", ".join(f'{esc(h["short"])}({esc(h.get("bed_note") or width(h))})' for h in opt) + ".</li>",
        "<li><strong>가장 작은 더블이 140cm:</strong> " + ", ".join(esc(h["short"]) for h in narrow) + ". 2인이면 트윈이나 상위 객실을 보세요.</li>",
        "</ul>",
    ]
    for h in [x for x in wide if x["bed"] >= 180] + [x for x in wide if x["bed"] == 160][:1]:
        body.append(cta(h, f' (더블 {width(h)})'))
    body += [
        "<h2>침대 폭을 공개하지 않은 호텔</h2>",
        "<p>아래 호텔은 공식 홈페이지에서 일반 더블의 침대 폭을 확인하지 못했습니다. 2인이 한 침대를 쓴다면 예약 사이트의 객실 정보에서 침대 크기를 확인하거나 트윈을 고르세요.</p>",
        table(["호텔", "침대", "객실 크기", "지역"], urows),
        "<h2>트윈 침대 폭</h2>",
        "<p>트윈은 침대 한 개의 폭입니다. 100cm는 싱글, 120cm 이상이면 세미더블에 가까워 한 사람이 넉넉하게 씁니다.</p>",
        table(["호텔", "트윈 (객실 크기, 침대 폭×개수)", "지역"], trows),
        "<h2>함께 보면 좋은 기준</h2>",
        '<ul><li>대욕장이 있는 호텔만 보려면 <a href="/fukuoka-hotels-with-public-bath/">후쿠오카 대욕장·온천 있는 호텔</a>.</li>'
        '<li>조식 가격과 체크아웃 시간은 <a href="/fukuoka-hotel-breakfast-checkout/">후쿠오카 호텔 조식 가격·체크아웃 시간 비교</a>.</li>'
        '<li>포르자 치쿠시구치 1·2의 객실별 침대 폭은 <a href="/hotel-forza-hakata-chikushiguchi-1-vs-2/">포르자 1 vs 2 비교</a>에 그림으로 정리했습니다.</li></ul>',
    ]
    faq = [
        ("일본 호텔 더블 침대는 폭이 몇 cm인가요?",
         "호텔마다 다릅니다. 후쿠오카 시내 호텔 29곳을 확인해 보니 가장 작은 더블이 140cm인 곳이 가장 많았고, 160cm인 곳, 180cm 이상인 곳도 있었습니다. 이름이 같아도 폭이 다르니 cm 숫자를 확인하세요."),
        ("2인이 한 침대를 쓰려면 몇 cm가 좋나요?",
         "160cm 이상을 권합니다. 140cm는 성인 둘이 쓰기에 좁게 느껴질 수 있습니다."),
        ("후쿠오카에서 더블 침대가 가장 넓은 호텔은?",
         "확인한 호텔 중에는 미야코 호텔 하카타의 킹 침대가 200cm로 가장 넓고, 더 게이트 호텔 후쿠오카의 에센셜 더블과 포르자 치쿠시구치 1의 포르자 킹이 180cm입니다."),
        ("세미더블은 2인이 쓸 수 있나요?",
         "호텔마다 세미더블의 폭이 달라서 이름만으로는 알 수 없습니다. 예를 들어 루트인 하카타에키마에의 세미더블은 140cm입니다. 예약 전에 침대 폭을 확인하세요."),
    ]
    write("fukuoka-hotel-bed-width",
          "후쿠오카 호텔 침대 폭 비교: 2인이 한 침대 쓰기 좋은 더블룸 29곳 (2026)",
          "후쿠오카 호텔 침대 폭 비교: 2인이 한 침대 쓰기 좋은 더블룸",
          "후쿠오카 하카타역·텐진·나카스 호텔 29곳의 더블 침대 폭을 넓은 순으로 비교했습니다. 미야코 호텔 하카타 200cm, 더 게이트 호텔 180cm부터 140cm 호텔까지, 2인이 한 침대를 쓸 때 고를 호텔을 정리합니다.",
          "후쿠오카 호텔 침대 폭 비교 29곳 (2026)",
          "더블 침대 200cm부터 140cm까지, 2인이 한 침대 쓰기 좋은 호텔",
          "hakata-exit-square.jpg",
          f"<strong>2인이 한 침대를 쓴다면 가장 작은 더블도 160cm 이상인 호텔을 고르세요. 후쿠오카 시내 29곳 중에는 미야코 호텔 하카타(200cm), 더 게이트 호텔 후쿠오카(180cm)가 가장 넓고, 160cm는 {len([h for h in wide if h['bed'] == 160])}곳입니다.</strong> 가장 작은 더블이 140cm인 호텔도 많아서, 객실 이름보다 cm 숫자를 확인하는 편이 안전합니다.",
          "\n".join(body), faq, [h["name"] for h in known])


# ---- 3. breakfast price and check-out -----------------------------------------
def page_breakfast():
    priced = sorted([h for h in HOTELS if h["breakfast"] is not None], key=lambda h: h["breakfast"])
    nopx = [h for h in HOTELS if h["breakfast"] is None]

    def price(h):
        if h["breakfast"] == 0:
            return "<strong>무료</strong>"
        return ("약 " if h.get("bf_approx") else "") + f'<strong>{h["breakfast"]:,}엔</strong>'
    rows = [[f'{nm(h)}<br>{aff(h)}', price(h), esc(h.get("bf_note") or ""), area_link(h)] for h in priced]
    rows += [[f'{nm(h)}<br>{aff(h)}', "미공개", esc(h.get("bf_note") or ""), area_link(h)] for h in nopx]
    cheap = [h for h in priced if 0 < h["breakfast"] <= 2000]
    late = [h for h in HOTELS if h.get("cout") == "12:00"]
    early_in = [h for h in HOTELS if h.get("cin") == "14:00"]
    early_out = [h for h in HOTELS if h.get("cout") == "10:00"]
    timed = [h for h in HOTELS if h.get("cin") and h.get("cout")]
    trows = [[esc(h["short"]), h["cin"], h["cout"] + (f' ({esc(h["time_note"])})' if h.get("time_note") else ""), area_link(h)]
             for h in sorted(timed, key=lambda h: (h["cout"], h["cin"]), reverse=True)]
    free = priced[0]
    body = [
        "<h2>조식 가격 비교 (저렴한 순, 성인 1인)</h2>",
        table(["호텔", "조식 가격", "참고", "지역"], rows),
        '<p class="meta">각 호텔 공식 안내 기준 성인 1인 가격입니다. 조식 포함 플랜으로 예약하면 더 저렴한 경우가 있습니다.</p>',
        "<h2>조식으로 고르기</h2>", "<ul>",
        f'<li><strong>조식 무료:</strong> {esc(free["short"])}. {esc(free["bf_note"])}되어 있습니다.</li>',
        "<li><strong>2,000엔 이하:</strong> " + ", ".join(
            f'{esc(h["short"])}({"약 " if h.get("bf_approx") else ""}{h["breakfast"]:,}엔)' for h in cheap) + ".</li>",
        "<li><strong>사전 예약이 더 싼 곳:</strong> 비아인 하카타구치(사전 1,650엔, 현장 1,850엔), 아파 호텔 치쿠시구치(사전 1,850엔, 당일 2,000엔), 클리오 코트 하카타(전날까지 2,000엔, 당일 2,300엔).</li>",
        "<li><strong>가격이 오를 예정인 곳:</strong> ANA 크라운 플라자 후쿠오카는 2027년 1월 2일부터 3,800엔, 니시테츠 그랜드 호텔은 2027년 4월 1일부터 3,800엔입니다.</li>",
        "<li><strong>조식이 유명한 곳:</strong> 니시테츠 그랜드 호텔은 70m 폭포를 보며 먹는 조식과 비프카레, 호텔 오쿠라 후쿠오카는 모츠나베·하카타 라멘·명란젓과 프렌치토스트가 나옵니다.</li>",
        "</ul>",
        cta(free, " (조식 무료·천연온천)"),
        "<h2>체크인·체크아웃 시간 비교</h2>",
        table(["호텔", "체크인", "체크아웃", "지역"], trows),
        '<p class="meta">공식 안내에서 시간을 확인한 호텔만 넣었습니다.</p>',
        "<h2>시간으로 고르기</h2>", "<ul>",
        "<li><strong>체크아웃 12:00 (마지막 날 여유):</strong> " + ", ".join(esc(h["short"]) for h in late) + ".</li>",
        "<li><strong>체크인 14:00 (일찍 도착하는 날):</strong> " + ", ".join(esc(h["short"]) for h in early_in) + ".</li>",
        "<li><strong>체크아웃 10:00 (주의):</strong> " + ", ".join(esc(h["short"]) for h in early_out) + ". 비아인은 회원이면 12시까지 무료입니다.</li>",
        "</ul>",
    ]
    for h in late[:2]:
        body.append(cta(h, " (체크아웃 12:00)"))
    body += [
        "<h2>함께 보면 좋은 기준</h2>",
        '<ul><li>2인이 한 침대를 쓴다면 <a href="/fukuoka-hotel-bed-width/">후쿠오카 호텔 침대 폭 비교</a>.</li>'
        '<li>대욕장이 있는 호텔만 보려면 <a href="/fukuoka-hotels-with-public-bath/">후쿠오카 대욕장·온천 있는 호텔</a>.</li>'
        '<li>마지막 날 공항 가는 시간은 <a href="/hakata-chikushiguchi-to-fukuoka-airport/">하카타역 치쿠시구치에서 후쿠오카 공항 가는 법</a>.</li></ul>',
    ]
    faq = [
        ("후쿠오카에서 조식이 무료인 호텔이 있나요?",
         "확인한 29곳 중에는 호텔 루트인 하카타에키마에 하카타구치가 뷔페 조식을 숙박 요금에 포함합니다."),
        ("후쿠오카 호텔 조식은 보통 얼마인가요?",
         "확인한 호텔 기준으로 성인 1인 1,650엔부터 4,000엔까지 있습니다. 가장 저렴한 곳은 칸데오 후쿠오카 텐진과 비아인 하카타구치(사전 결제)의 1,650엔이었습니다."),
        ("체크아웃이 12시인 후쿠오카 호텔은?",
         "미야코 호텔 하카타, 원 후쿠오카 호텔, 더 리츠칼튼 후쿠오카, 그랜드 하얏트 후쿠오카가 12:00 체크아웃입니다. 그랜드 하얏트는 예약 사이트 기준입니다."),
        ("체크인을 14시부터 할 수 있는 호텔은?",
         "JR 큐슈 호텔 블러섬 하카타 중앙, 블러섬 후쿠오카, 더 게이트 호텔 후쿠오카, 캐널시티 후쿠오카 워싱턴 호텔이 14:00부터 체크인합니다."),
    ]
    write("fukuoka-hotel-breakfast-checkout",
          "후쿠오카 호텔 조식 가격·체크아웃 시간 비교 29곳 (2026)",
          "후쿠오카 호텔 조식 가격·체크아웃 시간 비교",
          "후쿠오카 하카타역·텐진·나카스 호텔 29곳의 조식 가격을 저렴한 순으로, 체크인·체크아웃 시간을 늦은 순으로 비교했습니다. 조식 무료 호텔, 2,000엔 이하 호텔, 12시 체크아웃 호텔을 정리합니다.",
          "후쿠오카 호텔 조식 가격·체크아웃 비교 29곳 (2026)",
          "조식 무료부터 4,000엔까지, 12시 체크아웃 호텔 정리",
          "tenjin-watanabe-dori-yatai.jpg",
          f"<strong>조식이 무료인 곳은 루트인 하카타에키마에 한 곳이고, 2,000엔 이하는 {len(cheap)}곳입니다. 체크아웃이 12:00인 호텔은 미야코 호텔 하카타, 원 후쿠오카 호텔, 리츠칼튼, 그랜드 하얏트 네 곳입니다.</strong> 조식 포함 여부와 체크아웃 시간은 숙박비에 더해지는 비용과 마지막 날 일정을 바꾸므로 예약 전에 함께 보세요.",
          "\n".join(body), faq, [h["name"] for h in priced])


# ---- 4. hotel finder (filterable table) ----------------------------------------
FINDER_JS = """<script>
(function(){
  var box=document.getElementById('finder');if(!box)return;
  var rows=[].slice.call(document.querySelectorAll('#finder-table tbody tr'));
  var out=document.getElementById('finder-count');
  function apply(){
    var area=box.querySelector('[name=area]:checked').value;
    var on={};[].forEach.call(box.querySelectorAll('input[type=checkbox]'),function(c){on[c.value]=c.checked;});
    var n=0;
    rows.forEach(function(r){
      var d=r.dataset,ok=(area==='all'||d.area===area);
      if(on.bath&&d.bath!=='1')ok=false;
      if(on.onsen&&d.onsen!=='1')ok=false;
      if(on.bed&&d.bed!=='1')ok=false;
      if(on.bf&&d.bf!=='1')ok=false;
      if(on.late&&d.late!=='1')ok=false;
      if(on.early&&d.early!=='1')ok=false;
      r.hidden=!ok;if(ok)n++;
    });
    out.textContent=n?('조건에 맞는 호텔 '+n+'곳'):'조건에 맞는 호텔이 없습니다. 조건을 하나 빼 보세요.';
  }
  box.addEventListener('change',apply);
  document.getElementById('finder-reset').addEventListener('click',function(){
    box.querySelector('[name=area][value=all]').checked=true;
    [].forEach.call(box.querySelectorAll('input[type=checkbox]'),function(c){c.checked=false;});apply();
  });
  apply();
})();
</script>"""


def page_finder():
    order = {"hakataguchi": 0, "chikushiguchi": 1, "tenjin": 2, "nakasu": 3}
    hs = sorted(HOTELS, key=lambda h: order[h["area"]])

    def bedtxt(h):
        if h.get("bed_max"):
            return f'{h["bed"]}~{h["bed_max"]}cm'
        return f'{h["bed"]}cm' if h.get("bed") else esc(h.get("bed_label") or "폭 미공개")

    def bf(h):
        if h["breakfast"] is None:
            return "미공개"
        return "무료" if h["breakfast"] == 0 else ("약 " if h.get("bf_approx") else "") + f'{h["breakfast"]:,}엔'
    trs = []
    for h in hs:
        flags = {
            "area": h["area"],
            "bath": "1" if h.get("bath") else "0",
            "onsen": "1" if h.get("bath_kind") == "onsen" else "0",
            "bed": "1" if (h.get("bed_max") or h.get("bed") or 0) >= 160 else "0",
            "bf": "1" if h["breakfast"] is not None and h["breakfast"] <= 2000 else "0",
            "late": "1" if h.get("cout") == "12:00" else "0",
            "early": "1" if h.get("cin") == "14:00" else "0",
        }
        attrs = " ".join(f'data-{k}="{v}"' for k, v in flags.items())
        times = f'{h["cin"]} / {h["cout"]}' if h.get("cin") and h.get("cout") else (
            f'체크아웃 {h["cout"]}' if h.get("cout") else "본문 참고")
        cells = [f'{nm(h)}<br>{aff(h)}', area_link(h), esc(h["walk"]),
                 f'{esc(h["dbl"])}<br>{bedtxt(h)}', esc(h.get("bath") or h.get("pool") or "없음"), bf(h), times]
        trs.append(f"<tr {attrs}>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    head = "".join(f"<th>{c}</th>" for c in ["호텔", "지역", "역에서", "가장 작은 더블 (크기·침대 폭)", "대욕장·수영장", "조식 (성인)", "체크인 / 아웃"])
    areas = '<label><input type="radio" name="area" value="all" checked><span>전체 지역</span></label>' + "".join(
        f'<label><input type="radio" name="area" value="{k}"><span>{esc(a["name"])}</span></label>' for k, a in AREAS.items())
    checks = "".join(f'<label><input type="checkbox" value="{v}"><span>{esc(t)}</span></label>' for v, t in [
        ("bath", "대욕장 있음"), ("onsen", "천연온천"), ("bed", "더블 160cm 이상 가능"),
        ("bf", "조식 2,000엔 이하"), ("late", "체크아웃 12:00"), ("early", "체크인 14:00")])
    body = [
        "<h2>조건으로 고르기</h2>",
        f'<form id="finder" class="finder" onsubmit="return false"><fieldset><legend>지역</legend>{areas}</fieldset>'
        f'<fieldset><legend>조건 (여러 개 선택 가능)</legend>{checks}</fieldset>'
        '<p class="finder-bar"><strong id="finder-count" aria-live="polite">호텔 29곳</strong>'
        '<button type="button" id="finder-reset">조건 지우기</button></p></form>',
        f'<div class="table-wrap" id="finder-table"><table>\n<thead><tr>{head}</tr></thead>\n<tbody>\n' + "\n".join(trs) + "\n</tbody>\n</table></div>",
        '<p class="meta">객실 크기와 침대 폭은 가장 작은 더블 기준이고, 범위로 적은 곳은 객실 타입에 따라 다릅니다. "더블 160cm 이상 가능"은 상위 객실을 고르면 160cm 이상인 호텔도 포함합니다. 조식은 성인 1인 가격입니다.</p>',
        "<h2>조건별 정리 글</h2>",
        '<ul><li><a href="/fukuoka-hotels-with-public-bath/">후쿠오카 대욕장·온천 있는 호텔 10곳</a>: 운영 시간, 노천탕·사우나, 이용할 때 확인할 점.</li>'
        '<li><a href="/fukuoka-hotel-bed-width/">후쿠오카 호텔 침대 폭 비교</a>: 더블과 트윈 침대 폭을 넓은 순으로.</li>'
        '<li><a href="/fukuoka-hotel-breakfast-checkout/">조식 가격·체크아웃 시간 비교</a>: 조식 무료부터 4,000엔까지, 12시 체크아웃 호텔.</li>'
        '<li><a href="/fukuoka-where-to-stay/">후쿠오카 숙소 위치 추천</a>: 하카타역·텐진·나카스 중 어디에 묵을지.</li></ul>',
        "<h2>이 표를 읽는 법</h2>",
        "<ul><li><strong>역에서:</strong> 호텔 공식 안내의 도보 시간입니다. 하카타역은 출구(하카타구치·치쿠시구치)에 따라 5분 이상 차이가 납니다.</li>"
        "<li><strong>침대 폭:</strong> 2인이 한 침대를 쓴다면 160cm 이상을 권합니다.</li>"
        "<li><strong>대욕장:</strong> 대욕장이 없고 수영장·스파만 있는 호텔은 시설 이름을 그대로 적었습니다. '대욕장 있음' 조건에는 포함하지 않습니다.</li>"
        "<li><strong>미공개:</strong> 공식 홈페이지에서 확인하지 못한 항목입니다.</li></ul>",
        FINDER_JS,
    ]
    faq = [
        ("후쿠오카에서 대욕장이 있고 2인이 넓은 침대를 쓸 수 있는 호텔은?",
         "가장 작은 더블도 160cm 이상이면서 대욕장이 있는 곳은 미야코 호텔 하카타(200cm, 옥상 천연온천), 더 블러섬 하카타 프리미어(160cm, 대욕장·사우나), 칸데오 호텔스 후쿠오카 텐진(160cm, 옥상 노천탕)입니다."),
        ("대욕장이 있으면서 조식이 2,000엔 이하인 후쿠오카 호텔은?",
         "루트인 하카타에키마에(조식 무료), 칸데오 후쿠오카 텐진(1,650엔), 아파 호텔 하카타에키 치쿠시구치(사전 예약 1,850엔), 크룸 하카타와 크룸 하카타 기온(약 2,000엔)입니다."),
        ("체크아웃이 12시이면서 대욕장이 있는 호텔은?",
         "미야코 호텔 하카타(옥상 천연온천)와 원 후쿠오카 호텔(대욕장·사우나)입니다."),
    ]
    write("fukuoka-hotel-finder",
          "후쿠오카 호텔 찾기: 29곳을 대욕장·침대 폭·조식 가격으로 골라 보기 (2026)",
          "후쿠오카 호텔 찾기: 29곳을 조건으로 골라 보기",
          "후쿠오카 하카타역·텐진·나카스 호텔 29곳을 지역, 대욕장·천연온천, 더블 침대 160cm 이상, 조식 2,000엔 이하, 12시 체크아웃 조건으로 걸러 볼 수 있는 비교표입니다.",
          "후쿠오카 호텔 찾기: 29곳 조건별 비교표 (2026)",
          "지역·대욕장·침대 폭·조식 가격·체크아웃 시간으로 걸러 보는 호텔 비교표",
          "hakata-exit-square.jpg",
          "<strong>후쿠오카 시내 호텔 29곳을 한 표에 모았습니다. 지역과 조건을 누르면 맞는 호텔만 남습니다.</strong> 예를 들어 대욕장이 있으면서 160cm 이상 더블을 고를 수 있는 곳은 미야코 호텔 하카타, 블러섬 하카타 프리미어, 칸데오 후쿠오카 텐진, 아파 호텔 치쿠시구치(퀸) 네 곳입니다.",
          "\n".join(body), faq, [h["name"] for h in hs])


if __name__ == "__main__":
    page_finder()
    page_baths()
    page_beds()
    page_breakfast()
    print("derived pages written")
