// What is said at the airport and on board. A place may say it in its own language (FLIGHT in content/places/<id>/lines.js); the captain speaks English everywhere.
// {to}: where you are flying, {n}: how many tickets, {long}: how long it takes. Each sentence is recorded by itself (tools/voices), so keep names and numbers in short sentences of their own.
export const FLIGHT = {
  hello: ['Good to see you. Where would you like to go today?', 'Hi there. Where are we flying today?', 'Welcome to Heron Air. Where to?'],
  bye: ['Gate 1, on the right behind me. Boarding is open. Have a good flight!', 'There you go. Gate 1, just follow the signs. Enjoy the flight!'],
  none: ['No problem. The board shows today’s flights.', 'All right. We’re here if you change your mind.'],
  again: 'You already have a ticket to {to}. Shall I change it?', card: 'That card didn’t go through, I’m afraid. Come back any time.', sold: '{n} to {to}. It’s about {long}, but it will feel shorter.',
  gate: '{to}? Straight down the bridge, please. Sit anywhere you like.', need: 'You need a ticket to board. The counters are just over there, in the middle of the hall.',
  names: {}, long: {}, count: ['One ticket', '2 tickets', '3 tickets', '4 tickets', '5 tickets', '6 tickets', '7 tickets', '8 tickets', '9 tickets', '10 tickets'], // names, long: how the place says the other places' names and 'sixteen hours'
};
const HOUR = ['midnight', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'noon', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven'];
/** the time as one says it: 14.6 → 'half past two in the afternoon' */
export const about = h => { const q = Math.round(h * 2) / 2 % 24, H = Math.floor(q), half = q % 1 ? 'half past ' : ''; return half + (half && H === 12 ? 'twelve' : HOUR[H]) + (H === 0 || H === 12 && !half ? '' : H < 12 ? ' in the morning' : H < 18 ? ' in the afternoon' : H < 22 ? ' in the evening' : ' at night'); };
export const CAPTAIN = {
  welcome: (h, to) => `Good ${h < 12 ? 'morning' : h < 18 ? 'afternoon' : 'evening'}, this is your captain. Welcome aboard Heron Air to ${to}. Please fasten your seat belts.`,
  up: ['We’ve reached our cruising height. Sit back and enjoy the view.', 'That was the climb. It’s calm up here, so lean back for a while.'],
  down: (to, h, temp) => `We’re about to land in ${to}. It’s about ${about(h)} here. Outside it’s ${temp} ${temp === 1 ? 'degree' : 'degrees'}.`,
};
