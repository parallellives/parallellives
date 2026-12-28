// Number plates of the place you are in. The models carry the plate of the first city; elsewhere data.plates(kind) of the place gives another one:
//   { bg, ink, text, band: [colour, 'IND'], font }, or nothing, then the plate of the model stays.
//   { board: 1, text, font } from data.boards(kind) is the lit sign of a bus: number and where it goes.
//   plates(traffic, data)       puts them on (every kind of vehicle has one plate); without data.plates the old ones come back
import * as THREE from 'three';
const W = 512, H = 128;
export function draw(o) {
  const c = document.createElement('canvas'), g = c.getContext('2d'); if (o.board) { c.width = 768; c.height = H; g.fillStyle = '#0a0a0b'; g.fillRect(0, 0, 768, H); g.fillStyle = '#ffb63e'; g.textAlign = 'center'; g.textBaseline = 'middle'; let s = 96; do g.font = `700 ${s -= 2}px ${o.font || 'Oswald, sans-serif'}`; while (s > 30 && g.measureText(o.text).width > 730); g.fillText(o.text, 384, H / 2 + (o.dy ?? 4)); return map(c, THREE.SRGBColorSpace); } c.width = W; c.height = H; g.fillStyle = o.ink; g.fillRect(0, 0, W, H); g.fillStyle = o.bg; g.beginPath(); g.roundRect(5, 5, W - 10, H - 10, 12); g.fill();
  let x = 22; if (o.band) { g.fillStyle = o.band[0]; g.beginPath(); g.roundRect(5, 5, 52, H - 10, [12, 0, 0, 12]); g.fill(); g.fillStyle = '#fff'; g.font = '700 21px sans-serif'; g.textAlign = 'center'; g.fillText(o.band[1], 31, H - 22); x = 68; }
  const w = W - 20 - x; g.fillStyle = o.ink; g.textAlign = 'center'; g.textBaseline = 'middle'; let s = 92; do g.font = `700 ${s -= 2}px ${o.font || 'sans-serif'}`; while (s > 30 && g.measureText(o.text).width > w); g.fillText(o.text, x + w / 2, H / 2 + 6);
  return map(c, THREE.NoColorSpace);
}
function map(c, space) { const t = new THREE.CanvasTexture(c); t.flipY = false; /* as in the models */ t.colorSpace = space; t.anisotropy = 4; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t;
}
export function plates(T, data) {
  for (const k in T.models) for (const [P, o] of [[T.models[k].plate, data?.plates?.(k)], [T.models[k].board, data?.boards?.(k)]]) { if (!P) continue; for (const m of P) { const u = m.uniforms.tM; m.userData.plate ??= u.value; if (u.value !== m.userData.plate) u.value.dispose(); u.value = o ? draw(o) : m.userData.plate; } }
}
