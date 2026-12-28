// The multiplayer page: the way in, in the white column of the start page (src/front.js), for players, and behind a small button for the admin. Both ask for the
// passkey first; then the same box asks for the username and the user password, or for the admin name and the admin password. All of it is only ever checked on the server. The game's own code comes from the server too, after the passkey.
import { Link } from './link.js';
import { front, el } from '../front.js';
const $ = id => document.getElementById(id), box = $('login'), link = new Link();
const input = (o = {}) => el('input', { type: 'password', required: true, autocomplete: 'off', spellcheck: false, maxLength: 64, ...o });
const keys = {}; let G = null, net = null, busy = null, over = false, page = null; // page: the one for a new life, while it is open
const say = t => { if (page) { page.say(t); return; } if (busy) { busy.err.textContent = t || ''; busy.go.disabled = false; if (t) busy.form.querySelector('input')?.focus(); } };
// a box with a heading, some fields and a button
function door(title, fields, label, send, extra) { const err = el('p', { className: 'bad', role: 'alert' }), go = el('button', { type: 'submit', className: 'ok' }, label), form = el('form', { className: 'door', on: { submit: e => { e.preventDefault(); busy = d; err.textContent = ''; go.disabled = true; send(); } } }, el('h2', {}, title), ...fields, err, el('div', { className: 'row' }, go, extra)), d = { form, err, go }; return d; }
// every page after the first one has a way back to it. It hangs up, so the server forgets how far this page had come
const leave = () => { link.close(); keys.pass = keys.user = keys.password = ''; busy = null; start(); };
const show = (d, back = leave, ...more) => { const e = d.form || d; if (back) e.prepend(el('button', { type: 'button', className: 'back', on: { click: back } }, 'Back')); box.replaceChildren(e, ...more); }, note = (t, again) => { shut(); $('login').replaceChildren(el('p', { className: 'plain', id: 'lost' }, t, again ? el('button', { type: 'button', on: { click: () => start() } }, 'Try again') : null)); };
const shut = () => { page?.close(); page = null; $('title').querySelector('.front').hidden = false; };
const ask = o => { if (!link.up) { note('The line to the server is down.', true); return; } link.send(o); };
function passkey(as) { const i = input({ name: 'passkey' }), d = door(as === 'user' ? 'Player' : 'Admin', [el('label', {}, 'Passkey', i)], 'Next', () => { keys.pass = i.value; ask({ a: 'pass', as, pass: i.value }); }); as === 'user' ? show(d, null, el('button', { type: 'button', className: 'adm', on: { click: () => passkey('admin') } }, 'Admin')) : show(d, first); i.focus({ preventScroll: true }); }
function first() { passkey('user'); }
const login = () => ({ a: 'login', user: keys.user, password: keys.password });
function known() {
  const i = input({ type: 'text', name: 'username' }), w = input({ name: 'password' }), d = door('Player', [el('label', {}, 'Username', i), el('label', {}, 'User password', w, el('small', {}, 'Both as you chose them with your character.'))], 'Play', () => { keys.user = i.value; keys.password = w.value; ask(login()); }, el('button', { type: 'button', className: 'alt', on: { click: fresh } }, 'I’m new here')); show(d); i.focus({ preventScroll: true }); }
// a new life: which city, and the character. The page for that is part of the game's code (src/ui/creator.js), so it is there only now, after the passkey
async function fresh(e) {
  const b = e?.currentTarget; if (b) { b.disabled = true; b.textContent = 'One moment'; } try {
    const [{ creator }] = await parts(['ui/creator.js']); if (!link.up || page) return; $('title').querySelector('.front').hidden = true; busy = null;
    page = creator($('title'), { names: true, back: () => { shut(); known(); }, backText: 'I have a username', done: o => { keys.user = o.user; keys.password = o.password; ask({ a: 'new', ...o }); } });
  } catch (e) { console.error(e); note('That page did not arrive.', true); }
}
function admin() { const i = input({ type: 'text', name: 'adminname' }), w = input({ name: 'adminpassword' }); show(door('Admin', [el('label', {}, 'Admin name', i), el('label', {}, 'Admin password', w)], 'Open', () => { ask({ a: 'admin', name: i.value, password: w.value }); })); i.focus({ preventScroll: true }); }
const when = t => new Date(t).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
function users(m) {
  const row = u => { let sure = false; const b = el('button', { type: 'button', className: 'del', ariaLabel: 'Delete ' + u.name, on: { click: () => { if (sure) { b.disabled = true; ask({ a: 'del', id: u.id }); return; } sure = true; b.textContent = 'Really delete?'; b.classList.add('sure'); setTimeout(() => { sure = false; b.textContent = 'Delete'; b.classList.remove('sure'); }, 4000); } } }, 'Delete'); return el('li', {}, el('div', {}, el('b', {}, u.name), el('span', {}, `Username ${u.user} · `, u.on ? el('span', { className: 'on' }, 'Playing now') : 'Last here ' + when(u.seen))), b); };
  const l = [...m.users].sort((a, b) => b.on - a.on || b.seen - a.seen), n = l.filter(u => u.on).length; show(el('div', { className: 'door wide' }, el('h2', {}, 'Players'), el('p', {}, l.length ? `${l.length} ${l.length === 1 ? 'character' : 'characters'}, ${n} of at most ${m.max} playing now. Deleting removes the character and everything saved with it.` : 'Nobody has made a character yet.'), el('ul', { className: 'people' }, ...l.map(row)))); }
