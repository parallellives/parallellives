// Lets players in from outside: node online/server.mjs --public
// Opens a Cloudflare quick tunnel to this computer (needs the program "cloudflared", no account) and tells the site (online/publish.mjs) where it is.
// No port has to be opened at home. The address changes with every start; the site always knows the present one.
import { spawn } from 'node:child_process'; import dns from 'node:dns/promises';
// Is the name of a tunnel published? Cloudflare's own name servers are asked, because every other one would remember a "no such name" for a while, and the players with it
let source = null; async function published(name) {
  try { if (!source) { const r = new dns.Resolver({ timeout: 4000, tries: 2 }); r.setServers((await Promise.all((await dns.resolveNs('trycloudflare.com')).map(n => dns.resolve4(n)))).flat()); source = r; } return (await source.resolve4(name)).length > 0; } catch (e) { if (e.code === 'ENOTFOUND' && source) return false; }
  const r = await fetch(`https://cloudflare-dns.com/dns-query?name=${name}&type=A`, { headers: { accept: 'application/dns-json' }, signal: AbortSignal.timeout(5000) }).then(r => r.json(), () => ({})); return !!r.Answer?.length;
}
export async function goPublic(S, { say = console.log, bin = process.env.CLOUDFLARED || 'cloudflared', ask = published, pause = 1 } = {}) {
  const { site, announceKey } = S.accounts.settings; let child = null, url = '', done = false, wait = 3000;
  const announce = async (ws, tries = 6) => { if (!site) return false; for (let i = 0; i < tries; i++) { try { const r = await fetch(site + '/where', { method: 'POST', headers: { authorization: 'Bearer ' + announceKey, 'content-type': 'application/json' }, body: JSON.stringify({ ws }), signal: AbortSignal.timeout(8000) }); if (r.ok) return true; say(`${site} did not take the address (${r.status}).`); if (r.status === 403) return false; } catch { } await new Promise(ok => setTimeout(ok, 3000 * (i + 1))); } return false; };
  // A new name takes from some seconds to half an hour (Cloudflare, December 2026: github.com/cloudflare/cloudflared/issues/1835). Until then the site is not told, and another start would only begin the waiting again. After 45 minutes it is told anyway
  const known = async name => { const from = performance.now(), gone = () => (performance.now() - from) / pause; let told = false; while (!done && url.includes(name) && gone() < 27e5) { if (await ask(name)) return; if (!told && gone() > 6e4) { told = true; say('Waiting for Cloudflare to publish the address. This can take up to half an hour; do not start again, that would begin it anew.'); } await new Promise(ok => setTimeout(ok, (gone() < 6e4 ? 1500 : 1e4) * pause)); } };
  const run = () => new Promise(ready => {
    url = ''; let up = false; child = spawn(bin, ['tunnel', '--no-autoupdate', '--url', `http://127.0.0.1:${S.port}`], { stdio: ['ignore', 'ignore', 'pipe'] }); child.on('error', e => { say(e.code === 'ENOENT' ? 'The program "cloudflared" is missing. Get it from developers.cloudflare.com (Cloudflare Tunnel, Downloads).' : e.message); done = true; ready(null); });
    child.stderr.on('data', async d => { const t = String(d); url ||= t.match(/https:\/\/[a-z0-9-]+\.trycloudflare\.com/)?.[0] || ''; if (up || !url || !/Registered tunnel connection/.test(t)) return; up = true; wait = 3000; const mine = url; await known(new URL(mine).host); if (done || url !== mine) return; const ok = await announce(url.replace('https', 'wss') + '/ws'); say(ok ? `Open to everybody: ${site}` : site ? `${site} could not be told where the server is. It works here: ${url}` : `Open at ${url}   (to have it at your own address: node online/publish.mjs)`); ready(url); });
    child.on('exit', () => { if (done) return; say('The line to the outside broke. Trying again.'); setTimeout(() => run().then(ready), wait); wait = Math.min(wait * 2, 6e4); });
  });
  const stop = async () => { if (done && !child) return; done = true; child?.kill(); child = null; if (url) await Promise.race([announce(null, 1), new Promise(ok => setTimeout(ok, 4000))]); };
  for (const s of ['SIGINT', 'SIGTERM']) process.once(s, () => stop().then(() => process.exit(0))); return { url: await run(), stop };
}
