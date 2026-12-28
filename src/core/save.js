// Remembers your things in this browser. Everything still works when storage is not allowed.
const KEY = 'parallel-lives', OLD = ['fake-city', 'nowhere-to-be'], V = 1; // OLD: the game's earlier names, the newest first, so that earlier progress is still found. They are only read, never written
export class Save {
  constructor() { this.d = {}; try { this.d = JSON.parse([KEY, ...OLD].map(k => localStorage.getItem(k)).find(s => s) ?? null) || {}; } catch { } if (this.d.v !== V) this.d = { v: V }; }
  get(k, d) { return this.d[k] ?? d; } set(k, v) { this.d[k] = v; this.dirty = true; }
  write() { try { localStorage.setItem(KEY, JSON.stringify(this.d)); this.dirty = false; return true; } catch { return false; } }
  wipe() { const s = this.d.settings; this.d = { v: V, settings: s }; this.write(); }
}
