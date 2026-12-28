// The airports: where the middle of the terminal's front is, which way it looks, how far behind it the runway lies (metres), and what is written on it.
// board: what the big boards of the other airports call it, if not by the name of its city. al: what else people call it, for the search of the map. words: what the signs say in the language of the place, English is added. gates: where the planes stand, across the front.
export const AIRPORTS = {
  miami: { x: -470, z: -40, n: [1, 0], runway: 350, code: 'MBI', name: ['Miami Beach International'], words: {}, land: { x0: -884, x1: -402, z0: -742, z1: 662 }, road: { z: -40, half: 6.2 } },
  // Terminal 1 with its four runways, where they are in reality. kind: a building of its own (src/world/incheon.js); hall: half its width, its depth, its height; strips: the runways, measured from the front of the terminal like u and v in airport.js, [u, v from, v to, name at the near end, name at the far end]; use: the one the planes take
  seoul: { kind: 'incheon', x: -46476, z: 13028, n: [.57756, .81635], hall: [90, 60, 16], lot: false, strips: [[-1033, -14, 3980, '34R', '16L'], [-1448, -16, 3730, '34L', '16R'], [1451, -12, 3731, '33R', '15L'], [1038, -6, 3729, '33L', '15R']], use: 0, code: 'ICN', board: 'Seoul Incheon', name: ['Incheon International Airport', '인천국제공항'], al: 'Incheon Airport|Incheon Airport Terminal 1|Seoul Airport|인천공항', words: { tickets: '항공권', departures: '출발', arrivals: '도착', gate: '탑승구', gates: '탑승구', cafe: '커피', kiosk: '편의점', info: '안내' } },
  bengaluru: { x: 13122, z: -25195, n: [-1, 0], runway: 360, lot: false, code: 'BLR', name: ['Kempegowda International Airport', 'ಕೆಂಪೇಗೌಡ ಅಂತಾರಾಷ್ಟ್ರೀಯ ವಿಮಾನ ನಿಲ್ದಾಣ'], words: { tickets: 'ಟಿಕೆಟ್', departures: 'ನಿರ್ಗಮನ', arrivals: 'ಆಗಮನ', gate: 'ಗೇಟ್', gates: 'ಗೇಟ್', cafe: 'ಕಾಫಿ', kiosk: 'ಅಂಗಡಿ', info: 'ಮಾಹಿತಿ' } },
};
// further airports of a place. Planes from abroad land at the one above; you can fly off from either
export const MORE = {
  seoul: [
    // Terminal 2: back to back with the first, 2.6 km behind it, on the same runways. two: no runways and no tower of its own; lane: how far its taxiway reaches; strips: the runway its planes take, from the crossing where they get onto it
    { kind: 'incheon', two: true, x: -47987.5, z: 10900.2, n: [-.57756, -.81635], hall: [90, 60, 16], lot: false, lane: [-936, 921], strips: [[-1043, -74, 2616]], use: 0, code: 'ICN', name: ['Incheon Airport Terminal 2', '인천공항 제2여객터미널'], rows: [['C', 'Crane Airlines', '#1d4f8a'], ['D', 'Hanok Air', '#8a5a2f'], ['G', 'Blue Lagoon', '#1d8a9a'], ['H', 'Northern Star', '#3a3f5a']], words: { tickets: '항공권', departures: '출발', arrivals: '도착', gate: '탑승구', gates: '탑승구', cafe: '커피', kiosk: '편의점', info: '안내' } },
    { x: -15371, z: 753, n: [Math.SQRT1_2, -Math.SQRT1_2], runway: 360, code: 'GMP', name: ['Gimpo Airport', '김포공항'], words: { tickets: '항공권', departures: '출발', arrivals: '도착', gate: '탑승구', gates: '탑승구', cafe: '커피', kiosk: '편의점', info: '안내' } }],
};
export const airportsOf = place => AIRPORTS[place] ? [AIRPORTS[place], ...(MORE[place] || [])] : [];
export const AIRLINE = { name: 'Heron Air', code: 'HA', colour: '#0f5c6e' };
// what a seat costs in dollars, and how long the real flight takes (only for the talk at the counter)
export const FLIGHTS = { 'miami-seoul': [90, 'sixteen hours'], 'miami-bengaluru': [80, 'twenty hours'], 'seoul-bengaluru': [60, 'eight hours'] };
export const fare = (a, b) => FLIGHTS[a + '-' + b] || FLIGHTS[b + '-' + a] || [70, 'a few hours'];
