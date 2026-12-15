// Search-engine verification file: serve it at the .html address itself (Pages would otherwise 308 to /naver254511e5001caafbb0f5013a29b8dcdc).
export const onRequestGet = async ({ request, env }) => {
  const res = await env.ASSETS.fetch(new URL("/naver254511e5001caafbb0f5013a29b8dcdc", request.url));
  return new Response(res.body, { status: res.status, headers: { "content-type": "text/html; charset=utf-8" } });
};
