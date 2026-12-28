// On which side the driver sits. The models are made for a country that drives on the right; where people drive on the left
// (data.left of a place) cars and buses are turned into their mirror image: wheel, seats, and the doors of the bus on the kerb side.
//   side(traffic, left)   turns all loaded models; calling it again changes nothing
//   own(M)                1: the driver sits on the left, -1: on the right. Everything that asks for "the driver's door" asks this
export const own = M => M?.d || 1;
const swap = (g, letters) => {
  const P = g.attributes.position, N = g.attributes.normal, U = g.attributes.uv, I = g.index; for (const a of [P, N]) if (a) { for (let i = 0; i < a.count; i++) a.setX(i, -a.getX(i)); a.needsUpdate = true; }
  if (I) { for (let i = 0; i + 2 < I.count; i += 3) { const b = I.getX(i + 1); I.setX(i + 1, I.getX(i + 2)); I.setX(i + 2, b); } I.needsUpdate = true; }
  else for (const a of [P, N, U]) if (a) for (let i = 0; i + 2 < a.count; i += 3) for (let k = 0; k < a.itemSize; k++) { const b = a.getComponent(i + 1, k); a.setComponent(i + 1, k, a.getComponent(i + 2, k)); a.setComponent(i + 2, k, b); a.needsUpdate = true; }
  if (!letters || !U) return; const up = Array.from({ length: P.count }, (_, i) => i), top = i => { while (up[i] !== i) i = up[i]; return i; }, n = I ? I.count : P.count, at = i => I ? I.getX(i) : i; for (let i = 0; i + 2 < n; i += 3) for (const k of [1, 2]) up[top(at(i + k))] = top(at(i));
  const lo = new Map(), hi = new Map(); for (let i = 0; i < P.count; i++) { const t = top(i), u = U.getX(i); lo.set(t, Math.min(lo.get(t) ?? 1e9, u)); hi.set(t, Math.max(hi.get(t) ?? -1e9, u)); } for (let i = 0; i < P.count; i++) { const t = top(i); U.setX(i, lo.get(t) + hi.get(t) - U.getX(i)); } U.needsUpdate = true; }; // writing stays readable: every board is turned back in itself
export function side(T, left) {
  const d = left ? -1 : 1; for (const k in T.models) { const M = T.models[k], bus = k === 'bus'; if (!bus && !M.doors || own(M) === d) continue; M.d = d; M.places = null; const S = M.sets, done = new Set();
    for (const s of [S.body, S.head, S.tail, S.lod, S.lhead, S.ltail, S.shadow, M.shell?.body, M.shell?.head, M.shell?.tail, ...(bus ? M.leaves.map(l => l.set) : [])]) s?.geos.forEach((g, i) => { const m = s.ms[i].material, p = g.attributes.position; if (done.has(p) || M.plate?.has(m)) return; done.add(p); swap(g, m.userData.letters); });
    if (bus) { for (const n in M.at) M.at[n].x *= -1; for (const l of M.leaves) l.p.x *= -1; for (const q of M.seats) { q.p.x *= -1; q.a *= -1; } for (const q of M.stands) q.p.x *= -1; } else { const a = M.at.seat_driver; M.at.seat_driver = M.at.seat_passenger; M.at.seat_passenger = a; } } }
