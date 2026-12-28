// In the streets of Bengaluru: raised medians with a kerb in black and yellow and shrubs, where the map has the two directions of a street as two lines; road humps in the small streets.
// Every street builds the half on its own side, from its edge to the middle, so nothing has to be known about who builds first.
import { Mesher, L } from '../../engine/mesher.js';
import { hex as c, rng } from '../../engine/util.js';
import { standsNear } from './street.js';
const YEL = c(0xe2b51f), BLK = c(0x2a2a2c), SOIL = c(0x8f8a5c), CELL = 250;
// the point of a line nearest to x, z: [distance, x, z, direction x, z]
export const nearest = (p, x, z) => { let b = [1e9]; for (let i = 0; i + 3 < p.length; i += 2) { const ax = p[i], az = p[i + 1], dx = p[i + 2] - ax, dz = p[i + 3] - az, w = Math.hypot(dx, dz); if (w < .05) continue; const t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (w * w))), X = ax + dx * t, Z = az + dz * t, d = Math.hypot(X - x, Z - z); if (d < b[0]) b = [d, X, Z, dx / w, dz / w]; } return b; };
export const box = p => { let a = 1e9, b = 1e9, e = -1e9, f = -1e9; for (let i = 0; i < p.length; i += 2) { a = Math.min(a, p[i]); e = Math.max(e, p[i]); b = Math.min(b, p[i + 1]); f = Math.max(f, p[i + 1]); } return [a, b, e, f]; };
// the free strip between the two directions, metre by metre: [x, z, ux, uz, own edge, width of the whole strip, id of the other side] or null. s: a one-way street, all: the streets around
export function* strip(s, all) {
  const [a, b, e, f] = box(s.p), near = all.filter(q => q !== s && !(q.f & 3) && q.B[0] < e + 14 && q.B[2] > a - 14 && q.B[1] < f + 14 && q.B[3] > b - 14), P = s.one < 0 ? [...s.p] : s.p, out = [], h = s.w / 2; let n = 0;
  if (s.one < 0) for (let i = 0; i < P.length; i += 2) { P[i] = s.p[P.length - 2 - i]; P[i + 1] = s.p[P.length - 1 - i]; }
  for (let i = 0; i + 3 < P.length; i += 2) { const dx = P[i + 2] - P[i], dz = P[i + 3] - P[i + 1], w = Math.hypot(dx, dz), m = Math.max(1, Math.round(w)); if (w < .05) continue; const ux = dx / w, uz = dz / w;
    for (let k = 0; k < m; k++) { const x = P[i] + dx * (k + .5) / m, z = P[i + 1] + dz * (k + .5) / m, len = w / m; if (++n % 10 === 0) yield; /* driving is on the left, so the other direction is to the right: (-uz, ux) */
      let t = null, g = 9; const N = near.map(q => [q, nearest(q.p, x, z)]); for (const [q, r] of N) if (q.one && q.c < 10 && r[0] < 24) { const o = q.one < 0 ? -1 : 1, v = (r[1] - x) * -uz + (r[2] - z) * ux, u = (r[1] - x) * ux + (r[2] - z) * uz, G = v - h - q.w / 2; if ((r[3] * ux + r[4] * uz) * o < -.9 && Math.abs(u) < 1.5 && G > .7 && G < g) { g = G; t = q; } }
      if (!t) { out.push(null); continue; }
      const mx = x - uz * (h + g / 2), mz = z + ux * (h + g / 2); let bad = false; for (const [q] of N) { if (q === t) continue; const r = nearest(q.p, mx, mz), d = r[0] - q.w / 2, along = Math.abs(r[3] * ux + r[4] * uz) > .8; if (d < (q.c > 9 ? along ? -9 : 1.4 : along ? .3 : 5.5)) { bad = true; break; } } out.push(bad ? null : [x, z, ux, uz, h, g, t.id, len]); } }
  // pieces shorter than 7 m look like leftovers
  for (let i = 0; i < out.length;) { if (!out[i]) { i++; continue; } let j = i; while (j < out.length && out[j]) j++; if (j - i < 7) out.fill(null, i, j); i = j; } return out;
}
export function around(T, X, Z, r = 175) { const l = []; for (const cells of T.got.values()) for (const k of cells) for (const q of k.r) { q.B ??= box(q.p); if (q.B[0] < X + r && q.B[2] > X - r && q.B[1] < Z + r && q.B[3] > Z - r) l.push(q); } return l; }
export function* details(T, o, C) {
  const X = (o.ci + .5) * CELL, Z = (o.cj + .5) * CELL, all = around(T, X, Z, 200), M = new Mesher(), items = o.items ??= []; let n = 0;
  for (const s of C.r) {
    if (s.f & 3 || s.w < 3) continue;
    if (s.one && s.c <= 5) { const l = yield* strip(s, all), r = rng(s.id % 1e9 + 5); for (let i = 0; i < l.length; i++) { const q = l[i]; if (!q) continue; const [x, z, ux, uz, h, g, id, w] = q, v0 = h + .16, v1 = h + g / 2 + .02, H = .22, u = w / 2 + .01;
        const p = (a, y, v) => [x + ux * a - uz * v, y, z + uz * a + ux * v], v2 = Math.min(v1, v0 + .16), col = i & 1 ? YEL : BLK; M.quad(p(u, 0, v0), p(-u, 0, v0), p(-u, H, v0), p(u, H, v0), L.concrete, col); M.quad(p(-u, H, v2), p(u, H, v2), p(u, H, v0), p(-u, H, v0), L.concrete, col); if (v1 > v2) M.quad(p(-u, H - .02, v1), p(u, H - .02, v1), p(u, H - .02, v2), p(-u, H - .02, v2), L.grass, SOIL);
        if (!l[i - 1]) M.quad(p(-u, 0, v0), p(-u, 0, v1), p(-u, H, v1), p(-u, H, v0), L.concrete, BLK); if (!l[i + 1]) M.quad(p(u, 0, v1), p(u, 0, v0), p(u, H, v0), p(u, H, v1), L.concrete, BLK);
        // the shrubs in the middle belong to the street with the smaller number, so that there is one row of them
        if (s.id < id && g > 1.1 && i % 2 === 0 && l[i - 1] && l[i + 1] && r() < .86) { const v = h + g / 2, k = r(); items.push([k < .78 ? 'shrub' : 'hedge', x - uz * v, z + ux * v, k < .78 ? r() * 6.28 : Math.atan2(-uz, ux), k < .78 ? .55 + r() * .4 : .62, r()]); }
        if (++n % 24 === 0) yield; } }
    // a hump: a low back across the street with stripes, in the middle of a quiet street
    if (!s.one && s.c >= 6 && s.c <= 8 && s.p.length >= 4) { const r = rng(s.id % 1e9 + 11); let D = 0; for (let i = 0; i + 3 < s.p.length; i += 2) D += Math.hypot(s.p[i + 2] - s.p[i], s.p[i + 3] - s.p[i + 1]); if (D < 70 || r() > .4) continue; let at = D * (.35 + r() * .3); for (let i = 0; i + 3 < s.p.length; i += 2) { const dx = s.p[i + 2] - s.p[i], dz = s.p[i + 3] - s.p[i + 1], w = Math.hypot(dx, dz); if (at > w || w < .5) { at -= w; continue; } const x = s.p[i] + dx * at / w, z = s.p[i + 1] + dz * at / w, ux = dx / w, uz = dz / w; if (all.some(q => q !== s && nearest(q.p, x, z)[0] < q.w / 2 + s.w / 2 + 3)) break; hump(M, x, z, ux, uz, s.w); (o.humps ??= []).push([x, z, ux, uz]); break; } yield; }
  }
  if (M.v) o.trims.push(M);
}
// 7 cm high, 90 cm along the street, painted in stripes
function hump(M, x, z, ux, uz, w) { const h = w / 2 - .25, n = Math.max(4, Math.round(h * 2 / .55)), P = (u, y, v) => [x + ux * u - uz * v, y, z + uz * u + ux * v]; for (let i = 0; i < n; i++) { const a = -h + i * h * 2 / n, b = a + h * 2 / n, col = i & 1 ? YEL : BLK; for (const [u0, y0, u1, y1] of [[-.45, .005, -.16, .07], [-.16, .07, .16, .07], [.16, .07, .45, .005]]) M.quad(P(u0, y0, a), P(u0, y0, b), P(u1, y1, b), P(u1, y1, a), L.concrete, col); } }
// ---- poles with power lines and the thick black bundle of cables below them, wires to the houses, now and then a transformer on two poles. Comes last, when walls, gates and shop doors are known ----
const CONC = c(0xa9a59b), WIRE = c(0x1d1d20), GREY = c(0x7c8783), IRON = c(0x54585a), H0 = 8;
const wire = (M, a, b, sag, r, n = 5) => { let p = a; for (let i = 1; i <= n; i++) { const t = i / n, q = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - sag * 4 * t * (1 - t), a[2] + (b[2] - a[2]) * t]; M.bar(p, q, r, L.metal, WIRE, 3); p = q; } };
// small notices on the poles, without telephone numbers: [Kannada, English, board, letters, width]
const NOTES = [['ಮನೆ ಬಾಡಿಗೆಗೆ ಇದೆ', 'TO LET · 2 BHK', '#fbf7ea', '#b3201c', .8], ['ಬಾಡಿಗೆಗೆ', 'TO LET', '#c41f24', '#ffffff', .62], ['ಪಿಜಿ ಮಹಿಳೆಯರಿಗೆ', 'PG FOR LADIES', '#f3c531', '#27221c', .8], ['ಪಿಜಿ ಪುರುಷರಿಗೆ', 'PG FOR GENTS', '#1f5fa8', '#ffffff', .8], ['ಮನೆ ಪಾಠ', 'HOME TUITION · CLASS 1 - 10', '#fbf7ea', '#1b3f86', .7], ['ಯೋಗ ತರಗತಿಗಳು', 'YOGA CLASSES · 6 AM', '#e8f1e2', '#28633a', .8],
  ['ರಕ್ತದಾನ ಶಿಬಿರ', 'BLOOD DONATION CAMP · SUNDAY', '#ffffff', '#c41f24', .85], ['ಕನ್ನಡ ಕಲಿಯಿರಿ', 'LEARN KANNADA IN 30 DAYS', '#f3c531', '#b3201c', .85], ['ಸಂಗೀತ ತರಗತಿಗಳು', 'MUSIC CLASSES · VEENA, VIOLIN', '#f6e9e2', '#6a2a50', .85], ['ಕಸ ಹಾಕಬೇಡಿ', 'DO NOT DUMP GARBAGE', '#ffffff', '#1e7a3c', .8], ['ವಾಹನ ನಿಲ್ಲಿಸಬೇಡಿ', 'NO PARKING', '#ffffff', '#c41f24', .8], ['ಚಾಲನಾ ತರಬೇತಿ', 'DRIVING CLASSES', '#1e2f55', '#f3c531', .75]];
