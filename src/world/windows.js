// The shops you can look into from the street. The nearest ones have their real room behind the glass, with the owner and the customers in it;
// it is the same room, and they are the same people, when you go in and after you come out. Further away the window is painted (mats.glass).
// For other code: game.windows.of(store) is what is kept for a shop you can see into, or undefined.
import { U } from '../engine/gfx.js';
import { clamp } from '../engine/util.js';
const MOST = [1, 3, 5, 6], REACH = [12, 18, 25, 30], KEEP = 8, SLOTS = 8; // for each picture setting: how many shops at once, and from how far away (metres)
const SPARE = 26; // so many places for characters stay free for everybody else (src/life/bodies.js)
const FAST = 9; // no new ones when you drive past quicker than this (metres a second)
export class Windows {
  constructor(game) { this.game = game; this.list = []; this.t = 0; this.read(); /* in a real city the doors come and go with the houses */ game.on('doors', () => this.read()); game.on('place', () => this.read()); game.on('enter', B => { if (B.isStore) this.hold(B); }); game.on('exit', B => { const w = this.of(B); if (w) { w.fade = 1; this.t = 0; } }); }
  read() { const G = this.game, D = G.world.city.doors, I = G.interiors; this.doors = D.filter(d => d.kind === 'shop' && d.bay); if (!I?.cache) return; const S = new Set(D); for (const [d, B] of I.cache) if (B.isStore && !S.has(d) && B !== I.b && B !== I.by && !this.list.some(w => w.B === B)) I.cache.delete(d); }
  of(B) { return this.list.find(w => w.B === B && w.want); }
  // the corners of a shop on the ground; two of them clash when there is no line between them, along the sides of the one or of the other
  area(B) { const w = B.W / 2 - .025, d = B.D - .025; return [[-w, .025], [w, .025], [w, d], [-w, d]].map(q => B.P(...q)); }
  apart(a, b, [x, z]) { const f = l => l.map(p => p[0] * x + p[1] * z), p = f(a), q = f(b); return Math.max(...p) <= Math.min(...q) || Math.max(...q) <= Math.min(...p); }
  clash(A, B) { if (A.lot !== B.lot) return false; const a = A.area ??= this.area(A), b = B.area ??= this.area(B), n = A.core.n, m = B.core.n; return ![n, [n[1], -n[0]], m, [m[1], -m[0]]].some(q => this.apart(a, b, q)); }
  // which ones are worth it right now: near, in front of you and not seen from the side only
  choose() {
    const G = this.game, I = G.interiors, c = G.cam.cam, x = c.position.x, z = c.position.z, m = c.matrixWorld.elements, fl = Math.hypot(m[8], m[10]) || 1, fx = -m[8] / fl, fz = -m[10] / fl, T = G.gfx.tier, l = [], out = I.within ? I.b || I.by : null;
    for (const d of this.doors) {
      const dx = d.bay.m[0] - x, dz = d.bay.m[2] - z, r = Math.hypot(dx, dz); if (r > REACH[T] + KEEP || c.position.y - d.bay.m[1] > 13.86) continue; const f = -(dx * d.n[0] + dz * d.n[1]); if (f < .25 || out && (out.door === d || !out.isStore && out.lot === d.lot)) continue; const w = this.list.find(q => q.B.door === d); if (r > REACH[T] && !w?.want) continue;
      l.push([r * (1.3 - .45 * (dx * fx + dz * fz) / (r || 1)) + (1 - f / (r || 1)) * 6 - (w?.want ? 5 : 0), d]);
    }
    l.sort((a, b) => a[0] - b[0]); const got = []; for (const [, d] of l) { if (got.length >= MOST[T]) break; const B = I.at(d); if (out?.isStore && this.clash(out, B) || got.some(A => this.clash(A, B))) continue; got.push(B); } return got;
  }
  update(dt) {
    const G = this.game, here = G.interiors.b; if ((this.t -= dt) < 0) { this.t = .2; const L = this.choose(); for (const w of this.list) w.want = w.B === here || L.includes(w.B) || !!G.doors?.of(w.B.door); /* not while somebody is on their way through its door */ const v = Math.abs(G.player.car?.v || G.player.v || 0); if (!this.busy && v < FAST && this.list.length < SLOTS && (G.bodies.rows?.length ?? 99) > SPARE) { const B = L.find(b => !this.list.some(w => w.B === b) && !this.list.some(w => this.clash(w.B, b))); if (B) this.open(B); } }
    for (const w of [...this.list]) { if (w.B === here) { w.fade = 1; continue; } w.fade = clamp(w.fade + (w.want && w.ready ? dt : -dt) / (w.soon ? .25 : .7)); if (!w.want && !w.fade) this.close(w); }
  }
  late() { this.light(); } // after the camera has moved
  add(B) { const w = { B, want: true, ready: false, fade: 0, people: [], jobs: [] }; w.put = f => { const j = f().then(p => { if (!p) return; if (w.gone) return void this.game.people.remove(p); w.people.push(p); return p; }).catch(e => console.error('shop', e)); w.jobs.push(j); return j; }; this.list.push(w); return w; }
  // you are on your way in: this one has to be there, whatever the others do. The promise is kept when you can see into it
  async ask(B) { let w = this.list.find(q => q.B === B); if (!w) { for (const q of [...this.list]) if (this.clash(q.B, B)) this.close(q); this.open(B); w = this.list.find(q => q.B === B); } w.want = true; const F = () => w.B.floors[0]; for (let i = 0; i < 50 && !w.gone && !(w.ready && w.fade >= 1); i++) { w.soon = true; if (F() && !F().own) { F().own = true; this.game.interiors.furnish(); } await this.game.wait(.05); } }
  // you are in the house next to them: where they are, its hall is
  shut(lot) { for (const w of [...this.list]) if (w.B.lot === lot && w.B !== this.game.interiors.b) this.close(w); }
  // build the room, wait until everything and everybody is there, then let the painted window fade away
  async open(B) { this.busy = true; const w = this.add(B); try { const F = await B.slowly(this.game.gfx.ready); if (!F || w.gone) return; await this.game.interiors.furnish(); if (!w.gone) { this.fill(w, F); while (w.jobs.length) await Promise.all(w.jobs.splice(0)); } w.ready = true; } catch (e) { console.error('shop window', e); w.want = false; } finally { this.busy = false; } }
  fill(w, F) { if (w.filled) return; w.filled = true; this.game.emit('store', w.B, F, w.put); }
  // you have walked in: from now on it stays as long as you are inside or near
  hold(B) { let w = this.list.find(q => q.B === B); if (!w) w = this.add(B); w.want = w.ready = true; w.fade = 1; this.fill(w, B.floor(0)); }
  close(w) { w.gone = true; this.list.splice(this.list.indexOf(w), 1); for (const p of w.people) if (!p.gone) this.game.people.remove(p); w.B.free(); this.game.interiors.furnish(); }
  // somebody has left the shop for good
  forget(p) { for (const w of this.list) { const i = w.people.indexOf(p); if (i >= 0) w.people.splice(i, 1); } }
  // the line between window and door, and the side of it the door is on
  step({ door: d, win: w }) { if (!d) return 0; const s = d[0] + d[1] > w[0] + w[1] ? 1 : -1; return s * (50 + (s > 0 ? w[1] + d[0] : w[0] + d[1]) / 2); }
  // tell the shaders where they are
  light() {
    const I = this.game.interiors, here = I.within ? I.b || I.by : null, S = U.uWinS.value.set(1e9, 1e9, -1e9, -1e9); let n = 0, top = 6; for (const { B, fade } of this.list) { const F = B.floors[0]; if (B === here || !F) continue; if (n >= U.uWinA.value.length) break; const z = B.room, q = B.zone, b = B.door.bay, W = B.door.n, o = B.front_ ??= [Math.max(...[b.door, b.win].filter(Boolean).flat().map(Math.abs)) + .02, b.top + B.y + .12, b.door ? .80 : .48, this.step(b)], t = F.tone;
      U.uWinA.value[n].set(z[0], z[1], z[2], fade); U.uWinB.value[n].set(z[3], z[4], z[5], F.light * 1.25); U.uWinC.value[n].set(t[0], t[1], t[2], .3); U.uWinF.value[n].set(b.m[0], b.m[2], W[0], W[1]); U.uWinG.value[n].set(...o); S.set(Math.min(S.x, q[0] - .2), Math.min(S.y, q[2] - .2), Math.max(S.z, q[3] + .2), Math.max(S.w, q[5] + .2)); top = Math.max(top, z[4] + 1); n++; }
    U.uWinN.value = n; U.uWinT.value = top;
  }
}
