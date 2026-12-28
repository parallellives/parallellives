// All sound of the city: ambience beds, one-shots, engines, placed loops, murmuring voices and the radio. No dependencies.
// Every public method is safe to call at any time: before unlock(), with files missing, with a sound still loading.
// Loops are periodic inside their files (.25 s run-in and run-out), so the loop points never touch the padding an MP3 encoder adds.

// one-shots: [trim dB, full-volume distance m, cut-off distance m, number of variations, slot length s]
const SHOT = {
  horn: [-5, 9, 170], horn2: [-5, 9, 170], car_door: [-5, 4, 50], door: [-10, 3, 28], bell_shop: [-15, 3, 26], tram_bell: [-13, 10, 150], wings: [-8, 3, 32], church: [-7, 45, 600],
  applause: [-8, 8, 90], shutter: [-4, 2, 18], coin: [-9, 2, 20], bounce: [-1, 5, 60, 4, .45], net: [-8, 4, 30], bark: [-11, 6, 90, 3, .85], coffee: [-10, 2.5, 20],
  blip: [-7, 2, 20, 3, .2], win: [-7, 3, 25], sip: [-13, 1.5, 10], crunch: [-8, 1.5, 10, 3, .8], whoosh: [-13, 3, 25], splash: [-7, 3, 40, 3, 1.35], stroke: [-14, 2, 16, 3, .65], thud: [-7, 3, 40], ui: [-9, 2, 10],
  step_stone: [-15, 1.8, 24, 5, .4], step_asphalt: [-11, 1.8, 24, 5, .35], step_wood: [-10.5, 1.8, 24, 5, .4], step_indoor: [-12.5, 1.8, 20, 5, .4], step_grass: [-15, 1.8, 18, 5, .45], step_sand: [-15, 1.8, 18, 5, .45],
  gun1: [-4, 11, 420, 4, .7], gun2: [-6, 10, 380, 4, .45], gun3: [-3, 13, 480, 4, .65], gun4: [-2, 13, 460, 2, 1.6], gun5: [-1, 16, 560], boom: [0, 22, 700], reload: [-13, 2, 22], pump: [-13, 2, 24, 2, .8], dry: [-14, 1.5, 12, 2, .25], zing: [-15, 3, 40, 2, 1],
  swish: [-13, 3, 25, 3, .4], slice: [-7, 3, 34, 3, .35], stab: [-8, 3, 30, 2, .35], clang: [-6, 4, 50, 3, .6], draw: [-15, 2, 16], cock: [-13, 2, 18], tick: [-14, 3, 34], glass: [-6, 5, 70], launch: [-2, 14, 420], fire: [-9, 4, 48],
  impact: [-11, 3, 50, 4, .3], punch: [-7, 3, 36, 5, .4], whack: [-6, 4, 46, 3, .4], fall: [-9, 3, 32, 3, .7], oof: [-12, 2.5, 26, 4, .55], scream: [-15, 5, 90, 4, 1.05],
  say_f: [-17, 1.6, 15, 5, 1.75], say_m: [-15, 1.6, 15, 5, 1.75],
};
const LOOP = { street: 28, crowd: 22, park: 26, sea: 25, night: 18, rain: 16, cafe: 21, tram_in: 12, tram_run: 10, fountain: 10, arcade: 16, club: 16, skid: 2.4 };   // seconds per turn
const PLACED = { busker: ['busker', 1.5], tram_run: ['tram_run', .8], crowd: ['crowd', 1.2], waves: ['sea', 1.2], fountain: ['fountain', .8], cafe: ['cafe', 1], arcade: ['arcade', .7], club: ['club', .8], skid: ['skid', .55] };   // loopAt name: [file, gain]
const FIRST = ['ui', 'step_stone', 'step_asphalt', 'street', 'step_grass', 'step_indoor', 'step_wood', 'step_sand', 'crowd', 'park', 'horn', 'horn2', 'car_door', 'door', 'bell_shop', 'tram_bell', 'sea', 'night', 'coin', 'sip', 'crunch', 'coffee', 'bounce', 'net',
  'wings', 'bark', 'thud', 'whoosh', 'shutter', 'blip', 'win', 'say_f', 'say_m', 'rain', 'tram_run', 'applause', 'church', 'punch', 'gun1', 'reload', 'fall', 'impact', 'oof', 'whack', 'dry', 'gun2', 'gun3', 'gun4', 'gun5', 'pump', 'zing', 'boom', 'scream', 'swish', 'slice', 'stab', 'clang', 'cock', 'draw', 'glass', 'tick', 'launch'];     // the rest (cafe, tram_in, fountain, arcade, club, busker, music) loads when first needed
