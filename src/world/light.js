// Daylight and lamp light for a part of the world, baked in small steps while the game goes on (the way there: gfx.js). Makes what the shaders need to know, and switches over to it.
import * as THREE from 'three';
import { VOL } from '../engine/glsl.js';
import { U } from '../engine/gfx.js';
export const spot = l => ({ x: l.p[0], y: l.p[1], z: l.p[2], r: l.c[0] * l.i, g: l.c[1] * l.i, b: l.c[2] * l.i, rad: l.rad, box: l.box }); // a lamp of a room or a street, as the shaders want it
export const box = (x, z) => ({ x, z, w: VOL.w, d: VOL.d, h: VOL.h, nx: VOL.nx, nz: VOL.nz, ny: VOL.ny });
export const textures = g => ({ vis: g.vol(), A: g.vol(), T: g.vol(THREE.UnsignedByteType) });
// V: a box as above; t: textures to fill; mask: one byte for every two metres, 255 where a house is
export function* bake(g, V, t, casters, lamps, mask) { for (const s of g.visSteps(casters, V, t.vis)) yield s; const m = new THREE.DataTexture(mask || new Uint8Array(V.nx * V.nz), V.nx, V.nz, THREE.RedFormat); m.unpackAlignment = 1; m.minFilter = m.magFilter = THREE.NearestFilter; m.needsUpdate = true; if (lamps.length) for (const s of g.lampSteps(lamps, m, V, t.A, t.T)) yield s; m.dispose(); g.r.setRenderTarget(null); return { V, vis: t.vis.texture, A: lamps.length ? t.A.texture : null, T: lamps.length ? t.T.texture : null }; }
export const now = () => ({ V: { ...VOL }, vis: U.tVis.value, A: U.tLampA.value, T: U.tLampD.value });
export function use(l) { VOL.x = l.V.x; VOL.z = l.V.z; U.uVolA.value.set(l.V.x, l.V.z, 1 / l.V.w, 1 / l.V.d); U.tVis.value = l.vis; U.tLampA.value = l.A; U.tLampD.value = l.T; }
