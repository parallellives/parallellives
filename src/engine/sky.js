// Sky: atmosphere and ray-marched clouds painted into a panorama a strip at a time, plus the light they give.
import * as THREE from 'three';
import { COMMON } from './glsl.js';
export const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const quadGeo = new THREE.BufferGeometry(); quadGeo.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
export class Pass {
  constructor(fs, uniforms = {}, o = {}) {
    this.u = uniforms;
    this.mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms, depthTest: false, depthWrite: false, ...o,
      vertexShader: 'out vec2 vUv;void main(){vUv=position.xy*.5+.5;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: fs });
    this.scene = new THREE.Scene(); const m = new THREE.Mesh(quadGeo, this.mat); m.frustumCulled = false; this.scene.add(m);
  }
  render(r, target, layer) { r.setRenderTarget(target, layer ?? 0); r.render(this.scene, quadCam); }
}
const ATMOS = /* glsl */`
const float RE=6371e3,RA=6471e3; const vec3 BR=vec3(5.8e-6,13.5e-6,33.1e-6);
float sph(vec3 o,vec3 d,float r){float b=dot(o,d),c=dot(o,o)-r*r,h=b*b-c;return h<0.?-1.:-b+sqrt(h);}
vec2 dens(float h){return vec2(exp(-h/8000.),exp(-h/1300.));}
vec2 od(vec3 o,vec3 d){float l=sph(o,d,RA);vec2 s=vec2(0);for(int i=0;i<6;i++){vec3 p=o+d*l*(float(i)+.5)/6.;s+=dens(max(length(p)-RE,0.));}return s*l/6.;}
vec3 trans(vec3 o,vec3 d,float mie){float b=dot(o,d);float g=sqrt(max(dot(o,o)-b*b,0.));float sh=b<0.?smoothstep(RE-9e3,RE+2e3,g):1.;vec2 t=od(o,d);return exp(-(BR*t.x+mie*1.1*t.y+vec3(.65,1.88,.085)*1e-6*t.x*.9))*sh;}
vec3 atmos(vec3 d,vec3 sun,float mie){
  d.y=max(d.y,.003);d=normalize(d);vec3 o=vec3(0,RE+60.,0);float l=sph(o,d,RA);float mu=dot(d,sun);
  float pr=.0596831*(1.+mu*mu),g=.78,pm=.1193662*(1.-g*g)*(1.+mu*mu)/((2.+g*g)*pow(1.+g*g-2.*g*mu,1.5));
  vec3 sR=vec3(0),sM=vec3(0),ms=vec3(0);vec2 acc=vec2(0);float pt=0.;
  for(int i=0;i<18;i++){float t=l*pow((float(i)+1.)/18.,2.);float dt=t-pt;vec3 p=o+d*(pt+dt*.5);pt=t;float h=max(length(p)-RE,0.);vec2 q=dens(h)*dt;acc+=q*.5;
    vec3 T=exp(-(BR*acc.x+mie*1.1*acc.y));acc+=q*.5;vec3 S=trans(p,sun,mie);sR+=q.x*T*S;sM+=q.y*T*S;ms+=(q.x*BR+q.y*mie)*T*(.06*S+.05*trans(p,vec3(0,1,0),mie)*smoothstep(-.18,.25,sun.y));}
  return 21.*(sR*BR*pr+sM*mie*pm+ms*.22);
}`;
const PANO = COMMON + ATMOS + /* glsl */`
in vec2 vUv; out vec4 o; uniform sampler3D tNoise; uniform vec3 uSunD,uMoonD,uCityGlow; uniform float uCover,uMie,uDark,uT,uSteps;
float cloud(vec3 p,bool hi){float h=(p.y-1300.)/1500.;if(h<0.||h>1.)return 0.;vec3 q=p+vec3(uT*9.,0,uT*4.);{vec2 z=texture(tNoise,q*.00029+.3).rg-.5;q+=vec3(z.x,z.y*.35,z.y)*620.;} // pushed about, or every cloud is a round potato
  float b=texture(tNoise,q*.00011).r;float d=b*smoothstep(0.,.12,h)*smoothstep(1.,.35,h);d=smoothstep(1.-uCover,1.-uCover+.32,d);
  if(d<=0.)return 0.;float e=texture(tNoise,q*.00062).g;if(hi)e=e*.58+texture(tNoise,q*.0021).g*.27+texture(tNoise,q*.0057).g*.15;return max(d-e*.50*(1.-d*.62),0.);}
void main(){
  float az=(vUv.x-.5)*2.*PI,el=vUv.y*vUv.y*PI*.5;vec3 d=vec3(sin(az)*cos(el),sin(el),cos(az)*cos(el));
  vec3 day=atmos(d,uSunD,uMie);float up=sat(d.y);
  vec3 night=vec3(.0021,.0032,.0062)*(1.+.6*(1.-up))+uCityGlow*pow(1.-up,3.)*(1.+uCover);vec3 moon=vec3(.5,.62,.85)*.05*smoothstep(-.05,.15,uMoonD.y)*smoothstep(.05,-.12,uSunD.y);
  vec3 c=day+night+moon*(.03+.25*pow(sat(dot(d,uMoonD)),24.));
  c=mix(c,vec3(dot(c,vec3(.3,.5,.2)))*vec3(.92,.97,1.04)*.9,uDark*.75);
  vec3 sunT=trans(vec3(0,RE+2000.,0),uSunD,uMie)*21.;float sunUp=smoothstep(-.09,.02,uSunD.y);
  vec3 skyA=mix(vec3(.010,.013,.022),atmos(normalize(vec3(uSunD.x*.2,1.,uSunD.z*.2)),uSunD,uMie),.9)+moon*.4+uCityGlow*1.6;
  float T=1.;vec3 L=vec3(0);float dist=0.;
  if(d.y>.012){float t0=1300./d.y,t1=min(2800./d.y,t0+9000.);float n=uSteps;float st=(t1-t0)/n;float t=t0+st*h21(gl_FragCoord.xy);float mu=dot(d,uSunD);
    float ph=mix(.0796*(1.-.4)/pow(1.36-1.2*mu,1.5)*1.6+.05,.0796,.35)+.35*pow(sat(mu),40.)*.6;
    for(float i=0.;i<n;i++){vec3 p=d*t;float a=cloud(p,true);if(a>.004){if(dist==0.)dist=t;float s=0.;float ls=70.;vec3 q=p;for(int j=0;j<4;j++){q+=uSunD*ls;s+=cloud(q,false)*ls;ls*=1.9;}
        float hh=(p.y-1300.)/1500.;float bt=exp(-s*.011)*.85+exp(-s*.0022)*.34;float pw=1.-.72*exp(-a*9.);
        vec3 li=sunT*sunUp*bt*ph*pw*1.05+skyA*(.75+.75*hh)*1.35+sunT*sunUp*.022+moon*.6*exp(-s*.004)+uCityGlow*2.2*(1.-hh);li*=mix(1.,.46,uDark);
        float dt=exp(-a*st*.0105);L+=T*li*(1.-dt);T*=dt;if(T<.02)break;}t+=st;}}
  float hz=exp(-max(dist-6000.,0.)*.00006)*smoothstep(.012,.10,d.y);vec3 cc=L+c*T;c=mix(c,cc,hz);
  o=vec4(c,mix(1.,T,hz));
}`;
export const SKYFN = /* glsl */`
vec4 pano(sampler2D t,vec3 d){float az=atan(d.x,d.z)/(2.*PI)+.5;float v=sqrt(sat(asin(clamp(d.y,-1.,1.))/(PI*.5)));return textureLod(t,vec2(az,max(v,.004)),0.);}`;
const DOME = COMMON + SKYFN + /* glsl */`
in vec3 vD; out vec4 o; uniform sampler2D tP0,tP1; uniform float uMix; uniform vec3 uSunD,uMoonD,uDisc; uniform float uLow;
void main(){vec3 d=normalize(vD);vec4 a=mix(pano(tP0,d),pano(tP1,d),uMix);vec3 c=a.rgb;float clr=a.a;
  if(uLow<.5){float mu=dot(d,uSunD);c+=uDisc*clr*(smoothstep(.99985,.99993,mu)*60.+.012*pow(sat(mu),900.)*8.);
    float m=dot(d,uMoonD);if(m>.9996){vec3 x=normalize(cross(uMoonD,vec3(0,1,0))),y=cross(x,uMoonD);vec2 q=vec2(dot(d,x),dot(d,y))/.0135;float r=dot(q,q);float n=.75+.35*fbm(q*2.2+4.);c+=vec3(.95,.97,1.)*n*smoothstep(1.,.93,r)*.55*clr*smoothstep(.12,-.05,uSunD.y);}
    float st=smoothstep(-.02,-.16,uSunD.y)*clr;if(st>.0&&d.y>.02){vec3 q=d*170.;vec3 i=floor(q);float h=h21(i.xy+i.z*57.);if(h>.9925){vec3 f=fract(q)-.5;float tw=.7+.3*sin(uTime*3.+h*900.);c+=vec3(.9,.95,1.)*smoothstep(.16,.0,length(f))*st*tw*.35*(h-.9925)*130.*smoothstep(.02,.3,d.y);}}}
  if(d.y<0.){c=mix(c,uFogCol,sat(-d.y*8.));}
  c=mix(c,mix(uFogCol,uFogSun,pow(sat(dot(d,uSunD)),8.)),sat(exp(-max(d.y,0.)*(9.-6.*uFog.z))*uFog.z*min(uFog.x*260.,1.)));
  o=vec4(c,1.);}`;

