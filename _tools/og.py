"""Share images (1200x630) and small badge thumbnails drawn with text only.

Used for pages that have no photo of their own (home, hubs, comparison pages),
so no photo licence is involved. Needs Pillow and a Korean font; if either is
missing the functions return None and the caller keeps the photo it had.
"""
import hashlib
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = [r"C:\Windows\Fonts\malgunbd.ttf", "/System/Library/Fonts/AppleSDGothicNeo.ttc",
         "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"]
BRAND, BRAND_DARK, ACCENT, PAPER = (19, 19, 19), (38, 40, 32), (200, 241, 53), (250, 250, 246)


def _font(size):
    try:
        from PIL import ImageFont
    except ImportError:
        return None
    for f in FONTS:
        if pathlib.Path(f).exists():
            return ImageFont.truetype(f, size)
    return None


def _wrap(draw, text, font, width):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def _stale(out, signature):
    """True when the file must be redrawn (missing, or drawn from other text)."""
    import json
    cache_file = ROOT / "_tools" / "ogcache.json"
    cache = json.loads(cache_file.read_text("utf-8")) if cache_file.exists() else {}
    sig = hashlib.sha1(signature.encode("utf-8")).hexdigest()
    if out.exists() and cache.get(out.name) == sig:
        return False
    cache[out.name] = sig
    cache_file.write_text(json.dumps(cache, indent=1, sort_keys=True) + "\n", "utf-8", newline="\n")
    return True


def _black(size):
    """Heaviest Korean weight for display type (Noto Sans KR, OFL), else the bold font."""
    from PIL import ImageFont
    f = pathlib.Path(r"C:\Windows\Fonts\NotoSansKR-VF.ttf")
    if f.exists():
        font = ImageFont.truetype(str(f), size)
        font.set_variation_by_axes([900])
        return font
    return _font(size)


def _tight(draw, x, base, text, font, fill, track):
    """Draw text on a baseline with letter spacing track (em); return the end x."""
    for ch in text:
        draw.text((x, base), ch, font=font, fill=fill, anchor="ls")
        x += draw.textlength(ch, font=font) + track * font.size
    return x - track * font.size


def _bed(d, x, y, s, frame, dot):
    """The logo's bed, s px per favicon unit; (x, y) is the head post's top left."""
    r = lambda a, b, c, e, k, col: d.rounded_rectangle([x + a * s, y + b * s, x + c * s, y + e * s], radius=k * s, fill=col)
    r(0, 0, 8, 28, 3, frame)
    r(0, 12, 40, 23, 0, frame)
    r(24, 12, 40, 28, 5, frame)
    r(32, 20, 40, 28, 0, frame)
    r(0, 20, 8, 28, 0, frame)
    d.ellipse([x + 11 * s, y, x + 21 * s, y + 10 * s], fill=dot)


def home_card(key, line1, mark, rest, strip, site_name):
    """Share image of the home page: huge two-line title, one word on a lime slab, lime strip below.

    The top right stays empty: Threads puts its close button there.
    """
    if _font(10) is None:
        return None
    from PIL import Image, ImageDraw
    out = ROOT / "images" / "og" / f"{key}.png"
    if _stale(out, "|".join(["home1", line1, mark, rest, strip, site_name])):
        k = 2  # drawn at double size, then reduced for smooth edges
        im = Image.new("RGB", (1200 * k, 630 * k), BRAND)
        d = ImageDraw.Draw(im)
        x, track = 56 * k, -.05
        big = _black(220 * k)
        _tight(d, x - 8 * k, 228 * k, line1, big, PAPER, track)
        w = _tight(d, 0, -999, mark, big, PAPER, track)
        slab, ink = Image.new("L", im.size, 0), Image.new("L", im.size, 0)
        ImageDraw.Draw(slab).rounded_rectangle([x - 12 * k, 281 * k, x + w + 28 * k, 517 * k], radius=26 * k, fill=255)
        _tight(ImageDraw.Draw(ink), x + 8 * k, 482 * k, mark, big, 255, track)
        for mask, col in ((slab, ACCENT), (ink, BRAND)):  # the slab leans a little
            im.paste(col, (0, 0), mask.rotate(1.5, Image.BICUBIC, center=(x + w / 2, 399 * k)))
        _tight(d, x + w + 48 * k, 482 * k, rest, big, PAPER, track)
        _strip(d, k, strip, site_name)
        out.parent.mkdir(parents=True, exist_ok=True)
        im.resize((1200, 630), Image.LANCZOS).save(out, "PNG", optimize=True)
    return f"/images/og/{out.name}"


