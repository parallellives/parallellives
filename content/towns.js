// The cities a life can begin in, with a few places in each, as the start page shows them (photos: assets/ui/start/<spot>.webp). hours: clock ahead of GMT; spots: [id, name, a line about it].
// The start page is there before the passkey, so everybody can read this file: names only. Where the places are is in content/starts.js
export const TOWNS = [
  { id: 'miami', name: 'Miami Beach', hours: -5, spots: [['pier', 'The pier', 'The big wheel at the end of the boards'], ['beach', 'The beach', 'Warm sand, gulls and the sea'], ['oldtown', 'Old Town', 'Narrow lanes with small shops'], ['park', 'Calder Park', 'Lawns and trees below the towers']] },
  { id: 'bengaluru', name: 'Bengaluru', hours: 5.5, spots: [['bagmane', 'Bagmane Tech Park', 'Palms, office towers and autos at the gate'], ['mg', 'MG Road', 'Shops below the metro line'], ['krmarket', 'K.R. Market', 'Flowers, fruit and spices in heaps'], ['vidhana', 'Vidhana Soudha', 'The great stone house of the state']] },
  { id: 'seoul', name: 'Seoul', hours: 9, spots: [['gangnam', 'Gangnam', 'Lit signs, side streets and food till late'], ['hongdae', 'Hongdae', 'Music, clubs and singing rooms'], ['bukchon', 'Bukchon', 'Old houses with tiled roofs, quiet lanes'], ['gwanghwamun', 'Gwanghwamun', 'The great square before the palace']] },
];
export const FIRST = 'bengaluru'; // chosen until somebody chooses another one