const STATIONS = [
  { name: 'Harbour FM', style: 'slow beats and late jazz', tracks: [{ title: 'Low Tide', artist: 'Marlow & the Pilings', file: 'low_tide', len: 78.8 }, { title: 'Slow Ferry', artist: 'Ines Averill', file: 'slow_ferry', len: 75.7 }] },
  { name: 'Night Line', style: 'music for empty roads', tracks: [{ title: 'Last Tram', artist: 'Depot Nine', file: 'last_tram', len: 81.5 }, { title: 'Coast Road', artist: 'Vera Lumen', file: 'coast_road', len: 80.6 }] },
  { name: 'Kitchen Radio', style: 'bright and unplugged', tracks: [{ title: 'Cinnamon', artist: 'Duo Pimenta', file: 'cinnamon', len: 76.4 }, { title: 'Open Window', artist: 'Tomas Brill', file: 'open_window', len: 77.3 }] },
];
const GAP = 1.2, PAD = .125, ENGINES = 6, C = 343;
const MUFFLE = { cafe: [.3, 900], shop: [.26, 900], clothes: [.2, 800], arcade: [.12, 600], home: [.2, 700], tram: [.38, 1300], car: [.42, 950] };   // indoors: [outside gain, low-pass Hz]
const clamp = (v, a = 0, b = 1) => v < a ? a : v > b ? b : v, num = (v, d = 0) => Number.isFinite(v) ? v : d, dB = v => 10 ** (v / 20), lerp = (a, b, t) => a + (b - a) * t;
const TUNE = new Set(['busker', 'club']);   // the placed loops that are music: they stop with it
const hash = s => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return (h >>> 0) / 4294967296; };

/** an AudioParam that is only touched when its target really changes */
class Aim { constructor(p, v) { this.p = p; this.v = v ?? p.value; p.value = this.v; } to(v, now, tc) { if (Math.abs(v - this.v) <= 1e-5 + Math.abs(this.v) * .004) return; this.v = v; this.p.setTargetAtTime(v, now, tc); } set(v, now) { this.v = v; this.p.cancelScheduledValues(now); this.p.setValueAtTime(v, now); } }

export class CityAudio {
  constructor(base = 'assets/audio/') {
    this.base = base; this.ctx = null; this.vol = { master: 1, music: 1, sfx: 1 }; this.muted = false; this.L = { x: 0, y: 0, z: 0, fx: 0, fy: 0, fz: -1 }; this.s = {}; this.t = 0;
    this.buf = new Map(); this.failed = new Map(); this.engines = new Map(); this.placed = new Map(); this.beds = {}; this._station = -1; this.lastVar = {}; this.warned = new Set();
    for (const k of ['setListener', 'update', 'step', 'engine', 'engineStop', 'play', 'loopAt', 'loopStop', 'radio', 'say', 'hold', 'setMuted', 'setVolumes']) { const f = this[k].bind(this); this[k] = (...a) => { try { return f(...a); } catch (e) { this._warn(k, e); } }; }
  }
  _warn(k, e) { if (!this.warned.has(k)) { this.warned.add(k); console.warn('audio:', k, e?.message || e); } }

