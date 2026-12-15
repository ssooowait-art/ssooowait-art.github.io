// Search-engine verification file: serve it at the .html address itself (Pages would otherwise 308 to /google0a6afd1854dc5a84).
export const onRequestGet = async ({ request, env }) => {
  const res = await env.ASSETS.fetch(new URL("/google0a6afd1854dc5a84", request.url));
  return new Response(res.body, { status: res.status, headers: { "content-type": "text/html; charset=utf-8" } });
};
