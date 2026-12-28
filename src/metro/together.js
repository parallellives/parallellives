// Several players underground. A position in the world is of no use there: a train stands still for those who ride in it while the station goes past, and the passages below the
// streets are built once more at the station. So everybody also says where they are as [station or train, metres in its own space, direction], and each screen puts the others where
// that space is on this screen. The trains and all passengers need no messages, they follow the clock. Hooked into the network from here: meState, person and event of src/net/net.js.
import * as B from './build.js';
const cm = v => Math.round(v * 100), num = v => typeof v === 'number' && Number.isFinite(v) && Math.abs(v) < 1e6, good = v => Array.isArray(v) && v.length >= 5 && typeof v[0] === 'string' && v[0].length < 24 && v.slice(1, 5).every(num), turnTo = (a, b, k) => a + Math.atan2(Math.sin(b - a), Math.cos(b - a)) * k;
export class Together {
  constructor(M) { this.M = M; this.on = null; this.ask = null; M.game.on('metro skip', o => this.tell(o)); }
  hook() {
    const N = this.M.game.net; if (!N || this.on === N) return; this.on = N; const me = N.meState, person = N.person, event = N.event; N.meState = () => { const s = me.call(N), v = this.told(); if (v) s[8] = { ...(s[8] || {}), mt: v }; return s; };
    N.person = (p, dt) => { person.call(N, p, dt); if (p.player || p.mt) try { this.show(N, p, dt); } catch (e) { if (!this.bad) console.error(this.bad = e); } }; N.event = m => m?.e === 'metro' ? this.heard(N, m) : event.call(N, m);
  }
  // the frame of the passage under one way out, in the station's own space
  unit(st, k) { const K = this.M.view?.kits.find(q => q.st === st && q.units), u = K?.units[(k - k % 2) / 2]; return u && { x: u.x, z: u.z, a: u.a }; }
  // where I am: 's12' is station 12, 't2.0.7' a train
  told() {
    const M = this.M, P = M.game.player; if (!M.on || !M.sp || P.room !== M.R) return null; const b = P.body, y = P.y; let k, x, z, a = b?.yaw ?? P.yaw; if (M.ride) { const F = M.pose(M.ride.stop.s, M.at.j, M.ride.stop.d); [x, z] = B.into(F, P.x, P.z); a -= F.a; k = 't' + M.ride.id; } else if (M.sp === 'in') { x = P.x - M.st.x; z = P.z - M.st.z; k = 's' + M.st.i; } else { const q = M.ex, U = this.unit(q.st, q.k); if (!U) return null; [x, z] = B.at(U, ...B.into(q.F, P.x, P.z)); a += U.a - q.F.a; k = 's' + q.st.i; } return [k, cm(x), cm(y), cm(z), Math.round(((a % 6.28319) + 6.28319) % 6.28319 * 1000)];
  }
  // from a space of theirs to mine: [x, z, angle to add] or null if it is not to be seen from here
  here(k, x, z) {
    const M = this.M; if (!M.on || !M.sp) return null; if (k[0] === 't') { const id = k.slice(1), t = (M.trains || []).find(t => t.id === id); return M.sp === 'in' && t ? [...B.at(t, x, z), t.a] : null; } const st = M.st; if (!st || +k.slice(1) !== st.i) return null; if (M.sp === 'in') return M.ride && M.moving && M.q?.t >= 14 ? null : [st.x + M.dx + x, st.z + z, 0]; const q = M.ex, U = this.unit(st, q.k); if (!U) return null; const [u, v] = B.into(U, x, z); return v < -B.CL - 8 ? null : [...B.at(q.F, u, v), q.F.a - U.a];
  }
  show(N, p, dt) {
    const M = this.M, e = N.ents.get(p.nid); if (!e?.buf.length) return; const [a, b, k] = N.at(e), v = a[8]?.mt, w = b[8]?.mt, m = good(w) && (k >= .5 || !good(v)) ? w : good(v) ? v : null; if (!m) { if (p.mt) { p.mt = null; this.seat(p, null); if (p.room === M.R) p.room = null; } return; }
    const f = good(v) && good(w) && v[0] === w[0] ? Math.min(k, 1) : 0, i = n => f ? v[n] + (w[n] - v[n]) * f : m[n], q = this.here(m[0], i(1) / 100, i(3) / 100); if (!q) { this.seat(p, null); p.mt = m; if (M.sp) { p.b.show = false; p.fade = 0; p.room = null; } return; }
    const x = p.px ?? q[0], z = p.pz ?? q[1]; p.mt = m; [p.x, p.z] = q; p.y = i(2) / 100; p.yaw = (f ? turnTo(v[4] / 1000, w[4] / 1000, f) : m[4] / 1000) + q[2]; const s = Math.hypot(p.x - x, p.z - z) / Math.max(dt, .004); if (s < 9) p.v = s; p.px = p.x; p.pz = p.z; p.room = M.R; p.b.show = true; p.fade = 1; this.seat(p, p.state === 'sit' ? M.R.seats.find(s => Math.hypot(s.x - p.x, s.z - p.z) < .3 && Math.abs(s.y - p.y) < .6) : null);
  }
  // the place they sit on is taken
  seat(p, s) { const T = this.M.game.people.taken; if (p.msat === s || !p.msat && !s) return; if (p.msat) T.delete(p.msat); p.msat = s || null; if (s) T.add(s); }
  // others in the train I am in: [person, player]
  mates() { const M = this.M, r = M.ride; return r ? M.game.people.list.filter(p => p.player && p.mt?.[0] === 't' + r.id) : []; }
  // you skip ahead: the others in your train may come along
  tell(o) { const N = this.M.game.net; if (!N) return; for (const p of this.mates()) N.link.send({ t: 'e', e: 'metro', to: p.player, d: { k: 'skip', id: o.id, L: o.L, q: o.q, p: o.p } }); }
  heard(N, m) { const M = this.M, d = m.d, r = M.ride; if (!d || d.k !== 'skip' || !r || r.id !== d.id || M.skipTo) return; const L = M.N.by[d.L], s = L?.circles[d.q]?.[d.p], who = N.players.get(m.from); if (!s || s.c.L !== r.L) return; this.ask = { stop: s, name: who?.name || 'Somebody', id: r.id, t: M.now + 26 }; M.game.toast(`${this.ask.name} skips ahead to ${s.s.n[1]}. Press F to come along`, 'tram'); }
  // an invitation that still holds
  get offer() { const a = this.ask, M = this.M; return a && M.ride?.id === a.id && M.now < a.t ? a : this.ask = null; }
}