  // ---- start-up ------------------------------------------------------------------------------------------------------------------------------
  async unlock() {
    try {
      if (!this.ctx) { const A = globalThis.AudioContext || globalThis.webkitAudioContext; if (!A) return false; this._build(new A({ latencyHint: 'interactive' })); }
      const r = this.ctx.resume(); await Promise.race([r, new Promise(f => setTimeout(f, 400))]); return this.ctx.state === 'running';
    } catch (e) { this._warn('unlock', e); return false; }
  }
  _build(c) {
    const G = (v, ...to) => { const g = c.createGain(); g.gain.value = v; to.forEach(t => g.connect(t)); return g; }; this.ctx = c;
    this.out = G(0, c.destination); this.outA = new Aim(this.out.gain, 0);
    const lim = c.createDynamicsCompressor(); lim.threshold.value = -9; lim.knee.value = 6; lim.ratio.value = 12; lim.attack.value = .003; lim.release.value = .22; lim.connect(this.out);
    this.sfx = G(this.vol.sfx, lim); this.music = G(this.vol.music, lim); this.sfxA = new Aim(this.sfx.gain); this.musicA = new Aim(this.music.gain);
    this.lp = c.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.frequency.value = 20000; this.lp.Q.value = .3; this.lpA = new Aim(this.lp.frequency); this.outside = G(1, this.sfx); this.outsideA = new Aim(this.outside.gain); this.lp.connect(this.outside);
    this.world = G(1, this.lp); this.room = G(1, this.sfx); this.near = G(1, this.sfx); this.ambient = G(1, this.lp); this.inside = G(1, this.sfx);       // placed outside | placed in the same room | the player | beds outside | beds inside
    this.conv = c.createConvolver(); this.wet = G(1, this.sfx); this.wetA = new Aim(this.wet.gain); this.conv.connect(this.wet); this.irs = { out: this._ir(1.1, .32, 2600, 1), in: this._ir(.5, .13, 4200, 2) }; this.conv.buffer = this.irs.out; this.irNow = 'out';
    this.world.connect(G(.16, this.conv)); this.room.connect(G(.3, this.conv)); this.near.connect(G(.1, this.conv));
    this.noise = this._noise(4); this.waves = this._waves();
    const pan = () => { const p = c.createPanner(); p.panningModel = 'equalpower'; p.distanceModel = 'inverse'; p.rolloffFactor = 1.15; p.refDistance = 4; p.maxDistance = 10000; return p; };
    this.pool = Array.from({ length: 20 }, () => { const p = pan(), g = G(0, p); p.connect(this.world); return { g, p, to: this.world, src: null, end: 0, loud: 0 }; }); this.flat = Array.from({ length: 10 }, () => ({ g: G(0, this.near), src: null, end: 0, loud: 0 })); this.pan = pan; this.G = G;
    // the radio: two media elements so that a change of station or track can overlap; started inside the click for the browsers that insist on it
    this.decks = [0, 1].map(() => { const el = new Audio(), g = G(0, this.music); el.preload = 'auto'; el.playsInline = true; c.createMediaElementSource(el).connect(g); try { el.src = silentWav(); el.play()?.catch(() => {}); } catch {} return { el, g, a: new Aim(g.gain, 0), key: null }; }); this.deck = 0; this.blobs = new Map();
    this.outA.to(this._level(), c.currentTime, .25);
    if (typeof document !== 'undefined') document.addEventListener('visibilitychange', () => { if (this.asleep = document.hidden) { this.decks.forEach(d => d.el.pause()); c.suspend(); } else c.resume().then(() => { this.now = null; this._tune(); }, () => {}); });
    this.ready = this._preload(); if (this._station >= 0) this._tune();
  }
  _level() { return this.muted ? 0 : this.vol.master * .62; }                                        // .62 undoes the make-up gain a DynamicsCompressor adds by itself
  async _preload() { const q = [...FIRST], w = async () => { while (q.length) await this._load(q.shift()); }; await Promise.all([w(), w(), w(), w()]); }
  /** decoded buffer now, or null while it loads */
  _get(k) { const b = this.buf.get(k); if (b && !(b instanceof Promise)) return b; if (!b) this._load(k); return null; }
  _load(k) {
    const h = this.buf.get(k); if (h) return Promise.resolve(h); if (!this.ctx || performance.now() - (this.failed.get(k) ?? -1e9) < 20000) return Promise.resolve(null);
    const p = fetch(this.base + k + '.mp3').then(r => { if (!r.ok) throw new Error(k + '.mp3 ' + r.status); return r.arrayBuffer(); }).then(a => new Promise((ok, no) => { const q = this.ctx.decodeAudioData(a, ok, no); q?.catch?.(() => {}); }))
      .then(b => { if (SHOT[k]) b.cues = cues(b, SHOT[k][3] || 1, SHOT[k][4]); this.buf.set(k, b); return b; }).catch(e => { this.buf.delete(k); this.failed.set(k, performance.now()); this._warn('load ' + k, e || 'cannot decode'); return null; });
    this.buf.set(k, p); return p;
  }
  _noise(d) { const c = this.ctx, n = d * c.sampleRate | 0, m = c.sampleRate * .3 | 0, b = c.createBuffer(1, n, c.sampleRate), o = b.getChannelData(0), x = new Float32Array(n + m); let a = 0, e = 0; for (let i = 0; i < n + m; i++) { const w = Math.random() * 2 - 1; a = a * .985 + w * .12; e = e * .8 + w * .2; x[i] = a * .55 + e * .45; }
    for (let i = 0; i < n; i++) { const t = i / m * Math.PI / 2; o[i] = i < m ? x[i] * Math.sin(t) + x[n + i] * Math.cos(t) : x[i]; } return b; }
  /** impulse response: a few early reflections, then a tail that darkens as it decays */
  _ir(len, t60, bright, seed) { const c = this.ctx, sr = c.sampleRate, n = len * sr | 0, b = c.createBuffer(2, n, sr); let r = seed * 9301; const rnd = () => (r = (r * 16807) % 2147483647) / 2147483647;
    for (let ch = 0; ch < 2; ch++) { const o = b.getChannelData(ch); let y = 0, e = 0; for (let i = 0; i < n; i++) { const t = i / sr, k = 1 - Math.exp(-2 * Math.PI * lerp(bright, bright * .25, t / len) / sr); y += k * ((rnd() * 2 - 1) - y); o[i] = y * Math.exp(-t * 6.9 / (t60 * 3)) * Math.min(1, t / (seed === 1 ? .05 : .008)); }
      for (let j = 0; j < 7; j++) { const i = (seed === 1 ? .018 + .11 * rnd() : .003 + .025 * rnd()) * sr | 0; o[i] += (rnd() < .5 ? -1 : 1) * .35 * (1 - j * .09); } for (let i = 0; i < n; i++) e += o[i] * o[i]; const g = 1 / Math.sqrt(e); for (let i = 0; i < n; i++) o[i] *= g; } return b; }
  _waves() { const c = this.ctx, W = a => c.createPeriodicWave(new Float32Array(a.length), new Float32Array(a)), four = [0], six = [0]; for (let n = 1; n <= 28; n++) { four.push(n % 2 ? .05 / n : 1 / (n / 2) ** 1.25); six.push(n % 3 ? .07 / n : 1 / (n / 3) ** 1.35); } return { petrol: W(four), diesel: W(six), electric: W([0, 1, .16, .07, 0, .04]) }; }