function noise3D(n = 48) { // tileable: r = billowy shapes, g = eroding detail
  const D = new Uint8Array(n * n * n * 2), R = s => { let a = s; return () => (a = (a * 16807) % 2147483647) / 2147483647; };
  const cells = (f, seed) => { const r = R(seed), p = new Float32Array(f * f * f * 3); for (let i = 0; i < p.length; i++) p[i] = r(); return p; };
  const worley = (p, f, x, y, z) => { const X = x * f, Y = y * f, Z = z * f, ix = X | 0, iy = Y | 0, iz = Z | 0; let m = 9;
    for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let c = -1; c < 2; c++) { const i = (((ix + a + f) % f) + ((iy + b + f) % f) * f + ((iz + c + f) % f) * f * f) * 3, dx = ix + a + p[i] - X, dy = iy + b + p[i + 1] - Y, dz = iz + c + p[i + 2] - Z; m = Math.min(m, dx * dx + dy * dy + dz * dz); }
    return 1 - Math.min(1, Math.sqrt(m)); };
  const C = [[3, 11], [6, 23], [12, 37], [8, 51], [16, 77]].map(([f, s]) => [cells(f, s), f]);
  for (let z = 0, i = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const a = x / n, b = y / n, c = z / n, w = k => worley(C[k][0], C[k][1], a, b, c);
    D[i++] = 255 * Math.min(1, (w(0) * .56 + w(1) * .28 + w(2) * .16) * 1.22); D[i++] = 255 * (1 - (w(3) * .62 + w(4) * .38)); }
  const t = new THREE.Data3DTexture(D, n, n, n); t.format = THREE.RGFormat; t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}