link.on = m => {
  if (m.a === 'no') { if (cut.el && G) { stop(m.text); return; } say(m.text || 'That didn’t work.'); return; }
  if (m.a === 'pass') { if (m.code && !G) fetchCode(m); if (again.on) { link.send(login()); return; } m.as === 'admin' ? admin() : known(); return; }
  if (m.a === 'users') { users(m); return; }
  if (m.a === 'in') { if (net) { net.again(m); cut(); again.on = false; } else enter(m); return; }
  if (m.t === 'out') { stop(m.why); return; } net ? net.take(m) : early.push(m);
};
const early = [];
// The code is where the server is, under a pass this player got for the passkey. All of it is asked for while they are still typing their username.
let code = '';
function fetchCode(m) { code = link.web + '/code/' + m.code; for (const f of m.files || []) document.head.append(el('link', { rel: 'modulepreload', crossOrigin: 'anonymous', href: `${code}/${f}` })); }
// a file lost on the way would stay lost under the same address: so the next try has another one
async function parts(files = ['game.js', 'net/net.js', 'net/save.js', 'net/looks.js']) { for (let i = 0; ; i++) try { const at = code + (i ? '.' + i : '') + '/src/'; return await Promise.all(files.map(f => import(at + f))); } catch (e) { if (i >= 3) throw e; console.warn('The code did not all arrive, asking again:', e.message); await new Promise(r => setTimeout(r, 800 * (i + 1))); } }
// a message over everything
function cut(title, text, button, act) { cut.el?.remove(); cut.el = null; if (!title) return; document.exitPointerLock?.(); cut.el = el('div', { className: 'cut', role: 'alertdialog' }, el('div', {}, el('h2', {}, title), el('p', {}, text), button ? el('button', { type: 'button', on: { click: act } }, button) : null)); document.body.append(cut.el); cut.el.querySelector('button')?.focus(); }
function stop(why) { over = true; again.on = false; link.close(); cut('You’re out of the city', why || 'The server ended the game.', 'Back to the start', () => location.reload()); if (G) G.running = false; }
// the line broke: keep trying with the same keys
async function again() { if (again.on || over) return; again.on = true; cut('Connection lost', 'Trying to get back in. Your character is saved.'); for (let i = 0; i < 40 && !over; i++) { await new Promise(r => setTimeout(r, Math.min(8000, 1000 + i * 700))); if (await link.open()) { link.send({ a: 'pass', as: 'user', pass: keys.pass }); return; } } if (!over) stop('The server can’t be reached. It may be switched off.'); }
link.down = () => { if (over) return; if (G) { again.on = false; again(); } else note('The line to the server is down.', true); };
async function enter(m) {
  shut(); box.hidden = true; $('loading').hidden = false; const fail = e => { console.error(e); link.close(); over = true; $('title').classList.add('bad'); $('what').textContent = e.message?.startsWith('This game') ? e.message : 'The city could not be loaded. Reload the page to try again.'; };
  try {
    if (!document.createElement('canvas').getContext('webgl2')) throw new Error('This game needs WebGL 2, which this browser or device does not offer.'); const [{ Game }, { Net }, { NetSave }, { lookOf }] = await parts();
    const kept = m.save || {}; kept.bag ??= m.you.bag; /* the bag chosen with the character, until another one is picked in the settings */ const save = new NetSave(kept, lookOf(m.you), d => link.send({ t: 'save', d })); G = window.City = new Game($('view'), { save }); net = G.net = new Net(G, link, m, m.you); for (const q of early.splice(0)) net.take(q); addEventListener('pointerdown', e => { if (e.pointerType === 'touch') G.input?.device('touch'); }, true);
    await G.arrive((s, f) => G.menu.progress(s, f), () => net.begin()); G.ready = true; G.begun = false; G.loop(); await G.menu.ready(); G.begun = true; G.audio.unlock(); G.input.grab(); if (!G.save.get('told2')) { G.save.set('told2', 1); G.ui.hint(G.input.dev === 'touch' ? 'Left thumb walks, right thumb looks. The red button hits or fires.' : 'WASD to walk, Shift to run. Left click hits or fires, right click aims. Hold Q for weapons. F takes any car near you.', 12); }
  } catch (e) { G = null; fail(e); }
}
// A phone or a tablet: it is told so on the first screen, and nothing is loaded. A laptop with a touch screen has a mouse as well and goes on
const phone = () => navigator.userAgentData?.mobile || /Android|iPhone|iPad|iPod|Windows Phone|Mobile/i.test(navigator.userAgent) || /^Mac/.test(navigator.platform) && navigator.maxTouchPoints > 1 || matchMedia('(pointer: coarse)').matches && !matchMedia('(any-pointer: fine)').matches;
async function start() { box.hidden = false; note('Looking for the server'); over = false; if (await link.open()) first(); else note('The server is switched off right now.', true); }
if (phone()) box.replaceChildren(el('p', { className: 'plain only', role: 'status' }, el('b', {}, 'This game is playable only on a desktop.'), el('span', {}, 'Open this page on your computer to play.'))); else start();
front($('title'));
