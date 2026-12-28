// The ground floor of houses of commerce in Seoul where there is no shop to enter: small offices and clinics (dark late in the evening), roller shutters
// and only now and then a lit lobby; the way up to the floors above is a real door (entrances.js). town.js calls it by look.front (docs/places.md). Follows from the house, so that every player sees the same.
import { L } from '../../engine/mesher.js';
import { hex as c } from '../../engine/util.js';
const SHUT = [0xb9bdbf, 0xa9b0b4, 0xc9c5b8, 0x8f9da6, 0x6f8797, 0xd4d3cd, 0x9aa79c].map(c), FILM = [0xe6ebec, 0xdfe7ea, 0xe9e6dc, 0xcfdde4].map(c), STONE = [0x6b6a68, 0x8b8781, 0x4a4b4e, 0xa39b8e].map(c), FRAME = c(0x26292c), STEP = c(0xb4b0a8);
const mix = (a, b) => { let h = Math.imul(a ^ 0x9e3779b9, 0x85ebca6b) ^ Math.imul(b + 1, 0xc2b2ae35); h ^= h >>> 15; h = Math.imul(h, 0x2c1b3c6d); return (h ^ h >>> 13) >>> 0; };
export function front(F, x0, x1, y, h, S, seed) {
  if (!S.work) return false; const w = x1 - x0, n = Math.max(1, Math.round(w / 3.8)), u = w / n; if (u < 1.8) return true;
  for (let i = 0; i < n; i++) {
    const a = x0 + i * u + .16, b = x0 + (i + 1) * u - .16, t = y + Math.min(2.9, h - .75), m = (a + b) / 2, H = mix(seed, i), k = S.glass ? (H % 100 < 40 ? 0 : 95) : H % 100, e = H >>> 8; /* a tower: offices and its lobby, no shutters */
    if (k < 36 || k >= 76 && k < 90) { /* an office or a clinic: a sill, glass with a pale film at eye level, thin frames */
      F.q(a, y, b, y + .5, .02, L.concrete, STONE[e % 4]); F.glass(a, y + .5, b, t, .03, x0 + i * u, y, u, h - .3, seed + i, 1); if (e % 3) F.q(a, y + 1.05, b, y + (e % 3 === 1 ? 1.75 : 1.45), .045, L.smooth, FILM[e % 4]); const q = Math.max(1, Math.round((b - a) / 1.3)); for (let j = 0; j <= q; j++) { const x = a + (b - a) * j / q; F.bx(x - .025, y + .5, .03, x + .025, t, .08, L.metal, FRAME, 'lrf'); } F.bx(a, t - .05, .03, b, t + .05, .09, L.metal, FRAME, 'tbf');
    } else if (k < 76) { /* shut for today, or for good */
      const col = SHUT[e % SHUT.length]; F.q(a, y + .04, b, t - .24, .03, L.ribbed, col); F.bx(a - .04, t - .26, 0, b + .04, t + .08, .24, L.metal, col, 'lrbf'); for (const x of [a, b]) F.bx(x - .04, y, 0, x + .04, t - .26, .07, L.metal, FRAME, 'lrf');
    } else F.glass(a, y + .3, b, t + .1, .03, x0 + i * u, y, u, h - .3, seed + i, 4);
  } return true;
}
