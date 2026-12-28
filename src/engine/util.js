// Small helpers with no dependencies.
export const rng = seed => { let a = (seed * 2654435761) >>> 0 || 1; const f = () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; f.r = (a, b) => a + (b - a) * f(); f.i = (a, b) => Math.floor(a + (b - a + 1) * f()); f.pick = l => l[Math.floor(f() * l.length)]; f.chance = p => f() < p; return f; };
export const hex = h => [(h >> 16) & 255, (h >> 8) & 255, h & 255];
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
export const damp = (a, b, k, dt) => b + (a - b) * Math.exp(-k * dt);
export const angDiff = (a, b) => { let d = (b - a) % 6.283185307; if (d > Math.PI) d -= 6.283185307; if (d < -Math.PI) d += 6.283185307; return d; };
