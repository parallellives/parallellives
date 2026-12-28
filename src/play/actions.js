// "Press E to ...": anything can offer an action; the best one near you is shown and runs when you press its key.
import { angDiff } from '../engine/util.js';
const KEYS = ['E', 'F', 'X'];
export class Actions {
  constructor(game) { this.game = game; this.src = []; this.cur = {}; this.t = 0; }
  // fn(player, add) is called a few times a second; call add({ label, at: [x, z] or d, r, key: 'E'|'F'|'X', run, icon }) for each thing on offer
  offer(fn) { this.src.push(fn); return () => this.src.splice(this.src.indexOf(fn), 1); }
  get off() { const G = this.game; return G.frozen || G.paused || G.modal || G.player.mode && !G.player.mode.offer || G.interiors?.ride; }
  update(dt) {
    const G = this.game, P = G.player; if (this.off) { if (this.cur.E || this.cur.F || this.cur.X) { this.cur = {}; G.emit('prompts', this.cur); } return; }
    if ((this.t -= dt) <= 0) { this.t = .1; const best = {}; const add = a => { if (!a) return; let d = a.d ?? 0; if (a.at) { const dx = a.at[0] - P.x, dz = a.at[1] - P.z; d = Math.hypot(dx, dz); if (d > (a.r ?? 1.8)) return; if (d > .5) d += Math.abs(angDiff(G.cam.yaw + Math.PI, Math.atan2(dx, dz))) * .35; } d -= a.prio || 0; const k = a.key || 'E'; if (!best[k] || d < best[k].score) { a.score = d; best[k] = a; } }; for (const f of P.mode?.offer ? [(_, a) => P.mode.offer(a)] : this.src) { try { f(P, add); } catch (e) { console.error('in action', e); } }
      const same = KEYS.every(k => best[k]?.label === this.cur[k]?.label); this.cur = best; if (!same) G.emit('prompts', best); }
    for (const k of KEYS) if (this.cur[k] && G.input.tap('Key' + k)) { this.run(k); break; }
    if (!this.cur.F && !P.riding && !P.mode && G.input.tap('KeyF')) G.driving.reach(); // no car right here: run to the nearest one
  }
  run(k) { const a = this.cur[k]; if (!a || this.off) return; this.cur = {}; this.t = .25; this.game.emit('prompts', {}); this.game.emit('action', a); a.run(); }
}
