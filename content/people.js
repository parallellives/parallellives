// The cast. Each entry is one body the game can use for passers-by, shop staff or you.
//  g: which set of motion clips (f or m); hair: has a separate hair texture; tags: where they turn up; tint: clothes may be recoloured
//  label: how the wardrobe describes the outfit. To add a body: convert it with tools/people/avatar.py and add a line.
const P = (g, hair, tags, label, tint = 1) => ({ g, hair, tags: tags.split(' '), label, tint });
export const PEOPLE = {
  f01: P('f', 1, 'casual', 'Pink shirt and jeans'), f02: P('f', 1, 'casual office', 'White blouse, denim skirt'), f03: P('f', 1, 'casual night', 'Violet top, black trousers'), f05: P('f', 1, 'casual', 'Blush jacket and jeans'),
  f07: P('f', 1, 'casual', 'Brown jacket and boots'), f08: P('f', 1, 'casual', 'Grey tee and jeans'), f09: P('f', 1, 'casual office', 'Long tweed jacket'),
  f12: P('f', 1, 'casual night', 'Dark hoodie and shorts'), f13: P('f', 1, 'casual', 'Grey blouse and jeans'), f14: P('f', 1, 'office casual', 'Light blazer'), f17: P('f', 1, 'casual', 'Green top, light jeans'),
  fb1: P('f', 1, 'office', 'Black trouser suit', 0), fb2: P('f', 1, 'office', 'Burgundy blazer', 0), fs2: P('f', 1, 'sport', 'Running clothes'), fc1: P('f', 0, 'staff', 'Chef’s whites', 0),
  m01: P('m', 1, 'casual', 'Pale shirt and shorts'), m02: P('m', 1, 'casual', 'Cream jumper'), m03: P('m', 1, 'casual old', 'Grey jacket, red shirt'), m04: P('m', 1, 'casual night', 'Dark hooded jacket'), m06: P('m', 1, 'casual', 'Red jumper and jeans'),
  m07: P('m', 1, 'casual', 'Grey cardigan and jeans'), m09: P('m', 1, 'casual night', 'Black tee and jeans'), m12: P('m', 0, 'casual', 'Denim jacket'), m13: P('m', 0, 'casual old', 'Argyle vest'), m15: P('m', 0, 'casual', 'White kurta and cap', 0),
  m17: P('m', 0, 'casual sport night', 'Blue track top'), m18: P('m', 0, 'casual night', 'Grey hoodie'), mb2: P('m', 1, 'office', 'Navy suit', 0), mb5: P('m', 0, 'office', 'Charcoal suit, violet tie', 0), mb6: P('m', 0, 'office casual', 'White shirt, black trousers', 0),
  m11: P('m', 0, 'casual', 'Dark shirt and jeans'), mp6: P('m', 0, 'staff', 'Police uniform', 0), mp2: P('m', 1, 'staff', 'Tactical police', 0),
  mc7: P('m', 0, 'work', 'Orange hi-vis', 0), md1: P('m', 0, 'work casual', 'Red checked shirt', 0), ms4: P('m', 0, 'sport', 'Running vest and shorts'),
};
export const NAMES = {
  f: 'Amara Beatriz Carmen Dilnoza Esme Farida Greta Hana Ines Jaya Keiko Leila Maren Nadia Oona Priya Quinn Rosa Saoirse Thandi Uma Vera Wren Ximena Yara Zuzana Noor Ilse Tamsin Odile Marisol Freya'.split(' '),
  m: 'Aldo Bashir Cyrus Dmitri Emeka Farouk Gus Hiro Idris Jonah Kwame Lorenzo Mateo Nikolai Omar Pavel Rafael Samir Tomas Umar Viktor Wes Yusuf Zane Arjun Bram Colm Desmond Eitan Felix Ivo Rohan'.split(' '),
};
