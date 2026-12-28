// What players can choose for their own character. The pieces themselves are in assets/people/mix, made by tools/people/cities/pieces.py; to add a hair style or clothes: a line there, a line here.
// Skin is chosen by its colour alone and never gets a name.
export const FROM = [['us', 'American'], ['in', 'Indian'], ['kr', 'Korean']], SEX = [['f', 'Woman'], ['m', 'Man']];
// Kinds of faces: what the bones do (src/life/shape.js: [outwards, up, forwards, reach] in millimetres at places of the face; wide, long: shares of the whole) and which of the five
// skins of the origin goes with it. Their pictures: assets/people/mix/<sex>_<origin>_t.webp
export const FACES = [
  { name: 'Oval', skin: 0 },
  { name: 'Round', skin: 2, wide: .06, long: -.09, hollow: [5, 0, 4, 20], jaw: [4, 3, 0, 22], angle: [4, 2, 0, 22], chin: [0, 3, -3, 16], bone: [2, -1, 2, 17], bridge: [0, 0, -3, 12], tip: [0, 2, -1, 10], wing: [2, 0, 0, 8], lower: [0, 0, 1.5, 8] },
  { name: 'Square', skin: 1, wide: .02, angle: [8, -5, 0, 20], jaw: [8, -2, 2, 20], ment: [6, -2, 2, 12], chin: [0, -2, 4, 13], brow: [0, -2, 4, 14], nasion: [0, 0, 2, 9], bridge: [0, 0, 3, 10], wing: [2, 0, 0, 8], hollow: [1, 0, -1, 14] },
  { name: 'Long', skin: 3, wide: -.06, long: .13, hollow: [-4, 0, -4, 18], angle: [-2, 0, 0, 20], bridge: [0, 1, 4, 12], tip: [0, -3, 3, 10], base: [0, -2, 1, 8], nasion: [0, 0, 3, 10], wing: [-1, 0, 0, 7], fore: [0, 4, 0, 32], upper: [0, 0, -1, 7] },
  { name: 'Pointed', skin: 0, bone: [6, 2, 3, 17], temple: [4, 0, 0, 24], angle: [-6, 3, -1, 30], jaw: [-7, 2, 0, 26], hollow: [-2, 0, -1, 22], ment: [-4, 0, 0, 11], chin: [0, -5, 4, 11], tip: [0, 4, 1, 8], base: [0, 2, 0, 7], wing: [-2, 0, 0, 7], outer: [1.5, 2.5, 0, 9], upper: [0, 1, 2, 7], lower: [0, -1, 2, 7] },
  { name: 'Heavy', skin: 4, wide: .08, jaw: [6, -5, 0, 26], hollow: [4, -3, 3, 20], angle: [5, -4, 0, 24], chin: [0, 1, 1, 18], throat: [0, -4, 5, 17], tip: [0, -3, 4, 11], wing: [4, 0, 1, 9], bridge: [0, 0, 2, 11], brow: [0, -2, 3, 13], lid: [0, -1, 0, 8], lower: [0, -1, 2, 8] },
];
// what a player can change by hand, each from -1 to 1
export const SHAPE = [
  ['width', 'Width', { wide: .07 }], ['length', 'Length', { long: .11 }], ['jaw', 'Jaw', { angle: [7, -2, 0, 20], jaw: [6, 0, 0, 20], ment: [3, 0, 0, 11] }], ['chin', 'Chin', { chin: [0, -7, 8, 14], ment: [0, -4, 3, 13] }], ['cheeks', 'Cheeks', { bone: [4, 1, 3, 15], hollow: [4, 0, 4, 17] }],
  ['nose', 'Nose length', { tip: [0, -4, 7, 11], bridge: [0, 0, 5, 12], base: [0, -3, 3, 9] }], ['nostrils', 'Nose width', { wing: [6, 0, 0, 10], tip: [0, 0, -1, 9] }], ['eyes', 'Eyes', { lid: [0, 2.6, 0, 7], under: [0, -1.6, 0, 7], outer: [2.5, .5, 0, 9] }], ['lips', 'Lips', { upper: [0, 1.8, 4, 8], lower: [0, -2, 4, 9], corner: [1.5, 0, 0, 9] }],
];
export const BEARD = [['', 'None'], ['stubble', 'Stubble'], ['moustache', 'Moustache'], ['goatee', 'Goatee'], ['short', 'Short beard'], ['full', 'Full beard']]; // men only; in the colour of the hair
export const TONES = ['#f7dccb', '#f1cdb4', '#e8bb9b', '#deab88', '#d29a74', '#c48962', '#b27650', '#9d6440', '#875233', '#6f4129', '#573221', '#43261a', '#321c14', '#24140f'];
export const HAIRCOL = ['#15110f', '#2a1c15', '#452c1d', '#6b4529', '#94653b', '#c19a5f', '#e2cc9a', '#7c2f1a', '#a8481f', '#8d8c8a', '#d9d8d4', '#2f4f8a', '#8a3a6e'];
export const HAIR = {
  f: [['long', 'Long'], ['wavy', 'Swept back'], ['layers', 'Layers'], ['fringe', 'Side fringe'], ['bob', 'Bob'], ['pixie', 'Pixie'], ['tail', 'Ponytail'], ['tailfringe', 'Ponytail and fringe'], ['bun', 'Low bun'], ['topbun', 'Top bun'], ['curls', 'Long curls'], ['afro', 'Afro']],
  m: [['short', 'Short'], ['buzz', 'Buzz cut'], ['quiff', 'Quiff'], ['spiky', 'Brushed up'], ['side', 'Side fringe'], ['full', 'Full'], ['back', 'Swept back'], ['wavy', 'Wavy'], ['tail', 'Ponytail'], ['afro', 'Afro'], ['locks', 'Locks'], ['bald', 'Shaved']],
};
// the colours clothes can be dyed in; the first is: as they are
export const DYE = ['', '#e9e6df', '#8f9499', '#26282c', '#24365c', '#3f74a8', '#2f7f7a', '#3f6b3c', '#a9a24a', '#d29a2e', '#c4572a', '#a92b2f', '#c9788c', '#6b4a8c', '#7a5638'];
export const WEAR = {
  f: [['top', 'T-shirt and jeans'], ['tee', 'Patterned top and skirt'], ['vest', 'Waistcoat and jeans'], ['shirt', 'Shirt and jeans'], ['jumper', 'Jumper and skirt'], ['blazer', 'Blazer and jeans'], ['leather', 'Jacket and boots'], ['hoodie', 'Hoodie and shorts'], ['strap', 'Strappy top and shorts'], ['sport', 'Sports'], ['suit', 'Suit'], ['coat', 'Long coat'], ['dress', 'Dress and boots'], ['kurti', 'Kurti'], ['salwar', 'Salwar kameez'], ['sari', 'Sari'], ['hanbok', 'Hanbok']],
  m: [['tee', 'T-shirt and jeans'], ['polo', 'Polo and shorts'], ['shirt', 'Shirt and jeans'], ['henley', 'Long sleeves'], ['jumper', 'Jumper'], ['argyle', 'Argyle jumper'], ['hoodie', 'Hoodie'], ['denim', 'Denim jacket'], ['track', 'Track top'], ['cardigan', 'Jacket and jeans'], ['sport', 'Sports'], ['office', 'Office shirt'], ['suit', 'Suit'], ['coat', 'Long coat'], ['padded', 'Padded coat'], ['chinos', 'Polo and chinos'], ['kurta', 'Kurta'], ['hanbok', 'Hanbok']],
};
// who stands there when somebody makes a new character
export const START = { from: 'in', sex: 'm', face: 0, shape: {}, beard: 'stubble', tone: 6, hair: 'short', haircol: 0, wear: 'tee', top: 0, low: 0 };
