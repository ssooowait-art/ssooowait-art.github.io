#!/usr/bin/env python3
"""Site build step. Run from anywhere:  py -I _tools/build.py

Reads _tools/pages.json and:
  - upgrades every article in place (header, breadcrumb, table of contents,
    related articles, footer, head tags, JSON-LD). Safe to run repeatedly.
  - regenerates index.html, region hub pages, 404.html, sitemap.xml,
    feed.xml, llms.txt and card thumbnails.

To add an article: write <slug>/index.html like the others, add it to
"pages" and to a region group in pages.json, then run this script.
"""
import datetime
import html
import json
import urllib.parse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import infocard
import mosaic
import og  # noqa: E402
import en  # noqa: E402  (English section, /en/)

ROOT = pathlib.Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "_tools" / "pages.json").read_text("utf-8"))
SITE = CFG["site"]
URL = SITE["url"]
NAME = SITE["name"]
CSS_VER = "21"
TODAY = datetime.date.today().isoformat()
GOAT = '<script data-goatcounter="https://hakata-note.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>'
NAVER_VERIFY = ('<meta name="naver-site-verification" content="6a9e6e4375dc405a54ae610f2441c76fa3ed1915" />\n'
                '<meta name="naver-site-verification" content="ebc0f40e857e864e0609b4fc6a5f4f77813a240f" />')

esc = html.escape


# ---- registry helpers -------------------------------------------------------
def region_of(slug):
    for r in CFG["regions"]:
        for g in r["groups"]:
            if slug in g["pages"]:
                return r, g
    return None, None


def region_href(r):
    return f"/{r['id']}/" if r.get("hub") else f"/#{r['id']}"


def all_slugs():
    seen = []
    for r in CFG["regions"]:
        for g in r["groups"]:
            for s in g["pages"]:
                if s not in seen:
                    seen.append(s)
    return seen


# ---- reading a page ---------------------------------------------------------
def first(pattern, text, default=""):
    m = re.search(pattern, text, re.S)
    return m.group(1).strip() if m else default


def read_meta(slug):
    text = (ROOT / slug / "index.html").read_text("utf-8")
    ld = first(r'<script type="application/ld\+json">(.*?)</script>', text)
    pub = mod = ""
    if ld:
        try:
            data = json.loads(ld)
            for node in data.get("@graph", [data]):
                if node.get("@type") in ARTICLE_TYPES:
                    pub = node.get("datePublished", "")
                    mod = node.get("dateModified", pub)
        except json.JSONDecodeError:
            print(f"!! bad JSON-LD in {slug}", file=sys.stderr)
    conf = CFG["pages"][slug]
    image = first(r'<meta property="og:image" content="(.*?)"', text)
    thumb = None
    if conf.get("ogcard"):
        card = og.og_card(slug, conf["card"], KIND_LABEL.get(conf.get("kind"), ""), NAME, SITE["tagline"])
        if card:
            image = URL + card
        thumb = og.badge_thumb(slug, conf.get("badge") or conf["card"])
    return {
        "slug": slug,
        "thumb": thumb,
        "title": html.unescape(first(r"<title>(.*?)</title>", text)),
        "desc": html.unescape(first(r'<meta name="description" content="(.*?)"', text)),
        "image": image,
        "published": pub or TODAY,
        "modified": mod or pub or TODAY,
        **CFG["pages"][slug],
    }


# ---- shared chunks ----------------------------------------------------------
def header_html():
    links = "".join(f'<a href="{region_href(r)}">{esc(r["name"])}</a>'
                    + ('<a href="/klook/">클룩</a>' if r["id"] == "tips" else "") for r in CFG["regions"])
    return (
        '<a class="skip" href="#main">본문으로 건너뛰기</a><header class="site"><div class="wrap">'
        f'<a class="brand" href="/">{esc(NAME)}</a>'
        f'<nav aria-label="주요 메뉴"><a href="/latest/">최신 글</a>{links}<a href="/about/">소개</a></nav>'
        + SEARCH_FORM.format(cls="hsearch", ph="호텔·지역 검색")
        + '<a class="search-icon" href="/search/" aria-label="검색">' + SEARCH_SVG + "</a>"
        "</div></header>"
    )


def footer_html():
    return (
        '<footer class="site"><div class="wrap">'
        f"<p><strong>{esc(NAME)}</strong> · 후쿠오카를 중심으로 일본 호텔을 추천합니다. 객실 크기·침대 폭·역까지 걷는 시간은 호텔 공식 자료로 확인합니다.</p>"
        "<p>일부 링크는 세시간전 제휴 링크이며, 해당 링크로 예약하면 수수료를 받을 수 있습니다. 순위와 평가는 수수료와 관계없이 정합니다.</p>"
        '<p class="foot-links"><a href="/about/">소개·작성 원칙</a><a href="/fukuoka/">후쿠오카</a><a href="/klook/">클룩 교통패스·투어</a><a href="/sitemap.xml">사이트맵</a><a href="/feed.xml">RSS</a><a href="https://sajima.pages.dev/">야르한 쇼핑정보 · 생활가전 악평 모음</a></p>'
        "</div></footer>"
    )


HEAD_EXTRAS = [
    ('rel="icon"', '<link rel="icon" href="/favicon.svg" type="image/svg+xml">'),
    ('name="theme-color"', '<meta name="theme-color" content="#131313">'),
    ('name="robots"', '<meta name="robots" content="max-image-preview:large">'),
    ('type="application/rss+xml"', f'<link rel="alternate" type="application/rss+xml" title="{esc(NAME)}" href="/feed.xml">'),
]


def fix_head(text):
    text = re.sub(r'<link rel="stylesheet" href="[^"]*style\.css[^"]*">',
                  f'<link rel="stylesheet" href="/style.css?v={CSS_VER}">', text)
    # articles copied from an older page keep its colour, so always reset it
    text = re.sub(r'<meta name="theme-color" content="[^"]*">', '<meta name="theme-color" content="#131313">', text)
    for needle, tag in HEAD_EXTRAS:
        if needle not in text.split("</head>")[0]:
            text = text.replace("</head>", tag + "\n</head>", 1)
    return text


