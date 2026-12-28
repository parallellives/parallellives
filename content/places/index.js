// The places in the world. tiles: where the map is; hours: how far its clocks are ahead of Miami Beach; load: everything else about it, fetched when somebody goes there; lines: what people say there, where it differs from the first city (src/life/lines.js); spots: its pins and named houses, so that the search of the map knows them from everywhere.
export const HOME = 'miami';
export const PLACES = {
  miami: { id: 'miami', name: 'Miami Beach', country: 'United States', code: 'MIA', hours: 0 },
  seoul: { id: 'seoul', name: 'Seoul', country: 'South Korea', code: 'ICN', hours: 14, tiles: 'assets/places/seoul/', load: () => import('./seoul.js'), lines: () => import('./seoul/lines.js'), spots: () => import('./seoul/spots.js') },
  bengaluru: { id: 'bengaluru', name: 'Bengaluru', country: 'India', code: 'BLR', hours: 10.5, left: true, tiles: 'assets/places/bengaluru/', load: () => import('./bengaluru.js'), lines: () => import('./bengaluru/lines.js'), spots: () => import('./bengaluru/spots.js') },
  island: { id: 'island', name: 'Tansy Island', country: 'Tansy Island', code: 'TSY', hours: 0, tiles: 'assets/places/island/', load: () => import('./island.js') },
};
