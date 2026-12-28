// Signs with writing in any script, for places that come and go with their houses. The writing is painted once onto one of a few big pictures
// (2048 x 2048), only the changed part goes to the graphics card, and a place on them is free again when nobody shows it any more.
// For other code:
//   await loadFonts(['ko'])                      the fonts of a language: 'ko', 'kn' (Kannada), 'hi' (Devanagari). Latin letters are in all of them
//   const s = sign({ text, sub, w, h, colours, font, lit })   a sign of w x h metres. sub: a small second line. colours: ['#board', '#letters', '#second line'].
//                                                font: a name from FONTS or any CSS font family. lit: 0 painted, up to .5 the whole board shines at night, from .5 only the letters do.
//                                                More: up: 1 letters one below the other (Latin and Indian ones turned), rim: colour of a line around it, icon: a letter or sign in front
//   const m = new Boards(); m.put(s, middle, n)  middle [x, y, z], n the way it faces: a number (yaw) or [nx, nz]; { back: 1 } the same on the other side, { d: .1 } a box of that depth behind it
//   m.add({ text, ... }, middle, n)              the same for signs in the street, which are painted smaller as long as you are far away (tick, called by live.js)
//   scene.add(m.mesh())                          all of them in one mesh; m.free() when it goes
//   board(gfx, { text, ..., p: [x, y, z], n, d, back })   the short way for a single one: puts it up and returns { mesh, remove() }
import * as THREE from 'three';
import { litMat } from '../engine/mats.js';
const S = 2048, MOST = 4, STEP = 16, LEVELS = 5; // size of a picture, how many of them, everything starts at a multiple of STEP, so that it stays apart from its neighbours in LEVELS smaller copies
const PX = 104; // points to a metre, close to the size a shop sign had in the first city
export const FONTS = { heavy: '"Black Han Sans"', modern: '"Do Hyeon"', plain: '"Nanum Gothic Sign"', tamma: '"Baloo Tamma 2"', kannada: '"Noto Sans Kannada Sign"', deva: '"Baloo 2"', latin: 'Oswald', serif: '"DM Serif Display"', script: 'Pacifico', round: 'Figtree', brush: '"Yuji Syuku"' };
const FILES = { ko: [['Black Han Sans', 'black-han-sans'], ['Do Hyeon', 'do-hyeon'], ['Nanum Gothic Sign', 'nanum-gothic-700'], ['Yuji Syuku', 'yuji-syuku']], kn: [['Baloo Tamma 2', 'baloo-tamma-2-700'], ['Noto Sans Kannada Sign', 'noto-sans-kannada-700']], hi: [['Baloo 2', 'baloo-2-700']] }, got = {};
export const loadFonts = (langs, base = 'fonts/signs/') => Promise.all(langs.flatMap(l => FILES[l] || []).map(([n, f]) => got[n] ??= new FontFace(n, `url(${base}${f}.woff2)`).load().then(F => { document.fonts.add(F); }).catch(e => { console.warn('font', n, e.message); got[n] = null; })));

