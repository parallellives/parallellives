// The noraebang: small rooms with a screen, where you pick a song and sing it. The band is played here note by note (song.js says what), the screen shows the words, and whoever holds Space while they light up
// gets the points. Songs run on the clock of the game (G.time, the same for all players), so everybody in the room hears and sees the same line; a player only tells the others [room, booth, song, start, points].
// The booths are built in content/nightlife.js (R.booths), the songs are the place's (data.songs), what you can do is hooked in by content/activities/noraebang.js.
import { Atlas, text } from '../metro/art.js';
import { Signs } from '../metro/build.js';
import { signMat } from '../metro/mats.js';
import { clamp, angDiff } from '../engine/util.js';
import { read, INTRO } from './song.js';
const PI = Math.PI, PX = 320, CARD = 6, TURN = 74, PRICE = 1000, FONT = '"Do Hyeon", "Nanum Gothic Sign", Figtree, sans-serif', hz = m => 440 * 2 ** ((m - 69) / 12), HUES = [[212, 262], [350, 18], [28, 4], [200, 232], [292, 330]];
// ---- the band -------------------------------------------------------------------------------------------
class Band {
  constructor(A, S) { this.A = A; this.S = S; const c = this.c = A?.ctx; if (!c) return; const f = this.f = c.createBiquadFilter(), g = this.g = c.createGain(); f.type = 'lowpass'; f.frequency.value = 400; g.gain.value = 0; g.connect(f); f.connect(A.room || A.sfx); this.i = 0; this.base = null; }
  // pos: seconds since the song began; near: you are in this booth, not in the one next to it
  update(pos, near) {
    const c = this.c; if (!c || c.state !== 'running') return; if (this.near !== near) { this.near = near; this.g.gain.setTargetAtTime(near ? .85 : .2, c.currentTime, .12); this.f.frequency.setTargetAtTime(near ? 16000 : 420, c.currentTime, .12); }
    const E = this.S.events, k = this.S.spb, base = c.currentTime - pos; if (this.base === null || Math.abs(base - this.base) > .09) { const back = this.base !== null && pos > (this.at ?? 0) - 1 && pos <= this.at; let i = E.findIndex(e => e.b * k >= pos - .02); if (i < 0) i = E.length; this.i = back ? Math.max(i, this.i) : i; this.base = base; } this.at = pos;
    while (this.i < E.length && E[this.i].b * k < pos + .35) { const e = E[this.i++]; this.play(e, Math.max(c.currentTime + .005, this.base + e.b * k), e.len * k); }
  }
  osc(type, f, t, len, vol, { at = .008, off = .05, cut, bend, det = 0, dec } = {}) { const c = this.c, o = c.createOscillator(), g = c.createGain(); o.type = type; o.frequency.setValueAtTime(f, t); if (bend) o.frequency.exponentialRampToValueAtTime(bend, t + .11); o.detune.value = det; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + at); if (dec) g.gain.exponentialRampToValueAtTime(vol * .02 + 1e-4, t + dec); else { g.gain.setValueAtTime(vol, t + Math.max(at, len - off)); g.gain.linearRampToValueAtTime(0, t + len + off); } let q = o; if (cut) { const l = c.createBiquadFilter(); l.type = 'lowpass'; l.frequency.value = cut; o.connect(l); q = l; } q.connect(g); g.connect(this.g); o.start(t); o.stop(t + (dec || len + off) + .03); return o; }
  hiss(t, len, vol, type, f) { const c = this.c, b = this.A.noise; if (!(b instanceof AudioBuffer)) return; const s = c.createBufferSource(), l = c.createBiquadFilter(), g = c.createGain(); s.buffer = b; l.type = type; l.frequency.value = f; g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(1e-4, t + len); s.connect(l); l.connect(g); g.connect(this.g); s.start(t, Math.random() * (b.duration - 1)); s.stop(t + len + .02); }
  play({ k, midi, v }, t, len) {
    const f = hz(midi); if (k === 'lead') { const o = this.osc('square', f, t, len * .94, .055 * v, { cut: 1900, at: .015 }), c = this.c, w = c.createOscillator(), d = c.createGain(); this.osc('triangle', f, t, len * .94, .11 * v, { at: .015 }); w.frequency.value = 5.6; d.gain.setValueAtTime(0, t); d.gain.linearRampToValueAtTime(len > .5 ? 14 : 0, t + len); w.connect(d); d.connect(o.detune); w.start(t); w.stop(t + len + .1); }
    else if (k === 'bass') this.osc('triangle', f, t, len, .3 * v, { cut: 900 }); else if (k === 'key') { this.osc('sine', f, t, len, .15 * v, { dec: len + .7 }); this.osc('sine', f * 2, t, len, .04 * v, { dec: len * .6 + .2 }); } else if (k === 'pad') for (const d of [-7, 7]) this.osc('sawtooth', f, t, len, .02 * v, { cut: 950, at: .12, off: .2, det: d });
    else if (k === 'stab') this.osc('sawtooth', f, t, len, .04 * v, { cut: 1700, dec: .22 }); else if (k === 'saw') for (const d of [-9, 8]) this.osc('sawtooth', f, t, len, .04 * v, { cut: 1500, det: d }); else if (k === 'kick') this.osc('sine', 130, t, .1, .5 * v, { bend: 46, dec: .2, at: .003 }); else if (k === 'snare') { this.hiss(t, .15, .17 * v, 'bandpass', 1900); this.osc('triangle', 190, t, .05, .1 * v, { dec: .09, bend: 120 }); } else if (k === 'hat') this.hiss(t, .045, .05 * v, 'highpass', 7200);
  }
  stop() { if (!this.c) return; const g = this.g, f = this.f; g.gain.setTargetAtTime(0, this.c.currentTime, .07); setTimeout(() => { try { g.disconnect(); f.disconnect(); } catch { } }, 600); }
}
// ---- the screen -----------------------------------------------------------------------------------------
const night = (c, W, H, [a, b], t) => { const g = c.createLinearGradient(0, 0, W * .3, H); g.addColorStop(0, `hsl(${a} 62% 15%)`); g.addColorStop(1, `hsl(${b} 68% 31%)`); c.fillStyle = g; c.fillRect(0, 0, W, H); for (let i = 0; i < 9; i++) { const s = 18 + i * 37 % 44, x = (i * 97 + t * (5 + i % 4 * 3)) % (W + 120) - 60, y = H * (.18 + (i * 53 % 70) / 100) + Math.sin(t * .4 + i) * 9; c.fillStyle = `hsl(${i % 2 ? a : b} 85% 70% / .13)`; c.beginPath(); c.arc(x, y, s, 0, 7); c.fill(); } };
// one line of the words, syllable by syllable: what has been sung is coloured in
function words(c, l, x, y, s, max, a, beat, hits) {
  c.font = `400 ${s}px ${FONT}`; let w = l.syl.map(q => c.measureText(q.t).width), sum = w.reduce((p, q) => p + q, 0); if (sum > max) { s *= max / sum; c.font = `400 ${s}px ${FONT}`; w = l.syl.map(q => c.measureText(q.t).width); sum = w.reduce((p, q) => p + q, 0); } c.textAlign = 'left'; c.textBaseline = 'middle'; c.lineJoin = 'round'; x -= sum * a;
  l.syl.forEach((q, i) => { const k = clamp((beat - q.b) / q.len), h = hits?.[i]; c.lineWidth = s * .17; c.strokeStyle = '#0d0f1c'; c.strokeText(q.t, x, y); c.fillStyle = '#ffffff'; c.fillText(q.t, x, y); if (k > 0) { c.save(); c.beginPath(); c.rect(x - 2, y - s, w[i] * k + 2, s * 2); c.clip(); c.lineWidth = s * .17; c.strokeStyle = '#ffffff'; c.strokeText(q.t, x, y); c.fillStyle = h === undefined || h > .45 ? '#1f6fff' : '#8c93a6'; c.fillText(q.t, x, y); c.restore(); } x += w[i]; });
}
const SCREEN = {
  // nobody sings: what there is
  idle(c, W, H, { songs, t, price }) { night(c, W, H, [262, 310], t); text(c, '노래를 골라 주세요', W / 2, 40, 38, W * .9, '#ffe27a', .5, 400, FONT); text(c, `CHOOSE A SONG · ${price}`, W / 2, 74, 15, W * .8, '#ffffff', .5); songs.forEach((s, i) => { const y = 108 + i * 33, on = Math.floor(t / 1.2) % songs.length === i; if (on) { c.fillStyle = 'rgb(255 255 255 / .16)'; c.fillRect(24, y - 15, W - 48, 30); } text(c, String(1001 + i), 36, y, 17, 60, '#7ae0ff'); text(c, s.title[0], 98, y, 23, 170, '#ffffff', 0, 400, FONT); text(c, s.title[1], W - 36, y, 16, 190, '#dfe3ff', 1); }); },
  sing(c, W, H, { S, k, pos, hits, who, level }) {
    const beat = pos / S.spb, s = S.s; night(c, W, H, HUES[k % HUES.length], pos); if (beat < INTRO - 2.2) { text(c, s.title[0], W / 2, H * .38, 62, W * .9, '#ffffff', .5, 400, FONT); text(c, s.title[1], W / 2, H * .58, 24, W * .8, '#ffe27a', .5); text(c, s.by, W / 2, H * .69, 17, W * .8, '#dfe3ff', .5); }
    else if (beat < S.end + .5) { const i = clamp(Math.floor((beat - INTRO) / 8), 0, S.lines.length - 1), into = beat - INTRO - i * 8, top = i % 2 ? (into > 2.5 && S.lines[i + 1] ? i + 1 : i - 1) : i, low = i % 2 ? i : i + 1, L = S.lines; for (const [j, x, a, y] of [[top, 26, 0, H * .39], [low, W - 26, 1, H * .7]]) { if (!L[j]) continue; words(c, L[j], x, y, 47, W - 60, a, beat, hits?.[j]); if (L[j].en) text(c, L[j].en, x, y + 36, 17, W - 60, '#ffffff', a); } }
    for (let i = 0; i < 4; i++) if (beat > INTRO - 4 && beat < INTRO - i) { c.fillStyle = ['#ff5a5a', '#ffb03a', '#ffe27a', '#7af0a0'][i]; c.beginPath(); c.arc(38 + (3 - i) * 26, H * .19, 9, 0, 7); c.fill(); }
    if (who) text(c, who, 24, 24, 17, W * .6, '#ffffff'); if (level !== undefined) { c.fillStyle = 'rgb(0 0 0 / .45)'; c.fillRect(W - 134, 17, 110, 13); c.fillStyle = level > .75 ? '#7af0a0' : level > .45 ? '#ffe27a' : '#ff8a7a'; c.fillRect(W - 132, 19, 106 * level, 9); }
  },
  // the points at the end count up first
  card(c, W, H, { S, k, t, points, verdict }) { night(c, W, H, HUES[k % HUES.length], t); if (points === undefined) { text(c, S.s.title[0], W / 2, H * .45, 50, W * .9, '#ffffff', .5, 400, FONT); return; } const q = t < 1.6 ? Math.floor(Math.abs(Math.sin(t * 17)) * 99) : points; text(c, String(q), W / 2 - 18, H * .4, 124, W * .8, '#ffe27a', .5, 400, FONT); text(c, '점', W / 2 + (q > 99 ? 112 : 84), H * .5, 40, 80, '#ffffff', .5, 400, FONT); if (t > 1.6) { text(c, verdict[0], W / 2, H * .73, 32, W * .92, '#ffffff', .5, 400, FONT); text(c, verdict[1], W / 2, H * .86, 16, W * .9, '#dfe3ff', .5); } },
};
// ---- rooms, songs, singers --------------------------------------------------------------------------------
export class Noraebang {
  constructor(G) { this.G = G; this.rooms = new Map(); this.me = null; this.free = 0; this.t = 0; G.on('store', (B, F, put) => { if (F.R?.booths) this.open(B, F, put); }); G.on('place', () => this.clear()); }
  get songs() { return this.G.travel?.at?.songs?.songs || null; } get price() { return PRICE / (this.G.travel?.at?.money?.rate || 1); }
  clear() { if (this.me) this.stop(); for (const R of this.rooms.values()) this.shut(R); this.rooms.clear(); }
  open(B, F, put) {
    if (!this.songs || this.rooms.has(B)) return; const G = this.G, R = { B, F, booths: F.R.booths.map(b => { const A = new Atlas(G.gfx, 520, 296, false), uv = A.put('s', b.w, b.h, () => { }, PX), m = signMat(A.tex), g = new Signs().put(b.at, [b.n[1], -b.n[0]], b.w, b.h, uv, .4); return { ...b, A, mesh: G.interiors.add(g.geo(), m, { env: 1 }), mat: m, folk: [], band: null, next: 0 }; }) }; this.rooms.set(B, R);
    const N = G.night, seen = new Set(), ok = P => P.age > 17 && P.job !== 'driver', s = Math.floor(Math.abs(B.seed || 0)); for (const b of R.booths) if (b.npc) { put(async () => { const p = await G.people.make(N.who(s + b.i, ok, seen), { x: b.spot.x, z: b.spot.z, y: B.y, yaw: b.spot.a, state: 'fixed', fixed: 1, keep: 1, clip: 'idle1', clips: ['idle1', 'breathe', 'idle2'], hold: 'mic', room: B }); if (p) { p.b.overlay('cup', 'arm'); b.singer = p; } return p; }); for (const [i, q] of b.seats.slice(0, G.gfx.tier > 1 ? 2 : 1).entries()) put(() => G.people.sitDown(q, true, N.who(s + b.i + 40 + i * 13, ok, seen), { fixed: 1, keep: 1, room: B, y: q.y })); }
  }
  shut(R) { for (const b of R.booths) { b.band?.stop(); this.G.interiors.drop(b.mesh); b.mat.dispose(); b.A.free(); } }
  // which booth a point is in
  booth(R, x, z) { const [u, v] = R.B.uv(x, z); return R.booths.find(b => u > b.box[0] && u < b.box[2] && v > b.box[1] && v < b.box[3]); }
  // what is being sung there: { k, S, t0, who, points }
  song(R, b) {
    const G = this.G, L = this.songs, mine = this.me?.b === b ? this.me : null, l = G.people.list.filter(p => p.player && p.nb && p.nb[0] === R.B.key && p.nb[1] === b.i && L[p.nb[2]] && (!mine || p.nb[2] === mine.k && Math.abs(p.nb[3] / 100 - mine.t0) < 1)), name = p => G.net?.players.get(p.player)?.name || 'Somebody'; if (mine) return { k: mine.k, S: mine.S, t0: mine.t0, mine, l, who: l.length ? ['You', ...l.map(name)].join(' · ') : '', points: mine.points };
    if (l.length) { const [, , k, t] = l[0].nb; return { k, S: read(L[k]), t0: t / 100, l, who: l.map(name).join(' · '), points: l[0].nb[4] > 0 ? l[0].nb[4] : undefined }; } if (!b.npc) return null;
    const n = Math.floor(G.time / TURN), s = Math.floor(Math.abs(R.B.seed || 0)), k = (n * 3 + s + b.i) % L.length; return { k, S: read(L[k]), t0: n * TURN + 2, points: 62 + (n * 31 + s) % 37, npc: 1 };
  }
  hook() { const N = this.G.net; if (!N || this.on === N) return; this.on = N; const me = N.meState, person = N.person; N.meState = () => { const s = me.call(N), m = this.me; if (m) s[8] = { ...(s[8] || {}), nb: [m.R.B.key, m.b.i, m.k, Math.round(m.t0 * 100), m.points || 0] }; return s; };
    N.person = (p, dt) => { person.call(N, p, dt); if (!p.player) return; const e = N.ents.get(p.nid), v = e?.buf.length ? N.at(e)[1]?.[8]?.nb : null; p.nb = Array.isArray(v) && v.length === 5 && typeof v[0] === 'string' && v[0].length < 40 && v.slice(1).every(q => Number.isInteger(q) && q >= 0 && q < 1e12) ? v : null; }; }
  update(dt) {
    this.hook(); const G = this.G, P = G.player; if (this.me && (P.mode !== this.me.mode || P.room !== this.me.R.B)) this.stop(); if (!this.rooms.size) return; for (const [B, R] of this.rooms) {
      if (B.floors[0] !== R.F) { this.shut(R); this.rooms.delete(B); continue; } const inside = P.room === B, own = inside ? this.booth(R, P.x, P.z) : null, far = inside ? 0 : Math.hypot(P.x - B.door.p[0], P.z - B.door.p[2]); R.own = own; const tone = R.F.tone0 ??= R.F.tone; if (inside) R.F.tone = own ? tone.map((v, i) => v * (.55 + .45 * own.glow[i])) : tone;
      for (const b of R.booths) {
        const s = this.song(R, b), pos = s ? G.time - s.t0 : 0, on = s && pos < s.S.secs, card = s && !on && pos < s.S.secs + CARD; if (on && inside) { if (b.band?.S !== s.S || b.t0 !== s.t0) { b.band?.stop(); b.band = new Band(G.audio, s.S); b.t0 = s.t0; } if (pos > -.5) b.band.update(pos, own === b); } else if (b.band) { b.band.stop(); b.band = null; }
        if (s?.npc && b.singer && !b.singer.gone) { const beat = pos / s.S.spb; b.singer.b.talk = on && s.S.lines.some(l => l.syl.some(q => beat > q.b && beat < q.b + q.len)) ? 1 : 0; } if ((b.next -= dt) > 0 || far > 30) continue; b.next = s?.mine ? 1 / 15 : own === b ? .08 : inside ? .2 : .5;
        b.A.paint('s', (c, W, H) => { if (on) SCREEN.sing(c, W, H, { S: s.S, k: s.k, pos, hits: s.mine?.hits, who: s.who, level: s.mine ? this.level(s.mine) : undefined }); else if (card) SCREEN.card(c, W, H, { S: s.S, k: s.k, t: pos - s.S.secs, points: s.points, verdict: this.verdict(s.points) }); else SCREEN.idle(c, W, H, { songs: this.songs, t: G.time % 1000, price: G.price(this.price) }); }); b.A.send();
      } }
  }
  verdict(n = 0) { return (this.G.travel.at.songs.verdicts.find(v => n >= v[0]) || [0, ['', '']])[1]; }
  level(m) { return m.all > .4 ? clamp((m.good / (m.all + m.bad) - .3) / .6) : .5; }
  // ---- what you can do ----
  offer(P, add) {
    if (P.mode) return; const R = this.rooms.get(P.room), b = R && this.booth(R, P.x, P.z); if (!b || !this.songs) return; const s = this.song(R, b), pos = s ? this.G.time - s.t0 : 0;
    if (s?.npc) { if (pos < s.S.secs) add({ label: 'Clap along', d: .6, prio: .4, run: () => P.gesture('clap', { loop: true }) }); return; } if (s && pos < s.S.secs - 6) add({ label: 'Sing along: ' + s.S.s.title[1], d: .3, prio: 1, run: () => this.start(R, b, s.k, s.t0, s.l.length) }); else if (!s || pos > s.S.secs + CARD) add({ label: 'Choose a song', d: .3, prio: 1, run: () => this.pick(R, b) });
  }
  async pick(R, b) {
    const G = this.G, L = this.songs, q = await G.choose([...L.map((s, i) => ({ t: s.title[0] === s.title[1] ? s.title[0] : `${s.title[0]} · ${s.title[1]}`, note: s.by, value: i })), { t: 'Not now', value: -1 }], { title: this.free ? 'This one is on the house' : `${G.price(this.price)} a song` }); if (q === null || q === undefined || q < 0 || G.player.room !== R.B || G.player.mode) return; const s = this.song(R, b); if (s && G.time - s.t0 < s.S.secs) return; /* somebody else was quicker */ if (this.free) this.free = 0; else if (!G.pay(this.price, 'a song')) return; this.start(R, b, q, G.time + 1.2, 0);
  }
  start(R, b, k, t0, n) {
    const G = this.G, P = G.player, S = read(this.songs[k]), spot = b.spot, right = [-Math.cos(spot.a), Math.sin(spot.a)], mid = (b.at[0] - spot.x) * right[0] + (b.at[2] - spot.z) * right[1], side = (n || 0) * .62 * Math.sign(mid || 1), to = [spot.x + right[0] * side, spot.z + right[1] * side], from = [P.x, P.z], m = this.me = { R, b, k, S, t0, aside: clamp(mid - side, -1.1, 1.1), all: 0, good: 0, bad: 0, hits: S.lines.map(l => l.syl.map(() => 0)), points: 0 }; let t = 0, off = 0; P.stopGesture?.(); P.take('mic'); P.body.overlay('cup', 'arm'); G.ui.hint?.('Hold Space while the words turn blue', 6); G.emit('sfx', 'ui');
    m.end = G.hold((dt, o) => {
      t += dt; const q = clamp(t / .8); P.aside = m.aside; P.x = from[0] + (to[0] - from[0]) * q; P.z = from[1] + (to[1] - from[1]) * q; P.yaw += angDiff(P.yaw, spot.a) * Math.min(1, dt * 7); if (t < 1.4) { G.cam.yaw += angDiff(G.cam.yaw, spot.a + PI) * Math.min(1, dt * 4); } P.v = q < 1 ? .8 : 0; P.gait(dt); const pos = G.time - t0, beat = pos / S.spb, press = !!(o.jump || o.fire); m.press = press; P.body.talk = press ? 1 : 0;
      if (pos < S.secs) { let on = false, close = false; for (const [i, l] of S.lines.entries()) { if (beat < l.b0 - 1 || beat > l.b0 + 9) continue; for (const [j, y] of l.syl.entries()) { if (beat >= y.b && beat < y.b + y.len) { on = true; if (press) m.hits[i][j] = Math.min(1, m.hits[i][j] + dt / (y.len * S.spb)); } else if (beat > y.b - .5 && beat < y.b + y.len + .6) close = true; } } if (on) { m.all += dt; if (press) m.good += dt; } else if (press && !close && beat > INTRO - 1) m.bad += dt * .6; }
      else if (!m.points) { m.points = Math.max(1, Math.round(60 + 40 * (m.all ? this.level(m) : 0))); if (m.points === 100) { this.free = 1; G.wait(1.8).then(() => G.toast('100! The next song is free', 'music')); } G.wait(1.6).then(() => G.emit('sfx', 'coin')); P.gesture('cheer', {}); G.emit('sang', { song: S.s.id, points: m.points, with: this.song(R, b)?.l?.length || 0 }); }
      off = Math.hypot(o.x, o.y) > .5 && t > 1 ? off + dt : 0; if (m.quit || off > .45 || pos > S.secs + CARD) this.stop();
    }, { offer: add => { if (t > 1) add({ label: G.time - t0 < S.secs ? 'Stop singing' : 'Put the microphone down', key: 'X', d: 0, run: () => { m.quit = 1; } }); } }); m.mode = P.mode;
  }
  stop() { const m = this.me, P = this.G.player; if (!m) return; this.me = null; P.aside = undefined; m.end(); P.body.talk = 0; if (P.hold === 'mic') P.take(null); P.moving = undefined; }
}