def thumb_for(image_url):
    """Return (src, w, h) of a small card image, creating it if needed."""
    if not image_url or not image_url.startswith(URL + "/images/"):
        return None
    src = ROOT / image_url[len(URL) + 1:]
    if not src.exists() or src.suffix.lower() not in (".jpg", ".jpeg", ".png"):
        return None
    out = ROOT / "images" / "thumb" / (src.stem + ".jpg")
    try:
        from PIL import Image
    except ImportError:
        return (image_url[len(URL):], 960, 540)
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        out.parent.mkdir(exist_ok=True)
        im = Image.open(src).convert("RGB")
        w, h = im.size
        target = 16 / 9
        if w / h > target:  # too wide: crop sides
            nw = int(h * target)
            im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
        else:  # too tall: crop top/bottom
            nh = int(w / target)
            im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
        im = im.resize((480, 270), Image.LANCZOS)
        im.save(out, "JPEG", quality=78, optimize=True, progressive=True)
    return (f"/images/thumb/{out.name}", 480, 270)


KIND_LABEL = {"hotels": "호텔 비교", "transit": "교통", "guide": "지역 가이드", "compare": "기준별 비교", "hotel": "호텔별 정리", "news": "뉴스"}
ARTICLE_TYPES = ("Article", "NewsArticle")


def card_html(meta):
    t = meta.get("thumb") or thumb_for(meta["image"])
    img = (f'<img src="{t[0]}" width="{t[1]}" height="{t[2]}" alt="" loading="lazy" decoding="async">'
           if t else '<span class="noimg" aria-hidden="true"></span>')
    label = KIND_LABEL.get(meta.get("kind"), "")
    tag = f'<em class="tag">{label}</em>' if label else ""
    return (f'<a class="card" href="/{meta["slug"]}/">{img}<span class="card-body">{tag}'
            f'<strong>{esc(meta["card"])}</strong><span>{esc(meta["blurb"])}</span></span></a>')


def ld_script(graph):
    body = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    return '<script type="application/ld+json">\n' + body.replace("</", "<\\/") + "\n</script>"


ORG = {"@type": "Organization", "@id": URL + "/#org", "name": NAME, "alternateName": SITE["alt"],
       "url": URL + "/", "description": SITE["desc"]}


def crumbs_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, **({"item": u} if u else {})}
        for i, (n, u) in enumerate(items)]}


def crumbs_html(items):
    parts = []
    for i, (n, u) in enumerate(items):
        if u and i < len(items) - 1:
            parts.append(f'<a href="{u.replace(URL, "") or "/"}">{esc(n)}</a>')
        else:
            parts.append(f'<span aria-current="page">{esc(n)}</span>')
    return '<nav class="crumbs" aria-label="현재 위치">' + '<span class="sep">›</span>'.join(parts) + "</nav>"


def swap_chrome(text):
    """Replace the shared header and footer, and mark <main> for the skip link."""
    text = re.sub(r'(?:<a class="skip"[^>]*>.*?</a>)?<header class="site">.*?</header>',
                  lambda m: header_html(), text, count=1, flags=re.S)
    text = re.sub(r'<footer class="site">.*?</footer>', lambda m: footer_html(), text, count=1, flags=re.S)
    return text.replace("<main>", '<main id="main">', 1)


# ---- article upgrade --------------------------------------------------------
def block(name, inner):
    return f"<!--{name}-->{inner}<!--/{name}-->"


def set_block(text, name, inner, insert):
    """Replace an existing marked block, or place a new one with insert(text, block)."""
    pat = re.compile(rf"<!--{name}-->.*?<!--/{name}-->\n?", re.S)
    new = block(name, inner) + "\n"
    if pat.search(text):
        return pat.sub(lambda m: new, text, count=1)
    return insert(text, new)


USIMSA_URL = "https://3ha.in/r/997507"  # 세시간전 유심사 제휴링크, 2026-12-02 발급 (-> usimsa.com/partners/136104)
USIMSA_HTML = (
    '<aside class="esim-banner" aria-label="일본 유심·eSIM 준비">'
    '<div class="esim-body">'
    '<p class="esim-kicker">여행 준비 팁</p>'
    '<p class="esim-title">일본 여행 유심·eSIM, 공항에서 줄 서지 말고 미리 준비</p>'
    '<p class="esim-text">eSIM은 한국에서 미리 설치해 두고, 일본에 도착해 현지 망에 접속한 때부터 24시간 단위로 씁니다. '
    '유심사 일본 eSIM은 KDDI·소프트뱅크 망을 쓰는 데이터 전용 상품입니다(통화·문자 불가).</p>'
    '<p class="esim-price">예: 3일·매일 1GB 이후 저속 무제한 <strong>3,520원</strong> '
    '<span>호텔 야르 전용 페이지 20% 할인가, 2026년 12월 기준. 가격은 바뀔 수 있습니다.</span></p>'
    '</div>'
    f'<a class="esim-cta" href="{USIMSA_URL}" target="_blank" rel="noopener sponsored">유심사에서 요금 보기</a>'
    '<p class="esim-note">이 배너의 링크는 유심사 제휴 링크이며, 해당 링크로 구매하면 호텔 야르가 수수료를 받을 수 있습니다.</p>'
    '</aside>'
)


def usimsa_insert(text, b):
    """Above the FAQ when there is one, else just before the related-articles block."""
    i = text.find('">자주 묻는 질문</h2>')
    if i >= 0:
        i = text.rfind("<h2", 0, i)
        return text[:i] + b + text[i:]
    j = text.find("<!--related-->")
    return text[:j] + b + text[j:] if j >= 0 else text.replace("</article>", b + "</article>", 1)


