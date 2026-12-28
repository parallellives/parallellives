// The bones of a face: pushes places of a head outwards, up or forwards, softly round each place. The kinds of faces and what can be changed by hand are in content/looks.js.
// Places are given in pixels of the picture of a head (all heads share its layout); those beside the middle have a mirror on the other side.
const SPOT = { eye: [442, 290], outer: [411, 292], lid: [442, 278], under: [442, 315], brow: [438, 256], nasion: [512, 280], bridge: [512, 312], tip: [512, 346], wing: [479, 361], base: [512, 374], upper: [512, 402], lower: [512, 430], corner: [462, 415], chin: [512, 470], ment: [474, 476], throat: [512, 520], jaw: [352, 468], angle: [300, 440], bone: [372, 332], hollow: [385, 400], temple: [345, 250], fore: [512, 200] };
const RING = { m: [1.545, -.28], f: [1.482, -.22] }, soft = v => (v = Math.max(0, Math.min(1, v)), v * v * (3 - 2 * v)); // where the neck begins: nothing moves below it
const where = (L, [x, y]) => { let best = 9, k = 0; for (let i = 0; i < L.v; i++) { const d = Math.hypot(L.uv[i * 2] / 65535 - .5 - x / 2048, L.uv[i * 2 + 1] / 65535 - y / 1024); if (d < best) { best = d; k = i; } } return [L.pos[k * 3], L.pos[k * 3 + 1], L.pos[k * 3 + 2]]; };
/** head: from parse(); parts: [[what, how much], ...], what: { spot: [out, up, forwards, reach] in millimetres, wide, long: shares }. Gives a new head */
export function mould(head, sex, parts) {
  const at = head.at ??= Object.fromEntries(Object.entries(SPOT).map(([k, p]) => [k, where(head.lods[0], p)])), G = []; let wide = 0, long = 0;
  for (const [w, k] of parts) if (w && k) for (const n in w) { if (n === 'wide') wide += w[n] * k; else if (n === 'long') long += w[n] * k; else { const [x, y, z, r] = w[n], p = at[n], mid = Math.abs(SPOT[n][0] - 512) < 5, s = 1e6 / (r * r); for (const q of mid ? [1] : [1, -1]) G.push([mid ? 0 : p[0] * q, p[1], p[2], mid ? 0 : x * k * Math.sign(p[0] * q) / 1000, y * k / 1000, z * k / 1000, s]); } }
  if (!G.length && !wide && !long) return head;
  const [y0, lean] = RING[sex], eye = at.eye[1], D = [0, 0, 0], N = [0, 0, 0];
  const push = (x, y, z, nx = 0, ny = 0, nz = 0) => { const f = soft((y - y0 - lean * z) / .035); D[0] = D[1] = D[2] = N[0] = N[1] = N[2] = 0; if (!f) return; const l = Math.max(-.13, Math.min(.05, y - eye)); D[0] = wide * x; D[1] = long * l; N[0] = wide * nx; N[1] = long * ny;
    for (const g of G) { const a = x - g[0], b = y - g[1], c = z - g[2], q = (a * a + b * b + c * c) * g[6]; if (q > 14) continue; const e = Math.exp(-.5 * q), h = -e * g[6] * (g[3] * nx + g[4] * ny + g[5] * nz); D[0] += g[3] * e; D[1] += g[4] * e; D[2] += g[5] * e; N[0] += a * h; N[1] += b * h; N[2] += c * h; }
    for (let i = 0; i < 3; i++) { D[i] *= f; N[i] *= f; } };
  const B = head.bones, name = n => B.findIndex(b => b.n === n), pivot = b => { const i = b.i; return [0, 1, 2].map(k => -(i[k] * i[3] + i[4 + k] * i[7] + i[8 + k] * i[11])); }, balls = [name('REye'), name('LEye')], go = B.map((b, k) => { const p = pivot(b); push(p[0], p[1], p[2] + (balls.includes(k) ? .012 : 0)); return [...D]; });
  const turn = (i, d) => [0, 4, 8].map(r => i[r] * d[0] + i[r + 1] * d[1] + i[r + 2] * d[2]), small = /Eye|Mouth|Lip|lip|Cheek|brow|Caninus|Masseter|MJaw|MNose|MTongue/;
  const bones = B.map((b, k) => { if (!small.test(b.n)) return b; const d = go[k], up = B[b.p], du = small.test(up.n) ? go[b.p] : [0, 0, 0], t = turn(up.i, d.map((v, j) => v - du[j])), m = turn(b.i, d), i = [...b.i]; i[3] -= m[0]; i[7] -= m[1]; i[11] -= m[2]; return { ...b, t: b.t.map((v, j) => v + t[j]), i }; });
  const lods = head.lods.map(L => { const pos = L.pos.slice(), nor = L.nor.slice(); for (let i = 0; i < L.v; i++) { let ball = -1; for (let k = 0; k < 4; k++) if (L.weight[i * 4 + k] > 127 && balls.includes(L.joint[i * 4 + k])) ball = L.joint[i * 4 + k]; const p = i * 3, q = i * 4;
      if (ball >= 0) { for (let k = 0; k < 3; k++) pos[p + k] += go[ball][k]; continue; } // an eyeball stays round
      const n = [nor[q] / 127, nor[q + 1] / 127, nor[q + 2] / 127]; push(pos[p], pos[p + 1], pos[p + 2], ...n); for (let k = 0; k < 3; k++) { pos[p + k] += D[k]; n[k] -= N[k]; } const s = 127 / (Math.hypot(...n) || 1); for (let k = 0; k < 3; k++) nor[q + k] = Math.round(n[k] * s); } return { ...L, pos, nor }; });
  return { bones, lods };
}
