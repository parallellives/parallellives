// Puts the multiplayer page on Cloudflare Pages: node online/publish.mjs   (once "env -u CLOUDFLARE_API_TOKEN npx wrangler login" has been done)
// Only the login page, the models, the pictures and the sounds go there. Players, keys, saves and the game's code (src, content) do not:
// the server (online/remote.sh) hands the code to whoever knows the passkey. Run it again after changing the login page or anything in assets, vendor or fonts.
import { spawnSync } from 'node:child_process'; import { createHash } from 'node:crypto'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url'; import { Accounts } from './accounts.mjs';
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.dirname(here), out = process.env.SITE_DIR || path.join(process.env.HOME || process.env.USERPROFILE, '.cache/parallellives-online'), NAME = process.env.SITE || 'parallellives', only = process.argv.includes('--build');
export function build(to, hash, kv) {
  const pub = path.join(to, 'public'); fs.rmSync(pub, { recursive: true, force: true }); fs.rmSync(path.join(to, 'functions'), { recursive: true, force: true }); fs.mkdirSync(pub, { recursive: true });
  for (const d of ['assets', 'vendor', 'fonts']) fs.cpSync(path.join(root, d), path.join(pub, d), { recursive: true }); for (const d of ['src/net', 'content']) fs.mkdirSync(path.join(pub, d), { recursive: true }); for (const f of ['style.css', 'online.css', 'icon.svg', 'src/net/main.js', 'src/net/link.js', 'src/front.js', 'content/towns.js']) fs.copyFileSync(path.join(root, f), path.join(pub, f)); fs.copyFileSync(path.join(root, 'online.html'), path.join(pub, 'index.html')); fs.cpSync(path.join(here, 'site/functions'), path.join(to, 'functions'), { recursive: true });
  fs.writeFileSync(path.join(pub, '_headers'), '/*\n  X-Content-Type-Options: nosniff\n  X-Frame-Options: DENY\n  Referrer-Policy: no-referrer\n/assets/*\n  Cache-Control: public, max-age=14400\n/vendor/*\n  Cache-Control: public, max-age=14400\n');
  fs.writeFileSync(path.join(to, 'wrangler.toml'), `name = "${NAME}"\npages_build_output_dir = "public"\ncompatibility_date = "2026-06-01"\n\n[vars]\nKEY_HASH = "${hash}"\n\n[[kv_namespaces]]\nbinding = "WHERE"\nid = "${kv}"\n`);
}
// a Cloudflare key saved on this computer may belong to another account: only the login made with "wrangler login" counts
const clean = Object.fromEntries(Object.entries(process.env).filter(([k]) => !/^(CLOUDFLARE|CF)_/i.test(k)));
const wr = (args, show) => { const r = spawnSync('npx', ['--yes', 'wrangler@4', ...args], { cwd: out, encoding: 'utf8', env: { ...clean, WRANGLER_SEND_METRICS: 'false', ...(show ? {} : { CI: '1' }) }, stdio: show ? ['inherit', 'pipe', 'inherit'] : 'pipe', shell: process.platform === 'win32' }); if (show) process.stdout.write(r.stdout || ''); return { ok: r.status === 0, text: (r.stdout || '') + (r.stderr || ''), out: r.stdout || '' }; };
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const A = await new Accounts(path.join(here, 'data')).load(), hash = createHash('sha256').update(A.settings.announceKey).digest('hex'), bad = t => { console.error(t); process.exit(1); }; fs.mkdirSync(out, { recursive: true });
  if (NAME === 'fakecity') bad('This is Parallel Lives. The live Fake City is only sent from its own folder (fake-city/ in WSL).');
  if (only) { build(out, hash, 'local'); console.log('Built in ' + out); process.exit(0); } fs.rmSync(path.join(out, 'wrangler.toml'), { force: true });
  if (!/logged in/i.test(wr(['whoami']).text) || /not authenticated/i.test(wr(['whoami']).text)) bad('Not logged in at Cloudflare yet. Do this first: env -u CLOUDFLARE_API_TOKEN npx wrangler login');
  const list = () => { const t = wr(['kv', 'namespace', 'list']).out; try { return JSON.parse(t.slice(t.indexOf('['))); } catch { return []; } }, find = () => list().find(n => n.title === NAME + '-where' || n.title.endsWith('-' + NAME + '-where')); let kv = find(); if (!kv) { const r = wr(['kv', 'namespace', 'create', NAME + '-where']); kv = find(); if (!kv) bad('The small store for the address could not be made:\n' + r.text.slice(-800)); }
  // the files come first: without the functions folder the tool takes this for a plain site and makes a Worker of it, which gets no pages.dev address
  build(out, hash, kv.id);
  const projects = wr(['pages', 'project', 'list']); if (!new RegExp(`\\b${NAME}\\b`).test(projects.text)) { const r = wr(['pages', 'project', 'create', NAME, '--production-branch', 'main']); if (!r.ok) bad('The site could not be made:\n' + r.text.slice(-800)); }
  console.log('Sending the files. The first time takes a few minutes.'); const r = wr(['pages', 'deploy', '--project-name', NAME, '--branch', 'main', '--commit-dirty=true'], true); if (!r.ok) bad('That did not work.');
  // the name may have been taken: then Cloudflare adds something to it
  const got = wr(['pages', 'project', 'list']).text.match(new RegExp(`\\b${NAME}(?:-[a-z0-9]+)?\\.pages\\.dev`))?.[0] || NAME + '.pages.dev'; await A.set({ site: 'https://' + got }); console.log(`\nThe site: https://${got}${got !== NAME + '.pages.dev' ? `   (${NAME}.pages.dev belongs to somebody else)` : ''}\nAnd the game's code: bash online/remote.sh push. Is everything the same? node online/check.mjs`);
}
