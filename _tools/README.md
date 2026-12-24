# Site tools

Static site for hotelyarr.com (GitHub Pages, repo root = site root).

- `pages.json`: site name, regions/groups, and one entry per article (card title, blurb, kind).
- `build.py`: run after any change. Upgrades every article in place (header, breadcrumb,
  table of contents, related articles, footer, JSON-LD) and regenerates `index.html`,
  hub pages, `404.html`, `sitemap.xml`, `feed.xml`, `llms.txt`, thumbnails and share cards.
- `hotels_fukuoka.json` + `derived.py`: comparison pages (finder, baths, bed width, breakfast).
  Update the JSON when a hotel fact changes, then run `derived.py` and `build.py`.
- `infocards.json` + `infocard.py`: comparison cards inside articles. Add an entry, run `build.py`.
  Colour rules for articles are in `DESIGN.md` ("Articles").
- `indexnow.py`: after a push is live, tells Bing and Naver which URLs changed.
  In Git Bash use `MSYS_NO_PATHCONV=1 py -I _tools/indexnow.py /slug/`.

New article: write `<slug>/index.html` like the others, add it to `pages.json`
(`pages` and a region group), run `py -I _tools/build.py`, commit everything it changed.
Never hand-edit generated files or the header/footer/breadcrumb/TOC/related blocks.

## One page per hotel

`py -I _tools/hotel_pages.py` writes a page for every hotel in `hotels_fukuoka.json` that has a `slug`
(27 pages) and keeps their `pages.json` entries (kind `hotel`, group "호텔별 정리") in step. Run it before
`build.py` whenever the hotel data or an area article changes. Keep slugs at 35 characters or fewer:
longer ones push the thumbnail path past the Windows limit. Hotels with `page` instead of `slug`
already have a hand-written article.

## English section (/en/)

`build.py` calls `en.py`, which writes every page under `/en/`. Don't hand-edit `/en/**/index.html`.
- New article: body in `en_src/<slug>.html`, entry in `en_pages.json` (`pages`), hotel links in `hotels`, map points in `en_geo.json`.
- Affiliate later: add `"aff": "<url>"` to a hotel in `en_pages.json`; buttons, `rel` and the disclosure follow.
- English pages stay out of the Korean home lists, search, RSS and related blocks. They are in `sitemap.xml` and `llms.txt`.
- Notify Bing only (Naver is not needed).
