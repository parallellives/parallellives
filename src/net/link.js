// The line to the multiplayer server. The page may come from pages.dev; /where then says where the server is right now.
export class Link {
  constructor() { this.on = () => { }; this.down = () => { }; this.ws = null; }
  async places() { const here = (location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws'; let far = null; try { const r = await fetch('/where', { cache: 'no-store', signal: AbortSignal.timeout(6000) }), j = await r.json(); if (/^wss:\/\/[\w.-]+\/ws$/.test(j.ws || '')) far = j.ws; } catch { } return [far || here]; }
  async open() { for (let i = 0; i < 3; i++) { if (i) await new Promise(ok => setTimeout(ok, 1500 * i)); for (const u of await this.places()) { const w = await new Promise(ok => { let s; try { s = new WebSocket(u); } catch { return ok(null); } const t = setTimeout(() => { s.close(); ok(null); }, 9000); s.onopen = () => { clearTimeout(t); ok(s); }; s.onerror = s.onclose = () => { clearTimeout(t); ok(null); }; }); if (!w) continue; this.ws = w; this.web = u.replace(/^ws/, 'http').replace(/\/ws$/, ''); w.onmessage = e => { let m; try { m = JSON.parse(e.data); } catch { return; } this.on(m); }; w.onclose = () => { if (this.ws !== w) return; this.ws = null; this.down(); }; w.onerror = null; return true; } } return false; }
  get up() { return this.ws?.readyState === 1; }
  // a slow line: rather skip a few positions than fall further and further behind
  get slow() { return (this.ws?.bufferedAmount || 0) > 60000; }
  send(o) { if (this.up) this.ws.send(JSON.stringify(o)); }
  close() { const w = this.ws; this.ws = null; if (w) w.onmessage = null; w?.close(); }
}
