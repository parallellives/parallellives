// The songs of the noraebang (src/life/noraebang.js), all of them written for this game: words, tune and chords.
// { id, title: [local, English], by, bpm, key (MIDI note of the first step of the scale), scale: 'major' | 'minor', feel: 'pop' | 'trot' | 'rock' | 'slow', lines: [[words, English, notes, chords]] }
// A line is two bars of four beats. Words: one note for every Hangul syllable; in Latin letters - parts the syllables of a word. Notes: step of the scale (, below, ' above) and length: e half a beat, q one, d one and a
// half, h two; - instead of a step is a rest. Chords: steps of the scale, each for two beats. tools/places/songs.test.mjs counts everything.
const V = ['1 1 6 6', '4 4 5 5', '1 1 6 6', '4 5 1 1'];
export const songs = [
  { id: 'lasttrain', title: ['막차', 'Last Train'], by: 'Depot Nine', bpm: 104, key: 62, scale: 'major', feel: 'pop', lines: [
    ['막차가 떠나가네', 'The last train pulls away', '3q 3e 2e 1q 2q 3h 5h', V[0]], ['손을 흔들어 봐도', 'I wave, and still it goes', '4q 4e 3e 2q 3q 2h 5,h', V[1]],
    ['텅 빈 플랫폼 위에', 'On the empty platform', '3q 3e 2e 1q 2q 3h 6h', V[2]], ['나 혼자 남았네', 'there’s only me', '4q 3q 2q 7,q 1h 1h', V[3]],
    ['걸어가면 되지 뭐', 'Well then, I’ll walk', '6q 6e 5e 5q 3q 5h 6h', '4 5 3 6'], ['한강이 빛나잖아', 'Look at the river shine', '6q 6e 5e 3q 2q 3h 1h', '4 5 1 1'],
    ['첫차가 올 때까지', 'Until the first train comes', '6q 6e 5e 5q 3q 5h 1\'h', '4 5 3 6'], ['노래나 부르자', 'let’s have a song', '4q 3q 2q 7,q 1h 1h', '2 5 1 1']] },
  { id: 'ricecakes', title: ['떡볶이 한 접시', 'A Plate of Rice Cakes'], by: 'Park Bong-pil', bpm: 124, key: 57, scale: 'minor', feel: 'trot', lines: [
    ['맵다 맵다 하면서', 'Too hot, too hot, you say', '5q 5e 6e 5q 3q 2h 1d', '1 1 4 1'], ['자꾸 손이 가네요', 'and your hand goes back for more', '1q 2e 3e 5q 3q 2h 2d', '1 1 5 5'],
    ['눈물이 찔끔 나도', 'Even with a tear in your eye', '5q 5e 6e 1\'q 6q 5h 3d', '1 4 1 1'], ['한 입만 더 주세요', 'one more bite, please', '2q 3e 2e 1q 7,q 1h 1d', '5 5 1 1'],
    ['떡볶이 떡볶이야', 'Rice cakes, oh, rice cakes', '1\'q 1\'e 7e 6q 5q 6h 5d', '4 4 1 1'], ['내 마음도 빨갛게', 'you’ve turned my heart red too', '5q 6e 5e 3q 2q 3h 1d', '5 5 1 1'],
    ['오뎅 국물 한 잔에', 'With a cup of fish cake broth', '1\'q 1\'e 7e 6q 5q 6h 1\'d', '4 4 1 1'], ['사랑도 익어 가네', 'love is cooking as well', '5q 3e 2e 1q 7,q 1h 1d', '5 5 1 1']] },
  { id: 'sixoclock', title: ['여섯 시다', 'Six o’Clock'], by: '야근 금지', bpm: 138, key: 64, scale: 'major', feel: 'rock', lines: [
    ['여섯 시다 여섯 시', 'It’s six, it’s six o’clock', '1e 1e 3q 3q 5e 5e 5h', '1 1 1 1'], ['가방 들고 나간다', 'I grab my bag, I’m gone', '6e 6e 5q 3q 2e 3e 2h', '4 4 5 5'],
    ['부장님은 안 계셔', 'The manager’s not here', '1e 1e 3q 3q 5e 5e 6h', '1 1 6 6'], ['지금이 기회야', 'this is my chance', '5q 4q 3q 2q 1h 1h', '4 5 1 1'],
    ['퇴근 퇴근 퇴근이다', 'Home, home, going home', '1\'q 5q 1\'q 5q 1\'e 7e 6q 5h', '1 5 6 4'], ['신발끈을 꽉 묶고', 'Shoelaces tied up tight', '4q 4e 5e 6q 5q 3h 2d', '4 4 1 5'],
    ['월요일은 모르겠고', 'Don’t ask me about Monday', '1\'q 5q 1\'q 5q 1\'e 7e 6q 1\'h', '1 5 6 4'], ['오늘은 달린다', 'today I run', '6q 5q 4q 2q 1h 1h', '4 5 1 1']] },
  { id: 'firstsnow', title: ['첫눈', 'First Snow'], by: '윤서하', bpm: 78, key: 58, scale: 'major', feel: 'slow', lines: [
    ['첫눈이 온다기에', 'They said it would snow today', '3q 4q 5q 3q 2e 1e 2h', '1 3 4 5'], ['우산도 안 가져왔어', 'so I left my umbrella at home', '1e 2e 3q 3q 5q 4q 3q 2h', '1 3 4 5'],
    ['네가 좋아하던 길', 'The street you used to like', '3q 4q 5q 1\'q 7e 6e 5h', '1 3 6 5'], ['하얗게 변해 가', 'is turning white', '4q 3q 2q 1q 2h 1h', '4 4 5 1'],
    ['잘 지내고 있나요', 'Are you keeping well?', '1\'q 7e 1\'e 5q 3q 6h 5d', '6 3 4 1'], ['여긴 아직 그대로', 'It’s all the same here', '4q 4e 5e 4q 3q 2h 3d', '4 1 2 5'],
    ['눈이 녹을 때쯤엔', 'By the time the snow is gone', '1\'q 7e 1\'e 2\'q 1\'q 6h 5d', '6 3 4 1'], ['나도 괜찮을 거야', 'I’ll be all right too', '4q 3e 2e 3q 2q 1h 1d', '4 5 1 1']] },
  { id: 'neonrain', title: ['네온 비', 'Neon Rain'], by: 'Vera Lumen', bpm: 100, key: 60, scale: 'major', feel: 'pop', lines: [
    ['Ne-on rain on Jong-no street', '', '5,e 1e 3q 3e 2e 3e 5h', '1 1 5 5'], ['Um-brel-las in a row', '', '5e 4e 3e 2e 3e 1h', '6 6 4 4'],
    ['Ev-ery sign’s a love let-ter', '', '5,e 1e 3q 3e 5e 5e 6h', '1 1 5 5'], ['I can’t read, but I know', '', '5q 3e 2q 3e 2e 1h', '4 5 1 1'],
    ['Oh, Seoul, stay up with me', '', '6h 5h 1\'e 7e 6e 5h', '4 4 1 1'], ['The night is young and so are we', '', '4e 4e 5e 6e 5e 4e 3e 5h', '4 4 5 5'],
    ['One more song, then one more song', '', '6q 6q 5d 3e 3e 5e 6h', '4 4 6 6'], ['And then we’ll watch it snow', '', '4e 4e 3e 2e 1e 1h', '4 5 1 1']] },
];
// what the machine says about your singing: [from how many points, [local, English]]
export const verdicts = [[100, ['백점! 한 곡 더!', 'FULL MARKS. ONE MORE FOR FREE']], [93, ['가수 하셔도 되겠어요', 'YOU COULD DO THIS FOR A LIVING']], [85, ['분위기 최고!', 'WHAT A MOOD']], [75, ['열심히 불렀어요', 'YOU GAVE IT ALL YOU HAD']], [0, ['괜찮아요, 즐거웠잖아요', 'NEVER MIND, IT WAS FUN']]];