let W = 1024, H = 384, STRIPS = 24; // the panorama, and in how many strips it is painted, one for each picture of the game
export class Sky {
  constructor(U) {
    const rt = () => { const t = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, depthBuffer: false }); t.texture.wrapS = THREE.RepeatWrapping; return t; };
    this.rt = [rt(), rt(), rt()]; this.k = 0; this.strip = 0; this.fade = 1; this.ready = false;
    this.pu = { ...U, tNoise: { value: noise3D() }, uSunD: { value: new THREE.Vector3(0, 1, 0) }, uMoonD: { value: new THREE.Vector3(0, 1, 0) }, uCityGlow: { value: new THREE.Vector3() }, uCover: { value: .4 }, uMie: { value: 6e-6 }, uDark: { value: 0 }, uT: { value: 0 }, uSteps: { value: 40 } };
    this.pass = new Pass(PANO, this.pu);
    this.du = { ...U, tP0: { value: this.rt[0].texture }, tP1: { value: this.rt[0].texture }, uMix: { value: 1 }, uSunD: { value: new THREE.Vector3() }, uMoonD: this.pu.uMoonD, uDisc: { value: new THREE.Vector3() }, uLow: { value: 0 } };
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: this.du, side: THREE.BackSide, depthWrite: false, depthTest: true,
      vertexShader: 'out vec3 vD;void main(){vD=position;vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position*100.,1.);gl_Position=p.xyww;}', fragmentShader: DOME }));
    this.dome.frustumCulled = false; this.dome.renderOrder = 5;
    this.small = new THREE.WebGLRenderTarget(16, 8, { type: THREE.FloatType, depthBuffer: false });
    this.downU = { ...U, t: { value: null } };
    this.down = new Pass(COMMON + `in vec2 vUv;out vec4 o;uniform sampler2D t;void main(){vec3 s=vec3(0);for(int i=0;i<8;i++)for(int j=0;j<6;j++)s+=min(textureLod(t,vUv+(vec2(i,j)-vec2(3.5,2.5))/vec2(128.,48.),0.).rgb,vec3(30.));o=vec4(s/48.,1.);}`, this.downU);
    this.buf = new Float32Array(16 * 8 * 4); this.light = { zen: new THREE.Vector3(.3, .5, .9), avg: new THREE.Vector3(.3, .5, .9), hor: new THREE.Vector3(.5, .6, .7) };
  }
  // strong cards get a finer one. True: it changed, and everything has to be painted anew
  fine(on) { const w = on ? 2048 : 1024; if (w === W) return false; W = w; H = on ? 640 : 384; STRIPS = on ? 48 : 24; for (const t of this.rt) { t.scissorTest = false; t.setSize(W, H); } this.strip = 0; return true; }
  // st: {sun, moon, cover, mie, dark, glow, t}
  set(st) { this.pu.uMoonD.value.copy(st.moon); this.next = st; }
  step(r, all) {
    if (all) { this.strip = 0; this.fade = 1; } const n = all ? STRIPS : 1, back = this.rt[(this.k + 1) % 3];
    for (let i = 0; i < n; i++) {
      if (this.strip === 0) { if (this.fade < 1 && !all) return; const s = this.next, p = this.pu; p.uSunD.value.copy(s.sun); p.uCover.value = s.cover; p.uMie.value = s.mie; p.uDark.value = s.dark; p.uCityGlow.value.copy(s.glow); p.uT.value = s.t; }
      const w = W / STRIPS; back.viewport.set(0, 0, W, H); back.scissorTest = true; back.scissor.set(Math.floor(this.strip * w), 0, Math.ceil(w) + 1, H);
      this.pass.render(r, back);
      if (++this.strip === STRIPS) { this.strip = 0; back.scissorTest = false; this.du.tP0.value = this.rt[this.k].texture; this.du.tP1.value = back.texture; this.k = (this.k + 1) % 3; this.du.uMix.value = this.fade = all ? 1 : 0; /* at once: else the new sky would flash up for one picture before it is blended in */ this.measure(r, back.texture, all); }
    }
  }
  measure(r, tex, sync) {
    if (this.ready && !sync && (this.mn = (this.mn || 0) + 1) % 6) return; // reading back from the graphics card is slow, and daylight changes slowly
    this.downU.t.value = tex; this.down.render(r, this.small); const done = () => { const b = this.buf, L = this.light, z = [0, 0, 0], a = [0, 0, 0], h = [0, 0, 0]; let za = 0, aa = 0, ha = 0;
      for (let j = 0; j < 8; j++) { const v = (j + .5) / 8, el = v * v * Math.PI / 2, w = Math.cos(el) * v; for (let i = 0; i < 16; i++) for (let c = 0; c < 3; c++) { const x = b[(j * 16 + i) * 4 + c], s = Math.sin(el); z[c] += x * w * s; za += w * s / 3; a[c] += x * w; aa += w / 3; if (j < 3) { h[c] += x * w; ha += w / 3; } } }
      L.zen.fromArray(z.map(x => x / za)); L.avg.fromArray(a.map(x => x / aa)); L.hor.fromArray(h.map(x => x / ha)); this.ready = true; };
    if (!this.ready || sync) { r.readRenderTargetPixels(this.small, 0, 0, 16, 8, this.buf); done(); } else { r.readRenderTargetPixelsAsync(this.small, 0, 0, 16, 8, this.buf).then(done).catch(() => {}); const gl = r.getContext(); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); /* or whoever reads next, before this has arrived, gets an error */ }
  }
  tick(dt) { this.fade = Math.min(1, this.fade + dt / 1.2); this.du.uMix.value = this.fade; }
}
// how much of the sun gets through the air at a given height, for the direct light (same model as the shader)
export function sunLight(y, mie, out) {
  const B = [5.8e-6, 13.5e-6, 33.1e-6], O = [.65e-6, 1.88e-6, .085e-6], e = Math.max(y, -.06), am = 1 / (Math.max(e, 0) + .15 * Math.pow(93.885 - Math.acos(Math.max(e, 0)) * 180 / Math.PI, -1.253)), s = Math.min(1, Math.max(0, (y + .055) / .07));
  for (let i = 0; i < 3; i++) out.setComponent(i, Math.exp(-(B[i] * 8000 + O[i] * 7000 + mie * 1.1 * 1300) * am) * s); return out;
}
