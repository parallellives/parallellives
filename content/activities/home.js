// Your flat on the top floor: sleep, watch the television, play the guitar, make coffee.
const pick = l => l[Math.floor(Math.random() * l.length)];
import { PASS } from '../reactions.js';
export default {
  id: 'home', home: true,
  init(G) { G.held.model('guitar', 'assets/props/guitar.glb', { grip: [0, 0, 0] }).then(() => { G.guitar = true; }); },
  // a guitar held across the front of whoever plays
  strap(G, p) { if (!G.guitar) return; const s = Math.sin(p.yaw), c = Math.cos(p.yaw), t = 1.17, l = -.27 * Math.sin(t), y = -.27 * Math.cos(t); G.held.place('guitar', p.x + s * .19 + c * l, p.y + 1.03 + y, p.z + c * .19 - s * l, p.yaw, 0, -t); },
  update(dt, o, G) { if (this.playing) this.strap(G, G.player); },
  offer(P, add, G) { const B = G.interiors.b; if (P.emote || !B || G.roomKind !== 'home') return; const s = B.floors[B.f]?.spots; if (!s) return; const at = (k, label, run) => s[k] && add({ label, at: [s[k].x, s[k].z], r: 1.5, prio: .5, run });
    at('bed', 'Sleep', () => this.sleep(G)); at('tv', this.tv ? 'Turn the television off' : 'Watch television', () => this.watch(G)); at('guitar', 'Play the guitar', () => this.guitar(G)); at('kitchen', 'Make coffee', async () => { P.gesture('work', { secs: 3 }); G.emit('sfx', 'coffee'); await G.wait(3); P.stopGesture(); P.take('cup'); G.use2?.(); }); },
  async sleep(G) { const c = await G.choose([{ t: 'Until morning', value: 7.5 }, { t: 'Until the afternoon', value: 14 }, { t: 'Until the evening', value: 20 }, { t: 'Not now', value: -1 }], { title: 'Sleep' }); if (!(c > 0)) return; await G.cut(async () => { const C = G.clock; if (c <= C.hour) C.day++; C.hour = c; C.wet = 0; if (Math.random() < .6) C.set(pick(['clear', 'fair', 'fair', 'cloudy']), true); C.update(0); G.gfx.sky.step(G.gfx.r, true); G.save.write(); await G.wait(.8); }, .9); G.player.gesture('stretch'); G.toast(`${G.clock.days}, ${G.clock.text()}`); },
  async watch(G) { this.tv = !this.tv; G.emit('sfx', 'ui'); if (this.tv) { await G.say('Television', PASS.tv); this.tv = false; } },
  async guitar(G) { const P = G.player, A = G.audio; P.gesture('tunes', { loop: true }); this.playing = true; A.loopAt('mine', 'busker', { x: P.x, y: P.y + 1, z: P.z, vol: 1, radius: 14 }); G.ui.hint('Move to stop playing', 3); await G.until(() => !P.emote); A.loopStop('mine'); this.playing = false; },
};
