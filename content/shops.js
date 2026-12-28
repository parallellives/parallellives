// Shops on the streets: name, what it sells, sign colour, letter colour, lettering (0-7, see LETTERING).
// Add a line and it turns up somewhere in town, and you can walk in: content/stock.js says what it sells and who runs it, content/stores.js what it looks like. The last ones belong to the walk-in places in map.js.
export const LETTERING = ['700 1px Playfair Display', '400 1px DM Serif Display', '400 1px Pacifico', '700 1px Archivo', '600 1px Oswald', '400 1px Bungee', '400 1px Lobster', '600 1px Josefin Sans'];
export const SHOPS = [
  ['Marrow & Rye', 'bakery', '#2f3b34', '#f3e6c8', 0], ['Pell Street Books', 'books', '#7a2f28', '#f7ead2', 1], ['Fern & Fig', 'florist', '#e9e2d0', '#2e4a35', 2], ['Harbour Pharmacy', 'pharmacy', '#f4f6f5', '#1d7a4f', 3], ['Sable Barbers', 'barber', '#16181b', '#e8e3d6', 4], ['Noodle Thief', 'noodles', '#b3261e', '#fff3da', 5],
  ['Pizza Otto', 'pizza', '#1f4e3d', '#ffe9c7', 6], ['Groove Yard', 'records', '#2a2340', '#ffb347', 5], ['Hask Hardware', 'hardware', '#c98a1b', '#1b1a17', 3], ['Calder Savings', 'bank', '#1d2f45', '#e9eef4', 1], ['Clear Day Optics', 'optician', '#f1f1ee', '#22384a', 7], ['Suds', 'laundrette', '#4a90a8', '#ffffff', 6],
  ['Tin Robot Toys', 'toys', '#e0a21c', '#7a1f1f', 5], ['Spoke & Chain', 'bikes', '#20242a', '#9fd3c7', 3], ['Quill', 'stationery', '#efe7d8', '#3b2f2a', 2], ['Fix My Phone', 'repairs', '#1666a8', '#ffffff', 3], ['Ames & Daughter Tailors', 'tailor', '#22262e', '#d9c9a3', 1], ['Blank Wall Gallery', 'gallery', '#fafaf7', '#141414', 7],
  ['Cork & Barrel', 'wine', '#4b1626', '#ecd9b8', 1], ['Leaf House Tea', 'tea', '#39543f', '#f1ead6', 2], ['The Cheese Room', 'cheese', '#f0c84b', '#3a2a10', 0], ['Butcher Brandt', 'butcher', '#8c1f1f', '#ffffff', 4], ['Second Spring Vintage', 'vintage', '#d98f8f', '#3a1f26', 2], ['Ink & Anchor', 'tattoo', '#141517', '#d94a3a', 4],
  ['Kofi’s Kitchen', 'restaurant', '#d9611e', '#fff4e0', 6], ['Saffron Table', 'restaurant', '#7c2d12', '#ffd27a', 1], ['Blue Door Bistro', 'restaurant', '#21456b', '#f5efe0', 2], ['Taquería Lupe', 'tacos', '#0f7a6c', '#ffe066', 5], ['Little Hanoi', 'noodles', '#c0392b', '#ffe9a8', 6], ['Golden Wok', 'takeaway', '#a81818', '#ffd34d', 5],
  ['Corner Print', 'print', '#e8452c', '#ffffff', 3], ['Paw Parlour', 'pets', '#7fb7be', '#1f2d3a', 6], ['Glow Nails', 'salon', '#f4c9d6', '#6b2140', 2], ['North Star Travel', 'travel', '#12355b', '#ffd166', 3], ['Rise Yoga', 'studio', '#e6ded1', '#5a6b4e', 7], ['Iron House Gym', 'gym', '#111214', '#f2c230', 4],
  ['Lumen Lighting', 'lighting', '#2a2a2c', '#ffe0a3', 7], ['Miami Beach Post Office', 'post', '#b01e24', '#ffffff', 3], ['Sole Trader', 'shoes', '#e4d8c4', '#2b2119', 4], ['Olive & Ash', 'homeware', '#59604f', '#f0eadb', 7], ['Night Owl Mart', 'convenience', '#1a7d4b', '#ffffff', 5], ['Kaya Hair', 'salon', '#c7b299', '#2a1c14', 2],
  ['Union Bank', 'bank', '#0d4f4a', '#ffffff', 7], ['Sugar Rush', 'sweets', '#ef7fa2', '#ffffff', 6], ['Meridian Dental', 'dentist', '#eaf3f5', '#19647e', 7], ['Pan & Pestle', 'cookware', '#3c3a36', '#f0b67f', 0], ['Tidewater Fish', 'fishmonger', '#1c4f6e', '#e8f4f8', 4], ['Juno Jewels', 'jeweller', '#1b1b22', '#d8b26e', 1],
  ['Stag & Rifle', 'hunting', '#3a4a2f', '#e9dcb4', 0], ['Second Wind Sports', 'sports', '#e2571f', '#ffffff', 4],
  ['The Long Pour', 'cafe', '#26332d', '#f0dfbd', 0], ['Oda’s Corner', 'grocer', '#1f6b43', '#fff6d8', 6], ['Thread & Tide', 'clothes', '#ece7dc', '#1f2a36', 1], ['Token', 'arcade', '#150f2b', '#ff4fd8', 5], ['The Low Room', 'club', '#0e0d12', '#ff5a3c', 4], ['Skydeck', 'deck', '#10202e', '#ffffff', 7],
];
// kinds of shop that office and tower districts prefer
export const CITY_KINDS = ['pharmacy', 'bank', 'optician', 'repairs', 'restaurant', 'travel', 'gym', 'salon', 'dentist', 'takeaway', 'gallery'];
// kinds that put tables out on the pavement
export const TERRACE_KINDS = ['bakery', 'pizza', 'restaurant', 'noodles', 'tacos', 'tea', 'wine', 'cheese'];
// what is written on the shop behind a door: a line like those above. Doors of other places bring their own along: door.shop, with a small second line and a font after the lettering (src/world/fronts.js)
export const shopOf = d => d.shop || SHOPS[d.id];
export const shopIndex = name => SHOPS.findIndex(s => s[0] === name);