def _strip(d, k, text, site_name):
    """Lime band along the bottom: text on the left, the site name with its bed on the right."""
    small = _black(42 * k)
    d.rectangle([0, 546 * k, 1200 * k, 630 * k], fill=ACCENT)
    _tight(d, 56 * k, 603 * k, text, small, BRAND, -.02)
    x = 1144 * k - _tight(d, 0, -999, site_name, small, BRAND, -.02)
    _tight(d, x, 603 * k, site_name, small, BRAND, -.02)
    _bed(d, x - 68 * k, 570 * k, 1.3 * k, BRAND, PAPER)


def _fit(d, title, width, height, track):
    """Best line breaks for a title: the largest type, avoiding a short last line. Returns (lines, size)."""
    import itertools
    import re
    # keep "3월 13일" and one-letter words ("더 리츠칼튼") together
    title = re.sub(r"(\d월) (?=\d+(~\d+)?일)|(?<!\S)([가-힣+]) ", lambda m: m.group(0)[:-1] + "\u00a0", title)
    words, ref, best = title.split(" "), _black(100), None
    for n in range(1, min(4, len(words)) + 1):
        for cuts in itertools.combinations(range(1, len(words)), n - 1):
            ends = [0, *cuts, len(words)]
            lines = [" ".join(words[i:j]).replace("\u00a0", " ") for i, j in zip(ends, ends[1:])]
            w = [_tight(d, 0, -999, t, ref, PAPER, track) for t in lines]
            size = min(150, 100 * width / max(w), height / (n * 1.18))
            score = size * (.75 if n > 1 and w[-1] < .4 * max(w) else 1) - (max(w) - min(w)) / max(w)
            if best is None or score > best[0]:
                best = (score, lines, int(size))
    return best[1:]


def og_card(key, title, strip, site_name):
    """Draw images/og/<key>.png (title as large as fits, last line lime) and return its site path, or None.

    The path ends in ?v=N so that link previews fetch the picture again after a redesign.
    """
    if _font(10) is None:
        return None
    from PIL import Image, ImageDraw
    out = ROOT / "images" / "og" / f"{key}.png"
    if _stale(out, "v4b|" + title + "|" + strip + "|" + site_name):
        k, track = 2, -.04
        im = Image.new("RGB", (1200 * k, 630 * k), BRAND)
        d = ImageDraw.Draw(im)
        lines, size = _fit(d, title, 1088, 440, track)
        big, step = _black(size * k), size * 1.18
        top = (546 - len(lines) * step) / 2
        for i, line in enumerate(lines):
            last = len(lines) > 1 and i == len(lines) - 1
            _tight(d, 56 * k, (top + (i + .88) * step) * k, line, big, ACCENT if last else PAPER, track)
        _strip(d, k, strip, site_name)
        out.parent.mkdir(parents=True, exist_ok=True)
        im.resize((1200, 630), Image.LANCZOS).save(out, "PNG", optimize=True)
    return f"/images/og/{out.name}?v=4"


def badge_thumb(key, badge):
    """Draw images/thumb/badge-<key>.png (480x270) and return (path, w, h), or None."""
    f = _font(46)
    if f is None:
        return None
    from PIL import Image, ImageDraw
    out = ROOT / "images" / "thumb" / f"badge-{key}.png"
    if _stale(out, "v3|" + badge):
        im = Image.new("RGB", (480, 270), BRAND)
        d = ImageDraw.Draw(im)
        d.ellipse([300, 120, 600, 420], fill=BRAND_DARK)
        d.ellipse([-80, -120, 140, 100], fill=BRAND_DARK)
        lines = _wrap(d, badge, f, 400)
        y = 135 - len(lines) * 30
        for line in lines:
            w = d.textlength(line, font=f)
            d.text(((480 - w) / 2, y), line, font=f, fill=PAPER)
            y += 60
        d.rectangle([200, y + 8, 280, y + 14], fill=ACCENT)
        out.parent.mkdir(parents=True, exist_ok=True)
        im.save(out, "PNG", optimize=True)
    return (f"/images/thumb/{out.name}", 480, 270)
