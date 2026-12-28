// What core/save.js does for one player, for several: your things are kept with your character on the server, your settings in this browser.
const KEY = 'parallel-lives-online', OLD = 'fake-city-online'; // OLD: the game's earlier name, only read, so that earlier settings are still found
export class NetSave {
  constructor(d, av, send) { this.d = { ...d, v: 1 }; this.av = av; this.out = send; this.t = 0; try { this.d.settings = JSON.parse(localStorage.getItem(KEY) ?? localStorage.getItem(OLD)) || {}; } catch { this.d.settings = {}; } }
  get(k, d) { return k === 'av' ? this.av : k === 'tint' ? null : k === 'cast2' ? 1 : k === 'hour' || k === 'day' ? d : this.d[k] ?? d; }
  set(k, v) { if (k === 'av') { this.av = v; return; } this.d[k] = v; this.dirty = true; if (k === 'settings') try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { } }
  write() { if (this.dirty && !this.t) this.t = setTimeout(() => { this.t = 0; this.now(); }, 2500); return true; }
  now() { if (!this.dirty) return; this.dirty = false; const { settings, hour, day, ...d } = this.d; this.out(d); }
  wipe() { this.d = { v: 1, settings: this.d.settings }; this.dirty = true; this.write(); }
}
