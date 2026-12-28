// The walls of a big office house whose floors are furnished one by one (content/places/bengaluru/towers.js, content/places/seoul/samsung.js): those of a technology park (offices.js), its way in,
// the names on it and the head of the stairs on the roof. A place calls this from its look.build and says in look.campus which houses it is for.
//   yield* walled(T, b, M, G, o, en, H, seed)   T: the town, b: the house of the map, M and G: its meshes, o: the block, en: its way in (entrances.js), with more ways in en.more, H: how high the walls are; returns true
import { Face, L } from '../engine/mesher.js';
import { clamp } from '../engine/util.js';
import { office, clockwise, sides } from './offices.js';
import { entrance, coreFor, hut } from './entrances.js';
// that piece of the ground floor where a door is is left out by office() and drawn by entrance()
export function* walled(T, b, M, G, o, en, H, seed) {
  const p = clockwise(b.p), own = en?.own /* one of several with a door of their own */, l = en ? [en, ...(en.more || [])] : [], q = yield* office({ M, G }, p, H, { seed, door: en?.lot.own ? -1 : en?.i, open: l.map(e => ({ side: e.i, x0: e.a, x1: e.b })), ...own?.look, ...(!own && en?.lot.own?.look) }); yield;
  for (const e of l) { const a = p[e.i * 2], z = p[e.i * 2 + 1], d = [e.F.rx, e.F.rz, e.F.nx, e.F.nz], F = new Face(M, G, a, z, d, e.F.w); entrance(o, F, new Face(o.MF, o.GF, a, z, d, e.F.w), e, { h: q.gh - .55, wall: [L.cladding, q.T[1]], place: T.place }); if (e.lot.levels.at(-1).roof) hut(M, e.lot, coreFor(e), [L.cladding, q.T[0]]); if (e.own || e.lot.own?.over) lettered(o, e, F, H, p); yield; } return true;
}
// what is written on such a tower: its name over the door, the companies high up on the walls that belong to it
function lettered(o, e, F, H, p) {
  const put = (F, x, y, w, h, z, s) => (o.signs ??= []).push([{ lit: .5, font: 'round', ...s, w, h }, [F.at(x - w / 2, y, z), F.at(x + w / 2, y, z), F.at(x + w / 2, y + h, z), F.at(x - w / 2, y + h, z)], [F.nx, F.nz], { d: .1 }]), t = e.own || e.lot.own;
  put(F, e.u, e.y + 3.75, 7, .72, 3.1, { text: t.over, colours: ['#e9e6de', '#23404c'], max: 1024 }); for (const s of t.beside || []) put(F, e.u + s.x, e.y + (s.y ?? 3.4), s.w, s.h, .5, s);
  for (const s of t.signs || []) { const q = sides(p).filter(q => q.w > 13).map(q => { const u = clamp((s.at[0] - q.x) * q.rx + (s.at[1] - q.z) * q.rz, s.w / 2 + .5, q.w - s.w / 2 - .5); return [Math.hypot(q.x + q.rx * u - s.at[0], q.z + q.rz * u - s.at[1]), q, u]; }).sort((a, b) => a[0] - b[0])[0]; if (!q) continue; const [, g, u] = q; put(new Face(null, null, g.x, g.z, [g.rx, g.rz, -g.rz, g.rx], g.w), u, H - s.h - .45 - (s.down || 0), s.w, s.h, .62, s); }
}
