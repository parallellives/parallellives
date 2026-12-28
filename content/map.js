// THE MAP. Change this file to grow or rearrange the city; everything else is generated from it.
//
//  avenues: roads running north-south, given by their x position in metres (west to east)
//  streets: roads running east-west, given by their z position in metres (north to south)
//  half:    half the road's width (5.6 = two lanes and parking, 7 = four lanes)
//  blocks:  one word per block, row by row. Add a street and a row here and the city gets a new row of blocks.
//           'park' twice in a row makes one large park and removes the road between them.
export const MAP = {
  avenues: [
    { x: -250, name: 'Westshore Road', half: 5.6 }, { x: -150, name: 'Tallow Street', half: 5.6 }, { x: -50, name: 'Lantern Street', half: 5.6 },
    { x: 50, name: 'Meridian Avenue', half: 7 }, { x: 150, name: 'Foundry Street', half: 5.6 }, { x: 250, name: 'Eastshore Road', half: 5.6 },
  ],
  streets: [
    { z: -220, name: 'Northgate', half: 5.6 }, { z: -130, name: 'Garden Row', half: 5.6 }, { z: -40, name: 'Orchard Street', half: 5.6 },
    { z: 50, name: 'Market Street', half: 7 }, { z: 140, name: 'Seafront Drive', half: 7 },
  ],
  blocks: [
    'row    row   mid     office  tower',
    'row    park  park    tower   tower',
    'old    old   centre  plaza   office',
    'old    old   centre  mid     loft',
  ],
  shore: 31,            // how far land goes on past the outer roads
  beach: 46,            // depth of the beach on the south side
  pier: { x: 50, half: 9, length: 112 },
  tram: { avenues: [-150, 50], streets: [-220, 140], stops: [[50, -77], [50, 5], [0, 140], [-100, 140], [-150, 86], [-150, 14], [-150, -175], [-80, -220]] },   // the loop the tram drives
};
// What each block word means: its name on the map, which building styles it uses, how tall, how the lots are laid out.
//  layout: ring (buildings round a yard), lanes (two rows with a pedestrian lane), towers, slabs, plaza, park
export const DISTRICTS = {
  row:    { name: 'Northside',       layout: 'ring',   styles: ['row', 'row', 'row', 'brick'],                       floors: [3, 4],   width: [7.4, 9],  depth: [11, 12.5], busy: .45 },
  old:    { name: 'Old Town',        layout: 'lanes',  styles: ['stucco', 'stucco', 'brick', 'stone', 'stucco'],     floors: [4, 6],   width: [10, 15],                      busy: 1,   lane: 7.2 },
  centre: { name: 'Market District', layout: 'ring',   styles: ['stone', 'brick', 'stone', 'concrete', 'stucco'],    floors: [5, 8],   width: [14, 20],  depth: [15, 18],   busy: 1.2 },
  mid:    { name: 'Garden Quarter',  layout: 'ring',   styles: ['modern', 'modern', 'concrete', 'brick'],            floors: [5, 9],   width: [18, 26],  depth: [15, 18],   busy: .7 },
  office: { name: 'Midtown',         layout: 'slabs',  styles: ['concrete', 'glass', 'stone', 'glass'],              floors: [9, 17],  width: [24, 34],                      busy: .9 },
  tower:  { name: 'Midtown',         layout: 'towers', styles: ['glass', 'glass', 'concrete', 'stone'],              floors: [16, 34],                                       busy: .9 },
  loft:   { name: 'The Foundry',     layout: 'ring',   styles: ['loft', 'loft', 'modern', 'brick'],                  floors: [4, 7],   width: [20, 28],  depth: [16, 20],   busy: .6 },
  plaza:  { name: 'Meridian Square', layout: 'plaza',  styles: ['glass', 'stone', 'glass'],                          floors: [10, 24],                                       busy: 1.5 },
  park:   { name: 'Calder Park',     layout: 'park',   styles: [], floors: [0, 0], busy: .8 },
};
// Places you can walk into. The nearest suitable building to `near` is used, and its street side `side` gets the entrance.
//  kind must have a room builder registered (see content/rooms.js); shop is the sign from content/shops.js
export const PLACES = [
  { kind: 'cafe',    name: 'The Long Pour',   shop: 'The Long Pour',  district: 'old',    near: [-66, 38],  side: 's', style: 'stucco' },
  { kind: 'grocer',  name: 'Oda’s Corner',    shop: 'Oda’s Corner',   district: 'centre', near: [-30, 58],  side: 'n', style: 'brick' },
  { kind: 'clothes', name: 'Thread & Tide',   shop: 'Thread & Tide',  district: 'centre', near: [10, 40],   side: 's', style: 'stone' },
  { kind: 'arcade',  name: 'Token',           shop: 'Token',          district: 'centre', near: [20, 60],   side: 'n', style: 'brick' },
  { kind: 'home',    name: 'Your place',                              district: 'old',    near: [-70, 60],  side: 'n', style: 'stucco', floors: 5, upstairs: true },
  { kind: 'club',    name: 'The Low Room',    shop: 'The Low Room',   district: 'loft',   near: [200, 60],  side: 'n', style: 'loft', upstairs: true },
  { kind: 'deck',    name: 'Skydeck',         shop: 'Skydeck',        district: 'tower',  near: [70, -60],  side: 's', style: 'glass', floors: 36, upstairs: true },
];
