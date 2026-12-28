// Pieces of a real city that are made by hand and stand among the houses from the map: a campus, a landmark, a railway station. The place's data lists them:
//   data.sites = [{ id, x, z, takes: [[x, z], ...], hollow, *build(S) }]
// x, z: the 250 m cell this point lies in builds the piece and throws it away again. takes: points inside houses of the map that this piece stands in for.
// hollow: you can see or walk into it, so the simple picture of those houses that is there for the distance has to go as well while it stands.
// build is a generator: a `yield` after every bit of work of a millisecond or two. S is a SiteKit:
import * as THREE from 'three';
import { mats } from '../engine/mats.js';
import { Mesher, Glazer, Face, L } from '../engine/mesher.js';
import { rng, hex as c } from '../engine/util.js';
import { clockwise } from './offices.js';
import { solidsOf } from './shapes.js';
import * as signs from './signs.js';
export class SiteKit {
  constructor(live, cell, seed = 1) { this.live = live; this.gfx = live.gfx; this.game = live.game; this.c = cell; this.sheets(); this.panes = []; this.r = rng(seed); this.boards = null; }
  sheets() { const at = [this.c.ci * 250, this.c.cj * 250], M = () => new Mesher(...at); this.M = M(); this.G = new Glazer(); this.under = M(); this.over = M(); this.I = M(); }
  // furniture of the street or of a room: a model from assets/props, at height y. k: 0 to 1, a little lighter or darker; flat: no shadow
  put(n, x, z, a = 0, s = 1, y = 0, o = {}) { const q = { x, y, z, a, s, c: o.c || [1, 1, 1] }; if (o.flat) q.flat = 1; (this.c.items[n] ??= []).push(q); if (!o.free) solidsOf(n, x, y, z, a, s, p => this.solid(p)); return q; }
  // everything made so far moves up: built for the flat, standing on a hill
  lift(y) { for (const m of [this.M, this.G, this.I, this.under, this.over]) for (let i = 1; i < m.p.n; i += 3) m.p.a[i] += y; for (const p of this.panes) if (p.position) p.position.y += y; for (const s of this.c.solids) s.h += y; for (const l of this.c.lamps) l.y += y; for (const n in this.c.items) for (const q of this.c.items[n]) q.y += y; }
  // what you run into: see solids.js
  solid(s) { const q = this.live.solids.add(s); this.c.solids.push(q); return q; }
  // a turned box to run into, between two points of a line, t thick
  wall(ax, az, bx, bz, t, h) { const w = Math.hypot(bx - ax, bz - az); if (w < .02) return; return this.solid({ cx: (ax + bx) / 2, cz: (az + bz) / 2, w: w / 2, d: t / 2, a: Math.atan2(-(bz - az) / w, (bx - ax) / w), h }); }
  // a house with this outline: nothing goes through it, and no lamp shines through
  house(p, h) { (this.c.built ??= []).push(p); const l = []; this.live.block({ p, h }, l); for (const s of l) this.solid(s); this.live.fill(this.c.mask, p, this.c.ci * 250, this.c.cj * 250); }
  lamp(x, y, z, rgb = [3.4, 2.9, 2.2], rad = 24) { this.c.lamps.push({ x, y, z, r: rgb[0], g: rgb[1], b: rgb[2], rad }); }
  seat(x, y, z, a, h = .46, kind = 'bench', o = {}) { const s = { x, y, z, a, h, kind, ...o }; this.c.seats.push(s); return s; }
  park(kind, x, z, a, col, o = {}) { this.c.parked.push({ x, y: 0, z, a, s: 1, kind, c: col || [.93, .93, .92], plate: this.r.i(100, 999), ...o }); }
  free(x, z, d) { const [a, b] = this.live.solids.push(x, z, d, .1, true); return Math.abs(a - x) + Math.abs(b - z) < .01; }
  // writing in any script (signs.js). o: { text, sub, w, h, colours, font, lit, at: [x, y, z], n: yaw or [nx, nz], d, back }
  board(o) { signs.init(this.gfx); this.boards ??= new signs.Boards(); this.boards.add(o, o.at, o.n ?? 0, o); }
  // one side of something at any angle: x to the right along it as you look at it, y up, z towards you
  face(x, z, yaw, w = 1) { const n = [Math.sin(yaw), Math.cos(yaw)]; return new Face(this.M, this.G, x, z, [n[1], -n[0], n[0], n[1]], w); }
  // the streets of the map around a point (those that are loaded)
  *streets(x, z, r, most = 9) { for (const cells of this.live.town.got.values()) for (const c of cells) for (const s of c.r) { if (s.c > most || s.f & 3) continue; const p = s.p; for (let i = 0; i < p.length; i += 2) if (Math.abs(p[i] - x) < r && Math.abs(p[i + 1] - z) < r) { yield s; break; } } }
  // the house of the map around a point, clockwise as office() wants it: { p, h, k, n }
  mapHouse(x, z) { for (const cells of this.live.town.got.values()) for (const c of cells) for (const b of c.b) { const p = b.p; if (Math.abs(p[0] - x) > 250 || Math.abs(p[1] - z) > 250) continue; let q = false; for (let i = 0, n = p.length, j = n - 2; i < n; j = i, i += 2) if ((p[i + 1] > z) !== (p[j + 1] > z) && x < (p[j] - p[i]) * (z - p[i + 1]) / (p[j + 1] - p[i + 1]) + p[i]) q = !q; if (q) return { ...b, p: clockwise(p) }; } return null; }
  // houses of the map near a point, and whether a point lies in one of them or closer than d
  houses(x, z, r) { const l = []; for (const cells of this.live.town.got.values()) for (const c of cells) for (const b of c.b) if (b.k !== 16 && Math.abs(b.p[0] - x) < r && Math.abs(b.p[1] - z) < r) l.push(b.p); return l; }
  inHouse(l, x, z, d = 0) { for (const p of l) { if (Math.abs(p[0] - x) > 130 || Math.abs(p[1] - z) > 130) continue; let q = false; for (let i = 0, n = p.length, j = n - 2; i < n; j = i, i += 2) { const ax = p[j], az = p[j + 1], dx = p[i] - ax, dz = p[i + 1] - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1))); if (Math.hypot(ax + dx * t - x, az + dz * t - z) < d) return true; if ((p[i + 1] > z) !== (p[j + 1] > z) && x < (p[j] - p[i]) * (z - p[i + 1]) / (p[j + 1] - p[i + 1]) + p[i]) q = !q; } if (q) return true; } return false; }
  // painted ground: an area [x, z, x, z, ...] or a line w metres wide; on top (over the streets) or not
  area(p, la, col, top) { this.live.town.area(top ? this.over : this.under, [p], 0, la, col); }
  band(p, w, la, col, o = {}) { this.live.town.band(o.top ? this.over : this.under, p, w, 0, la, col, o.off || 0, o.ends ?? false); }
  // a kerb along both sides (or one: side 1 or -1) of a street, left out where other streets come in; paint: yellow and black
  *kerb(s, list, o = {}) {
    const p = s.p, h = s.w / 2 + (o.off || 0), rest = list.filter(q => q !== s && q.c < 10), A = o.paint ? [c(0xe8b81a), c(0x26262a)] : [c(0xb9b5ab), c(0xb9b5ab)]; let D = 0, n = 0; for (let i = 0; i + 3 < p.length; i += 2) { const dx = p[i + 2] - p[i], dz = p[i + 3] - p[i + 1], w = Math.hypot(dx, dz); if (w < .3) continue; const ux = dx / w, uz = dz / w, st = o.paint ? 1 : 2, m = Math.max(1, Math.round(w / st)), q = w / m; for (let k = 0; k < m; k++, D++) for (const e of o.side ? [o.side] : [-1, 1]) { const x = p[i] + ux * (k + .5) * q - uz * e * (h + .09), z = p[i + 1] + uz * (k + .5) * q + ux * e * (h + .09); if (rest.length && this.gap(rest, x, z) < .35) continue; this.M.obox([x, z, ux, uz, -uz, ux], -q / 2, 0, -.09, q / 2, o.h || .16, .09, L.concrete, A[D % 2]); if (++n % 40 === 0) yield; } }
  }
  // how far a point is from the edge of the nearest street in a list
  gap(list, x, z) { let b = 1e9; for (const s of list) { const p = s.p; for (let i = 0; i + 3 < p.length; i += 2) { const ax = p[i], az = p[i + 1], dx = p[i + 2] - ax, dz = p[i + 3] - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1))), d = Math.hypot(ax + dx * t - x, az + dz * t - z) - s.w / 2; if (d < b) b = d; } } return b; }
  // lists of the whole place, for content/activities/around.js; what is in them goes with the cell. staff: { x, y, z, yaw, role, clip }, somebody who works here. stall: { k, title, x, z, list }, something is sold here.
  // flow: { x, z, n }, a door office workers use. booms: barriers that open for whoever comes. blocks: houses with rooms of their own (block.js)
  add(list, o) { const l = this.live[list] ??= []; l.push(o); this.gone(() => { const i = l.indexOf(o); if (i >= 0) l.splice(i, 1); o.end?.(); }); return o; }
  staff(o) { return this.add('staff', o); } stall(o) { return this.add('stalls', o); }
  // something that has to be told when the cell goes
  gone(f) { (this.c.free ??= []).push(f); }
  mesh(m, mat, u = {}, order) { if (!m.v) return null; const q = new THREE.Mesh(m.geo(), mat); q.matrixAutoUpdate = false; Object.assign(q.userData, u); if (order !== undefined) q.renderOrder = order; this.gfx.scene.add(q); this.c.o.m.push(q); return q; }
  // everything drawn so far becomes meshes that go with the cell
  *finish() {
    const w = this.mesh(this.M, mats.wall, { env: 1 }); if (w) this.gfx.cast(w, mats.depth); yield; const g = this.mesh(this.G, mats.glass, { env: 1 }); if (g) this.gfx.cast(g, mats.depthPlain); yield; this.mesh(this.under, mats.paved, { noRefl: 1, env: 1 }, this.low || .8); /* low: painted before the ground of other sites */ this.mesh(this.over, mats.paved, { noRefl: 1, env: 1 }, 1.5); yield; const i = this.mesh(this.I, mats.wall2, { env: 1 }); if (i) this.gfx.cast(i, mats.depth); yield;
    if (this.panes.length) { const q = panes(this.gfx, this.panes); this.c.o.m.push(q); } if (this.boards) { const m = this.boards.mesh(), b = this.boards; if (m) { this.gfx.scene.add(m); this.c.o.m.push(m); this.gone(() => b.free()); } } this.sheets(); this.panes = []; this.boards = null; yield;
  }
}
// sheets of real glass, each four corners
let PM = null; export function panes(gfx, l) { const p = [], n = [], ix = []; for (const q of l) { const v = p.length / 3, [a, b, , d] = q, u = new THREE.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]).cross(new THREE.Vector3(d[0] - a[0], d[1] - a[1], d[2] - a[2])).normalize(); for (const t of q) { p.push(...t); n.push(u.x, u.y, u.z); } ix.push(v, v + 1, v + 2, v, v + 2, v + 3); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setIndex(ix); g.computeBoundingSphere(); const m = new THREE.Mesh(g, PM ??= mats.paneFactory()); m.matrixAutoUpdate = false; m.renderOrder = 4; gfx.scene.add(m); return m; }
export { Face, L };
