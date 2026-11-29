# Site tools

Static site for hotelyarr.com (GitHub Pages, repo root = site root).

- `pages.json`: site name, regions/groups, and one entry per article (card title, blurb, kind).
- `build.py`: run after any change. Upgrades every article in place (header, breadcrumb,
  table of contents, related articles, footer, JSON-LD) and regenerates `index.html`,
  hub pages, `404.html`, `sitemap.xml`, `feed.xml`, `llms.txt`, thumbnails and share cards.
- `hotels_fukuoka.json` + `derived.py`: comparison pages (finder, baths, bed width, breakfast).
  Update the JSON when a hotel fact changes, then run `derived.py` and `build.py`.
- `indexnow.py`: after a push is live, tells Bing and Naver which URLs changed.
  In Git Bash use `MSYS_NO_PATHCONV=1 py -I _tools/indexnow.py /slug/`.

New article: write `<slug>/index.html` like the others, add it to `pages.json`
(`pages` and a region group), run `py -I _tools/build.py`, commit everything it changed.
Never hand-edit generated files or the header/footer/breadcrumb/TOC/related blocks.
