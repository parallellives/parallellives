// The underground of Seoul: words on the signs, colours of the stations, the card, what the train says, advertisements (all of them invented). Used by src/play/metro.js.
const last = w => { const c = w.charCodeAt(w.length - 1) - 0xac00; return c >= 0 && c < 11172 ? c % 28 : 0; }; // the final consonant of a word: it decides which particle follows
const ro = w => w + ([0, 8].includes(last(w)) ? '로' : '으로');
export const full = s => [s.n[0].endsWith('역') ? s.n[0] : s.n[0] + '역', s.n[1]];
const dot = t => t.endsWith('.') ? t : t + '.';
export default {
  full, fonts: ['ko'], name: 'Seoul Subway', rate: 1400, sign: '₩',
  card: { name: ['온길카드', 'Ongil Card'], price: 3000, top: [5000, 10000, 20000, 50000] }, fare: { base: 1550, near: 10, step: 5, more: 100 }, // won for the first 10 km, then for every 5 km more
  // walls, stripe (0: the colour of the line), floor, columns
  looks: [['#e4e1d6', 0, '#b9b5aa', '#d2cfc4'], ['#d9dde0', 0, '#a9adb0', '#c0c6ca'], ['#e6dccb', 0, '#bdb2a2', '#c9a27c'], ['#dfe5e0', 0, '#b2b6b0', '#9fb3a6'], ['#ebe8e2', 0, '#9c9a96', '#8c8f94'], ['#dcd6cf', 0, '#c2bcb2', '#a8675a']],
  seat: '#3b7f96', light: [1, .96, .89],
  w: { out: ['나가는 곳', 'Exit'], no: n => n + '번 출구', to: '방면', tracks: '타는 곳', map: '지하철 노선도', buy: ['카드 사기', 'New card'], top: ['충전하기', 'Top up'], here: '카드를 여기에 · card here', drinks: ['시원한 음료', '따뜻한 음료'] },
  say: {
    next: (s, change) => [`이번 역은 ${s.n[0]}, ${full(s)[0]}입니다. 내리실 문은 왼쪽입니다.${change.length ? ` ${ro(change.map(l => l.n[0]).join(', '))} 갈아타실 분은 이번 역에서 내리시기 바랍니다.` : ''}`, `This stop is ${dot(s.n[1])} The doors are on your left.${change.length ? ` Change here for ${list(change.map(l => l.n[1]))}.` : ''}`],
    end: s => [`이번 역은 이 열차의 종착역인 ${full(s)[0]}입니다. 안녕히 가십시오.`, `This is ${s.n[1]}, the last stop of this train. Thank you, and goodbye.`],
    come: to => [`${to[0]} 방면으로 가는 열차가 들어오고 있습니다. 한 걸음 물러서 주세요.`, `A train for ${to[1]} is approaching. Please step back.`],
    doors: ['출입문이 닫힙니다.', 'The doors are closing.'],
    led: (a, b, to, w, ko) => a <= 0 ? [[ko ? '지금 타세요' : 'Doors open', '#7ee06a']] : a < 12 ? [[ko ? '열차가 들어옵니다' : 'Train arriving', '#ffb43a']] : [[ko ? to + ' 방면' : 'to ' + to, '#ffb43a'], [Math.max(1, Math.round(a / 10)) * 10 + (ko ? '초' : ' s'), '#7ee06a', .3, 1]], soon: ['다음 역', 'Next'], here: ['이번 역', 'This stop'], swap: '갈아타는 곳',
  },
  shops: [{ name: '하루편의점', sub: '24h', colours: ['#1f6f54', '#ffffff', '#ffd23a'], sells: [['Triangle kimbap', 1400, 'bun', 'crunch'], ['Banana milk', 1700, 'cup', 'sip'], ['Warm canned coffee', 1500, 'cup', 'sip']] }, { name: '할머니 호두과자', sub: 'Walnut cakes', colours: ['#8a3b22', '#fff3dc', '#ffd890'], food: 1, sells: [['Six warm walnut cakes', 3000, 'bun', 'crunch'], ['Red bean bun', 2000, 'bun', 'crunch'], ['Sweet rice drink', 2500, 'cup', 'sip']] }],
  drinks: [['Iced barley tea', 1200], ['Hot canned coffee', 1300]],
  ads: [
    { c: ['#5a3422', '#fff6e6', '#f0b84a', '#8a5636'], pic: 'cup', t: ['오늘도 한 잔,', '천천히'], s: 'Slow mornings, from 3,900 won a cup', by: '느린커피' },
    { c: ['#1f7fa6', '#ffffff', '#ffe08a', '#7cc4d8'], pic: 'sea', t: ['제주의 봄은', '벌써 왔습니다'], s: 'Spring is already here. Jeju from 39,000 won', by: '바람길여행' },
    { c: ['#f4efe2', '#22324a', '#c8452f', '#e2d8c0'], pic: 'book', t: ['혼자 하지 마세요.', '같이 합시다'], s: 'Evening classes: English, Chinese, accounting', by: '새벽별학원' },
    { c: ['#2b2f6b', '#ffffff', '#7fd6ff', '#4b3f9a'], pic: 'phone', t: ['통신비 반값,', '통화는 그대로'], s: 'Half the phone bill. The same calls', by: '별빛모바일' },
    { c: ['#a8321f', '#fff2df', '#ffcf5a', '#d0573a'], pic: 'bowl', t: ['오늘 저녁은', '김치찌개?'], s: 'Kimchi stew for two, ready in ten minutes', by: '순이네밥상' },
    { c: ['#141d33', '#f4f1e6', '#ff9f4a', '#3a3358'], pic: 'city', t: ['금요일 밤,', '한강에서 만나요'], s: 'Night walks along the river, every Friday at eight', by: '한강밤산책' },
    { c: ['#3f8a5e', '#ffffff', '#ffe9a8', '#77b37c'], pic: 'dog', t: ['산책 가자는 말,', '들으셨죠?'], s: 'Shelter dogs are waiting for a walk with you', by: '우리동네 산책모임' },
  ],
  // the middle of the Han on its way through the city, metres
  river: [[19600, -750], [16200, -1200], [12100, 2300], [10050, 4640], [7600, 4420], [6980, 3860], [5040, 3230], [3760, 3400], [3100, 4360], [1600, 5690], [270, 6360], [-1710, 5420], [-2860, 4640], [-3700, 3640], [-4670, 2970], [-6430, 2420], [-7760, 1480], [-10230, -410], [-13900, -2300], [-16600, -4300]],
};
const list = l => l.length < 2 ? l[0] : l.slice(0, -1).join(', ') + ' and ' + l.at(-1);
