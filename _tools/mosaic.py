"""Home page hotel photo mosaic: grey photos light up on hover and a panel shows the facts.

Facts come from hotels_fukuoka.json and photo credits from hotel_photos.json (photos used with the
bloggers' written permission; every photo keeps its credit and a link to the original post).
Pictures are images/mosaic/<slug>.jpg, longest side 640px. The letter is the grid area in style.css (.mz-g).
"""
import json
import pathlib
from html import escape

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
TILES = [
    ("A", "the-ritz-carlton-fukuoka"),
    ("B", "hotel-okura-fukuoka"),
    ("C", "canal-city-fukuoka-washington-hotel"),
    ("D", "the-gate-hotel-fukuoka"),
    ("E", "dormy-inn-premium-hakata-canal-city"),
    ("F", "the-blossom-hakata-premier"),
    ("G", "hakata-excel-hotel-tokyu"),
    ("H", "via-inn-hakataguchi-ekimae"),
    ("J", "hotel-monterey-la-soeur-fukuoka"),
    ("K", "candeo-hotels-fukuoka-tenjin"),
    ("L", "jr-kyushu-hotel-blossom-hakata-chuo"),
    ("M", "grand-hyatt-fukuoka"),
]
JS = """<script>(function(){var D=__DATA__,g=document.querySelector('.mz-g'),t=[].slice.call(g.querySelectorAll('.mz-t')),b=g.querySelector('.mz-b'),q=function(s){return g.querySelector(s)},cur=-1,tm;
function show(i){if(i===cur)return;cur=i;var d=D[i];t.forEach(function(e,k){e.classList.toggle('on',k===i)});
q('.mz-a').textContent=d.area;q('.mz-k').textContent=(i+1)+' / '+D.length;q('.mz-n').textContent=d.n;var l=q('dl');l.textContent='';
d.f.forEach(function(f){var x=document.createElement('dt'),y=document.createElement('dd');x.textContent=f[0];y.textContent=f[1];l.append(x,y)});
q('.mz-go').href=d.u;var c=q('.mz-c');c.href=d.s;c.textContent='사진: '+d.c+' ↗';b.classList.remove('sw');void b.offsetWidth;b.classList.add('sw')}
function stop(){clearInterval(tm);tm=0}
var still=matchMedia('(prefers-reduced-motion:reduce)').matches;show(0);
if(!still)setTimeout(function(){if(tm!==0)tm=setInterval(function(){if(!document.hidden)show((cur+1)%D.length)},1900)},900);
t.forEach(function(e,i){var touch=false,was;e.addEventListener('pointerdown',function(v){touch=v.pointerType!=='mouse';was=cur===i&&tm===0});
e.addEventListener('pointerenter',function(v){if(v.pointerType==='mouse'){stop();show(i)}});e.addEventListener('focus',function(){if(!touch){stop();show(i)}});
e.addEventListener('click',function(v){if(touch&&!was){v.preventDefault();stop();show(i)}})});
q('.mz-i').addEventListener('pointerenter',stop);q('.mz-i').addEventListener('pointerdown',stop)})()</script>"""


def html():
    photos = json.loads((HERE / "hotel_photos.json").read_text("utf-8"))
    src = json.loads((HERE / "hotels_fukuoka.json").read_text("utf-8"))
    facts = {h["slug"]: h for h in src["hotels"] if h.get("slug")}
    tiles, data, credits = [], [], []
    for i, (area, slug) in enumerate(TILES):
        p, h = photos[slug], facts[slug]
        w, hh = Image.open(HERE.parent / "images" / "mosaic" / f"{slug}.jpg").size
        name = escape(h["short"])
        rows = [["위치", h["walk"]], ["객실", h["dbl"] + (f" · 침대 {h['bed']}cm" if h.get("bed") else "")]]
        if h.get("bath"):
            rows.append(["욕장", h["bath"]])
        elif h.get("pool"):
            rows.append(["수영장", h["pool"]])
        if h.get("breakfast") is not None:
            rows.append(["조식", f"{h['breakfast']:,}엔" if h["breakfast"] else "숙박 요금에 포함"])
        data.append({"n": h["short"], "area": src["areas"][h["area"]]["name"], "f": rows,
                     "u": f"/{slug}/", "c": p["credit"], "s": p["source"]})
        tiles.append(f'<a class="mz-t" style="grid-area:{area};--i:{i}" href="/{slug}/" aria-label="{name} 글 보기">'
                     f'<img src="/images/mosaic/{slug}.jpg" alt="" width="{w}" height="{hh}" loading="lazy" decoding="async">'
                     f'<span>{name}</span></a>')
        credits.append(f'<a href="{escape(p["source"])}" target="_blank" rel="noopener">{name}: {escape(p["credit"])}</a>')
    js = JS.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    return (f'<section class="mz" aria-labelledby="h-mz"><h2 id="h-mz">사진으로 고르는 후쿠오카 호텔</h2>'
            '<p class="mz-sub">사진을 고르면 위치·객실·조식이 바로 나오고, 누르면 그 호텔 글로 갑니다.</p>\n'
            f'<div class="mz-g">{"".join(tiles)}<div class="mz-i"><div class="mz-top"><span class="mz-a"></span><span class="mz-k"></span></div>'
            '<div class="mz-b"><p class="mz-n"></p><dl></dl><a class="mz-go" href="/fukuoka/">글 보기 →</a>'
            '<a class="mz-c" target="_blank" rel="noopener"></a></div></div></div>\n'
            f'<details class="mz-cr"><summary>사진 출처 {len(TILES)}곳 (허락받아 사용)</summary>{"".join(credits)}</details>{js}</section>')
