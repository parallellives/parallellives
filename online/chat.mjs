// What players write to each other: one chat for everybody and one for every two people. It is kept in online/data/chat.json on this computer,
// so that somebody who was away finds it when they are back. A message goes only to those it is meant for.
import { readFile } from 'node:fs/promises';
export const LONG = 300, KEEP = 100, SHOW = 60; // letters in a message; messages kept, and sent to somebody who comes in, per chat
// one line of plain text, without anything that could turn the writing around it
export const clean = s => typeof s === 'string' ? [...s.slice(0, 2000).normalize('NFC').replace(/[\p{Cc}\u2028\u2029\s]+/gu, ' ').replace(/[\u202a-\u202e\u2066-\u2069]/g, '').trim()].slice(0, LONG).join('') : '';
const whole = v => Number.isSafeInteger(v) && v > 0, pair = (a, b) => a < b ? `${a}-${b}` : `${b}-${a}`;
export class Chat {
  constructor(accounts, hub) { this.A = accounts; this.H = hub; this.d = { n: 0, all: [], two: {}, read: {} }; hub.onenter = p => this.enter(p); hub.onleave = p => this.leave(p); }
  async load() {
    let t; try { t = await readFile(this.A.file('chat.json'), 'utf8'); } catch (e) { if (e.code === 'ENOENT') return this; throw e; }
    try { const d = JSON.parse(t); if (!Number.isSafeInteger(d.n) || !Array.isArray(d.all) || !d.two || !d.read) throw 0; this.d = d; } catch { throw new Error(`${this.A.file('chat.json')} is not readable. Correct it, or move it away to start with empty chats; it was left as it is.`); } return this;
  }
  save() { this.timer ??= setTimeout(() => this.flush().catch(e => console.error('Could not save the chats:', e.message)), 600); }
  flush() { clearTimeout(this.timer); this.timer = undefined; return this.A.put('chat.json', JSON.stringify(this.d)); }
  // everybody who is in the city now, and everybody who has ever been
  get here() { return [...this.H.players.values()].filter(p => p.at); }
  who(id) { return this.A.book.users.find(u => u.id === id && u.been); }
  tell(o, but) { for (const p of this.here) if (p !== but) p.send({ t: 'chat', ...o }); }
  enter(p) {
    const u = p.user, on = new Set(this.here.map(q => q.user.id)), two = {}; if (!u.been) { u.been = true; this.A.write(); } if (this.d.read[u.id]?.all === undefined) { (this.d.read[u.id] ??= {}).all = this.d.n; this.save(); } /* what was said before their time is there to read, but it is not news */
    const people = this.A.book.users.filter(q => q.been && q !== u); for (const q of people) { const l = this.d.two[pair(u.id, q.id)]; if (l) two[q.id] = l.slice(-SHOW); }
    p.send({ t: 'chat', k: 'all', me: u.id, people: people.map(q => [q.id, q.name, on.has(q.id) ? 1 : 0]), all: this.d.all.slice(-SHOW), two, read: this.d.read[u.id] }); this.tell({ k: 'who', u: u.id, name: u.name, on: 1 }, p);
  }
  leave(p) { if (p.at) this.tell({ k: 'who', u: p.user.id, name: p.user.name, on: 0 }, p); }
  // the character was deleted: their private chats go too
  forget(id) { for (const k in this.d.two) if (k.split('-').includes(String(id))) delete this.d.two[k]; delete this.d.read[id]; for (const u in this.d.read) delete this.d.read[u][id]; this.save(); this.tell({ k: 'gone', u: id }); }
  take(p, m) {
    if (!p.at) return; const u = p.user; if (m.read !== undefined) { const c = m.read === 'all' ? 'all' : whole(m.read) && this.who(m.read)?.id, r = this.d.read[u.id] ??= {}; if (c && whole(m.i) && m.i > (r[c] || 0)) { r[c] = Math.min(m.i, this.d.n); this.save(); } return; }
    const x = clean(m.x), n = Number.isFinite(m.n) ? m.n : 0, all = m.to === 'all', q = all || !whole(m.to) || m.to === u.id ? null : this.who(m.to), no = why => p.send({ t: 'chat', k: 'no', n, why }); if (!x) return no('empty'); if (!all && !q) return no('gone');
    const now = performance.now(); p.said = (p.said || []).filter(t => now - t < 1e4); if (p.said.length >= 10) return no('slow'); p.said.push(now);
    const msg = { i: ++this.d.n, u: u.id, n: u.name, x, t: Date.now() }, l = all ? this.d.all : this.d.two[pair(u.id, q.id)] ??= []; l.push(msg); if (l.length > KEEP) l.splice(0, l.length - KEEP); (this.d.read[u.id] ??= {})[all ? 'all' : q.id] = msg.i; this.save();
    for (const o of this.here) if (all || o.user === u || o.user === q) o.send({ t: 'chat', k: 'msg', c: all ? 'all' : o.user === u ? q.id : u.id, m: msg, ...(o === p ? { n } : {}) });
  }
}
