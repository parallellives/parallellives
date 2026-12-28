// Marks that stay on floors and walls for a while: blood, scorched ground, tyre marks. Flat pieces drawn on top of what is there; two draw calls for all of them.
import * as THREE from 'three';
import { litMat } from '../engine/mats.js';
const R = Math.random; export const SPLAT = 0, SPRAY = 1, POOL = 2, DRIPS = 3, WALL = 4, SCORCH = 5, SHOE = 6;
const quads = (n, names) => { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.at = names.map(k => { const a = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); return a; }); g.instanceCount = 0; return g; };
const flat = { transparent: true, depthWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -6 };
// aP: place, half its size; aN: which way the surface faces, turn; aT: when it was made, how long it stays, kind, seed; aK: edges (metres from the middle) beyond which the floor is higher or lower; aE: stretched, strength
const MV = `in vec4 aP,aN,aT,aK,aE;uniform float uNow;out vec3 vP;out vec2 vQ;flat out vec4 vT,vK;flat out vec3 vN,vC;flat out vec2 vE;
void main(){float age=uNow-aT.x;vec3 n=aN.xyz,t,b;if(abs(n.y)>.5){t=vec3(sin(aN.w),0.,cos(aN.w));t=normalize(t-n*dot(t,n));b=cross(n,t);}else{b=vec3(0,1,0);t=normalize(cross(b,n));}
vQ=position.xy*vec2(aE.x,1.);vP=aP.xyz+(t*vQ.x+b*vQ.y)*aP.w;vT=vec4(age,aT.yzw);vK=aK;vN=n;vC=aP.xyz;vE=aE.xy;gl_Position=age>aT.y||aP.w<=0.?vec4(2.,2.,2.,1.):AT(vP);}`;
const MF = `in vec3 vP;in vec2 vQ;flat in vec4 vT,vK;flat in vec3 vN,vC;flat in vec2 vE;out vec4 o;
float dot1(vec2 q,vec2 c,float r,float k){vec2 d=q-c;d.x*=k;return smoothstep(r,r*.72,length(d));}
void main(){if(uMirrorY>-900.)discard;vec3 w=vP-vC;if(abs(vN.y)>.5&&(w.x<vK.x||w.x>vK.y||w.z<vK.z||w.z>vK.w))discard;
float age=vT.x,sd=vT.w*61.7,K=vT.z,h=0.,a=1.,r=length(vQ);vec2 q=vQ,d=q/max(r,1e-3);
if(K>4.5&&K<5.5){float n=fbm(q*2.3+sd);a=smoothstep(1.,.12,r+(n-.45)*.8)*.82;h=a;}
else if(K>5.5){float s=max(smoothstep(1.,.82,length((q-vec2(.42,0.))*vec2(1.9,2.9))),smoothstep(1.,.8,length((q+vec2(.62,0.))*vec2(3.4,3.5))));h=s*step(.34,fract(q.x*5.5+.15*sin(q.y*9.)))*smoothstep(.25,.6,vn(q*4.+sd)+.25);}
else{float lob=vn(d*2.1+sd)*.62+vn(d*5.7+sd*1.7)*.38;
 if(K>1.5&&K<2.5){float g=mix(.16,1.,1.-exp(-age*.085));float e=g*(.66+.32*lob);h=smoothstep(e,e-.075,r);}
 else if(K>2.5&&K<3.5){for(int i=0;i<4;i++){vec3 c=h31(sd+float(i)*3.1);h=max(h,dot1(q,(c.xy-.5)*1.5*step(.5,float(i)),.12+.24*c.z*c.z,1.));}}
 else if(K>.5&&K<1.5){for(int i=0;i<13;i++){float f=float(i)/12.;vec3 c=h31(sd+float(i)*5.3);vec2 p=vec2(mix(-.86,.95,clamp(f+(c.x-.5)*.3,0.,1.))*vE.x,(c.y-.5)*(.55+1.0*f));h=max(h,dot1(q,p,mix(.27,.045,f)*(.55+.7*c.z),mix(.8,.36,f)));}}
 else{float e=.20+.42*lob;h=smoothstep(e,e-.08,r);for(int i=0;i<9;i++){vec3 c=h31(sd+float(i)*7.7);float an=c.x*6.283,l=.42+.52*c.y;h=max(h,dot1(q,vec2(cos(an),sin(an))*l,.028+.085*c.z*c.z,1.));}
  if(K>3.5)for(int i=0;i<6;i++){vec3 c=h31(sd+float(i)*9.1);float x=(c.x-.5)*.8,y0=(c.y-.5)*.5,L=(.25+c.z*1.1)*(1.-exp(-age*(.25+.4*c.y))),wd=.014+.020*c.z;float x2=q.x-x-.012*sin(q.y*17.+c.x*40.);h=max(h,smoothstep(wd,wd*.5,abs(x2))*step(q.y,y0)*smoothstep(y0-L-.01,y0-L+.01,q.y));h=max(h,dot1(vec2(x2,q.y),vec2(0.,y0-L),wd*1.5,1.));}}
 }
if(h<.02)discard;float D=length(-vR),dry=K>1.5&&K<2.5?smoothstep(45.,230.,age):smoothstep(12.,95.,age);a=K>4.5&&K<5.5?a:h*(K>5.5?.62*(1.-.5*dry):.95);a*=smoothstep(vT.y,vT.y-14.,age)*vE.y;if(a<.01)discard;
Surf s=surf();vec3 N=vN;if(!gl_FrontFacing)N=-N;s.n=N;
if(K>4.5&&K<5.5){s.alb=vec3(.012,.011,.010);s.rough=.95;s.spec=.2;}
else{s.alb=mix(mix(vec3(.066,.0034,.0028),vec3(.024,.0008,.0008),smoothstep(.3,1.,h)),vec3(.022,.0062,.0045),dry);s.rough=mix(.16,.70,dry);s.spec=mix(1.1,.4,dry);
 if(D<9.){vec3 gx=dFdx(vR),gy=dFdy(vR),r1=cross(gy,N),r2=cross(N,gx);float de=dot(gx,r1);vec3 g=sign(de)*(dFdx(h)*r1+dFdy(h)*r2)*.0045*(1.-dry*.7)*smoothstep(9.,4.,D);s.n=normalize(abs(de)*N-g);if(dot(s.n,N)<.3)s.n=N;}}
vec3 V=normalize(-vR);o=vec4(fogMix(shade(s,vP,V),vP),a);}`;
// tyre marks: aP: place, how long; aD: half width, strength, turn, when; strips that follow each other overlap a little and fade into each other so that the sum stays the same
const TV = `in vec4 aP,aD;uniform float uNow;out vec3 vP;out vec2 vQ;flat out vec4 vD;flat out float vL;void main(){float e=.07,L=aP.w*.5+e;vec3 t=vec3(sin(aD.z),0.,cos(aD.z)),b=vec3(t.z,0.,-t.x);vQ=vec2(position.x,position.y*L);vL=L;vP=aP.xyz+t*vQ.y+b*position.x*aD.x;vD=vec4(uNow-aD.w,aD.xyz);gl_Position=vD.x>62.||aP.w<=0.?vec4(2.,2.,2.,1.):AT(vP);}`;
const TF = `in vec3 vP;in vec2 vQ;flat in vec4 vD;flat in float vL;out vec4 o;void main(){if(uMirrorY>-900.)discard;vec2 dr=vec2(sin(vD.w),cos(vD.w));float al=dot(vP.xz,dr),x=vQ.x;float a=vD.z*smoothstep(1.,.62,abs(x));a*=.72+.28*vn(vec2(x*7.,al*.9));a*=.80+.20*vn(vec2(x*23.,al*2.1+7.));a*=.72+.28*smoothstep(.10,.28,abs(abs(x)-.42));a*=smoothstep(62.,38.,vD.x);
float t=min(1.,(vL-abs(vQ.y))/.14);a=clamp(a,0.,.95);a=1.-pow(1.-a,t);if(a<.008)discard;Surf s=surf();s.alb=vec3(.010);s.rough=.95;s.spec=.15;s.n=vec3(0,1,0);vec3 V=normalize(-vR);o=vec4(fogMix(shade(s,vP,V),vP),a);}`;
export class Marks {
  constructor(gfx, max = 260, pools = 26, tyres = 400) {
    this.max = max; this.pools = pools; this.tyres = tyres; this.i = this.pi = this.ti = 0; this.now = { value: 0 }; this.on = true; const n = max + pools, mesh = (g, m) => { const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.matrixAutoUpdate = false; o.renderOrder = 2; o.userData.noRefl = 1; o.visible = false; gfx.scene.add(o); return o; };
    this.g = quads(n, ['aP', 'aN', 'aT', 'aK', 'aE']); this.mesh = mesh(this.g, litMat(MV, MF, { uNow: this.now }, flat)); this.tg = quads(tyres, ['aP', 'aD']); this.tm = mesh(this.tg, litMat(TV, TF, { uNow: this.now }, flat)); this.until = this.tUntil = 0;
  }
  clear() { this.g.at[0].array.fill(0); this.g.at[0].needsUpdate = true; this.until = 0; this.mesh.visible = false; }
  update(dt) { this.now.value += dt; const t = this.now.value; this.mesh.visible = t < this.until; this.tm.visible = t < this.tUntil; if (!this.mesh.visible) this.g.instanceCount = 0; if (!this.tm.visible) this.tg.instanceCount = 0; }
  put(kind, x, y, z, size, n, o = {}) { // one mark; returns its place in the list
    const pool = kind === POOL, i = pool ? this.max + this.pi++ % this.pools : this.i++ % this.max, k = i * 4, [P, N, T, K, E] = this.g.at, life = o.life || (pool ? 240 : kind === SCORCH ? 150 : 120), t = this.now.value; const set = (A, a, b, c, d) => { const q = A.array; q[k] = a; q[k + 1] = b; q[k + 2] = c; q[k + 3] = d; A.needsUpdate = true; };
    const e = .004 + i % 40 * .00012; set(P, x + n[0] * e, y + n[1] * e, z + n[2] * e, size); set(N, n[0], n[1], n[2], o.turn ?? R() * 6.283); set(T, t, life, kind, R()); const c = o.clip || [-99, 99, -99, 99]; set(K, c[0], c[1], c[2], c[3]); set(E, o.long || 1, o.a ?? 1, 0, 0); this.until = Math.max(this.until, t + life); this.g.instanceCount = this.pi ? this.max + Math.min(this.pi, this.pools) : Math.min(this.i, this.max); this.mesh.visible = true; return i;
  }
  // on the floor. level(x, z): how high the floor is there. Kerbs and steps cut the mark; what lies beyond gets its own piece
  floor(kind, x, z, size, level, o = {}) {
    const y = level(x, z), r = size * (o.long || 1), clip = [-99, 99, -99, 99], n = [0, 1, 0], more = []; if (!Number.isFinite(y)) return;
    for (const ax of [0, 1]) { const at = s => level(x + (ax ? 0 : s), z + (ax ? s : 0)), p = at(r) - y, m = at(-r) - y; if (Math.abs(p) < .02 && Math.abs(m) < .02) continue; if (Math.abs(p + m) < .012 && Math.abs(at(r / 2) - y - p / 2) < .012 && Math.abs(p) < r * .8) { n[ax ? 2 : 0] = -p / r; continue; }
      for (const s of [1, -1]) { const h = s > 0 ? p : m; if (Math.abs(h) < .02) continue; let a = 0, b = r; for (let q = 0; q < 6; q++) { const c = (a + b) / 2; if (Math.abs(at(s * c) - y) < .02) a = c; else b = c; } clip[ax * 2 + (s > 0 ? 1 : 0)] = s * a; if (h < 0 && h > -.3 && size > .12) more.push([ax, s, b, y + h]); } }
    const l = Math.hypot(...n); const i = this.put(kind, x, y, z, size, n.map(v => v / l), { ...o, clip }); if (more.length) { const turn = this.g.at[1].array[i * 4 + 3], sd = this.g.at[2].array[i * 4 + 3]; for (const [ax, s, b, h] of more) { const c = [-99, 99, -99, 99]; c[ax * 2 + (s > 0 ? 0 : 1)] = s * b; const j = this.put(kind, x, h, z, size, [0, 1, 0], { ...o, turn, clip: c }); this.g.at[2].array[j * 4 + 3] = sd; } } return i;
  }
  // a piece of tyre mark lying along yaw: its middle, how long and wide it is, how dark (0..1)
  tyre(x, y, z, yaw, len, width, alpha = .6) { if (!(len > .005) || !(alpha > .01)) return; const i = this.ti++ % this.tyres, k = i * 4, [P, D] = this.tg.at; P.array.set([x, y + .006 + i % 24 * .0001, z, len], k); D.array.set([width / 2, Math.min(alpha, .95), yaw, this.now.value], k); P.needsUpdate = D.needsUpdate = true; this.tUntil = this.now.value + 62; this.tg.instanceCount = Math.min(this.ti, this.tyres); this.tm.visible = true; }
}
