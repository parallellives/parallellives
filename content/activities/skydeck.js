// The coin telescopes on the roof of the tallest tower.
export default {
  id: 'skydeck', home: true,
  offer(P, add, G) { const B = G.interiors.b; if (!B?.level.roof || P.mode) return; for (const s of B.floors[B.f]?.R.scopes || []) add({ label: 'Look through the telescope, $1', at: [s.x, s.z], r: 1.4, prio: .5, run: () => this.look(G, s) }); if (!B.level.roof) return; },
  look(G, s) { if (!G.pay(1, 'the telescope')) return; const P = G.player, c = G.cam, first = c.first; P.x = s.x + Math.sin(s.a) * 1.05; P.z = s.z + Math.cos(s.a) * 1.05; P.yaw = s.a; c.first = true; c.yaw = s.a + Math.PI; c.pitch = -.26; c.zoom = 5; let t = 45; const w = G.input.sens; const stop = G.hold((dt, o) => { t -= dt; if (G.input.wheel) c.zoom = Math.min(16, Math.max(2.5, c.zoom * (1 - G.input.wheel * .1))); P.sync(); if (t < 0 || t < 44.500 && (Math.hypot(o.x, o.y) > .6 || G.input.tap('KeyE'))) { stop(); P.x = s.x; P.z = s.z; c.zoom = 1; c.first = first; c.cutNow = true; G.ui.root.classList.remove('glass'); G.ui.hint(''); } }); c.cutNow = true; G.ui.root.classList.add('glass'); G.ui.hint('Look around with the mouse. Wheel to zoom, move to stop.', 6); },
};