  // ---- every frame ---------------------------------------------------------------------------------------------------------------------------
  setListener(x, y, z, fx, fy, fz) {
    const l = this.L; l.x = num(x, l.x); l.y = num(y, l.y); l.z = num(z, l.z); const m = Math.hypot(num(fx), num(fy), num(fz)); if (m > 1e-6) { l.fx = fx / m; l.fy = fy / m; l.fz = fz / m; }
    if (!this.ctx) return; const q = this.ctx.listener, vert = Math.abs(l.fy) > .999;
    if (q.positionX) { q.positionX.value = l.x; q.positionY.value = l.y; q.positionZ.value = l.z; q.forwardX.value = vert ? 0 : l.fx; q.forwardY.value = vert ? 0 : l.fy; q.forwardZ.value = vert ? -1 : l.fz; q.upX.value = 0; q.upY.value = 1; q.upZ.value = 0; }
    else { q.setPosition(l.x, l.y, l.z); q.setOrientation(vert ? 0 : l.fx, vert ? 0 : l.fy, vert ? -1 : l.fz, 0, 1, 0); }
  }
  update(dt, s) {
    if (s) this.s = s; if (!this.ctx) return; this.t += num(dt, .016); if (this.t < .05) return; const step = Math.min(this.t, .25); this.t = 0;
    const now = this.ctx.currentTime; this._watch(now); this._mix(now); this._engines(now, step); this._places(now);
    if (this._station >= 0 && (this.radioT = (this.radioT || 0) + step) > .5) { this.radioT = 0; this._tune(); }
  }
  /** a sound device can hang while the context still says it is running: the clock stands still. Restarting the context gets a fresh stream */
  _watch(now) { const t = performance.now(), w = this.w ||= { now: -1, t }; if (now !== w.now || this.ctx.state !== 'running' || t - w.seen > 1000) { w.now = now; w.t = t; } w.seen = t; if (t - w.t > 2000) { w.t = t + 3000; this.restarts = (this.restarts || 0) + 1; const c = this.ctx; c.suspend().then(() => c.resume()).catch(() => {}); } }
  _mix(now) {
    const s = this.s, v = k => clamp(num(s[k])), hour = ((num(s.hour, 12) % 24) + 24) % 24, ind = s.indoor || null, rain = v('rain'), sea = v('sea'), park = v('park'), crowd = v('crowd'), night = v('night'), traffic = v('traffic'), [og, of] = MUFFLE[ind] || (ind ? [.25, 900] : [1, 20000]);
    const birds = clamp((hour - 4.3) / 1) * clamp((21.2 - hour) / 1.4) * (hour < 8 ? 1.25 : 1);
    this.lpA.to(of, now, ind ? .12 : .3); this.outsideA.to(og, now, .2); const room = ind && ind !== 'car' && ind !== 'tram' ? 'in' : 'out'; if (room !== this.irNow) { this.irNow = room; this.wetA.to(0, now, .03); this.irAt = now + .15; }
    if (this.irAt && now > this.irAt) { this.irAt = 0; this.conv.buffer = this.irs[room]; } if (!this.irAt) this.wetA.to(ind === 'car' || ind === 'tram' ? 0 : 1, now, .08);
    let ride = 1; for (const e of this.engines.values()) if (e.own && e.kind === 'tram') ride = .3 + .7 * clamp(Math.abs(e.speed) / 8);
    const B = { street: (.22 + .85 * traffic) * (1 - .4 * night) * (1 - .55 * park) * (1 - .5 * sea), crowd: crowd ** .8 * (1 - .6 * rain) * 1.1, park: park * birds * (1 - .75 * rain) * 1.15, sea: sea * 1.35, night: night * (1 - .6 * sea) * (1 - .5 * rain) * 1.3, rain: rain ** .7 * 1.25,
      cafe: { cafe: 1.05, shop: .16, clothes: .1 }[ind] || 0, tram_in: ind === 'tram' ? ride * 1.15 : 0, arcade: ind === 'arcade' ? .85 : 0 };
    for (const k in B) this._bed(k, B[k], now);
  }
  _bed(k, g, now) {
    let b = this.beds[k]; if (g < .004) { if (b) { b.a.to(0, now, .5); if (!b.quiet) b.quiet = now; else if (now - b.quiet > 5) { stop(b.src); b.g.disconnect(); delete this.beds[k]; } } return; }
    if (!b) { const buf = this._get(k); if (!buf) return; const n = this.G(0, k === 'cafe' || k === 'tram_in' || k === 'arcade' ? this.inside : this.ambient); b = this.beds[k] = { g: n, a: new Aim(n.gain, 0), src: this._loop(buf, LOOP[k], n) }; } b.quiet = 0; b.a.to(g, now, .55);
  }
  _loop(buf, len, to, rate = 1, at = Math.random() * len) { const s = this.ctx.createBufferSource(), sr = this.ctx.sampleRate; s.buffer = buf; s.loop = true; if (len) { s.loopStart = Math.round(PAD * sr) / sr; s.loopEnd = s.loopStart + len; } else { s.loopStart = 0; s.loopEnd = buf.duration; } s.playbackRate.value = rate; s.connect(to); s.start(0, s.loopStart + at); return s; }

