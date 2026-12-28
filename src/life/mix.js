// A character of the player's own, put together from pieces (assets/people/mix, made by tools/people/cities/pieces.py): clothes without a head, a head with the chosen
// hair and the face of the chosen origin. The graphics card paints one picture out of it, in the chosen colours; after that it is a figure like all the others.
import * as THREE from 'three';
import { parse } from './figure.js';
import { mould } from './shape.js';
import { TONES, HAIRCOL, DYE, FACES, SHAPE } from '../../content/looks.js';
export const DIR = 'assets/people/mix/', BASE = [.62, .385, .275]; // the skin colour the pieces were made with
// cloth that the menu cannot dye, in another colour (look.cloth): what it has in the picture (the middle of it, measured) and how close a hue counts as the same. Prints and borders of another hue stay
const CLOTH = { f_kurti: ['#8f692b', .09], f_salwar: ['#273c5d', .12], f_sari: ['#5a2030', .13], f_hanbok: ['#9b4d5e', .08], m_hanbok: ['#3a546d', .09], m_chinos: ['#1b3042', .1] }, rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const FACE = /Eye|Mouth|Lip|lip|Cheek|brow|Caninus|Masseter|MJaw|MNose|MTongue/, lin = h => [1, 3, 5].map(i => (parseInt(h.slice(i, i + 2), 16) / 255) ** 2.2);
// what was fetched last stays at hand while somebody tries things on; the pictures are large, so the oldest go
const once = new Map(), keep = (k, f) => { let v = once.get(k); once.delete(k); v ??= f().catch(e => { once.delete(k); throw e; }); once.set(k, v); if (once.size > 60) once.delete(once.keys().next().value); return v; };
/** hold(1): somebody goes on trying things on; hold(-1): they have finished. When nobody is left, everything goes */
let held = 0; export const hold = n => { held += n; if (held <= 0) { held = 0; for (const v of once.values()) v.then(b => b.close?.(), () => 0); once.clear(); } };
const bin = u => keep(u, () => fetch(u).then(r => { if (!r.ok) throw Error(u + ' ' + r.status); return r.arrayBuffer(); }).then(parse)), pic = u => keep(u, () => fetch(u).then(r => { if (!r.ok) throw Error(u + ' ' + r.status); return r.blob(); }).then(b => createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })));
const VS = `out vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}`, HEAD = `precision highp float;in vec2 u;out vec4 o;const vec3 G=vec3(1./2.2);vec3 li(vec3 c){return pow(c,vec3(2.2));}
vec3 hair(float g,vec3 col){float t=pow(g,2.2)*2.4,L=dot(col,vec3(.3,.59,.11)),lo=smoothstep(.015,.10,L)*.34+.06;return clamp(col*(lo+(1.-lo)*t),0.,1.);}
vec3 dye(vec3 a,vec4 d,float mid,float m){if(d.a<.5||m<.004)return a;float L=dot(a,vec3(.3,.59,.11)),t=max(L/mid,1e-4);vec3 c=d.rgb,n=t<1.?c*t:max(1.-pow(1.-c,vec3(pow(t,.8))),c);return mix(a,n,m);}
uniform vec4 uF;uniform vec3 uT;vec3 cloth(vec3 t,float k){if(uF.a<=0.)return t;const vec3 K=vec3(.3,.6,.1);float q=dot(t,K)/dot(uF.rgb,K),w=smoothstep(uF.a,uF.a*.55,length(t/max(t.r+t.g+t.b,.01)-uF.rgb/(uF.r+uF.g+uF.b)));return mix(t,min(uT*q,vec3(1)),w*k);}`;
const P = {
  body: `uniform sampler2D tC,tK;uniform vec3 uSkin,uMid;uniform vec4 uA,uB;void main(){float y=clamp(u.y,.002,.998)/3.,s=texture(tK,vec2(u.x,y)).r;vec3 a=li(cloth(texture(tC,u).rgb,1.-s));a=dye(a,uA,uMid.x,texture(tK,vec2(u.x,y+1./3.)).r);a=dye(a,uB,uMid.y,texture(tK,vec2(u.x,y+2./3.)).r);a*=mix(vec3(1),uSkin,s);o=vec4(pow(a,G),1.);}`,
  head: `uniform sampler2D tC,tK,tL,tB;uniform vec3 uSkin,uHair;void main(){vec3 a=li(texture(tC,u).rgb)*mix(vec3(1),uSkin,texture(tK,vec2(.5+u.x*.5,u.y)).r);float y=clamp(u.y,.001,.999)*.5;a=mix(a,hair(texture(tB,vec2(u.x,y)).r,uHair),texture(tB,vec2(u.x,y+.5)).r);a=mix(a,hair(texture(tL,vec2(u.x,y)).r,uHair),texture(tL,vec2(u.x,y+.5)).r);o=vec4(pow(a,G),1.);}`,
  flat: `uniform sampler2D tC;void main(){o=vec4(cloth(texture(tC,u).rgb,1.),1.);}`,
  relief: `uniform sampler2D tC,tD,tK,tL;void main(){float k=texture(tK,vec2(u.x*.5,u.y)).r*(1.-texture(tL,vec2(u.x,.5+clamp(u.y,.001,.999)*.5)).r);o=vec4(mix(texture(tD,u).rgb,texture(tC,u).rgb,k),1.);}`,
  card: `uniform sampler2D tL;uniform vec3 uHair;void main(){float y=clamp(u.y,.001,.999)/3.,l=texture(tL,vec2(u.x,y+2./3.)).r;vec3 c=hair(texture(tL,vec2(u.x,y)).r,uHair*1.25);o=vec4(pow(mix(c,vec3(.012,.009,.008),l),G),texture(tL,vec2(u.x,y+1./3.)).r);}`,
};
const BARE = new THREE.DataTexture(new Uint8Array(4), 1, 1); BARE.needsUpdate = true;
const quad = new THREE.PlaneGeometry(2, 2), mats = {}, cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), scene = new THREE.Scene(), plate = new THREE.Mesh(quad); plate.frustumCulled = false; scene.add(plate);
const mat = k => mats[k] ??= new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: HEAD + P[k], uniforms: Object.fromEntries([...(HEAD + P[k]).matchAll(/uniform (\w+) ([^;]+);/g)].flatMap(m => m[2].split(',').map(n => [n, { value: null }]))), depthTest: false, depthWrite: false, blending: THREE.NoBlending });
const target = (w, h) => { const t = new THREE.WebGLRenderTarget(w, h, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.ClampToEdgeWrapping, wrapT: THREE.ClampToEdgeWrapping, anisotropy: 4 }); t.texture.flipY = false; return t; };
/** what there is to know about the clothes and the hair: { clothes: { f_top: { dyes: [can the top be dyed, and below] } }, heads } */
export const stock = (dir = DIR) => keep(dir, () => fetch(dir + 'mix.json').then(r => r.json()));
/** loads what a look needs (looks.js: sex, from, face, shape, beard, tone, hair, haircol, wear, top, low) */
export async function pieces(look, dir = DIR) {
  const skin = FACES[look.face || 0].skin, s = look.sex + '_', h = dir + s + look.hair, f = dir + s + look.from + (skin ? skin + 1 : ''), w = dir + s + look.wear, all = await stock(dir), W = all.clothes[s + look.wear] || {}, H = all.heads[s + look.hair] || {};
  const [body, head, bc, bn, bk, fc, fn, fk, hl, hn, hh, xc, xn, fb] = await Promise.all([bin(w + '.bin'), bin(`${h}_${look.from}.bin`), pic(w + '_c.webp'), pic(w + '_n.webp'), pic(w + '_k.webp'), pic(f + '_c.webp'), pic(f + '_n.webp'), pic(f + '_k.webp'), pic(h + '_l.webp'), pic(h + '_n.webp'), H.cards ? pic(h + '_h.webp') : null, W.strip ? pic(w + '_x.webp') : null, W.strip ? pic(w + '_y.webp') : null, look.sex === 'm' && look.beard ? pic(`${dir}m_beard_${look.beard}.webp`) : null]);
  return { look: { ...look }, W, body, head, bc, bn, bk, fc, fn, fk, hl, hn, hh, xc, xn, fb };
}
const bonesOf = ({ name, skin, ...w }) => w;
/** one shape out of two: the clothes with the bones of the body, the head with its own small bones of the face */
export function join(q) {
  const B = q.body, l = q.look, H = mould(q.head, l.sex, [[bonesOf(FACES[l.face || 0]), l.sex === 'f' ? .75 : .85], ...SHAPE.map(([k, , w]) => [w, l.shape?.[k] || 0])]), at = Object.fromEntries(B.bones.map((b, i) => [b.n, i])), to = H.bones.map(b => at[b.n] ?? at.Head), own = Object.fromEntries(H.bones.map(b => [b.n, b])), e = q.W.strip ? 1024 / (1024 + q.W.strip) : 1;
  const bones = B.bones.map(b => FACE.test(b.n) && own[b.n] ? { ...b, t: own[b.n].t, r: own[b.n].r, i: own[b.n].i } : b);
  const lods = B.lods.map((b, l) => { const h = H.lods[l], v = b.v + h.v, two = (T, k, n, f) => { const o = new T(v * n); o.set(b[k]); o.set(f ? f(h[k]) : h[k], b.v * n); return o; }, index = new Uint16Array(b.index.length + h.index.length), solid = b.i[0] + h.i[0]; index.set(b.index.subarray(0, b.i[0])); for (let i = 0; i < h.i[0]; i++) index[b.i[0] + i] = h.index[i] + b.v; index.set(b.index.subarray(b.i[0]), solid); for (let i = 0; i < h.i[1]; i++) index[solid + b.i[1] + i] = h.index[h.i[0] + i] + b.v;
    const joint = h.joint.map(j => to[j]), uv = h.uv.slice(); if (e < 1) for (const [from, n] of [[0, h.i[0]]]) { const done = new Uint8Array(h.v); for (let i = from; i < from + n; i++) { const k = h.index[i]; if (!done[k]) { done[k] = 1; uv[k * 2 + 1] = Math.round(uv[k * 2 + 1] * e); } } }
    return { v, i: [solid, b.i[1] + h.i[1]], pos: two(Float32Array, 'pos', 3), nor: two(Int8Array, 'nor', 4), uv: two(Uint16Array, 'uv', 2, () => uv), joint: two(Uint8Array, 'joint', 4, () => joint), weight: two(Uint8Array, 'weight', 4), index }; });
  return { bones, lods };
}
/** the pictures of the whole figure, in the colours of the look. old: maps from here that may be painted over */
export function paint(r, q, look, old) { const w = painting(r, q, look, old); for (;;) { const s = w.next(); if (s.done) return s.value; } }
/** the same in small steps, a picture or two in each. z: how large, 1 is 2048 wide */
export function* painting(r, q, look = q.look, old = null, z = 1) {
  const E = q.W.strip || 0, H = 1024 + E, used = [], tx = b => { const t = new THREE.Texture(b); t.flipY = false; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; used.push(t); return t; };
  const M = old && old.H === H ? old : (old?.free(), { H, rc: target(2048 * z, H * z), rn: target(1024 * z, H / 2 * z), rh: target(512 * z, 512 * z), get c() { return this.rc.texture; }, get n() { return this.rn.texture; }, get h() { return this.has ? this.rh.texture : null; }, free() { this.rc.dispose(); this.rn.dispose(); this.rh.dispose(); } }); M.has = !!q.hh;
  const skin = new THREE.Vector3(...lin(TONES[look.tone]).map((v, i) => v * .8 / BASE[i])), hair = new THREE.Vector3(...lin(HAIRCOL[look.haircol]).map(v => v * .62)), dye = c => c ? new THREE.Vector4(...lin(c), 1) : new THREE.Vector4(0, 0, 0, 0), cl = look.cloth && CLOTH[look.sex + '_' + look.wear], uF = cl ? new THREE.Vector4(...rgb(cl[0]), cl[1]) : new THREE.Vector4(0, 0, 0, 0), uT = new THREE.Vector3(...(cl ? rgb(look.cloth) : [0, 0, 0])), none = new THREE.Vector4(0, 0, 0, 0);
  const go = (t, k, box, u, mip) => { const m = mat(k), was = [r.getRenderTarget(), r.autoClear]; m.uniforms.uF.value = none; m.uniforms.uT.value = uT; for (const n in u) m.uniforms[n].value = u[n]; plate.material = m; t.viewport.set(...box.map(v => v * z)); t.scissorTest = false; t.texture.generateMipmaps = !!mip; /* only after the last piece */ r.autoClear = false; r.setRenderTarget(t); r.render(scene, cam); r.setRenderTarget(was[0]); r.autoClear = was[1]; for (const n in m.uniforms) if (n[0] === 't') m.uniforms[n].value = null; }, hl = tx(q.hl), fk = tx(q.fk);
  go(M.rc, 'body', [0, 0, 1024, 1024], { tC: tx(q.bc), tK: tx(q.bk), uSkin: skin, uMid: new THREE.Vector3(...(q.W.mid || [.2, .2]), 0), uA: dye(DYE[look.top]), uB: dye(DYE[look.low]), uF, uT }); yield; if (E) { go(M.rc, 'flat', [0, 1024, 2048, E], { tC: tx(q.xc), uF, uT }); yield; } go(M.rc, 'head', [1024, 0, 1024, 1024], { tC: tx(q.fc), tK: fk, tL: hl, tB: q.fb ? tx(q.fb) : BARE, uSkin: skin, uHair: hair }, 1); yield;
  go(M.rn, 'flat', [0, 0, 512, 512], { tC: tx(q.bn) }); if (E) go(M.rn, 'flat', [0, 512, 1024, E / 2], { tC: tx(q.xn) }); yield; go(M.rn, 'relief', [512, 0, 512, 512], { tC: tx(q.fn), tD: tx(q.hn), tK: fk, tL: hl }, 1); yield;
  if (q.hh) go(M.rh, 'card', [0, 0, 512, 512], { tL: tx(q.hh), uHair: hair }, 1); for (const t of used) t.dispose(); return M;
}
