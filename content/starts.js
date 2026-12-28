// Where a new life can begin: the places of content/towns.js, each with [x, z, the way you look] in the metres of its city (content/places).
import { TOWNS } from './towns.js';
const AT = {
  pier: [50, 172, 0], beach: [-84, 189, 1.25], oldtown: [-58, 5, -1.571], park: [-38.5, -79.5, 1.7],
  bagmane: [10727, -1262, 2.2], mg: [1291.3, -419.7, -1.81], krmarket: [-2062, 680, 1.05], vidhana: [-335.4, -792.8, -2.34],
  gangnam: [4410.7, 7376.5, 1.94], hongdae: [-4913, 1387, -.5], bukchon: [410.4, -1830, 3.12], gwanghwamun: [-87, -703, 3.1416],
};
export const STARTS = TOWNS.map(t => ({ ...t, spots: t.spots.map(s => [...s, AT[s[0]]]) }));
/** what a new saved game begins with. n: a number of their own, so that players who begin at the same place do not stand in each other. Null for a place there is none of */
export function startAt(id, n = 0) {
  for (const t of STARTS) for (const [k, , , [x, z, yaw]] of t.spots) if (k === id) { const a = n * 2.4, r = n ? .8 + n % 10 * .09 : 0, at = [x + Math.cos(a) * r, z + Math.sin(a) * r, yaw].map(v => Math.round(v * 100) / 100); return t.id === 'miami' ? { pos: at } : { place: [t.id, ...at] }; }
  return null;
}