  // ---- one-shots -----------------------------------------------------------------------------------------------------------------------------
  _dist(x, y, z) { const l = this.L; return Math.hypot(x - l.x, y - l.y, z - l.z); }
  _inRoom(d) { const i = this.s.indoor; return !!i && i !== 'car' && i !== 'tram' && d < 13; }          // a sound this close to somebody indoors is in the same room, so the wall does not muffle it
  _put(p, x, y, z) { if (p.positionX) { p.positionX.value = x; p.positionY.value = y; p.positionZ.value = z; } else p.setPosition(x, y, z); }
  play(name, o) { const { x, y, z, vol = 1, rate = 1 } = o || {}; if (!SHOT[name]) return this._warn('play ' + name, 'unknown sound'); this._shot(name, x, y, z, num(vol, 1), num(rate, 1)); }
  _shot(name, x, y, z, vol, rate) {
    if (!this.ctx || this.ctx.state !== 'running' || vol <= 0) return; const [trim, ref, far, n = 1] = SHOT[name], pos = Number.isFinite(x) && Number.isFinite(z), d = pos ? this._dist(x, y = num(y, this.L.y), z) : 0; if (d > far) return;
    const buf = this._get(name); if (!buf) return; const now = this.ctx.currentTime; let i = Math.random() * n | 0; if (n > 1 && i === this.lastVar[name]) i = (i + 1) % n; this.lastVar[name] = i; const [at, len] = buf.cues[i];
    const edge = pos ? clamp((far - d) / (far * .3)) : 1, g = vol * dB(trim) * edge, loud = g * (pos ? ref / (ref + 1.15 * Math.max(0, d - ref)) : 1), v = (pos ? this.pool : this.flat).reduce((a, b) => (b.end < now ? -1 : b.loud) < (a.end < now ? -1 : a.loud) ? b : a); if (v.end > now && v.loud > loud) return;
    if (v.src) { v.src.onended = null; v.src.disconnect(); stop(v.src); v.src = null; }
    if (pos) { const to = this._inRoom(d) ? this.room : this.world; if (v.to !== to) { v.p.disconnect(); v.p.connect(to); v.to = to; } v.p.refDistance = ref; this._put(v.p, x, y, z); }
    const s = this.ctx.createBufferSource(); s.buffer = buf; s.playbackRate.value = clamp(rate, .25, 4); v.g.gain.cancelScheduledValues(now); v.g.gain.setValueAtTime(g, now); s.connect(v.g); s.onended = () => { s.disconnect(); if (v.src === s) { v.src = null; v.end = 0; } }; s.start(now, at, len); v.src = s; v.loud = loud; v.end = now + len / clamp(rate, .25, 4);
  }
  /** the player's own step; give a position as third argument for somebody else's */
  step(surface, run, at) { const k = SHOT['step_' + surface] ? 'step_' + surface : 'step_stone', r = (run ? 1.05 : .98) + Math.random() * .1 - .05, g = (run ? 1.45 : 1) * (.8 + Math.random() * .4); this._shot(k, at?.x, at?.y, at?.z, g * num(at?.vol, 1), r); }
  /** somebody talking nearby: the melody of a real voice without its words. kind: 'f' or 'm' (also woman, man, girl, boy, child); pitch around 1 */
  say(kind, o) { const { x, y, z, pitch = 1, vol = 1 } = o || {}, k = String(kind || 'f').toLowerCase(), child = /^(c|k|g|b)/.test(k), m = /^(m|h)/.test(k) && k !== 'mother'; this._shot(m ? 'say_m' : 'say_f', x, y, z, num(vol, 1), clamp(num(pitch, 1), .7, 1.6) * (child ? 1.22 : 1) * (.97 + Math.random() * .06)); }

  // ---- loops with a place in the city ----------------------------------------------------------------------------------------------------------
  loopAt(id, name, o) { const { x, y, z, vol = 1, radius = 20 } = o || {}; if (!PLACED[name]) return this._warn('loopAt ' + name, 'unknown loop'); let p = this.placed.get(id); if (p && p.name !== name) { this.loopStop(id); p = null; } if (!p) this.placed.set(id, p = { name, v: null }); p.x = num(x, this.L.x); p.y = num(y, this.L.y); p.z = num(z, this.L.z); p.vol = num(vol, 1); p.r = Math.max(1, num(radius, 20)); }
  loopStop(id) { const p = this.placed.get(id); if (!p) return; this.placed.delete(id); this._drop(p); }
  _drop(p) { const v = p.v; if (!v) return; p.v = null; const now = this.ctx.currentTime; v.a.to(0, now, .12); stop(v.src, now + .8); setTimeout(() => { v.p.disconnect(); v.g.disconnect(); }, 1000); }
  _places(now) {
    for (const p of this.placed.values()) {
      const d = this._dist(p.x, p.y, p.z), [file, gain] = PLACED[p.name], q = clamp(1 - (d - p.r * .12) / (p.r * 1.7)), g = p.vol * gain * q * q * (this.s.indoor === p.name ? 0 : 1);      // full close by, about a quarter at `radius`, gone at 1.8 x radius
      p.g = g; if (this.held && TUNE.has(p.name)) continue; if (g < .002) { if (p.v) { p.v.a.to(0, now, .2); if ((p.v.idle ||= now) < now - 3) this._drop(p); } continue; }
      if (!p.v) { const buf = this._get(file); if (!buf) continue; const pn = this.pan(), n = this.G(0, pn), len = LOOP[file]; pn.rolloffFactor = 0; pn.connect(this.world); const L = len || buf.duration; p.v = { p: pn, g: n, a: new Aim(n.gain, 0), to: this.world, src: this._loop(buf, len, n, 1, (Date.now() / 1000 + hash(p.name) * 50) % L) }; }
      const v = p.v, to = this._inRoom(d) ? this.room : this.world; v.idle = 0; if (v.to !== to) { v.p.disconnect(); v.p.connect(to); v.to = to; } this._put(v.p, p.x, p.y, p.z); v.a.to(g, now, .18);
    }
  }

