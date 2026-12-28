// Tiny static server: node server.mjs  ->  http://localhost:8091/   (PORT=... to change)
import http from 'node:http'; import { readFile } from 'node:fs/promises'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const root = path.dirname(fileURLToPath(import.meta.url)), port = +process.env.PORT || 8091, T = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.woff2': 'font/woff2', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.mp3': 'audio/mpeg', '.glb': 'model/gltf-binary', '.bin': 'application/octet-stream', '.tile': 'application/octet-stream' };
const server = http.createServer(async (q, r) => { let p; try { p = path.posix.normalize(decodeURIComponent(q.url.split('?')[0]).replaceAll('\\', '/')); /* the same on Windows and Linux */ } catch { r.writeHead(400); return r.end(); } if (p === '/') p = '/index.html'; const f = path.join(root, p); if (!f.startsWith(root + path.sep) || /^\/(online|\.git)[. ]*\//i.test(p) || !T[path.extname(f)]) { r.writeHead(404); return r.end(); }
  try { const b = await readFile(f); r.writeHead(200, { 'content-type': T[path.extname(f)], 'cache-control': 'no-cache' }); r.end(b); } catch { r.writeHead(404); r.end(); } });
let at = port;
server.on('listening', () => console.log(`Parallel Lives: http://localhost:${at}/   (Ctrl+C to stop)`));
server.on('error', async e => {
  if (e.code !== 'EADDRINUSE') throw e;
  const page = await fetch(`http://127.0.0.1:${at}/`, { signal: AbortSignal.timeout(1500) }).then(r => r.text()).catch(() => '');
  if (page.includes('<title>Parallel Lives</title>')) return console.log(`Parallel Lives is already running: http://localhost:${at}/`);
  if (at >= port + 10) return console.log(`Ports ${port} to ${at} are all in use. Pick another: PORT=9000 node server.mjs`);
  console.log(`Port ${at} is used by another program, trying ${at + 1}`); server.listen(++at, '127.0.0.1');
});
server.listen(at, '127.0.0.1');
