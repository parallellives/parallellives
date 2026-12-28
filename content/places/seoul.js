// Seoul: what belongs to the city apart from its map. Fields: docs/places.md. Shop names: seoul/names.js, what people say: seoul/talk.js, pins on the map: seoul/spots.js, words and colours of the underground: seoul/metro.js
import { front } from '../../src/world/seoul/fronts.js';
import { shops } from './seoul/names.js';
import talk from './seoul/talk.js';
import { spots, finds } from './seoul/spots.js';
import { night, menus } from './seoul/night.js';
import * as songs from './seoul/songs.js';
import { sites, quarters, old, settle } from './seoul/sites.js';
import { insides } from './seoul/insides.js';
import { more } from './seoul/towers.js';
import { more as samsung, walls } from './seoul/samsung.js';
import { LINES } from './seoul/shuttles.js';
import { WAYS } from './seoul/ways.js';
import { sites as suwon, bays } from './seoul/suwon.js';
import { more as ajou, sites as campus } from './seoul/ajou.js';
import { sites as fortress } from './seoul/hwaseong.js';
import { walls as suiren } from './seoul/suiren.js';
import { home } from '../../src/world/hanok.js';
import { from } from '../cast.js';
const rgb = h => [h >> 16 & 255, h >> 8 & 255, h & 255].map(v => v / 255);
// cars: shares of what drives here (gearless are the scooters that bring food), two: which motorbikes stand parked at the kerb (none in Korea). Two cars of three are white, black or grey. Taxis are orange or silver, the better ones black. City buses: blue on the main roads, green in the quarters, now and then a red one that goes out of the city.
const TONES = { car: [0xf2f2f0, 0xf2f2f0, 0xf2f2f0, 0xe6e4de, 0x17181b, 0x17181b, 0x17181b, 0x54585d, 0x54585d, 0x8d9297, 0xc4c8cc, 0x1f3a5f, 0x7c1f24, 0x3f4a3c].map(rgb), taxi: [0xd9772a, 0xd9772a, 0xd9772a, 0xc6cacd, 0xc6cacd, 0x141518].map(rgb), bus: [0x2f5fb4, 0x2f5fb4, 0x2f5fb4, 0x4c9f38, 0x4c9f38, 0xc4322c].map(rgb), van: [0xf2f2f0, 0xf2f2f0, 0x8d9297, 0x17181b].map(rgb) };
// number plates: the letter stands where a Korean plate has it, but 카 is never given out, so none of these is anybody's
const NR = { sedan: '152카 3807', hatch: '38카 6142', suv: '264카 9015', van: '87카 2459', taxi: '서울 33카 1874', bus: '서울 74카 5290', motorbike: '서울 카 4163', cruiser: '서울 카 7025', scooter: '서울 카 2918', gearless: '서울 카 2918' };
const plates = k => NR[k] && { text: NR[k], bg: k === 'taxi' || k === 'bus' ? '#f2c22c' : '#f1f3f1', ink: '#15171a', font: '"Nanum Gothic Sign", "Malgun Gothic", sans-serif' };
// banners of the quarter, in steel frames at the kerb: [text, second line, ground, letters]
const BANNERS = [['우리 동네 벼룩시장 · 토요일 오전 10시', 'Neighbourhood flea market, Saturday 10 a.m.', '#ffffff', '#1f56a8'], ['어르신 무료 독감 예방접종', 'Free flu jabs for the elderly at the health centre', '#fff6c8', '#b3261e'], ['자전거 탈 때는 안전모를 씁시다', 'Wear a helmet when you cycle', '#ffffff', '#1f7a3c'], ['주민센터 요가 교실 수강생 모집', 'Yoga at the community centre: places free', '#eaf4ff', '#5a2a8a'], ['이웃과 함께하는 김치 나눔', 'Making kimchi together, for neighbours who live alone', '#ffffff', '#c62f22'], ['학교 앞에서는 천천히', 'Slow down near the school', '#ffd92e', '#1b1c1e'], ['작은 음악회 · 금요일 저녁 7시', 'A small concert, Friday 7 p.m., free entry', '#16325c', '#ffffff'], ['쓰레기는 밤 8시 이후에 내놓아 주세요', 'Please put rubbish out after 8 p.m.', '#ffffff', '#17181b']];
const boards = k => k === 'bus' && { board: 1, text: '472  신촌', font: '"Nanum Gothic Sign", "Malgun Gothic", sans-serif' };
export default {
  plates, boards,
  cars: { sedan: 27, suv: 21, hatch: 9, taxi: 17, van: 7, bus: 8, motorbike: 3, gearless: 5 }, two: [], tones: TONES,
  arrive: [4410.7, 7376.5, 1.94], lang: ['ko', 'en'], money: { sign: '₩', rate: 1400 }, traffic: 2.4, rush: 3, honk: .5, shops, talk, spots, finds, people: from('seoul'), crowd: 'assets/people/seoul/crowd.webp', night, menus, songs, sites: [...sites, ...suwon, ...campus, ...fortress], bays, quarters, old, settle, insides, shuttles: { LINES, WAYS }, more: [...more, ...samsung, ...ajou], arcades: [[1912, -437, 135], [-6279, 1066, 65, '포은로8길']], walls: true, hill: { '자하문로': ['자하문터널', 'Jahamun Tunnel'], '사직로': ['사직터널', 'Sajik Tunnel'], '성산로': ['금화터널', 'Geumhwa Tunnel'], '삼청로': ['삼청터널', 'Samcheong Tunnel'], '내부순환로': ['내부순환로 터널', 'Naebu Expressway Tunnel'], '녹사평대로': ['남산3호터널', 'Namsan Tunnel 3'], '녹사평대로58길': ['남산2호터널', 'Namsan Tunnel 2'], '삼일대로': ['남산1호터널', 'Namsan Tunnel 1'] } /* Namsan and the names of its tunnels: src/world/hill.js */, metro: () => import('./seoul/metro.js'),
  look: { oneway: 1, out: ['kconv'], banners: BANNERS, wires: { off: [[640, 290, 300], [-110, 180, 420], [-190, -560, 380], [-4560, 4960, 700], [7240, 6000, 420], [11000, 6040, 500]] }, /* poles and cables in the small streets; in these quarters they are under the ground: Myeong-dong, City Hall, Gwanghwamun, Yeouido, COEX, Jamsil */ build: function* (T, b, M, G, o, en) { return b.hanok ? yield* home(T, b, M, G, o, en) : b.sam || b.hotel || b.uni ? yield* walls(T, b, M, G, o, en) : b.suiren ? yield* suiren(T, b, M, G, o, en) : false; }, campus: b => !!(b.sam || b.hotel || b.uni), trees: ['tree_plane_a', 'tree_plane_b', 'tree_plane_c'], parkTrees: ['tree_pine', 'tree_plane_a', 'tree_plane_b', 'tree_blossom'], front, gap: 18, street: .7, parked: .2, bikes: .14, cars: ['sedan', 'sedan', 'suv', 'suv', 'hatch', 'van'] },
};
