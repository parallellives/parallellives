// Where things are on a vehicle that turns, leans and dips. Used for drawing it and for everybody who sits on it.
// Its own space: +X is its left, +Z its front, 0 the ground. roll > 0 leans to the right, pitch > 0 puts the nose down.
export const PIVOT = .35; // height about which the body of a car leans; a motorbike leans about the ground
export function local(c, x, y, z) {
  if (c.roll || c.pitch) { const h = c.bike ? 0 : PIVOT, r = c.roll || 0, p = c.pitch || 0, cr = Math.cos(r), sr = Math.sin(r), cp = Math.cos(p), sp = Math.sin(p); y -= h; const u = x * cr - y * sr, v = x * sr + y * cr; x = u; y = v * cp - z * sp + h; z = v * sp + z * cp; }
  const a = c.yaw ?? c.a, s = Math.sin(a), k = Math.cos(a); return [c.x + x * k + z * s, (c.y || 0) + y, c.z - x * s + z * k]; }
// a point of the world in the vehicle's own space, on the flat
export function inside(c, x, z) { const a = c.yaw ?? c.a, s = Math.sin(a), k = Math.cos(a), dx = x - c.x, dz = z - c.z; return [dx * k - dz * s, dx * s + dz * k]; }
// a point on a door that stands open by an angle; p is where it is with the door shut. sd: 1 or -1 for the front doors, or a name: L, R, RL, RR
export function onDoor(M, sd, open, p) { const n = typeof sd === 'string' ? sd : sd > 0 ? 'L' : 'R', h = M.doors[n].p, a = (n.endsWith('L') ? -1 : 1) * open, s = Math.sin(a), k = Math.cos(a), x = p.x - h.x, z = p.z - h.z; return [h.x + x * k + z * s, p.y, h.z - x * s + z * k]; }
