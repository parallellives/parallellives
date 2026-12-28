// The way across: where the island lies as seen from Miami Beach, where at sea one place becomes the other, and what is moored at Calder Pier. All in metres; x east, z south.
export const FROM_CITY = { x: 10, z: 1500 }; // a point (x, z) of the island is (x + 10, z + 1500) in the city's numbers
export const LINE = 755; // on this line between the two the place changes, counted in the city's numbers
export const toCity = (x, z) => [x + FROM_CITY.x, z + FROM_CITY.z], toIsland = (x, z) => [x - FROM_CITY.x, z - FROM_CITY.z];
const E = Math.PI / 2;
// the pontoon on the west side of Calder Pier: a landing, a way down, a jetty with four fingers; boats: [kind, x, z, which way, colour]
export const HARBOUR = {
  decks: [{ k: 'wood', a: [39.7, 262.4], b: [39.7, 258.2], w: 2.6, y: .14 }, { k: 'ramp', a: [39.7, 258.3], b: [39.7, 247.8], w: 1.5, y: [.14, -1.45] }, { k: 'float', a: [38.9, 249.2], b: [38.9, 215], w: 3, y: -1.45 }, ...[246, 238, 230, 222].map(z => ({ k: 'float', a: [37.4, z], b: [29.6, z], w: .9, y: -1.45 }))],
  boats: [['motorboat', 33.2, 243.9, E, 0x1f4e79], ['motorboat', 33.2, 240.2, E, 0xa8322a], ['motorboat', 33.2, 235.9, E, 0xe9e4d6], ['motorboat', 33.2, 232.2, E, 0x2f6f5a], ['jetski', 35.4, 228.6, E, 0xe0a020], ['jetski', 35.4, 226.9, E, 0x2f8fbf], ['jetski', 35.4, 225.2, E, 0xc8433a]],
  limit: { x0: -1050, x1: 950, z0: -640, z1: 1000 },
};
// The ferries: two of them, always at opposite ends, both follow the clock everybody shares, so nobody has to send where they are.
export const FERRY = {
  fare: 4, dock: 55, // dollars; seconds at the pier
  ships: [{ kind: 'ferry', name: 'Marigold', c: 0xd98a1e }, { kind: 'ferry2', name: 'Samphire', c: 0x2f7d68 }],
  a: { x: 63.4, z: 239.5, to: 'Tansy Island', at: 'Calder Pier' }, b: { x: 83.1 + FROM_CITY.x, z: -112 + FROM_CITY.z, to: 'Miami Beach', at: 'the Ferry Pier' }, // the middle of the ship at the pier; at both ends she lies with the bow to the land and her left side to the pier
  astern: 62, turn: [10, 26], v: 14, lane: 22, // how far she backs out, when she turns round, how fast she is, how far to the right of the middle she keeps
};
