// Cloudflare can keep files of an earlier upload for days, even deleted ones. This answers first: of src only the two scripts of the login page are given out.
// The game's code comes from the multiplayer server, after the passkey (online/server.mjs).
export const onRequest = c => /^\/src\/net\/(?:main|link)\.js$/.test(new URL(c.request.url).pathname) ? c.next() : new Response('Not found', { status: 404, headers: { 'cache-control': 'no-store' } });
