// Whoever drives a vehicle too far away to need moving limbs: still figures, made once out of the real people (seated in that vehicle, holding its wheel or bars) and drawn in many copies.
// The people with moving limbs are few (src/play/driving.js: the nearest five cars and six motorbikes); without these here every car beyond that would be empty and every motorbike missing.
import * as THREE from 'three';
import { PEOPLE } from '../../content/people.js';
import { Actor, boneData, NB } from './anim.js';
import { Set as ISet } from '../engine/models.js';
import { propMat } from '../engine/mats.js';
import { seated } from '../play/seats.js';
import { KINDS } from './traffic.js';
const EACH = 4, BIKE = 6, CAP = 24, S = 256; // figures for each kind of vehicle; copies of each; size of the small picture their colours are read from
export const role = k => k === 'auto' ? 'auto' : k === 'taxi' || k === 'bus' ? 'wheel' : KINDS[k].bike ? 'ride' : 'seat';
const small = (img, f) => { const c = new OffscreenCanvas(S, S), x = c.getContext('2d', { willReadFrequently: true }); x.imageSmoothingQuality = 'high'; x.drawImage(img, 0, 0, S, S); const d = x.getImageData(0, 0, S, S).data; if (f) { let n = 0; const m = [0, 0, 0]; for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 150) { n++; for (let k = 0; k < 3; k++) m[k] += d[i + k]; } d.mean = m.map(v => v / Math.max(1, n)); } return d; };
export class Aboard {
  constructor(game) { this.game = game; this.kinds = {}; this.at = undefined; this.busy = 0; this.t = 0; }
  /** the figures for a kind of vehicle, or nothing while there are none yet */
  of(k) { const l = this.kinds[k]; return l?.length ? l : null; }
  /** the figure for this vehicle, always the same one once all are there; if it is known who really drives, a man or a woman to match */
  pick(c, l) { const g = c.av && PEOPLE[c.av]?.g, m = g ? l.filter(f => f.g === g) : l, a = m.length ? m : l; c.lot ??= Math.random(); return c.fig = a[Math.floor(c.lot * a.length)]; }
  begin() { for (const k in this.kinds) for (const f of this.kinds[k]) f.n = 0; }
  put(k, c, it) { const l = this.of(k); if (!l) return; const f = this.pick(c, l); if (f.n < CAP) { it.lit = 0; f.set.put(f.n++, it); } }
  end() { for (const k in this.kinds) for (const f of this.kinds[k]) f.set.end(f.n); this.more(); }
  // one figure at a time, as soon as somebody suitable is there; in another city they are made anew, from the people there
  more() {
    const G = this.game, T = G.traffic, now = G.time, at = G.travel?.id; if (at !== this.at) { this.clear(); this.at = at; this.t = now + 1; } if (this.busy || now < this.t) return; this.t = now + .05;
    for (const k of [...new Set(T.list.map(c => c.kind))].sort((a, b) => (this.kinds[a]?.length || 0) - (this.kinds[b]?.length || 0))) { /* first one for each kind, then the others */ const M = T.models[k], have = this.kinds[k] ??= [], K = KINDS[k]; if (!M?.at.seat_driver || K.boat || K.far || k === 'tram' || k === 'scooter' || have.length >= (K.bike ? BIKE : EACH)) continue; const id = this.who(k, have); if (!id) continue; this.busy = 1; this.make(k, id).then(f => { if (f && this.at === at) have.push(f); else if (f) this.toss(f); }).catch(e => console.warn('figure at the wheel:', id, e)).finally(() => { this.busy = 0; }); return; }
    this.t = now + 1;
  }
  who(k, have) { const G = this.game, avoid = new Set(have.map(f => f.id)); for (let i = 0; i < 10; i++) { const id = G.people.avatar(undefined, avoid, role(k)), A = G.bodies.av[id]; if (A?.ready && !A.free && A.tex[0]?.image?.width && !avoid.has(id)) return id; } return null; }
  async make(k, id) {
    const G = this.game, B = G.bodies, A = B.av[id], C = this.cols ??= new Map(); let g;
    if (!C.has(id)) await G.gfx.ready.job(() => { C.set(id, { c: small(A.tex[0].image), h: A.tex[2]?.image && small(A.tex[2].image, true) }); return true; });
    await G.gfx.ready.job(() => { g = this.shape(k, A, C.get(id)); return true; }); if (!g) return null;
    this.mat ??= propMat({ inst: true, tilt: 1, vcol: 1, own: 1, rough: .78, spec: .6, a2c: false }); const set = new ISet([{ geo: g, m: this.mat }], CAP, G.gfx, G.gfx.scene, { env: 0 }); await G.gfx.ready.meshes?.(set.ms); return { id, g: A.P.g, set, n: 0 };
  }
  /** seats the person in a vehicle standing at 0, 0 and keeps the shape: points, directions, and at each point the colour of the skin, the clothes or the hair there */
  shape(k, A, { c, h }) {
    const G = this.game, B = G.bodies, row = B.rows.pop(); if (row === undefined) return null; const a = new Actor(A.skel, row), v = { kind: k, K: KINDS[k], bike: KINDS[k].bike, x: 0, y: 0, z: 0, yaw: 0, a: 0, roll: 0, pitch: 0, steer: 0, v: 9 };
    a.s = A.P.s || 1; a.play('drive', { fade: .01, t: .4 }); seated(a, v, G.traffic.models[k], 'seat_driver', true, { stopped: 0 }); a.step(.05); a.pose(.05, 1); const m = boneData.slice(row * NB * 12, (row + 1) * NB * 12); B.rows.push(row);
    const [body, hair] = A.lods[2].ms.map(q => q.geometry), P = body.attributes.position, N = body.attributes.normal, U = body.attributes.uv, J = body.attributes.aJ, W = body.attributes.aW, n = P.count, pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), col = new Float32Array(n * 3), clear = new Uint8Array(n), mane = new Uint8Array(n), bi = body.index.array, hi = hair && h ? hair.index.array : []; for (const i of hi) mane[i] = 1;
    for (let i = 0; i < n; i++) { const p = [P.getX(i), P.getY(i), P.getZ(i)], q = [N.getX(i), N.getY(i), N.getZ(i)]; let s = 0; for (let j = 0; j < 4; j++) { const w = W.getComponent(i, j); if (!w) continue; s += w; const o = J.getComponent(i, j) * 12; for (let r = 0; r < 3; r++) { const e = o + r * 4; pos[i * 3 + r] += w * (m[e] * p[0] + m[e + 1] * p[1] + m[e + 2] * p[2] + m[e + 3]); nor[i * 3 + r] += w * (m[e] * q[0] + m[e + 1] * q[1] + m[e + 2] * q[2]); } }
      for (let r = 0; r < 3; r++) pos[i * 3 + r] /= s || 1; const x = Math.min(S - 1, Math.max(0, Math.floor(U.getX(i) * S))), y = Math.min(S - 1, Math.max(0, Math.floor(U.getY(i) * S))), e = (y * S + x) * 4, d = mane[i] ? h : c, no = mane[i] && d[e + 3] < 80; if (no) clear[i] = 1; for (let r = 0; r < 3; r++) col[i * 3 + r] = (no ? d.mean[r] : d[e + r]) / 255; }
    const ix = [...bi]; for (let i = 0; i < hi.length; i += 3) if (clear[hi[i]] + clear[hi[i + 1]] + clear[hi[i + 2]] < 2) ix.push(hi[i], hi[i + 1], hi[i + 2]);
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.setIndex(ix); return g;
  }
  toss(f) { for (const m of f.set.ms) { m.parent?.remove(m); m.geometry.dispose(); } }
  clear() { for (const k in this.kinds) for (const f of this.kinds[k]) this.toss(f); this.kinds = {}; this.cols?.clear(); }
}
