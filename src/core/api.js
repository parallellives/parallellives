// THE GAME API. This is what activities, rooms and missions are written against; see docs/EXTENDING.md.
import { clamp } from '../engine/util.js';
import { isList, shown } from '../life/lines.js';
const one = l => l[Math.floor(Math.random() * l.length)], BARE = { Television: 'tv', Captain: 'captain', Metro: 'metro' }; // voices without a body
const PURSE = 100000; // dollars; the same sum in the money of the country you are in
export const API = {
  // ---- time ----
  wait(secs) { return new Promise(ok => this.timers.push({ t: secs, ok })); },
  until(test, every = .1) { return new Promise(ok => this.timers.push({ t: 0, every, test, ok })); },
  runTimers(dt) { for (const T of [...this.timers]) { if (T.dead) { this.timers.splice(this.timers.indexOf(T), 1); continue; } if ((T.t -= dt) > 0) continue; if (T.test) { let v; try { v = T.test(); } catch (e) { console.error(e); v = true; } if (!v) { T.t = T.every; continue; } T.ok(v); } else T.ok(); const i = this.timers.indexOf(T); if (i >= 0) this.timers.splice(i, 1); } },
  // ---- words ----
  toast(text, icon) { this.ui?.toast(text, icon); }, big(title, sub, kind) { this.ui?.big(title, sub, kind); },
  // somebody says something: a line at the bottom of the screen, and their mouth moves. Resolves when the line is over (or skipped).
  // who: a person, 'You' or a name; text: a line, or several to choose from. It is over when it has been spoken; without a recording after the time it takes to read
  say(who, text, secs) {
    if (this.dlg?.left) return Promise.resolve(); const V = this.voices, p = who?.b ? who : who === 'You' ? V?.me() : BARE[who] || null; if (isList(text)) text = V ? V.choose(p, text) : one(text); const line = text; text = shown(line); const name = typeof who === 'string' ? who : who?.name, T = secs || clamp(1.1 + text.length * .052, 1.8, 7), q = p && V?.play(p, line, { p: 8, must: 1, wait: 1.5 });
    if (who?.b) { who.speaking = true; if (!q) this.emit('voice', who, text); } if (p && typeof p !== 'string') this.emit('said', p, line, q ? q.secs + .5 : T); const over = q ? Promise.race([q.over.then(() => this.wait(q.begun ? .25 : T)), this.wait(q.secs + T + 2)]) : T;
    return new Promise(ok => { const done = () => { q?.stop(); if (who?.b) who.speaking = false; ok(); }; this.ui ? this.ui.say(name, text, over, done) : (q ? over : this.wait(T)).then(done); }); },
  // a short remark in passing; does not stop anything
  // false if it is not the moment for it. text may be several lines to choose from; o: { p: how much it matters, loud: 0 to 3 }, see content/reactions.js
  speak(p, text, secs, o) { const V = this.voices; if (p.gone || p.hushed || p.state === 'out' || (p.far ?? 0) > (o?.loud > 1 ? 45 : 26)) return false; const who = V && p.name === 'You' ? V.me() : p; if (isList(text)) text = V ? V.choose(who, text) : one(text); const q = V?.play(who, text, { p: o?.p ?? 1, loud: o?.loud ?? 1 }); if (q === false) return false; text = shown(text); secs = q ? q.secs + .5 : secs || 1.4 + text.length * .045; if (q) V.mouth(who, q); else { p.speaking = true; this.emit('voice', p, text); this.wait(secs).then(() => { p.speaking = false; }); } if ((p.far ?? 0) < 26) this.ui?.bubble(p, text, secs); },
  // something happens to somebody (or to 'me') and they say so: kind is a name from content/reactions.js; o: { k: how likely, force }
  react(p, kind, o) { return !!this.voices?.react(p, kind, o); },
  // you call something out in passing, without a conversation
  call(text) { const V = this.voices, me = V?.me(); if (isList(text)) text = V ? V.choose(me, text) : one(text); const q = V?.play(me, text, { p: 6, loud: 2 }); if (q) V.mouth(me, q); this.ui?.toastLine(shown(text), q ? q.secs + .4 : 1.8); this.emit('said', me, text, q ? q.secs + .5 : 1.8, 2); },
  // offer answers; resolves to the index (or the option's value), or to null if the player leaves instead. options: 'text' or { t, value, note, off }; o: { title, must: there has to be an answer }
  choose(options, o = {}) { const ask = () => this.dlg?.left ? null : this.ui.choose(options.map(q => typeof q === 'string' ? { t: q } : q), o); return o.must ? Promise.resolve(ask()) : this.dialog(ask); },
  // a conversation of several lines and questions: all that is said and asked while fn runs belongs together. The player can leave at any moment (X, Esc, the Leave button);
  // from then on questions give null and lines are over at once, until fn has come to its end. o.left: called afterwards if that happened
  async dialog(fn, o = {}) {
    const D = this.dlg ??= { n: 0, left: false, lock: false }, I = this.input; if (!D.n++) { D.left = false; D.was = this.modal; D.lock ||= !!I?.lock; this.modal ??= 'choose'; I?.free?.(); }
    try { return await fn(); } finally {
      const left = D.left; if (!--D.n) { D.left = false; if (this.modal === 'choose') this.modal = D.was || null; if (D.lock) this.until(() => D.n || !this.frozen, .05).then(() => { if (D.n || !D.lock) return; D.lock = false; if (!this.modal && !this.paused) I.grab(); }); } if (left) o.left?.(); /* the mouse looks around again */
    }
  },
  leave() { const D = this.dlg; if (!D?.n || D.left || this.frozen) return false; D.left = true; this.emit('sfx', 'ui'); this.ui?.pick?.leave?.(); this.ui?.busySay?.(); return true; },
  // ---- money ----
  // prices are kept in dollars; a place with money of its own says what a dollar is worth there (money: { sign, rate }), and price(n) says it the way people there do
  price(n) { const M = this.travel?.at?.money; if (!M || M.rate === 1) return '$' + n.toLocaleString('en'); const v = n * M.rate, q = M.rate > 200 ? 500 : M.rate > 20 ? 5 : 1; return M.sign + (Math.round(v / q) * q).toLocaleString(M.sign === '₹' ? 'en-IN' : 'en'); },
  get money() { return this.save.get('money', PURSE); }, set money(v) { this.save.set('money', Math.max(0, this.travel?.at?.money ? Math.round(v * 1000) / 1000 : Math.round(v))); this.emit('money', v); },
  // what everybody has in the wallet to begin with; those who played before there was so much get it once too
  fill() { if (this.save.get('purse')) return; this.save.set('purse', 1); if (this.money < PURSE) this.save.set('money', PURSE); },
  pay(n, what) { if (this.money < n) { this.toast(`You need ${this.price(n)}${what ? ' for ' + what : ''}. You have ${this.price(this.money)}.`, 'coin'); this.emit('sfx', 'ui'); return false; } this.money -= n; this.emit('sfx', 'coin'); return true; },
  earn(n, what) { this.money += n; this.toast(`+${this.price(n)}${what ? ' · ' + what : ''}`, 'coin'); this.emit('sfx', 'coin'); },
  // ---- places ----
  spot(name) { return this.spots[name]; },
  addSpot(name, x, z, a = 0, o = {}) { return this.spots[name] = { x, z, a, name, ...o, ...(o.pin ? { col: o.col || '#5a6468' } : {}) }; },
  distTo(p) { const P = this.player; return Math.hypot(P.x - (p.x ?? p[0]), P.z - (p.z ?? p[1])); },
  // put a pin on the map and draw the way there
  goTo(p, label) { const x = p.x ?? p[0], z = p.z ?? p[1]; this.route.set(x, z, label ?? p.label); return this.route.cur; },
  marker(o) { const m = Object.defineProperties({ r: 1.6 }, Object.getOwnPropertyDescriptors(o)); /* x and z may be getters: for something that moves */ this.markers.push(m); m.remove = () => { const i = this.markers.indexOf(m); if (i >= 0) this.markers.splice(i, 1); }; return m; },
  // ---- screen ----
  async fade(to, secs = .5) { this.fadeTo = to; this.fadeK = 1 / Math.max(.05, secs); await this.wait(secs + .05); },
  runFade(dt) { const target = 1 - (this.fadeTo || 0); if (this.fadeV !== target) { const d = dt * (this.fadeK || 2); this.fadeV = this.fadeV < target ? Math.min(target, this.fadeV + d) : Math.max(target, this.fadeV - d); this.gfx.canvas; } },
  // black out, do something, come back
  async cut(fn, secs = .35) { const f = this.frozen; this.frozen = true; await this.fade(1, secs); await fn(); this.cutLight = true; await this.wait(.12); await this.fade(0, secs * 1.3); this.frozen = f; },
  // ---- plug-ins ----
  // an activity: { id, init(game), offer(player, add), update(dt, controls), late(dt) }
  // home: it belongs to spots of the first city and rests while you are in another one
  use(A) { this.activities[A.id] = A; A.init?.(this); const rests = () => A.home && this.travel?.away; let bad = 0; const safe = f => { if (rests()) return; try { f(); } catch (e) { if (bad++ < 3) console.error('activity ' + A.id + ': ' + (e.stack || e)); } }; /* one activity that fails must not stop the game */ if (A.offer) this.actions.offer((P, add) => safe(() => A.offer(P, add, this))); if (A.update || A.late) this.systems.push({ update: (dt, o) => safe(() => A.update?.(dt, o, this)), late: dt => safe(() => A.late?.(dt, this)) }); return A; },
  // hold the player for an activity: they stand still and the activity gets the controls until you call the returned function
  hold(update, o = {}) { const P = this.player, m = { update, ...o }; P.mode = m; P.v = 0; return () => { if (P.mode === m) P.mode = null; }; },
  // a panel on top of the game; html is a string or element, returns the element. close with game.closePanel()
  panel(name, el) { return this.ui.panel(name, el); }, closePanel() { this.ui.closePanel(); },
};
export const install = C => { const D = Object.getOwnPropertyDescriptors(API); for (const k in D) Object.defineProperty(C.prototype, k, D[k]); };
