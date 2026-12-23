# DESIGN.md: 호텔 야르 (hotelyarr.com)

Written 2026-12-23 from the existing style.css, when the home page was regrouped.
Read this before changing the home page, hub pages or style.css.

## Brief
- Offer: Korean guides to Japan hotels (Fukuoka first), with official-source facts in tables.
- Reader: Koreans planning a Fukuoka / Kyushu / Osaka trip who search for a hotel or an area.
- One action: open the right guide, then check prices through the Trip.com (3ha.in) button.
- Page kind: place (hotels). Photos and tables do the work; no 3D, no dark tech look.
- Home first screen: what the site is (one line), search box, category chips.
- Home order: hotel photo mosaic -> latest posts -> categories at a glance -> start here -> how we write.

## Palette (style.css :root, light / dark)
- Background #fbfaf7 / #111618, card #fff / #182024
- Text #1c2327 / #e9eef0, secondary #5d6a70 / #a3b0b5, lines #e4e1d8 / #2b363b
- Brand teal #0b5d6b (links, tags, headings marks); accent orange #c2410c (CTA buttons only)
- Never: violet, gradients beyond the card placeholder, a second accent

## Type
- System Korean stack (Apple SD Gothic Neo, Pretendard, Malgun Gothic), body 17px / 1.8
- Headings 800 weight, tight letter spacing; tags 12px 800

## Shape and spacing
- Content max width 1040px (articles 760px), same edges on every section
- Radius 12px cards and buttons, 999px chips and tags
- One card style (.card), one button style (.cta), one chip style (.chips / .catnav)

## Home and hubs (2026-12-23)
- Home: photo mosaic of 12 Fukuoka hotels (_tools/mosaic.py). Grey until hovered or focused, then in colour;
  the teal panel shows area, room, bath, breakfast. Click opens the article. Touch: first tap shows, second opens.
  It steps every 1.9s until touched; off with reduced motion. Credit link for every photo.
- Home: "최신 글" list of the 8 newest posts with dates, link to /latest/ (all posts by month).
- Home: one tile per category (region) with post count, its sub-groups as links, and "전체 보기".
- Every region has a hub page (/fukuoka/, /yufuin/, /kyushu/, /osaka/, /tips/, /news/) with a
  sub-group menu at the top; group headings have ids (#g1, #g2...).
- Article pages are not changed by this.

## Motion ("야르한" look, user asked 2026-12-23 for livelier colour and motion)
- Home hero: solid teal card with an orange circle and an orange highlight under "야르한".
- On load only: hero lines, latest rows and tiles slide up 10px and fade in (0.38s, 40ms stagger);
  the highlight swipes in once; the "오늘 새 글 N개" dot pings.
- Hover: tiles lift 3px, latest rows nudge right, links press to 0.96 on tap.
- Nothing animates on scroll; reduced motion turns all of it off.
- Orange is still for buttons and highlights only (CTA, 최신 글 chip, 오늘 labels, live badge, selected photo).

## Checks
- Widths 1440, 1024, 768, 390 (390 via device emulation); no sideways scroll; tap targets >= 44px.
