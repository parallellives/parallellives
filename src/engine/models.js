// Loads GLB models and draws many copies of them with instancing and levels of detail.
import * as THREE from 'three';
import { GLTFLoader } from '../../vendor/addons/GLTFLoader.js';
import { propMat } from './mats.js';
import { U } from './gfx.js';
const O = U.uO.value, all = []; // every list of places on the graphics card, counted from O
const loader = new GLTFLoader(), cache = new Map();
export const glb = url => { if (!cache.has(url)) cache.set(url, loader.loadAsync(url).catch(e => { console.warn('model missing:', url, e?.message || e); return null; })); return cache.get(url); };
const lin = v => Math.sqrt(Math.max(0, v));
const plain = t => { if (t) { t.colorSpace = THREE.NoColorSpace; t.anisotropy = 4; } return t; };
export function convert(m, o = {}) { // glTF material -> our lit material
  const n = (m.name || '').toLowerCase(), leaf = n.includes('leaf'), bill = /^tree_/.test(n) /* a picture of the whole tree on crossed cards, for far away */, glass = n === 'glass' || (m.transparent && !m.alphaTest && m.opacity < .9), cut = !leaf && !glass && (m.alphaTest > 0 || m.transparent);
  return propMat({ vcol: leaf && m.vertexColors, bill, palm: leaf && !m.map, ring: n === 'bark' && !m.map, map: plain(m.map), normalMap: plain(m.normalMap), rmMap: plain(m.roughnessMap || m.metalnessMap), rough: m.roughness ?? .7, metal: m.metalness ?? 0, color: [lin(m.color.r), lin(m.color.g), lin(m.color.b)], emi: m.emissive ? [m.emissive.r, m.emissive.g, m.emissive.b].map(v => v * (m.emissiveIntensity || 1)) : null, leaf, glass, cut, alpha: glass ? Math.min(m.opacity, .4) : 1, tint: leaf || n === 'cloth' || o.tint, trans: n === 'cloth' ? .4 : 0, sway: o.sway || 0, side: m.side === 2 || cut ? 2 : 0, ...o });
}
export function parts(root) { // meshes under a node, baked into that node's space
  const out = []; root.updateWorldMatrix(true, true); const inv = root.matrixWorld.clone().invert(); root.traverse(o => { if (o.isMesh) { const g = o.geometry.clone(); g.applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld)); if (!g.attributes.normal) g.computeVertexNormals(); out.push({ geo: g, mat: o.material, name: o.name }); } }); return out;
}
const P = new THREE.Frustum(), M4 = new THREE.Matrix4(), SPH = new THREE.Sphere();
function shift(dx, dz) { for (let i = all.length; i--;) { const S = all[i].deref(); if (!S) { all.splice(i, 1); continue; } const a = S.A.array; for (let k = 0; k < S.n * 4; k += 4) { a[k] += dx; a[k + 2] += dz; } S.A.clearUpdateRanges(); S.A.needsUpdate = true; } }
export class Set { // one level of detail: a few meshes sharing the same instance buffers
  constructor(list, cap, gfx, scene, o) {
    this.cap = cap; this.n = 0; this.A = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); this.B = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); this.C = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3), 3); for (const a of [this.A, this.B, this.C]) a.setUsage(THREE.DynamicDrawUsage); this.geos = []; this.ms = []; this.sh = !!o.shadow; if (!gfx.moved.includes(shift)) gfx.moved.push(shift); all.push(new WeakRef(this));
    for (const p of list) { const g = new THREE.InstancedBufferGeometry(); g.index = p.geo.index; for (const k of ['position', 'normal', 'uv', 'color']) if (p.geo.attributes[k]) g.setAttribute(k, p.geo.attributes[k]); if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2)); g.setAttribute('iA', this.A); g.setAttribute('iB', this.B); g.setAttribute('iC', this.C); g.instanceCount = 0; this.geos.push(g);
      const m = new THREE.Mesh(g, o.shadow ? p.m.userData.depth : p.m); m.frustumCulled = false; m.matrixAutoUpdate = false; m.renderOrder = p.m.transparent ? 3 : 0; if (o.shadow) { m.userData.lodOnly = o.shadow; gfx.cast(m, p.m.userData.depth); m.visible = true; } else { m.userData.noRefl = !!o.noRefl; m.userData.env = !!o.env; scene.add(m); } this.ms.push(m); }
  }
  put(i, it) { if (i >= this.cap) return; this.A.array.set([it.x - O.x, it.y, it.z - O.z, it.a], i * 4); this.B.array.set([it.s, it.ph, it.lit || 0, 0], i * 4); this.C.array.set(it.c, i * 3); }
  end(n) { n = Math.min(n, this.cap); for (const m of this.ms) if (this.sh) m.userData.off = !n; else m.visible = n > 0; if (!n && !this.n) return; this.n = n; for (const g of this.geos) g.instanceCount = n; for (const a of [this.A, this.B, this.C]) { a.clearUpdateRanges(); a.addUpdateRange(0, n * a.itemSize); a.needsUpdate = true; } }
}
export class Instances {
  constructor(gfx, base) { this.gfx = gfx; this.base = base; this.kinds = {}; }
  // items: [{x,y,z,a,s,c}]; o: far (draw distance), near (full detail distance), shadow
  async add(name, items, o = {}) {
    const g = await glb(this.base + name + '.glb'); if (!g) return null; const nodes = {}; g.scene.traverse(n => { if (/^lod\d$/.test(n.name)) nodes[n.name] ??= n; }); const root = nodes.lod0 || g.scene, K = { name, items, o, lod: [], sh: [] }; if (g.scene.getObjectByName('fly') && !o.keepFly) { const f = g.scene.getObjectByName('fly'); f.parent.remove(f); }
    const mats = new Map(), prep = n => parts(n).filter(p => !(o.skip || []).includes(p.name)).map(p => { if (!mats.has(p.mat)) mats.set(p.mat, convert(p.mat, { inst: true, a2c: this.gfx.T.msaa > 0, sway: o.sway || 0, ...(o.mat?.(p.mat) || {}) })); return { ...p, m: mats.get(p.mat) }; });
    const L = [prep(root)]; for (const k of ['lod1', 'lod2', 'lod3']) if (nodes[k]) L.push(prep(nodes[k])); const box = new THREE.Box3(); L[0].forEach(p => { p.geo.computeBoundingBox(); box.union(p.geo.boundingBox); }); K.box = box; K.r = box.getSize(new THREE.Vector3).length() * .5; K.cy = (box.min.y + box.max.y) / 2; const cap = o.cap || items.length;
    K.lod = L.map((l, i) => new Set(l, cap, this.gfx, this.gfx.scene, { noRefl: o.noRefl || K.r < .6 && i === 0 || false, env: i === L.length - 1 && K.r > 2.5 })); const op = l => l.filter(p => !p.m.transparent); if (o.shadow !== 0) { const slow = this.gfx.tier < 2; K.sh = [new Set(op(L[Math.min(slow && L.length > 3 ? 2 : 1, L.length - 1)]), cap, this.gfx, null, { shadow: [0, 1] })]; if (K.r > 2) K.sh.push(new Set(op(L[L.length > 2 ? L.length - 2 : L.length - 1]), cap, this.gfx, null, { shadow: [2, 3] })); }
    for (const it of items) { it.ph ??= Math.random(); it.c ??= [1, 1, 1]; it.a ??= 0; it.s ??= 1; } await this.gfx.ready?.meshes([...K.lod, ...K.sh].flatMap(s => s.ms)); this.kinds[name] = K; if (K.sh[1]) { items.forEach((it, i) => K.sh[1].put(i, it)); K.sh[1].end(items.length); } return K;
  }
  update(cam) {
    P.setFromProjectionMatrix(M4.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); const cx = cam.position.x, cy = cam.position.y, cz = cam.position.z;
    for (const k in this.kinds) {
      const K = this.kinds[k], n = K.lod.length, cnt = [0, 0, 0, 0], o = K.o, near = o.near ?? Math.max(9, K.r * 9), mid = o.mid ?? (n > 2 ? 62 : 1e9), far = o.far ?? Math.max(55, K.r * 75), part = n > 3 ? o.part ?? (this.gfx.tier > 1 ? 44 : 30) : mid, nr = n > 3 && this.gfx.tier < 2 ? near * .7 : near; let s = 0;
      for (const it of K.items) { if (it.hide) continue; const dx = it.x - cx, dz = it.z - cz, d = Math.hypot(dx, dz, it.y - cy); if (d > far) continue; if (K.sh[0] && d < 48 && !it.flat) K.sh[0].put(s++, it); SPH.center.set(it.x, it.y + K.cy * it.s, it.z); SPH.radius = K.r * it.s * 1.15; if (!P.intersectsSphere(SPH)) continue; const l = n === 1 ? 0 : d < nr ? 0 : d < part ? 1 : n > 3 && d < mid ? 2 : n - 1; K.lod[l].put(cnt[l]++, it); }
      for (let l = 0; l < n; l++) K.lod[l].end(cnt[l]); if (K.sh[0]) K.sh[0].end(s);
    }
  }
}