export function* poles(T, o, C) {
  const X = (o.ci + .5) * CELL, Z = (o.cj + .5) * CELL, all = around(T, X, Z, 180); let M = new Mesher(); const S = o.solids ??= [], old = S.slice(), hs = []; for (const cells of T.got.values()) { for (const k of cells) for (const b of k.b) if (Math.abs(b.p[0] - X) < 190 && Math.abs(b.p[1] - Z) < 190) { b.B ??= box(b.p); hs.push(b); } yield; }
  for (const s of C.r) {
    if (s.f & 3 || s.c < 6 || s.c > 8 || s.p.length < 4) continue; const [a, b, e, f] = box(s.p), near = all.filter(q => q !== s && q.c < 10 && q.B[0] < e + 8 && q.B[2] > a - 8 && q.B[1] < f + 8 && q.B[3] > b - 8), H = hs.filter(h => h.B[2] > a - 15 && h.B[0] < e + 15 && h.B[3] > b - 15 && h.B[1] < f + 15), r = rng(s.id % 1e9 + 23), side = r() < .5 ? 1 : -1, d = [0], p = s.p; for (let i = 0; i + 3 < p.length; i += 2) d.push(d.at(-1) + Math.hypot(p[i + 2] - p[i], p[i + 3] - p[i + 1])); const D = d.at(-1); if (D < 45) continue; yield;
    // may one stand here? 'house' gives back the nearest walls for the wires
    const spot = q => { let i = 0; while (i < d.length - 2 && d[i + 1] < q) i++; const w = d[i + 1] - d[i] || 1, ux = (p[i * 2 + 2] - p[i * 2]) / w, uz = (p[i * 2 + 3] - p[i * 2 + 1]) / w, x = p[i * 2] + ux * (q - d[i]) - uz * side * (s.w / 2 + .32), z = p[i * 2 + 1] + uz * (q - d[i]) + ux * side * (s.w / 2 + .32); if (near.some(q => nearest(q.p, x, z)[0] < q.w / 2 + .8)) return null; const to = []; for (const h of H) { if (h.B[0] > x + 13 || h.B[2] < x - 13 || h.B[1] > z + 13 || h.B[3] < z - 13) continue; const g = nearest([...h.p, h.p[0], h.p[1]], x, z); if (g[0] < .45 || inside(h.p, x, z)) return null; if (h.y < .5 && h.h > 2.6 && g[0] < 13) to.push([g[0], g[1], g[2], h.h]); }
      for (const w of old) if (Math.hypot(w.cx - x, w.cz - z) < (w.h === 1.5 ? 2.4 : .3)) return null; for (const g of o.doors || []) if (Math.hypot(g.p[0] - x, g.p[2] - z) < 2.2) return null; if (standsNear(x, z, 4)) return null; to.sort((a, b) => a[0] - b[0]); return { x, z, ux, uz, q, to }; };
    let last = null; for (let q = 9 + r() * 6; q < D - 6; q += 27 + r() * 6) { let P = null; for (const t of [0, 2.5, -2.5, 5, -5]) { if (q + t > 6 && q + t < D - 5 && (P = spot(q + t))) break; yield; } const box2 = r(), drop = r(); yield; if (!P) { last = null; continue; }
      const { x, z, ux, uz } = P, at = (u, y, v) => [x + ux * u - uz * v, y, z + uz * u + ux * v]; M.cyl(x, 0, z, .17, H0, .11, 6, L.concrete, CONC); M.obox([x, z, -uz, ux, -ux, -uz], -.75, H0 - .42, -.05, .75, H0 - .32, .05, L.metal, IRON, ''); S.push({ cx: x, cz: z, w: .15, d: .15, a: 0, h: H0 }); if (r() < .34) { const [text, sub, bg, ink, w] = r.pick(NOTES), e = r() < .5 ? 1 : -1, y = 2.05 + r() * .5; (o.signs ??= []).push([{ text, sub, colours: [bg, ink, ink], font: 'kannada', w, h: w * .56, lit: .03, max: 256 }, at(.19 * e, y, 0), [ux * e, uz * e], { d: .02 }]); }
      if (last && q - last.at < 46) { const o2 = (P2, v, y) => [P2.x - P2.uz * v, y, P2.z + P2.ux * v]; for (const v of [-.68, 0, .68]) wire(M, o2(last.P, v, H0 - (v ? .3 : -.02)), o2(P, v, H0 - (v ? .3 : -.02)), .45, .014); wire(M, o2(last.P, .16, 5.7), o2(P, .16, 5.6), .75 + r() * .3, .04); wire(M, o2(last.P, -.14, 5.9), o2(P, -.14, 5.95), .5 + r() * .5, .02); yield; }
      for (const h of P.to.slice(0, drop < .7 ? 2 : 1)) if (h[0] > 1.2) wire(M, at(0, 6.7, 0), [h[1], Math.min(h[3] - .3, 5.2 + drop), h[2]], .2 + h[0] * .02, .012, 3);
      // a transformer between this pole and one more, two and a half metres further on
      if (box2 < .13) { const Q = spot(P.q + 2.5); if (Q && spot(P.q + 1.25)) { const F = [P.x, P.z, ux, uz, -uz, ux]; M.cyl(Q.x, 0, Q.z, .17, H0, .11, 6, L.concrete, CONC); S.push({ cx: Q.x, cz: Q.z, w: .15, d: .15, a: 0, h: H0 }); for (const v of [-.2, .16]) M.obox(F, -.25, 3.1, v, 2.75, 3.22, v + .06, L.metal, IRON, ''); M.obox(F, .62, 3.22, -.36, 1.88, 4.35, .36, L.metal, GREY, ''); for (let i = 0; i < 6; i++) for (const v of [-.5, .36]) M.obox(F, .7 + i * .2, 3.35, v, .74 + i * .2, 4.2, v + .14, L.metal, GREY, ''); for (const u of [.85, 1.25, 1.65]) { M.cyl(...at(u, 4.35, 0), .05, 4.65, .035, 5, L.metal, c(0x6b3a28)); wire(M, at(u, 4.65, 0), at(u, 6.6, 0), 0, .012, 1); } M.obox(F, -.1, 6.55, -.04, 2.6, 6.63, .04, L.metal, IRON, ''); M.obox(F, 2.2, 1.1, -.42, 2.75, 1.95, -.16, L.metal, GREY, ''); } }
      last = { P, at: q }; if (M.v > 14000) { o.trims.push(M); M = new Mesher(); } }
  }
  if (M.v) o.trims.push(M);
}
export const inside = (p, x, z) => { let q = false; for (let i = 0, n = p.length, j = n - 2; i < n; j = i, i += 2) if ((p[i + 1] > z) !== (p[j + 1] > z) && x < (p[j] - p[i]) * (z - p[i + 1]) / (p[j + 1] - p[i + 1]) + p[i]) q = !q; return q; };
