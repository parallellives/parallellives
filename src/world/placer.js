// Puts furniture into a room of any size: along its walls or in the middle, never in front of a door and never on top of something else.
// Whatever is put down, one can still walk from every door to all the rest of the room: a place that would close something off is not given out.
//   const p = new Placer(k, r, doors, walls)  k: a RoomKit, doors: [{ s: 'f' | 'b' | 'l' | 'r', c: where along that wall, w: how wide }], walls: which sides are walls ('flrb'); the others are open
//   const q = p.wall(len, deep, { at, h })    a free place along a wall, or null. at: walls to try, in this order ('lrbf'); h: how tall it is (nothing tall stands at the front, there are the windows)
//   const q = p.mid(w, d, pad)                a free place in the middle, with room to walk around it
// q.a is the way it faces, into the room. On it: q.box(x0, y0, d0, x1, y1, d1, layer, colour), q.prop(name, x, d, a, s, y), q.seat(x, d, a, h, kind), q.solid(x0, d0, x1, d1, h), q.spot(...)
// x runs along the wall from -len/2 to len/2, d comes out of the wall
import { L } from '../engine/mesher.js';
const PI = Math.PI, H = PI / 2, A = { l: H, r: -H, b: PI, f: 0, i: 0 };
const G = .28, NEAR = .36, EDGE = .3, clampi = (v, n) => v < 0 ? 0 : v >= n ? n - 1 : v; // the squares the way through a room is looked for on, and how near to things and walls one can stand
class Place {
  constructor(p, s, c, d0, len, deep) { Object.assign(this, { p, k: p.k, s, c, d0, len, deep, a: A[s] }); }
  at(x, d) { const { k, s, c, d0 } = this, W = k.w / 2; d += d0; return s === 'l' ? [-W + d, c + x] : s === 'r' ? [W - d, c - x] : s === 'b' ? [c - x, k.d - d] : [c + x, d]; }
  box(x0, y0, d0, x1, y1, d1, la, col, skip = 'b') { const a = this.at(x0, d0), b = this.at(x1, d1); this.k.box(a[0], y0, a[1], b[0], y1, b[1], la, col, skip); return this; }
  prop(n, x = 0, d = this.deep / 2, a = 0, s = 1, y = 0, tint) { const q = this.at(x, d); this.k.prop(n, q[0], q[1], this.a + a, s, y, tint); return this; }
  seat(x, d, a = 0, h = .46, kind = 'table') { const q = this.at(x, d); this.k.seat(q[0], q[1], this.a + a, h, kind); return this; }
  solid(x0 = -this.len / 2, d0 = 0, x1 = this.len / 2, d1 = this.deep, h = 1) { const a = this.at(x0, d0), b = this.at(x1, d1); this.k.solid(Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[0], b[0]), Math.max(a[1], b[1]), h); return this; }
  spot(name, x, d, a = PI, what) { const q = this.at(x, d); const s = this.k.spot(name, q[0], q[1], this.a + a); if (what) Object.assign(s, what); return s; }
  // writing on it, o as for sign() in signs.js, with its middle at x and y, d out of the wall; fine: so many times as many points
  text(o, x = 0, y = 1.6, d = .03, a = 0) { const q = this.at(x, d), k = this.k, p = k.P(q[0], q[1]); (k.R.writing ??= []).push({ o, at: [p[0], k.y + y, p[1]], n: k.yaw(this.a + a) }); return this; }
  staff(id, x, d, a, clip, role) { const q = this.at(x, d); this.k.staff(id, q[0], q[1], this.a + a, clip, role); return this; }
}
export class Placer {
  constructor(k, r, doors = [], walls = 'flrb') { this.k = k; this.r = r; this.walls = walls; this.used = []; this.stuff = []; this.lost = 0; this.nu = Math.max(1, Math.floor(k.w / G)); this.nv = Math.max(1, Math.floor(k.d / G)); this.see = new Int32Array(this.nu * this.nv); this.go = []; const W = k.w / 2; for (const d of doors) { const w = (d.w || 1) / 2 + .2, e = d.deep || 1.25; const f = e - .55; this.go.push(d.s === 'f' ? [d.c, f] : d.s === 'b' ? [d.c, k.d - f] : d.s === 'l' ? [-W + f, d.c] : [W - f, d.c]); this.used.push(d.s === 'f' ? [d.c - w, 0, d.c + w, e] : d.s === 'b' ? [d.c - w, k.d - e, d.c + w, k.d] : d.s === 'l' ? [-W, d.c - w, -W + e, d.c + w] : [W - e, d.c - w, W, d.c + w]); } this.doors = doors; }
  free(a, pad = 0) { return !this.used.some(b => a[0] < b[2] + pad && a[2] > b[0] - pad && a[1] < b[3] + pad && a[3] > b[1] - pad); }
  keep(u0, v0, u1, v1) { this.used.push([u0, v0, u1, v1]); }
  // take this place, unless that would cut the room in two or shut a door in; front: a point that must stay within reach
  take(a, front) {
    const { k, nu, nv, see, stuff } = this, W = k.w / 2, gu = k.w / nu, gv = k.d / nv; stuff.push(a); if (k.w < 1 || k.d < 1) { this.used.push(a); return true; } see.fill(0); let left = 0;
    for (const b of stuff) { const i0 = Math.max(0, Math.ceil((b[0] - NEAR + W) / gu - .5)), i1 = Math.min(nu - 1, Math.floor((b[2] + NEAR + W) / gu - .5)), j0 = Math.max(0, Math.ceil((b[1] - NEAR) / gv - .5)), j1 = Math.min(nv - 1, Math.floor((b[3] + NEAR) / gv - .5)); for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) see[j * nu + i] = 1; }
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const u = (i + .5) * gu, v = (j + .5) * gv; if (u < EDGE || u > k.w - EDGE || v < EDGE || v > k.d - EDGE) see[j * nu + i] = 1; else if (!see[j * nu + i]) left++; }
    const at = q => clampi(Math.floor(q[1] / gv), nv) * nu + clampi(Math.floor((q[0] + W) / gu), nu), open = q => { const t = at(q); if (!see[t]) return t; for (const d of [1, -1, nu, -nu, nu + 1, nu - 1, 1 - nu, -nu - 1]) if (see[t + d] === 0) return t + d; return -1; }; let s = this.go.length ? open(this.go[0]) : see.indexOf(0), n = 0; const st = []; if (s >= 0) { st.push(s); see[s] = 2; } while (st.length) { const t = st.pop(), i = t % nu; n++; for (const d of i === 0 ? [1, nu, -nu] : i === nu - 1 ? [-1, nu, -nu] : [1, -1, nu, -nu]) if (see[t + d] === 0) { see[t + d] = 2; st.push(t + d); } }
    if (left * gu * gv < 1.2) { stuff.pop(); return false; } const reach = q => { const t = at(q); for (const d of [0, 1, -1, nu, -nu, 2, -2, nu * 2, -nu * 2]) if (see[t + d] === 2) return true; return false; }, lost = (left - n) * gu * gv /* what nobody can get to: a little of it is always there, one thing may only add a little */, ok = s >= 0 && lost < .8 + left * gu * gv * .004 && lost < this.lost + .5 && this.go.every(q => see[open(q)] === 2 || reach(q)) && (!front || reach(front)); if (!ok) { stuff.pop(); return false; } this.lost = lost; this.used.push(a); return true;
  }
  rect(s, c, len, d0, d1) { const { w, d } = this.k, W = w / 2, h = len / 2; return s === 'l' ? [-W + d0, c - h, -W + d1, c + h] : s === 'r' ? [W - d1, c - h, W - d0, c + h] : s === 'b' ? [c - h, d - d1, c + h, d - d0] : [c - h, d0, c + h, d1]; }
  // walk: how much is left free in front of it
  wall(len, deep, { at = 'lrb', h = 1, walk = .55, pad = .04, end } = {}) {
    const { k } = this, W = k.w / 2; let tries = 0; for (const s of at) { if (s === 'f' && h > .95 || !this.walls.includes(s)) continue; const lo = s === 'l' || s === 'r' ? 0 : -W, hi = s === 'l' || s === 'r' ? k.d : W, across = s === 'l' || s === 'r' ? k.w : k.d; if (hi - lo < len + .1 || across < deep + .75) continue; const n = Math.max(1, Math.floor((hi - lo - len - .1) / .3)), o = end ?? (this.r() < .5 ? 0 : 1);
      for (let q = 0; q <= n; q++) { const t = o === 0 ? q / n : o === 1 ? 1 - q / n : (q % 2 ? .5 + Math.ceil(q / 2) / n : .5 - q / 2 / n); if (t < 0 || t > 1) continue; const c = lo + len / 2 + .05 + (hi - lo - len - .1) * t, a = this.rect(s, c, len, 0, deep); if (!this.free(a, pad) || walk && !this.free(this.rect(s, c, Math.min(len, .7), deep, Math.min(across, deep + walk)), 0)) continue; if (deep < .15) { this.used.push(a); return new Place(this, s, c, 0, len, deep); } if (++tries > 12) return null; const m = this.rect(s, c, .1, deep + .3, deep + .5); if (this.take(a, walk && [(m[0] + m[2]) / 2, (m[1] + m[3]) / 2])) return new Place(this, s, c, 0, len, deep); } } return null;
  }
  mid(w, d, pad = .75) { const { k } = this, W = k.w / 2; let best = null, bd = 1e9; if (k.w < w + .5 || k.d < d + .5) return null; for (let i = 0; i <= 8; i++) for (let j = 0; j <= 8; j++) { const u = -W + w / 2 + .25 + (k.w - w - .5) * i / 8, v = d / 2 + .25 + (k.d - d - .5) * j / 8, a = [u - w / 2, v - d / 2, u + w / 2, v + d / 2]; if (!this.free(a, pad)) continue; const e = Math.hypot(u, v - k.d / 2); if (e < bd) { bd = e; best = [u, v, a]; } } if (!best || !this.take(best[2])) return null; return new Place(this, 'i', best[0], best[1] - d / 2, w, d); }
  // the same thing in rows that fill the room: calls f(place, row, column); aisle: the way between two rows, side: between two columns
  rows(w, d, { aisle = 1, side = .5, edge = .95, front = .95, back = .95, most = 99 } = {}, f) { const { k } = this, nu = Math.max(0, Math.floor((k.w - edge * 2 + side) / (w + side))), nv = Math.max(0, Math.floor((k.d - front - back + aisle) / (d + aisle))); let n = 0; const du = nu > 1 ? Math.min((k.w - edge * 2 - w) / (nu - 1), w + side + .9) : 0, dv = nv > 1 ? Math.min((k.d - front - back - d) / (nv - 1), d + aisle + .8) : 0; for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { if (n >= most) return n; const u = (i - (nu - 1) / 2) * du, v = front + d / 2 + j * dv, a = [u - w / 2, v - d / 2, u + w / 2, v + d / 2]; if (!this.free(a, .1) || !this.take(a)) continue; f(new Place(this, 'i', u, v - d / 2, w, d), j, i); n++; } return n; }
}
export { L };
