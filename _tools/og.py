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


def og_card(key, title, label, site_name, tagline):
    """Draw images/og/<key>.png and return its site path, or None."""
    big = _font(64)
    if big is None:
        return None
    from PIL import Image, ImageDraw
    out = ROOT / "images" / "og" / f"{key}.png"
    if _stale(out, "v3|" + title + "|" + label + "|" + site_name + "|" + tagline):
        im = Image.new("RGB", (1200, 630), BRAND)
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 1200, 14], fill=ACCENT)
        d.ellipse([880, 330, 1420, 870], fill=BRAND_DARK)
        d.ellipse([1010, -160, 1330, 160], fill=BRAND_DARK)
        x, y = 80, 96
        if label:
            f = _font(30)
            w = d.textlength(label, font=f)
            d.rounded_rectangle([x, y, x + w + 44, y + 54], radius=27, fill=ACCENT)
            d.text((x + 22, y + 8), label, font=f, fill=BRAND_DARK)
            y += 96
        size = 64
        lines = _wrap(d, title, big, 1040)
        while len(lines) > 4 and size > 44:
            size -= 6
            big = _font(size)
            lines = _wrap(d, title, big, 1040)
        for line in lines[:4]:
            d.text((x, y), line, font=big, fill=PAPER)
            y += int(size * 1.32)
        d.rounded_rectangle([x, 520, x + 46, 566], radius=11, fill=PAPER)
        d.rounded_rectangle([x + 10, 536, x + 36, 552], radius=4, fill=BRAND)
        d.ellipse([x + 12, 528, x + 22, 538], fill=ACCENT)
        d.text((x + 62, 518), site_name, font=_font(34), fill=PAPER)
        fs = _font(26)
        d.text((x + 62 + d.textlength(site_name, font=_font(34)) + 20, 526), "· " + tagline, font=fs, fill=(207, 207, 200))
        out.parent.mkdir(parents=True, exist_ok=True)
        im.save(out, "PNG", optimize=True)
    return f"/images/og/{out.name}"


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
        big, small = _black(220 * k), _black(42 * k)
        _tight(d, x - 8 * k, 228 * k, line1, big, PAPER, track)
        w = _tight(d, 0, -999, mark, big, PAPER, track)
        slab, ink = Image.new("L", im.size, 0), Image.new("L", im.size, 0)
        ImageDraw.Draw(slab).rounded_rectangle([x - 12 * k, 281 * k, x + w + 28 * k, 517 * k], radius=26 * k, fill=255)
        _tight(ImageDraw.Draw(ink), x + 8 * k, 482 * k, mark, big, 255, track)
        for mask, col in ((slab, ACCENT), (ink, BRAND)):  # the slab leans a little
            im.paste(col, (0, 0), mask.rotate(1.5, Image.BICUBIC, center=(x + w / 2, 399 * k)))
        _tight(d, x + w + 48 * k, 482 * k, rest, big, PAPER, track)
        d.rectangle([0, 546 * k, 1200 * k, 630 * k], fill=ACCENT)
        _tight(d, x, 603 * k, strip, small, BRAND, -.02)
        bx = 1144 * k - _tight(d, 0, -999, site_name, small, BRAND, -.02)
        _tight(d, bx, 603 * k, site_name, small, BRAND, -.02)
        _bed(d, bx - 68 * k, 570 * k, 1.3 * k, BRAND, PAPER)
        out.parent.mkdir(parents=True, exist_ok=True)
        im.resize((1200, 630), Image.LANCZOS).save(out, "PNG", optimize=True)
    return f"/images/og/{out.name}"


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