def upgrade_article(slug, metas):
    path = ROOT / slug / "index.html"
    text = path.read_text("utf-8")
    meta = metas[slug]
    region, group = region_of(slug)

    text = fix_head(text)
    text = swap_chrome(text)

    # breadcrumb
    items = [("홈", URL + "/")]
    if region:
        items.append((region["name"], URL + region_href(region)))
    items.append((meta["card"], URL + f"/{slug}/"))
    text = set_block(text, "crumbs", crumbs_html(items),
                     lambda t, b: t.replace('<main id="main">', '<main id="main">\n' + b, 1))

    # byline with machine-readable dates
    def byline(m):
        d1 = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
        d2 = f"{m.group(4)}-{int(m.group(5)):02d}-{int(m.group(6)):02d}"
        return (f'<p class="meta byline"><a href="/about/">{esc(NAME)}</a> · '
                f'<time datetime="{d1}">{m.group(1)}년 {m.group(2)}월 {m.group(3)}일</time> 작성 · '
                f'정보 확인일 <time datetime="{d2}">{m.group(4)}년 {m.group(5)}월 {m.group(6)}일</time></p>')
    text = re.sub(r'<p class="meta">(\d{4})년 (\d{1,2})월 (\d{1,2})일 작성 · 정보 확인일 (\d{4})년 (\d{1,2})월 (\d{1,2})일</p>',
                  byline, text, count=1)

    # h2 ids + table of contents
    n = 0
    heads = []

    def h2(m):
        nonlocal n
        attrs, inner = m.group(1), m.group(2)
        idm = re.search(r'id="([^"]+)"', attrs)
        if idm:
            hid = idm.group(1)
        else:
            n += 1
            hid = f"s{n}"
            while f'id="{hid}"' in text:
                n += 1
                hid = f"s{n}"
            attrs = f' id="{hid}"' + attrs
        if hid != "related":
            heads.append((hid, re.sub(r"<[^>]+>", "", inner).strip()))
        return f"<h2{attrs}>{inner}</h2>"
    text = re.sub(r"<h2([^>]*)>(.*?)</h2>", h2, text, flags=re.S)
    if len(heads) >= 4:
        lis = "".join(f'<li><a href="#{i}">{esc(html.unescape(t))}</a></li>' for i, t in heads)
        # open on wide screens; the inline script closes it on phones before first paint (open without JS)
        toc = (f'<nav class="toc" aria-label="목차"><details open><summary>목차 <span class="toc-n">{len(heads)}개 항목</span></summary>'
               f'<ul>{lis}</ul></details>'
               '<script>if(matchMedia("(max-width:560px)").matches)document.currentScript.previousElementSibling.open=false</script></nav>')

        def before_first_h2(t, b):
            i = t.find("<h2")
            # keep the block outside a table wrapper or list if the first h2 is preceded by one
            return t[:i] + b + t[i:]
        text = set_block(text, "toc", toc, before_first_h2)

    # related articles
    rel = []
    if region:
        same_group = [s for s in group_pages(group, metas) if s != slug]
        others = [s for g in region["groups"] for s in g["pages"] if s != slug and s not in same_group]
        guides = [s for s in others if CFG["pages"][s].get("kind") == "guide"]
        rest = [s for s in others if s not in guides]
        rel = (guides + same_group + rest)[:4]
    if len(rel) < 3:  # small region: fill with the newest articles from elsewhere
        newest = sorted((s for s in metas if s != slug and s not in rel),
                        key=lambda s: metas[s]["published"], reverse=True)
        rel = (rel + newest)[:3]
    if slug in CFG.get("usimsa_pages", []):
        text = set_block(text, "usimsa", USIMSA_HTML, usimsa_insert)
    else:
        text = re.sub(r"<!--usimsa-->.*?<!--/usimsa-->\n?", "", text, flags=re.S)
    # hotel articles: links to the pages that compare the same hotels by one criterion
    compare = [s for g in (region["groups"] if region else []) for s in g["pages"]
               if CFG["pages"][s].get("kind") == "compare" and s != slug]
    if compare and CFG["pages"][slug].get("kind") == "hotels":
        lis = "".join(f'<li><a href="/{s}/">{esc(metas[s]["card"])}</a>: {esc(metas[s]["blurb"])}</li>' for s in compare)
        box = f'<aside class="compare-box" aria-label="기준별 비교"><p><strong>{esc(region["name"])} 호텔을 기준 하나로 다시 보기</strong></p><ul>{lis}</ul></aside>'
        text = set_block(text, "compare", box, lambda t, b: t.replace("</article>", b + "</article>", 1)
                         if "<!--related-->" not in t else t.replace("<!--related-->", b + "<!--related-->", 1))
    if rel:
        cards = "".join(card_html(metas[s]) for s in rel)
        more = f'<p class="more"><a href="{region_href(region)}">{esc(region["name"])} 글 전체 보기 →</a></p>'
        inner = f'<aside class="related" aria-label="함께 보면 좋은 글"><h2 id="related">함께 보면 좋은 글</h2><div class="cards">{cards}</div>{more}</aside>'
        text = set_block(text, "related", inner,
                         lambda t, b: t.replace("</article>", b + "</article>", 1))

    # JSON-LD
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)
    if m:
        data = json.loads(m.group(1).replace("<\\/", "</"))
        graph = [x for x in data.get("@graph", [data])
                 if x.get("@type") not in ("BreadcrumbList", "Organization")]
        for node in graph:
            node.pop("@context", None)
            if node.get("@type") in ARTICLE_TYPES:
                if CFG["pages"][slug].get("ogcard") and meta["image"]:
                    node["image"] = [meta["image"]]
                node["author"] = {"@type": "Organization", "name": NAME, "url": URL + "/about/"}
                node["publisher"] = {"@id": URL + "/#org"}
                node["description"] = meta["desc"]
                node["isPartOf"] = {"@type": "WebSite", "name": NAME, "url": URL + "/"}
                if region and region.get("place", True):
                    node["about"] = {"@type": "Place", "name": region["name"]}
        graph.append(crumbs_ld(items))
        graph.append(ORG)
        text = text[:m.start()] + ld_script(graph) + text[m.end():]

    if CFG["pages"][slug].get("kind") == "hotels":
        text = add_rate_links(text)

    seen_img = 0

    def img(m):
        nonlocal seen_img
        tag = re.sub(r'\s(loading|decoding|fetchpriority)="[^"]*"', "", m.group(0))
        seen_img += 1
        extra = ' fetchpriority="high" decoding="async"' if seen_img == 1 else ' loading="lazy" decoding="async"'
        return tag[:-1] + extra + ">"
    a0 = text.find("<article>")
    a1 = text.find("<!--related-->")
    if a0 > 0 and a1 > a0:
        text = text[:a0] + re.sub(r"<img[^>]*>", img, text[a0:a1]) + text[a1:]

    if CFG["pages"][slug].get("ogcard") and meta["image"]:
        text = re.sub(r'<meta property="og:image" content="[^"]*">',
                      f'<meta property="og:image" content="{meta["image"]}">', text, count=1)
    if "og:image" not in text:
        text = text.replace("</head>", f'<meta property="og:image" content="{URL}/{SITE["ogimage"]}">\n</head>', 1)
    path.write_text(text, "utf-8", newline="\n")


