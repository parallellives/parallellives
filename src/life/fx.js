// Smoke, dust, sparks, fire, drops, muzzle flashes and the streaks of bullets. All of it is one draw call. Marks that stay (blood, tyres, soot) are in marks.js.
import * as THREE from 'three';
import { U } from '../engine/gfx.js';
import { COMMON, LIT, EYE } from '../engine/glsl.js';
import { Marks, SCORCH } from './marks.js';
const R = Math.random, SMOKE = 0, GLOW = 1, FIRE = 2, BIT = 3;
export class Fx {
  constructor(gfx, max = 720) {
    this.max = max; this.p = []; const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    for (const k of ['aP', 'aC', 'aD']) { const a = this[k] = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); } g.instanceCount = 0;
    // aP: place, size; aC: colour, strength; aD: length and direction of a streak (0: faces you) and kind + seed
    const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { ...U }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      vertexShader: EYE + `in vec4 aP,aC,aD;uniform vec3 uCam;out vec4 vC;out vec2 vQ;out float vK,vS;out vec3 vP;
void main(){vec3 rt=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),up=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]);vK=floor(aD.w);vS=fract(aD.w);vC=aC;vQ=position.xy;vec3 p;
if(dot(aD.xyz,aD.xyz)>1e-6){vec3 mid=aP.xyz+aD.xyz*(position.y*.5+.5);vec3 s=normalize(cross(aD.xyz,uCam-mid)+vec3(1e-5));p=mid+s*position.x*max(aP.w,length(uCam-mid)*.0011);}
else{float a=vS*6.283,c=cos(a),s=sin(a);vec2 q=mat2(c,s,-s,c)*position.xy;p=aP.xyz+(rt*q.x+up*q.y)*aP.w;}vP=p;gl_Position=AT(p);}`,
      fragmentShader: COMMON + LIT + `in vec4 vC;in vec2 vQ;in float vK,vS;in vec3 vP;out vec4 o;float puffH(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}float puffN(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(puffH(i),puffH(i+vec2(1,0)),f.x),mix(puffH(i+vec2(0,1)),puffH(i+vec2(1,1)),f.x),f.y);}
void main(){if(uMirrorY>-900.)discard;float r=length(vQ);if(vK<.5){float n=puffN(vQ*2.2+vS*40.)*.65+puffN(vQ*5.+vS*90.)*.35;float a=smoothstep(1.,.15,r+(n-.5)*.7)*vC.a;if(a<.004)discard;vec3 l=uFogCol*mix(1.05,.35,uNight)+uSunCol*(.10+.12*(vQ.y*.5+.5))+vec3(.20,.17,.13)*uLamp;o=vec4(vC.rgb*l*a,a);}
else if(vK<1.5){float a=exp(-r*r*4.5)*vC.a*smoothstep(1.,.7,r);o=vec4(vC.rgb*a,0.);}
else if(vK<2.5){float n=puffN(vQ*2.6+vec2(vS*50.,-uTime*3.+vS*20.));float a=smoothstep(1.,.1,r+(n-.5)*1.1)*vC.a;o=vec4(mix(vC.rgb*vec3(1.,.42,.12),vC.rgb,a*a)*a,a*.35);}
else{vec3 l=uFogCol*mix(.9,.15,uNight)+uSunCol*.2+vec3(.2,.17,.13)*uLamp;o=vec4(vC.rgb*l*vC.a,vC.a);}}` });
    const o = this.mesh = new THREE.Mesh(g, m); o.frustumCulled = false; o.matrixAutoUpdate = false; o.renderOrder = 8; o.userData.noRefl = 1; o.visible = false; gfx.scene.add(o); this.marks = new Marks(gfx);
  }
  // a strip of tyre mark: its middle, the way it lies, length, width, how dark (0..1)
  tyre(x, y, z, yaw, len, width, alpha) { this.marks.tyre(x, y, z, yaw, len, width, alpha); }
  scorch(x, z, size, level, a = 1) { this.marks.floor(SCORCH, x, z, size, level, { a }); }
  add(o) { if (this.p.length >= this.max) this.p.shift(); this.p.push({ x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, s: .1, ds: 0, c: [1, 1, 1], a: 1, life: 1, t: 0, k: SMOKE, drag: 1.5, g: 0, in: .05, seed: R() * .98, d: null, ...o }); }
  update(dt) {
    this.marks.update(dt);
    const A = this.aP.array, C = this.aC.array, D = this.aD.array; let n = 0; for (let i = this.p.length - 1; i >= 0; i--) { const q = this.p[i]; if ((q.t += dt) >= q.life) this.p.splice(i, 1); }
    for (const q of this.p) { const f = Math.exp(-q.drag * dt); q.vx *= f; q.vz *= f; q.vy = q.vy * f - q.g * dt; q.x += q.vx * dt; q.y += q.vy * dt; q.z += q.vz * dt; if (q.land) { if (q.land(q)) { q.life = 0; continue; } if (q.d) { q.d[0] = q.vx * .02; q.d[1] = q.vy * .02; q.d[2] = q.vz * .02; } } else if (q.k === BIT && q.y < .03 && q.g && !q.sea) { q.y = .03; q.vy *= -.3; q.vx *= .6; q.vz *= .6; } q.s += q.ds * dt; const u = q.t / q.life, a = q.a * Math.min(1, q.t / q.in + (q.in < .01 ? 1 : 0)) * (q.k === GLOW ? (1 - u) * (1 - u) : 1 - u * u), i = n * 4; A[i] = q.x; A[i + 1] = q.y; A[i + 2] = q.z; A[i + 3] = q.s; C[i] = q.c[0]; C[i + 1] = q.c[1]; C[i + 2] = q.c[2]; C[i + 3] = a; const d = q.d; D[i] = d ? d[0] : 0; D[i + 1] = d ? d[1] : 0; D[i + 2] = d ? d[2] : 0; D[i + 3] = q.k + q.seed; n++; }
    this.mesh.geometry.instanceCount = n; this.mesh.visible = n > 0; if (n) this.aP.needsUpdate = this.aC.needsUpdate = this.aD.needsUpdate = true;
  }
  flash(p, d, k = 1) { this.add({ x: p[0] + d[0] * .07, y: p[1] + d[1] * .07, z: p[2] + d[2] * .07, s: .15 * k, k: GLOW, c: [9, 6, 2.6], life: .055, in: 0 }); this.add({ x: p[0], y: p[1], z: p[2], s: .035 * k, k: GLOW, c: [12, 8, 3.5], life: .05, in: 0, d: [d[0] * .34 * k, d[1] * .34 * k, d[2] * .34 * k] }); this.add({ x: p[0] + d[0] * .15, y: p[1] + d[1] * .15, z: p[2] + d[2] * .15, vx: d[0] * 1.6, vy: d[1] * 1.6 + .25, vz: d[2] * 1.6, s: .05 * k, ds: .35 * k, a: .20, c: [.8, .8, .8], life: .55 }); }
  shell(p, l) { this.add({ x: p[0], y: p[1], z: p[2], vx: -l[0] * (1.4 + R()), vy: 1.6 + R(), vz: -l[2] * (1.4 + R()), s: .008, k: BIT, c: [.95, .7, .25], life: 1.2, g: 9, drag: .3, in: 0 }); }
  tracer(a, b) { const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], l = Math.hypot(...d) || 1, s = Math.min(l, 16) / l, o = Math.min(.5, 1 - s) * R(); this.add({ x: a[0] + d[0] * o, y: a[1] + d[1] * o, z: a[2] + d[2] * o, s: .006, k: GLOW, c: [5, 3.8, 2.2], a: .8, life: .06, in: 0, d: [d[0] * s, d[1] * s, d[2] * s], vx: d[0] / l * 90, vy: d[1] / l * 90, vz: d[2] / l * 90, drag: 0 }); }
  dust(x, y, z, n = [0, 1, 0], c = [.62, .58, .52], k = 1) { for (let i = 0; i < 4; i++) this.add({ x, y, z, vx: n[0] * (1 + R() * 1.6) + (R() - .5) * .8, vy: n[1] * (1 + R()) + .35 + (R() - .5) * .5, vz: n[2] * (1 + R() * 1.6) + (R() - .5) * .8, s: .05 * k, ds: .5 * k, a: .5, c, life: .5 + R() * .45, drag: 4 }); for (let i = 0; i < 4; i++) this.add({ x, y, z, vx: n[0] * 2.5 + (R() - .5) * 3, vy: n[1] * 2 + 1 + R() * 2, vz: n[2] * 2.5 + (R() - .5) * 3, s: .012 * k, k: BIT, c: c.map(v => v * .7), life: .5 + R() * .4, g: 9, drag: .5, in: 0 }); }
  sparks(x, y, z, n = [0, 1, 0], m = 7) { this.add({ x, y, z, s: .10, k: GLOW, c: [6, 4, 2], life: .06, in: 0 }); for (let i = 0; i < m; i++) { const v = [n[0] * 3 + (R() - .5) * 6, n[1] * 3 + R() * 3, n[2] * 3 + (R() - .5) * 6]; this.add({ x, y, z, vx: v[0], vy: v[1], vz: v[2], d: v.map(q => q * .022), s: .005, k: GLOW, c: [7, 4.2, 1.5], life: .16 + R() * .22, g: 8, drag: .8, in: 0 }); } }
  body(x, y, z, n = [0, 0, 0]) { for (let i = 0; i < 3; i++) this.add({ x, y, z, vx: n[0] * .8 + (R() - .5) * .7, vy: .15 + R() * .4, vz: n[2] * .8 + (R() - .5) * .7, s: .035, ds: .22, a: .5, c: [.34, .07, .06], life: .28 + R() * .15, drag: 4 }); }
  smoke(x, y, z, k = 1, c = [.22, .22, .23], up = 1) { this.add({ x: x + (R() - .5) * .3 * k, y, z: z + (R() - .5) * .3 * k, vx: .25 + (R() - .5) * .3, vy: (1 + R() * .6) * up, vz: (R() - .5) * .3, s: .16 * k, ds: .5 * k, a: .45, c, life: 1.6 + R(), drag: .5, in: .25 }); }
  fire(x, y, z, k = 1) { this.add({ x: x + (R() - .5) * .7 * k, y: y + R() * .2, z: z + (R() - .5) * .7 * k, vy: 1.4 + R() * 1.3, vx: (R() - .5) * .4, vz: (R() - .5) * .4, s: .26 * k, ds: -.18 * k, k: FIRE, c: [6, 3.2, 1.1], a: .8, life: .45 + R() * .35, drag: .6, in: .06 }); if (R() < .35) this.smoke(x, y + 1 * k, z, 1.5 * k, [.09, .09, .095], 1.5); }
  boom(x, y, z, k = 1) { // an explosion
    this.add({ x, y: y + .6, z, s: 4.5 * k, k: GLOW, c: [14, 9, 4], life: .16, in: 0 }); for (let i = 0; i < 26; i++) { const a = R() * 6.283, e = R() * 1.4, v = (3 + R() * 7) * k; this.add({ x, y: y + .3, z, vx: Math.cos(a) * Math.cos(e) * v, vy: Math.sin(e) * v * .8 + 1, vz: Math.sin(a) * Math.cos(e) * v, s: (.5 + R() * .5) * k, ds: 1.6 * k, k: FIRE, c: [8, 4.2, 1.4], a: .95, life: .3 + R() * .4, drag: 4.2, in: .01 }); }
    for (let i = 0; i < 22; i++) { const a = R() * 6.283, v = (1.5 + R() * 4) * k; this.add({ x: x + Math.cos(a) * .5, y: y + .3 + R() * k, z: z + Math.sin(a) * .5, vx: Math.cos(a) * v, vy: 1.2 + R() * 3 * k, vz: Math.sin(a) * v, s: (.6 + R() * .5) * k, ds: .9 * k, a: .75, c: i % 3 ? [.11, .105, .1] : [.36, .33, .29], life: 1.6 + R() * 2.2, drag: 1.7, in: .12 }); }
    for (let i = 0; i < 26; i++) { const a = R() * 6.283, v = 5 + R() * 9; const q = [Math.cos(a) * v, 3 + R() * 9, Math.sin(a) * v]; this.add(i % 2 ? { x, y: y + .3, z, vx: q[0], vy: q[1], vz: q[2], d: q.map(u => u * .03), s: .012, k: GLOW, c: [8, 4, 1.2], life: .5 + R() * .6, g: 9, drag: .7, in: 0 } : { x, y: y + .2, z, vx: q[0] * .7, vy: q[1] * .8, vz: q[2] * .7, s: .04 + R() * .05, k: BIT, c: [.12, .11, .10], life: 1 + R(), g: 10, drag: .5, in: 0 }); }
  }
}
