// https://<site>/where: where the multiplayer server is right now. The server tells it (POST, with its own key), the game asks (GET).
const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });
const same = (a, b) => { if (a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i); return d === 0; };
export async function onRequestGet({ env }) { const ws = await env.WHERE.get('ws'); return json(ws ? { ws } : {}); }
export async function onRequestPost({ request, env }) {
  const key = (request.headers.get('authorization') || '').replace(/^Bearer /, '').slice(0, 200), h = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(key)))].map(b => b.toString(16).padStart(2, '0')).join('');
  if (!env.KEY_HASH || !same(h, env.KEY_HASH)) return json({ error: 'wrong key' }, 403); let ws; try { ws = (await request.json()).ws; } catch { return json({ error: 'not JSON' }, 400); }
  if (ws === null) { await env.WHERE.delete('ws'); return json({ ok: true }); } if (typeof ws !== 'string' || !/^wss:\/\/[a-z0-9.-]{4,120}\/ws$/.test(ws)) return json({ error: 'not an address' }, 400); await env.WHERE.put('ws', ws); return json({ ok: true });
}
