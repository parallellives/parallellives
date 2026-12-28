// The Windows program: one window, the game's files from inside the package, nothing from the internet.
const { app, BrowserWindow, protocol, session, ipcMain, Menu, dialog } = require('electron'), fs = require('node:fs'), path = require('node:path'), { execFileSync } = require('node:child_process');
const ROOT = path.join(__dirname, 'game'), HOME = 'game://city/index.html', TYPE = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.woff2': 'font/woff2', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml', '.mp3': 'audio/mpeg', '.glb': 'model/gltf-binary', '.bin': 'application/octet-stream', '.tile': 'application/octet-stream', '.md': 'text/plain; charset=utf-8' };

// Computers with two graphics chips: ask Windows for the fast one, the same setting as Settings > System > Display > Graphics.
// Only when nothing is set yet, so a choice made there is kept.
if (process.platform === 'win32') {
  const key = 'HKCU\\Software\\Microsoft\\DirectX\\UserGpuPreferences', reg = a => execFileSync(path.join(process.env.SystemRoot || 'C:\\Windows', 'System32', 'reg.exe'), a, { stdio: 'ignore', windowsHide: true, timeout: 4000 });
  try { reg(['query', key, '/v', process.execPath]); } catch { try { reg(['add', key, '/v', process.execPath, '/t', 'REG_SZ', '/d', 'GpuPreference=2;', '/f']); } catch { } }
}
for (const s of ['force_high_performance_gpu', 'ignore-gpu-blocklist']) app.commandLine.appendSwitch(s);
app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');
protocol.registerSchemesAsPrivileged([{ scheme: 'game', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true, codeCache: true } }]);

// game://city/<file>, in parts too: music and radio ask for those
async function serve(q) {
  let p; try { p = path.normalize(decodeURIComponent(new URL(q.url).pathname)); } catch { return new Response(null, { status: 400 }); }
  const f = path.join(ROOT, p), type = TYPE[path.extname(f)]; if (!f.startsWith(ROOT + path.sep) || !type) return new Response(null, { status: 404 });
  let b; try { b = await fs.promises.readFile(f); } catch { return new Response(null, { status: 404 }); }
  const head = { 'content-type': type, 'accept-ranges': 'bytes', 'cache-control': 'no-cache' }, r = /^bytes=(\d*)-(\d*)$/.exec(q.headers.get('range') || '');
  if (r && (r[1] || r[2])) { const n = b.length, from = r[1] ? +r[1] : Math.max(0, n - +r[2]), to = r[1] && r[2] ? Math.min(+r[2], n - 1) : n - 1; if (from > to) return new Response(null, { status: 416, headers: { 'content-range': `bytes */${n}` } }); return new Response(b.subarray(from, to + 1), { status: 206, headers: { ...head, 'content-length': String(to - from + 1), 'content-range': `bytes ${from}-${to}/${n}` } }); }
  return new Response(b, { headers: { ...head, 'content-length': String(b.length) } });
}

let win = null; const file = () => path.join(app.getPath('userData'), 'window.json'); let state = { full: true, w: 1280, h: 720 };
const keep = () => { try { fs.writeFileSync(file(), JSON.stringify(state)); } catch { } };
const full = v => { if (!win) return; win.setFullScreen(v); state.full = v; keep(); };
function open() {
  win = new BrowserWindow({ width: state.w, height: state.h, minWidth: 800, minHeight: 500, show: false, backgroundColor: '#a9d3dc', title: 'Parallel Lives', webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, sandbox: true, nodeIntegration: false, spellcheck: false } });
  win.once('ready-to-show', () => { if (state.full) win.setFullScreen(true); win.show(); win.focus(); });
  win.on('resize', () => { if (win.isFullScreen() || win.isMaximized() || win.isMinimized()) return; [state.w, state.h] = win.getSize(); });
  win.on('close', keep); win.on('closed', () => { win = null; });
  const C = win.webContents; C.setWindowOpenHandler(() => ({ action: 'deny' })); C.on('will-navigate', (e, url) => { if (!url.startsWith('game://city/')) e.preventDefault(); });
  C.on('before-input-event', (e, k) => { if (k.type === 'keyDown' && !k.isAutoRepeat && (k.key === 'F11' || k.key === 'Enter' && k.alt)) { e.preventDefault(); full(!win.isFullScreen()); } });
  C.on('render-process-gone', (e, d) => { if (d.reason === 'clean-exit' || !win) return; const n = dialog.showMessageBoxSync(win, { type: 'error', title: 'Parallel Lives', message: 'The game has stopped.', detail: 'Your progress was saved a moment ago.', buttons: ['Start again', 'Quit'], noLink: true }); if (n === 0) C.reload(); else app.quit(); });
  win.loadURL(HOME);
}
if (!app.requestSingleInstanceLock()) app.quit(); else {
  app.on('second-instance', () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });
  app.whenReady().then(() => {
    try { Object.assign(state, JSON.parse(fs.readFileSync(file(), 'utf8'))); } catch { }
    Menu.setApplicationMenu(null); protocol.handle('game', serve); const S = session.defaultSession;
    S.webRequest.onBeforeRequest({ urls: ['http://*/*', 'https://*/*', 'ws://*/*', 'wss://*/*'] }, (d, ok) => ok({ cancel: true }));
    S.setPermissionRequestHandler((w, what, ok) => ok(what === 'pointerLock' || what === 'fullscreen')); S.setPermissionCheckHandler((w, what) => what === 'pointerLock' || what === 'fullscreen');
    ipcMain.handle('full', (e, v) => { if (typeof v === 'boolean') full(v); return !!win?.isFullScreen(); }); ipcMain.on('quit', () => win?.close()); open();
  });
  app.on('before-quit', () => session.defaultSession.flushStorageData()); app.on('window-all-closed', () => app.quit());
}