# ---- booking buttons in the first comparison table --------------------------
RATE_RE = re.compile(r"<!--rate-->.*?<!--/rate-->", re.S)


def _tokens(s):
    s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return set(re.findall(r"[0-9A-Za-z가-힣]+", s.lower()))


def add_rate_links(text):
    """Hotel articles: put a small "요금 확인" link under each hotel name in the first
    table, reusing that hotel's own CTA link from the article. Rows without a single
    clear match are left alone. Idempotent (marked with <!--rate-->)."""
    text = RATE_RE.sub("", text)
    ctas = []
    for m in re.finditer(r'<a class="cta" (href="[^"]+"[^>]*)>(.*?)</a>', text, re.S):
        label = html.unescape(m.group(2)).strip()
        mm = re.match(r"^.*?에서\s+(.*?)\s+요금 확인하기$", label)
        ctas.append((m.group(1), _tokens(mm.group(1) if mm else label)))
    t0 = text.find("<table>")
    if t0 < 0 or len(ctas) < 3:
        return text
    t1 = text.find("</table>", t0)
    b0 = text.find("<tbody>", t0)
    if b0 < 0 or b0 > t1:
        return text
    used = set()

    def cell(m):
        row = _tokens(m.group(2))
        hits = [i for i, (_, tk) in enumerate(ctas) if tk and tk <= row and i not in used]
        if len(hits) != 1:
            return m.group(0)
        used.add(hits[0])
        link = f'<!--rate--><a class="rate" {ctas[hits[0]][0]}>요금 확인</a><!--/rate-->'
        return m.group(1) + m.group(2) + link + m.group(3)
    body = re.sub(r"(<tr>\s*<t[dh](?: [^>]*)?>)(.*?)(</t[dh]>)", cell, text[b0:t1], flags=re.S)
    if len(used) < 3:  # not a hotel-by-hotel table
        return RATE_RE.sub("", text)
    return text[:b0] + body + text[t1:]


# ---- generated pages --------------------------------------------------------
def page(title, desc, canonical, body, graph, og_image=None, extra_head="", noindex=False):
    og_img = og_image or f'{URL}/{SITE["ogimage"]}'
    robots = '<meta name="robots" content="noindex">' if noindex else '<meta name="robots" content="max-image-preview:large">'
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
{extra_head}<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(NAME)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:locale" content="ko_KR">
<meta property="og:image" content="{og_img}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<meta name="theme-color" content="#131313">
{robots}
<link rel="alternate" type="application/rss+xml" title="{esc(NAME)}" href="/feed.xml">
<link rel="stylesheet" href="/style.css?v={CSS_VER}">
{ld_script(graph)}
</head>
<body>
{header_html()}
<main id="main">
{body}
</main>
{footer_html()}
{GOAT}
</body>
</html>
"""


def group_pages(g, metas):
    if g.get("sort") == "newest":
        return sorted(g["pages"], key=lambda s: (metas[s]["published"], metas[s]["modified"]), reverse=True)
    return list(g["pages"])


def region_sections(region, metas, level=2, limit=None):
    out = []
    for gi, g in enumerate(region["groups"], 1):
        gid = f' id="g{gi}"' if level == 2 else ""
        if g.get("list"):  # long groups (one page per hotel): plain links, hub page only
            if level == 2:
                lis = "".join(f'<li><a href="/{s}/">{esc(metas[s]["card"])}</a></li>' for s in g["pages"])
                out.append(f'<h{level}{gid}>{esc(g["name"])}</h{level}><p>호텔 한 곳씩 객실 크기, 침대 폭, 대욕장, 조식, '
                           f'체크인·체크아웃을 정리한 글입니다.</p><ul style="columns:17em;column-gap:28px">{lis}</ul>')
            continue
        cards = "".join(card_html(metas[s]) for s in group_pages(g, metas)[:limit])
        out.append(f'<h{level}{gid}>{esc(g["name"])}</h{level}><div class="cards">{cards}</div>')
    return "\n".join(out)


def _md(d):
    return f"{int(d[5:7])}월 {int(d[8:10])}일"


# The HTML holds plain dates; this turns them into 오늘/어제 by the reader's day (Korea time),
# so the labels stay right on days without a build.
WHEN_JS = """<script>(function(){var k=function(o){return new Date(Date.now()+324e5-o*864e5).toISOString().slice(0,10)},t=k(0),y=k(1);
document.querySelectorAll(".ltlist time").forEach(function(e){var d=e.getAttribute("datetime");if(d===t){e.textContent="오늘";e.className="today"}else if(d===y)e.textContent="어제"});
var l=document.querySelector(".live");if(l&&l.dataset.day===t)l.hidden=false})()</script>"""


def latest_row(meta):
    label = KIND_LABEL.get(meta.get("kind"), "")
    return (f'<li><a href="/{meta["slug"]}/"><time datetime="{meta["published"]}">{_md(meta["published"])}</time>'
            f'<span class="lt-body"><span class="lt-title">{esc(meta["card"])}</span>'
            f'<span class="lt-sub">{esc(label)}{" · " if label else ""}{esc(meta["blurb"])}</span></span></a></li>')


def newest(metas):
    return sorted(all_slugs(), key=lambda s: (metas[s]["published"], metas[s]["modified"], s), reverse=True)


def region_tile(r, metas):
    n = len({s for g in r["groups"] for s in g["pages"]})
    subs = "".join(f'<li><a href="/{r["id"]}/#g{gi}">{esc(g["name"])}<span class="n">{len(g["pages"])}</span></a></li>'
                   for gi, g in enumerate(r["groups"], 1))
    lead = r["lead"].split(". ")[0].rstrip(".") + "."
    return (f'<section class="tile" id="{r["id"]}"><h3><a href="/{r["id"]}/">{esc(r["name"])}</a><span class="n">{n}개 글</span></h3>'
            f'<p>{esc(lead)}</p><ul>{subs}</ul>'
            f'<p class="more"><a href="/{r["id"]}/">{esc(r["name"])} 전체 보기 →</a></p></section>')


def build_home(metas):
    slugs = all_slugs()
    latest = newest(metas)[:8]
    chips = "".join(f'<a href="{region_href(r)}">{esc(r["name"])}</a>' for r in CFG["regions"])
    last_day = max(metas[s]["published"] for s in slugs)
    n_last = sum(1 for s in slugs if metas[s]["published"] == last_day)
    live = f'<span class="live" data-day="{last_day}" hidden><i aria-hidden="true"></i>오늘 새 글 {n_last}개</span>'
    body = [f"""<section class="hero yarr">
