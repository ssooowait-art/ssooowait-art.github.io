// Serves the old GitHub project-site paths (hotelyarr.com/<repo>/...) after the move to Cloudflare Pages.
// Files come from each public repo's main branch on raw.githubusercontent.com.
const TYPES = {
  html: "text/html; charset=utf-8", js: "text/javascript; charset=utf-8", mjs: "text/javascript; charset=utf-8",
  css: "text/css; charset=utf-8", json: "application/json; charset=utf-8", webmanifest: "application/manifest+json",
  svg: "image/svg+xml", png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", gif: "image/gif", webp: "image/webp",
  ico: "image/x-icon", woff: "font/woff", woff2: "font/woff2", ttf: "font/ttf", otf: "font/otf",
  mp3: "audio/mpeg", ogg: "audio/ogg", wav: "audio/wav", mp4: "video/mp4", txt: "text/plain; charset=utf-8", xml: "application/xml",
};

const raw = (repo, path) => `https://raw.githubusercontent.com/ssooowait-art/${repo}/main/${path}`;

export function proxyRepo(repo) {
  return async ({ request }) => {
    const url = new URL(request.url);
    const prefix = "/" + repo;
    if (url.pathname === prefix) return Response.redirect(url.origin + prefix + "/" + url.search, 301);
    let path = decodeURIComponent(url.pathname.slice(prefix.length + 1));
    if (path === "" || path.endsWith("/")) path += "index.html";
    if (path.split("/").some((p) => p === ".." || p.startsWith("."))) {
      return new Response("Not found", { status: 404 });
    }
    const res = await fetch(raw(repo, path), { cf: { cacheTtl: 300, cacheEverything: true } });
    if (!res.ok) {
      // A folder without a trailing slash: send it to the slash form, like GitHub Pages did.
      if (!/\.[a-z0-9]+$/i.test(path)) {
        const idx = await fetch(raw(repo, path + "/index.html"), { method: "HEAD" });
        if (idx.ok) return Response.redirect(url.origin + url.pathname + "/" + url.search, 301);
      }
      return new Response("Not found", { status: 404, headers: { "content-type": "text/plain; charset=utf-8" } });
    }
    const ext = (path.split(".").pop() || "").toLowerCase();
    const headers = new Headers({
      "content-type": TYPES[ext] || "application/octet-stream",
      "cache-control": "public, max-age=300",
      "x-content-type-options": "nosniff",
    });
    return new Response(request.method === "HEAD" ? null : res.body, { status: 200, headers });
  };
}
