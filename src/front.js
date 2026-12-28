// The start page: a white column with the name of the game and the way in (#login in online.html, the buttons of src/main.js for one player), beside it a photo column for each city.
// The photos and the words change slowly. Everybody can read this file, also without the passkey: nothing from the game in here.
import { TOWNS, FIRST } from '../content/towns.js';
export const el = (tag, o = {}, ...kids) => { const e = document.createElement(tag), { on, style, ...r } = o; Object.assign(e, r); if (style) e.style.cssText = style; for (const k in on || {}) e.addEventListener(k, on[k]); e.append(...kids.flat().filter(k => k != null)); return e; };
export const photo = spot => `assets/ui/start/${spot}.webp`;
// a box in which one picture melts into the next
const melt = () => { const l = [el('i'), el('i')], box = el('div', { className: 'melt' }, l); let k = 0; box.show = u => { k ^= 1; l[k].style.backgroundImage = `url(${u})`; l[k].classList.add('on'); l[k ^ 1].classList.remove('on'); }; return box; };
/** fills .front in the title: say is the line that tells about the photo. Goes on until the title is gone; it stands still while hidden, and for those who want no movement */
export function front(title, every = 6000) {
  const box = title.querySelector('.front'), say = title.querySelector('.say'), at = TOWNS.findIndex(t => t.id === FIRST), order = [...TOWNS.slice(at), ...TOWNS.slice(0, at)], round = TOWNS[0].spots.flatMap((_, i) => order.map(t => [t, t.spots[i]]));
  const cols = new Map(TOWNS.map(t => { const m = melt(), p = el('p'); box.append(el('section', { className: 'city' }, m, p)); return [t.id, s => { m.show(photo(s[0])); p.replaceChildren(el('b', {}, t.name), el('span', {}, s[1])); }]; }));
  const show = ([t, s]) => { cols.get(t.id)(s); say.replaceChildren(el('b', {}, `${s[1]}, ${t.name}`), s[2]); }; for (const t of TOWNS) cols.get(t.id)(t.spots.at(-1)); show(round[0]); if (matchMedia('(prefers-reduced-motion:reduce)').matches) return;
  let i = 0; const next = async () => { if (!title.isConnected) return; if (!box.hidden && !document.hidden) { const q = round[(i + 1) % round.length], im = new Image(); im.src = photo(q[1][0]); if (await im.decode().then(() => 1, () => 0)) show(q); i++; } setTimeout(next, every); }; setTimeout(next, every);
}
