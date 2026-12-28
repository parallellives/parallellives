// Blades of grass around you, wherever the ground is a lawn. Nobody has to say where that is: the ground is drawn from above into a small picture (what it is, its colour,
// how high it lies), and blades stand where that picture shows grass. So it works in every city, in parks, on verges and on hills, and never in a house, on a path or on a road.
import * as THREE from 'three';
import { U } from '../engine/gfx.js';
import { mats } from '../engine/mats.js';
import { COMMON, EYE } from '../engine/glsl.js';
import { L } from '../engine/mesher.js';
import { Pass } from '../engine/sky.js';
const G = THREE.GLSL3, N = 512, CUT = 32; // points of the picture, and of the small one that says which squares have any grass at all
const PATCH = .5; // metres: blades come in squares of this size
const RINGS = [ // up to how far (share of the whole), blades in a square, how wide and how high
  [.26, 88, 1, 1], [.58, 34, 1.7, 1.02], [1, 12, 3.2, 1.05]];
// what the ground is, seen from above: height, then the colour of a lawn, or nothing where there is none
const PLAN = [`in vec4 aL;out vec3 vN;out float vY;flat out int vL;out vec3 vC;void main(){vN=normal.xyz;vL=int(aL.x+.5);vC=aL.yzw/255.;vY=position.y;gl_Position=AT(position);}`,
  `precision highp float;in vec3 vN;in float vY;flat in int vL;in vec3 vC;out vec4 o;uniform float uBase;void main(){o=vec4(vL==${L.grass}&&vN.y>.6?.2+vC*.8:vec3(0),vY-uBase);}`];
