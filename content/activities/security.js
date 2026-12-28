// Security at the door of an office: the gate that looks for metal and the machine that looks into bags (checkpoint in content/labs.js), and the gates that open
// for an ID card (content/gates.js). Everybody has their ID in a pocket (pockets.js); the bag is the one that came with the character (src/life/bags.js). One check is good for one visit.
import { BAGS } from '../../src/life/bags.js';
import { damp } from '../../src/engine/util.js';
import { itemOf } from '../stock.js';
const soft = k => (k = Math.max(0, Math.min(1, k)), k * k * (3 - 2 * k)), wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), pick = l => l[Math.floor(Math.random() * l.length)], floorOf = B => B?.floors?.[B.f], RED = [.8, .12, .1], GREEN = [.15, .8, .3];
const GUARD = {
  first: ['Bag on the belt first, please.', 'Good day. Bag on the belt, please.', 'One moment. Your bag goes through the machine.'], fine: ['All good. Go ahead.', 'Thank you. Have a nice day.', 'Fine. You can take your bag.'], none: ['No bag? Go ahead.', 'No bag, no belt. Go ahead.'], card: ['Your ID at the gates, please.', 'Good day. Have your ID ready, please.'],
  arms: ['That thing goes away, please. This is an office.', 'Please put that away. Now.', 'Is that real? Put it away, please.'], fly: ['That does not fly with us. Put it away, please.', 'Please put that away. Now.'], strange: ['I have seen stranger things today.', 'I did not see that. Go ahead.', 'For the sports club? Fine.'], left: ['Your bag! Don’t forget your bag.', 'Hello? Your bag!'], id: ['Thank you. Go ahead.', 'That’s you. Welcome.', 'Thank you, have a good day.'], noid: ['ID on the reader first, please.', 'Nobody goes in without an ID. Yours is in your pocket.'],
};
const tell = (G, q, n, l) => { if (!q) return; const p = G.people.list.find(p => p.home === q.guards[n]) || G.people.list.find(p => q.guards.includes(p.home)); if (p) G.speak(p, pick(l), 3); };
let belt = null; // your bag is on it: { q: the machine, B, f, t, kind, seen }
const back = (G, how) => { const P = G.player; if (!belt) return; belt = null; P.bagOff = 0; if (how) P.gesture('interact', { part: 'arm', secs: 1 }); };
// your bag goes through the machine, and somebody looks at what is in it
export async function scan(G, q, B) {
  const P = G.player, kind = P.bag; if (belt || scan.on) return; if (!kind) { G.toast('You don’t have a bag. Nothing to scan.'); tell(G, q, 0, q.id && !B.idOk?.[q.id] ? GUARD.card : GUARD.none); return; }
  scan.on = 1; P.gesture('interact', { part: 'arm', secs: 1.2 }); await G.wait(.5); scan.on = 0; if (P.room !== B || P.bag !== kind) return; G.emit('sfx', 'thud'); P.bagOff = 1; belt = { q, B, f: B.f, t: 0, kind };
}
function onBelt(G, dt) {
  const P = G.player, b = belt; if (!b) return; if (P.room !== b.B || b.B.f !== b.f || P.bag !== b.kind) { back(G); return; } b.t += dt; const [a, z] = b.q.belt, k = Math.min(1, b.t / 4.4), n = b.q.n, x = a[0] + (z[0] - a[0]) * k, y = a[1] + (z[1] - a[1]) * k; G.held.place(b.kind, x, b.q.y - .005, y, Math.atan2(-n[1], n[0]));
  if (b.t > 4.6 && !b.seen) {
    b.seen = 1; b.B.scanned = 1; G.emit('sfx', 'zing'); const own = (G.pockets?.list || []).map(q => itemOf(q.id)?.n.toLowerCase()).filter(Boolean).slice(0, 2), what = [...BAGS[b.kind].what].sort(() => Math.random() - .5).slice(0, 3 - Math.min(own.length, 1)).concat(own), arm = G.combat && G.combat.cur !== 'fists' ? G.combat.W.name.toLowerCase() : '';
    G.toast(`On the screen: ${arm ? what.join(', ') + ` and something that looks a lot like ${/^[aeiou]/.test(arm) ? 'an' : 'a'} ${arm}` : what.slice(0, -1).join(', ') + ' and ' + what.at(-1)}.`); tell(G, b.q, 1, arm ? GUARD.strange : GUARD.fine);
  }
  if (b.seen && Math.hypot(P.x - z[0], P.z - z[1]) > 7) { tell(G, b.q, 0, GUARD.left); G.toast('You take your bag from the belt.'); back(G); }
}
// walking through the gate that looks for metal
const machines = B => floorOf(B)?.R?.gates || (!B?.use && B?.gates) || []; // in an office, or in the hall of an airport
function metal(G, B) {
  const P = G.player; for (const q of machines(B)) {
    const x = P.x - q.a[0], z = P.z - q.a[1], v = x * q.n[0] + z * q.n[1], u = Math.abs(x * q.n[1] - z * q.n[0]), on = u < .6 && Math.abs(v) < 1.2 && Math.abs(P.y - (q.y - .67)) < 1; if (!on) { q.v = undefined; continue; }
    if (q.v !== undefined && q.v < 0 && v >= 0) { const arm = G.combat && G.combat.cur !== 'fists'; for (let i = 0; i < (arm ? 4 : 1); i++) setTimeout(() => G.emit('sfx', arm ? 'blip' : 'tick'), i * 170); const bag = P.bag && !B.scanned && !belt; if (arm) tell(G, q, 0, B.use ? GUARD.arms : GUARD.fly); else if ((q.told || 0) < 2 && (bag || q.id && !B.idOk?.[q.id])) { q.told = (q.told || 0) + 1; tell(G, q, 0, bag ? GUARD.first : GUARD.card); } } q.v = v;
  }
}
const where = (g, P) => { const x = P.x - g.c[0], z = P.z - g.c[1]; return [x * g.e[0] + z * g.e[1], x * g.n[0] + z * g.n[1]]; }; // [beside its middle, how far inside]
// the gates themselves: shut from outside until your ID was read. From inside they open for everybody, so nobody is ever locked in
function gates(G, B, dt) {
  const P = G.player, F = floorOf(B), l = F?.R?.ids; if (!l) return; if (!F.R.idsOn) { F.R.idsOn = 1; (F.moving ??= []).push(...l.flatMap(g => [...g.leaves, g.lamp])); }
  for (const g of l) {
    const [u, v] = where(g, P), S = g.solid; S.off = !!B.idOk?.[g.who] || v > -.1 || !!S.off && v > -.55; let want = S.off && Math.abs(u) < .8 && Math.abs(v) < 1.7; if (!want) for (const p of G.people.list) if (p.player && p.room === B && Math.abs(p.y - g.y) < 1) { const [a, b] = where(g, p); if (Math.abs(a) < .6 && Math.abs(b) < 1.1) want = true; }
    if (want && !g.want) G.emit('sfx', 'whoosh', g.c[0], g.y + 1, g.c[1], { vol: .5 }); g.want = want; g.o = damp(g.o, want ? 1 : 0, 9, dt); const w = Math.max(.02, (1 - g.o) * .47), [a, b] = g.leaves, [p, q] = g.ends; a.w = b.w = w; a.x = p[0]; a.z = p[1]; b.x = q[0] - g.e[0] * w; b.z = q[1] - g.e[1] * w; if (g.red > 0) g.red -= dt; g.lamp.col = B.idOk?.[g.who] && !(g.red > 0) ? GREEN : RED;
    if (!S.off && Math.abs(u) < .5 && v > -.75 && v < 0 && P.v > .2 && !(B.idT > G.time)) { B.idT = G.time + 5; G.emit('sfx', 'blip'); G.toast('The gate stays shut. Scan your ID first.'); tell(G, F.R.gates?.[0], 0, GUARD.noid); }
  }
}
// up to the reader; the card comes out of your pocket, onto it, and goes back. Hitting out, a fall or going away puts an end to it
function badge(G, g, B) {
  if (badge.on) return; const P = G.player, C = G.combat, first = floorOf(B)?.R?.gates?.[0];
  if (P.bag && !B.scanned || belt) { g.red = 1; G.emit('sfx', 'blip'); G.toast(belt ? 'Take your bag from the belt first.' : first ? 'Your bag goes through the scanner first.' : 'Your bag has not been scanned yet. That is done in the lobby' + (/angkor/i.test(B.name) ? ', and at the reception on floor 2.' : '.')); tell(G, first, 0, GUARD.first); return; }
  if (C?.W?.model) C.take('fists'); const b = P.body, item = P.hold, tint = P.holdTint, hand = G.pockets?.hand; if (item) P.take(null); P.take('idcard');
  const to = Math.atan2(g.n[0], g.n[1]), rx = g.read[0] - g.c[0], rz = g.read[1] - g.c[1], side = rx * g.e[0] + rz * g.e[1], spot = [g.c[0] - g.n[0] * .8 + g.e[0] * side * .2, g.c[1] - g.n[1] * .8 + g.e[1] * side * .2]; let t = 0, near = false, done = false; b.play('walk', { fade: .2, rate: 1 });
  const m = P.mode = badge.on = { id: 'badge', end() { if (badge.on !== m) return; badge.on = null; b.ik = null; if (P.mode === m) { P.mode = null; P.v = 0; P.moving = ''; b.play('idle1', { fade: .25 }); } if (P.hold === 'idcard') { P.take(null); if (item && item !== 'idcard') { P.take(item, tint); if (G.pockets) G.pockets.hand = hand; } } }, update(dt) {
    P.v = near ? 0 : 1.2; P.yaw += wrap(to - P.yaw) * Math.min(1, dt * 9); if (!near) { const x = spot[0] - P.x, z = spot[1] - P.z, l = Math.hypot(x, z), s = Math.min(l, dt * 1.35); if (l > .02 && (t += dt) < 2) { P.x += x / l * s; P.z += z / l * s; return; } near = true; t = 0; b.play('idle1', { fade: .25 }); P.gesture('interact', { part: 'arm', secs: 1.2 }); }
    t += dt; const w = t < .85 ? soft(t / .4) : 1 - soft((t - .85) / .4); b.ik = w > 0 ? { R: [g.read[0] - g.n[0] * .13, g.y + 1.13, g.read[1] - g.n[1] * .13, w] } : null;
    if (!done && t > .5) { done = true; (B.idOk ||= {})[g.who] = 1; /* whose gates it opens, for this visit */ G.emit('sfx', 'zing', g.read[0], g.y + 1, g.read[1]); G.toast(`ID accepted${G.net?.me?.name ? ': ' + G.net.me.name : ''}. Welcome to ${g.who}.`); tell(G, first, 0, GUARD.id); } if (t > 1.3) m.end();
  } };
}
export default {
  id: 'security',
  init(G) { const fresh = B => { if (B) B.scanned = B.idOk = B.idT = 0; }; G.on('enter', fresh); G.on('exit', fresh); G.on('room', fresh); },
  update(dt, o, G) { onBelt(G, dt); const B = G.player?.room; if (badge.on && G.player.mode !== badge.on) badge.on.end(); if (!B?.use && !B?.gates) return; metal(G, B); if (!B.use) return; gates(G, B, dt); },
  offer(P, add, G) {
    const B = P.room; if (!B?.use && !B?.gates || P.mode || P.riding || B.inShaft) return; if (belt?.seen) { const z = belt.q.belt[1]; add({ label: 'Take your bag', at: z, r: 1.9, prio: .8, run: () => { G.emit('sfx', 'whoosh'); back(G, true); } }); }
    if (!B.use) { if (!belt) for (const q of B.gates) add({ label: 'Put your bag on the belt', at: q.belt[0], r: 1.5, prio: .5, run: () => scan(G, q, B) }); return; }
    if (!badge.on) for (const g of floorOf(B)?.R?.ids || []) { if (B.idOk?.[g.who]) continue; const [u, v] = where(g, P); if (v < 0 && v > -1.9 && Math.abs(u) < .75) add({ label: 'Scan your ID', at: g.read, r: 2, prio: .7, run: () => badge(G, g, B) }); }
  },
};
