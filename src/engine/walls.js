// The colours of the outside walls of map cities (sRGB). The glass shader draws the wall around small windows itself and picks from the same list by number, so new
// colours go at the end; it holds 64 at most. Which place uses which: look.walls in content/places, or LOOK in src/world/town.js.
export const WALLS = [0x9a4a38, 0x7d3f31, 0xcdbb9d, 0xb9ac98, 0xdcd8cf, 0xa58f78, 0xe6e2d8, 0xd6d3cb, 0xe0d6c4, 0xb4b6b6, 0xcfcdc7, 0x8e9296, 0xa89c8c, 0xffffff, 0xffffff, 0xffffff,
  // painted plaster, from 16: off-white, cream, pale yellow, mustard, peach, salmon, terracotta, pale green
  0xefebe1, 0xebe0c6, 0xead9a0, 0xd4ad5e, 0xe8c6a6, 0xd7a48f, 0xc08258, 0xcbd6b4,
  // from 24: mint, pale blue, dusty blue, lavender, beige, warm grey, white after some monsoons, dark red
  0xb9d3c3, 0xb3cbd8, 0x8fabc0, 0xc8becf, 0xcdc2b0, 0xb5aea3, 0xd9d6cc, 0x84443f,
  // from 32: bare concrete, pink, olive, white, brown, sea green
  0xa8a59d, 0xe5c3c0, 0xa9a37c, 0xf4f2ec, 0x9b7a5e, 0x7fa6a0];
