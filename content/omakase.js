// What the chefs of Sushi Suiren in Suwon serve (content/places/seoul/suiren.js), and what they say about it. content/activities/omakase.js does the rest.
// The order follows the pictures guests have taken of one evening: twenty things, from the steamed egg to the sorbet. Which fish it is changes with the season; the names here are what the pictures look like.
// Prices as on the listings of 2025 and 2026: lunch 80,000 won, dinner 140,000 won. What the drinks cost is made up.
const won = n => n / 1400;
// id, name, in Korean, look (src/world/sushi.js), what the chef says; at: 'plate' stands on the counter in front of you, the rest on the green tile; bites: in how many goes; hold: what you eat it with; verb: what it says on the key
const C = (id, name, ko, look, say, o = {}) => ({ id, name, ko, look, say, bites: 1, hold: 'chopsticks', ...o });
export const COURSES = [
  C('chawan', 'steamed egg with truffle', '트러플 차완무시', 's_chawan', ['트러플 올린 차완무시입니다. 속 편하게 시작하세요.', 'Steamed egg with truffle, to begin gently.'], { at: 'plate', bites: 3, hold: 'spoon', verb: 'Take a spoonful of the' }),
  C('fried', 'fried oyster', '굴튀김', 's_fried', ['겨울이라 굴튀김을 준비했습니다. 뜨거우니까 조심하세요.', 'It is winter, so there are fried oysters. Careful, they are hot.'], { bites: 2 }),
  C('silver', 'halfbeak sashimi', '학꽁치 사시미', 's_silver', ['학꽁치입니다. 쪽파랑 와사비를 조금 올려서 드세요.', 'Halfbeak. Try it with a little chive and wasabi.'], { at: 'plate', bites: 3 }),
  C('bream', 'sea bream', '도미', 's_bream', ['첫 점은 도미입니다. 간이 되어 있으니 그냥 드시면 됩니다.', 'The first piece is sea bream. It is seasoned already, just as it is.']),
  C('yellowtail', 'winter yellowtail', '방어', 's_yellowtail', ['방어입니다. 지금이 제일 기름질 때예요.', 'Yellowtail. This is the time of year when it is richest.']),
  C('flounder', 'flounder', '광어', 's_flounder', ['사흘 숙성한 광어입니다.', 'Flounder, aged for three days.']),
  C('seared', 'seared rosy seabass', '금태', 's_seared', ['껍질만 살짝 구운 금태입니다.', 'Rosy seabass, only the skin has seen the fire.']),
  C('aji', 'horse mackerel', '전갱이', 's_aji', ['전갱이입니다. 생강하고 쪽파를 올렸어요.', 'Horse mackerel, with ginger and chives.']),
  C('akami', 'tuna in soy', '참치 속살 간장절임', 's_akami', ['간장에 절인 참치 속살, 아카미 즈케입니다.', 'Lean tuna that has rested in soy sauce.']),
  C('otoro', 'fatty tuna', '참치 대뱃살', 's_otoro', ['참치 대뱃살입니다. 입에서 녹습니다.', 'Tuna belly. It melts by itself.']),
  C('engawa', 'flounder fin', '광어 지느러미', 's_engawa', ['광어 지느러미, 엔가와입니다.', 'The fin of the flounder. Take your time with it.']),
  C('grill', 'grilled tilefish', '옥돔구이', 's_grill', ['잠깐 쉬어 가시죠. 옥돔을 숯불에 구웠습니다.', 'A little break: tilefish from the charcoal.'], { at: 'plate', bites: 3 }),
  C('sardine', 'sardine', '정어리', 's_sardine', ['정어리입니다. 오늘 아침에 들어온 거예요.', 'Sardine. It came in this morning.']),
  C('shrimp', 'sweet shrimp', '단새우', 's_shrimp', ['단새우 세 마리를 한 점에 올렸습니다.', 'Three sweet shrimps on one piece.']),
  C('smoked', 'smoked Spanish mackerel', '훈연 삼치', 's_smoked', ['볏짚으로 훈연한 삼치입니다. 향을 먼저 맡아 보세요.', 'Spanish mackerel, smoked over straw. Smell it first.']),
  C('mackerel', 'cured mackerel', '고등어', 's_mackerel', ['초절임한 고등어입니다.', 'Mackerel, cured in vinegar.']),
  C('roll', 'tuna hand roll', '네기토로 김말이', 's_roll', ['손으로 받아서 바로 드세요. 김이 눅눅해지기 전에요.', 'From my hand to yours. Eat it before the seaweed goes soft.'], { bites: 2, hold: 'handroll', verb: 'Bite into the' }),
  C('anago', 'sea eel', '붕장어', 's_anago', ['붕장어, 아나고입니다. 소스를 두 번 발랐어요.', 'Sea eel, brushed with its sauce twice.'], { at: 'plate' }),
  C('gyoku', 'sweet egg', '교쿠', 's_gyoku', ['교쿠입니다. 새우하고 마를 갈아 넣은 계란이에요.', 'Gyoku: egg with shrimp and yam in it. It takes us an hour.']),
  C('sorbet', 'berry sorbet', '베리 소르베', 's_sorbet', ['마지막은 베리 소르베입니다.', 'And to finish, a berry sorbet.'], { at: 'plate', bites: 3, hold: 'spoon', verb: 'Take a spoonful of the' }),
].map((q, i) => ({ ...q, i }));
const pick = (...l) => l.map(id => COURSES.findIndex(q => q.id === id));
export const SETS = [
  { id: 'lunch', name: 'Lunch omakase', ko: '런치 오마카세', price: won(80000), l: pick('chawan', 'silver', 'bream', 'yellowtail', 'engawa', 'aji', 'akami', 'otoro', 'shrimp', 'mackerel', 'roll', 'anago', 'gyoku', 'sorbet') },
  { id: 'dinner', name: 'Dinner omakase', ko: '디너 오마카세', price: won(140000), l: COURSES.map(q => q.i) },
];
export const DRINKS = [
  { id: 'tea', name: 'Green tea', ko: '녹차', price: 0, look: 's_tea', hold: 'mug' }, { id: 'sake', name: 'Cold sake', ko: '사케', price: won(18000), look: 's_sake', hold: 'glass' }, { id: 'beer', name: 'Draught beer', ko: '생맥주', price: won(9000), look: 's_beer', hold: 'glass' }, { id: 'highball', name: 'Highball', ko: '하이볼', price: won(12000), look: 's_highball', hold: 'glass' }, { id: 'water', name: 'Sparkling water', ko: '탄산수', price: won(5000), look: 's_water', hold: 'glass' },
];
export const SAY = {
  hello: [['어서 오세요, 스시스이렌입니다. 편하게 앉으세요.', 'Welcome to Sushi Suiren. Please, make yourself comfortable.'], ['어서 오세요. 오늘은 어떤 코스로 준비해 드릴까요?', 'Welcome. Which course may we prepare for you today?']],
  again: [['또 와 주셨네요. 감사합니다.', 'You came back. Thank you.'], ['어서 오세요. 지난번 자리 그대로 비워 뒀습니다.', 'Welcome back. We kept your seat.']],
  begin: [['네, 하나씩 내어 드리겠습니다. 물수건 먼저 쓰세요.', 'Right. One thing after the other. The warm towel is for your hands.']], together: [['네, 두 분 속도에 맞춰 드릴게요.', 'Of course. We will serve you both at the same pace.']],
  drink: [['네, 바로 드릴게요.', 'Right away.']], end: [['오늘 준비한 건 여기까지입니다. 맛있게 드셨어요?', 'That was everything for today. Did you enjoy it?']], bye: [['감사합니다. 조심히 가세요.', 'Thank you. Get home safely.'], ['감사합니다. 다음 계절에 또 오세요.', 'Thank you. Come again when the season changes.']], away: [['자리 그대로 두겠습니다.', 'We will keep your place.']],
  door: [['어서 오세요!', 'Welcome!']], paid: [['감사합니다. 천천히 드세요.', 'Thank you. There is no hurry.']], stand: ['어서 오세요. 편한 자리에 앉으세요.', 'Welcome. Please sit wherever you like.'],
};
// what one can ask the chefs: [question, [answer in Korean, in English]]. What is said about the house and the two of them is what articles and listings tell (SOURCES.md)
export const ASK = [
  ['What does Suiren mean?', ['수련이요. 물 위에 피는 꽃이에요. 문 옆 벽에도 하나 있죠.', 'It is the water lily. There is one on the wall outside, next to the door.']],
  ['How did the two of you start?', ['저희는 친구예요. 둘 다 라스베이거스의 오마카세 식당에서 일하다가 여기에 같이 열었어요.', 'We are friends. We both ran the counter of an omakase restaurant in Las Vegas, and then opened this one together.']],
  ['How do I eat this properly?', ['젓가락도 좋고 손도 좋아요. 간은 저희가 해 드리니까 간장은 안 찍으셔도 됩니다.', 'Chopsticks or fingers, both are fine. We have seasoned it already, so you need no soy sauce.']],
  ['When are you open?', ['화요일부터 토요일까지, 점심하고 저녁이요. 일요일하고 월요일은 쉽니다. 오늘은 특별히요.', 'Tuesday to Saturday, for lunch and dinner. We rest on Sundays and Mondays. For you we are always open.']],
  ['How many can sit here?', ['카운터에 여덟 분, 안쪽 방에 여섯 분이요.', 'Eight at the counter, and six in the room at the back.']],
];
export const PLACE = { city: 'seoul', x: 7078.98, z: 30095.35, a: 1.12, label: 'Sushi Suiren' }; // in front of its door
// what you say now and then with your mouth full
export const MMM = ['Mm.', 'Oh, that is good.', 'Wow.', 'I should have come here years ago.', 'Mm. The rice is still warm.', 'That one. Remember that one.', 'I did not know fish could do that.'];
