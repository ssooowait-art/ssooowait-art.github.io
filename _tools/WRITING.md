# How to write an article for 호텔 야르 (hotelyarr.com)

The site compares Japanese hotels and transport for Korean travelers. Articles are in Korean.
Every fact comes from an official page (hotel, railway, bus company, city). We do not stay at
the hotels, and each article says so.

## File

Write one file: `<slug>/index.html` (slug in lowercase English with hyphens).
Do not edit any other file. Do not run git. The site owner runs the build, which adds the
header menu, breadcrumb, table of contents, related articles, footer and extra JSON-LD.

Use exactly this skeleton (replace the parts in braces):

```html
<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{제목: 핵심 키워드 + 구체적 숫자 (2026)}</title>
<meta name="description" content="{120~160자. 글에서 답하는 내용과 핵심 숫자}">
<link rel="canonical" href="https://hotelyarr.com/{slug}/">
<meta property="og:type" content="article">
<meta property="og:site_name" content="호텔 야르">
<meta property="og:title" content="{짧은 제목}">
<meta property="og:description" content="{한 문장}">
<meta property="og:url" content="https://hotelyarr.com/{slug}/">
<meta property="og:locale" content="ko_KR">
<meta property="og:image" content="https://hotelyarr.com/images/hakata-exit-square.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/style.css">
<script type="application/ld+json">
{"@context":"https://schema.org","@graph":[
{"@type":"Article","headline":"{title}","datePublished":"2026-11-30","dateModified":"2026-11-30","inLanguage":"ko","mainEntityOfPage":"https://hotelyarr.com/{slug}/","author":{"@type":"Organization","name":"호텔 야르"}},
{"@type":"FAQPage","mainEntity":[
{"@type":"Question","name":"{질문}","acceptedAnswer":{"@type":"Answer","text":"{답}"}}
]}
]}
</script>
</head>
<body>
<header class="site"><a href="/">호텔 야르</a></header>
<main>
<article>
<p class="disclosure">세시간전 크리에이터 활동을 통해 수익이 발생하는 링크가 포함되어 있습니다. 해당 링크를 통해 상품을 구매할 경우 수수료가 지급됩니다.</p>

<h1>{제목, 연도 없이}</h1>
<p class="meta">2026년 11월 30일 작성 · 정보 확인일 2026년 11월 30일</p>

<p class="summary"><strong>{결론 한두 문장: 누구에게 무엇이 맞는지, 핵심 숫자 포함}</strong> {보충 한 문장}</p>

<p>직접 이용한 후기가 아니라 {각 회사·호텔} 공식 홈페이지를 확인해 정리한 글입니다. 공식 정보를 확인하지 못한 항목은 따로 적었습니다.</p>

<h2>한눈에 비교</h2>
<div class="table-wrap"><table>
<thead><tr><th>…</th></tr></thead>
<tbody><tr><td>…</td></tr></tbody>
</table></div>
<p class="meta">{표의 기준 설명}</p>

<h2>…</h2>
…
<a class="cta" href="https://3ha.in/r/NNNNNN" rel="sponsored nofollow noopener" target="_blank">트립닷컴에서 {호텔 이름} 요금 확인하기</a>

<h2>자주 묻는 질문</h2>
<h3>{질문}</h3>
<p>{답}</p>

<h2>확인한 자료</h2>
<ul>
<li>{기관}: <a href="{공식 URL}" rel="noopener">{페이지 이름}</a></li>
</ul>
<p class="meta">요금·시간표는 바뀔 수 있습니다. 출발 전에 공식 페이지에서 최신 정보를 확인하세요.</p>
</article>
</main>
<footer class="site">호텔 야르</footer>
<script data-goatcounter="https://hakata-note.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
</body>
</html>
```

The FAQ section in the body and the FAQPage JSON-LD must contain the same 3–5 questions and answers.
Leave the disclosure paragraph out only if the article has no `3ha.in` link at all.

## Content rules

- **Verify every number on an official page** fetched today: fares, times, frequencies, room size (㎡),
  bed width (cm), bath hours, breakfast price, check-in/out. Put each page in "확인한 자료".
- If an official page does not give a number, write "공식 페이지에서 확인하지 못함" or say which
  booking site the number came from. Never invent or estimate a number.
- Note anything a traveler must know before booking: closures, renovation, price rises with dates,
  reservation-only trains, last departures.
- No colours in the article (no hex, no `<style>`); `style.css` does it. See "Articles" in `DESIGN.md`.
- No photos, no `<img>`, no `<figure>`. No copied text from other sites.
- Start with the answer. Each `<h2>` section should make sense on its own.
- Plain Korean in 합니다체, short sentences, concrete numbers, no hype words (최고의, 완벽한, 꿀팁).
  Write prices as "3,250엔", times as "약 2시간 20분", and name the station exit or bus bay.
- 1,800–3,000 Korean characters of body text, one comparison table near the top, and
  "목적별로 고르기" or "이런 분께" guidance.
- Internal links: link to related articles with root-relative URLs such as `/fukuoka-where-to-stay/`.
  Existing articles: `/fukuoka/`, `/fukuoka-where-to-stay/`, `/fukuoka-hotel-finder/`,
  `/hakata-station-hakataguchi-hotels/`, `/hakata-station-chikushiguchi-hotels/`, `/fukuoka-tenjin-hotels/`,
  `/fukuoka-nakasu-canal-city-hotels/`, `/fukuoka-hotels-with-public-bath/`, `/fukuoka-hotel-bed-width/`,
  `/fukuoka-hotel-breakfast-checkout/`, `/fukuoka-airport-to-hakata-tenjin/`,
  `/hakata-chikushiguchi-to-fukuoka-airport/`, `/hakata-to-dazaifu/`, `/hakata-to-yufuin/`, `/yufuin-ryokan/`,
  `/osaka-namba-hotels/`, `/japan-accommodation-tax/`.

## Affiliate links

- Reuse existing links only. Fukuoka hotels and their link numbers are in `_tools/hotels_fukuoka.json`
  (`"link": "974327"` means `https://3ha.in/r/974327`). Yufuin ryokan links are in `hakata-to-yufuin/index.html`
  and `yufuin-ryokan/index.html`; Osaka Namba links are in `osaka-namba-hotels/index.html`.
- For a hotel that has no link yet, write the CTA with `href="__LINK_KEY__"` (KEY in capitals, unique in the
  article) and report the KEY, the hotel's exact name and its Trip.com hotel page URL if you can find it.
  Do not make up a `3ha.in` number.
- Transport articles end with 2–3 CTAs to hotels near the departure or arrival station, using existing links.

## What to report back

For each article: slug, a card title (≤ 30 characters), a one-line blurb (≤ 70 characters), kind
(`hotels`, `transit` or `guide`), the list of `__LINK_KEY__` placeholders with hotel names, and every fact you
could not verify on an official page.
