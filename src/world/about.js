// How full a house is: who sits together, and who is on their feet: in twos, talking; alone, with a telephone; or on the way across the room.
//   seated(seats, n, r, at)   n of these seats, by preference near at ([x, z]) and beside somebody
//   new About(game).fill(B, F, n, tag, put, r)   n people standing and walking on floor F of the house B
import { angDiff, clamp, damp } from '../engine/util.js';
import { PEOPLE } from '../../content/people.js';
import { everybody } from '../../content/cast.js';
export const CHAT = ['talk1', 'listen1', 'talk3', 'nod', 'listen2', 'laugh', 'talk2', 'idle1', 'talk4', 'listen1']; // two who talk go through these, each from another place in it
const ALONE = ['phone', 'text', 'look', 'idle3', 'wait1', 'phone', 'think'], pick = l => l[Math.floor(Math.random() * l.length)], off = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
let bags; const laden = () => bags ??= everybody().filter(k => PEOPLE[k].pack || PEOPLE[k].helm); // a bag on the back does not go on a chair
export function seated(seats, n, r = Math.random, at = null) {
  const l = seats.slice(), out = []; if (at) { const d = new Map(l.map(s => [s, Math.hypot(s.x - at[0], s.z - at[1]) * (.5 + r())])); l.sort((a, b) => d.get(a) - d.get(b)); } else for (let i = l.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [l[i], l[j]] = [l[j], l[i]]; }
  while (out.length < n && l.length) { const s = l.splice(at && r() < .35 ? Math.floor(r() * l.length) : 0, 1)[0]; out.push(s); if (out.length < n && r() < .65) { let best = -1, bd = 1.9; for (let i = 0; i < l.length; i++) { const d = off(s, l[i]); if (d > .45 && d < bd) { bd = d; best = i; } } if (best >= 0) out.push(l.splice(best, 1)[0]); } } return out;
}
export class About {
  constructor(game) { this.game = game; this.on = []; }
  empty() { this.on = []; }
  // room for somebody to stand; not on the stairs, in the lift or in anybody's way through the front door
  free(B, F, x, z, l = [], gap = .8) {
    const y = B.L[F.f].y + .12, [u, v] = B.uv(x, z), C = B.core, dv = B.L[F.f].inset || 0; if (u > C.u0 - .2 && u < C.u1 + .2 && v > C.v0 - dv - .35 && v < C.v1 - dv + .35 || B.inStair(u, v)) return false; if (F.f === 0 && Math.hypot(u - C.du, v - .6) < 1.5) return false;
    const q = F.solids.push(x, z, .27, y); return Math.hypot(q[0] - x, q[1] - z) < .012 && !l.some(s => Math.hypot(s.x - x, s.z - z) < gap);
  }
  // nothing in between, for somebody who walks there in a straight line
  lane(B, F, a, b) { const l = off(a, b), n = Math.ceil(l / .22); for (let i = 1; i < n; i++) if (!this.free(B, F, a.x + (b.x - a.x) * i / n, a.z + (b.z - a.z) * i / n)) return false; return true; }
  // places known to be in the rooms: the chairs (but where people live behind doors of their own, only the hall), the front of the lift, behind the front door
  from(B, F) { const C = B.core, dv = B.L[F.f].inset || 0, l = F.flats ? [] : F.seats.filter(s => !s.priv).map(s => [s.x, s.z]); for (const L of [F.lift, F.lift2]) if (L) l.push([L.p1[0], L.p1[1] ?? L.p1[2]]); for (const v of [C.v0 - dv - 1.2, C.v0 - dv - 2.4]) if (v > 1) l.push(B.P(C.uc ?? C.du, v)); if (F.f === 0) l.push(B.P(C.du, 1.6), B.P(C.du, 3)); return l; }
  // nobody waits right in front of the lift: these count as taken
  doors(F) { return [F.lift, F.lift2].flatMap(L => !L ? [] : [0, .9].map(d => { const [a, b] = [L.p0, L.p2], x = b[0] - a[0], z = b[1] - a[1], l = Math.hypot(x, z) || 1; return [1, -1].map(s => ({ x: L.p1[0] - z / l * d * s, z: L.p1[1] + x / l * d * s })); }).flat()); }
  spot(B, F, from, taken, r, far = 3.4) {
    const y = B.L[F.f].y + 1.25; for (let i = 0; i < 26; i++) { const [a, b] = from[Math.floor(r() * from.length)], w = r() * 6.283, d = .8 + r() * (far - .8), x = a + Math.sin(w) * d, z = b + Math.cos(w) * d; if (!this.free(B, F, x, z, taken) || F.solids.ray(a, b, Math.sin(w), Math.cos(w), d, y) < d - .02) continue; return { x, z }; } return null;
  }
  // somebody who is not in this house yet. Many are asked for at once, before the first of them is there, so everybody who has been chosen is remembered here too. sit: for a chair; at: where, so that when there are more people than faces two of the same are far from each other
  who(B, tag, not = [], sit, at) { if (sit) not = [...not, ...laden()]; const P = this.game.people, now = this.game.time, l = (this.asked = (this.asked || []).filter(q => now - q.t < 8)), here = new Set([...not, ...l.filter(q => q.B === B).map(q => q.av), ...P.list.filter(p => p.room === B).map(p => p.av)]), no = new Set(not), far = id => Math.min(99, ...[...l.filter(q => q.B === B && q.at).map(q => ({ av: q.av, x: q.at.x, z: q.at.z })), ...P.list.filter(p => p.room === B)].filter(q => q.av === id).map(q => at ? off(q, at) : 0));
    let av = P.avatar(tag, here) || P.avatar('casual', here) || P.avatar(undefined, here); if (!av) for (let i = 0, d = -1; i < 10; i++) { const id = P.avatar(i < 3 ? tag : 'casual', no), e = id ? far(id) : -1; if (e > d) { d = e; av = id; } } if (av) l.push({ B, av, t: now, at }); return av; }
  fill(B, F, n, tag, put, r = Math.random) {
    const G = this.game, from = this.from(B, F), taken = [...F.staff, ...(F.stand || [])].map(s => ({ x: s.x, z: s.z })); if (!from.length) return; const lifts = this.doors(F), add = (s, yaw, o, then) => put(async () => { const p = await G.people.make(this.who(B, tag, [], 0, s), { x: s.x, z: s.z, y: B.floorY(s.x, s.z, B.L[F.f].y), yaw, state: 'fixed', fixed: 1, room: B, ...o }); if (p) then?.(p); return p; });
    for (let i = 0; i < n;) {
      const s = this.spot(B, F, from, [...taken, ...lifts], r); if (!s) return; taken.push(s);
      if (n - i > 1 && r() < .5) { let q = null; for (let k = 0; k < 8 && !q; k++) { const w = r() * 6.283, x = s.x + Math.sin(w) * .85, z = s.z + Math.cos(w) * .85; if (this.free(B, F, x, z, [...taken, ...lifts].filter(t => t !== s))) q = { x, z, w }; }
        if (q) { taken.push(q); const k = Math.floor(r() * CHAT.length), turn = d => [...CHAT.slice(k + d), ...CHAT.slice(0, k + d)]; for (const [t, a, l] of [[s, q.w, turn(0)], [q, q.w + Math.PI, turn(1)]]) add(t, a, { clip: l[0], clips: l, until: 4 + r() * 6 }); i += 2; continue; } }
      if (r() < .65) add(s, r() * 6.283, { clip: 'idle1' }, p => this.on.push({ p, B, F, t: 1 + r() * 5, to: null })); else { const clip = ALONE[Math.floor(r() * ALONE.length)]; add(s, r() * 6.283, { clip, hold: clip === 'phone' || clip === 'text' ? 'phone' : null }); } i++;
    }
  }
  // those who walk: a while here, then across to where they can go in a straight line
  update(dt) {
    const G = this.game, P = G.player; for (const f of this.on) {
      const { p, B, F } = f; if (p.gone || p.state !== 'fixed' || p.far > 45 || B.floors[F.f] !== F) continue;
      if (!f.to) { if ((f.t -= dt) > 0) continue; f.t = .3; f.from ??= this.from(B, F); const l = [...G.people.list.filter(q => q !== p && q.room === B && Math.abs(q.y - p.y) < 1), ...(f.lifts ??= this.doors(F))]; for (let i = 0; i < 6 && !f.to; i++) { const s = this.spot(B, F, f.from, l, Math.random), d = s ? off(s, p) : 0; if (d > 1.6 && d < 16 && this.lane(B, F, p, s)) { f.to = s; f.wait = 0; p.hold = null; p.moving = undefined; } } continue; }
      const dx = f.to.x - p.x, dz = f.to.z - p.z, r = Math.hypot(dx, dz); if (r < .14 || f.wait > 2.5) { f.to = null; f.t = 2 + Math.random() * 9; p.v = 0; p.clip = pick(ALONE); p.hold = p.clip === 'phone' || p.clip === 'text' ? 'phone' : null; p.time = 0; p.moving = undefined; p.b.rate = 1; G.people.anim(p); continue; }
      const a = Math.atan2(dx, dz), sn = Math.sin(a), cs = Math.cos(a), way = q => { const ex = q.x - p.x, ez = q.z - p.z, w = ex * sn + ez * cs; return w > 0 && w < .85 && Math.abs(ex * cs - ez * sn) < .45 && Math.abs(q.y - p.y) < 1; }; const stop = P.room === B && way(P) || G.people.list.some(q => q !== p && q.room === B && !q.seat && way(q));
      f.wait = stop ? f.wait + dt : Math.max(0, f.wait - dt); p.yaw += clamp(angDiff(p.yaw, a), -5 * dt, 5 * dt); p.v = damp(p.v, stop ? 0 : Math.min(1.05 * (p.pace || 1), r * 2.5 + .25) * (Math.abs(angDiff(p.yaw, a)) > 1 ? .3 : 1), 7, dt); const m = Math.min(p.v * dt, r), q = F.solids.push(p.x + sn * m, p.z + cs * m, .2, B.L[F.f].y + .12); if (!stop && Math.hypot(q[0] - p.x, q[1] - p.z) < m * .3) f.wait += dt * 2; p.x = q[0]; p.z = q[1]; G.people.gait(p);
    }
  }
}
