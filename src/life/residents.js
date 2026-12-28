// The many people of a city who are put together from the parts of the character menu (content/residents.js, about 200 for each city). There is no room for all of them at once on the graphics card, so
// only some are about at any time, and every few seconds one of them goes home and somebody else comes out: who walks through a city for an hour keeps meeting new faces.
// Who is about follows from the time alone, so it is the same for all players; with better graphics there are more, among them all of those that the others have.
import { PEOPLE } from '../../content/people.js';
import { RESIDENT } from '../../content/cast.js';
import { alike, pack } from '../core/look.js';
const MANY = [14, 26, 38, 54], STEP = 14, FIRST = 14; // how many, by graphics setting; seconds until the next one comes; how many are there when you arrive
export class Residents {
  constructor(game) { this.game = game; this.id = null; this.at = -1; this.set = new Set(); this.busy = 0; this.t = 0; }
  get list() { return RESIDENT[this.id] || []; }
  /** may be met here and now: everybody who is no resident, and those whose turn it is */
  out(id) { return !PEOPLE[id]?.res || this.set.has(id); }
  /** is there one who could be out and is not? list: who is */
  spare(list) { const B = this.game.bodies, on = new Set(list.map(p => p.av)); for (const k of this.set) if (B.av[k] && !on.has(k) && PEOPLE[k].job !== 'palace') return true; return false; }
  // whose turn it is. Nobody who looks like one of the players
  turn(id = this.game.travel?.id) {
    const l = RESIDENT[id] || [], n = Math.min(MANY[this.game.gfx.tier] ?? 26, l.length), at = Math.floor(Date.now() / 1000 / STEP); if (id === this.id && at === this.at && n === this.n) return; this.id = id; this.at = at; this.n = n;
    const G = this.game, us = [G.player?.av, ...[...G.net?.players?.values() || []].map(q => 'mix/' + q.look)].filter(a => a?.startsWith?.('mix/')).map(a => a.slice(4)); this.set = new Set(); for (let i = 0; i < n; i++) { const k = l[(at + i) % l.length]; if (!us.some(u => alike(u, pack(PEOPLE[k].mix)))) this.set.add(k); }
  }
  /** the first of them, before you see the place */
  async arrive(id) { this.turn(id); await Promise.all([...this.set].slice(-FIRST).map(k => this.game.bodies.load(k).catch(e => console.warn('people', k, e)))); }
  update(dt) {
    if ((this.t -= dt) > 0 || this.game.travel?.busy) return; this.t = .4; this.turn(); const B = this.game.bodies;
    if (this.busy < 2) for (const k of this.set) if (!B.loading[k]) { this.busy++; B.load(k).catch(e => console.warn('people', k, e)).finally(() => { this.busy--; this.t = 0; }); if (this.busy >= 2) break; }
    for (const k in B.av) if (!this.out(k) && B.av[k].ready) { B.drop([k]); if (!B.av[k]) break; } // one at a time; whoever is still somewhere to be seen stays until they are gone
  }
}
