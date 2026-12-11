"""English section (/en/). Called by build.py; not meant to be run alone.

en_pages.json       hubs (Seoul, Busan), article registry and hotel booking links
en_src/<slug>.html  article body in English, from the top table down to the sources
en_geo.json         hotel and station coordinates for the maps

Body tokens: {{book:key|label}} = button, {{site:key|label}} = text link, {{map:id}} = map.
Booking links live in one place ("hotels" in en_pages.json). To switch a hotel to an
affiliate link later, add "aff": "<url>" there: every button changes, gets
rel="sponsored nofollow", and the disclosure line appears by itself.
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
T = ROOT / "_tools"
esc = html.escape
NAME = "Hotel Yarr"
CSS_VER = "1"
DISCLOSURE = ("Some links on this page are affiliate links. If you book through them, "
              "Hotel Yarr may receive a commission at no extra cost to you.")


def _json(name, default):
    p = T / name
    return json.loads(p.read_text("utf-8")) if p.exists() else default


CFG = _json("en_pages.json", {"hubs": [], "pages": {}, "hotels": {}})


def _date(iso):
    y, m, d = map(int, iso.split("-"))
    return ("January February March April May June July August September October November December".split()[m - 1]
            + f" {d}, {y}")


def _abs(b, path):
    return f"{b.URL}{path}"


def _org(b):
    return {"@type": "Organization", "@id": b.URL + "/#org", "name": NAME, "alternateName": b.NAME, "url": b.URL + "/"}


def _header():
    links = "".join(f'<a href="/en/{h["id"]}/">{esc(h["name"])}</a>' for h in CFG["hubs"])
    return ('<a class="skip" href="#main">Skip to content</a><header class="site"><div class="wrap">'
            f'<a class="brand" href="/en/">{NAME}</a><nav aria-label="Main menu">{links}'
            '<a href="/en/#how">How we check</a><a href="/" lang="ko" hreflang="ko">한국어</a></nav></div></header>')


def _footer(has_aff):
    hubs = "".join(f'<a href="/en/{h["id"]}/">{esc(h["name"])} hotels</a>' for h in CFG["hubs"])
    aff = f"<p>{DISCLOSURE}</p>" if has_aff else ""
    return ('<footer class="site"><div class="wrap">'
            f"<p><strong>{NAME}</strong> · Hotel guides to Seoul and Busan for visitors, checked against the hotels' own "
            f'Korean and English pages.</p>{aff}<p class="foot-links"><a href="/en/">English home</a>{hubs}'
            '<a href="/en/#how">How we check</a><a href="/sitemap.xml">Sitemap</a></p></div></footer>')


def _crumbs(b, items):
    parts = []
    for i, (n, path) in enumerate(items):
        parts.append(f'<a href="{path}">{esc(n)}</a>' if i < len(items) - 1
                     else f'<span aria-current="page">{esc(n)}</span>')
    nav = '<nav class="crumbs" aria-label="Breadcrumb">' + '<span class="sep">›</span>'.join(parts) + "</nav>"
    return nav, b.crumbs_ld([(n, _abs(b, p)) for n, p in items])


def _page(b, path, title, desc, body, graph, og_image, og_type="website"):
    url = _abs(b, path)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="en_US">
<meta property="og:image" content="{og_image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<meta name="theme-color" content="#0b5d6b">
<meta name="robots" content="max-image-preview:large">
<link rel="stylesheet" href="/style.css?v={b.CSS_VER}">
<link rel="stylesheet" href="/en/en.css?v={CSS_VER}">
{b.ld_script(graph)}
</head>
<body>
{_header()}
<main id="main">
{body}
</main>
{_footer('rel="sponsored' in body)}
{b.GOAT}
</body>
</html>
"""


def _write(path, text):
    out = ROOT / path.strip("/").replace("/", "\\" if "\\" in str(ROOT) else "/") / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, "utf-8", newline="\n")


def _path(slug):
    return f'/en/{CFG["pages"][slug]["hub"]}/{slug}/'


def _img(b, conf):
    return f'{b.URL}/images/{conf["image"]}'


def _card(b, slug):
    c = CFG["pages"][slug]
    t = b.thumb_for(_img(b, c))
    img = (f'<img src="{t[0]}" width="{t[1]}" height="{t[2]}" alt="" loading="lazy" decoding="async">'
           if t else '<span class="noimg" aria-hidden="true"></span>')
    return (f'<a class="card" href="{_path(slug)}">{img}<span class="card-body"><em class="tag">{esc(c["tag"])}</em>'
            f'<strong>{esc(c["card"])}</strong><span>{esc(c["blurb"])}</span></span></a>')


def _link(key, label, cls):
    h = CFG["hotels"][key]
    url, rel = (h["aff"], "sponsored nofollow noopener") if h.get("aff") else (h["url"], "noopener")
    c = f' class="{cls}"' if cls else ""
    return f'<a{c} href="{esc(url)}" rel="{rel}" target="_blank">{label}</a>'


