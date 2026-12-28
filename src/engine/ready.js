// Gets new things ready little by little, so that no single picture comes late while you walk around:
// big pictures go to the graphics card in strips, shaders are compiled in the background, other work runs in small helpings.
//   await gfx.ready.job(ms => done?)   work called once per frame with the time it may take, until it returns true
//   await gfx.ready.texture(t)         a loaded texture, on the graphics card
//   await gfx.ready.meshes(list)       everything these meshes need: their textures and their shaders
// While nothing is being drawn yet (loading screen, tests) all of it happens at once.
import * as THREE from 'three';
import { mats, propMat } from './mats.js';
const BUDGET = 3, RUSH = 24, STRIP = 1 << 19; // milliseconds for each frame, the same when you're waiting for it, pixels at a time
export class Ready {
  constructor(gfx) { this.gfx = gfx; this.q = []; this.at = -1e9; this.till = 0; this.seen = new WeakMap(); this.used = new WeakSet(); }
  get live() { return performance.now() - this.at < 400; }
  // for the next moments speed matters more than smoothness (the screen is dark, you are going in)
  rush(s = 1) { this.till = performance.now() + s * 1000; }
  job(f) { if (!this.live) { while (!f(1e9)); return Promise.resolve(); } return new Promise((ok, no) => this.q.push({ f, ok, no })); }
  // before the very first picture: whatever is loaded by then, also what can't be seen yet (people round the corner)
  first() { this.on = true; this.at = performance.now(); this.rush(3); const l = [...this.gfx.casters]; this.gfx.scene.traverse(o => { if (o.isMesh) l.push(o); }); const G = new THREE.BufferGeometry(), also = m => l.push(Object.assign(new THREE.Mesh(G, m), { userData: { sm: m.userData.depth } }));
    also(mats.paneFactory()); if (mats.hall) also(mats.hall); for (const o of [{}, { tint: 1 }, { inst: true }, { inst: true, tint: 1 }, { fade: 1 }]) also(propMat(o)); // the kinds of shader that things in hands and furniture have, which only turn up later
    this.meshes(l).catch(e => console.warn('getting ready:', e)); }
  step() { // once per frame
    if (!this.on) this.first();
    const t0 = performance.now(), ms = t0 < this.till ? RUSH : BUDGET; this.at = t0;
    while (this.q.length) { const left = ms - (performance.now() - t0); if (left <= 0) break; const j = this.q[0]; let end = true; try { end = j.f(left); } catch (e) { this.q.shift(); j.no(e); continue; } if (!end) break; this.q.shift(); j.ok(); }
  }
  texture(t) {
    if (!t?.image || !this.live) return Promise.resolve(); if (this.seen.has(t)) return this.seen.get(t);
    const r = this.gfx.r, S = t.source, w = t.image.width, h = t.image.height, rows = Math.max(16, Math.floor(STRIP / w)), gl = r.getContext(); let y = -1;
    const p = this.job(ms => {
      if (y < 0) { if (r.properties.get(t).__version === t.version || !(t.image instanceof ImageBitmap) || t.format !== THREE.RGBAFormat || t.type !== THREE.UnsignedByteType || !S.dataReady || w * h <= STRIP) { r.initTexture(t); return true; } S.dataReady = false; r.initTexture(t); y = 0; return false; }
      const t0 = performance.now(); r.state.activeTexture(gl.TEXTURE0); r.state.bindTexture(gl.TEXTURE_2D, r.properties.get(t).__webglTexture); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, t.flipY); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, t.premultiplyAlpha); gl.pixelStorei(gl.UNPACK_ALIGNMENT, t.unpackAlignment); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
      do { const n = Math.min(rows, h - y); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, y); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, y, w, n, gl.RGBA, gl.UNSIGNED_BYTE, t.image); y += n; } while (y < h && performance.now() - t0 < ms * .6);
      gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0); if (y === h && t.generateMipmaps) gl.generateMipmap(gl.TEXTURE_2D); r.state.unbindTexture(); if (y < h) return false; S.dataReady = true; return true;
    }); this.seen.set(t, p); return p;
  }
  async meshes(l) {
    if (!this.live || !l.length) return; const ms = new Set(), r = this.gfx.r; for (const m of l) for (const q of [m.material, m.userData.sm]) if (q) ms.add(q);
    const T = new Set(); for (const m of ms) for (const k in m.uniforms || {}) { const v = m.uniforms[k]?.value; if (v?.isTexture && v.image && !v.isDataTexture && !v.isRenderTargetTexture && !v.isDepthTexture) T.add(v); } await Promise.all([...T].map(t => this.texture(t)));
    const L = []; for (const m of l) for (const q of [m.material, m.userData.sm]) if (q && !r.properties.get(q).currentProgram && !L.some(a => a.material === q)) { const o = m.material === q ? m : Object.assign(Object.create(m), { material: q }); L.push(o); } if (!L.length) return;
    const some = { traverse: f => L.forEach(f), traverseVisible() { } }; let wait; await this.job(() => { const b = r.getRenderTarget(); r.setRenderTarget(this.gfx.main); wait = r.compileAsync(some, this.gfx.cam, this.gfx.scene); r.setRenderTarget(b); return true; }); await Promise.race([wait, new Promise(ok => setTimeout(ok, 4000))]);
    const P = new Set(L.map(o => r.properties.get(o.material).currentProgram).filter(Boolean)); for (const p of P) if (!this.used.has(p)) { this.used.add(p); this.job(() => { p.getUniforms(); return true; }); } // the first use takes time as well
  }
}
