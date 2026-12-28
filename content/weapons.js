// The weapons. Add an entry and it is in the game: on the mouse wheel, in the weapon wheel (hold Q) and on the number key of its group.
//  key: the number key; everything with the same key is one group. The order here is the order on the mouse wheel.
//  type: 'melee', 'gun' or 'throw'; model: assets/props/<model>.glb, hand at the origin, +Z forwards, +Y up (blades and clubs stand up in the fist); hands: 1 or 2
//  melee: chains are the rows of moves that follow each other, heavy, run and low the moves for a strong blow, out of a run and at somebody on the ground (MOVES, below)
//    dmg: how hard it hits; len: how far from the hand the part is that hits; kind: 'fist', 'club' or 'blade'; blood: how much of it; hit: the sound
//  guns: muzzle, left: where shots come out and where the other hand goes (metres, in the model); dmg per shot or per pellet
//    start: rounds you begin with; box: rounds in a pick-up; car: can be fired from the driver's window; sound and pitch
//    rate: seconds between shots; auto: keeps firing; mag: shots before reloading; spread and kick: how wild it is, in radians; scope: magnifications, on the mouse wheel while aiming
//  thrown: fuse in seconds, radius, stick: stays where it lands, fire: bursts into flames
export const WEAPONS = {
  fists: { key: 1, name: 'Fists', type: 'melee', kind: 'fist', dmg: 1, blood: .3, hit: 'punch', chains: [['jab', 'cross', 'hook', 'spin'], ['jab2', 'cross2', 'kick', 'tornado'], ['jab', 'jab2', 'cross', 'kick2'], ['cross2', 'jab2', 'hook', 'kick']], heavy: ['hook', 'spin', 'kick2'], run: 'boot', low: 'stomp' },
  knuckles: { key: 1, name: 'Brass knuckles', type: 'melee', kind: 'fist', model: 'knuckles', dmg: 1.6, blood: .8, hit: 'punch', chains: [['cross2', 'jab2', 'cross', 'hook'], ['jab', 'cross2', 'cross', 'kick2'], ['cross', 'jab', 'cross2', 'hook']], heavy: ['hook'], run: 'boot', low: 'stomp' },
  knife: { key: 2, name: 'Combat knife', type: 'melee', kind: 'blade', model: 'knife', dmg: 27, len: .17, blood: 1, hit: 'stab', chains: [['stab', 'cut', 'back', 'stab'], ['cut', 'back', 'stab', 'boot'], ['cut', 'stab', 'cut', 'back']], heavy: ['stab'], run: 'stab', low: 'stomp' },
  machete: { key: 2, name: 'Machete', type: 'melee', kind: 'blade', model: 'machete', dmg: 36, len: .38, blood: 1.3, hit: 'slice', chains: [['cut', 'back', 'hack'], ['hack', 'cut', 'back'], ['cut', 'back', 'cut', 'boot']], heavy: ['hack'], run: 'cut', low: 'hack' },
  katana: { key: 2, name: 'Katana', type: 'melee', kind: 'blade', model: 'katana', dmg: 47, len: .50, blood: 1.6, hit: 'slice', chains: [['rise', 'fall', 'whirl'], ['cut', 'back', 'rise', 'fall', 'whirl']], heavy: ['cleave', 'whirl'], run: 'thrust', low: 'hack' },
  bat: { key: 3, name: 'Baseball bat', type: 'melee', kind: 'club', model: 'bat', dmg: 34, len: .56, blood: .7, hit: 'whack', chains: [['swing', 'slam'], ['swing', 'swing', 'slam'], ['slam', 'swing', 'boot']], heavy: ['slam'], run: 'swing', low: 'slam' },
  crowbar: { key: 3, name: 'Crowbar', type: 'melee', kind: 'club', model: 'crowbar', dmg: 34, len: .42, blood: .9, hit: 'clang', chains: [['cut', 'back', 'hack'], ['hack', 'back', 'cut', 'boot']], heavy: ['hack'], run: 'cut', low: 'hack' },
  hammer: { key: 3, name: 'Claw hammer', type: 'melee', kind: 'club', model: 'hammer', dmg: 32, len: .23, blood: .9, hit: 'whack', chains: [['hack', 'cut', 'hack'], ['cut', 'back', 'hack', 'kick2']], heavy: ['hack'], run: 'hack', low: 'hack' },
  axe: { key: 3, name: 'Fire axe', type: 'melee', kind: 'blade', model: 'axe', dmg: 54, len: .46, blood: 1.6, hit: 'slice', chains: [['swing', 'cleave'], ['cleave', 'swing', 'boot']], heavy: ['cleave'], run: 'swing', low: 'cleave' },
  golf: { key: 3, name: 'Golf club', type: 'melee', kind: 'club', model: 'golf', dmg: 30, len: .84, blood: .7, hit: 'clang', chains: [['swing', 'swing', 'slam'], ['slam', 'swing']], heavy: ['slam'], run: 'swing', low: 'slam' },
  pistol: { key: 4, name: 'Pistol', type: 'gun', model: 'pistol', hands: 1, car: true, sound: 'gun1', dmg: 34, rate: .2, mag: 8, start: 96, spread: .008, kick: .014, range: 90, reload: 1.5, muzzle: [0, .047, .19], box: 48 },
  heavy: { key: 4, name: 'Heavy pistol', type: 'gun', model: 'heavy', hands: 1, car: true, sound: 'gun1', pitch: .78, dmg: 58, rate: .34, mag: 7, start: 56, spread: .008, kick: .030, range: 100, reload: 1.7, muzzle: [0, .086, .235], box: 28 },
  revolver: { key: 4, name: 'Revolver', type: 'gun', model: 'revolver', hands: 1, car: true, sound: 'gun5', pitch: 1.35, dmg: 82, rate: .52, mag: 6, start: 42, spread: .005, kick: .040, range: 110, reload: 2.4, brass: 0, force: .6, muzzle: [0, .086, .24], box: 18 },
  micro: { key: 5, name: 'Machine pistol', type: 'gun', model: 'micro', hands: 1, car: true, sound: 'gun2', pitch: 1.12, dmg: 17, rate: .058, auto: true, mag: 32, start: 256, spread: .032, kick: .009, range: 60, reload: 1.6, muzzle: [0, .078, .22], box: 128 },
  smg: { key: 5, name: 'Submachine gun', type: 'gun', model: 'smg', hands: 2, car: true, sound: 'gun2', dmg: 21, rate: .075, auto: true, mag: 30, start: 240, spread: .021, kick: .007, range: 80, reload: 1.9, muzzle: [0, .088, .44], left: [0, .05, .22], box: 120 },
  sawnoff: { key: 6, name: 'Sawn-off shotgun', type: 'gun', model: 'sawnoff', hands: 2, car: true, sound: 'gun4', pitch: 1.1, dmg: 16, pellets: 11, rate: .42, mag: 2, start: 40, spread: .10, kick: .065, range: 24, reload: 1.8, brass: 0, force: 1.2, muzzle: [0, .066, .335], left: [0, .010, .15], box: 16 },
  shotgun: { key: 6, name: 'Pump shotgun', type: 'gun', model: 'shotgun', hands: 2, sound: 'gun4', dmg: 17, pellets: 8, rate: .95, mag: 8, start: 40, spread: .05, kick: .05, range: 38, reload: 2.4, pump: true, force: 1, muzzle: [0, .062, .63], left: [0, .012, .25], box: 16 },
  combat: { key: 6, name: 'Combat shotgun', type: 'gun', model: 'combat', hands: 2, sound: 'gun4', pitch: 1.18, dmg: 13, pellets: 8, rate: .28, auto: true, mag: 10, start: 60, spread: .06, kick: .040, range: 34, reload: 2.3, force: .8, muzzle: [0, .090, .585], left: [0, .046, .22], box: 20 },
  assault: { key: 7, name: 'Assault rifle', type: 'gun', model: 'assault', hands: 2, sound: 'gun3', dmg: 31, rate: .1, auto: true, mag: 30, start: 210, spread: .012, kick: .010, range: 140, reload: 2.1, muzzle: [0, .099, .56], left: [0, .072, .23], box: 90 },
  carbine: { key: 7, name: 'Carbine', type: 'gun', model: 'carbine', hands: 2, sound: 'gun3', pitch: 1.14, dmg: 27, rate: .078, auto: true, mag: 30, start: 240, spread: .009, kick: .008, range: 150, reload: 1.8, muzzle: [0, .099, .605], left: [0, .070, .24], box: 90 },
  lmg: { key: 7, name: 'Light machine gun', type: 'gun', model: 'lmg', hands: 2, sound: 'gun3', pitch: .84, dmg: 34, rate: .088, auto: true, mag: 100, start: 400, spread: .022, kick: .012, range: 160, reload: 4, muzzle: [0, .100, .74], left: [0, .060, .225], box: 200 },
  rifle: { key: 8, name: 'Hunting rifle', type: 'gun', model: 'rifle', hands: 2, sound: 'gun5', dmg: 120, rate: 1.25, mag: 5, start: 30, spread: .001, kick: .045, range: 300, reload: 2.4, bolt: true, scope: [3, 5, 9], force: 1, muzzle: [0, .055, .935], left: [0, -.005, .24], box: 15 },
  launcher: { key: 9, name: 'Rocket launcher', type: 'gun', model: 'launcher', hands: 2, sound: 'launch', shell: 'rocket', dmg: 260, radius: 7.5, rate: 1.1, mag: 1, start: 10, spread: .004, kick: .05, range: 200, reload: 2.6, brass: 0, muzzle: [0, .118, .40], left: [0, .018, .215], box: 4 },
  grenade: { key: 0, name: 'Grenade', type: 'throw', model: 'grenade', mag: 1, start: 10, fuse: 2.1, radius: 7, dmg: 170, box: 5 },
  molotov: { key: 0, name: 'Petrol bomb', type: 'throw', model: 'molotov', mag: 1, start: 10, fire: 9, radius: 2.8, dmg: 22, box: 5 },
  pipebomb: { key: 0, name: 'Pipe bomb', type: 'throw', model: 'pipebomb', mag: 1, start: 8, fuse: 3.4, stick: true, radius: 6.5, dmg: 210, box: 4 },
};
export const SLOTS = Object.keys(WEAPONS);
export const GROUPS = [...new Set(SLOTS.map(k => WEAPONS[k].key))].map(key => ({ key, list: SLOTS.filter(k => WEAPONS[k].key === key) }));
// The moves of hand-to-hand fighting.
//  clip, t, rate: which motion, where to start in it, how fast; hit: when it lands (seconds on screen); next: when the following move may start
//  limb: what hits: 'L' or 'R' hand, 'footL', 'footR', or 'arm' for whatever is in the hand; at: where: 'head', 'chest', 'belly' or 'low' (somebody on the ground)
//  near: how much closer than the length of arm or blade they step (metres)
//  dmg: damage (with a weapon: part of what the weapon does); floor: chance to knock them off their feet; push: how far they go (metres a second); twist: which way it turns them
//  arc: hits everybody in front, not only one; then: a clip that brings the body upright again; heavy: breaks through a guard
export const MOVES = {
  jab: { clip: 'jab', t: .10, rate: 1.5, hit: .20, next: .34, limb: 'L', at: 'head', near: .1, dmg: 8, floor: .01, push: 1.0, twist: -.3 },
  jab2: { clip: 'jab2', t: .06, rate: 1.35, hit: .155, next: .31, limb: 'L', at: 'head', near: .1, dmg: 9, floor: .01, push: 1.1, twist: .2 },
  cross: { clip: 'cross', t: .06, rate: 1.35, hit: .20, next: .38, limb: 'R', at: 'chest', near: .02, dmg: 12, floor: .04, push: 1.7, twist: .35 },
  cross2: { clip: 'cross2', t: .10, rate: 1.3, hit: .19, next: .38, limb: 'R', at: 'head', near: .1, dmg: 13, floor: .06, push: 1.6, twist: .5 },
  hook: { clip: 'hook', t: 0, rate: .82, hit: .30, next: .54, limb: 'R', at: 'head', near: .14, dmg: 21, floor: .35, push: 2.4, twist: .9, heavy: 1, then: 'hook2' },
  kick: { clip: 'kick', t: .12, rate: 1.35, hit: .225, next: .56, limb: 'footL', at: 'belly', near: -.05, dmg: 16, floor: .12, push: 2.6, twist: 0 },
  kick2: { clip: 'kick2', t: .10, rate: 1.3, hit: .25, next: .60, limb: 'footR', at: 'chest', near: .05, dmg: 18, floor: .35, push: 3.4, twist: -.2, heavy: 1 },
  spin: { clip: 'spin', t: .10, rate: 1.35, hit: .26, next: .62, limb: 'footL', at: 'head', near: .10, dmg: 25, floor: .75, push: 2.8, twist: -1, heavy: 1 },
  tornado: { clip: 'kick3', t: .16, rate: 1.45, hit: .32, next: .70, limb: 'footL', at: 'head', near: .13, dmg: 28, floor: .9, push: 3.4, twist: 1, heavy: 1 },
  boot: { clip: 'boot', t: .42, rate: 1.75, hit: .235, next: .60, limb: 'footR', at: 'chest', near: .03, dmg: 21, floor: .9, push: 4.4, twist: 0, heavy: 1 },
  stomp: { clip: 'boot', t: .60, rate: 1.55, hit: .27, next: .58, limb: 'footR', at: 'low', dmg: 17, floor: 0, push: .6, twist: 0 },
  stab: { clip: 'stab', t: .22, rate: 1.5, hit: .185, next: .40, limb: 'arm', at: 'belly', dmg: 1.05, floor: .05, push: .7, twist: .1 },
  cut: { clip: 'slashes', t: .16, rate: 1.4, hit: .195, next: .40, limb: 'arm', at: 'chest', near: .06, dmg: .9, floor: .08, push: 1, twist: -.5, arc: 1 },
  back: { clip: 'slashes', t: .78, rate: 1.4, hit: .18, next: .46, limb: 'arm', at: 'chest', near: .04, dmg: .95, floor: .1, push: 1.1, twist: .5, arc: 1 },
  hack: { clip: 'chop', t: 0, rate: .95, hit: .20, next: .50, limb: 'arm', at: 'head', near: -.02, dmg: 1.25, floor: .4, push: 1.4, twist: .2, heavy: 1 },
  rise: { clip: 'slash', t: 0, rate: .95, hit: .262, next: .40, limb: 'arm', at: 'chest', near: 0, dmg: .9, floor: .1, push: 1.4, twist: .6, arc: 1 },
  fall: { clip: 'slashB', t: 0, rate: .95, hit: .282, next: .46, limb: 'arm', at: 'belly', near: .18, dmg: 1, floor: .2, push: 1.6, twist: -.6, arc: 1 },
  whirl: { clip: 'slashC', t: .30, rate: 1.15, hit: .32, next: .74, limb: 'arm', at: 'chest', near: .05, dmg: 1.4, floor: .8, push: 2.6, twist: -.9, arc: 1, heavy: 1 },
  thrust: { clip: 'thrust', t: .16, rate: 1.35, hit: .20, next: .52, limb: 'arm', at: 'belly', dmg: 1.2, floor: .3, push: 1.6, twist: 0, heavy: 1 },
  swing: { clip: 'swing', t: .20, rate: 1.7, hit: .235, next: .56, limb: 'arm', at: 'chest', dmg: 1, floor: .4, push: 2.8, twist: .9, arc: 1 },
  slam: { clip: 'slam', t: .34, rate: 1.75, hit: .206, next: .66, limb: 'arm', at: 'head', dmg: 1.35, floor: .85, push: 1.8, twist: .1, heavy: 1 },
  cleave: { clip: 'slam', t: .30, rate: 1.6, hit: .25, next: .72, limb: 'arm', at: 'head', near: .05, dmg: 1.4, floor: .85, push: 1.8, twist: .1, heavy: 1 },
};