export class Lawn {
  constructor(gfx) {
    this.gfx = gfx; this.at = new THREE.Vector3(1e9, 0, 0); this.t = 0; this.any = null; this.base = { value: 0 }; this.R = 0;
    this.rt = new THREE.WebGLRenderTarget(N, N, { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); this.few = new THREE.WebGLRenderTarget(CUT, CUT, { depthBuffer: false }); this.bytes = new Uint8Array(CUT * CUT * 4);
    this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 900); this.cam.up.set(0, 0, -1);
    const plan = o => new THREE.ShaderMaterial({ glslVersion: G, uniforms: { ...U, uBase: this.base }, vertexShader: EYE + PLAN[0], fragmentShader: PLAN[1], ...o });
    this.plan = new Map([[mats.ground, plan({})], [mats.wall, plan({ side: THREE.DoubleSide })], [mats.paved, plan({ polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -10, depthWrite: false })]]); this.plan.set(mats.marks, this.plan.get(mats.paved));
    this.small = new Pass(COMMON + `in vec2 vUv;out vec4 o;uniform sampler2D t;void main(){float s=0.;for(int i=0;i<16;i++)for(int j=0;j<16;j++)s=max(s,texelFetch(t,ivec2(gl_FragCoord.xy)*16+ivec2(i,j),0).r);o=vec4(s);}`, { t: { value: this.rt.texture } });
    this.uP = { value: new THREE.Vector4() }; this.uM = { value: new THREE.Vector4() }; this.rings = RINGS.map(r => this.ring(...r)); this.show(false);
    gfx.moved.push(() => { this.at.x = 1e9; });
  }
  ring(to, n, wide, high) {
    const g = new THREE.InstancedBufferGeometry(), p = [], b = [], ix = []; let seed = n * 7 + 1; const r = () => (seed = seed * 16807 % 2147483647) / 2147483647;
    for (let i = 0; i < n; i++) { const x = r() * PATCH, z = r() * PATCH, a = r() * 6.283, h = .55 + .75 * r() * r() + (r() < .06 ? .5 : 0), lean = .25 + .75 * r(), k = i * 5; for (const [s, t] of [[-1, 0], [1, 0], [-.8, .55], [.8, .55], [0, 1]]) { p.push(x, z, a); b.push(s * wide, t, h * high, lean); } ix.push(k, k + 1, k + 2, k + 1, k + 3, k + 2, k + 2, k + 3, k + 4); }
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('aB', new THREE.Float32BufferAttribute(b, 4)); g.setIndex(ix); const cap = 9000, I = new THREE.InstancedBufferAttribute(new Float32Array(cap * 2), 2); I.setUsage(THREE.DynamicDrawUsage); g.setAttribute('iP', I); g.instanceCount = 0;
    // the light is worked out for each point of a blade, not for each point of the picture: many thin things, all standing in much the same light
    const m = new THREE.ShaderMaterial({ glslVersion: G, side: THREE.DoubleSide, uniforms: { ...U, tPlan: { value: this.rt.texture }, uP: this.uP, uM: this.uM, uBase: this.base, tA: { value: null } }, vertexShader: EYE + COMMON + `in vec4 aB;in vec2 iP;uniform sampler2D tPlan;uniform vec4 uP,uM;uniform float uBase;out vec3 vC,vS,vP;
      void main(){vC=vec3(0);vS=vec3(0);vP=vec3(0);vR=vec3(0);gl_Position=vec4(2.,2.,2.,1.);
        float q=h21(mod(iP/${PATCH.toFixed(1)},512.));vec2 l=position.xy;if(q>.5)l=${PATCH.toFixed(1)}-l;if(fract(q*8.)>.5)l=l.yx;vec2 w=iP+l; // w: counted from uO
        vec2 uv=(w-uM.xy)*uM.z+.5;if(uv.x<0.||uv.y<0.||uv.x>1.||uv.y>1.)return;vec4 g=textureLod(tPlan,vec2(uv.x,1.-uv.y),0.);if(g.r<.1)return;
        vec2 R=w-uEye.xz;float D=length(R),far=smoothstep(uP.x,uP.x*.62,D);if(far<=0.)return;vec3 hh=h31(h21(mod(w*37.,511.))*991.);
        vec2 gr=R+uGO;vec4 A=textureLod(tDirt,gr/12.,3.),B=textureLod(tDirt,gr.yx/48.+.37,2.);float bare=smoothstep(.83,.95,B.a*.45+A.r*.55+.10*A.a);if(hh.x<bare)return;
        float H=(.030+.046*aB.z*(.55+.9*B.r))*far*(1.-.45*bare),W=.0032*(.8+.5*hh.y)*(1.+D*.05),t=aB.y,a=position.z+q*6.28;vec2 d=vec2(cos(a),sin(a)),s=vec2(-d.y,d.x);
        float wi=sin(uTime*1.7+w.x*.6+w.y*.4)*.5+sin(uTime*3.9+w.x*2.1-w.y*1.7)*.25;vec3 p=vec3(w.x,g.a+uBase,w.y);p.xz+=s*aB.x*W+(d*aB.w*.62*H+vec2(.8,.5)*wi*H*.34)*t*t;p.y+=H*t*(1.-.18*aB.w*t)-.006;
        gl_Position=ATO(p);vP=p+uO;vec3 tint=(g.rgb-.2)/.8;
        vec3 c=turf(vec3(.112,.140,.044)*tint*.95,A,B)*mix(.50,1.34,t)*(.80+.44*hh.z);c=mix(c,c*vec3(1.5,1.15,.8),step(.93,hh.y));
        vec3 vp=vec3((vP.xz-uVolA.xy)*uVolA.zw,sqrt(max(vP.y+.7,0.)/uVolH));vec4 v=textureLod(tVis,vp,0.),la=textureLod(tLampA,vp,0.);vec3 V=normalize(-vR);
        float nl=.35+.65*max(uSun.y,0.),back=pow(sat(dot(-V,uSun)),4.);vec3 sky=max(uSky0+uSky1*.9,0.)*sat(v.a*1.9)+uBounce*.3;
        vS=c*uSunCol*.32*(nl*max(uSun.y*1.25,.25)+t*.9*back*vec3(1.2,1.15,.4))*mix(1.,.72,uWet);vC=c*(sky*mix(.55,1.,t)+la.rgb*uLamp*.9+uLampCol*la.a*uInLamp*.7);
        for(int i=0;i<uHeadN;i++){vec3 e=uHeadP[i].xyz-vP;float m=dot(e,e);if(m<900.){float k=smoothstep(.80,.97,dot(-e,uHeadD[i].xyz)*inversesqrt(m));vC+=c*uHeadP[i].w*k*min(60./(m+2.),2.2)*.18;}}
        vC*=mix(1.,.72,uWet);}`,
      fragmentShader: COMMON + `in vec3 vC,vS,vP,vR;out vec4 o;
      float sh(vec3 p){if(uShS.z<.5)return 1.;const vec2 O=vec2(0);vec3 q=(uShM[0]*vec4(p+uSun*.03,1.)).xyz,r=(uShM[1]*vec4(p+uSun*.09,1.)).xyz,a=abs(q-.5),b=abs(r-.5);float s=textureGrad(tSh0,q,O,O),t=textureGrad(tSh1,r,O,O);return max(a.x,a.y)<.49&&q.z<1.?s:max(b.x,b.y)<.49&&r.z<1.?t:1.;}
      void main(){vec3 c=vC+vS*sh(vR),d=vP-uCam;float D=length(d),f=min(1.-exp(-uFog.x*exp(-max(uCam.y*uFog.y,-2.))*D),uFog.z);o=vec4(mix(c,mix(uFogCol,uFogSun,pow(sat(dot(d/max(D,.001),uSun)),8.)),f),1.);}` });
    const q = new THREE.Mesh(g, m); q.frustumCulled = false; q.matrixAutoUpdate = false; q.userData.noRefl = true; this.gfx.scene.add(q); return { to, q, g, I, n: 0, cap };
  }
  show(on) { for (const r of this.rings) r.q.visible = on && r.n > 0; }
  // the ground around the camera from above; done again when you have walked on a little, and now and then because a city is still being built around you
  look(c) {
    const g = this.gfx, r = g.r, k = this.cam, W = this.R * 1.3, O = U.uO.value, x = Math.round(c.x / 2) * 2, z = Math.round(c.z / 2) * 2, y = this.base.value = Math.round(c.y); this.at.set(x, c.y, z);
    k.left = k.bottom = -W; k.right = k.top = W; k.position.set(x, c.y + 400, z); k.lookAt(x, 0, z); k.updateProjectionMatrix(); k.updateMatrixWorld(); k.matrixWorldInverse.copy(k.matrixWorld).invert(); this.uM.value.set(x - O.x, z - O.z, 1 / (2 * W), 0);
    const sc = this.sc ??= new THREE.Scene(); sc.matrixAutoUpdate = false; sc.matrixWorldAutoUpdate = false; const l = [], hid = [], near = (this.box ??= new THREE.Box3()).set(new THREE.Vector3(x - W, -1e4, z - W), new THREE.Vector3(x + W, 1e4, z + W));
    for (const o of g.scene.children) { const m = o.isMesh && this.plan.get(o.material); if (!m || !o.geometry.attributes.aL || !o.visible && !o.userData.off) continue; const b = o.geometry.boundingBox; if (b && !near.intersectsBox(b)) continue; l.push([o, o.material]); o.material = m; } if (!l.length) { this.any = null; return; }
    sc.children = l.map(q => q[0]); const eye = U.uEye.value.clone(), ug = U.uGO.value.clone(), M = U.uShM.value.map(m => m.clone()); r.setRenderTarget(this.rt); r.setClearColor(0, 0); r.clear(); g.eye(k); r.render(sc, k); sc.children = []; for (const [o, m] of l) o.material = m; U.uEye.value.copy(eye); U.uGO.value.copy(ug); U.uShM.value.forEach((m, i) => m.copy(M[i]));
    this.small.render(r, this.few); const at = [x, z, W]; if (this.busy) return; this.busy = true; r.readRenderTargetPixelsAsync(this.few, 0, 0, CUT, CUT, this.bytes).then(() => { this.busy = false; const s = new Uint8Array(CUT * CUT); let n = 0; for (let i = 0; i < s.length; i++) if (this.bytes[i * 4]) { s[i] = 1; n++; } this.any = n ? { s, at } : null; }).catch(() => { this.busy = false; }); g.free();
  }
  update(dt, on = true) {
    const g = this.gfx, c = g.cam, p = c.position, R = g.T.lawn; if (!R || !on) { this.show(false); return; } if (R !== this.R) { this.R = R; this.at.x = 1e9; this.any = null; } this.uP.value.x = R;
    this.t += dt; const gone = Math.hypot(p.x - this.at.x, p.z - this.at.z); if (gone > 3.5 || Math.abs(p.y - this.at.y) > 6 || this.t > 2.5) { this.t = 0; this.look(p); }
    const A = this.any; if (!A) { this.show(false); return; }
    // the squares in front of the camera that have grass, nearest ring first
    const O = U.uO.value, e = c.matrixWorld.elements, fx = -e[8], fz = -e[10], fl = Math.hypot(fx, fz) || 1, down = Math.abs(e[9]) > .75, half = Math.min(1.5, Math.atan(Math.tan(c.fov * Math.PI / 360) * c.aspect) + .12), cs = Math.cos(half), [ax, az, W] = A.at, n = Math.ceil(R / PATCH), i0 = Math.floor(p.x / PATCH), j0 = Math.floor(p.z / PATCH); for (const r of this.rings) r.n = 0;
    for (let i = -n; i < n; i++) for (let j = -n; j < n; j++) {
      const x = (i0 + i) * PATCH, z = (j0 + j) * PATCH, dx = x + PATCH / 2 - p.x, dz = z + PATCH / 2 - p.z, d = Math.sqrt(dx * dx + dz * dz); if (d > R) continue; if (d > 1.6 && !down && (dx * fx + dz * fz) / fl < d * cs - .5) continue;
      const u = Math.floor((dx + p.x - ax + W) / (2 * W) * CUT), v = Math.floor((dz + p.z - az + W) / (2 * W) * CUT); if (u < 0 || v < 0 || u >= CUT || v >= CUT || !A.s[(CUT - 1 - v) * CUT + u]) continue; const q = d < R * this.rings[0].to ? this.rings[0] : d < R * this.rings[1].to ? this.rings[1] : this.rings[2]; if (q.n >= q.cap) continue; q.I.array[q.n * 2] = x - O.x; q.I.array[q.n * 2 + 1] = z - O.z; q.n++; }
    for (const r of this.rings) { r.g.instanceCount = r.n; if (r.n) { r.I.clearUpdateRanges(); r.I.addUpdateRange(0, r.n * 2); r.I.needsUpdate = true; } } this.show(true);
  }
}