<p class="kicker">하카타 · 텐진 · 나카스 · 유후인 · 오사카</p>
<h1>후쿠오카 <span class="hl">야르한</span> 호텔 추천!</h1>
<p>하카타역·텐진·나카스를 중심으로 유후인·규슈 근교·오사카 호텔과 교통을 공식 자료로 확인해 정리합니다.</p>
""" + SEARCH_FORM.format(cls="psearch home-search", ph="호텔 이름·지역으로 찾기 (예: 도미인, 텐진)") + f"""
<nav class="catnav" aria-label="카테고리"><a href="/latest/">최신 글</a>{chips}</nav>
</section>
{mosaic.html()}
<section class="latest" aria-labelledby="h-latest">
<h2 id="h-latest">최신 글 {live}</h2>
<ol class="ltlist">{"".join(latest_row(metas[s]) for s in latest)}</ol>
{WHEN_JS}
<p class="more"><a href="/latest/">전체 {len(slugs)}개 글 최신순으로 보기 →</a></p>
</section>
<section class="cats" aria-labelledby="h-cats">
<h2 id="h-cats">카테고리별로 보기</h2>
<div class="tiles">{"".join(region_tile(r, metas) for r in CFG["regions"])}</div>
</section>
<section class="start">
<h2>처음이라면 여기부터</h2>
<div class="cards">{card_html(metas["fukuoka-where-to-stay"])}{card_html(metas["fukuoka-hotel-finder"])}{card_html(metas["fukuoka-airport-to-hakata-tenjin"])}</div>
</section>"""]
    body.append(USIMSA_HTML)
    body.append("""<section class="principles">
