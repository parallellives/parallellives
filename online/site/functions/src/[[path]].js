// Cloudflare can keep files of an earlier upload for days, even deleted ones. This answers first: of src only the scripts of the login page are given out (the same list as OPEN in online/server.mjs and build() in online/publish.mjs).
// The game's code comes from the multiplayer server, after the passkey (online/server.mjs).
export const onRequest = c => /^\/src\/(?:net\/(?:main|link)|front)\.js$/.test(new URL(c.request.url).pathname) ? c.next() : new Response('Not found', { status: 404, headers: { 'cache-control': 'no-store' } });
