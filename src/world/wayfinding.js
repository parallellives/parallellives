// The way through a city along its streets, for drivers (one-way streets, no motorways' wrong side) and for people on foot.
// One network from three sources: every street around the start and around the end (the map's tiles), and between them the main roads of the whole city
// (main.tile, made by tools/map/main.mjs). Their junctions have the same numbers, so they fit together. The first city gives its own few streets.
//   const w = await way.find({ x0, z0, x1, z1, car, yaw })   w: { pts, d, len, whole }, pts from the place on the street next to the start to the one next to the end
// Only streets that are there in the game are used; what lies between the last street and the end is not part of it.
import { unpack } from './town.js';
class Heap { constructor() { this.h = []; } get size() { return this.h.length; } put(k, v) { const H = this.h; let i = H.length; H.push([k, v]); while (i) { const p = (i - 1) >> 1; if (H[p][0] <= H[i][0]) break; const t = H[p]; H[p] = H[i]; H[i] = t; i = p; } } pull() { const H = this.h, o = H[0], l = H.pop(); if (H.length) { H[0] = l; for (let i = 0; ;) { let m = i * 2 + 1; if (m >= H.length) break; if (m + 1 < H.length && H[m + 1][0] < H[m][0]) m++; if (H[i][0] <= H[m][0]) break; const t = H[m]; H[m] = H[i]; H[i] = t; i = m; } } return o; } }
const DRIVE = 9, REACH = 700, WIDE = 1900, SHORT = 2600, KEEP = 60; // up to which class one can drive (traffic keeps to 8, 9 are the ways of car parks and yards); m around both ends in which every street counts, and if that is not enough; m up to which every street in between does; tiles to remember
const COST = [1, .75, .75, .9, 1.05, 1.1, 1.25, 1.5, 2.3, 3.4], CHEAP = .75; // how a driver sees a metre of each class
const cost = (e, car) => car ? COST[e.c] ?? 3.4 : e.c <= 2 ? 1.4 : e.c === 8 ? 1.15 : 1;
const may = (e, dir, car) => car ? e.c <= DRIVE && e.one * dir >= 0 : e.c !== 1; // dir: 1 from a to b, -1 back
const pause = () => new Promise(r => setTimeout(r)), lenOf = p => { let l = 0; for (let i = 2; i < p.length; i += 2) l += Math.hypot(p[i] - p[i - 2], p[i + 1] - p[i - 1]); return l; };
const street = (id, a, b, one, c, w, p) => { let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9; for (let i = 0; i < p.length; i += 2) { x0 = Math.min(x0, p[i]); x1 = Math.max(x1, p[i]); z0 = Math.min(z0, p[i + 1]); z1 = Math.max(z1, p[i + 1]); } return { id, a, b, one, c, w, p, len: lenOf(p), box: [x0, z0, x1, z1] }; };
// the place on a street that is nearest to a point: how far along it is, how far away, and which way the street runs there
function nearest(e, x, z) { const p = e.p; let s = 0, b = null, bd = 1e9; for (let i = 2; i < p.length; i += 2) { const dx = p[i] - p[i - 2], dz = p[i + 1] - p[i - 1], l = Math.hypot(dx, dz); if (l < 1e-6) continue; const t = Math.max(0, Math.min(1, ((x - p[i - 2]) * dx + (z - p[i - 1]) * dz) / (l * l))), d = Math.hypot(p[i - 2] + dx * t - x, p[i - 1] + dz * t - z); if (d < bd) { bd = d; b = { e, s: s + t * l, d, ux: dx / l, uz: dz / l }; } s += l; } return b; }
// a piece of a street from s0 to s1 (s1 < s0: backwards), as points
function piece(e, s0, s1) { const p = e.p, lo = Math.min(s0, s1), hi = Math.max(s0, s1), o = [], at = (i, s, t) => { const l = Math.hypot(p[i] - p[i - 2], p[i + 1] - p[i - 1]) || 1, k = Math.max(0, Math.min(1, (t - s) / l)); return [p[i - 2] + (p[i] - p[i - 2]) * k, p[i - 1] + (p[i + 1] - p[i - 1]) * k]; }; let s = 0; for (let i = 2; i < p.length; i += 2) { const l = Math.hypot(p[i] - p[i - 2], p[i + 1] - p[i - 1]), e1 = s + l; if (e1 >= lo && s <= hi) { if (!o.length) o.push(at(i, s, lo)); o.push(e1 <= hi ? [p[i], p[i + 1]] : at(i, s, hi)); if (e1 >= hi) break; } s = e1; } return s1 < s0 ? o.reverse() : o; }
export class Wayfinding {
  // L: the real city you are in (live.js); streets: for the first city, its streets from street()
  constructor(L, streets) { this.L = L; this.at = new Map(); this.arms = new Map(); this.has = new Set(); this.tiles = new Map(); this.big = null; if (streets) { for (const e of streets) this.put(e); this.tiles.set('all', streets); } }
  put(e) { if (this.has.has(e.id)) return; this.has.add(e.id); const p = e.p; this.at.set(e.a, [p[0], p[1]]); this.at.set(e.b, [p.at(-2), p.at(-1)]); for (const n of e.a === e.b ? [e.a] : [e.a, e.b]) { const l = this.arms.get(n); l ? l.push(e) : this.arms.set(n, [e]); } }
  static street(a, b, one, c, w, p) { return street('m' + a + '/' + b, a, b, one, c, w, p); }
  // the main roads of the whole city; null: this place has none, it is small enough for all its streets
  main() {
    return this.big ??= (async () => { const l = this.L.map && await unpack(this.L.data.tiles + 'main.tile').catch(() => null); if (!l) return null; const N = new Map(), shut = this.L.town.shut; let t = performance.now(); for (const [a, b, one, c, p] of l) { if (performance.now() - t > 4) { await pause(); t = performance.now(); } if (shut) { let no = false; for (let i = 0; i < p.length && !no; i += 2) no = shut(p[i], p[i + 1]); if (no) continue; } const e = street('m', a, b, one, c, 8, p); e.main = 1; for (const [n, i] of [[a, 0], [b, p.length - 2]]) { let q = N.get(n); if (!q) N.set(n, q = { x: p[i], z: p[i + 1], e: [] }); q.e.push(e); } } return { N }; })();
  }
  // every street of one square kilometre
  tile(k) {
    let t = this.tiles.get(k); if (t) return t; const T = this.L.town; if (!T.has.has(k)) return []; const [i, j] = k.split(',').map(Number);
    t = (async () => { let c = T.got.get(k); if (!c) { const d = await unpack(`${T.base}t/${i}_${j}.tile`).catch(() => null); c = d ? T.sort({ ...d, b: [], w: [], g: [], p: [] }, i, j) : []; } const l = []; for (const q of c) for (const r of q.r) if (!(r.f & 2) && r.c <= 14 && r.p.length > 3) l.push(street(r.id, r.a, r.b, r.one, r.c, r.w, r.p)); for (const e of l) this.put(e); this.tiles.set(k, l); return l; })(); this.tiles.set(k, t); return t;
  }
  // which tiles matter for this way
  around(q, r) { const S = new Set(), add = (x0, z0, x1, z1) => { for (let i = Math.floor(x0 / 1000); i <= Math.floor(x1 / 1000); i++) for (let j = Math.floor(z0 / 1000); j <= Math.floor(z1 / 1000); j++) S.add(i + ',' + j); }; if (Math.hypot(q.x1 - q.x0, q.z1 - q.z0) < SHORT) add(Math.min(q.x0, q.x1) - r, Math.min(q.z0, q.z1) - r, Math.max(q.x0, q.x1) + r, Math.max(q.z0, q.z1) + r); else for (const [x, z] of [[q.x0, q.z0], [q.x1, q.z1]]) add(x - r, z - r, x + r, z + r); return S; }
  async load(q, r) {
    if (!this.L) return [...this.tiles.values()]; const T = this.L.town, big = await this.main(); if (this.tiles.size > KEEP) { this.tiles.clear(); this.at.clear(); this.arms.clear(); this.has.clear(); }
    const l = []; for (const k of big ? this.around(q, r) : T.has) { if (!T.has.has(k)) continue; const fresh = !this.tiles.has(k), t = await this.tile(k); l.push(t); if (fresh) await pause(); } return l;
  }
  // streets on which a way may begin or end near a point: the nearest one, and others about as near (wide: also further away, for a point next to a street that leads nowhere)
  onto(tiles, x, z, car, yaw, wide) {
    const o = []; for (const R of [260, 1600]) if (!o.length) for (const l of tiles) for (const e of l) { if (car ? e.c > DRIVE : e.c === 1) continue; const b = e.box; if (x < b[0] - R || x > b[2] + R || z < b[1] - R || z > b[3] + R) continue; const n = nearest(e, x, z); if (!n) continue; n.off = Math.max(0, n.d - e.w / 2); o.push(n); } if (!o.length) return o; o.sort((a, b) => a.off - b.off || a.d - b.d); const most = o[0].off + (wide ? 200 : 16);
    return o.filter((n, i) => i < (wide ? 40 : 8) && n.off <= most).map(n => { const k = yaw === undefined ? 0 : n.ux * Math.sin(yaw) + n.uz * Math.cos(yaw); return { ...n, c: n.off * 3 + n.d * .1, turn: dir => k * dir < -.35 ? 60 : 0 }; }); // a driver would rather not turn round
  }
  *search(S, G, q) {
    const car = q.car, big = this.now, D = new Map(), F = new Map(), H = new Heap(), done = new Set(), goal = new Map(), low = car ? CHEAP : 1, where = n => this.at.get(n) || (n = big?.N.get(n)) && [n.x, n.z], far = n => { const p = where(n); return Math.hypot(p[0] - q.x1, p[1] - q.z1); }; let best = Infinity, end = null, near = null, nd = Infinity;
    for (const t of G) for (const [n, dir] of [[t.e.a, 1], [t.e.b, -1]]) if (may(t.e, dir, car)) { const c = (dir > 0 ? t.s : t.e.len - t.s) * cost(t.e, car) + t.c, l = goal.get(n); l ? l.push({ c, t, dir }) : goal.set(n, [{ c, t, dir }]); } const slack = G.length ? Math.max(...G.map(t => t.d)) : 0;
    const relax = (n, d, f) => { if (d < (D.get(n) ?? Infinity)) { D.set(n, d); F.set(n, f); H.put(d + Math.max(0, far(n) - slack) * low, n); } };
    for (const s of S) for (const dir of [1, -1]) { if (!may(s.e, dir, car)) continue; const c0 = s.c + s.turn(dir), w = cost(s.e, car); for (const t of G) if (t.e === s.e && (t.s - s.s) * dir >= 0) { const c = c0 + Math.abs(t.s - s.s) * w + t.c; if (c < best) { best = c; end = { s, t, dir }; } } relax(dir > 0 ? s.e.b : s.e.a, c0 + (dir > 0 ? s.e.len - s.s : s.s) * w, { s, dir }); }
    let n = 0; while (H.size) { const [k, m] = H.pull(); if (k >= best) break; if (done.has(m)) continue; done.add(m); if (++n % 500 === 0) yield; const d = D.get(m), f = far(m); if (f < nd) { nd = f; near = m; } for (const g of goal.get(m) || []) if (d + g.c < best) { best = d + g.c; end = { n: m, t: g.t, dir: g.dir }; }
      const back = F.get(m)?.s?.e, go = e => { if (e === back) return; /* turning round at the next corner: then rather where it stands */ for (const dir of e.a === m ? [1, -1] : [-1]) if ((dir > 0 ? e.a : e.b) === m && may(e, dir, car)) relax(dir > 0 ? e.b : e.a, d + e.len * cost(e, car), { n: m, e, dir }); }, own = this.arms.get(m); if (own) for (const e of own) go(e); if (big) { const M = big.N.get(m); if (M) for (const e of M.e) if (!own?.some(o => o.c <= 5 && (o.a === e.a && o.b === e.b))) go(e); } } // where every street is known, those are more exact than the overview
    const o = [], whole = !!end; if (!end) { if (!near) return null; end = { n: near }; } if (end.s) o.push(piece(end.s.e, end.s.s, end.t.s)); else { if (end.t) o.push(piece(end.t.e, end.dir > 0 ? 0 : end.t.e.len, end.t.s)); let m = end.n; for (;;) { const f = F.get(m); if (f.s) { o.push(piece(f.s.e, f.s.s, f.dir > 0 ? f.s.e.len : 0)); break; } o.push(piece(f.e, f.dir > 0 ? 0 : f.e.len, f.dir > 0 ? f.e.len : 0)); m = f.n; } o.reverse(); }
    const pts = []; for (const l of o) for (const p of l) { const z = pts.at(-1); if (!z || Math.hypot(z[0] - p[0], z[1] - p[1]) > .4) pts.push(p); } return this.line(pts, whole);
  }
  line(pts, whole) { const d = [0]; for (let i = 1; i < pts.length; i++) d.push(d[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); return { pts, d, len: d.at(-1) || 0, whole }; }
  // q: { x0, z0, x1, z1, car, yaw (which way the car stands), stop() }. Works in small helpings between the pictures; null if there is no street
  async find(q) {
    let o = null; for (const [r, wide] of [[REACH, false], [WIDE, true]]) { const T = await this.load(q, r); if (q.stop?.()) return null; this.now = this.L ? await this.main() : null; const S = this.onto(T, q.x0, q.z0, q.car, q.yaw, wide), G = this.onto(T, q.x1, q.z1, q.car, undefined, wide); if (S.length && G.length) { const g = this.search(S, G, q); let t = performance.now(), e; while (!(e = g.next()).done) if (performance.now() - t > 4) { await pause(); if (q.stop?.()) return null; t = performance.now(); } o = e.value; } if (o?.whole) break; } // cut off here? then once more with the streets further around
    return o && !q.car ? this.line(across(o.pts), o.whole) : o;
  }
}
// On foot you simply cross from one path to the one beside it, where the streets on the map make a long loop to get there: p without such loops
function across(p, wide = 28) {
  const P = []; for (let i = 0; i < p.length; i++) { P.push([p[i][0], p[i][1], 1]); const q = p[i + 1]; if (!q) break; const l = Math.hypot(q[0] - p[i][0], q[1] - p[i][1]), n = Math.floor(l / 8); for (let k = 1; k < n; k++) P.push([p[i][0] + (q[0] - p[i][0]) * k / n, p[i][1] + (q[1] - p[i][1]) * k / n, 0]); }
  const D = [0]; for (let i = 1; i < P.length; i++) D.push(D[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])); const o = []; for (let i = 0; i < P.length; i++) { let b = 0, bw = 0; for (let j = i + 1; j < P.length && D[j] - D[i] < 900; j++) { const l = Math.hypot(P[j][0] - P[i][0], P[j][1] - P[i][1]), s = D[j] - D[i] - l; if (l < wide && s > 70 + l && s > bw) { b = j; bw = s; } } if (P[i][2] || b) o.push([P[i][0], P[i][1]]); if (b) { o.push([P[b][0], P[b][1]]); i = b; } } return o;
}