def _map(mid):
    """maps.py draws with Korean wording; feed it English names and translate the few fixed phrases."""
    import maps
    geo = _json("en_geo.json", {})[mid]
    maps.GEO["regions"][mid] = geo["region"]
    maps.HT.update(geo["hotels"])
    fig = maps.figure([(k, v["label"]) for k, v in geo["hotels"].items()], region=mid, frame=geo.get("frame"),
                      minspan=geo.get("minspan", 500), lead=geo["caption"])
    maps.use("fukuoka")
    for a, z in ((" 위치 지도", " on a map"), (" · 걸어서 약 6~7분", " · 6–7 min walk"), (" · 걸어서 1~2분", " · 1–2 min walk"),
                 (" · 걸어서 약 3분", " · 3 min walk"), (" · 걸어서 약 13분", " · 13 min walk"), (" · 걸어서 약 25분", " · 25 min walk"),
                 (" 거리는 역 가운데까지의 직선거리라서 실제로 걷는 길은 더 깁니다. 지도 자료 © ",
                  " Distances are straight lines to the middle of the station, so the walk is longer. Map data © "),
                 ("</a> 기여자.", "</a> contributors.")):
        fig = fig.replace(a, z)
    return re.sub(r"약 (?=\d)", "about ", fig)


def _toc(body):
    n, heads = 0, []

    def h2(m):
        nonlocal n
        attrs, inner = m.group(1), m.group(2)
        idm = re.search(r'id="([^"]+)"', attrs)
        if not idm:
            n += 1
        hid = idm.group(1) if idm else f"s{n}"
        heads.append((hid, re.sub(r"\s+", " ", re.sub(r"<small>.*?</small>|<[^>]+>", "", inner)).strip()))
        return f'<h2 id="{hid}"{re.sub(r" id=.[^ ]*", "", attrs)}>{inner}</h2>'
    body = re.sub(r"<h2([^>]*)>(.*?)</h2>", h2, body, flags=re.S)
    lis = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in heads)
    toc = (f'<nav class="toc" aria-label="Contents"><details open><summary>Contents <span class="toc-n">{len(heads)} sections</span>'
           f'</summary><ul>{lis}</ul></details><script>if(matchMedia("(max-width:560px)").matches)'
           'document.currentScript.previousElementSibling.open=false</script></nav>\n')
    i = body.find("<h2")
    return body[:i] + toc + body[i:]


def _faq(body):
    m = re.search(r'<h2 id="faq">.*?</h2>(.*?)(?=<h2|\Z)', body, re.S)
    if not m:
        return None

    def plain(s):
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()
    qa = re.findall(r"<h3>(.*?)</h3>\s*<p>(.*?)</p>", m.group(1), re.S)
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in qa]}


def _imgs(body):
    first = True

    def one(m):
        nonlocal first
        tag = re.sub(r'\s(loading|decoding|fetchpriority)="[^"]*"', "", m.group(0))
        extra = ' fetchpriority="high" decoding="async"' if first else ' loading="lazy" decoding="async"'
        first = False
        return tag[:-1] + extra + ">"
    return re.sub(r"<img[^>]*>", one, body)


def _article(b, slug):
    c = CFG["pages"][slug]
    hub = next(h for h in CFG["hubs"] if h["id"] == c["hub"])
    body = (T / "en_src" / f"{slug}.html").read_text("utf-8").strip()
    body = re.sub(r"\{\{book:([\w-]+)\|(.*?)\}\}", lambda m: _link(m.group(1), m.group(2), "cta"), body)
    body = re.sub(r"\{\{site:([\w-]+)\|(.*?)\}\}", lambda m: _link(m.group(1), m.group(2), ""), body)
    body = re.sub(r"\{\{map:(\w+)\}\}", lambda m: _map(m.group(1)), body)
    body = re.sub(r"<!--(?!/?map).*?-->\n?", "", body, flags=re.S)
    body = _imgs(_toc(body))
    crumbs, crumbs_ld = _crumbs(b, [("Home", "/en/"), (hub["name"], f'/en/{hub["id"]}/'), (c["card"], _path(slug))])
    p, m = c["published"], c["modified"]
    byline = (f'<p class="meta byline">By <a href="/en/#how">{NAME}</a> · Published <time datetime="{p}">{_date(p)}</time>'
              f' · Facts checked <time datetime="{m}">{_date(m)}</time></p>')
    disc = f'<p class="disclosure">{DISCLOSURE}</p>\n' if 'rel="sponsored' in body else ""
    others = [s for s in CFG["pages"] if s != slug and CFG["pages"][s]["hub"] == c["hub"]]
    others += [s for s in CFG["pages"] if s != slug and s not in others]
    rel = ""
    if others:
        rel = ('<!--related--><aside class="related" aria-label="Related guides"><h2 id="related">Related guides</h2><div class="cards">'
               + "".join(_card(b, s) for s in others[:3])
               + f'</div><p class="more"><a href="/en/{hub["id"]}/">All {esc(hub["name"])} hotel guides →</a></p></aside><!--/related-->\n')
    graph = [{"@type": "Article", "headline": c["h1"], "image": [_img(b, c)], "datePublished": p, "dateModified": m,
              "inLanguage": "en", "mainEntityOfPage": _abs(b, _path(slug)), "description": c["desc"],
              "author": {"@type": "Organization", "name": NAME, "url": b.URL + "/en/"}, "publisher": {"@id": b.URL + "/#org"},
              "isPartOf": {"@type": "WebSite", "name": NAME, "url": b.URL + "/en/"},
              "about": {"@type": "Place", "name": c["place"]}}]
    faq = _faq(body)
    graph += ([faq] if faq else []) + [crumbs_ld, _org(b)]
    text = f'{crumbs}\n<article>\n{disc}<h1>{esc(c["h1"])}</h1>\n{byline}\n\n{body}\n\n{rel}</article>'
    _write(_path(slug), _page(b, _path(slug), c["title"], c["desc"], text, graph, _img(b, c), "article"))


