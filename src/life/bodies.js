// The cast: loads avatars on demand and draws everyone, picking a level of detail by distance.
import * as THREE from 'three';
import { skinMat } from '../engine/mats.js';
import { Skel, ClipSet, Actor, uploadBones, moveBones, MAXP } from './anim.js';
import { PEOPLE } from '../../content/people.js';
import { Bags } from './bags.js';
import { parse } from './figure.js';
import { pieces, join, painting, hold } from './mix.js';
const MAX = MAXP, FR = new THREE.Frustum(), M4 = new THREE.Matrix4(), SP = new THREE.Sphere();
const tex = (url, srgb) => new Promise(ok => { fetch(url).then(r => r.ok ? r.blob() : Promise.reject()).then(b => createImageBitmap(b, { imageOrientation: 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' })).then(b => { const t = new THREE.Texture(b); t.flipY = false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.needsUpdate = true; ok(t); }).catch(() => ok(null)); });
const blank = () => { const t = new THREE.DataTexture(new Uint8Array([128, 128, 255, 255]), 1, 1); t.needsUpdate = true; return t; };
export class Bodies {
  constructor(gfx) { this.gfx = gfx; this.av = {}; this.loading = {}; this.rows = Array.from({ length: MAX }, (_, i) => MAX - 1 - i); this.list = []; this.frame = 0; this.detail = [16, 38]; this.bags = new Bags(gfx); gfx.moved.push(moveBones); }
  async init() { const [m, f] = await Promise.all([ClipSet.load('m'), ClipSet.load('f')]); this.sets = { m, f }; }
  load(id) { return this.loading[id] ??= this._load(id).then(A => this.av[id] = A, e => { delete this.loading[id]; throw e; }); }
  // the shape and the pictures of a figure: from the files with its name, or, for a character somebody made, put together here
  async file(id, P) { const base = 'assets/people/' + (P.base || id), [buf, c, n, h] = await Promise.all([fetch(base + '.bin').then(r => r.arrayBuffer()), tex('assets/people/' + id + '_c.webp'), tex(base + '_n.webp'), P.hair ? tex((P.hairOf ? 'assets/people/' + P.hairOf : base) + '_h.webp') : null]); return { ...parse(buf), c, n, h }; }
  // the many residents get smaller pictures than the players: 4 or 8 MB each instead of 15
  async made(look, res) { hold(1); try { const q = await pieces(look), R = this.gfx.ready, w = painting(this.gfx.r, q, q.look, null, res ? this.gfx.T.res || .5 : 1); let M, J; await R.job(ms => { const t = performance.now(); do { const s = w.next(); if (s.done) { M = s.value; return true; } } while (performance.now() - t < ms * .4); return false; }); await R.job(() => { J = join(q); return true; }); return { ...J, c: M.c, n: M.n, h: M.h, free: () => M.free() }; } finally { hold(-1); } }
  async _load(id) {
    const P = PEOPLE[id], F = await (P.mix ? this.made(P.mix, P.res) : this.file(id, P)), { c, n, h } = F;
    const a2c = this.gfx.T.msaa > 0; const dye = P.dye && c && { c: new THREE.Vector4(...P.dye.from, 1024 / c.image.height), f: new THREE.Vector3(P.dye.near, P.dye.light || 0, P.dye.all || 0) }; /* cloth that is added to a figure lies below its own 1024 lines */ const A = { id, P, tex: [c, n, h], free: F.free, skel: new Skel(F, this.sets[P.g]), lods: [], n: [0, 0, 0], m0: skinMat({ c, n: n || blank(), h, dye, nrm: true }, false, a2c), m1: skinMat({ c, n: n || blank(), h, dye }, false, a2c), mh: h ? skinMat({ c, n: n || blank(), h }, true, a2c) : null };
    F.lods.forEach((L, l) => { const g = new THREE.InstancedBufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(L.pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(L.nor, 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(L.uv, 2, true)); g.setAttribute('aJ', new THREE.BufferAttribute(L.joint, 4, false)); g.setAttribute('aW', new THREE.BufferAttribute(L.weight, 4, true)); const ix = L.index, R = new THREE.InstancedBufferAttribute(new Float32Array(24 * 4), 4); R.setUsage(THREE.DynamicDrawUsage); g.setAttribute('iR', R); g.instanceCount = 0;
      const mk = (from, n, mat, order) => { const q = new THREE.InstancedBufferGeometry(); for (const k in g.attributes) q.setAttribute(k, g.attributes[k]); q.setIndex(new THREE.BufferAttribute(ix.slice(from, from + n), 1)); q.instanceCount = 0; const m = new THREE.Mesh(q, mat); m.frustumCulled = false; m.matrixAutoUpdate = false; m.renderOrder = order; m.userData.aboard = 1; this.gfx.scene.add(m); m.visible = false; if (l < 2) m.userData.noRefl = l === 0 ? 0 : 0; return m; }; const Lk = { R, ms: [mk(0, L.i[0], l === 0 ? A.m0 : A.m1, 0)] }; if (A.mh && L.i[1]) Lk.ms.push(mk(L.i[0], L.i[1], A.mh, 1)); A.lods.push(Lk);
      if (l === 1) { const S = A.sh = { R: new THREE.InstancedBufferAttribute(new Float32Array(24 * 4), 4), ms: [], n: 0 }; S.R.setUsage(THREE.DynamicDrawUsage); for (const s of Lk.ms) { const q = new THREE.InstancedBufferGeometry(); for (const k in g.attributes) q.setAttribute(k, k === 'iR' ? S.R : g.attributes[k]); q.setIndex(s.geometry.index); q.instanceCount = 0; const m = new THREE.Mesh(q, s.material.userData.depth); m.frustumCulled = false; m.matrixAutoUpdate = false; m.userData.lodOnly = [0, 1]; this.gfx.cast(m, s.material.userData.depth); S.ms.push(m); } } });
    await this.gfx.ready?.meshes([...A.lods.flatMap(L => L.ms), ...(A.sh?.ms || [])]); A.ready = true; return A;
  }
  /** characters of a place you have left go out of memory; those still on somebody stay */
  drop(ids) { const S = this.gfx.scene, D = new Set(); for (const id of ids) { const A = this.av[id]; if (!A?.ready || this.list.some(a => a.av === A)) continue; for (const m of [...A.lods.flatMap(L => L.ms), ...(A.sh?.ms || [])]) { m.visible = false; m.parent?.remove(m); this.gfx.uncast(m); m.geometry.dispose(); D.add(m.material).add(m.material.userData?.depth); } if (A.free) A.free(); else for (const t of A.tex) t?.dispose(); delete this.av[id]; delete this.loading[id]; } D.delete(undefined); for (const m of D) m.dispose(); }
  // a new body to animate; returns once the avatar is loaded
  async spawn(id, tint) { const A = await this.load(id); const row = this.rows.pop(); if (row === undefined) return null; const a = new Actor(A.skel, row); a.av = A; a.tint = tint || [0, 0, 0]; a.id = id; a.show = true; a.s = A.P.s || 1; this.list.push(a); return a; }
  free(a) { const i = this.list.indexOf(a); if (i >= 0) { this.list.splice(i, 1); this.rows.push(a.row); } }
  update(dt, cam) {
    this.frame++; FR.setFromProjectionMatrix(M4.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); const cx = cam.position.x, cy = cam.position.y, cz = cam.position.z; for (const k in this.av) { const A = this.av[k]; if (A.lods) { A.n[0] = A.n[1] = A.n[2] = 0; A.sh.n = 0; } } this.drawn = 0;
    for (const a of this.list) {
      a.step(dt); a.acc += dt; const d = Math.hypot(a.x - cx, a.y + 1 - cy, a.z - cz); a.dist = d; SP.center.set(a.x, a.y + .95, a.z); SP.radius = 1.25; const vis = a.show && d < 190 && FR.intersectsSphere(SP), sh = a.show && d < 42 && !a.flat; a.vis = vis; if (!vis && !sh && !a.hero) continue;
      const rate = a.hero || d < 22 ? 1 : d < 45 ? 2 : d < 90 ? 3 : 5; if ((this.frame + a.row) % rate === 0 || !a.posed) { a.pose(Math.min(a.acc, .2), d < 26 || a.hero ? 0 : 1); a.acc = 0; a.posed = true; }
      const A = a.av, l = a.hero || d < this.detail[0] ? 0 : d < this.detail[1] ? 1 : 2; if (vis && A.n[l] < 24) { A.lods[l].R.array.set([a.row + (a.wet ? .25 : 0), a.tint[0], a.tint[1], a.tint[2]], A.n[l]++ * 4); this.drawn++; } if (sh && A.sh.n < 24) A.sh.R.array.set([a.row, 0, 0, 0], A.sh.n++ * 4);
    }
    for (const k in this.av) { const A = this.av[k]; if (!A.lods) continue; A.lods.forEach((L, l) => { const n = A.n[l]; for (const m of L.ms) { m.visible = n > 0; m.geometry.instanceCount = n; } if (n) L.R.needsUpdate = true; }); for (const m of A.sh.ms) { m.geometry.instanceCount = A.sh.n; m.userData.off = !A.sh.n; } if (A.sh.n) A.sh.R.needsUpdate = true; } this.bags.update(this.list, this.held); uploadBones();
  }
}