  // ---- engines -------------------------------------------------------------------------------------------------------------------------------
  /** call it every frame (or at least twice a second) for each vehicle; one that is not mentioned for 1.5 s fades out. Cars are electric or petrol by a hash of their id unless `electric` says so */
  engine(id, o) { if (!o) return; let e = this.engines.get(id); if (!e) this.engines.set(id, e = { id, h: hash(id), rpm: 0, gear: 0, v: null, dop: 1 }); e.x = num(o.x, this.L.x); e.y = num(o.y, this.L.y); e.z = num(o.z, this.L.z); e.speed = Math.abs(num(o.speed)); e.throttle = clamp(num(o.throttle)); e.own = !!o.own; e.kind = o.kind || 'car'; e.electric = o.electric; e.seen = performance.now(); }
  engineStop(id) { const e = this.engines.get(id); if (!e) return; this.engines.delete(id); this._free(e); }
  _free(e) { const v = e.v; if (!v) return; e.v = null; const now = this.ctx.currentTime; v.a.to(0, now, .1); [v.o1, v.o2, v.n].forEach(s => stop(s, now + .6)); setTimeout(() => { v.out.disconnect(); v.pan?.disconnect(); }, 800); }
  _voice(e) {
    const c = this.ctx, k = e.kind, el = k === 'tram' || k === 'scooter' || (k === 'car' && (e.electric ?? e.h < .45)), tram = k === 'tram' ? this._get('tram_run') : null; if (k === 'tram' && !tram) return null;
    const pan = e.own ? null : this.pan(); if (pan) { pan.refDistance = k === 'bus' || k === 'tram' ? 7 : 5; pan.connect(this.world); this._put(pan, e.x, e.y, e.z); }
    const cabin = c.createBiquadFilter(), out = this.G(0, cabin); cabin.type = 'lowpass'; cabin.Q.value = .4; cabin.connect(pan || this.near);
    const m = this.G(0), ml = c.createBiquadFilter(); ml.type = 'lowpass'; ml.Q.value = .5; m.connect(ml).connect(out); const o1 = c.createOscillator(), o2 = c.createOscillator(), g2 = this.G(el ? .35 : .5, m); o1.setPeriodicWave(el ? this.waves.electric : k === 'bus' ? this.waves.diesel : this.waves.petrol); o2.setPeriodicWave(el ? this.waves.electric : k === 'bus' ? this.waves.diesel : this.waves.petrol); o1.connect(m); o2.connect(g2); o1.start(); o2.start();
    const ng = this.G(0), nf = c.createBiquadFilter(); nf.type = tram ? 'lowpass' : 'bandpass'; nf.Q.value = tram ? .3 : .45; ng.connect(nf).connect(out); const n = tram ? this._loop(tram, LOOP.tram_run, ng) : this._loop(this.noise, 0, ng, 1, Math.random() * 3.5);
    return { el, tram: !!tram, pan, cabin, out, o1, o2, n, a: new Aim(out.gain, 0), cab: new Aim(cabin.frequency, 18000), mg: new Aim(m.gain, 0), mf: new Aim(ml.frequency, 400), f1: new Aim(o1.frequency, 50), f2: new Aim(o2.frequency, 50), ng: new Aim(ng.gain, 0), nf: new Aim(nf.frequency, 500), nr: new Aim(n.playbackRate, 1) };
  }
  _engines(now, dt) {
    const t = performance.now(), l = []; for (const e of this.engines.values()) { if (t - e.seen > 1500) { this.engineStop(e.id); continue; } e.d = e.own ? -1 : this._dist(e.x, e.y, e.z); const vr = e.own || e.pd === undefined ? 0 : clamp((e.d - e.pd) / dt, -45, 45); e.pd = e.d; e.dop += (clamp(C / (C + vr), .87, 1.15) - e.dop) * Math.min(1, dt * 8); l.push(e); }
    l.sort((a, b) => a.d - (a.v ? 4 : 0) - b.d + (b.v ? 4 : 0)); l.forEach((e, i) => { const on = i < ENGINES && e.d < 90; if (!on) this._free(e); else if (!e.v) e.v = this._voice(e); }); const cabin = this.s.indoor === 'car' || this.s.indoor === 'tram';
    for (const e of l) {
      const v = e.v; if (!v) continue; const s = e.speed, th = e.throttle, k = e.kind, r = clamp(s / 20); let f1, f2, mg, mf, ng, nf, nr = 1;
      if (v.tram) { f1 = 95 + s * 42; f2 = f1 * 1.503; mg = .035 * clamp(s / 3) * (.45 + .55 * th); mf = 1500; ng = clamp(s / 9) ** 1.1 * .9; nf = 900 + s * 420; nr = .8 + r * .4; }
      else if (k === 'boat' || k === 'jet' || k === 'ship') { // on the water: no gears, the revs follow the throttle and rise when the hull comes free; the rest is water along the side
        const J = k === 'jet', S = k === 'ship', want = S ? 300 + 330 * clamp(s / 14) + 120 * th : (J ? 1500 : 700) + (J ? 4300 : 2500) * clamp(th * .62 + s / (J ? 22 : 17.5) * .45); e.rpm = e.rpm ? e.rpm + (want - e.rpm) * Math.min(1, dt * (S ? .8 : 3.2)) : want; f1 = e.rpm / 60 * (J ? 1.5 : S ? 2 : 2); f2 = f1 * (J ? 2.006 : 1.502) + .2; mg = (S ? .13 : J ? .085 : .11) * (.45 + .55 * th) * (.7 + .3 * clamp(s / 12)); mf = (S ? 150 : J ? 380 : 210) + th * (J ? 900 : 330) + e.rpm * (J ? .16 : .06); ng = (S ? .5 : .62) * clamp(s / 13) ** 1.2 + .03; nf = 520 + s * 55; }
      else if (v.el) { const q = k === 'scooter'; f1 = (q ? 170 : 120) * (1 + (e.h - .2) * .2) + s * (q ? 78 : 47); f2 = f1 * (q ? 2.01 : 1.335); mg = (q ? .05 : .042) * clamp(s / 2.5) * (.4 + .6 * th) * (1 - .45 * r); mf = 2600; ng = (q ? .1 : .34) * clamp(s / 14) ** 1.3 + .004; nf = 420 + s * 42; }
      else { // petrol or diesel: a gearbox decides the revs, the revs decide the pitch, the throttle opens the exhaust
        const bus = k === 'bus', two = k === 'bike' || k === 'cruiser', top = bus ? [4, 8, 13, 19, 27] : k === 'bike' ? [12, 20, 28, 38, 50, 64] : [5.5, 10, 15.5, 22, 30, 42], idle = bus ? 620 : k === 'bike' ? 1150 : k === 'cruiser' ? 560 : 780, max = bus ? 1700 : k === 'bike' ? 6400 : k === 'cruiser' ? 2100 : 2500; let g = Math.min(e.gear, top.length - 1), w = lerp(max * .8, max * 1.15, th); while (g < top.length - 1 && s / top[g] * max > w) g++; while (g > 0 && s / top[g - 1] * max < w * .72) g--; e.gear = g;
        const want = Math.max(idle, s / top[g] * max) + th * 120; e.rpm = e.rpm ? e.rpm + (want - e.rpm) * Math.min(1, dt * 5) : want; f1 = e.rpm / 60; f2 = f1 * 1.004 + .15; mg = (bus ? .15 : .085) * (.5 + .5 * th) * (.65 + .35 * e.rpm / max); mf = (bus ? 210 : 190) + th * 260 + e.rpm * .07; ng = (bus ? .5 : .34) * clamp(s / 14) ** 1.3 + (bus ? .045 : .012); nf = (bus ? 330 : 420) + s * 40; if (two) { mg *= k === 'bike' ? 1.25 : 1.7; mf = 240 + th * 620 + e.rpm * (k === 'bike' ? .16 : .1); ng = .42 * clamp(s / 16) ** 1.4; }
      }
      if (e.own) { ng *= cabin ? .75 : .8; mg *= cabin ? 1.15 : .9; v.cab.to(cabin ? 850 + s * 14 : 16000, now, .1); } else { v.cab.to(clamp(17000 - e.d * 190, 1800, 18000), now, .15); this._put(v.pan, e.x, e.y, e.z); }
      const o = k === 'tram' && e.own ? 0 : (e.own ? .8 : 1.25) * (e.own ? 1 : clamp((90 - e.d) / 30)); v.a.to(o, now, .15); v.f1.to(f1 * e.dop, now, .06); v.f2.to(f2 * e.dop, now, .06); v.mg.to(mg, now, .08); v.mf.to(mf, now, .08); v.ng.to(ng, now, .1); v.nf.to(nf, now, .1); v.nr.to(nr * e.dop, now, .1);
    }
  }