def _list_ld(b, slugs):
    return {"@type": "ItemList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": CFG["pages"][s]["card"], "url": _abs(b, _path(s))}
        for i, s in enumerate(slugs)]}


def _hub(b, hub):
    path = f'/en/{hub["id"]}/'
    slugs = [s for s, c in CFG["pages"].items() if c["hub"] == hub["id"]]
    crumbs, cl = _crumbs(b, [("Home", "/en/"), (hub["name"], path)])
    body = (f'{crumbs}\n<h1>{esc(hub["h1"])}</h1>\n<p class="summary">{esc(hub["lead"])}</p>\n'
            f'<h2>Hotel guides</h2><div class="cards">' + "".join(_card(b, s) for s in slugs) + "</div>\n" + hub["body"])
    graph = [{"@type": "CollectionPage", "name": hub["title"], "description": hub["desc"], "url": _abs(b, path),
              "inLanguage": "en", "about": {"@type": "Place", "name": hub["name"]},
              "isPartOf": {"@type": "WebSite", "name": NAME, "url": b.URL + "/en/"}}, _list_ld(b, slugs), cl, _org(b)]
    card = b.og.og_card(f'en-{hub["id"]}', hub["h1"], hub["name"], NAME, CFG["tagline"])
    _write(path, _page(b, path, hub["title"], hub["desc"], body, graph, b.URL + card if card else _img(b, CFG["pages"][slugs[0]])))


def _home(b):
    c = CFG["home"]
    newest = sorted(CFG["pages"], key=lambda s: CFG["pages"][s]["published"], reverse=True)
    secs = "".join(
        f'<section class="region" id="{h["id"]}"><h2>{esc(h["name"])}</h2><p class="lead">{esc(h["lead"])}</p><div class="cards">'
        + "".join(_card(b, s) for s in newest if CFG["pages"][s]["hub"] == h["id"])
        + f'</div><p class="more"><a href="/en/{h["id"]}/">{esc(h["name"])} hotel guides →</a></p></section>\n' for h in CFG["hubs"])
    body = (f'<section class="hero">\n<h1>{esc(c["h1"])}</h1>\n<p>{esc(c["lead"])}</p>\n</section>\n{secs}'
            f'<section class="principles" id="how">\n{c["how"]}\n</section>')
    graph = [{"@type": "WebSite", "@id": b.URL + "/en/#website", "name": NAME, "url": b.URL + "/en/", "description": c["desc"],
              "inLanguage": "en", "publisher": {"@id": b.URL + "/#org"}}, _org(b), _list_ld(b, newest)]
    card = b.og.og_card("en-home", c["h1"], "Seoul · Busan", NAME, CFG["tagline"])
    _write("/en/", _page(b, "/en/", c["title"], c["desc"], body, graph, b.URL + card if card else _img(b, CFG["pages"][newest[0]])))


def build(b):
    """Write every /en/ page. Returns sitemap rows [(url, lastmod)] and llms.txt lines."""
    if not CFG["pages"]:
        return [], []
    for slug in CFG["pages"]:
        _article(b, slug)
    for hub in CFG["hubs"]:
        _hub(b, hub)
    _home(b)
    newest = max(c["modified"] for c in CFG["pages"].values())
    rows = [(b.URL + "/en/", newest)] + [(f'{b.URL}/en/{h["id"]}/', newest) for h in CFG["hubs"]]
    rows += [(_abs(b, _path(s)), c["modified"]) for s, c in CFG["pages"].items()]
    lines = ["## English: hotels in Seoul and Busan, South Korea", ""]
    lines += [f'- [{c["card"]}]({_abs(b, _path(s))}): {c["desc"]} (facts checked {c["modified"]})' for s, c in CFG["pages"].items()]
    return rows, lines + [""]
