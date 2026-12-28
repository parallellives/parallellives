// What you can do in the rooms of the houses of a real city (content/insides.js) and in the towers of Bagmane (content/places/bengaluru/towers.js).
// A room says so itself: q.spot(name, x, d, a, { say: 'Ring the bell', act: 'bell' }) names one of the things below; { do: (G, spot, room) => ... } brings its own.
// To add one: write a function (G, s, B) here, s being the spot (x, y, z, a: the way it faces).
import { scan } from './security.js';
const pick = l => l[Math.floor(Math.random() * l.length)], PI = Math.PI, turn = (o, a, k) => { o.yaw += Math.atan2(Math.sin(a - o.yaw), Math.cos(a - o.yaw)) * Math.min(1, k); };
const kr = B => B.place === 'seoul';
// stand here, facing that way, and do something for as long as secs, or until you move; each(t, dt) is called all the while
export function stay(G, s, clip, { secs = 1e9, each, end, snap = 1, back } = {}) {
  const P = G.player, b = P.body, x0 = P.x, z0 = P.z; let t = 0, off = false; P.stopGesture?.(); return new Promise(ok => { const free = G.hold((dt, o) => { if (off) return; t += dt; const q = snap ? Math.min(1, t / .35) : 0; if (snap) { P.x = x0 + (s.x - x0) * q; P.z = z0 + (s.z - z0) * q; } turn(P, s.a, dt * 9); if (t > .3 && P.moving !== 'x') { P.moving = 'x'; if (clip) b.play(clip, { fade: .3 }); } each?.(t, dt); if (t > secs || t > .8 && !G.modal && (Math.hypot(o.x, o.y) > .5 || o.jump || G.input.tap('KeyE'))) { off = true; P.moving = ''; if (back) { P.x = back[0]; P.z = back[1]; } const [x, z] = P.solids().push(P.x, P.z, .27, P.y + .12); P.x = x; P.z = z; free(); end?.(t); ok(t); } }); });
}
const cup = async (G, sfx, secs, say, item = 'cup') => { const P = G.player; P.gesture('work', { secs }); G.emit('sfx', sfx); await G.wait(secs); P.take(item); const f = G.activities.food; f.left = 5; f.snd = item === 'cup' ? 'sip' : 'crunch'; G.toast(say); };
const heal = (G, n) => G.combat?.heal?.(n);
export const ACT = {
  ramyeon: async G => { await cup(G, 'coffee', 2.4, pick(['Four minutes, one egg, no patience. Perfect.', 'Ramyeon with an egg and yesterday’s rice.', 'You eat it out of the lid. Everybody does.'])); heal(G, 25); },
  chai: async G => { await cup(G, 'coffee', 2.4, pick(['Ginger, cardamom, two boils. Good chai.', 'The milk nearly went over. Nearly.', 'Strong chai, a little too sweet. Just right.'])); heal(G, 15); },
  tea: async G => { await cup(G, 'coffee', 2.4, pick(['Barley tea. It tastes of a warm kitchen.', 'Green tea from Boseong, not too hot.', 'Omija: sweet, sour, bitter, salty, and all of it at once.', 'Jujube tea, thick as soup.'])); heal(G, 15); },
  brush: async G => { G.player.gesture('work', { secs: 3 }); await G.wait(2.8); G.toast(pick(['Four strokes, one of them good.', 'The ink runs. You call it mist.', 'You write your name. It nearly looks like it.'])); },
  clay: async G => { G.player.gesture('work', { secs: 3.4 }); await G.wait(3.2); G.toast(pick(['A bowl! Then a plate. Then something else.', 'The clay wants to be a moon jar. You are in its way.', 'It leans a little. So do the famous ones.'])); },
  coffee: (G, s, B) => cup(G, 'coffee', 2, kr(B) ? pick(['Mix coffee: one stick, half a cup. The office runs on it.', 'Americano. The ice is the important part.']) : pick(['Filter coffee, frothy, in a steel tumbler.', 'Strong, half a spoon of sugar.'])),
  drink: (G, s, B) => cup(G, 'tick', .8, kr(B) ? pick(['Barley tea, ice cold.', 'A small bottle of vitamin drink. You feel responsible.']) : pick(['Cold buttermilk with curry leaves.', 'Tender coconut water from the fridge.'])),
  meal: async (G, s, B) => { const P = G.player; P.gesture('interact'); G.emit('sfx', 'clang'); await G.wait(1.2); P.take('bread'); const f = G.activities.food; f.left = 5; f.snd = 'crunch'; heal(G, 40); G.toast(kr(B) ? pick(['Set meal B: pork, kimchi, seaweed soup. Set A was gone at 11:40.', 'Bibimbap day. You were lucky.']) : pick(['Rice, sambar, two vegetables, papad and a sweet.', 'Bisi bele bath today. The queue was worth it.', 'Two chapatis, dal, curd rice. Seconds are free.'])); },
  order: async (G, s, B) => { const L = kr(B) ? [['Iced americano', 3, 'cup'], ['Café latte', 4, 'cup'], ['Yuja tea', 4, 'cup'], ['Salt bread', 3, 'bread']] : [['Filter coffee', .5, 'cup'], ['Masala chai', .4, 'cup'], ['Cold coffee', 1.5, 'cup'], ['Banana bread', 1.2, 'bread']]; return buy(G, 'Order', L); },
  tv: async (G, s, B) => { G.emit('sfx', 'blip'); G.toast(kr(B) ? pick(['Episode 48. He is her brother after all.', 'A man eats noodles for an hour. You watch all of it.', 'Baseball: bottom of the ninth, bases loaded.']) : pick(['Super over. The whole street is shouting.', 'A serial: three zooms on every face, thunder outside.', 'A song from 1994. Somebody upstairs sings along.'])); await stay(G, s, 'idle2', { snap: 0 }); },
  lamp: async G => { G.player.gesture('interact'); G.emit('sfx', 'tick'); await G.wait(1); G.toast('The little lamp burns. It smells of jasmine and camphor.'); },
  rest: async G => { await G.cut(async () => { await G.wait(1.2); heal(G, 100); }, .8); G.toast(pick(['Ten minutes with closed eyes. Much better.', 'You nearly fell asleep. Nearly.'])); },
  arcade: (G, s) => G.activities.arcade.play(G, s),
  stretch: async (G, s) => { G.player.gesture('stretch'); await G.wait(3); heal(G, 10); G.toast(pick(['Breathe in. Hold. Something clicks. Breathe out.', 'You reach your toes. Almost.'])); },
  kick: async G => { const P = G.player, b = P.body; P.gesture(b.k.set.clips.kick3 ? 'kick3' : 'interact'); await G.wait(.45); G.emit('sfx', 'whack', P.x, P.y + 1, P.z); await G.wait(.8); G.toast(pick(['The bag swings back. It has the last word.', 'A clean kick. The bag thinks so too.'])); },
  scan: (G, s, B) => scan(G, s.gate, B),
  run: async (G, s) => { let n = 0; const t = await stay(G, s, 'jog', { each: (t, dt) => { n += dt * 2.6; G.activities.insides.pace = n; } }); const m = Math.round(t * 2.6); if (m > 8) { heal(G, Math.min(30, m / 10)); G.toast(`${m} metres, and you are still in the same place.`); } },
  pool: async G => { G.player.gesture('work', { secs: 1.2 }); await G.wait(.9); G.emit('sfx', 'tick'); await G.wait(.35); G.emit('sfx', 'thud'); G.toast(pick(['Off two cushions and in. Nobody was looking.', 'The white follows the black. That happens.', 'A soft touch, a long roll, in it goes.', 'Missed. The table is not level, you are sure of it.'])); },
  dance: async G => { const P = G.player; P.gesture(pick(['dance1', 'dance2', 'dance3']), { loop: true }); G.toast('Move to stop.'); },
  sing: async G => { const P = G.player; P.gesture('dance2', { loop: true }); G.emit('sfx', 'zing'); G.toast(pick(['The high note was optional. You took it.', '94 points. The machine likes you.', 'You know the chorus. The rest is humming.'])); },
  book: async G => { G.player.gesture('work', { secs: 1.6 }); await G.wait(1.4); G.toast(pick(['A page about rain in a city that smells of coffee.', 'Somebody has underlined every second sentence.', '“Return by 12 March.” It does not say which year.', 'A book about tides. You read on for longer than you meant to.'])); },
  bell: async G => { G.player.gesture('interact'); await G.wait(.4); G.emit('sfx', 'tram_bell'); await G.wait(.9); G.toast('The bell rings on for a long time.'); },
  pray: async (G, s, B) => { G.player.gesture(B.use?.hall === 'temple' && G.player.body.k.set.clips.greet ? 'greet' : 'breathe', { secs: 3 }); await G.wait(3); heal(G, 20); G.toast(pick(['It is quiet in here.', 'A moment for yourself.', 'You leave with less than you brought. That is good.'])); },
};
const floorOf = B => B?.floors?.[B.f];
// a small menu: [[what, dollars, what it is in the hand]]
export async function buy(G, title, list, say) { const c = await G.choose([...list.map((m, i) => ({ t: m[0], note: m[1] ? G.price(m[1]) : 'free', value: i })), { t: 'Nothing, thanks', value: -1 }], { title }); if (c === null || c < 0) return; const m = list[c]; if (m[1] && !G.pay(m[1], m[0].toLowerCase())) return; await G.wait(.6); const P = G.player; P.take(m[2] || 'cup'); const f = G.activities.food; f.left = 5; f.snd = m[2] === 'cup' || !m[2] ? 'sip' : 'crunch'; heal(G, m[2] === 'cup' ? 10 : 30); if (say) G.toast(say); G.emit('bought', title, m[0]); }
export default {
  id: 'insides',
  offer(P, add, G) {
    const B = P.room; if (!B?.use || P.mode || P.riding || B.inShaft) return; const S = B.floors[B.f]?.spots; if (!S) return; for (const n in S) { const s = S[n]; if (!s || !s.act && !s.do || s.act === 'scan' && P.bagOff /* it is on the belt */ || Math.abs(s.x - P.x) > 2.4 || Math.abs(s.z - P.z) > 2.4) continue; add({ label: s.price ? `${s.say}` : s.say || 'Look', at: [s.x, s.z], r: s.r || 1.15, prio: s.prio ?? .2, run: () => (s.do || ACT[s.act])(G, s, B) }); }
  },
};