  // ---- radio ---------------------------------------------------------------------------------------------------------------------------------
  /** [{ name, style }] */
  get stations() { return STATIONS.map(({ name, style }) => ({ name, style })); }
  /** index of the station that is on, -1 when the radio is off */
  get station() { return this._station; }
  /** { station, title, artist, position, duration } or null */
  get nowPlaying() { if (this._station < 0) return null; const a = this._onAir(this._station), t = a.track; return { station: STATIONS[this._station].name, title: t.title, artist: t.artist, position: Math.min(a.at, t.len), duration: t.len }; }
  /** what a station is sending at this moment, whether anybody listens or not */
  _onAir(i) { const s = STATIONS[i]; let t = (((this.held ? this.heldAt : Date.now()) - (this.lag || 0)) / 1000 + i * 37) % s.tracks.reduce((a, x) => a + x.len + GAP, 0); for (let k = 0; ; k++) { const x = s.tracks[k]; if (t < x.len + GAP || k === s.tracks.length - 1) return { track: x, next: s.tracks[(k + 1) % s.tracks.length], at: t }; t -= x.len + GAP; } }
  radio(i) { i = Number.isInteger(i) && i >= 0 ? i % STATIONS.length : -1; if (i === this._station) return; this._station = i; if (!this.ctx) return; this.now = null; const c = this.ctx, now = c.currentTime;
    if (i >= 0) { const s = c.createBufferSource(), f = c.createBiquadFilter(), g = this.G(0, this.music); s.buffer = this.noise; f.type = 'bandpass'; f.Q.value = 1.2; f.frequency.setValueAtTime(900, now); f.frequency.exponentialRampToValueAtTime(2600, now + .28); g.gain.setTargetAtTime(.12, now, .02); g.gain.setTargetAtTime(0, now + .2, .05); s.connect(f).connect(g); s.start(now, Math.random() * 3, .6); s.onended = () => g.disconnect(); }   // a breath of static between stations
    this._tune(); }
  _blob(k) { let b = this.blobs.get(k); if (!b) { b = fetch(this.base + k + '.mp3').then(r => { if (!r.ok) throw new Error(k + '.mp3 ' + r.status); return r.blob(); }).then(d => URL.createObjectURL(d.type.startsWith('audio') ? d : new Blob([d], { type: 'audio/mpeg' }))).catch(e => { this._warn('radio ' + k, e); setTimeout(() => this.blobs.delete(k), 15000); return null; }); this.blobs.set(k, b); } return b; }
  async _tune() {
    if (this.asleep || this.held) return;
    try {
      const now = this.ctx.currentTime, off = d => { d.key = null; d.a.to(0, now, .05); setTimeout(() => { if (!d.key) d.el.pause(); }, 350); }; if (this._station < 0) return this.decks.forEach(off);
      const { track, next, at } = this._onAir(this._station), k = track.file; if (this.now === k) { const d = this.decks[this.deck]; if (d.key === k && d.el.paused && !d.el.ended && at < track.len - 1) { if (Math.abs(d.el.currentTime - at) > .6) d.el.currentTime = at; d.el.play()?.catch(() => {}); } if (at > track.len - 25) this._blob(next.file); return; }
      this.now = k; const url = await this._blob(k); if (this.now !== k || this._station < 0) return; if (!url) { this.now = null; return; }
      this.decks.forEach(off); const d = this.decks[this.deck = 1 - this.deck], el = d.el; d.key = k; el.src = url; await new Promise(f => { const t = setTimeout(f, 3000); el.onloadedmetadata = () => { clearTimeout(t); f(); }; }); if (d.key !== k) return;
      const p = this._onAir(this._station); if (p.track !== track || this.held) { this.now = d.key = null; return; } if (p.at < track.len) { if (p.at > .4) el.currentTime = p.at; await el.play(); } d.a.to(.8, this.ctx.currentTime, .12);
    } catch (e) { if (e?.name !== 'AbortError') { this._warn('radio', e); this.now = null; } }
  }

