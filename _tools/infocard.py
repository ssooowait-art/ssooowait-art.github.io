"""Comparison cards inside articles (bar chart or small price table), in the site colours.

Data: _tools/infocards.json, one entry per picture in images/. build.py calls draw_all(), which
redraws only cards whose data changed. To add a card, add an entry and run build.py:
  bars:  "rows": [[name, note, shown text, number or null], ...]   null = "to be confirmed" style
  table: "head": [3 labels], "rows": [[name, note, value, value], ...]; "!" before a value = red
Size: 1200 wide; bars 210 + 96 per row high, table 274 + 92 per row high.
"""
import json
import pathlib

import og

ROOT = pathlib.Path(__file__).resolve().parent.parent
INK, LIME, OLIVE, PAPER = (19, 19, 19), (200, 241, 53), (63, 92, 0), (250, 250, 246)
MUTED, LINE, TRACK, RED = (92, 92, 87), (226, 226, 218), (232, 233, 223), (194, 65, 12)
VERSION = "card2|"
# Latin text uses Arial; Korean text needs Malgun Gothic
FONTS = {(False, True): "arialbd.ttf", (False, False): "arial.ttf",
         (True, True): "malgunbd.ttf", (True, False): "malgun.ttf"}


def _font(size, bold, korean):
    from PIL import ImageFont
    return ImageFont.truetype("C:\\Windows\\Fonts\\" + FONTS[(korean, bold)], size)


def _draw(card, out):
    from PIL import Image, ImageDraw
    rows, table = card["rows"], "head" in card
    ko = any("가" <= c <= "힣" for c in json.dumps(card, ensure_ascii=False))
    f = lambda size, bold=False: _font(size, bold, ko)
    h = 274 + 92 * len(rows) if table else 210 + 96 * len(rows)
    im = Image.new("RGB", (1200, h), PAPER)
    d = ImageDraw.Draw(im)

    def text(x, y, s, font, fill, width=None):
        if width and d.textlength(s, font=font) > width:
            raise SystemExit(f"infocard {out.name}: text too long: {s}")
        d.text((x, y), s, font=font, fill=fill, anchor="lm")

    d.rounded_rectangle([22, 40, 32, 80], radius=4, fill=LIME, outline=INK)  # the top right stays free for .ptag
    text(48, 60, card["title"], f(40, True), INK, 1104)
    text(48, 102, card["sub"], f(24), MUTED, 1104)
    if table:
        d.rounded_rectangle([40, 140, 1160, 194], radius=10, fill=INK)
        for x, s in zip((60, 520, 850), card["head"]):
            text(x, 167, s, f(25, True), LIME)
        y = 194
        for name, note, *vals in rows:
            text(60, y + 36, name, f(27, True), INK, 440)
            text(60, y + 68, note, f(20), MUTED, 440)
            for x, v in zip((520, 850), vals):
                text(x, y + 48, v.lstrip("!"), f(28, True), RED if v[0] == "!" else OLIVE)
            y += 92
            d.line([48, y, 1152, y], fill=LINE, width=2)
    else:
        top = max(r[3] or 0 for r in rows)
        y = 132
        for name, note, shown, value in rows:
            text(48, y + 32, name, f(28, True), INK, 575)
            text(48, y + 66, note, f(22), MUTED, 575)
            d.rounded_rectangle([640, y + 22, 1120, y + 62], radius=8, fill=TRACK)
            font, x, colour = f(24, True), 652, INK
            if value:
                end = 640 + round(480 * value / top)
                d.rounded_rectangle([640, y + 22, end, y + 62], radius=8, fill=INK)
                if 652 + d.textlength(shown, font=font) + 10 <= end:
                    colour = LIME
                else:  # bar shorter than its label: write the label beside it
                    x = end + 12
            text(x, y + 42, shown, font, colour)
            y += 96
            d.line([48, y, 1152, y], fill=LINE, width=2)
    text(48, h - 45, card["foot"], f(20), MUTED, 1104)
    im.save(out, "JPEG", quality=90, optimize=True, subsampling=0)


def draw_all():
    cards = json.loads((ROOT / "_tools" / "infocards.json").read_text("utf-8"))
    if not pathlib.Path("C:\\Windows\\Fonts\\arialbd.ttf").exists():
        return
    for name, card in cards.items():
        out = ROOT / "images" / name
        if og._stale(out, VERSION + json.dumps(card, ensure_ascii=False, sort_keys=True)):
            _draw(card, out)
