import { Game } from './game.js';
import { front, el } from './front.js';
import { own } from './life/own.js';
import { startAt } from '../content/starts.js';
const $ = id => document.getElementById(id), title = $('title'), G = window.City = new Game($('view')), still = location.hash.includes('still');
addEventListener('pointerdown', e => { if (e.pointerType === 'touch') G.input?.device('touch'); }, true);
// the start page for one player: go on where you stopped, or a new life. Resolves when the city can be loaded
function begin() {
  const box = $('login'), S = G.save, kept = !!(S.get('pos') || S.get('place') || S.get('av')); let page = null;
  return new Promise(ok => {
    const start = () => { box.hidden = true; ok(); }, doors = () => { page?.close(); page = null; title.querySelector('.front').hidden = false; const b = [...(kept ? [el('button', { type: 'button', className: 'ok', on: { click: start } }, 'Continue')] : []), el('button', { type: 'button', className: kept ? 'alt' : 'ok', on: { click: e => fresh(e.currentTarget) } }, 'I’m new here')]; box.replaceChildren(el('div', { className: 'door' }, b)); };
    // a new life takes the place of the old one; the settings stay
    const fresh = async b => { b.disabled = true; const { creator } = await import('./ui/creator.js').catch(e => { b.disabled = false; throw e; }); title.querySelector('.front').hidden = true; page = creator(title, { warn: kept ? 'This takes the place of the life you have saved.' : '', back: doors, done: o => { S.wipe(); for (const [k, v] of Object.entries({ cast2: 1, av: own(o.look), bag: o.bag, ...startAt(o.start) })) S.set(k, v); S.write(); page.close(); page = null; title.querySelector('.front').hidden = false; start(); } }); };
    doors();
  });
}
(async () => {
  const c = document.createElement('canvas').getContext('webgl2'); if (!c) { $('loading').hidden = false; throw new Error('This game needs WebGL 2, which this browser or device does not offer.'); } c.getExtension('WEBGL_lose_context')?.loseContext();
  if (!still) { front(title); await begin(); } $('loading').hidden = false; const say = (s, f) => { G.prog = [s, f]; G.menu.progress(s, f); };
  await G.arrive(say); G.ready = true;
  if (still) { G.begun = true; G.noAutoPause = true; title.remove(); return; }
  G.begun = false; G.loop(); await G.menu.ready(); G.begun = true; G.audio.unlock(); G.input.grab();
  if (!G.save.get('told2')) { G.save.set('told2', 1); G.ui.hint(G.input.dev === 'touch' ? 'Left thumb walks, right thumb looks. The red button hits or fires.' : 'WASD to walk, Shift to run. Left click hits or fires, right click aims. Hold Q for weapons. F takes any car near you.', 12); }
})().catch(e => { G.err = e.stack || String(e); console.error(e); G.menu.error(e.message.startsWith('This game') ? e.message : 'The city could not be loaded. Reload the page to try again.'); });
