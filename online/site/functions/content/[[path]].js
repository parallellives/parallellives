// see ../src/[[path]].js: of content only the texts of the start page are given out here
export const onRequest = c => new URL(c.request.url).pathname === '/content/towns.js' ? c.next() : new Response('Not found', { status: 404, headers: { 'cache-control': 'no-store' } });
