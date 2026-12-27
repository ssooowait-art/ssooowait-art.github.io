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

## Palette (style.css :root, light / dark), chosen by the user 2026-12-23: black + lime
- Background #fafaf6 / #10110e, card #fff / #1a1b17
- Text #131313 / #efefe8, secondary #5c5c57 / #abaca2, lines #e2e2da / #33352d
- Lime #c8f135 (--lime): surfaces only, always with #131313 text. Never lime text on a light background.
- Links, tags, heading marks: #3f5c00 / #c8f135. Booking buttons: black with lime text / lime with black text.
- Map pins stay orange (--pin #c2410c / #ff8a4c): map notes call them "주황 점".
- Share images and badges (og.py) and favicon use the same black and lime.
- Never: violet, gradients, a second accent

## Type
- System Korean stack (Apple SD Gothic Neo, Pretendard, Malgun Gothic), body 17px / 1.8
- Headings 800 weight, tight letter spacing; tags 12px 800

## Shape and spacing
- Content max width 1040px (articles 760px), same edges on every section
- Radius 12px cards and buttons, 999px chips and tags
- One card style (.card), one button style (.cta), one chip style (.chips / .catnav)

## Home and hubs (2026-12-23)
- Home: photo mosaic of 12 Fukuoka hotels (_tools/mosaic.py). Grey until hovered or focused, then in colour;
  the lime panel shows area, room, bath, breakfast. Click opens the article. Touch: first tap shows, second opens.
  It steps every 1.9s until touched; off with reduced motion. Credit link for every photo.
- Home: "최신 글" list of the 8 newest posts with dates, link to /latest/ (all posts by month).
- Home: one tile per category (region) with post count, its sub-groups as links, and "전체 보기".
- Every region has a hub page (/fukuoka/, /yufuin/, /kyushu/, /osaka/, /tips/, /news/) with a
  sub-group menu at the top; group headings have ids (#g1, #g2...).
- Article pages are not changed by this.

## Articles (기사): same black + lime, checked 2026-12-24
- Never write a colour in an article: no inline hex, no <style>, no colour in style="". Use the classes
  (.summary, .disclosure, .cta, table, .strip, .ptag); style.css gives them light and dark colours.
- theme-color is reset to #131313 by build.py on every page, whatever the article was copied from.
- Comparison cards (images/en-*-card.jpg): never draw them by hand. Add an entry to _tools/infocards.json and
  run build.py; infocard.py draws black bars with lime text, or a table with a black header.
- Hand-drawn SVG charts (images/*.svg): white card, text #131313, notes #5c5c57, grid #e2e2da,
  first series #131313, second #3f5c00 with #c8f135 fill, one reference line #c2410c.
- On light backgrounds lime is a fill, never text or a thin line. Numbers in tables: #3f5c00.
- Orange #c2410c only for map pins, reference lines and "above budget" numbers that the note calls red.
- Photos and official-site captures keep their own colours.

## Motion ("야르한" look, user asked 2026-12-23 for livelier colour and motion)
- Home hero: black card with a lime circle and a lime highlight under "야르한".
- On load only: hero lines, latest rows and tiles slide up 10px and fade in (0.38s, 40ms stagger);
  the highlight swipes in once; the "오늘 새 글 N개" dot pings.
- Hover: tiles lift 3px, latest rows nudge right, links press to 0.96 on tap.
- Nothing animates on scroll; reduced motion turns all of it off.
- Lime is for highlights only (hero, 최신 글 chip, live badge, photo info panel).

## Checks
- Widths 1440, 1024, 768, 390 (390 via device emulation); no sideways scroll; tap targets >= 44px.
- Share images (images/og/*.png, og.py): drawn by build.py from "card" (huge title, last line lime) and "badge" (lime strip).
  Never draw them by hand. After a redesign raise ?v=N in og_card, or the file name for home, so previews refetch.