// ---- a picture and the free places on it ----
class Page {
  constructor(R, gl, i) { this.i = i; this.rows = [{ y: 0, h: S, f: null }]; const t = this.gl = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, LEVELS, gl.RGBA8, S, S); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); for (const w of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, w, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAX_LEVEL, LEVELS - 1); const a = gl.getExtension('EXT_texture_filter_anisotropic'); if (a) gl.texParameterf(gl.TEXTURE_2D, a.TEXTURE_MAX_ANISOTROPY_EXT, 4);
    const T = this.tex = new THREE.Texture(), p = R.properties.get(T); p.__webglTexture = t; p.__webglInit = true; T.version = 0; R.resetState(); }
  // rows of one height each; f: the free pieces of it [from, to], null when the row is not in use
  take(w, h) {
    for (const r of this.rows) if (r.f && r.h === h) for (const q of r.f) if (q[1] - q[0] >= w) { const x = q[0]; q[0] += w; if (q[0] >= q[1]) r.f.splice(r.f.indexOf(q), 1); return [x, r.y]; }
    const i = this.rows.findIndex(r => !r.f && r.h >= h); if (i < 0) return null; const r = this.rows[i], n = { y: r.y, h, f: w < S ? [[w, S]] : [] }; r.y += h; r.h -= h; this.rows.splice(i, r.h ? 0 : 1, n); return [0, n.y];
  }
  give(x, y, w) { const i = this.rows.findIndex(r => r.y === y), r = this.rows[i]; r.f.push([x, x + w]); r.f.sort((a, b) => a[0] - b[0]); for (let q = r.f.length - 1; q > 0; q--) if (r.f[q - 1][1] >= r.f[q][0]) { r.f[q - 1][1] = r.f[q][1]; r.f.splice(q, 1); } if (r.f.length === 1 && r.f[0][1] - r.f[0][0] === S) { r.f = null; for (const j of [i, i - 1]) { const a = this.rows[j], b = this.rows[j + 1]; if (a && b && !a.f && !b.f) { a.h += b.h; this.rows.splice(j + 1, 1); } } } }
}
const A = { pages: [], all: new Map(), R: null, mat: null, cv: null, n: 0, drawn: 0, ms: 0, lost: 0 }; export const atlas = A;
const up = v => Math.max(STEP, Math.ceil(v / STEP) * STEP);
const uni = {}; for (let i = 0; i < MOST; i++) uni['tS' + i] = { value: null };
// call once the renderer is there (Town does it)
export function init(gfx) {
  if (A.R) return A; A.R = gfx.r; A.gfx = gfx; const e = new THREE.DataTexture(new Uint8Array([90, 90, 90, 0]), 1, 1); e.needsUpdate = true; for (const k in uni) uni[k].value = e;
  A.mat = litMat(`in vec3 aE;out vec3 vP,vN;out vec2 vUV;flat out vec3 vE;void main(){vP=position;vN=normal.xyz;vUV=uv;vE=aE;gl_Position=AT(position);}`, `in vec3 vP,vN;in vec2 vUV;flat in vec3 vE;out vec4 o;uniform sampler2D ${Object.keys(uni).join()};
void main(){if(vP.y<uMirrorY)discard;Surf s=surf();vec2 a=dFdx(vUV),b=dFdy(vUV);vec4 t;int p=int(vE.z+.5);if(p==0)t=textureGrad(tS0,vUV,a,b);else if(p==1)t=textureGrad(tS1,vUV,a,b);else if(p==2)t=textureGrad(tS2,vUV,a,b);else t=textureGrad(tS3,vUV,a,b);
s.alb=t.rgb*t.rgb;s.rough=.5;s.n=normalize(vN);float on=max(uNight,vE.y);s.emi=mix(s.alb,s.alb*smoothstep(.1,.5,t.a),step(.5,vE.x))*vE.x*on*2.4;vec3 V=normalize(-vR);o=vec4(fogMix(shade(s,vP,V),vP),1.);}`, uni); return A;
}
// ---- painting ----
const ctxs = () => A.cv ??= [0, 1].map(() => { const c = document.createElement('canvas'); c.width = 1024; c.height = 512; return c.getContext('2d', { willReadFrequently: true }); });
const isUp = t => /^[\u1100-\u11ff\u3040-\u30ff\u3130-\u318f\u4e00-\u9fff\uac00-\ud7af0-9A-Z&·\- ]+$/.test(t) && !/[A-Z]{3}/.test(t); // may its letters stand one below the other?
function line(c, t, x, y, w, h, f, col) { // one line of writing in the middle of a box, narrower if it has to be, then smaller
  let s = h; const F = z => c.font = `${f.w || 700} ${z}px ${f.n}, "Baloo Tamma 2", "Baloo 2", "Nanum Gothic Sign", sans-serif`; F(s); let m = c.measureText(t), k = 1; if (m.width > w) { k = Math.max(.74, w / m.width); if (m.width * k > w) { s *= w / (m.width * k); F(s); m = c.measureText(t); } }
  const a = m.actualBoundingBoxAscent, d = m.actualBoundingBoxDescent; if (a + d > h * 1.02) { const z = h * 1.02 / (a + d); s *= z; F(s); m = c.measureText(t); } const top = m.actualBoundingBoxAscent, low = m.actualBoundingBoxDescent; c.fillStyle = col; c.save(); c.translate(x, y + (top - low) / 2); c.scale(k, 1); c.fillText(t, 0, 0); c.restore(); return m.width * k;
}
function paint(o, W, H, w0, h0) { // laid out for W x H points, painted w0 x h0 points large
  const [a, b] = ctxs(), [bg, fg, sc] = o.colours, f = { n: FONTS[o.font] || (o.font ? `"${o.font}"` : FONTS.latin), w: 700 }, g = { n: FONTS[o.subFont] || 'Figtree', w: 700 }; for (const c of [a, b]) c.setTransform(w0 / W, 0, 0, h0 / H, 0, 0); a.fillStyle = bg; a.fillRect(0, 0, W, H); b.fillStyle = '#000'; b.fillRect(0, 0, W, H); if (o.band) { a.fillStyle = o.band; a.fillRect(0, H * .72, W, H * .28); }
  for (const c of o.mask ? [a, b] : [a]) {
    const C = (v, q) => c === a ? v : q === undefined ? '#fff' : q; c.textAlign = 'center'; c.textBaseline = 'alphabetic'; if (o.rim) { c.strokeStyle = C(o.rim); c.lineWidth = Math.max(2, Math.min(W, H) * .045); const q = Math.min(W, H) * .05; c.strokeRect(q, q, W - q * 2, H - q * 2); }
    if (o.up) { // written downwards
      const t = [...o.text.replace(/ /g, '')], pad = H * .05; if (isUp(o.text)) { const n = t.length, s = Math.min((H - pad * 2) / n, W * .92); t.forEach((q, i) => line(c, q, W / 2, H / 2 + (i - (n - 1) / 2) * Math.min((H - pad * 2) / n, s * 1.12), W * .84, s * .82, f, C(fg))); } else { c.save(); c.translate(W / 2, H / 2); c.rotate(Math.PI / 2); line(c, o.text, 0, o.sub ? -W * .1 : 0, H * .9, W * (o.sub ? .44 : .56), f, C(fg)); if (o.sub) line(c, o.sub, 0, W * .28, H * .86, W * .2, g, C(sc || fg)); c.restore(); } continue; }
    let x = W / 2, w = W * .92; if (o.icon) { const s = H * .74; c.fillStyle = C(sc || fg); c.beginPath(); c.arc(H * .52, H / 2, s / 2, 0, 7); c.fill(); line(c, o.icon, H * .52, H / 2, s * .74, s * .56, f, C(bg, '#000')); x += H * .42; w -= H * .84; }
    const L = o.lines || (W < H * 1.5 && o.text.includes(' ') ? split(o.text) : [o.text]), n = L.length, u = o.sub ? .7 : .9, hh = H * u / n; L.forEach((t, i) => line(c, t, x, (o.sub ? H * .04 : H * .05) + hh * (i + .5), w, hh * (n > 1 ? .72 : o.sub ? .9 : .74) * (o.size || 1), f, C(fg))); if (o.sub) line(c, o.sub, x, H * .855, w, H * .19, g, C(sc || fg));
  }
}
const split = t => { const w = t.split(' '); let b = 1, bd = 1e9; for (let i = 1; i < w.length; i++) { const d = Math.abs(w.slice(0, i).join(' ').length - w.slice(i).join(' ').length); if (d < bd) { bd = d; b = i; } } return [w.slice(0, b).join(' '), w.slice(b).join(' ')]; };
function send(P, x, y, W, H, mask) { // the picture and its smaller copies, with where the light shines through in the fourth channel
  const [a, b] = ctxs(), gl = A.R.getContext(), A0 = a.getImageData(0, 0, W, H).data, B0 = mask ? b.getImageData(0, 0, W, H).data : null; let d = new Uint8Array(W * H * 4); for (let i = 0; i < d.length; i += 4) { d[i] = A0[i]; d[i + 1] = A0[i + 1]; d[i + 2] = A0[i + 2]; d[i + 3] = B0 ? B0[i] : 0; }
  gl.bindTexture(gl.TEXTURE_2D, P.gl); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); for (const k of [gl.UNPACK_ROW_LENGTH, gl.UNPACK_SKIP_ROWS, gl.UNPACK_SKIP_PIXELS]) gl.pixelStorei(k, 0); gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null);
  for (let l = 0, w = W, h = H; l < LEVELS; l++) { gl.texSubImage2D(gl.TEXTURE_2D, l, x >> l, y >> l, w, h, gl.RGBA, gl.UNSIGNED_BYTE, d); if (l === LEVELS - 1) break; const w2 = w >> 1, h2 = h >> 1, e = new Uint8Array(w2 * h2 * 4); for (let j = 0, q = 0; j < h2; j++) for (let i = 0; i < w2; i++) { const p = (j * 2 * w + i * 2) * 4, r = p + w * 4; for (let k = 0; k < 4; k++, q++) e[q] = (d[p + k] + d[p + 4 + k] + d[r + k] + d[r + 4 + k] + 2) >> 2; } d = e; w = w2; h = h2; } A.R.resetState();
}
function room(W, H) { for (;;) { for (const P of A.pages) { const q = P.take(W, H); if (q) return [P, ...q]; } if (A.pages.length < MOST) { const i = A.pages.length, P = new Page(A.R, A.R.getContext(), i); A.pages.push(P); uni['tS' + i].value = P.tex; continue; } let old = null; for (const s of A.all.values()) if (!s.n && (!old || s.t < old.t)) old = s; if (!old) return null; A.all.delete(old.key); old.page.give(old.x, old.y, old.W); old.gone = true; } }
// size of the whole picture of a sign, and what makes it different from others
function form(o) {
  const c = { colours: ['#20262a', '#f4efe2'], w: 3, h: .6, lit: .4, ...o }, lim = c.max || 512, asp = c.w / c.h; let H = Math.min(c.px || 1e9, up(c.h * PX * .85)), W = up(H * asp); if (H > 384) { H = 384; W = up(H * asp); } if (W > lim) { W = lim; H = up(lim / asp * .85); } c.W0 = Math.min(W, S); c.H0 = H;
  c.mask = c.lit >= .5; /* only the letters shine: they need a picture of their own */ c.base = [c.text, c.sub || '', c.colours.join(), c.font || '', c.up || 0, c.rim || '', c.icon || '', c.band || '', c.size || '', c.mask ? 1 : 0, c.W0, H].join('|'); return c;
}
// the picture of it, painted if nobody has it yet; lv: 0 all of its points, 1 half as many each way, 2 a quarter, 3 an eighth. null: no room
function slot(c, lv) {
  const W = up(c.W0 / 2 ** lv), H = up(c.H0 / 2 ** lv), key = c.base + '|' + W + '|' + H; let s = A.all.get(key); if (!s) { const t0 = performance.now(), q = room(W, H); if (!q) return null; paint(c, c.W0, c.H0, W, H); send(q[0], q[1], q[2], W, H, c.mask); s = { key, page: q[0], x: q[1], y: q[2], W, H, n: 0, t: 0 }; A.all.set(key, s); A.drawn++; A.last = performance.now() - t0; A.ms += A.last; } s.t = ++A.n; return s;
}
const NONE = { page: { i: 0 }, x: 0, y: 0, W: 0, H: 0, n: 0, blank: true };
// a sign with this writing in full size, for rooms and other things close by; the same one for everybody who asks for the same. Whoever shows it says so with Boards.put, and Boards.free lets go of it again
export function sign(o) {
  if (!A.R) throw new Error('signs.init first'); const c = form(o), s = slot(c, 0) || (squeeze(0) ? slot(c, 0) : null); if (!s) { A.lost++; return { ...c, ...NONE }; } return Object.assign(Object.create(s), { w: c.w, h: c.h, lit: c.lit, on: c.on || 0, of: s });
}
// ---- near and far ----
// Signs in the streets are put up with Boards.add. Each of them has as many points as the screen can show from where you are; when you come closer it is painted again, the nearest first, a little in every frame
const hung = new Set(), LAST = 3; let eye = null, K = 935, up_ = [], down_ = [], more = [], less = [], next = 0;
const want = (q, d) => Math.max(0, Math.min(LAST, Math.floor(Math.log2(Math.max(.01, q.den * d / K))))), away = q => eye ? Math.hypot(q.x - eye[0], q.z - eye[1]) : 60;
function relevel(q, lv) { const s = slot(q.c, lv); if (!s) return false; const o = q.s; if (s !== o) { s.n++; if (!o.blank) o.n--; q.s = s; q.B.again(q); } q.lv = lv; return true; }
// makes room for something at this distance: what is much further away gets its smallest picture
function squeeze(d) { const l = []; for (const B of hung) for (const q of B.items) if (q.lv < LAST && !q.s.blank && away(q) > d * 1.3 + 20) l.push(q); l.sort((a, b) => away(b) - away(a)); let n = 0; for (const q of l.slice(0, 40)) if (relevel(q, LAST)) n++; A.squeezed = (A.squeezed || 0) + n; return n; }
A.hung = f => { for (const B of hung) for (const q of B.items) f(q); }; // for tests
// once a frame: where you look from, and how many milliseconds may be used (always enough for one sign)
export function tick(x, z, ms = 1.1) {
  eye = [x, z]; if (!A.R) return; const cam = A.gfx.cam, h = A.R.domElement.height; if (cam?.fov && h) K = h / 2 / Math.tan(cam.fov * Math.PI / 360) * .95; const t0 = performance.now(); if (!ms) return;
  let n = 0; /* all of them are looked at within 12 frames */ for (const B of hung) if (n++ % 12 === next) for (const q of B.items) { const d = q.d = away(q), w = want(q, d); if (q.s.blank || w < q.lv) more.push(q); else if (q.lv < LAST && want(q, d / 1.4) > q.lv) less.push(q); }
  if (++next > 11) { next = 0; up_ = more.sort((a, b) => b.d - a.d); down_ = less; more = []; less = []; A.waiting = up_.length; }
  while (up_.length) { const q = up_.pop(); if (!hung.has(q.B)) continue; const lv = want(q, away(q)); if (!relevel(q, lv) && !(squeeze(q.d) && relevel(q, lv))) relevel(q, LAST); if (performance.now() - t0 > ms) break; }
  while (down_.length && performance.now() - t0 < ms * .7) { const q = down_.pop(); if (hung.has(q.B)) relevel(q, want(q, away(q))); } const t = performance.now() - t0; A.tick = t; if (t > (A.worst || 0)) A.worst = t;
}
// ---- putting them up ----
export class Boards {
  constructor() { this.items = []; this.P = []; this.N = []; this.T = []; this.E = []; this.I = []; this.used = []; this.n = 0; }
  quad(p, n, uv, e) { const v = this.n; for (let i = 0; i < 4; i++) { this.P.push(...p[i]); this.N.push(...n); this.T.push(uv[i][0] / S, uv[i][1] / S); this.E.push(...e); } this.I.push(v, v + 1, v + 2, v, v + 2, v + 3); this.n += 4; }
  // corners counter-clockwise from the lower left as you look at it, or the middle and the way it faces
  put(s, at, n, o = {}) {
    const w = o.w ?? s.w, h = o.h ?? s.h; if (typeof n === 'number') n = [Math.sin(n), Math.cos(n)]; const r = [n[1], -n[0]], c = Array.isArray(at[0]) ? at : [[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]].map(([a, b]) => [at[0] + r[0] * a, at[1] + b, at[2] + r[1] * a]), i = 1.5, x0 = s.x + i, x1 = s.x + s.W - i, y0 = s.y + i, y1 = s.y + s.H - i, e = [s.blank ? 0 : s.lit, s.on || 0, s.page.i], N = [n[0], 0, n[1]], edge = [[s.x + 3, y1 - 2], [s.x + 5, y1 - 2], [s.x + 5, y0 + 2], [s.x + 3, y0 + 2]]; if (s.of) { s.of.n++; this.used.push(s.of); }
    const mix = (a, b, t) => a.map((v, q) => v + (b[q] - v) * t); // on a board that is longer than the picture the writing keeps its shape, and the colour of its edge goes on to both sides
    const W = Math.hypot(c[1][0] - c[0][0], c[1][2] - c[0][2]), k = s.blank && !s.asp ? 1 : Math.min(1, (s.asp || s.W / s.H) * (c[3][1] - c[0][1]) / W), l = k > .93 ? 0 : (1 - k) / 2, z = l ? [mix(c[0], c[1], l), mix(c[0], c[1], 1 - l), mix(c[3], c[2], 1 - l), mix(c[3], c[2], l)] : c; this.quad(z, N, [[x0, y1], [x1, y1], [x1, y0], [x0, y0]], e); const plain = [e[0] >= .5 ? 0 : e[0], e[1], e[2]]; if (l) { this.quad([c[0], z[0], z[3], c[3]], N, edge, plain); this.quad([z[1], c[1], c[2], z[2]], N, edge, plain); }
    if (o.d) { const b = c.map(q => [q[0] - n[0] * o.d, q[1], q[2] - n[1] * o.d]), f = (p, m) => this.quad(p, m, edge, [0, 0, e[2]]); f([b[0], c[0], c[3], b[3]], [-r[0], 0, -r[1]]); f([c[1], b[1], b[2], c[2]], [r[0], 0, r[1]]); f([c[3], c[2], b[2], b[3]], [0, 1, 0]); f([b[0], b[1], c[1], c[0]], [0, -1, 0]); if (o.back) this.put(s, [b[1], b[0], b[3], b[2]], [-n[0], -n[1]]); } else if (o.back) this.put(s, [c[1], c[0], c[3], c[2]].map(q => [q[0] - n[0] * .01, q[1], q[2] - n[1] * .01]), [-n[0], -n[1]]);
    return this;
  }
  // the same for a sign in the street, o as for sign(): it is painted in the size that can be seen, see tick
  add(o, at, n, opt = {}) {
    const c = form(o), m = Array.isArray(at[0]), h = m ? at[3][1] - at[0][1] : opt.h ?? c.h, q = { B: this, c, at, n, opt, lv: 0, d: 0, v: this.n, s: NONE, x: m ? (at[0][0] + at[1][0]) / 2 : at[0], z: m ? (at[0][2] + at[1][2]) / 2 : at[2], den: c.H0 / h }; q.lv = want(q, q.d = away(q)); q.s = slot(c, q.lv) || (squeeze(q.d) ? slot(c, q.lv) : null) || slot(c, q.lv = LAST) || NONE; q.s.n++; this.put(this.face(q), at, n, opt); this.items.push(q); return this;
  }
  face(q) { const { c, s } = q; return { page: s.page, x: s.x, y: s.y, W: s.W, H: s.H, blank: s.blank, asp: c.W0 / c.H0, w: c.w, h: c.h, lit: c.lit, on: c.on || 0 }; }
  // its corners now belong to another picture
  again(q) {
    const t = new Boards(); t.put(this.face(q), q.at, q.n, q.opt); if (!this.g) { for (let i = 0; i < t.T.length; i++) this.T[q.v * 2 + i] = t.T[i]; for (let i = 0; i < t.E.length; i++) this.E[q.v * 3 + i] = t.E[i]; return; }
    for (const [k, l, w] of [['uv', t.T, 2], ['aE', t.E, 3]]) { const a = this.g.attributes[k]; a.array.set(l, q.v * w); a.addUpdateRange(q.v * w, l.length); a.needsUpdate = true; }
  }
  mesh() { if (!this.n) return null; if (this.items.length) hung.add(this); const g = this.g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(this.N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(this.T, 2)); g.setAttribute('aE', new THREE.Float32BufferAttribute(this.E, 3)); g.setIndex(this.I); g.computeBoundingSphere(); const m = new THREE.Mesh(g, A.mat); m.matrixAutoUpdate = false; m.userData.env = 1; m.userData.free = () => this.free(); return m; }
  free() { hung.delete(this); for (const q of this.items) if (!q.s.blank) q.s.n--; this.items = []; for (const s of this.used) s.n--; this.used = []; }
}
export function board(gfx, o) { init(gfx); const b = new Boards(), s = sign(o); b.put(s, o.p, o.n ?? 0, o); const mesh = b.mesh(); gfx.scene.add(mesh); return { mesh, remove() { gfx.scene.remove(mesh); mesh.geometry.dispose(); b.free(); } }; }
