// A sample mission, to copy. It uses most of the helpers; the full list is in docs/EXTENDING.md.
export default {
  id: 'sample', title: 'A cup for Ines', blurb: 'She’s on the pier and she’s cold.',
  start: { at: 'cafe' },
  async run(m, game) {
    const ines = await m.person({ at: 'pier', av: 'f05', name: 'Ines', clip: 'wait1' });
    await m.enter('cafe', 'Go into The Long Pour');
    await m.until(() => game.player.hold === 'cup', 'Buy a coffee');
    const stop = m.timer(240, 'The coffee went cold');
    await m.goTo('pier', { text: 'Take it to Ines on the pier' });
    await m.talkTo(ines);
    stop(); game.player.take(null);
    await m.say(ines, 'You’re a lifesaver. It’s still hot!');
    const c = await m.choose(['Any time.', 'That’ll be four dollars.']);
    await m.say(ines, c === 0 ? 'Here. No, take it, I insist.' : 'Ha! Go on, then.');
    m.reward(c === 0 ? 20 : 4);
  },
};
