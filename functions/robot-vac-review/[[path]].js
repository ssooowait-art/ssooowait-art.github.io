// The robot vacuum review site now lives on its own Cloudflare Pages site.
export const onRequest = ({ request }) => {
  const url = new URL(request.url);
  const rest = url.pathname.replace(/^\/robot-vac-review\/?/, "");
  return Response.redirect("https://sajima.pages.dev/" + rest + url.search, 301);
};
