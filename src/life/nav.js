// Where people walk (pavements, crossings, lanes, park paths, promenade, pier) and when crossings are green.
import { NODES, NV, NH, VX, HZ, vHalf, hHalf, hasV, node, LANES, BLOCKS, EDGE, ISLE, BEACH, PIER, groundY } from '../world/plan.js';
import { clamp } from '../engine/util.js';
export const IN = 2.55; // walking line: metres in from the kerb
const G = 17, A = 2.6, R = 1.6, CYCLE = 2 * (G + A + R);
// signal state of a crossing for north-south (ns) or east-west traffic: 'g' 'a' 'r'; and seconds since that green began
export function light(n, ns, t) { const q = (t + n.off * CYCLE) % CYCLE, p = ns ? q : (q + CYCLE / 2) % CYCLE; return p < G ? 'g' : p < G + A ? 'a' : 'r'; }
export function walkSign(n, ns, t) { if (n.signal === false) return true; /* a crossing without lights */ const q = (t + n.off * CYCLE) % CYCLE, p = ns ? q : (q + CYCLE / 2) % CYCLE; return p > .8 && p < 7.5; } // people walking in this direction may start now
export class Nav {
  constructor(city) {
    this.nodes = []; this.edges = []; this.city = city; const P = {}, q = (n, sx, sz) => P[n.i + ',' + n.j + ',' + sx + ',' + sz] ??= this.node(n.x + sx * (n.hv + IN), n.z + sz * (n.hh + IN)); const L = (a, b, w, o) => this.edge(a, b, w, o);
    for (const n of NODES) { for (const [arm, a, b, ns] of [['n', [-1, -1], [1, -1], 0], ['s', [-1, 1], [1, 1], 0], ['w', [-1, -1], [-1, 1], 1], ['e', [1, -1], [1, 1], 1]]) { const p = q(n, ...a), r = q(n, ...b); if (!n.arms[arm]) L(p, r, .9, {}); else if (n.signal) L(p, r, 1.1, { cross: n, ns }); }
      const e = node(n.i + 1, n.j), s = node(n.i, n.j + 1); if (e) for (const z of [-1, 1]) L(q(n, 1, z), q(e, -1, z), .85, { side: z }); if (s && n.arms.s) for (const x of [-1, 1]) L(q(n, x, 1), q(s, x, -1), .85, { side: x }); }
    for (const l of LANES) { const z = (l.z0 + l.z1) / 2, a = this.onto(l.x0 + IN, z), b = this.onto(l.x1 - IN, z); const m = this.node((l.x0 + l.x1) / 2, z); L(a, m, 1.9, { lane: 1 }); L(m, b, 1.9, { lane: 1 }); }
    const pk = city.park; if (pk) city.pathPts.forEach((p, i) => { let prev = null; for (let k = 0; k < p.length; k += 4) { const e = k === 0 || k + 4 >= p.length, pt = k + 4 >= p.length ? p.at(-1) : p[k]; const outside = pt[0] < pk.x0 || pt[0] > pk.x1 || pt[1] < pk.z0 || pt[1] > pk.z1; const n = e && outside ? this.onto(pt[0], pt[1]) : this.nodes.find(v => v.park && Math.hypot(v.x - pt[0], v.z - pt[1]) < 3.2) || Object.assign(this.node(pt[0], pt[1]), { park: 1 }); if (prev && prev !== n) L(prev, n, i < 2 ? 1.1 : .7, { park: 1 }); prev = n; } });
    // the seafront: a second line along the sea wall, the pier and a stroll on the sand
    const zz = EDGE.z1 + 13.6; let prev = null; const sea = []; for (let x = EDGE.x0 + 10; x <= EDGE.x1 - 10; x += 60) { const n = this.node(x, zz), o = this.onto(x, EDGE.z1 + IN); L(n, o, 1.5, { sea: 1 }); if (prev) L(prev, n, 2, { sea: 1 }); prev = n; sea.push(n); }
    const pr = this.onto(PIER.x0 + 9, zz), p1 = this.node(PIER.x0 + 9, PIER.z0 + 20), p2 = this.node(PIER.x0 + 9, PIER.z1 - 26), p3 = this.node(PIER.x0 + 4, PIER.z1 - 7), p4 = this.node(PIER.x1 - 4, PIER.z1 - 7); for (const [a, b] of [[pr, p1], [p1, p2], [p2, p3], [p3, p4], [p4, p2]]) L(a, b, 2.6, { pier: 1 });
    let q0 = null; for (let i = 0; i < sea.length; i += 1) { const s = sea[i]; if (Math.abs(s.x - 50) < 25) { q0 = null; continue; } const b = this.node(s.x + 8, BEACH.z0 + 9 + (i % 3) * 4); L(s, b, 1.5, { beach: 1 }); if (q0) L(q0, b, 3, { beach: 1 }); q0 = b; }
    // Meridian Square: diagonals over the open plaza
    for (const B of BLOCKS) if (B.D.layout === 'plaza') { const c = this.node(B.b.x0 + 24, B.b.z1 - 22); for (const [x, z] of [[B.k.x0 + IN, B.k.z1 - IN - 2], [B.k.x0 + IN, B.b.z0 + 27], [B.k.x0 + 34, B.k.z1 - IN], [B.k.x0 + 62, B.k.z1 - IN]]) L(c, this.onto(x, z), 3.2, { plaza: 1 }); const d = this.node(B.b.x0 + 50, B.b.z0 + 40); L(c, d, 3, { plaza: 1 }); L(d, this.onto(B.k.x0 + 54, B.k.z1 - IN), 2.5, { plaza: 1 }); this.plaza = c; }
    // doors hang off the nearest pavement
    for (const d of city.doors) { let best = null, bd = 5.5; for (const e of this.edges) { if (e.cross) continue; const t = this.proj(e, d.p[0], d.p[2]), x = e.a.x + (e.b.x - e.a.x) * t, z = e.a.z + (e.b.z - e.a.z) * t, k = Math.hypot(x - d.p[0], z - d.p[2]); if (k < bd) { bd = k; best = [e, t]; } } if (best) { d.e = best[0]; d.t = best[1]; (best[0].doors ??= []).push(d); } }
    for (const e of this.edges) { const x = (e.a.x + e.b.x) / 2, z = (e.a.z + e.b.z) / 2, B = BLOCKS.find(b => x > b.k.x0 - 8 && x < b.k.x1 + 8 && z > b.k.z0 - 8 && z < b.k.z1 + 8); e.busy = e.pier ? 1.1 : e.beach ? .35 : e.sea ? .9 : B ? B.D.busy : .3; if (e.lane) e.busy = 1.3; }
  }
  node(x, z) { const n = { x, z, e: [], id: this.nodes.length }; this.nodes.push(n); return n; }
  edge(a, b, w, o) { const d = Math.hypot(b.x - a.x, b.z - a.z); if (d < .05) return null; const e = { a, b, w, len: d, dx: (b.x - a.x) / d, dz: (b.z - a.z) / d, ...o }; this.edges.push(e); a.e.push(e); b.e.push(e); return e; }
  proj(e, x, z) { return clamp(((x - e.a.x) * e.dx + (z - e.a.z) * e.dz) / e.len); }
  onto(x, z) { let best = null, bd = 1e9; for (const e of this.edges) { if (e.cross) continue; const t = this.proj(e, x, z), d = Math.hypot(e.a.x + (e.b.x - e.a.x) * t - x, e.a.z + (e.b.z - e.a.z) * t - z); if (d < bd) { bd = d; best = [e, t]; } } const [e, t] = best; if (t * e.len < 2) return e.a; if ((1 - t) * e.len < 2) return e.b; // split the pavement here
    const n = this.node(e.a.x + (e.b.x - e.a.x) * t, e.a.z + (e.b.z - e.a.z) * t), b = e.b; b.e.splice(b.e.indexOf(e), 1); const { a, b: _b, w, len, dx, dz, ...o } = e; e.b = n; e.len *= t; n.e.push(e); this.edge(n, b, w, o); return n; }
  near(x, z, max = 1e9, f) { let best = null, bd = max; for (const e of this.edges) { if (f && !f(e)) continue; const t = this.proj(e, x, z), d = Math.hypot(e.a.x + (e.b.x - e.a.x) * t - x, e.a.z + (e.b.z - e.a.z) * t - z); if (d < bd) { bd = d; best = { e, t, d }; } } return best; }
  // shortest way between two points, as nodes
  path(x0, z0, x1, z1) { const s = this.near(x0, z0), g = this.near(x1, z1); if (!s || !g) return []; const D = new Map(), F = new Map(), Q = []; const push = (n, d, f) => { if (d < (D.get(n) ?? 1e9)) { D.set(n, d); F.set(n, f); Q.push([d + Math.hypot(n.x - x1, n.z - z1), n]); } }; push(s.e.a, s.t * s.e.len, null); push(s.e.b, (1 - s.t) * s.e.len, null); const seen = new Set(); while (Q.length) { let m = 0; for (let i = 1; i < Q.length; i++) if (Q[i][0] < Q[m][0]) m = i; const n = Q.splice(m, 1)[0][1]; if (seen.has(n)) continue; seen.add(n); if (n === g.e.a || n === g.e.b) { const p = [n]; let c = n; while ((c = F.get(c))) p.unshift(c); return p; } for (const e of n.e) push(e.a === n ? e.b : e.a, D.get(n) + e.len + (e.cross ? 6 : 0), n); } return []; }
}
// the pavements of a real city (roads.js), with a grid to find the nearest one
class Ways extends Nav {
  near(x, z, max = 400, f) { const { grid, S } = this.ways; let best = null, bd = max; const ci = Math.floor(x / S), cj = Math.floor(z / S); for (let r = 0; r * S < max + S; r++) { if (best && (r - 1) * S > bd) break; for (let i = ci - r; i <= ci + r; i++) for (let j = cj - r; j <= cj + r; j += r && Math.abs(i - ci) !== r ? 2 * r : 1) for (const e of grid.get(i * 65536 + j) || []) { if (f && !f(e)) continue; const t = this.proj(e, x, z), d = Math.hypot(e.a.x + (e.b.x - e.a.x) * t - x, e.a.z + (e.b.z - e.a.z) * t - z); if (d < bd) { bd = d; best = { e, t, d }; } } } return best; }
  // everything within r metres, for filling the streets
  around(x, z, r) { const { grid, S } = this.ways, l = new Set(); for (let i = Math.floor((x - r) / S); i <= Math.floor((x + r) / S); i++) for (let j = Math.floor((z - r) / S); j <= Math.floor((z + r) / S); j++) for (const e of grid.get(i * 65536 + j) || []) l.add(e); return l; }
  path(x0, z0, x1, z1) { // the nearest way first (a heap); if the other end cannot be reached, as close to it as possible
    const s = this.near(x0, z0), g = this.near(x1, z1); if (!s || !g) return []; const D = new Map(), F = new Map(), H = [], far = n => Math.hypot(n.x - x1, n.z - z1); let best = null, bd = 1e9, count = 0;
    const put = (k, n) => { let i = H.length; H.push([k, n]); while (i) { const p = (i - 1) >> 1; if (H[p][0] <= H[i][0]) break; [H[p], H[i]] = [H[i], H[p]]; i = p; } }, pull = () => { const o = H[0], l = H.pop(); if (H.length) { H[0] = l; let i = 0; for (;;) { let m = i * 2 + 1; if (m >= H.length) break; if (m + 1 < H.length && H[m + 1][0] < H[m][0]) m++; if (H[i][0] <= H[m][0]) break; [H[m], H[i]] = [H[i], H[m]]; i = m; } } return o[1]; };
    const push = (n, d, f) => { if (d < (D.get(n) ?? 1e9)) { D.set(n, d); F.set(n, f); put(d + far(n), n); } }; push(s.e.a, s.t * s.e.len, null); push(s.e.b, (1 - s.t) * s.e.len, null); const seen = new Set(); while (H.length && count++ < 6000) { const n = pull(); if (seen.has(n)) continue; seen.add(n); const q = far(n); if (q < bd) { bd = q; best = n; } if (n === g.e.a || n === g.e.b) { best = n; break; } for (const e of n.e) push(e.a === n ? e.b : e.a, D.get(n) + e.len + (e.cross ? 6 : 0), n); }
    const p = []; for (let c = best; c; c = F.get(c)) p.unshift(c); return p; }
}
export const waysOf = (walks, city) => Object.assign(Object.create(Ways.prototype), { ways: walks, nodes: walks.nodes, edges: walks.edges, city });
export const footY = (x, z) => groundY(x, z);
