// The underground of a place as numbers: lines, stations, the timetable and the way from one station to another. Nothing in here draws anything.
// Every train is a function of the clock (G.time, the same for everybody who plays together), so all players see the same train without a message about it.
// A line is one or more circles of stops: out along the line, back again, and so on for ever; a loop line has one circle for each direction.
export const T = 20, STOP = 8, GAP = 2, ACC = 4, OUT = 72, HALF = 6; // seconds from stop to stop, seconds at the platform, a train at every GAP-th stop, m/s2, metres until it is out of sight, seconds that takes
const mod = (a, n) => ((a % n) + n) % n, clamp = (v, a = 0, b = 1) => v < a ? a : v > b ? b : v, soft = t => t * t * (3 - 2 * t);
const hash = s => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619) >>> 0; return h; };
export class Lines {
  constructor(d) {
    this.st = d.st.map((s, i) => ({ ...s, i, lines: [] })); this.lines = d.lines.map((l, i) => ({ ...l, i, ph: hash(l.id) % T, circles: [] })); this.by = Object.fromEntries(this.lines.map(l => [l.id, l]));
    for (const L of this.lines) {
      const n = L.st.length, k = L.loop ? 0 : L.st.indexOf(L.st[0], 1), C = L.circles; const go = (a, b, d) => { const o = []; for (let i = a; d ? i >= b : i <= b; d ? i-- : i++) o.push({ i, d }); return o; };
      if (L.loop) C.push(go(0, n - 1, 0), go(n - 1, 0, 1)); else if (k > 0) { L.turn = k; C.push([...go(k, n - 1, 0), ...go(n - 1, k, 1), ...go(1, k - 1, 0).map(q => ({ ...q, d: 1 }))]); } /* the end of the line is a ring that is only run in one direction */ else C.push([...go(0, n - 1, 0), ...go(n - 1, 0, 1)]);
      L.at = new Map(); C.forEach((c, q) => { c.n = c.length; c.L = L; c.q = q; c.k = Math.max(1, Math.floor(c.n / GAP)); c.o = L.loop && q && c.n % GAP ? 1 : 0; /* the two directions take turns */ c.forEach((s, p) => { s.p = p; s.c = c; s.s = this.st[L.st[s.i]]; L.at.set(s.i + ',' + s.d, s); }); c.forEach((s, p) => { s.next = c[(p + 1) % c.n]; s.prev = c[mod(p - 1, c.n)]; s.last = s.next.s === s.s; /* everybody out: the train turns round */ }); });
      L.st.forEach((s, i) => { if (k > 0 && i === 0) return; this.st[s].lines.push({ L, i, j: this.st[s].lines.length }); });
    }
  }
  // the stop of a line at a station in one direction (0 or 1), or null
  stop(L, i, d) { return L.at.get(i + ',' + d) || null; }
  platform(s, l) { return this.st[s].lines.find(q => q.L.id === l) || null; }
  // where train k of a circle is: { stop, t: seconds since it stopped there, 0..T }
  train(c, k, time) { const u = mod(((time + c.L.ph) / T + c.o) - k * GAP, c.n), p = Math.floor(u); return { c, k, id: `${c.L.id}.${c.q}.${k}`, stop: c[p], t: (u - p) * T }; }
  // the same as a number of stops since the beginning of time, for things that happen on board
  count(c, k, time) { return (time + c.L.ph) / T + c.o - k * GAP; }
  find(id, time) { const [l, q, k] = String(id).split('.'), L = this.by[l], c = L?.circles[+q]; return c && +k >= 0 && +k < c.k ? this.train(c, +k, time) : null; }
  // the trains to be seen at a stop now: one that stands there or leaves, and one that is just coming. x: metres from its place, negative before it
  seen(stop, time) { const c = stop.c, o = []; for (let k = 0; k < c.k; k++) { const u = mod(((time + c.L.ph) / T + c.o) - k * GAP - stop.p, c.n) * T, b = u - c.n * T; if (u < STOP + HALF) o.push({ c, k, id: `${c.L.id}.${c.q}.${k}`, t: u, x: u < STOP ? 0 : ACC / 2 * (u - STOP) ** 2, v: u < STOP ? 0 : ACC * (u - STOP), stop }); else if (b > -HALF) o.push({ c, k, id: `${c.L.id}.${c.q}.${k}`, t: b, x: -ACC / 2 * b * b, v: -ACC * b, stop }); } return o; }
  // seconds until the next trains stop here (0: one stands there with open doors)
  wait(stop, time, n = 2) { const c = stop.c, o = []; for (let k = 0; k < c.k; k++) { const u = mod(((time + c.L.ph) / T + c.o) - k * GAP - stop.p, c.n) * T; o.push(u < STOP - 1.5 ? 0 : c.n * T - u); } return o.sort((a, b) => a - b).slice(0, n); }
  // for somebody in the train: metres from the last stop (0..OUT), then towards the next one (-OUT..0)
  ride(t) { return t < STOP ? { x: 0, v: 0, on: 0 } : t < STOP + HALF ? { x: ACC / 2 * (t - STOP) ** 2, v: ACC * (t - STOP), on: 0 } : { x: -ACC / 2 * (T - t) ** 2, v: ACC * (T - t), on: 1 }; }
  // how far the doors are open, 0..1
  doors(t) { return t < 0 || t > STOP ? 0 : soft(clamp((t - .7) / 1.1)) * (1 - soft(clamp((t - 6.3) / 1.1))); }
  // ---- the way ----
  graph() {
    if (this.g) return this.g; const g = this.g = new Map(), add = (a, b, w, s) => { (g.get(a) || g.set(a, []).get(a)).push([b, w, s]); }, key = (L, i) => L.id + ',' + i;
    for (const L of this.lines) for (const c of L.circles) for (const s of c) if (!s.last) add(key(L, s.i), key(L, s.next.i), 1, s); for (const s of this.st) for (const a of s.lines) for (const b of s.lines) if (a !== b) add(key(a.L, a.i), key(b.L, b.i), 3.2, null); return g;
  }
  // from station a to station b: legs [{ L, from, to (places on the line), d, n: stops, stop }], fewest minutes with changing counted as three stops
  way(a, b) {
    if (a === b) return []; const g = this.graph(), D = new Map(), V = new Map(), Q = []; for (const q of this.st[a].lines) { const k = q.L.id + ',' + q.i; D.set(k, 0); Q.push([0, k]); } const goal = new Set(this.st[b].lines.map(q => q.L.id + ',' + q.i)); let end = null;
    while (Q.length) { let m = 0; for (let i = 1; i < Q.length; i++) if (Q[i][0] < Q[m][0]) m = i; const [w, k] = Q[m]; Q[m] = Q[Q.length - 1]; Q.pop(); if (w > D.get(k)) continue; if (goal.has(k)) { end = k; break; } for (const [n, c, s] of g.get(k) || []) { const e = w + c; if (e < (D.get(n) ?? 1e9)) { D.set(n, e); V.set(n, [k, s]); Q.push([e, n]); } } }
    if (!end) return null; const hops = []; for (let k = end; V.has(k);) { const [p, s] = V.get(k); if (s) hops.unshift(s); k = p; } const legs = []; for (const s of hops) { const l = legs.at(-1); if (l && l.end === s) { l.to = s.next.i; l.end = s.next; l.n++; } else legs.push({ L: s.c.L, from: s.i, to: s.next.i, d: s.d, n: 1, stop: s, end: s.next }); } for (const l of legs) { l.a = l.L.st[l.from]; l.b = l.L.st[l.to]; } legs.secs = Math.round(D.get(end) * T); return legs;
  }
  // where a stop's trains go: names of the next big stations, for signs ('towards ...')
  towards(s) { const L = s.c.L, st = i => this.st[L.st[i]]; if (L.loop) { const o = []; let q = s; for (let i = 0; i < s.c.n && o.length < 2; i++) { q = q.next; if (q.s.lines.length > 1 && i > 0 || i === 6) { o.push(q.s); i += 3; } } return o; } if (L.turn && s.d) { return [st(L.turn)]; } return [st(s.d ? 0 : L.st.length - 1)]; }
  search(t) { const k = t.trim().toLowerCase().replace(/[\s.\-–'’]/g, ''); if (!k) return []; const o = []; for (const s of this.st) { const a = s.n[0].toLowerCase().replace(/[\s.\-–'’]/g, ''), b = (s.n[1] || '').toLowerCase().replace(/[\s.\-–'’]/g, ''), r = a.startsWith(k) || b.startsWith(k) ? 0 : a.includes(k) || b.includes(k) ? 1 : 9; if (r < 9) o.push([r - s.lines.length * .1, s]); } return o.sort((x, y) => x[0] - y[0]).map(q => q[1]); }
}
