// Flying together. Whoever buys tickets can buy them for the players in the hall too; those are asked, and who comes along sits in the same plane. The plane itself is
// not sent: everybody has one of their own (src/play/flight.js) and all of them leave at the same moment of the server's clock.
// Whoever bought the tickets runs the flight: take-off (E) and sleeping (X) are theirs, for all they have paid for. The guests sit and watch; they can only get up while the plane stands.
// Drops the host out of the game in the air, the guests sleep through both halves by themselves and land; on the ground, or left behind, they get the keys. Who bought their own ticket is their own host.
// Each player's state carries fl: [seat or -1, where to, 0 waiting 1 flying 2 landed, seconds since the start, who paid (0: themselves)], see meState and person in net.js.
import { PLACES } from '../../content/places/index.js';
const WAIT = 60, BACK = 6; // seconds to say yes; and for a host whose connection broke to be back
export class Trip {
  constructor(net) { this.net = net; this.G = net.G; this.inv = null; this.asked = new Map(); this.with = []; /* the guests who left with you */ this.lost = null; /* the host whose connection broke: { name, t } */ this.F = this.G.flight; this.F.party = this; this.G.actions.offer((P, add) => this.offer(P, add)); this.G.on('aboard', () => this.aboard()); }
  get all() { return [...this.net.players.values()].filter(q => q.ob && q.x !== undefined); }
  // who is in the hall with you and has no ticket yet
  here() { const H = this.F.field?.hall; return H ? this.all.filter(q => H.in(q.ob.x, q.ob.z, q.ob.y) && !q.fl) : []; }
  taken(i) { const to = this.F.trip?.to || this.F.ticket?.to; return this.all.some(q => q.fl?.[0] === i && q.fl[1] === to && q.fl[2] === 0); }
  // who has a ticket for the same flight and is not in their seat
  waiting() { const to = this.F.trip?.to; return this.all.filter(q => q.fl && q.fl[1] === to && q.fl[0] < 0).map(q => q.name); }
  // what this player tells the others about it
  told() { const F = this.F, T = F.trip, k = T || F.ticket; return k ? [T ? T.seat.i : -1, k.to, !T || T.ph === 'wait' ? 0 : T.ph === 'fly' ? 1 : 2, T?.ph === 'fly' ? Math.round(T.t) : 0, F.ticket?.host || 0] : null; }
  // the name of the player who runs this flight for you; null: you do, or nobody does any more
  get led() { const T = this.F.trip, h = this.F.ticket?.host, q = h && this.net.players.get(h), f = q?.fl; if (!T) return null; if (T.auto || this.lost) return this.lost?.name || T.auto; if (!q) return null; return T.ph === 'fly' ? T.host === h ? q.name : null : f && q.ob && q.x !== undefined && f[1] === T.to && f[2] === 0 ? q.name : null; }
  // those you have paid for, who sit in the plane with you
  get guests() { const T = this.F.trip; return !T ? [] : T.ph === 'fly' ? this.with.filter(id => this.net.players.has(id)) : this.all.filter(q => q.fl && q.fl[4] === this.net.pid && q.fl[0] >= 0 && q.fl[1] === T.to && q.fl[2] === 0).map(q => q.pid); }
  aboard() { const n = this.led; if (n) this.G.ui.hint(`${n} has the tickets and says when you take off and when you all sleep. Sit back and enjoy the view.`, 7); }
  // you sleep: all your guests do. first: in the first half, up to the landing; else until you are there
  slept(first) { for (const id of this.guests) this.send(id, { k: 'nap', to: this.F.trip.to, first: first ? 1 : 0 }); }
  heard(q, l) { q.fl = Array.isArray(l) && l.length > 3 && Number.isInteger(l[0]) && l[0] < 144 && Object.hasOwn(PLACES, l[1]) ? l : null; if (q.fl && !Number.isInteger(l[4])) l[4] = 0; return q.fl; }
  // is somebody who sits in a plane to be seen from here, and where? null: just where they say, false: not at all
  seen(q) { const T = this.F.trip, f = q.fl; if (!f || f[0] < 0) return null; if (f[2] !== 1) return T?.away ? false : null; return T?.ph === 'fly' && T.to === f[1] && Math.abs(T.t - f[3]) < 5 ? f[0] : false; }
  invite(to, mates, cost) { for (const q of mates) { this.asked.set(q.pid, { cost, to }); this.send(q.pid, { k: 'inv', to }); } }
  send(pid, d) { this.net.link.send({ t: 'e', e: 'trip', to: pid, d }); }
  answer(yes) { const I = this.inv; if (!I) return; this.inv = null; this.send(I.pid, { k: yes ? 'yes' : 'no', to: I.to }); if (yes) { this.F.give({ to: I.to, from: this.G.travel.id, gift: 1, host: I.pid }); this.G.emit('sfx', 'ui'); } }
  offer(P, add) { const I = this.inv; if (!I || P.riding || P.mode) return; const n = this.net.players.get(I.pid)?.name; add({ label: `Fly to ${PLACES[I.to].name} with ${n}`, d: 0, prio: 3, run: () => this.answer(true) }); add({ key: 'X', label: 'No, thanks', d: 0, prio: 3, run: () => this.answer(false) }); }
  start() { const T = this.F.trip; if (T?.ph !== 'wait' || this.led) return; const me = this.net.pid, sat = this.all.filter(q => q.fl && q.fl[0] >= 0 && q.fl[1] === T.to && q.fl[2] === 0), l = sat.filter(q => { const h = q.fl[4]; return !h || h === me || !this.net.players.has(h) || sat.some(o => o.pid === h); /* nobody goes without the one who has their ticket */ }).map(q => q.pid); this.with = this.guests; this.net.tell('trip', { k: 'go', to: T.to, from: T.from, T: this.net.now, l }); this.F.start(); }
  event(from, d) {
    const G = this.G, F = this.F, who = this.net.players.get(from); if (who && d.k === 'cab' && d.to === G.travel.id && Number.isFinite(d.x + d.z) && Math.abs(d.x) < 1e5 && Math.abs(d.z) < 1e5) return G.hop?.asked(who.name, { x: d.x, z: d.z, a: Number.isFinite(d.a) ? d.a : 0, label: String(d.label || '').slice(0, 40) }); const to = Object.hasOwn(PLACES, d.to) ? d.to : null; if (!who || !to) return; switch (d.k) {
      case 'inv': if (F.trip || F.ticket?.to === to || to === G.travel.id) { this.send(from, { k: F.ticket?.to === to ? 'yes' : 'no', to }); break; } if (this.inv) this.send(this.inv.pid, { k: 'no', to: this.inv.to }); this.inv = { pid: from, to, t: WAIT }; G.toast(`${who.name} bought you a ticket to ${PLACES[to].name}`, 'pin'); G.emit('ding'); break;
      case 'yes': if (this.asked.delete(from)) G.toast(`${who.name} is coming along`); break;
      case 'no': { const a = this.asked.get(from); if (!a) break; this.asked.delete(from); G.money += a.cost; G.toast(`${who.name} stays here. You get ${G.price(a.cost)} back`, 'coin'); break; }
      case 'go': { const late = Math.min(20, Math.max(0, (this.net.now - (+d.T || 0)) / 1000)); if (Array.isArray(d.l) && d.l.includes(this.net.pid) && F.trip?.ph === 'wait' && F.trip.to === to) { this.with = this.guests; F.start(late); } else { const t = F.ticket; if (t?.host === from && t.to === to) { t.host = 0; G.toast(`${who.name} has left without you. Your ticket is good for the next plane`, 'pin'); } if (d.from === G.travel.id) F.watch(late); } break; }
      case 'nap': { const T = F.trip; if (T?.ph !== 'fly' || T.host !== from || T.to !== to) break; G.toast(`${who.name} lets you all sleep`, 'pin'); (async () => { if (T.skip) await G.until(() => !T.skip || F.trip !== T); if (F.trip === T && T.ph === 'fly') F.nap(d.first === 1); })(); break; }
    } }
  gone(pid) { this.asked.delete(pid); if (this.F.ticket?.host === pid) this.lost = { name: this.net.players.get(pid)?.name || 'Your friend', t: BACK }; if (this.inv?.pid === pid) this.inv = null; }
  // the host is back, under whatever number, and in the same plane; or not: then it goes on without them
  missing(dt) {
    const L = this.lost, F = this.F, T = F.trip, K = F.ticket; if (!K?.host) { this.lost = null; return; } const q = this.all.find(q => q.name === L.name && q.fl?.[1] === K.to && q.fl[2] === (T?.ph === 'fly' ? 1 : 0)); if (q) { K.host = q.pid; if (T) T.host = q.pid; this.lost = null; return; }
    if ((L.t -= dt) > 0) return; this.lost = null; K.host = 0; if (T?.ph === 'fly') { T.auto = L.name; this.G.toast(`${L.name} is gone. You sleep until the plane has landed`, 'pin'); } else this.G.toast(`${L.name} is gone. Your ticket is still good`, 'pin');
  }
  update(dt) {
    const I = this.inv, F = this.F, T = F.trip; if (I && (I.t -= dt) < 0) this.answer(false); if (this.lost) this.missing(dt);
    if (T?.auto && T.ph === 'fly' && !T.skip && T.t > 6 && T.t < F.T.end - 5) F.nap(T.t < F.T.cloud + 4); /* once up to the landing, once more until it is there */
  }
}
