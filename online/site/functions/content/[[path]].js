// see ../src/[[path]].js: nothing of content is given out here
export const onRequest = () => new Response('Not found', { status: 404, headers: { 'cache-control': 'no-store' } });
