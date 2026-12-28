// One character on a see-through ground, for the character menu: turns with the mouse, comes closer for the face. It has a small renderer of its own,
// so it is there long before the city has loaded, and it needs nothing of the game but the figures and how they move.
import * as THREE from 'three';
import { bones } from '../engine/mats.js';
import { U } from '../engine/gfx.js';
import { Skel, ClipSet, Actor, uploadBones, MAXP } from '../life/anim.js';
import { fit, isBag } from '../life/bags.js';
const ROW = MAXP - 1; // the last line of the table of poses: the game fills it from the other end
const VS = `in vec4 aJ,aW;in vec3 aC;uniform sampler2D tBones;out vec3 vN,vP,vC;out vec2 vU;
mat4 bone(float j){int x=int(j+.5)*3;return transpose(mat4(texelFetch(tBones,ivec2(x,${ROW}),0),texelFetch(tBones,ivec2(x+1,${ROW}),0),texelFetch(tBones,ivec2(x+2,${ROW}),0),vec4(0,0,0,1)));}
void main(){mat4 B=bone(aJ.x)*aW.x+bone(aJ.y)*aW.y+bone(aJ.z)*aW.z+bone(aJ.w)*aW.w;vec4 p=B*vec4(position,1.);vP=p.xyz;vN=mat3(B)*normal;vU=uv;vC=aC;gl_Position=projectionMatrix*viewMatrix*p;}`;
const FS = `in vec3 vN,vP,vC;in vec2 vU;out vec4 o;uniform sampler2D tM,tN,tH;
float ggx(vec3 n,vec3 v,vec3 l,float r){vec3 h=normalize(v+l);float a=r*r,d=max(dot(n,h),0.);d=d*d*(a*a-1.)+1.;float f=.04+.96*pow(1.-max(dot(v,h),0.),5.);return a*a/(3.14*d*d)*f*.25/mix(max(dot(n,v),.05),1.,a*.5);}
void main(){vec3 N=normalize(vN),V=normalize(cameraPosition-vP),c;float r=.8,al=1.,sk=0.;
#ifdef HAIR
if(!gl_FrontFacing)N=-N;vec4 t=texture(tH,vU);al=smoothstep(.12,.62,t.a);if(SOFT)if(al<.02)discard;if(!SOFT){if(al<.72)discard;al=1.;}c=t.rgb*t.rgb;r=.5;
#elif defined(BAG)
if(!gl_FrontFacing)N=-N;c=vC*vC;r=vU.x;
#else
vec3 t=texture(tM,vU).rgb;c=t*t;vec3 q0=dFdx(vP),q1=dFdy(vP);vec2 s0=dFdx(vU),s1=dFdy(vU);vec3 e=cross(q1,N),f=cross(N,q0),T=e*s0.x+f*s1.x,B=e*s0.y+f*s1.y;float m=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-20));vec3 n=texture(tN,vU).xyz*2.-1.;N=normalize(T*m*n.x*.9+B*m*n.y*.9+N*max(n.z,.3));
sk=smoothstep(.03,.14,t.r-max(t.g,t.b))*step(.5,vU.x);r=mix(.85,.5,sk);
#endif
vec3 K=normalize(vec3(-.45,.75,.85)),F=normalize(vec3(.9,.25,.55)),R=normalize(vec3(.35,.55,-1.));float k=dot(N,K);
vec3 dif=vec3(1.24,1.16,1.06)*mix(max(k,0.),max(k*.7+.3,0.),sk*.6)+vec3(.20,.25,.32)*max(dot(N,F),0.)+mix(vec3(.13,.12,.115),vec3(.27,.30,.34),N.y*.5+.5);
vec3 l=c*dif+vec3(HS)*ggx(N,V,K,r)*max(k,0.)+vec3(1.9,2.1,2.4)*pow(1.-max(dot(N,V),0.),3.)*max(dot(N,R)*.5+.35,0.)*RS+c*vec3(.35,.09,.04)*sk*smoothstep(-.3,.15,k)*smoothstep(.5,.0,k);
l*=LIGHT;float p=max(l.r,max(l.g,l.b));if(p>.76){float n=1.-.0576/(p-.52);l*=n/p;l=mix(vec3(n),l,1./(.15*(p-n)+1.));}o=vec4(pow(l,vec3(1./2.2))*al,al);}`;
const mat = (maps, hair, soft) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { tBones: bones.tBones, tM: { value: maps.c }, tN: { value: maps.n }, tH: { value: maps.h } }, vertexShader: VS, fragmentShader: FS.replace('LIGHT', LIGHT), defines: { HS: hair ? '.22' : '1.0', RS: hair ? '.0' : '.04', ...(hair ? { HAIR: 1, SOFT: soft ? 'true' : 'false' } : {}) }, side: hair ? THREE.DoubleSide : THREE.FrontSide, ...(soft ? { transparent: true, premultipliedAlpha: true, depthWrite: false } : {}) });
// the bag: a colour and a roughness in every point, no pictures
const bagMat = () => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { tBones: bones.tBones }, vertexShader: VS, fragmentShader: FS.replace('LIGHT', LIGHT), defines: { BAG: 1, HS: '1.0', RS: '.04' }, side: THREE.DoubleSide });
const LIGHT = '.93', sets = {}, ease = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
/** the parts of a figure (figure.js) as something three.js can draw */
export function geometry(L, from, n) { const g = new THREE.BufferGeometry(), A = (k, a, s, norm) => g.setAttribute(k, new THREE.BufferAttribute(a, s, norm)); A('position', L.pos, 3); A('normal', L.nor, 4, true); A('uv', L.uv, 2, true); A('aJ', L.joint, 4); A('aW', L.weight, 4, true); g.setIndex(new THREE.BufferAttribute(L.index.slice(from, from + n), 1)); return g; }
export class Studio {
  constructor(canvas, base = 'assets/people/') { this.base = base;
    this.canvas = canvas; const r = this.r = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' }); r.setClearColor(0, 0); r.outputColorSpace = THREE.LinearSRGBColorSpace; r.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
    this.scene = new THREE.Scene(); this.cam = new THREE.PerspectiveCamera(20, 1, .1, 30); this.yaw = this.want = .35; this.near = this.close = 0; this.t = 0; this.meshes = [];
    const g = new THREE.PlaneGeometry(1.02, .9).rotateX(-Math.PI / 2); this.scene.add(new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec2 u;void main(){u=uv*2.-1.;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec2 u;void main(){float d=length(u*vec2(1.,1.25));gl_FragColor=vec4(0.,.02,.03,.42*smoothstep(1.,.05,d));}' })));
    let grab = null; const on = (k, f, w = canvas) => { w.addEventListener(k, f); (this.offs ??= []).push(() => w.removeEventListener(k, f)); };
    on('pointerdown', e => { grab = e.clientX; canvas.setPointerCapture(e.pointerId); }); on('pointermove', e => { if (grab === null) return; this.shows = 0; this.want += (e.clientX - grab) * .011; grab = e.clientX; }); on('pointerup', () => grab = null); on('pointercancel', () => grab = null);
    on('wheel', e => { e.preventDefault(); this.close = Math.max(0, Math.min(1, this.close - Math.sign(e.deltaY) * .25)); });
    let last = performance.now(); const f = now => { if (this.gone) return; requestAnimationFrame(f); const dt = Math.min((now - last) / 1000, .1); last = now; this.draw(dt); }; requestAnimationFrame(f);
  }
  /** who: { g: 'm' or 'f', s: how tall beside the figure, fig: from parse(), maps: { c, n, h } }. The old one stays until the new one is ready */
  async wear(who) {
    const no = this.no = (this.no || 0) + 1, set = await (sets[who.g] ??= ClipSet.load(who.g, this.base)); if (no !== this.no || this.gone) return false; const L = who.fig.lods[0], old = this.a, a = new Actor(new Skel({ bones: who.fig.bones }, set), ROW); a.s = who.s || 1; a.smile = .4;
    if (old && this.g === who.g) { a.cur = old.cur; a.t = old.t; a.blink = old.blink; } else a.play('idle1', { t: 0 }); this.g = who.g; this.a = a;
    for (const m of this.meshes) { this.scene.remove(m); m.geometry.dispose(); m.material.dispose(); } this.meshes = [[0, L.i[0], false], [L.i[0], L.i[1], true], [L.i[0], L.i[1], true, true]].filter(q => q[1] && (!q[2] || who.maps.h)).map(([from, n, hair, soft]) => { const m = new THREE.Mesh(geometry(L, from, n), mat(who.maps, hair, soft)); m.frustumCulled = false; m.renderOrder = soft ? 3 : hair ? 2 : 1; this.scene.add(m); return m; }); this.strap(); return true;
  }
  /** the bag the character has on (src/life/bags.js), '' for none. It turns so that the bag can be seen, and front() turns it back, unless somebody has turned it by hand since */
  carry(kind) { if (kind === this.kind) return; this.kind = kind; this.strap(); const to = { utility: 2.45, laptop: -1.15 }[kind]; if (to) { this.turn(to); this.shows = 1; } else this.front(); }
  turn(to) { this.want = to + Math.round((this.want - to) / (Math.PI * 2)) * Math.PI * 2; }
  front() { if (this.shows) this.turn(.35); this.shows = 0; }
  strap() { if (this.bag) { this.scene.remove(this.bag); this.bag.geometry.dispose(); this.bag.material.dispose(); this.bag = null; } if (!isBag(this.kind) || !this.meshes[0]) return; const m = this.bag = new THREE.Mesh(fit({ lods: [{ ms: [this.meshes[0]] }], skel: this.a.k }, this.kind), bagMat()); m.frustumCulled = false; m.renderOrder = 1; this.scene.add(m); }
  /** plays a movement once, then stands again */
  do(name) { const a = this.a, c = a?.play(name, { fade: .25, t: 0 }); if (c) this.back = c.loop ? 4 : c.dur - .3; }
  draw(dt) {
    const c = this.canvas, w = c.clientWidth, h = c.clientHeight; if (!w || !h) return; const p = this.r.getPixelRatio(); if (c.width !== Math.floor(w * p) || c.height !== Math.floor(h * p)) this.r.setSize(w, h, false);
    this.yaw = ease(this.yaw, this.want, 9, dt); this.near = ease(this.near, this.close, 6, dt); const a = this.a; if (a) { if (this.back > 0 && (this.back -= dt) <= 0) a.play('idle1', { fade: .4 }); a.x = U.uO.value.x; a.z = U.uO.value.z; a.y = 0; a.yaw = this.yaw; a.step(dt); a.pose(dt, 0); uploadBones(); }
    // the whole figure, or head and shoulders; a narrow canvas needs more distance
    const k = this.near, high = 1.98 * (a?.s || 1), tall = high + (.50 - high) * k, y = .93 * (a?.s || 1) * (1 - k) + 1.60 * (a?.s || 1) * k, C = this.cam, asp = w / h, d = tall / 2 / Math.tan(10 * Math.PI / 180) * Math.max(1, .52 * (1 - k * .1) / asp); C.aspect = asp; C.position.set(0, y + .10 * (1 - k), d); C.lookAt(0, y, 0); C.updateProjectionMatrix(); C.updateMatrixWorld(); this.r.render(this.scene, C);
  }
  dispose() { this.gone = true; for (const f of this.offs || []) f(); for (const m of [...this.meshes, ...this.bag ? [this.bag] : []]) { m.geometry.dispose(); m.material.dispose(); } this.r.dispose(); this.r.forceContextLoss(); }
}
