// Hwaseong, the fortress in the middle of Suwon: four gates, the pavilions along the wall and the palace inside it. The wall itself comes from the map (assets/places/seoul/walls.json, tools/map/fort.py),
// and so do the outlines of the pavilions and of the palace; the gates are the builders of src/world/hanok.js with other measures.
import { L } from '../../../src/engine/mesher.js';
import { hex as c } from '../../../src/engine/util.js';
import { gate } from '../../../src/world/hanok.js';
const PI = Math.PI, STONE = c(0xcfc8ba), BRICK = c(0xa49c92), near = (x, z, a, b, r) => (x - a) * (x - a) + (z - b) * (z - b) < r * r;
// the half-round wall in front of a gate, open in the middle. o: { x, z, yaw } of the gate, r: how wide, v: how far in front of the gate it begins
function moon(S, o, r, v, h = 5.2) { const cs = Math.cos(o.yaw), sn = Math.sin(o.yaw), G = (u, w) => [o.x + cs * u + sn * w, o.z - sn * u + cs * w], n = 12, p = Array.from({ length: n + 1 }, (_, i) => { const a = i / n * PI; return G(Math.cos(a) * r, v + Math.sin(a) * r); }); for (let i = 0; i < n; i++) { if (i === n / 2 - 1 || i === n / 2) continue; const a = p[i], b = p[i + 1], w = Math.hypot(b[0] - a[0], b[1] - a[1]), ux = (b[0] - a[0]) / w, uz = (b[1] - a[1]) / w, F = [a[0], a[1], ux, uz, -uz, ux], M = S.M; M.obox(F, -.4, 0, -1.7, w + .4, h, 1.7, L.ashlar, STONE, 'b'); for (const s of [-1, 1]) M.obox(F, -.3, h, s > 0 ? 1.2 : -1.7, w + .3, h + 1, s > 0 ? 1.7 : -1.2, L.brick_pale, BRICK, 'b'); S.wall(a[0], a[1], b[0], b[1], 3.4, h + 1); } }
const G = (id, x, z, yaw, o, r, v) => ({ id, x, z, hollow: true, takes: o.takes || [], *build(S) { gate(S, { x, z, yaw, h: 6.4, tall: 4.4, ...o }); yield; if (r) moon(S, { x, z, yaw }, r, v); } });
export const sites = [
  G('paldalmun', 3429, 32042.6, -.02, { w: 53, d: 12, arches: [[0, 2.6, 2.9]], hip: 1, hallW: 24, hallD: 9.4, name: '八達門', takes: [[3416.7, 32043.0], [3416.6, 32039.1], [3439.5, 32045.2], [3421.2, 32048.3], [3403.3, 32043.2], [3442.7, 32042.6], [3403.2, 32039.5], [3403.2, 32039.5], [3453.9, 32038.6], [3442.6, 32038.8], [3425.6, 32069.1], [3425.6, 32069.4], [3425.9, 32071.5], [3433.8, 32070.0], [3410.1, 32051.2], [3435.5, 32068.6], [3419.4, 32039.5]] }, 18, 5),
  G('janganmun', 3207, 30799.5, -2.61, { w: 44, d: 12, arches: [[0, 2.7, 3]], hip: 1, hallW: 25, hallD: 9.6, name: '長安門' }, 18, 5),
  G('hwaseomun', 2795, 31165, -2.92, { w: 17, d: 8, h: 5, tall: 3.4, arches: [[0, 1.9, 2.1]], hallW: 11.5, hallD: 6.2, name: '華西門' }, 9.5, 3.4),
  G('changnyongmun', 4165.3, 30911.9, PI / 2, { w: 19, d: 10, h: 5.4, tall: 3.4, arches: [[0, 2, 2.3]], hallW: 12.5, hallD: 7, name: '蒼龍門', takes: [[4165.2, 30919.6], [4166.0, 30915.5], [4161.3, 30917.7], [4172.8, 30922.0]] }, 10.5, 4),
];
// houses of the map that are halls with tiled roofs: the palace, the pavilions and lookouts along the wall
const ALONG = [[3676.8, 31955.6], [4101.4, 31124.3], [3983.3, 31384.4], [3756.9, 31747.8], [3110.4, 32083], [3031.4, 32288.9], [2726.9, 31498.4], [2791.9, 31130.7], [2903.2, 31071.4], [3032.1, 30976.2], [3398.3, 30825.7], [3670.1, 30959.6], [3971.9, 30845.7], [4101.9, 30746.9], [2684.8, 31298.9], [2991.6, 32097.4], [2823.6, 31892.9], [2851.1, 31694.7], [3440.6, 31601.7], [3044.3, 31414.4]];
export const quarters = [{ id: 'haenggung', style: 'palace', has: (b, x, z) => z > 30600 && b.h < 26 && (x > 3080 && x < 3232 && z > 31462 && z < 31690 || ALONG.some(p => near(x, z, p[0], p[1], 5))) }];
