// How much room each object takes up. Put a model in the city or in a room by name and this is what people bump into.
// Round ones: { r, h }. Boxes: [middle x, middle z, half width, half depth, height], several if need be; they turn with the object.
// Metres, measured from the foot of the model. Whatever is not in this list you walk straight through: grass, flowers, bushes, rugs.
// Tables, sofas, shelves and counters get theirs from k.solid() in the room that places them.
export const SHAPES = {
  tree_big: { r: .42, h: 5 }, tree_blossom: { r: .17, h: 5 }, tree_pine: { r: .30, h: 5 }, tree_plane_a: { r: .26, h: 5 }, tree_plane_b: { r: .22, h: 5 }, tree_plane_c: { r: .20, h: 5 }, tree_young: { r: .08, h: 4 }, palm_royal: { r: .27, h: 5 }, palm_coco: { r: .2, h: 5 }, areca: { r: .26, h: 1 },
  lamp: { r: .13, h: 5 }, lamp_old: { r: .14, h: 4 }, parasol: { r: .06, h: 2.6 }, hedge: [[0, 0, 1.3, .5, 1.45]], planter: [[0, 0, .52, .52, .8]],
  bench: [[0, 0, .88, .30, .8]], chalkboard: [[0, 0, .31, .22, 1.1]], bike_rack: [[0, 0, .78, .44, .85]], food_cart: [[.10, 0, 1.24, .49, 2.2]], crate: [[0, 0, .30, .21, .4]],
  tram_stop: [[0, -.66, 2.03, .06, 2.4], [-1.95, -.02, .09, .65, 2.4], [.15, -.38, 1.38, .26, .5], [1.93, -.02, .06, .64, 2.4]],
  cafe_table: { r: .30, h: .8 }, cafe_chair: { r: .20, h: .47 }, desk_chair: { r: .24, h: .5 }, bar_stool: { r: .18, h: .75 }, plant_pot: { r: .21, h: .55 }, floor_lamp: { r: .16, h: 1.6 }, guitar: [[0, 0, .19, .08, 1]], mirror: [[0, 0, .31, .05, 1.7]], mannequin: [[0, 0, .26, .15, 1.8]], cone: { r: .13, h: .5 },
};
// light enough to be sent flying by a car
export const LIGHT = new Set(['cafe_table', 'cafe_chair', 'chalkboard', 'plant_pot', 'crate', 'cone']);
// calls put(solid) for every part of one object
export function solidsOf(name, x, y, z, a, s, put) { const B = SHAPES[name]; if (!B) return; if (B.r) return void put({ cx: x, cz: z, r: B.r * s, h: y + B.h * s }); const cs = Math.cos(a), sn = Math.sin(a); for (const [u, v, w, d, h] of B) put({ cx: x + (u * cs + v * sn) * s, cz: z + (v * cs - u * sn) * s, w: w * s, d: d * s, a, h: y + h * s }); }