<h2>이렇게 씁니다</h2>
<ul>
<li><strong>공식 자료 우선:</strong> 객실 크기, 침대 폭, 요금, 운영 시간은 호텔·교통사 공식 홈페이지에서 확인하고, 확인한 페이지와 날짜를 글 끝에 적습니다.</li>
<li><strong>확인 못 한 것은 그렇게 적습니다:</strong> 공식 정보가 없어 예약 사이트 등 다른 자료를 쓴 항목은 따로 표시합니다.</li>
<li><strong>제휴 링크 고지:</strong> 예약 링크로 수수료를 받을 수 있지만, 추천 순서는 수수료와 관계없이 정합니다.</li>
</ul>
<p class="more"><a href="/about/">소개·작성 원칙 자세히 보기 →</a></p>
<p class="more"><a href="/en/" lang="en" hreflang="en">English: Seoul &amp; Busan hotels →</a></p>
</section>""")
    graph = [
        {"@type": "WebSite", "@id": URL + "/#website", "name": NAME, "alternateName": SITE["alt"], "url": URL + "/",
         "description": SITE["desc"], "inLanguage": "ko", "publisher": {"@id": URL + "/#org"}},
        ORG,
        {"@type": "ItemList", "name": f"{NAME} 글 목록", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": metas[s]["card"], "url": f"{URL}/{s}/"}
            for i, s in enumerate(slugs)]},
    ]
    title = f"{NAME} · 후쿠오카 야르한 호텔 추천"
    card = og.home_card("home-yarr", "후쿠오카", "야르한", "호텔", "하카타 · 텐진 · 나카스 · 유후인 · 오사카", NAME)
    (ROOT / "index.html").write_text(
        page(title, SITE["desc"], URL + "/", "\n".join(body), graph, extra_head=NAVER_VERIFY + "\n",
             og_image=URL + card if card else None),
        "utf-8", newline="\n")


def build_latest(metas):
    order = newest(metas)
    items = [("홈", URL + "/"), ("최신 글", URL + "/latest/")]
    parts, cur = [], None
    for s in order:
        ym = metas[s]["published"][:7]
        if ym != cur:
            if cur:
                parts.append("</ol>")
            n = sum(1 for x in order if metas[x]["published"][:7] == ym)
            parts.append(f'<h2>{int(ym[:4])}년 {int(ym[5:])}월 <small>{n}개</small></h2><ol class="ltlist">')
            cur = ym
        parts.append(latest_row(metas[s]))
    parts.append("</ol>")
    body = (crumbs_html(items) + f'\n<h1>최신 글</h1>\n<p class="summary">호텔 야르의 글 {len(order)}개를 쓴 날짜 순서로 모았습니다. '
            '지역별로 보려면 <a href="/#h-cats">카테고리</a>를 이용하세요.</p>\n'
            + "".join(parts) + "\n" + WHEN_JS)
    graph = [{"@type": "CollectionPage", "name": f"최신 글 · {NAME}", "url": URL + "/latest/", "inLanguage": "ko",
              "dateModified": TODAY, "isPartOf": {"@type": "WebSite", "name": NAME, "url": URL + "/"}},
             {"@type": "ItemList", "itemListElement": [
                 {"@type": "ListItem", "position": i + 1, "name": metas[s]["card"], "url": f"{URL}/{s}/"}
                 for i, s in enumerate(order[:50])]},
             crumbs_ld(items), ORG]
    out = ROOT / "latest"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(
        page(f"최신 글 · {NAME}", "호텔 야르에 올린 일본 호텔·교통·뉴스 글을 최신순으로 모았습니다.", URL + "/latest/", body, graph),
        "utf-8", newline="\n")


def build_hub(region, metas):
    slugs = [s for g in region["groups"] for s in group_pages(g, metas)]
    items = [("홈", URL + "/"), (region["name"], f'{URL}/{region["id"]}/')]
    body = (crumbs_html(items)
            + f'\n<h1>{esc(region["title"].split(":")[0])}</h1>\n<p class="summary">{esc(region["lead"])}</p>\n'
            + '<nav class="catnav sub" aria-label="이 카테고리 안 목록">'
            + "".join(f'<a href="#g{gi}">{esc(g["name"])} <span class="n">{len(g["pages"])}</span></a>'
                      for gi, g in enumerate(region["groups"], 1)) + "</nav>\n"
            + region.get("body", "")
            + region_sections(region, metas, 2)
            + (USIMSA_HTML if region["id"] == "tips" else ""))
    faq = region.get("faq", [])
    if faq:
        body += '<h2 id="faq">자주 묻는 질문</h2>' + "".join(
            f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in faq)
    graph = [
        {"@type": "CollectionPage", "name": region["title"], "description": region["desc"],
         "url": f'{URL}/{region["id"]}/', "inLanguage": "ko", "dateModified": TODAY,
         **({"about": {"@type": "Place", "name": region["name"]}} if region.get("place", True) else {}),
         "isPartOf": {"@type": "WebSite", "name": NAME, "url": URL + "/"}},
        {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": metas[s]["card"], "url": f"{URL}/{s}/"}
            for i, s in enumerate(slugs)]},
        crumbs_ld(items), ORG,
    ]
    if faq:
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    out = ROOT / region["id"]
    out.mkdir(exist_ok=True)
    card = og.og_card(region["id"], region["title"].split(":")[0], region.get("label", "지역 가이드"), NAME, SITE["tagline"])
    img = URL + card if card else next((metas[s]["image"] for s in slugs if metas[s]["image"]), None)
    (out / "index.html").write_text(
        page(region["title"], region["desc"], f'{URL}/{region["id"]}/', body, graph, og_image=img),
        "utf-8", newline="\n")


SEARCH_SVG = ('<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" fill="none" '
              'stroke="currentColor" stroke-width="2.2"/><path d="M15.5 15.5L21 21" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>')
SEARCH_FORM = ('<form class="{cls}" action="/search/" method="get" role="search">'
               '<input type="search" name="q" placeholder="{ph}" aria-label="사이트 글 검색" autocomplete="off">'
               '<button type="submit" aria-label="검색">' + SEARCH_SVG + "</button></form>")


def _plain(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def build_search(metas):
    """search.json (titles, sections and table rows of every article) + the /search/ page."""
    region_name = {}
    for r in CFG["regions"]:
        for g in r["groups"]:
            for s in g["pages"]:
                region_name.setdefault(s, r["name"])
    items = []
    for s in all_slugs():
        m = metas[s]
        text = (ROOT / s / "index.html").read_text("utf-8")
        art = first(r"<article>(.*?)<!--related-->", text) or first(r"<article>(.*?)</article>", text)
        art = re.sub(r"<!--toc-->.*?<!--/toc-->|<!--compare-->.*?<!--/compare-->|<script.*?</script>|<svg.*?</svg>", "", art, flags=re.S)
        secs = []
        for sid, inner in re.findall(r'<h2 id="(s\d+)">(.*?)</h2>', art, re.S):
            h = _plain(inner)
            if h and h not in ("자주 묻는 질문", "확인한 자료", "함께 보면 좋은 글"):
                secs.append([sid, h[:90]])
        terms = []
        for x in re.findall(r"<h3[^>]*>(.*?)</h3>", art, re.S) + re.findall(r"<tr>\s*<td[^>]*>(.*?)</td>", art, re.S):
            p = _plain(x)
            if p and len(p) <= 60 and p not in terms:
                terms.append(p)
        items.append({"u": f"/{s}/", "t": m["card"], "d": m["blurb"], "k": KIND_LABEL.get(m.get("kind"), ""),
                      "r": region_name.get(s, ""), "h": _plain(first(r"<h1[^>]*>(.*?)</h1>", art)), "s": secs, "w": terms[:80],
                      "p": m["published"]})
    (ROOT / "search.json").write_text(json.dumps(items, ensure_ascii=False, separators=(",", ":")), "utf-8", newline="\n")
    body = ('<h1>사이트 글 검색</h1>'
            '<p class="lead">호텔 이름, 지역, 역 이름으로 찾아보세요. 예: 도미인, 하카타역, 대욕장, 유후인 료칸, 공항</p>'
            + SEARCH_FORM.format(cls="psearch", ph="예: 도미인, 텐진 대욕장")
            + '<p class="s-chips" aria-label="자주 찾는 검색어">'
            + "".join(f'<a href="/search/?q={urllib.parse.quote(w)}">{esc(w)}</a>' for w in
                      ("하카타역", "텐진", "나카스", "대욕장", "도미인", "공항", "유후인", "오사카 난바", "USJ", "조식"))
            + '</p><p id="s-count" class="s-count" aria-live="polite"></p><ol id="s-results" class="s-results"></ol>'
            '<noscript><p>검색은 자바스크립트가 켜져 있어야 동작합니다. <a href="/sitemap.xml">사이트맵</a>에서 전체 글을 볼 수 있습니다.</p></noscript>'
            + SEARCH_JS)
    out = ROOT / "search"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(
        page(f"사이트 글 검색 · {NAME}", "호텔 야르의 호텔·교통·뉴스 글을 호텔 이름, 지역, 역 이름으로 찾습니다.", URL + "/search/",
             body, [ORG], noindex=True), "utf-8", newline="\n")
    return len(items)


SEARCH_JS = r"""<script>
(function(){
var form=document.querySelector('.psearch'),box=form.querySelector('input'),list=document.getElementById('s-results'),count=document.getElementById('s-count'),data=null;
var ALIAS=[['씨호크','시호크'],['큐슈','규슈'],['기타큐슈','키타큐슈'],['쿠시다','구시다'],['카와바타','가와바타'],['캐널','커낼'],['도미인','dormy'],['힐튼','hilton'],['미쓰이','미츠이'],['포르자','forza'],['아파','apa'],['난바','namba'],['우메다','umeda'],['리츠칼튼','리츠칼턴'],['료칸','여관'],['대욕장','온천'],['공항','airport']];
function norm(s){return (s||'').toLowerCase().replace(/[\s·・,.\-()（）'"]/g,'');}
function variants(w){var out=[w];ALIAS.forEach(function(p){var a=norm(p[0]),b=norm(p[1]);if(w.indexOf(a)>=0)out.push(w.split(a).join(b));if(w.indexOf(b)>=0)out.push(w.split(b).join(a));});return out;}
function has(hay,w){var vs=variants(w);for(var i=0;i<vs.length;i++){if(hay.indexOf(vs[i])>=0)return true;}return false;}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function run(q){
  var words=q.trim().split(/\s+/).map(norm).filter(Boolean);
  list.innerHTML='';
  if(!words.length){count.textContent='';return;}
  var res=[];
  data.forEach(function(it){
    var title=norm(it.t+' '+it.h),desc=norm(it.d+' '+it.r+' '+it.k),secs=it.s.map(function(x){return norm(x[1]);}),terms=norm(it.w.join(' '));
    var score=0,hits=[],ok=true;
    words.forEach(function(w){
      var s=0;
      if(has(title,w))s+=10;
      if(has(desc,w))s+=4;
      secs.forEach(function(x,i){if(has(x,w)){s+=3;if(hits.indexOf(i)<0)hits.push(i);}});
      if(has(terms,w))s+=2;
      if(!s)ok=false;score+=s;
    });
    if(ok)res.push({it:it,score:score,hits:hits});
  });
  res.sort(function(a,b){return b.score-a.score||(b.it.p>a.it.p?1:-1);});
  count.textContent='"'+q.trim()+'" 검색 결과 '+res.length+'개';
  if(!res.length){list.innerHTML='<li class="s-none">찾는 글이 없습니다. 호텔 이름을 짧게(예: 도미인, 힐튼) 넣거나 지역 이름으로 찾아보세요.</li>';return;}
  list.innerHTML=res.slice(0,40).map(function(r){
    var it=r.it,sec=r.hits.slice(0,4).map(function(i){return '<a href="'+it.u+'#'+it.s[i][0]+'">'+esc(it.s[i][1])+'</a>';}).join('');
    return '<li><a class="s-title" href="'+it.u+'">'+esc(it.t)+'</a><span class="s-meta">'+esc([it.k,it.r].filter(function(x,i,a){return x&&a.indexOf(x)===i;}).join(' · '))+'</span>'
      +'<p>'+esc(it.d)+'</p>'+(sec?'<p class="s-secs"><span>바로 가기</span>'+sec+'</p>':'')+'</li>';
  }).join('');
}
var q=new URLSearchParams(location.search).get('q')||'';
box.value=q;
fetch('/search.json').then(function(r){return r.json();}).then(function(d){data=d;run(box.value);});
form.addEventListener('submit',function(e){e.preventDefault();var v=box.value;history.replaceState(null,'',v?'?q='+encodeURIComponent(v):location.pathname);if(data)run(v);});
var timer;box.addEventListener('input',function(){clearTimeout(timer);timer=setTimeout(function(){if(data)run(box.value);},150);});
if(!q)box.focus();
})();
</script>"""


def build_404(metas):
    cards = "".join(card_html(metas[s]) for s in all_slugs()[:4])
    body = ('<h1>페이지를 찾을 수 없습니다</h1><p>주소가 바뀌었거나 없는 페이지입니다. 검색하거나 아래 글에서 다시 찾아보세요.</p>'
            + SEARCH_FORM.format(cls="psearch", ph="호텔 이름·지역으로 찾기") +
            f'<div class="cards">{cards}</div><p class="more"><a href="/">홈으로 가기 →</a></p>')
    (ROOT / "404.html").write_text(
        page(f"페이지를 찾을 수 없습니다 · {NAME}", "요청한 페이지를 찾을 수 없습니다.", URL + "/404.html",
             body, [ORG], noindex=True), "utf-8", newline="\n")


def static_pages():
    """Hand-written pages that get the shared header/footer/head only."""
    out = []
    for p in sorted(ROOT.glob("*/index.html")):
        slug = p.parent.name
        if slug in CFG["pages"] or any(r["id"] == slug and r.get("hub") for r in CFG["regions"]):
            continue
        if slug.startswith(("_", ".")) or slug == "images":
            continue
        if slug not in CFG.get("static", ["about"]):
            continue  # unregistered folder, e.g. a draft: leave it alone
        out.append(slug)
    return out


def upgrade_static(slug):
    path = ROOT / slug / "index.html"
    text = swap_chrome(fix_head(path.read_text("utf-8")))
    path.write_text(text, "utf-8", newline="\n")
    return first(r'dateModified":"(\d{4}-\d\d-\d\d)', text, TODAY)


# Hand-written pages the generator does not rebuild, but which must keep
# the GoatCounter tracking script.
KEEP_ANALYTICS = ("klook",)


def ensure_analytics(slug):
    path = ROOT / slug / "index.html"
    if not path.exists():
        return
    text = path.read_text("utf-8")
    if "data-goatcounter" in text or "</body>" not in text:
        return
    text = text.replace("</body>", GOAT + "\n</body>", 1)
    path.write_text(text, "utf-8", newline="\n")


def build_sitemap(metas, statics, en_rows=()):
    rows = [(URL + "/", TODAY)]
    rows += [(f'{URL}/{r["id"]}/', TODAY) for r in CFG["regions"] if r.get("hub")] + [(URL + "/latest/", TODAY)]
    rows += [(f"{URL}/{s}/", metas[s]["modified"]) for s in all_slugs()]
    rows += [(f"{URL}/{s}/", d) for s, d in statics.items()]
    rows += en_rows
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    xml += [f"<url><loc>{u}</loc><lastmod>{d}</lastmod></url>" for u, d in rows]
    xml.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(xml) + "\n", "utf-8", newline="\n")


def build_feed(metas):
    items = sorted(all_slugs(), key=lambda s: metas[s]["published"], reverse=True)

    def rfc822(d):
        dt = datetime.datetime.strptime(d, "%Y-%m-%d").replace(hour=9)
        return dt.strftime("%a, %d %b %Y %H:%M:%S +0900")
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">', "<channel>",
           f"<title>{esc(NAME)}</title>", f"<link>{URL}/</link>", f"<description>{esc(SITE['desc'])}</description>",
           "<language>ko</language>", f'<atom:link href="{URL}/feed.xml" rel="self" type="application/rss+xml"/>']
    for s in items:
        m = metas[s]
        out.append(f"<item><title>{esc(m['title'])}</title><link>{URL}/{s}/</link><guid>{URL}/{s}/</guid>"
                   f"<pubDate>{rfc822(m['published'])}</pubDate><description>{esc(m['desc'])}</description></item>")
    out += ["</channel>", "</rss>"]
    (ROOT / "feed.xml").write_text("\n".join(out) + "\n", "utf-8", newline="\n")


def build_llms(metas, en_lines=()):
    out = [f"# {NAME} ({SITE['alt']})", "",
           f"> {SITE['desc']}", "",
           "한국어로 쓴 일본 숙소 비교 사이트입니다. 글마다 객실 크기(㎡), 침대 폭(cm), 대욕장 유무, 조식 가격(엔), "
           "역까지 도보 시간, 체크인·체크아웃 시간을 호텔 공식 홈페이지에서 확인해 표로 정리하고, 확인 날짜와 출처 링크를 적습니다. "
           "직접 숙박한 후기가 아니라 공식 자료를 비교한 글입니다. 요금과 운영 시간은 바뀔 수 있으니 글에 적힌 확인 날짜를 함께 봐 주세요.", ""]
    for r in CFG["regions"]:
        out.append(f"## {r['name']}")
        out.append("")
        for g in r["groups"]:
            for s in g["pages"]:
                m = metas[s]
                out.append(f"- [{m['card']}]({URL}/{s}/): {m['desc']} (확인일 {m['modified']})")
        out.append("")
    out += en_lines
    out += ["## 사이트 정보", "", f"- [소개·작성 원칙]({URL}/about/): 자료 확인 방법, 제휴 링크 고지, 사진 사용 원칙",
            f"- [사이트맵]({URL}/sitemap.xml)", f"- [RSS]({URL}/feed.xml)", ""]
    (ROOT / "llms.txt").write_text("\n".join(out), "utf-8", newline="\n")


def main():
    infocard.draw_all()
    slugs = all_slugs()
    missing = [s for s in slugs if not (ROOT / s / "index.html").exists()]
    if missing:
        sys.exit(f"missing article folders: {missing}")
    unlisted = [s for s in CFG["pages"] if s not in slugs]
    if unlisted:
        sys.exit(f"in pages but not in any region group: {unlisted}")
    metas = {s: read_meta(s) for s in slugs}
    for s in slugs:
        upgrade_article(s, metas)
    statics = {s: upgrade_static(s) for s in static_pages()}
    for s in KEEP_ANALYTICS:
        ensure_analytics(s)
    build_home(metas)
    build_latest(metas)
    for r in CFG["regions"]:
        if r.get("hub"):
            build_hub(r, metas)
    build_404(metas)
    n_search = build_search(metas)
    en_rows, en_lines = en.build(sys.modules[__name__])
    build_sitemap(metas, statics, en_rows)
    build_feed(metas)
    build_llms(metas, en_lines)
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {URL}/sitemap.xml\n", "utf-8", newline="\n")
    print(f"search index: {n_search} articles")
    print(f"built {len(slugs)} articles, {len(statics)} static pages, hubs: "
          + ", ".join(r["id"] for r in CFG["regions"] if r.get("hub")))


if __name__ == "__main__":
    main()
