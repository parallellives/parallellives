// Singing in the small rooms of a noraebang, and dancing where there is a floor for it. src/life/noraebang.js, rooms: content/nightlife.js.
import { Noraebang } from '../../src/life/noraebang.js';
const LATE = h => h > 20.5 || h < 5 ? 1 : h > 17 ? .5 : .2, MOVES = ['dance1', 'dance2', 'dance3'];
export default {
  id: 'noraebang', init(G) {
    this.G = G; this.N = G.noraebang = new Noraebang(G); this.t = 0; this.clubs = [];
    // the crowd on the dance floor of a club: fuller the later it gets
    G.on('store', (B, F, put) => { const b = F.R?.dance; if (!b) return; const n = Math.round([5, 7, 9, 11][G.gfx.tier] * LATE(G.clock.hour)), seen = new Set(), s = Math.floor(Math.abs(B.seed || 0)), at = []; for (let i = 0; i < n; i++) { let q = null; for (let k = 0; k < 20 && !q; k++) { const u = b[0] + .35 + Math.random() * (b[2] - b[0] - .7), v = b[1] + .3 + Math.random() * (b[3] - b[1] - .6); if (!at.some(p => Math.hypot(p[0] - u, p[1] - v) < .72)) q = [u, v]; } if (!q) break; at.push(q); if (seen.size > 9) seen.clear(); const [x, z] = B.P(...q), id = G.night.who(s + i * 37, P => P.age > 19 && P.age < 50 && !P.pack && P.job !== 'driver', seen); put(() => G.people.make(id, { x, z, y: B.y, yaw: F.k.yaw(Math.random() * .9 - .45), state: 'dance', clip: MOVES[i % 3], until: 6 + Math.random() * 9, keep: 1, fixed: 1, room: B })); } });
  },
  offer(P, add, G) { this.N.offer(P, add); const B = P.room, b = B?.floors?.[0]?.R?.dance; if (!b || P.mode) return; const [u, v] = B.uv(P.x, P.z); if (u > b[0] && u < b[2] && v > b[1] && v < b[3]) add({ label: P.emote ? 'Another move' : 'Dance', d: 1.1, run: () => P.gesture(MOVES[this.i = ((this.i || 0) + 1) % 3], { loop: true }) }); },
  update(dt, o, G) {
    this.N.update(dt); const P = G.player, B = P.room, F = B?.floors?.[0]; if (F?.R?.dance) { const t = G.time * 2.1, k = .7 + .3 * Math.max(0, Math.sin(t * PI)) ** 2; F.tone = [.55 + .45 * Math.sin(t * .5), .30 + .28 * Math.sin(t * .37 + 2), .62 + .38 * Math.sin(t * .43 + 4)].map(v => v * k); }
    if ((this.t -= dt) > 0) return; this.t = .5; const near = new Set(); if (G.travel?.away && !G.metro?.sp) for (const d of G.world.city.doors) { if (d.shop?.[1] !== 'danceclub') continue; const r = Math.hypot(d.p[0] - P.x, d.p[2] - P.z); if (r < 45) near.add(d); } /* from the street you hear the bass, inside you hear all of it */
    for (const d of near) { const id = 'dance' + Math.round(d.p[0]) + ',' + Math.round(d.p[2]), here = B?.door === d; if (!this.clubs.includes(id)) this.clubs.push(id); if (B && !here) { G.audio?.loopStop(id); continue; } G.audio?.loopAt(id, 'club', { x: d.p[0] - d.n[0] * 4, y: 1, z: d.p[2] - d.n[1] * 4, vol: here ? 1.5 : .4 * LATE(G.clock.hour), radius: here ? 60 : 16 }); } for (const id of [...this.clubs]) if (![...near].some(d => id === 'dance' + Math.round(d.p[0]) + ',' + Math.round(d.p[2]))) { G.audio?.loopStop(id); this.clubs.splice(this.clubs.indexOf(id), 1); }
  },
};
const PI = Math.PI;