  /** the game is paused: the music and the voices stand still, and go on from the same spot afterwards. Everything else goes on sounding */
  hold(b) {
    if ((b = !!b) === !!this.held) return; const t = Date.now(); this.held = b; this.voices?.hold(b); if (b) this.heldAt = t; else this.lag = (this.lag || 0) + t - this.heldAt; if (!this.ctx) return; const n = this.ctx.currentTime, l = [...this.placed.values()].filter(p => p.v && TUNE.has(p.name)); this.musicA.to(this._song(), n, .04); for (const p of l) p.v.a.to(b ? 0 : p.g || 0, n, .04);
    if (b) setTimeout(() => { if (!this.held) return; for (const d of this.decks) d.el.pause(); for (const p of l) if (p.v) p.v.src.playbackRate.value = 0; }, 250); else { for (const p of l) p.v.src.playbackRate.value = 1; if (this._station >= 0) this._tune(); }
  }

  // ---- levels --------------------------------------------------------------------------------------------------------------------------------
  setMuted(b) { this.muted = !!b; if (this.ctx) this.outA.to(this._level(), this.ctx.currentTime, .05); }
  setVolumes(v) { for (const k of ['master', 'music', 'sfx']) if (Number.isFinite(v?.[k])) this.vol[k] = clamp(v[k], 0, 1.5); if (!this.ctx) return; const n = this.ctx.currentTime; this.outA.to(this._level(), n, .05); this.sfxA.to(this.vol.sfx, n, .05); this.musicA.to(this._song(), n, .05); }
  /** the radio steps back while somebody speaks to you */
  duck(b) { if ((b = !!b) === !!this.low) return; this.low = b; if (this.ctx) this.musicA.to(this._song(), this.ctx.currentTime, b ? .08 : .5); }
  _song() { return this.held ? 0 : this.vol.music * (this.low ? .35 : 1); }
}

const stop = (s, t = 0) => { try { s.stop(t); } catch {} };
/** where each variation really starts in the decoded file, whatever delay the MP3 decoder left in */
function cues(b, n, slot) { const x = b.getChannelData(0), sr = b.sampleRate, w = n > 1 ? slot * sr | 0 : x.length, r = []; for (let i = 0; i < n; i++) { const a = i * w, e = Math.min(x.length, a + w); let m = 0, k = a; for (let j = a; j < e; j++) { const v = Math.abs(x[j]); if (v > m) m = v; } while (k < e && Math.abs(x[k]) < m * .02) k++; const at = Math.max(0, k / sr - .004); r.push([at, Math.min(b.duration - at, n > 1 ? (a + w) / sr - at + .02 : b.duration)]); } return r; }
function silentWav() { const n = 800, b = new Uint8Array(44 + n), v = new DataView(b.buffer), t = (o, s) => { for (let i = 0; i < s.length; i++) b[o + i] = s.charCodeAt(i); }; t(0, 'RIFF'); v.setUint32(4, 36 + n, true); t(8, 'WAVEfmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, 8000, true); v.setUint32(28, 8000, true); v.setUint16(32, 1, true); v.setUint16(34, 8, true); t(36, 'data'); v.setUint32(40, n, true); b.fill(128, 44); return URL.createObjectURL(new Blob([b], { type: 'audio/wav' })); }
