// Renderer: shadow cascades, light volumes, reflections, post-processing and automatic quality.
import * as THREE from 'three';
import { COMMON, VOL } from './glsl.js';
import { Pass, Sky, sunLight } from './sky.js';
const V3 = THREE.Vector3, T4 = new THREE.Matrix4();
THREE.ColorManagement.enabled = false;
export const TIERS = [
  // ao: how many directions and steps the shading in corners looks in; rays: beams of light when you look towards the sun; res: how large the pictures of the residents are (src/life/residents.js), 1 is as large as a player's; lawn: how far blades of grass stand around you (src/world/lawn.js)
  { name: 'Low', scale: .72, shadow: 1024, msaa: 0, ao: 0, refl: 0, people: 26, res: .5, cars: 14, clouds: 22, rays: 0, lawn: 0 },
  { name: 'Medium', scale: .85, shadow: 1536, msaa: 2, ao: [2, 3], refl: .33, people: 40, res: .5, cars: 20, clouds: 30, rays: 0, lawn: 9 },
  { name: 'High', scale: 1, shadow: 2048, msaa: 4, ao: [3, 5], refl: .5, people: 56, res: .75, cars: 26, clouds: 44, rays: 1, lawn: 22 },
  { name: 'Ultra', scale: 1.25, shadow: 3072, msaa: 4, ao: [4, 6], refl: .7, people: 76, res: .75, cars: 32, clouds: 60, rays: 1, lawn: 32 },
];
export const U = {
  uCam: { value: new V3 }, uO: { value: new V3 }, uEye: { value: new V3 }, uSun: { value: new V3(0, 1, 0) }, uSunCol: { value: new V3 }, uSky0: { value: new V3 }, uSky1: { value: new V3 }, uBounce: { value: new V3 },
  uFogCol: { value: new V3 }, uFogSun: { value: new V3 }, uFog: { value: new THREE.Vector4(.0004, .02, .9, 0) }, uLampCol: { value: new V3(1, .80, .56) },
  uTime: { value: 0 }, uWet: { value: 0 }, uRain: { value: 0 }, uNight: { value: 0 }, uLamp: { value: 0 }, uInLamp: { value: 1 }, uHour: { value: 12 }, uMirrorY: { value: -999 },
  uVolA: { value: new THREE.Vector4(VOL.x, VOL.z, 1 / VOL.w, 1 / VOL.d) }, uVolH: { value: VOL.h }, tVis: { value: null }, tLampA: { value: null }, tLampD: { value: null },
  tDirt: { value: null }, uGO: { value: new THREE.Vector2() }, tEnv: { value: null }, uEnvMip: { value: 5 }, tSh0: { value: null }, tSh1: { value: null }, tSh2: { value: null }, uShM: { value: [0, 1, 2].map(() => new THREE.Matrix4) }, uShS: { value: new THREE.Vector4(1 / 2048, 1, 0, 0) },
  tCoast: { value: null }, uCoast: { value: new THREE.Vector4(0, 0, 1, 1) }, uShore: { value: 0 }, uSeaO: { value: new THREE.Vector2() }, uMist: { value: 0 }, // places by the sea (src/world/land.js): how deep the water is, 1 when there is such a place, where the waves are counted from, mist over the open sea
  tRefl: { value: null }, uRefl: { value: new THREE.Vector4(1, 1, 0, 0) }, uHeadP: { value: Array.from({ length: 6 }, () => new THREE.Vector4) }, uHeadD: { value: Array.from({ length: 6 }, () => new THREE.Vector4) }, uHeadN: { value: 0 }, uRoomA: { value: new THREE.Vector4(0, 0, 0, 0) }, uRoomB: { value: new THREE.Vector4(1, 1, 1, .8) }, uRoomF: { value: new THREE.Vector4(0, 0, 0, 0) }, uRoomC: { value: new THREE.Vector4(1, .84, .66, .16) }, uHallF: { value: new THREE.Vector4(0, 0, 0, 1) }, uHallG: { value: new THREE.Vector4(1, 3, 0, 0) },
  uDeep: { value: new THREE.Vector4(0, 1, 1.15, 5) }, uDeepC: { value: new V3(1, .95, .87) }, uHoleN: { value: 0 }, uHole: { value: Array.from({ length: 10 }, () => new THREE.Vector4(1e6, 1e6, 0, 1)) },
  uWinN: { value: 0 }, uWinT: { value: 6 }, uWinS: { value: new THREE.Vector4 }, ...Object.fromEntries('ABCFG'.split('').map(k => ['uWin' + k, { value: Array.from({ length: 8 }, () => new THREE.Vector4) }])),
};
const FULL = `in vec2 vUv;out vec4 o;`;
import { Ready } from './ready.js';
// on hills the light is worked out for points above the ground, never for points inside it (0 where it is flat)
const GROUND = `uniform sampler2D tCoast;uniform vec4 uCoast;uniform float uShore;float ground(vec2 p){return uShore>.5?max(-2.1-textureLod(tCoast,(p-uCoast.xy)*uCoast.zw,0.).r,0.)*step(max(abs((p.x-uCoast.x)*uCoast.z-.5),abs((p.y-uCoast.y)*uCoast.w-.5)),.5):0.;}`;
export class Gfx {
  constructor(canvas) {
    const r = this.r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', alpha: false, stencil: false });
    r.outputColorSpace = THREE.LinearSRGBColorSpace; r.toneMapping = THREE.NoToneMapping; r.autoClear = false; r.info.autoReset = false;
    r.getContext().getExtension('EXT_color_buffer_float'); this.aniso = Math.min(8, r.capabilities.getMaxAnisotropy());
    this.scene = new THREE.Scene(); this.scene.matrixAutoUpdate = false; this.cam = new THREE.PerspectiveCamera(58, 1, .08, 2400);
    this.sky = new Sky(U); this.scene.add(this.sky.dome); this.casters = []; this.moved = []; this.split = false; this.fast = false; this.tier = 2; this.scale = 1; this.frame = 0; this.env = 0; this.exposure = 1; this.grade = { sat: 1.06, con: 1.06, warm: 0, vig: .25, dof: 0, focus: 4 };
    const dummy = new THREE.DataTexture(new Float32Array([1]), 1, 1, THREE.DepthFormat, THREE.FloatType);
    this.sh = [0, 1, 2].map(() => ({ cam: new THREE.OrthographicCamera, rt: null, r: 0 })); this.build();
    this.cube = new THREE.WebGLCubeRenderTarget(128, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true });
    this.cubeCam = new THREE.PerspectiveCamera(-90, 1, .5, 900); this.cubeCam.layers.mask = 3; U.tEnv.value = this.cube.texture; this.cubeFace = 0;
    this.expRT = [0, 1].map(() => new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false })); this.ek = 0;
    this.passes(); this.dirt(); this.setTier(2); this.ready = new Ready(this);
  }
  build() { }
  // one picture of wear for all grounds and walls, made once: soft unevenness, cracks, spots, fine grain. It repeats, so it can be laid anywhere and at any size
  dirt() {
    const rt = new THREE.WebGLRenderTarget(1024, 1024, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 4 });
    new Pass(COMMON + FULL + `float th(vec2 p,float n){return h21(mod(p,n)+n*3.1);}
      float tn(vec2 p,float n){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(th(i,n),th(i+vec2(1,0),n),f.x),mix(th(i+vec2(0,1),n),th(i+vec2(1,1),n),f.x),f.y);}
      float tf(vec2 u,float n){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*tn(u*n,n);n*=2.;a*=.5;}return s/.97;}
      vec2 pt(vec2 i,float n){vec2 q=mod(i,n)+n*1.7;return vec2(h21(q),h21(q.yx+31.7));}
      float crack(vec2 p,float n){vec2 i=floor(p),f=fract(p),mg=vec2(0),mr=vec2(0);float d=9.;for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){vec2 g=vec2(x,y),r=g+pt(i+g,n)-f;float l=dot(r,r);if(l<d){d=l;mr=r;mg=g;}}d=9.;for(int y=-2;y<3;y++)for(int x=-2;x<3;x++){vec2 g=mg+vec2(x,y),r=g+pt(i+g,n)-f;if(dot(mr-r,mr-r)>1e-5)d=min(d,dot(.5*(mr+r),normalize(r-mr)));}return d;}
      float spots(vec2 u,float n,float lo,float hi,float many,float soft){vec2 p=u*n,i=floor(p),f=fract(p);vec2 q=mod(i,n)+n*.7;float r=mix(lo,hi,h21(q+3.));vec2 c=mix(vec2(r*1.6),vec2(1.-r*1.6),vec2(h21(q+5.),h21(q+11.)));vec2 e=f-c;float w=atan(e.y,e.x);return step(h21(q+17.),many)*smoothstep(r,r*soft,length(e)*(1.+.13*sin(w*3.+q.x)+.09*sin(w*7.+q.y)));}
      void main(){vec2 u=vUv,w=vec2(tf(u,8.),tf(u+.37,8.))-.5,w2=vec2(tn(u*40.,40.),tn(u*40.+9.,40.))-.5;float n=tf(u+.61,4.);
        float a=smoothstep(.0075,.002,crack(u*5.+w*1.1+w2*.07,5.))*smoothstep(.46,.56,tf(u+.21,6.)),b=smoothstep(.02,.006,crack(u*26.+w*2.+w2*.2,26.))*smoothstep(.60,.70,tf(u+.77,5.));
        float s=max(max(spots(u,24.,.03,.055,.4,.6)*.55,spots(u+.13,31.,.03,.06,.3,.6)*.4),max(spots(u+.4,5.,.10,.24,.5,.1)*.75,spots(u+.7,9.,.06,.2,.35,.15)*.6)*(.55+.9*tn(u*90.,90.)));
        o=vec4(sat((n-.5)*1.9+.5),sat(a*.9+b*.55),sat(s),tf(u+.5,32.));}`, { ...U, tDirt: { value: null } }).render(this.r, rt); U.tDirt.value = rt.texture; this.r.setRenderTarget(null);
  }
  setTier(i) {
    this.tier = i = Math.max(0, Math.min(3, i)); const T = this.T = TIERS[i];
    for (const s of this.sh) { s.rt?.dispose(); s.rt?.depthTexture?.dispose(); const d = new THREE.DepthTexture(T.shadow, T.shadow, THREE.UnsignedIntType); d.compareFunction = THREE.LessEqualCompare; d.minFilter = d.magFilter = THREE.LinearFilter;
      s.rt = new THREE.WebGLRenderTarget(T.shadow, T.shadow, { depthTexture: d, format: THREE.RedFormat, type: THREE.UnsignedByteType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); s.fresh = false; this.r.setRenderTarget(s.rt); this.r.clear(); }
    this.r.setRenderTarget(null);
    U.tSh0.value = this.sh[0].rt.depthTexture; U.tSh1.value = this.sh[1].rt.depthTexture; U.tSh2.value = this.sh[2].rt.depthTexture; U.uShS.value.x = 1 / T.shadow; this.sky.pu.uSteps.value = T.clouds; if (this.sky.fine(this.tier > 1) && this.sky.next) this.sky.step(this.r, true); this.size();
  }
  size(force) {
    const w = innerWidth, h = innerHeight, px = Math.min(devicePixelRatio || 1, 2), T = this.T; if (!w || !h) return;
    const f = Math.min(T.scale * this.scale * px, 2560 / w), W = Math.max(320, Math.round(w * f)), H = Math.max(200, Math.round(h * f));
    const out = Math.min(px, 2560 / w), cv = this.r.domElement, cw = Math.round(w * out), ch = Math.round(h * out); this.r.setPixelRatio(1); if (cv.width !== cw || cv.height !== ch) this.r.setSize(cw, ch, false); /* only when it has really changed: this wipes the picture */ this.cam.aspect = w / h; this.cam.updateProjectionMatrix();
    if (!force && this.W === W && this.H === H && this.ms === T.msaa) return; this.W = W; this.H = H; this.ms = T.msaa;
    for (const k of ['main', 'aoA', 'aoB', 'refl', 'ldr', 'ray']) { this[k]?.depthTexture?.dispose(); this[k]?.dispose(); } this.bl?.forEach(b => b.forEach(x => x.dispose()));
    const D = new THREE.DepthTexture(W, H, THREE.UnsignedIntType); D.minFilter = D.magFilter = THREE.NearestFilter;
    this.main = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: T.msaa, depthTexture: D });
    const lin = { depthBuffer: false, type: THREE.HalfFloatType }; this.aoA = new THREE.WebGLRenderTarget(W >> 1, H >> 1, { depthBuffer: false }); this.aoB = this.aoA.clone();
    this.ldr = new THREE.WebGLRenderTarget(W, H, { depthBuffer: false }); this.ray = new THREE.WebGLRenderTarget(W >> 2, H >> 2, { depthBuffer: false });
    this.refl = new THREE.WebGLRenderTarget(Math.max(8, Math.round(W * (T.refl || .1))), Math.max(8, Math.round(H * (T.refl || .1))), { type: THREE.HalfFloatType }); U.tRefl.value = this.refl.texture; U.uRefl.value.x = 1 / W; U.uRefl.value.y = 1 / H;
    this.bl = []; for (let i = 0, a = W >> 1, b = H >> 1; i < 6 && a > 8 && b > 8; i++, a >>= 1, b >>= 1) this.bl.push([new THREE.WebGLRenderTarget(a, b, lin), new THREE.WebGLRenderTarget(a, b, lin)]);
  }
  free() { const gl = this.r.getContext(); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); } // after a readRenderTargetPixelsAsync: or whoever reads next, before it has arrived, gets an error
  passes() {
    const v = x => ({ value: x });
    this.ao = new Pass(COMMON + FULL + `uniform sampler2D tD;uniform vec2 uPx;uniform ivec2 uN;uniform mat4 uIP;uniform vec4 uPr;
      float dz(vec2 u){float z=textureLod(tD,u,0.).r;return uPr.x*uPr.y/(uPr.y-z*(uPr.y-uPr.x));}
      vec3 vp(vec2 u){u=(floor(u/uPx+.01)+.5)*uPx;float z=dz(u);return vec3((u*2.-1.)*uPr.zw*z,-z);} // the middle of a point of the picture: place and depth must belong together, or the sea and the sand darken themselves
      void main(){vec3 p=vp(vUv);if(-p.z>140.){o=vec4(.5,1,0,1);return;}
        vec3 a=vp(vUv+vec2(uPx.x,0))-p,b=p-vp(vUv-vec2(uPx.x,0)),c=vp(vUv+vec2(0,uPx.y))-p,d=p-vp(vUv-vec2(0,uPx.y));
        vec3 n=normalize(cross(abs(a.z)<abs(b.z)?a:b,abs(c.z)<abs(d.z)?c:d));
        // how much of the half-circle above the surface is open, in a few slices through the line of sight (after Jimenez and others, "Practical Realtime Strategies for Accurate Indirect Occlusion")
        float R=mix(.9,3.4,sat(-p.z/60.));float sr=R/(-p.z)/uPr.w*.5;sr=min(sr,.26);if(sr<uPx.y*1.5){o=vec4(.5,1,0,1);return;}
        vec3 V=normalize(-p);ivec2 g4=ivec2(gl_FragCoord.xy)&3;int e4=g4.x^g4.y,b4=((e4&1)<<3)|((g4.y&1)<<2)|(e4&2)|(g4.y>>1);float ph=(float(b4)+.5)/16.,jt=(float((b4*5+3)&15)+.5)/16.,s=0.; /* sixteen different points in a square of 4 by 4: the blur, just as wide, takes all of them together, and nothing is left of the pattern */
        for(int i=0;i<uN.x;i++){float an=(float(i)+ph)*PI/float(uN.x);vec2 dc=vec2(cos(an),sin(an)),dr=dc*vec2(uPx.x/uPx.y,1.);
          vec3 T=vec3(dc,0.);T=T-V*dot(T,V);vec3 ax=normalize(cross(T,V)),pn=n-ax*dot(n,ax);float pl=length(pn)+1e-4,g=sign(dot(T,pn))*acos(clamp(dot(pn,V)/pl,-1.,1.));
          for(int k=0;k<2;k++){float sg=k==0?1.:-1.,h=-1.;for(int j=0;j<uN.y;j++){float t=(float(j)+.25+jt*.75)/float(uN.y);vec3 q=vp(vUv+dr*sr*t*t*sg)-p;float l=length(q);h=max(h,mix(-1.,dot(q,V)/max(l,1e-4),sat(1.35-1.35*l*l/(R*R))*smoothstep(.03,.12,dot(q,n)/max(l,1e-4)))); /* only what stands out of the surface */}
            float a=sg*acos(clamp(h,-1.,1.));a=g+clamp(a-g,-PI*.5,PI*.5);s+=pl*.25*(-cos(2.*a-g)+cos(g)+2.*a*sin(g));}}
        o=vec4(sat(s/float(uN.x)*.5),1,0,1);}` /* half of it: single points may lie above 1, only their mean says how open it is */, { uN: v(new THREE.Vector2(3, 4)), tD: v(null), uPx: v(new THREE.Vector2), uIP: v(new THREE.Matrix4), uPr: v(new THREE.Vector4) });
    this.aoBlur = new Pass(COMMON + FULL + `uniform sampler2D t,tD;uniform vec2 uD;uniform float uEnd;uniform vec4 uPr;float dz(vec2 u){float z=textureLod(tD,u,0.).r;return uPr.x*uPr.y/(uPr.y-z*(uPr.y-uPr.x));}
      void main(){float z=1./dz(vUv),s=0.,w=0.,gp=1./dz(vUv+uD)-z,gm=z-1./dz(vUv-uD),g=abs(gp)<abs(gm)?gp:gm; // along the slope of the surface: 1/depth is a straight line on anything flat
        for(int i=-4;i<=4;i++){vec2 u=vUv+uD*float(i);float k=exp(-abs(1./dz(u)-z-g*float(i))/(z*(.03+.02*z)))*(abs(i)==4?.5:1.);s+=texture(t,u).r*k;w+=k;}s/=w;if(uEnd>.5){s=sat(s*2.);s=s*s*(1.6-.6*s);}o=vec4(s);}`, { t: v(null), tD: v(null), uEnd: v(0), uD: v(new THREE.Vector2), uPr: this.ao.u.uPr });
    this.bDown = new Pass(COMMON + FULL + `uniform sampler2D t;uniform vec2 uPx;uniform float uF;vec3 g(vec2 q){vec3 c=min(texture(t,vUv+q*uPx).rgb,vec3(60.));return c;}
      void main(){vec3 c=g(vec2(0))*.125+(g(vec2(-1,-1))+g(vec2(1,-1))+g(vec2(-1,1))+g(vec2(1,1)))*.125+(g(vec2(-2,-2))+g(vec2(2,-2))+g(vec2(-2,2))+g(vec2(2,2)))*.03125+(g(vec2(-2,0))+g(vec2(2,0))+g(vec2(0,-2))+g(vec2(0,2)))*.0625;
        if(uF>0.){float l=max(max(c.r,c.g),c.b);c/=1.+l*.015;}o=vec4(c,1);}`, { t: v(null), uPx: v(new THREE.Vector2), uF: v(0) });
    this.bUp = new Pass(FULL.replace('in', 'precision highp float;in') + `uniform sampler2D t,tB;uniform vec2 uPx;uniform float uK;void main(){vec3 c=vec3(0);for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)c+=texture(t,vUv+vec2(i,j)*uPx).rgb*(i==0?2.:1.)*(j==0?2.:1.);o=vec4(mix(texture(tB,vUv).rgb,c/16.,uK),1);}`, { t: v(null), tB: v(null), uPx: v(new THREE.Vector2), uK: v(.55) });
    this.expo = new Pass(COMMON + FULL + `uniform sampler2D t,tP;uniform float uK,uLo,uHi,uKey;void main(){float s=0.,w=0.;for(int i=0;i<8;i++)for(int j=0;j<8;j++){vec2 u=(vec2(i,j)+.5)/8.;float k=1.-.6*length(u-.5);float l=dot(textureLod(t,u,0.).rgb,vec3(.25,.65,.1));s+=log(max(l,1e-4))*k;w+=k;}
        float e=clamp(uKey/exp(s/w),uLo,uHi);float p=texture(tP,vec2(.5)).r;o=vec4(p>0.&&p<900.?mix(p,e,uK):e);}`, { t: v(null), tP: v(null), uK: v(.05), uLo: v(.05), uHi: v(6), uKey: v(.2) });
    this.comp = new Pass(COMMON + FULL + `uniform sampler2D t,tAO,tB,tE,tD,tN,tRay;uniform vec4 uGr,uPr,uG2;uniform vec3 uWB,uRay;uniform float uAO,uEB,uGrain,uFade;uniform vec2 uPx;
      float dz(vec2 u){float z=textureLod(tD,u,0.).r;return uPr.x*uPr.y/(uPr.y-z*(uPr.y-uPr.x));}
      vec3 agx(vec3 c){c=mat3(.8424,.0423,.0424,.0784,.8784,.0784,.0792,.0792,.8791)*c;c=clamp((log2(max(c,1e-10))+12.47393)/16.5,0.,1.);vec3 x=c*c,y=x*x;c=15.5*y*x-40.14*y*c+31.96*y-6.868*x*c+.4298*x+.1191*c-.00232;return c;}
      vec3 agxO(vec3 c){c=mat3(1.19687,-.0528,-.05297,-.09803,1.15190,-.09804,-.09902,-.09896,1.15107)*c;return c;}
      void main(){vec3 c=texture(t,vUv).rgb;float ao=uAO>0.?mix(1.,texture(tAO,vUv).r,uAO):1.;
        if(uG2.x>0.){float z=dz(vUv);float co=sat(abs(1./uG2.y-1./z)*uG2.y*1.1-.16)*uG2.x;if(co>.01){vec3 s=c;float w=1.;for(int i=0;i<28;i++){float a=float(i)*2.39996,r=sqrt(float(i)+.5)/5.3;vec2 q=vUv+vec2(cos(a),sin(a))*r*co*13.*uPx;float zz=dz(q);float cc=sat(abs(1./uG2.y-1./zz)*uG2.y*1.1-.16)*uG2.x;float k=zz>z-.3?1.:cc;k*=step(r*co*.5,cc+.02);s+=min(texture(t,q).rgb,vec3(24.))*k;w+=k;}c=s/w;}}
        float l0=dot(c,vec3(.3,.6,.1));c*=mix(vec3(ao),vec3(1),sat(l0*texture(tE,vec2(.5)).r*.55-.15));
        vec3 b=texture(tB,vUv).rgb;c=mix(c,b,.045+.05*uNight);float ex=texture(tE,vec2(.5)).r*uEB;
        if(uRay.x+uRay.y>0.)c+=uRay*texture(tRay,vUv).r;
        float ln=dot(max(textureLod(tN,vUv,0.).rgb,0.),vec3(.3,.6,.1))*ex+.004,l1=dot(c,vec3(.3,.6,.1))*ex+.004; // what is near it: edges and patterns come out a little clearer, and dark corners and bright squares are brought a little closer together
        c*=ex*pow(clamp(l1/ln,.2,5.),.11)*pow(clamp(.2/ln,.12,6.),.11);c*=uWB;
        vec2 q=vUv-.5;c*=1.-uGr.w*dot(q,q)*1.6;c*=vec3(1.+uGr.z*.06,1.,1.-uGr.z*.07);
        c=agx(c);float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,uGr.x*1.24);c=(c-.45)*uGr.y*1.20+.45;c=agxO(c);
        c=pow(max(c,0.),vec3(1.));c+=(h21(gl_FragCoord.xy+fract(uTime)*97.)-.5)*uGrain;c*=uFade;o=vec4(sat(c),dot(c,vec3(.3,.59,.11)));}`,
      { ...U, t: v(null), tAO: v(null), tB: v(null), tE: v(null), tD: v(null), tN: v(null), tRay: v(null), uWB: v(new V3(1, 1, 1)), uRay: v(new V3()), uGr: v(new THREE.Vector4), uG2: v(new THREE.Vector4), uPr: this.ao.u.uPr, uAO: v(1), uEB: v(1), uGrain: v(.010), uFade: v(1), uPx: v(new THREE.Vector2) });
    // beams of light: from every point towards the sun, how much open sky lies on the way
    this.rays = new Pass(COMMON + FULL + `uniform sampler2D tD;uniform vec3 uS;void main(){vec2 d=(uS.xy-vUv)/20.;float s=0.,w=1.,k=0.;vec2 u=vUv+d*h21(gl_FragCoord.xy);for(int i=0;i<20;i++){vec2 q=u+d*float(i);float m=step(max(abs(q.x-.5),abs(q.y-.5)),.5);s+=mix(1.,step(.99999,textureLod(tD,q,0.).r),m)*w;k+=w;w*=.95;}vec2 e=(vUv-uS.xy)*vec2(uS.z,1.);o=vec4(s/k*exp(-dot(e,e)*3.2));}`, { tD: v(null), uS: v(new V3()) });
    this.fxaa = new Pass(`precision highp float;in vec2 vUv;out vec4 o;uniform sampler2D t;uniform vec2 uPx;uniform float uSh;
      void main(){vec4 m=texture(t,vUv);float n=texture(t,vUv+vec2(0,uPx.y)).a,s=texture(t,vUv-vec2(0,uPx.y)).a,e=texture(t,vUv+vec2(uPx.x,0)).a,w=texture(t,vUv-vec2(uPx.x,0)).a;float a=min(m.a,min(min(n,s),min(e,w))),b=max(m.a,max(max(n,s),max(e,w)));vec3 c=m.rgb;
        if(b-a>max(.05,b*.11)){vec2 d=vec2(-((n+w)-(s+e))+((s+w)-(n+e))*0.,(n+e)-(s+w));float nw=texture(t,vUv+vec2(-uPx.x,uPx.y)).a,ne=texture(t,vUv+uPx).a,sw=texture(t,vUv-uPx).a,se=texture(t,vUv+vec2(uPx.x,-uPx.y)).a;d=vec2(-((nw+ne)-(sw+se)),(nw+sw)-(ne+se));float k=1./(min(abs(d.x),abs(d.y))+max((nw+ne+sw+se)*.03,.008));d=clamp(d*k,-8.,8.)*uPx;vec3 A=.5*(texture(t,vUv+d*(1./3.-.5)).rgb+texture(t,vUv+d*(2./3.-.5)).rgb),B=A*.5+.25*(texture(t,vUv-d*.5).rgb+texture(t,vUv+d*.5).rgb);float lb=dot(B,vec3(.3,.59,.11));c=lb<a||lb>b?A:B;}
        else{vec3 bl=(texture(t,vUv+vec2(0,uPx.y)).rgb+texture(t,vUv-vec2(0,uPx.y)).rgb+texture(t,vUv+vec2(uPx.x,0)).rgb+texture(t,vUv-vec2(uPx.x,0)).rgb)*.25;c+=(c-bl)*uSh;}
        o=vec4(c,1);}`, { t: v(null), uPx: v(new THREE.Vector2), uSh: v(.35) });
  }
  // beams of light through trees and between houses, only while the sun is up and somewhere in front of you
  beams(D, u) { const R = u.uRay.value.setScalar(0), c = this.cam, s = U.uSun.value; if (!this.T.rays || U.uNight.value > .6 || U.uDeep.value.x > .5 && c.position.y < -.4) return; const f = c.getWorldDirection(new V3).dot(s); if (f < .25) return; const p = new V3().copy(s).multiplyScalar(500).add(c.position).project(c), k = Math.min(1, (f - .25) * 2.2) * Math.min(1, Math.max(0, 1.7 - Math.max(Math.abs(p.x), Math.abs(p.y)))); if (k <= .01) return;
    const r = this.rays; r.u.tD.value = D; r.u.uS.value.set(p.x * .5 + .5, p.y * .5 + .5, c.aspect); r.render(this.r, this.ray); u.tRay.value = this.ray.texture; R.copy(U.uSunCol.value).multiplyScalar(k * (.011 + Math.min(U.uFog.value.x, .004) * 5)); }
  // everything that throws a shadow registers here with the material used for depth
  cast(mesh, mat, far = true) { mesh.userData.sm = mat; mesh.userData.far = far; this.casters.push(mesh); return mesh; }
  uncast(mesh) { const i = this.casters.indexOf(mesh); if (i >= 0) this.casters.splice(i, 1); }
  shadows(focus) {
    const on = U.uSunCol.value.length() > .02; U.uShS.value.z = on ? 1 : 0; if (!on) return;
    const R = [9, 34, 150], every = this.fast ? [1, 1, 2] /* in a plane: shadows a few pictures old would lie metres behind it */ : this.tier > 1 ? [1, 3, 12] : [1, 4, 16], sun = U.uSun.value, r = this.r, fwd = this.cam.getWorldDirection(new V3); fwd.y *= .3;
    for (let c = 0; c < 3; c++) {
      const s = this.sh[c], ctr = focus.clone().addScaledVector(fwd, R[c] * .62);
      if (s.fresh && (this.frame + c) % every[c] && !(s.ctr.distanceTo(ctr) > R[c] * .2)) continue;
      const cam = s.cam, sz = R[c]; cam.left = cam.bottom = -sz; cam.right = cam.top = sz; cam.near = 1; cam.far = 700; cam.up.set(0, Math.abs(sun.y) > .98 ? 0 : 1, Math.abs(sun.y) > .98 ? 1 : 0);
      cam.layers.mask = 3; cam.position.copy(ctr).addScaledVector(sun, 350); cam.lookAt(ctr); cam.updateMatrixWorld();
      const tx = 2 * sz / this.T.shadow, m = cam.matrixWorld.elements, X = new V3(m[0], m[1], m[2]), Y = new V3(m[4], m[5], m[6]), px = cam.position.dot(X), py = cam.position.dot(Y);
      cam.position.addScaledVector(X, Math.round(px / tx) * tx - px).addScaledVector(Y, Math.round(py / tx) * tx - py); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
      (s.M ??= new THREE.Matrix4()).set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(cam.projectionMatrix).multiply(cam.matrixWorldInverse); s.ctr = ctr; s.fresh = true;
      this.depthPass(cam, s.rt, c);
    }
  }
  // before anything is put somewhere in this picture: the round place that positions are counted from. It stays the same for about a kilometre; when it changes, what has already been put is moved along (moved: functions of dx, dz)
  origin(x, z) { const O = U.uO.value; if (Math.max(Math.abs(x - O.x), Math.abs(z - O.z)) < 1100) return; const a = Math.round(x / 1024) * 1024, b = Math.round(z / 1024) * 1024, dx = O.x - a, dz = O.z - b; if (!dx && !dz) return; O.set(a, 0, b); for (const f of this.moved) f(dx, dz); }
  // before each pass: where its camera is, counted from that place, and the shadows as seen from it
  eye(cam) { const e = cam.matrixWorld.elements, O = U.uO.value; U.uGO.value.set((e[12] % 96 + 96) % 96, (e[14] % 96 + 96) % 96); U.uEye.value.set(e[12] - O.x, e[13], e[14] - O.z); for (let c = 0; c < 3; c++) if (this.sh[c].M) U.uShM.value[c].multiplyMatrices(this.sh[c].M, T4.makeTranslation(e[12], e[13], e[14])); }
  // split: high up in a plane. One depth range from the window frame to the horizon would be too coarse, and things on the ground that lie close together would take turns. So the city comes first, seen from 2 m on, and then what is on board (userData.aboard) on top of it
  twice(c) { const r = this.r, near = c.near, look = (m, n) => { c.layers.mask = m; c.near = n; c.updateProjectionMatrix(); r.render(this.scene, c); }; for (const o of this.scene.children) o.layers.mask = o.userData.aboard ? 2 : 1; look(1, 2); r.setRenderTarget(this.main); r.clearDepth(); look(2, near); c.layers.mask = 1; }
  whole() { if (!this.split) return; this.split = false; for (const o of this.scene.children) o.layers.mask = 1; }
  depthPass(cam, rt, c, list = this.casters) {
    const r = this.r, hid = [], sw = [];
    for (const o of this.scene.children) if (o.visible) { hid.push(o); o.visible = false; }
    this.shScene ??= new THREE.Scene(); this.shScene.matrixAutoUpdate = false; this.shScene.matrixWorldAutoUpdate = false; const kids = this.shScene.children; kids.length = 0;
    for (const o of list) { if (o.userData.off || (c === 2 && !o.userData.far) || (o.userData.lodOnly !== undefined && !o.userData.lodOnly.includes(c))) continue; sw.push(o, o.material, o.visible); o.material = o.userData.sm; o.visible = true; kids.push(o); }
    r.setRenderTarget(rt); r.clear(true, true, false); this.eye(cam); r.render(this.shScene, cam); kids.length = 0;
    for (let i = 0; i < sw.length; i += 3) { sw[i].material = sw[i + 1]; sw[i].visible = sw[i + 2]; } for (const o of hid) o.visible = true;
  }
  envStep(pos, all) {
    const r = this.r, c = this.cubeCam, D = [[1, 0, 0, 0, 1, 0], [-1, 0, 0, 0, 1, 0], [0, 1, 0, 0, 0, -1], [0, -1, 0, 0, 0, 1], [0, 0, 1, 0, 1, 0], [0, 0, -1, 0, 1, 0]];
    const hid = []; for (const o of this.scene.children) if (o.visible && !o.userData.env) { hid.push(o); o.visible = false; } const on = []; for (const o of this.scene.children) if (o.userData.envOnly) { on.push(o); o.visible = true; }
    this.sky.du.uLow.value = 1; const cam = U.uCam.value.clone(); U.uCam.value.copy(pos); const rz = U.uRefl.value.z; U.uRefl.value.z = 0; const dummy = this.dummyCube ??= new THREE.WebGLCubeRenderTarget(4, { type: THREE.HalfFloatType }); U.tEnv.value = dummy.texture;
    for (let i = 0; i < (all ? 6 : 1); i++) { const f = this.cubeFace, d = D[f]; c.position.copy(pos); c.up.set(d[3], d[4], d[5]); c.lookAt(pos.x + d[0], pos.y + d[1], pos.z + d[2]); c.updateMatrixWorld(); this.cube.texture.generateMipmaps = f === 5 || all && i === 5; r.setRenderTarget(this.cube, f); r.clear(); this.eye(c); r.render(this.scene, c); this.cubeFace = (f + 1) % 6; }
    U.tEnv.value = this.cube.texture; U.uRefl.value.z = rz; U.uCam.value.copy(cam); this.sky.du.uLow.value = 0; for (const o of on) o.visible = false; for (const o of hid) o.visible = true;
  }
  reflect(y) {
    const r = this.r, c = this.cam, m = this.mir ??= new THREE.PerspectiveCamera(), M = new THREE.Matrix4().set(1, 0, 0, 0, 0, -1, 0, 2 * y, 0, 0, 1, 0, 0, 0, 0, 1);
    // the mirrored world, drawn upside down so that triangles keep their winding; the shader flips it back
    m.matrixAutoUpdate = false; m.matrixWorldAutoUpdate = false; m.matrixWorld.multiplyMatrices(M, c.matrixWorld); m.matrixWorldInverse.copy(m.matrixWorld).invert();
    m.projectionMatrix.makeScale(1, -1, 1).multiply(c.projectionMatrix); m.projectionMatrixInverse.copy(m.projectionMatrix).invert(); U.uMirrorY.value = y;
    const hid = []; for (const o of this.scene.children) if (o.visible && o.userData.noRefl) { hid.push(o); o.visible = false; }
    const rz = U.uRefl.value.z, cy = U.uCam.value.y; U.uRefl.value.z = 0; U.tRefl.value = null; U.uCam.value.y = 2 * y - cy;
    r.setRenderTarget(this.refl); r.clear(); this.eye(m); r.render(this.scene, m); U.tRefl.value = this.refl.texture; U.uRefl.value.z = rz; U.uCam.value.y = cy; U.uMirrorY.value = -999; for (const o of hid) o.visible = true;
  }
  // bake how much sky each point of the city can see, and where the street lamps reach
  async bakeVis(casters, step) { const v = this.vol(); let n = 0; for (const i of this.visSteps(casters, VOL, v)) if (i % 8 === 0) { await step?.(i / 56); n++; } U.tVis.value = v.texture; this.r.setRenderTarget(null); }
  // sky seen from each point of the volume V, added up from 56 directions; one step for each
  *visSteps(casters, V, v) {
    const N = 56, r = this.r, S = 1024, K = this.vk ??= (() => { const d = new THREE.DepthTexture(S, S, THREE.UnsignedIntType); d.minFilter = d.magFilter = THREE.NearestFilter; const u = { ...U, uVolA: { value: new THREE.Vector4 }, tD: { value: d }, uM: { value: new THREE.Matrix4 }, uDir: { value: new V3 }, uY: { value: 0 }, uN: { value: 1 / N }, tVis: { value: null } };
      return { d, u, rt: new THREE.WebGLRenderTarget(S, S, { depthTexture: d, format: THREE.RedFormat }), p: new Pass(COMMON + FULL + `uniform sampler2D tD;uniform mat4 uM;uniform vec3 uDir;uniform float uY,uN;${GROUND}void main(){vec3 P=vec3(uVolA.x+vUv.x/uVolA.z,uY,uVolA.y+vUv.y/uVolA.w);P.y=max(uY,ground(P.xz));vec3 q=(uM*vec4(P,1.)).xyz;float s=0.;for(int i=0;i<4;i++){vec2 e=(vec2(i&1,i>>1)-.5)*.0011;s+=step(q.z-.0013,textureLod(tD,q.xy+e,0.).r);}if(q.x<0.||q.x>1.||q.y<0.||q.y>1.)s=4.;s*=.25;o=vec4(uDir*s,.5*s)*uN;}`, u, { blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor, transparent: true }) }; })(), { u, rt, p } = K;
    for (let y = 0; y < V.ny; y++) { r.setRenderTarget(v, y); r.setClearColor(0, 0); r.clear(); }
    const q = Math.hypot(V.w, V.d) / 2, mx = V.x + V.w / 2, mz = V.z + V.d / 2, cam = new THREE.OrthographicCamera(-q, q, q, -q, 1, q * 2.6), A = new THREE.Vector4(V.x, V.z, 1 / V.w, 1 / V.d);
    for (let i = 0; i < N; i++) {
      const cy = (i + .5) / N, a = i * 2.399963, sr = Math.sqrt(1 - cy * cy), dir = new V3(Math.cos(a) * sr, cy, Math.sin(a) * sr); cam.position.copy(dir).multiplyScalar(q * 1.3); cam.position.x += mx; cam.position.z += mz; cam.up.set(0, cy > .95 ? 0 : 1, cy > .95 ? 1 : 0); cam.lookAt(mx, 0, mz); cam.updateMatrixWorld();
      this.depthPass(cam, rt, 3, casters); u.uVolA.value.copy(A); u.uM.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(cam.projectionMatrix).multiply(cam.matrixWorldInverse); u.uDir.value.copy(dir);
      for (let y = 0; y < V.ny; y++) { const t = (y + .5) / V.ny; u.uY.value = t * t * V.h; p.render(r, v, y); }
      yield i + 1;
    }
  }
  vol(type = THREE.HalfFloatType) { const v = new THREE.WebGL3DRenderTarget(VOL.nx, VOL.nz, VOL.ny, { type, depthBuffer: false }); v.texture.type = type; v.texture.minFilter = v.texture.magFilter = THREE.LinearFilter; v.texture.wrapS = v.texture.wrapT = v.texture.wrapR = THREE.ClampToEdgeWrapping; return v; }
  // lamps: [{x,y,z,r,g,b,rad,box?}] ; solid: top-down texture of what blocks light
  bakeLamps(lamps, solid) { const A = this.vol(), T = this.vol(THREE.UnsignedByteType); for (const _ of this.lampSteps(lamps, solid, VOL, A, T)); U.tLampA.value = A.texture; U.tLampD.value = T.texture; this.r.setRenderTarget(null); }
  // where the lamps reach in the volume V: light into A, its direction into T; one step for each layer
  *lampSteps(lamps, solid, V, A, T) {
    const r = this.r, K = this.lk ??= {}, D = K.D ??= this.vol(); const n = lamps.length, g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    const a = new Float32Array(n * 4), b = new Float32Array(n * 4), c = new Float32Array(n * 4); lamps.forEach((l, i) => { a.set([l.x, l.y, l.z, l.rad], i * 4); b.set([l.r, l.g, l.b, l.box ? 1 : 0], i * 4); c.set(l.box || [0, 0, 0, 0], i * 4); });
    g.setAttribute('aA', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('aB', new THREE.InstancedBufferAttribute(b, 4)); g.setAttribute('aC', new THREE.InstancedBufferAttribute(c, 4)); g.instanceCount = n;
    /* the shaders stay: big cities work the lamps out again every 70 m, and compiling them each time was a hitch */
    const u = K.u ??= { uVolA: { value: new THREE.Vector4() }, uVolH: U.uVolH, uY: { value: 0 }, uMode: { value: 0 }, tS: { value: null }, tCoast: U.tCoast, uCoast: U.uCoast, uShore: U.uShore };
    u.uVolA.value.set(V.x, V.z, 1 / V.w, 1 / V.d); u.tS.value = solid; const m = K.m ??= new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: u, depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor,
      vertexShader: `in vec4 aA,aB,aC;uniform vec4 uVolA;out vec2 vP;flat out vec4 vA,vB,vC;void main(){vA=aA;vB=aB;vC=aC;vP=aA.xz+position.xy*aA.w;gl_Position=vec4((vP-uVolA.xy)*uVolA.zw*2.-1.,0.,1.);}`,
      fragmentShader: `precision highp float;in vec2 vP;flat in vec4 vA,vB,vC;out vec4 o;uniform float uY,uMode;uniform sampler2D tS;uniform vec4 uVolA;${GROUND}
        void main(){float Y=max(uY,ground(vP));vec3 d=vec3(vA.x-vP.x,vA.y-Y,vA.z-vP.y);float l=length(d);float f=max(1.-pow(l/vA.w,2.),0.);f=f*f/(l*l*.35+1.);if(f<=0.)discard;
          if(vB.w>.5){vec2 q=max(vC.xy-vP,vP-vC.zw);float e=max(q.x,q.y);f*=smoothstep(1.3,.2,e);f*=step(Y,vA.y+1.2);}
          else{float s=1.;for(int i=1;i<14;i++){vec2 q=mix(vP,vA.xz,float(i)/14.);s*=1.-texture(tS,(q-uVolA.xy)*uVolA.zw).r*step(2.2,length(q-vP));}f*=s*smoothstep(-.6,1.2,vA.y-Y+.5);}
          vec3 dir=d/max(l,.01);float w=max(vB.r,max(vB.g,vB.b));if(uMode<.5)o=vB.w>.5?vec4(0,0,0,vB.r*f):vec4(vB.rgb*f,0.);else o=vec4(dir*f*w,f*w);}` });
    const s = new THREE.Scene(), q = new THREE.Mesh(g, m); q.frustumCulled = false; s.add(q); const cam = new THREE.Camera(); r.setClearColor(0, 0);
    const nu = K.nu ??= { t: { value: D.texture }, uZ: { value: 0 } }, np = K.np ??= new Pass(`precision highp float;precision highp sampler3D;in vec2 vUv;out vec4 o;uniform sampler3D t;uniform float uZ;void main(){vec4 a=texture(t,vec3(vUv,uZ));o=vec4(a.xyz/max(a.w,1e-4)*.5+.5,1.);}`, nu);
    for (let y = 0; y < V.ny; y++) { const t = (y + .5) / V.ny; u.uY.value = t * t * V.h; r.setClearColor(0, 0); u.uMode.value = 0; r.setRenderTarget(A, y); r.clear(); r.render(s, cam); u.uMode.value = 1; r.setRenderTarget(D, y); r.clear(); r.render(s, cam); yield y; }
    for (let y = 0; y < V.ny; y++) { nu.uZ.value = (y + .5) / V.ny; np.render(r, T, y); }
    u.tS.value = null; g.dispose();
  }
  render(dt, focus, o = {}) {
    const r = this.r, c = this.cam, T = this.T; this.frame++; r.info.reset(); c.updateMatrixWorld(); U.uCam.value.copy(c.position); U.uTime.value += dt; this.ready.step(); this.sky.tick(dt); this.sky.step(r);
    this.shadows(focus);
    if (this.frame % 3 === 0 && !o.noEnv) this.envStep(o.envPos || c.position);
    const wet = U.uWet.value, wy = o.waterY ?? null, y = wet > .04 ? 0 : wy; if (T.refl && y !== null) { U.uRefl.value.z = 1; U.uRefl.value.w = y; this.reflect(y); } else U.uRefl.value.z = 0;
    r.setRenderTarget(this.main); r.setClearColor(0, 1); r.clear(); this.eye(c); this.split ? this.twice(c) : r.render(this.scene, c); this.calls = r.info.render.calls; this.tris = r.info.render.triangles;
    const pr = this.ao.u.uPr.value, tn = Math.tan(c.fov * Math.PI / 360); pr.set(c.near, c.far, tn * c.aspect, tn);
    const W = this.W, H = this.H, D = this.main.depthTexture;
    if (T.ao) { this.ao.u.tD.value = D; this.ao.u.uN.value.set(...T.ao); this.ao.u.uPx.value.set(1 / W, 1 / H); this.ao.render(r, this.aoA); const b = this.aoBlur.u; b.tD.value = D; b.t.value = this.aoA.texture; b.uD.value.set(2 / W, 0); b.uEnd.value = 0; this.aoBlur.render(r, this.aoB); b.t.value = this.aoB.texture; b.uD.value.set(0, 2 / H); b.uEnd.value = 1; this.aoBlur.render(r, this.aoA); }
    let src = this.main.texture, sw = W, sh = H; for (const b of this.bl) { const u = this.bDown.u; u.t.value = src; u.uPx.value.set(1 / sw, 1 / sh); u.uF.value = src === this.main.texture ? 1 : 0; this.bDown.render(r, b[0]); src = b[0].texture; sw = b[0].width; sh = b[0].height; }
    const n = this.bl.length, eu = this.expo.u; eu.t.value = this.bl[Math.min(3, n - 1)][0].texture; eu.tP.value = this.expRT[this.ek].texture; eu.uK.value = o.cut ? 1 : 1 - Math.exp(-dt * 1.4); eu.uKey.value = (o.key ?? 1) * (.212 - .088 * U.uNight.value); eu.uLo.value = o.expLo ?? .05; eu.uHi.value = o.expHi ?? 3.2; this.ek ^= 1; this.expo.render(r, this.expRT[this.ek]);
    let up = this.bl[n - 1][0]; for (let i = n - 2; i >= 0; i--) { const u = this.bUp.u; u.t.value = up.texture; u.tB.value = this.bl[i][0].texture; u.uPx.value.set(1 / up.width, 1 / up.height); u.uK.value = .62; this.bUp.render(r, this.bl[i][1]); up = this.bl[i][1]; }
    const u = this.comp.u, g = this.grade; u.tN.value = this.bl[Math.min(4, n - 1)][0].texture; if (g.wb) u.uWB.value.copy(g.wb); this.beams(D, u); u.t.value = this.main.texture; u.tAO.value = this.aoA.texture; u.tB.value = up.texture; u.tE.value = this.expRT[this.ek].texture; u.tD.value = D; u.uAO.value = T.ao ? .95 : 0; u.uGr.value.set(g.sat, g.con, g.warm, g.vig); u.uG2.value.set(g.dof, g.focus, 0, 0); u.uEB.value = this.exposure; u.uFade.value = o.fade ?? 1; u.uPx.value.set(1 / W, 1 / H).multiplyScalar(H / 720);
    this.comp.render(r, this.ldr); const f = this.fxaa.u; f.t.value = this.ldr.texture; f.uPx.value.set(1 / W, 1 / H); this.fxaa.render(r, null);
  }
}
export { sunLight };
