// The metro of Bengaluru: words on the signs, colours of the stations, the card, what the train says, advertisements (all of them invented). Used by src/play/metro.js.
export const full = s => s.n;
const list = l => l.length < 2 ? l[0] : l.slice(0, -1).join(', ') + ' and ' + l.at(-1);
export default {
  full, in: 1, fonts: ['kn'], name: 'Namma Metro', rate: 85, sign: '₹',
  card: { name: ['ದಾರಿ ಕಾರ್ಡ್', 'Daari Card'], price: 50, top: [100, 200, 500, 1000] }, fare: { base: 10, near: 2, step: 2, more: 10, most: 90 }, // rupees for the first 2 km, then for every 2 km more
  looks: [['#ece6da', 0, '#c7bfb0', '#d8d0c0'], ['#e6e8e4', 0, '#b9bab4', '#c4cbc6'], ['#efe4d0', 0, '#c4b196', '#c98f5a']], seat: '#b9bec2', light: [1, .97, .92],
  w: { out: ['ಹೊರಹೋಗುವ ದಾರಿ', 'Exit'], no: n => 'ದ್ವಾರ ' + n, to: 'ಕಡೆಗೆ', tracks: 'ರೈಲುಗಳು', map: 'ಮೆಟ್ರೋ ನಕ್ಷೆ', buy: ['ಹೊಸ ಕಾರ್ಡ್', 'New card'], top: ['ಹಣ ತುಂಬಿಸಿ', 'Top up'], here: 'Place your card here', drinks: ['Cold drinks', 'Tea and coffee'] },
  say: {
    next: (s, change) => [`ಮುಂದಿನ ನಿಲ್ದಾಣ ${s.n[0]}. ಬಾಗಿಲುಗಳು ಎಡಕ್ಕೆ ತೆರೆಯುತ್ತವೆ.`, `The next station is ${s.n[1]}. The doors will open on the left.${change.length ? ` Change here for the ${list(change.map(l => l.n[1]))}.` : ''}`],
    end: s => [`ಇದು ಕೊನೆಯ ನಿಲ್ದಾಣ, ${s.n[0]}. ಧನ್ಯವಾದಗಳು.`, `This is ${s.n[1]}, the last station of this train. Please leave the train. Thank you.`],
    come: to => [`${to[0]} ಕಡೆಗೆ ಹೋಗುವ ರೈಲು ಬರುತ್ತಿದೆ.`, `The train to ${to[1]} is arriving. Please stand behind the yellow line.`],
    doors: ['ಬಾಗಿಲುಗಳು ಮುಚ್ಚುತ್ತಿವೆ.', 'The doors are closing.'],
    led: (a, b, to, w) => a <= 0 ? [['Now boarding', '#7ee06a']] : a < 12 ? [['Train arriving', '#ffb43a']] : [[to, '#ffb43a'], [Math.max(1, Math.round(a / 10)) * 10 + ' s', '#7ee06a', .3, 1]], soon: ['ಮುಂದೆ', 'Next'], here: ['ನಿಲ್ದಾಣ', 'This station'], swap: 'Change for',
  },
  shops: [{ name: 'ದಿನಸಿ ಡಬ್ಬಿ', sub: 'Snacks', colours: ['#1d5d7a', '#ffffff', '#ffd23a'], sells: [['Masala peanuts', 20, 'bun', 'crunch'], ['Cold badam milk', 40, 'cup', 'sip'], ['Water', 20, 'cup', 'sip']] }, { name: 'ಬಿಸಿ ಕಾಫಿ', sub: 'Filter coffee', colours: ['#6a2f1a', '#fff3dc', '#ffd890'], food: 1, sells: [['Filter coffee', 25, 'cup', 'sip'], ['Vegetable puff', 30, 'bun', 'crunch'], ['Banana bun', 25, 'bun', 'crunch']] }],
  drinks: [['Mango drink', 25], ['Hot tea', 20]],
  ads: [
    { c: ['#5a2f1c', '#fff3dc', '#f0b84a', '#8a5030'], pic: 'cup', t: ['ಬಿಸಿ ಬಿಸಿ', 'ಫಿಲ್ಟರ್ ಕಾಫಿ'], s: 'Strong, hot and home by nine', by: 'Kaapi Mane' },
    { c: ['#134a6b', '#ffffff', '#ffe08a', '#5aa9b8'], pic: 'sea', t: ['Two days,', 'one long beach'], s: 'Overnight buses to the coast every Friday', by: 'Karavali Rides' },
    { c: ['#f4efe2', '#22324a', '#c8452f', '#e6d6b4'], pic: 'book', t: ['ಪರೀಕ್ಷೆಗೆ', 'ಸಿದ್ಧರಾಗಿ'], s: 'Evening batches near you. First class free', by: 'Aarambha Classes' },
    { c: ['#4a2a7a', '#ffffff', '#ffd06a', '#7a4aa0'], pic: 'phone', t: ['Rent paid', 'in ten seconds'], s: 'One app for rent, power and water', by: 'Hana Pay' },
    { c: ['#c2571a', '#fff6e4', '#ffe08a', '#e08a3a'], pic: 'bowl', t: ['Lunch from', 'home, hot'], s: 'Home cooks in your street, from 90 rupees', by: 'Oota Dabbi' },
    { c: ['#1a2238', '#f4f1e6', '#ff9f4a', '#40305a'], pic: 'city', t: ['ನಮ್ಮ ಊರು,', 'ನಮ್ಮ ಮೆಟ್ರೋ'], s: 'Leave the car at home on Mondays', by: 'Greener Mondays' },
  ],
};
