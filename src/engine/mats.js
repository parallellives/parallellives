// All surface materials. Every one of them ends in shade() from glsl.js, so everything sits in the same light.
import * as THREE from 'three';
import { COMMON, LIT, REFL, EYE } from './glsl.js';
import { U } from './gfx.js';
import { LAYERS, L } from './mesher.js';
import { BEACH, WATER_Y } from '../world/plan.js';
import { WALLS } from './walls.js';
const G = THREE.GLSL3, cache = {};
const head = COMMON + LIT + REFL;
const mk = (vs, fs, u = {}, o = {}) => new THREE.ShaderMaterial({ glslVersion: G, uniforms: { ...U, ...u }, vertexShader: EYE + vs, fragmentShader: fs, ...o });
const DITH = `float dth(){return fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));}`;
const ONLY = `{int w=winAt(vP,0.);if(w>=0&&!winSeen(w,vP))discard;}`; // people and things in a shop you look into: through its window only
const CLIP = `if(uMirrorY>-900.&&vP.y<uMirrorY+.01)discard;`;

export async function loadLayers(r, base, size, tick) {
  const meta = await (await fetch(base + 'layers.json')).json(), n = LAYERS.length, by = Object.fromEntries(meta);
  const arr = () => { const t = new THREE.DataArrayTexture(null, size, size, n); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; return t; };
  const gl = r.getContext(), tex = [arr(), arr()], lv = Math.log2(size) + 1;
  const raw = tex.map(t => { const h = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D_ARRAY, h); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, lv, gl.RGBA8, size, size, n); const e = r.extensions.get('EXT_texture_filter_anisotropic'); if (e) gl.texParameterf(gl.TEXTURE_2D_ARRAY, e.TEXTURE_MAX_ANISOTROPY_EXT, 8); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.LINEAR); return h; });
  await Promise.all(LAYERS.flatMap((l, i) => ['a', 'b'].map(async (s, k) => { const b = await createImageBitmap(await (await fetch(base + l + '_' + s + '.webp')).blob(), { resizeWidth: size, resizeHeight: size, resizeQuality: 'high', imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, raw[k]); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, size, size, 1, gl.RGBA, gl.UNSIGNED_BYTE, b); b.close(); tick?.(); })));
  tex.forEach((t, k) => { gl.bindTexture(gl.TEXTURE_2D_ARRAY, raw[k]); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); const p = r.properties.get(t); p.__webglTexture = raw[k]; p.__webglInit = true; t.version = 0; }); r.resetState();
  const scale = new Float32Array(32).fill(1); LAYERS.forEach((l, i) => scale[i] = 1 / (by[l] || 2)); cache.lay = { tA: { value: tex[0] }, tB: { value: tex[1] }, uTile: { value: scale } }; return cache.lay;
}
const SV = `in vec4 aL;out vec3 vP,vN;out vec2 vUV;flat out int vL;out vec3 vC;void main(){vP=position;vN=normal.xyz;vUV=uv;vL=int(aL.x+.5);vC=aL.yzw/255.;gl_Position=AT(position);}`;
const SF = head + DITH + /* glsl */`
in vec3 vP,vN;in vec2 vUV;flat in int vL;in vec3 vC;out vec4 o;uniform sampler2DArray tA,tB;uniform float uTile[32];
void lay(int l,vec2 uv,out vec3 a,out vec3 b){a=texture(tA,vec3(uv,l)).rgb;b=texture(tB,vec3(uv,l)).rgb;}
void main(){${CLIP}
#ifndef INSIDE
  if(uHoleN>0&&vP.y<.6&&vP.y>-1.2)for(int i=0;i<10;i++){if(i>=uHoleN)break;vec2 d=vP.xz-uHole[i].xy;float s=dot(d,uHole[i].zw);if(s>0.&&s<uDeep.w&&abs(dot(d,vec2(uHole[i].w,-uHole[i].z)))<uDeep.z)discard;} // stairs down to the underground
  if(ajar(vP))discard;
  if(uRoomA.w>1.5){vec3 q=inRoom(vP);if(all(greaterThan(q,uRoomA.xyz-.04))&&all(lessThan(q,uRoomB.xyz+.04)))discard;} // in a shop: nothing of the house around it may show in the room
  {int w=winAt(vP,.04);if(w>=0){vec4 g=uWinG[w],f=uWinF[w];vec2 d=vP.xz-f.xy;float s=sign(g.w);if(-dot(d,f.zw)>(g.w!=0.&&dot(d,vec2(-f.w,f.z))*s<(abs(g.w)-50.)*s?.14:g.z)&&winSeen(w,vP))discard;}} // nor in a shop you look into from the street: behind the window nothing of the house stays, next to the door the recess does
#elif defined(HALL)
  if(uHallG.z>.5){vec2 f=uHallF.xy,n=uHallF.zw;float a=dot(uCam.xz-f,n),b=dot(vP.xz-f,n);if(b>0.)discard;if(a>.01){vec3 q=mix(uCam,vP,a/(a-b));if(abs(dot(q.xz-f,vec2(-n.y,n.x)))>uHallG.x||q.y>uHallG.y)discard;}} // a hall you look into from the street: through its open door only, and from the leaf inwards
#else
  {int w=winAt(vP,.12);if(w>=0){if(!winSeen(w,vP))discard; // and such a shop shows through its own window only
    vec4 g=uWinG[w],f=uWinF[w];vec2 d=vP.xz-f.xy;if(g.w!=0.&&-dot(d,f.zw)<g.z+.03&&vP.y<g.y-.125&&dot(d,vec2(-f.w,f.z))*sign(g.w)>(abs(g.w)-50.)*sign(g.w))discard;}} // the step in front of its door belongs to the street
#endif
  vec3 N=normalize(vN);Surf s=surf();float alpha=1.;int l=vL;vec3 tint=vC;float D=length(vR);float por=.8,pud=0.;
  if(l<24){vec2 uv=vUV*uTile[l];vec3 a,b;lay(l,uv,a,b);
    if(l==0||l==9||l==10||l==18||l==19){vec3 a2,b2;lay(l,uv.yx*.37+.31,a2,b2);float k=smoothstep(.35,.65,vn(vP.xz*.23+vP.y*.31));a=mix(a,a2,k);b=mix(b,b2,k);}
    #ifdef OUTER
    bool up=N.y>.7;vec2 g=vR.xz+uGO,w=up?g:vUV;vec4 dA=texture(tDirt,w/12.),dB=texture(tDirt,w.yx/48.+.37);float m=dB.r*.6+dA.r*.4;
    #else
    float m=vn(vUV*.13+vP.y*.05)*.6+vn(vUV*.71+9.)*.4;
    #endif
    s.alb=a*a*tint*(.86+.28*m);s.rough=clamp(b.z*1.05,.08,1.);vec2 nn=b.xy*2.-1.;float ns=l==9?.8:l==18?1.3:1.;nn*=ns*smoothstep(90.,20.,D);
    s.n=normalize(cotan(N,vR,vUV)*vec3(nn,1.));
    if(l==13){float g=dot(s.alb,vec3(.3,.6,.1));s.alb=mix(vec3(g),s.alb,.58)*.92;}
    #ifndef INSIDE
    if(abs(N.y)<.4){ // walls: splashed at the foot, run down by the rain, plaster with cracks
      #ifdef OUTER
      s.alb*=1.-.42*smoothstep(1.1,0.,vP.y+.8*dA.r-.42);float st=texture(tDirt,vec2(vUV.x/4.,vUV.y/40.+.2)).r;s.alb*=(1.-.30*smoothstep(.50,.86,st))*(.93+.14*dA.a);if(l==9||l==10)s.alb*=1.-.34*dA.g*smoothstep(.45,.7,dB.r);
      #else
      float d=smoothstep(1.1,0.,vP.y+.35*vn(vUV*vec2(1.7,.8))-.15);s.alb*=1.-.38*d;
      #endif
    }
    #else
    if(l==9){s.n=normalize(mix(s.n,N,.72));s.alb*=1.04;}if(l==14){float g=dot(s.alb,vec3(.3,.6,.1));s.alb=mix(vec3(g),s.alb,.56)*.90;}if(l==2)s.rough*=.55;if(l==15||l==14)s.rough*=.8;
    #endif
    if(l==0){s.rough=min(s.rough,.94);pud=1.;s.alb=mix(s.alb,vec3(dot(s.alb,vec3(.33))),.4)*.77;}if(l==1||l==2||l==3)pud=.75;
    #ifdef OUTER
    if(up){ // what the years and the people do to a street
      if(l==10){vec3 a3,b3;lay(0,vUV*uTile[0]*1.3,a3,b3);vec2 q=g/3.,f=(.5-abs(fract(q)-.5))*3.,fw=fwidth(g);float e=min(f.x,f.y),wd=max(fw.x,fw.y),j=(1.-smoothstep(.007,.009+wd,e))*sat(.03/wd);s.alb=vec3(.300,.292,.268)*tint*(.70+1.03*a3.g)*(.93+.14*h21(mod(floor(q),32.)))*(.80+.40*m)*(1.-.5*j);s.rough=clamp(b3.z,.3,1.);s.n=normalize(cotan(N,vR,vUV)*vec3((b3.xy*2.-1.)*.45*smoothstep(60.,15.,D),1.));pud=.8;} // poured concrete, in squares of three metres
      if(l==0){float p=smoothstep(.640,.655,dB.r);s.alb*=(.76+.42*dB.r)*(1.-.20*p)*(1.-1.6*p*(1.-p))*(1.-.62*dA.g)*(1.-.42*dA.b);s.rough=mix(s.rough,.52,dA.b*.7);} // the roadway: mended places with a seam of tar round them, cracks, oil
      else if(l==1||l==2||l==3||l==10){s.alb*=(l==10?1.:.86)*(1.-.45*dA.g*(l==3?.25:1.))*(1.-.36*dA.b)*(1.-.26*smoothstep(.52,.88,dA.r*.6+dB.a*.4));}
      else if(l==18){s.alb=turf(a*a*tint*.95,dA,dB);s.spec=.12;s.rough=.96;s.n=normalize(mix(N,s.n,.55));por=.35;}
      if((l<4||l==10||l==18)&&D<34.){vec2 q=g/.75,i=floor(q);vec3 h=h31(mod(i.x,128.)+mod(i.y,128.)*131.);if(h.x<.05+.42*smoothstep(.50,.82,1.-dB.r)){vec2 e=(fract(q)-.2-.6*h.yz)*.75;float an=h.x*170.,cs=cos(an),sn=sin(an);e=vec2(e.x*cs-e.y*sn,e.x*sn+e.y*cs);float r=.026+.030*h.y,k=smoothstep(.003+D*.0006,0.,abs(e.y)-r*.48*(1.-e.x*e.x/(r*r)))*step(abs(e.x),r)*smoothstep(34.,20.,D);vec3 lc=mix(vec3(.20,.115,.045),mix(vec3(.30,.21,.05),vec3(.10,.13,.03),step(.72,h.z)),step(.4,h.y))*(1.-.45*smoothstep(.0035,.0,abs(e.y)));s.alb=mix(s.alb,lc,k);s.rough=mix(s.rough,.7,k);s.n=normalize(mix(s.n,normalize(N+vec3(cs,0,sn)*.35*sign(e.y)),k));}} // fallen leaves
    }
    #endif
    if(l==15||l==11||l==14)por=.2;
  }else if(l==24){vec3 a,b;lay(0,vUV*uTile[0],a,b);vec4 d=texture(tDirt,(vR.xz+uGO)/6.);float w=smoothstep(.34,.62,d.a*.55+a.g*.9+.12-.35*d.g);vec3 u=a*a*.62;s.alb=mix(u,tint*(.62+.34*a.g)*(1.-.25*d.b),w*.92);s.rough=mix(b.z,.62,w);s.n=normalize(cotan(N,vR,vUV)*vec3((b.xy*2.-1.)*.7*smoothstep(60.,20.,D),1.));pud=1.;}
  else if(l==25){float x=vUV.x/.115;float f=fwidth(x);float d=abs(fract(x)-.5);alpha=mix(smoothstep(.12+f*.6,.12-f*.6,d),.24,smoothstep(.35,.9,f));s.alb=tint*tint;s.rough=.5;s.metal=.0;}
  else if(l==26){s.alb=tint*tint;s.rough=.42;s.metal=.55;por=.1;}
  else if(l==29){s.alb=tint*tint;s.rough=.28;s.metal=.95;por=.1;}
  else if(l==27){s.alb=vec3(.7);s.rough=.4;s.emi=tint*tint*(uLamp*7.+.0);}
  else if(l==28){s.alb=vec3(.5);s.emi=tint*tint*(1.2+3.6*uNight);}
  else if(l==30){vec2 q=vUV/.05;vec2 f=fwidth(q);vec2 d=abs(fract(q+q.yx*vec2(1.,-1.)*.0)-.5);float m=min(d.x,d.y);alpha=mix(smoothstep(.10,.06,m),.32,smoothstep(.3,.9,max(f.x,f.y)));s.alb=tint*tint;s.rough=.5;s.metal=.4;}
  else if(l==31){float st=step(.5,fract(vUV.x/.5));s.alb=mix(tint*tint,vec3(.86,.84,.78),st*.92);s.rough=.9;s.trans=.35;float w=vn(vUV*vec2(3.,1.2));s.alb*=.88+.2*w;}
  if(alpha<.02)discard;
#ifndef A2C
  if(alpha<1.&&alpha<dth())discard;alpha=1.;
#endif
  if(!gl_FrontFacing)s.n=-s.n;
  vec3 V=normalize(-vR);float open=sat(texture(tVis,volUV(vP+N*.9+vec3(0,.7,0))).a*4.6-.35);wetten(s,vP,N,open,por,pud);
#ifdef OUTER
  vec3 c;if(uRefl.z>.5&&uWet>.04&&N.y>.7&&s.rough<.5&&abs(vP.y-uRefl.w)<.3){float r=s.rough;vec3 keep=s.n;Surf q=s;q.spec=0.;c=shade(q,vP,V);float nv=sat(dot(keep,V));vec3 m=mirror(keep,vP,V,r,env(reflect(-V,keep),r));float f=(.03+.97*pow(1.-nv,5.))*mix(1.,.35,sat(r*2.));c=mix(c,m,f*open);}else c=shade(s,vP,V);
#else
  vec3 c=shade(s,vP,V);
#endif
  o=vec4(fogMix(c,vP),alpha);}`;
export const mats = {};
// small pictures of people (8 by 2, each one metre wide and two high), who stand about behind the painted shop windows
let crowd = ''; // whose picture is there: every place can have its own (data.crowd)
export async function loadCrowd(url) { if (url === crowd) return; const was = crowd; crowd = url; try { const b = await createImageBitmap(await (await fetch(url)).blob(), { premultiplyAlpha: 'premultiply', colorSpaceConversion: 'none' }), t = new THREE.Texture(b); t.flipY = false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.needsUpdate = true; if (crowd !== url) return b.close(); /* gone on already */ mats.glass.uniforms.tP.value?.dispose(); mats.glass.uniforms.tP.value = t; mats.glass.uniforms.uPn.value = 1; } catch (e) { if (crowd === url) crowd = was; console.warn('no people for the far windows:', e?.message || e); } }
export function buildMats(a2c) {
  const lay = cache.lay, D = a2c ? { A2C: 1 } : {};
  mats.wall = mk(SV, SF, lay, { defines: { ...D, OUTER: 1 }, alphaToCoverage: a2c, side: THREE.DoubleSide }); mats.wall.side = THREE.FrontSide;
  mats.wall2 = mk(SV, SF, lay, { defines: { ...D, INSIDE: 1 }, alphaToCoverage: a2c, side: THREE.DoubleSide }); mats.hall = mk(SV, SF, lay, { defines: { ...D, INSIDE: 1, HALL: 1 }, alphaToCoverage: a2c, side: THREE.DoubleSide }); // rooms with stairs; shops and open rooms are wall2
  mats.craft = mk(SV.replace('vP=position;vN=normal.xyz;', 'vP=(modelMatrix*vec4(position,1.)).xyz;vN=mat3(modelMatrix)*normal.xyz;').replace('AT(position)', 'ATM(position)'), SF, lay, { defines: { ...D, INSIDE: 1 }, alphaToCoverage: a2c, side: THREE.DoubleSide }); // something big that moves and that you can be inside of
  mats.ground = mk(SV, SF, lay, { defines: { GROUND: 1, OUTER: 1 } }); mats.marks = mk(SV, SF, lay, { defines: { GROUND: 1, OUTER: 1 }, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -10 });
  // the far shore: flat, hazy shapes a little darker than the sky behind them
  mats.paved = mk(SV, SF, lay, { defines: { GROUND: 1, OUTER: 1 }, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -10, depthWrite: false }); // streets of a real city: painted one over the other
  mats.far = mk(SV, COMMON + `uniform float uMist;in vec3 vP,vN;in vec2 vUV;flat in int vL;in vec3 vC;out vec4 o;void main(){vec3 d=normalize(vP-uCam);float s=pow(sat(dot(d,uSun)),8.);vec3 f=mix(uFogCol,uFogSun,s*.6);float far=smoothstep(1100.,1750.,length(vP.xz));vec3 c=f*mix(vec3(.40,.50,.58),vec3(.60,.69,.76),far)*(.80+.5*dot(vC,vec3(.33)))*(.90+.14*vn(vP.xz*.02+vP.y*.05));c=mix(c,f*.86,smoothstep(26.,-2.,vP.y)*.55);if(vL==GLOW)c+=vC*uLamp*.55;c=mix(c,f,uMist);o=vec4(c,1.);}`, {}, { side: THREE.DoubleSide, defines: { GLOW: L.glow } });
  mats.depth = mk(`in vec4 aL;out vec2 vUV;flat out int vL;void main(){vUV=uv;vL=int(aL.x+.5);gl_Position=AT(position);}`, `precision highp float;in vec2 vUV;flat in int vL;out vec4 o;void main(){if(vL==25&&abs(fract(vUV.x/.115)-.5)>.14)discard;if(vL==27||vL==30)discard;o=vec4(1);}`, {}, { side: THREE.DoubleSide });
  mats.depthPlain = mk(`void main(){gl_Position=ATM(position);}`, `precision highp float;out vec4 o;void main(){o=vec4(1);}`, {}, { side: THREE.DoubleSide });
  mats.glass = mk(`in vec4 aG;out vec3 vP,vN;out vec2 vUV;flat out vec4 vG;void main(){vP=position;vN=normal.xyz;vUV=uv;vG=aG;gl_Position=AT(position);}`, head + DITH + /* glsl */`
in vec3 vP,vN;in vec2 vUV;flat in vec4 vG;out vec4 o;uniform sampler2D tP;uniform float uPn;
const vec3 PAL[${WALLS.length}]=vec3[${WALLS.length}](${WALLS.map(h=>`vec3(${[16,8,0].map(q=>((h>>q&255)/255).toFixed(3)).join()})`).join()});
float litP(float k,float h){float e=smoothstep(16.5,19.5,h)+smoothstep(7.2,5.2,h);float late=smoothstep(22.,25.5,h<6.?h+24.:h);if(k<.5)return e*mix(.62,.09,late)+smoothstep(5.,6.5,h)*smoothstep(9.,7.,h)*.35;return mix(e*mix(.72,.13,late),.55,step(e,.01)*.6);}
void main(){${CLIP}if(ajar(vP))discard;if(uRoomA.w>1.5){vec3 q=inRoom(vP);if(all(greaterThan(q,uRoomA.xyz-.04))&&all(lessThan(q,uRoomB.xyz+.04)))discard;}
  {int w=winAt(vP,.04);if(w>=0&&dot(normalize(vN.xz),uWinF[w].zw)>.9&&dth()<uWinA[w].w)discard;} // the real shop is behind this one
  vec3 N=normalize(vN),V=normalize(-vR);vec3 R=normalize(cross(vec3(0,1,0),N));float k=vG.w;vec2 rm=vG.xy;vec2 uv=vUV;float seed=vG.z;float D=length(-vR);float frame=0.;float F0=.055;float wallm=0.;float rev=0.,shd=1.,sill=0.,run=0.;vec3 rn=N;vec3 wc=vec3(0);vec3 tintG=vec3(.92,.97,.95);vec2 pane=vec2(0);
  if(k>2.5&&k<3.5){vec2 cell=floor(uv/rm);uv-=cell*rm;seed+=cell.x*17.3+cell.y*91.7;vec2 g=vec2(uv.x/(rm.x/2.),uv.y/rm.y);vec2 q=vec2(fract(g.x),g.y);pane=floor(vec2(g.x,0))+cell*vec2(2,1);vec2 fw=fwidth(vUV);float mx=smoothstep(.045+fw.x,.045,min(q.x,1.-q.x)*rm.x*.5);float my=smoothstep(.06+fw.y,.06,min(uv.y,rm.y-uv.y));float sp=smoothstep(.75,.75+fw.y,uv.y)*1.;frame=max(max(mx,my),0.);if(uv.y<.75){frame=max(frame,.0);F0=.10;}F0=.16;tintG=mix(vec3(.55,.68,.72),vec3(.70,.70,.62),step(.5,fract(vG.z*.37)));if(uv.y<.72&&frame<.5){F0=.2;tintG*=.12;}}
  else if(k>5.5){vec2 cell=floor(uv/rm);uv-=cell*rm;seed+=cell.x*17.3+cell.y*91.7;pane=cell;wc=PAL[int((k-floor(k))*64.+.5)];wc*=wc;bool off=k>=6.999;vec2 lo=off?rm*vec2(.10,.24):rm*vec2(.20,.30),hi=off?rm*vec2(.90,.86):rm*vec2(.80,.82);vec2 fw=fwidth(vUV);vec2 q=smoothstep(lo-fw,lo+fw,uv)*smoothstep(hi+fw,hi-fw,uv);float in1=q.x*q.y;
    // the glass sits a hand's breadth behind the wall: you see the side of the opening, and the sun throws the edge of the wall onto it
    if(D<220.){float rc=(off?.13:.17)*smoothstep(220.,140.,D);vec2 u2=uv+vec2(dot(-V,R),-V.y)/max(dot(V,N),.16)*rc;vec2 a2=min(u2-lo,hi-u2);
      float sx=clamp((uv.x-lo.x+.05)/.02,0.,1.)*clamp((hi.x+.05-uv.x)/.02,0.,1.);sill=off?0.:sx*smoothstep(-.10-fw.y,-.10,uv.y-lo.y)*(1.-smoothstep(-fw.y,0.,uv.y-lo.y));
      run=sx*smoothstep(1.1,.0,lo.y-.1-uv.y)*step(uv.y,lo.y-.1);if(!off)shd=1.-.55*sx*smoothstep(.16,.06,lo.y-.1-uv.y)*step(uv.y,lo.y-.1);
      if(in1>.5){if(min(a2.x,a2.y)<0.){rev=1.;rn=a2.x<a2.y?R*(u2.x<lo.x?1.:-1.):vec3(0,u2.y<lo.y?1.:-1.,0);shd=.72;}
        else{vec3 l=vec3(dot(uSun,R),uSun.y,dot(uSun,N));vec2 b=u2+l.xy/max(l.z,.06)*rc,z=min(b-lo,hi-b);shd=l.z>0.?mix(.35,1.,smoothstep(-.02,.02,min(z.x,z.y))):1.;}uv=clamp(u2,lo,hi);}}
    vec2 e=min(uv-lo,hi-uv);float bar=max(smoothstep(.07+fw.x,.07,min(e.x,abs(uv.x-rm.x*.5)+.02)),smoothstep(.07+fw.y,.07,e.y));frame=max(max(1.-in1,bar),rev);wallm=max(1.-in1,rev);k=off?1.:0.;}
  else if(k>4.5&&k<5.5){vec2 g=uv/vec2(.52,.62);vec2 q=fract(g);vec2 fw=fwidth(g);vec2 m=smoothstep(.055+fw,vec2(.055),min(q,1.-q));frame=max(m.x,m.y);pane=floor(g);F0=.07;}
  vec3 v=-V;vec3 d=vec3(dot(v,R),v.y,-dot(v,N));d.z=max(d.z,.02);
  float dep=k<.5?4.2:k<1.5?6.5:k<2.5?5.:7.;vec3 ro=vec3(uv,0.);vec3 inv=1./(abs(d)+1e-4);vec3 tm=vec3((d.x>0.?rm.x-ro.x:ro.x)*inv.x,(d.y>0.?rm.y-ro.y:ro.y)*inv.y,dep*inv.z);float t=min(tm.x,min(tm.y,tm.z));vec3 p=ro+d*t;
  vec3 h=h31(seed*1.7+3.1);vec3 h2=h31(seed*3.3+9.7);vec3 wall=mix(vec3(.62,.58,.52),mix(vec3(.55,.62,.64),vec3(.72,.60,.48),h.x),h.y)*(.55+.5*h.z);if(k>.5)wall=mix(vec3(.66),vec3(.55,.60,.63),h.x);
  vec3 c;vec3 nr;bool back=false;
  if(t==tm.y){if(d.y>0.){c=vec3(.75);nr=vec3(0,-1,0);if(k>.5&&k<4.5){vec2 q=fract(p.xz/vec2(1.5,1.3));c=mix(c,vec3(2.6),step(abs(q.x-.5),.28)*step(abs(q.y-.5),.10));}}else{c=mix(vec3(.30,.21,.14),vec3(.33,.33,.34),step(.5,h2.x));nr=vec3(0,1,0);}}
  else if(t==tm.x){c=wall*.9;nr=vec3(1,0,0);float f=step(p.y,1.9)*step(1.2,p.z)*step(p.z,2.6)*step(.4,h2.y);c=mix(c,mix(vec3(.20,.13,.08),vec3(.5,.45,.4),h2.z),f);}
  else{back=true;c=wall;nr=vec3(0,0,-1);
    if(k<.5){vec2 q=p.xy-vec2(rm.x*(.3+.4*h2.x),1.65);float pic=step(max(abs(q.x)-.38,abs(q.y)-.28),0.);c=mix(c,h31(seed+floor(q.x*7.))*.6,pic*step(.35,h2.y));float so=step(p.y,.85)*step(abs(p.x-rm.x*.5),.9);c=mix(c,mix(vec3(.25,.28,.33),vec3(.42,.28,.2),h2.z),so);}
    else if(k>2.1&&k<2.5){vec3 tc=mix(vec3(.30,.16,.09),vec3(.42,.36,.28),h2.x);c=mix(wall*mix(vec3(1.),vec3(1.05,.86,.62),h2.z),tc,step(p.y,1.08)*step(.3+.4*h.y,fract(p.x/rm.x+h.x)));float q=fract(p.x/1.15+h.z),ln=fract((p.y-2.)/.13);float bd=step(2.,p.y)*step(p.y,2.62)*step(.06,q)*step(q,.94);c=mix(c,mix(vec3(.75,.70,.58),vec3(.10,.09,.08),step(.5,h.y)),bd);c=mix(c,mix(vec3(.12,.07,.05),vec3(.95,.8,.45),step(.5,h.y)),bd*step(.12,q)*step(q,.2+.6*h31(floor((p.y-2.)/.13)+floor(p.x/1.15)*7.+seed).x)*step(.3,ln)*step(ln,.7));} // somewhere to eat: a counter, the menu on the wall over it
    else if(k>1.5&&k<2.5){float sh=.44;float row=floor((p.y-.3)/sh);float fy=fract((p.y-.3)/sh)*sh;vec3 g0=h31(row*7.3+floor(p.x/.9)*3.7+seed);float wd=.07+.11*g0.x;float ix=floor(p.x/wd);vec3 g=h31(ix*5.1+row*31.+floor(p.x/.9)*17.+seed);float ht=.16+.18*g0.y+.04*g.x;float it=step(.10,fract(p.x/wd))*step(fy,ht)*step(.025,fy);vec3 gc=mix(vec3(.62,.55,.45),h31(floor(p.x/.9)*2.9+row*13.+seed),.55);gc=mix(gc,vec3(dot(gc,vec3(.3,.5,.2))),.5);gc*=.55+.6*g.y;c=mix(vec3(.17,.14,.12),gc*gc*1.1,it*step(.3,p.y)*step(p.y,2.5));c=mix(c,vec3(.42,.36,.29),step(fy,.025)*step(.3,p.y)*step(p.y,2.6));c=mix(c,wall,step(2.55,p.y));}
    else{float dk=step(p.y,1.15)*step(.25,fract(p.x/1.9+h.x));c=mix(c,vec3(.23,.25,.28),dk*.8);float mo=step(abs(p.y-1.3),.2)*step(.42,fract(p.x/1.9+h.x))*step(fract(p.x/1.9+h.x),.8);c=mix(c,vec3(.45,.62,.85)*1.2,mo);}}
  if(k>2.1&&k<2.5&&d.y<0.){float w=(.75-ro.y)/d.y;vec3 q=ro+d*w;vec2 g=vec2(q.x/1.75+h.x,q.z/1.5+.1),f=fract(g);if(w>0.&&q.z<p.z&&q.z<dep-1.6&&f.x>.24&&f.x<.76&&f.y>.2&&f.y<.75){vec3 r=h31(dot(floor(g),vec2(3.1,7.7))+seed);c=mix(vec3(.45,.30,.18),vec3(.62,.60,.56),step(.5,h2.y))*(length((f-vec2(.5+.2*(r.x-.5),.47))*vec2(1.75,1.5))<.13?1.7:1.);nr=vec3(0,1,0);p=q;}} // its tables
  if(uPn>.5&&k>1.5&&k<2.5){float n=2.4+2.6*h2.y,lod=log2(max(fwidth(vUV.y)*128.,.001));for(int i=0;i<5;i++){if(float(i)>n)break;vec3 r=h31(seed*2.3+float(i)*17.7+1.);float z=1.1+float(i)*.85+r.x*.65;if(z>p.z)break; // customers, the nearest first
    vec3 q=ro+d*(z/d.z);vec2 e=vec2(q.x-.55-r.y*(rm.x-1.1),q.y);if(abs(e.x)>.49||e.y<0.||e.y>1.96)continue;if(fract(r.z*37.)>.5)e.x=-e.x;float id=floor(r.z*15.99);vec4 m=textureLod(tP,vec2((mod(id,8.)+.5+e.x)/8.,(floor(id/8.)+(1.98-e.y)*.5)*.5),max(lod+log2(1.+z/max(D,1.)),0.));if(m.a<.4)continue;m.rgb/=m.a;c=m.rgb*m.rgb*1.15;nr=vec3(0,0,-1);p=q;break;}}
  float lit=step(h2.x*.999,litP(k<.5?0.:1.,uHour));if(k>1.5&&k<2.5)lit=1.;if(k>3.5&&k<4.5)lit=1.;
  vec3 lc=mix(vec3(1.,.72,.42),vec3(1.,.86,.66),h.x);if(k>.5&&k<1.5||k>2.5&&k<3.5)lc=mix(vec3(1.,.93,.82),vec3(.86,.95,1.),h.x);if(k>1.5&&k<2.5)lc=vec3(1.,.86,.64);
  vec3 lp=vec3(rm.x*.5,rm.y-.25,k<.5?1.9:2.4);float ld=length(p-lp);vec3 L=(lp-p)/max(ld,.01);float at=(.35+.65*sat(dot(nr,L)))/(1.+ld*ld*(k<.5?.32:.13));
  float vis=texture(tVis,volUV(vP+N*1.)).a*2.;vec3 day=skyIrr(vec3(0,0,0)+N*.6)*sat(vis)*exp(-p.z*.55)*.42;
  vec3 room=c*(lc*at*lit*(k>1.5&&k<2.5?1.9:k<.5?1.05:1.25)+day);
  if(k<1.5){float cv=h.z*.9;float side=min(uv.x,rm.x-uv.x)-(rm.x*.5-.62);float full=step(.80,h2.y);float cu=k<.5?max(step(side,.34*cv),full*step(rm.y*(.25+.6*h.x),uv.y)):full*step(.5*rm.y,uv.y);float fold=.72+.28*sin(uv.x*(k<.5?38.:0.)+sin(uv.x*9.)*2.);vec3 cc=mix(vec3(.72,.69,.63),mix(vec3(.55,.35,.3),vec3(.35,.45,.5),h.y),h2.z*.7)*fold;vec3 cl=cc*(lc*lit*.34+skyIrr(N)*sat(vis)*.22);room=mix(room,cl,cu*.96);}
  vec3 nw=vec3(vn(vP.xy*1.1+vP.z)-.5,vn(vP.yz*1.3+vP.x+7.)-.5,vn(vP.zx*1.2+3.)-.5)*.006+(h31(dot(pane,vec2(7.,131.))+seed*.01+floor(vG.z))-.5)*.010;vec3 n=normalize(N+nw*step(D,400.)*1.3);
  float nv=sat(dot(n,V));float F=F0+(1.-F0)*pow(1.-nv,5.);vec3 r=reflect(-V,n);vec3 e=textureLod(tEnv,r,.6).rgb*mix(.45,1.,sat(vis*1.6));
  if(k>3.2&&k<3.5){tintG=vec3(.56,.9,.9);e*=vec3(.62,.96,1.);F=.24+.76*F;}vec3 g=room*tintG*(1.-F)+e*F;float sh=dot(N,uSun)>0.?sunShadow(N)*smoothstep(.4,.9,shd):0.;vec3 H=normalize(uSun+V);g+=uSunCol*sh*F*min(D_GGX(sat(dot(n,H)),.0035),3000.)*.05;
  if(uWet>.05){float q=vn(vP.xy*9.+vP.z*9.)*vn(vP.xy*vec2(26.,5.)+vP.z*20.);g*=1.-.18*uWet*smoothstep(.2,.5,q);}
  if(frame>.001){Surf s=surf();s.alb=k>4.?vec3(.028):vec3(.11,.115,.12);s.rough=.45;s.metal=k>4.?0.:.6;if(wallm>0.){float m=vn(vUV*.7+vG.z)*.6+vn(vUV*3.1)*.4;vec4 dA=texture(tDirt,vec2(vP.x+vP.z,vP.y)/7.),dB=texture(tDirt,vec2((vP.x-vP.z)*1.4,vP.y*.12)/5.+.31);vec3 w=wc*(.80+.3*m)*(.86+.28*dA.r);w*=1.-.30*smoothstep(.45,.80,dB.r)*(.35+.65*run);w=mix(w,wc*1.12+.03,sill*.8);s.alb=mix(s.alb,w,wallm);s.rough=mix(s.rough,.85,wallm);s.metal*=1.-wallm;}s.alb*=mix(1.,shd,.85);s.ao=min(s.ao,mix(1.,.62,rev));s.n=rev>.5?rn:N;g=mix(g,shade(s,vP,V),frame);}
  o=vec4(fogMix(g,vP),1.);}`);
  Object.assign(mats.glass.uniforms, { tP: { value: null }, uPn: { value: 0 } });
  mats.sign = mk(`in vec2 aE;out vec3 vP,vN;out vec2 vUV;flat out vec2 vE;void main(){vP=position;vN=normal.xyz;vUV=uv;vE=aE;gl_Position=AT(position);}`, head + `in vec3 vP,vN;in vec2 vUV;flat in vec2 vE;out vec4 o;uniform sampler2D tS;void main(){${CLIP}Surf s=surf();vec4 t=texture(tS,vUV);s.alb=t.rgb*t.rgb;s.rough=.5;s.n=normalize(vN);float on=max(uNight,vE.y);s.emi=mix(t.rgb*t.rgb,t.rgb*t.rgb*smoothstep(.1,.5,t.a),step(.5,vE.x))*vE.x*on*2.4;vec3 V=normalize(-vR);o=vec4(fogMix(shade(s,vP,V),vP),1.);}`, { tS: { value: null } });
  mats.screen = mk(`out vec3 vP,vN;out vec2 vUV;void main(){vP=position;vN=normal.xyz;vUV=uv;gl_Position=AT(position);}`, head + `in vec3 vP,vN;in vec2 vUV;out vec4 o;uniform sampler2D tS;uniform vec4 uSc;void main(){${CLIP}float n=uSc.x;float t=uTime/7.+floor(vP.x*.02+vP.z*.03);float a=mod(floor(t),n),b=mod(a+1.,n);float k=smoothstep(.88,1.,fract(t));vec2 u=vUV;u.y=1.-u.y;vec3 A=texture(tS,vec2(u.x,1.-(a+clamp(u.y,.01,.99))/n)).rgb,B=texture(tS,vec2(u.x,1.-(b+clamp(u.y,.01,.99))/n)).rgb;vec3 c=mix(A,B,step(u.x,k));c*=c;vec2 px=vUV*uSc.yz;float D=length(-vR);vec2 q=abs(fract(px)-.5);float dot_=mix(smoothstep(.5,.25,max(q.x,q.y))*1.5,1.,smoothstep(10.,45.,D));c*=dot_*(1.3+2.6*uNight)*(1.+.0*D);vec3 V=normalize(-vR);c+=env(reflect(-V,normalize(vN)),.4)*.03;o=vec4(fogMix(c,vP),1.);}`, { tS: { value: null }, uSc: { value: new THREE.Vector4(8, 320, 180, 0) } });
  mats.water = mk(`out vec3 vP;void main(){vP=position;gl_Position=AT(position);}`, head + `in vec3 vP;out vec4 o;uniform sampler2D tCoast;uniform vec4 uCoast;uniform float uShore;uniform vec2 uSeaO;
    vec3 wv(vec2 p,float D){vec2 g=vec2(0);float a=.05,f=.16;float t=uTime;for(int i=0;i<7;i++){float an=float(i)*1.93+.4;vec2 d=vec2(cos(an),sin(an));float w=f*6.28;float ph=dot(p+uSeaO,d)*w+t*sqrt(9.8*w)*.55+vn((p+uSeaO)*f*.7+float(i))*3.;g+=d*cos(ph)*a*w*smoothstep(2600.*f,120.*f,D*f*f*30.);a*=.62;f*=1.72;}g*=.55+.25*uRain;return normalize(vec3(-g.x,1.,-g.y));}
    void main(){if(uMirrorY>-900.)discard;vec3 V=-vR;float D=length(V);V/=D;vec3 n=wv(vP.xz,D);float nv=max(dot(n,V),.02);float F=.02+.98*pow(1.-nv,5.);F=min(F,.92);vec3 R=reflect(-V,n);R.y=abs(R.y)+.02;vec3 e=env(normalize(R),.05);
      if(uRefl.z>.5&&abs(uRefl.w-(${WATER_Y.toFixed(1)}))<.01){vec2 uv=gl_FragCoord.xy*uRefl.xy;uv.y=1.-uv.y;uv+=n.xz*vec2(.35,.9)*.16;vec4 m=textureLod(tRefl,uv,0.);e=m.rgb;}
      float sh=1.;float beach=smoothstep(${(BEACH.z1+10).toFixed(1)},${(BEACH.z1-18).toFixed(1)},vP.z)*step(${BEACH.x0.toFixed(1)},vP.x)*step(vP.x,${BEACH.x1.toFixed(1)})*step(${BEACH.z0.toFixed(1)},vP.z);float dp=9.;if(uShore>.5){vec2 q=(vP.xz-uCoast.xy)*uCoast.zw;if(max(abs(q.x-.5),abs(q.y-.5))<.499)dp=textureLod(tCoast,q,0.).r;beach=smoothstep(3.2,.05,dp);}vec3 deep=vec3(.010,.052,.062),shal=vec3(.10,.24,.22);vec3 b=mix(deep,shal,beach);vec3 li=skyIrr(vec3(0,1,0))+uSunCol*max(uSun.y,0.)*.35;vec3 c=b*li*(1.-F)+e*F;
      vec3 H=normalize(uSun+V);c+=uSunCol*min(D_GGX(sat(dot(n,H)),.012),900.)*.02*F*8.;
      float sw=vP.z+1.6*sin(vP.x*.05+uTime*.12)+2.2*sin(uTime*.55+vn(vP.xz*.08)*4.);float fo=smoothstep(4.,0.,abs(sw-${(BEACH.z1-10.5).toFixed(1)}))+.6*smoothstep(1.5,0.,abs(mod(sw+uTime*1.1,14.)-7.))*beach;if(uShore>.5){float w=dp*12.+1.1*sin(uTime*.55+vn(vP.xz*.07)*5.);fo=smoothstep(3.2,.2,abs(w-1.4))+.55*smoothstep(1.3,0.,abs(mod(w+uTime*1.1,13.)-6.5))*smoothstep(26.,8.,w);}fo*=smoothstep(.42,.62,fbm(vP.xz*1.3+uTime*.15));c=mix(c,li*.62,sat(fo*beach));
      o=vec4(fogMix(c,vP),1.);}`);
  return mats;
}
// writing and pictures from a canvas, on something that may move. glow: how much light it gives by itself, by day and at night; what is see-through in the picture is left out
mats.boardFactory = (tex, glow = [.25, 1.6]) => mk(`out vec3 vP,vN;out vec2 vUV;void main(){vP=(modelMatrix*vec4(position,1.)).xyz;vN=mat3(modelMatrix)*normal;vUV=uv;gl_Position=ATM(position);}`, head + `in vec3 vP,vN;in vec2 vUV;out vec4 o;uniform sampler2D tS;uniform vec2 uGl;void main(){${CLIP}vec4 t=texture(tS,vUV);if(t.a<.45)discard;Surf s=surf();s.alb=t.rgb*t.rgb;s.rough=.5;s.n=normalize(vN);if(!gl_FrontFacing)s.n=-s.n;s.emi=s.alb*mix(uGl.x,uGl.y,uNight);vec3 V=normalize(-vR);o=vec4(fogMix(shade(s,vP,V),vP),1.);}`, { tS: { value: tex }, uGl: { value: new THREE.Vector2(...glow) } }, { polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4 });
// something far away over the sea, in the haze: its own colours, a little sun, a lot of air in between
mats.afarFactory = () => mk(SV, COMMON + LIT + `uniform float uMist;in vec3 vP,vN;in vec2 vUV;flat in int vL;in vec3 vC;out vec4 o;void main(){if(uMirrorY>-900.&&vP.y<uMirrorY)discard;vec3 d=vR;float D=length(d);d/=D;vec3 N=normalize(vN);if(dot(N,d)>0.)N=-N;float s=pow(sat(dot(d,uSun)),8.);vec3 f=mix(uFogCol,uFogSun,s*.6);if(vL==GLOW){float k=uNight*(1.-uMist)*smoothstep(4200.,600.,D);if(k<.02)discard;o=vec4(mix(f,vC*1.6,k*.8),1.);return;}f*=mix(1.,.62,uNight);vec3 own=min(vC*(skyIrr(N)*.30+uSunCol*max(dot(N,uSun),0.)*.26),f*1.15);vec3 c=f*mix(vec3(.38,.49,.57),vec3(.62,.71,.79),smoothstep(500.,2300.,D))*(.72+.42*dot(vC,vec3(.33))+.16*max(dot(N,uSun),0.));c=mix(c,own,.42*exp(-D*.0008));c=mix(c,f*.9,smoothstep(16.,-2.,vP.y)*.38);o=vec4(mix(mix(c,fogMix(c,vP),.25*(1.-uNight)),f,uMist),1.);}`, {}, { side: THREE.DoubleSide, defines: { GLOW: L.glow } });
mats.beaconFactory = () => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { k: { value: 0 } }, vertexShader: 'out vec2 q;void main(){q=position.xy*2.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'precision highp float;in vec2 q;out vec4 o;uniform float k;void main(){float r=length(q),a=exp(-r*r*7.)*1.2+exp(-r*r*90.)*9.;o=vec4(vec3(1.,.93,.76)*a*k*smoothstep(1.,.7,r),1.);}' });
// the track of a boat on the water: aW is metres from its middle, metres along it, how fresh, how wide
mats.wakeFactory = () => mk(`in vec4 aW;out vec3 vP;out vec4 vA;void main(){vP=position;vA=aW;gl_Position=AT(position);}`, head + `in vec3 vP;in vec4 vA;out vec4 o;void main(){if(uMirrorY>-900.)discard;float w=max(vA.w,.1),x=abs(vA.x)/w,D=length(-vR);vec2 p=vec2(vA.x,vA.y);float n=fbm(p*vec2(1.5,.9)),m=fbm(p*vec2(5.5,3.4)+7.),q=vn(p*vec2(17.,12.));float t=n*.52+m*.40+q*.14;float mid=smoothstep(.50,.74,t+vA.z*vA.z*.42*(1.-x*.7)-.10-.12*x)*smoothstep(.80,.45,x);float rim=smoothstep(.55,.76,t+vA.z*.20-.04)*smoothstep(.26,.04,abs(x-.76));float a=max(mid,rim*.8)*smoothstep(0.,.45,vA.z);vec3 li=skyIrr(vec3(0,1,0))+uSunCol*max(uSun.y,0.)*.35;vec3 c=mix(vec3(.10,.24,.24),vec3(.62),sat(a*1.4))*li;o=vec4(fogMix(c,vP),sat(a*.92));}`, {}, { transparent: true, depthWrite: false, side: THREE.DoubleSide });
// water torn up by a hull: aS is metres along it (running), 0 at the hull to 1 where it falls back, how much, a number of its own
mats.sprayFactory = () => mk(`in vec4 aS;out vec3 vP;out vec4 vS;void main(){vP=position;vS=aS;gl_Position=AT(position);}`, head + `in vec3 vP;in vec4 vS;out vec4 o;void main(){if(uMirrorY>-900.)discard;vec2 p=vec2(vS.x+vS.w*31.,vS.y*1.6-uTime*1.7);float n=fbm(p*vec2(1.3,2.2)),m=vn(p*vec2(9.,8.)),q=vn(p*vec2(24.,20.)+3.);float a=smoothstep(.0,.10,vS.y)*smoothstep(1.,.55,vS.y);float d=n*.62+m*.30+q*.26+vS.z*.30-vS.y*.34-.06;float c=smoothstep(.47,.74,d)*a*sat(vS.z*2.2);if(c<.01)discard;vec3 li=skyIrr(vec3(0,1,0))*.95+uSunCol*(.10+.30*max(uSun.y,0.));o=vec4(fogMix(vec3(.66)*li,vP),c*.72);}`, {}, { transparent: true, depthWrite: false, side: THREE.DoubleSide });
mats.paneFactory = () => mk(`out vec3 vP,vN;void main(){vP=position;vN=normal;gl_Position=AT(position);}`, head + `in vec3 vP,vN;out vec4 o;void main(){if(uMirrorY>-900.)discard;vec3 N=normalize(vN),V=normalize(-vR);if(dot(N,V)<0.)N=-N;float nv=dot(N,V);float F=.05+.95*pow(1.-nv,5.);vec3 e=env(reflect(-V,N),.02);float sh=dot(N,uSun)>0.?sunShadow(N):0.;vec3 H=normalize(uSun+V);vec3 c=e*F+uSunCol*sh*min(D_GGX(sat(dot(N,H)),.004),2000.)*F*.05;o=vec4(fogMix(c/max(F+.05,.001),vP),F+.05);}`, {}, { transparent: true, depthWrite: false, side: THREE.DoubleSide });
// ---- models loaded from GLB files, drawn with instancing ----------------------
const IV = `
#ifdef INST
in vec4 iA,iB;in vec3 iC;
#else
uniform vec4 iA,iB;uniform vec3 iC;
#endif
#ifdef VCOL
in vec4 color;out vec3 vK;
#endif
#ifdef BILL
out vec3 vB;
#endif
out vec3 vP,vN;out vec2 vUV;out vec3 vC;
#ifdef INST
#define PUT vP=iA.xyz+R*p;gl_Position=ATO(vP);vP+=uO;
#else
#define PUT vP=iA.xyz+R*p;gl_Position=ATM(position);
#endif
`; // iA = x,y,z,yaw, x and z counted from uO ; iB = scale, phase, lit, turn of a wheel
const IVM = `float c=cos(iA.w),s=sin(iA.w);mat3 R=mat3(c,0,-s,0,1,0,s,0,c);vec3 p=(modelMatrix*vec4(position,1.)).xyz*iB.x;vec3 n=normalize(mat3(modelMatrix)*normal);
#ifdef SPIN
{float c2=cos(iB.w),s2=sin(iB.w);p.yz=vec2(p.y*c2-p.z*s2,p.y*s2+p.z*c2);n.yz=vec2(n.y*c2-n.z*s2,n.y*s2+n.z*c2);}
#endif
#ifdef TILT
{float hi=floor(iB.y/4096.),lo=iB.y-hi*4096.,a=hi/4095.*3.-1.5,b=lo/4095.-.5,c2=cos(a),s2=sin(a);p.xy=vec2(p.x*c2-p.y*s2,p.x*s2+p.y*c2);n.xy=vec2(n.x*c2-n.y*s2,n.x*s2+n.y*c2);c2=cos(b);s2=sin(b);p.yz=vec2(p.y*c2-p.z*s2,p.y*s2+p.z*c2);n.yz=vec2(n.y*c2-n.z*s2,n.y*s2+n.z*c2);}
#endif
`;
export const tilt = (roll, pitch) => Math.round((Math.max(-1.5, Math.min(1.5, roll)) + 1.5) / 3 * 4095) * 4096 + Math.round((Math.max(-.5, Math.min(.5, pitch)) + .5) * 4095); // lean of a vehicle, packed into the one free number of an instance
export function propMat(o = {}) {
  const u = { tM: { value: o.map || null }, tNm: { value: o.normalMap || null }, tR: { value: o.rmMap || null }, uPB: { value: new THREE.Vector4(o.rough ?? .7, o.metal ?? 0, 0, o.coat ?? 0) }, uCo: { value: new THREE.Vector3(...(o.color || [1, 1, 1])) }, uEm: { value: new THREE.Vector3(...(o.emi || [0, 0, 0])) }, uFl: { value: new THREE.Vector4(o.lampOnly ? 1 : 0, o.trans || 0, o.sway || 0, o.spec ?? 1) }, uAl: { value: o.alpha ?? 1 }, tL: { value: null }, ...(o.uniforms || {}) };
  const d = { ...(o.inst ? { INST: 1 } : {}), ...(o.map ? { MAP: 1 } : {}), ...(o.normalMap ? { NRM: 1 } : {}), ...(o.rmMap ? { RM: 1 } : {}), ...(o.leaf ? { LEAF: 1 } : {}), ...(o.cut ? { CUT: 1 } : {}), ...(o.tint ? { TINT: 1 } : {}), ...(o.a2c ? { A2C: 1 } : {}), ...(o.glass ? { GLASS: 1 } : {}), ...(o.spin ? { SPIN: 1 } : {}), ...(o.tilt ? { TILT: 1 } : {}), ...(o.fade ? { FADE: 1 } : {}), ...(o.vcol ? { VCOL: 1 } : {}), ...(o.own ? { OWN: 1 } : {}) /* its colours are in its points */, ...(o.bill ? { BILL: 1 } : {}), ...(o.palm ? { PALM: 1 } : {}), ...(o.ring ? { RING: 1 } : {}) };
  const SW = `if(uFl.z>0.){float w=uTime*1.1+iB.y*6.28;vec3 q=iA.xyz+uO+R*p;float h=smoothstep(.5,7.,p.y)*uFl.z;p.x+=(sin(w+q.x*.35)*.05+sin(w*2.7+q.z*1.7+p.y)*.018)*h;p.z+=(cos(w*.8+q.z*.3)*.05+cos(w*3.1+q.x*1.9)*.018)*h;}`;
  // a tree in the street must not grow into the rooms of the house beside it: what stands outside is left out where you are
  const OUT = o.inst && o.sway, m = mk(IV + `uniform vec4 uFl;uniform float uTime;${OUT ? 'uniform vec4 uRoomA,uRoomB,uRoomF;flat out float vOut;' : ''}void main(){${IVM}${SW}PUT vN=R*n;vUV=uv;vC=iC;
#ifdef VCOL
vK=color.rgb;
#endif
#ifdef BILL
vB=R*p;
#endif
${OUT ? 'vOut=0.;if(uRoomA.w>1.5){vec2 g=uRoomF.xy-(iA.xyz+uO).xz;vec2 e=uRoomF.zw==vec2(0.)?(iA.xyz+uO).xz:vec2(g.x*uRoomF.w-g.y*uRoomF.z,dot(g,uRoomF.zw));if(e.x<uRoomA.x||e.x>uRoomB.x||e.y<uRoomA.z||e.y>uRoomB.z)vOut=1.;}' : ''}}`, head + DITH + `
#ifdef VCOL
in vec3 vK;
#endif
#ifdef BILL
in vec3 vB;
#endif
in vec3 vP,vN,vC;in vec2 vUV;out vec4 o;${OUT ? 'flat in float vOut;' : ''}
uniform sampler2D tM,tNm,tR;uniform vec4 uPB,uFl;uniform vec3 uCo,uEm;uniform float uAl;
    void main(){${CLIP}${ONLY}${OUT ? 'if(vOut>.5){vec3 q=inRoom(vP);if(all(greaterThan(q,uRoomA.xyz-.04))&&all(lessThan(q,uRoomB.xyz+.04)))discard;}' : ''}Surf s=surf();vec3 N=normalize(vN);if(!gl_FrontFacing)N=-N;vec4 t=vec4(1);
    #ifdef MAP
      t=texture(tM,vUV);
    #endif
    #if defined(LEAF)||defined(CUT)
      float al=t.a;
      #if defined(LEAF)||defined(BILL)
      #ifdef MAP
      {vec2 z=vUV*vec2(textureSize(tM,0));float mip=max(0.,.5*log2(max(dot(dFdx(z),dFdx(z)),dot(dFdy(z),dFdy(z)))));t.a*=1.+mip*.22;} // smaller pictures of a twig are paler: without this a crown gets thinner the further away it is
      al=sat((t.a-.42)/max(fwidth(t.a),.0001)+.5);
      #endif
      #endif
      #ifdef A2C
      if(al<.05)discard;
      #else
      if(al<max(dth(),.06))discard;al=1.;
      #endif
    #else
      float al=uAl;
      #ifdef FADE
      if(al<=dth())discard;al=1.;
      #endif
    #endif
    vec3 co=uCo*t.rgb;
    #ifdef OWN
      co*=vK;
    #endif
    #ifdef TINT
      #if !defined(LEAF)
      co*=vC;
      #endif
    #endif
    s.alb=co*co;s.rough=uPB.x;s.metal=uPB.y;s.n=N;s.coat=uPB.w;s.spec=uFl.w;
    #ifdef RING
      {vec2 q=vec2(atan(vN.z,vN.x)*.22,vP.y);vec4 d=texture(tDirt,q/3.),e=texture(tDirt,vec2(q.x*2.,q.y/8.));float y=(vP.y+(d.r-.5)*.16)/.17,f=fract(y);s.alb*=(.72+.5*d.r)*(.86+.28*d.a)*(1.-.20*smoothstep(.16,.02,min(f,1.-f))*(.4+d.b*1.2))*mix(1.,.72,smoothstep(.5,.85,e.r));s.n=normalize(N+vec3(0,(smoothstep(.0,.12,f)-smoothstep(.88,1.,f)-1.)*.0+(step(.5,f)-.5)*.22*smoothstep(.2,.04,min(f,1.-f)),0));} // rings of old leaves up the trunk of a palm
    #endif
    #ifdef RM
      vec3 rm=texture(tR,vUV).rgb;s.rough=clamp(rm.g*uPB.x,.05,1.);s.metal=rm.b*uPB.y;
    #endif
    #ifdef NRM
      vec3 nm=texture(tNm,vUV).xyz*2.-1.;s.n=normalize(cotan(N,vR,vUV)*vec3(nm.xy,max(nm.z,.2)));
    #endif
    #ifdef LEAF
      #ifdef VCOL
      {vec3 F=normalize(cross(dFdx(vR),dFdy(vR)));float e=abs(dot(F,normalize(vR))); // a twig seen from its edge would be a hard line
      #ifdef A2C
      al*=smoothstep(.05,.36,e);if(al<.05)discard;
      #else
      if(e<.2)discard;
      #endif
      }
      #endif
      s.trans=.44;s.n=N*(gl_FrontFacing?1.:-1.);s.alb*=vC*vC;{float l=dot(s.alb,vec3(.3,.6,.1));bool g=s.alb.g>s.alb.r*1.02;s.alb=mix(vec3(l),s.alb,g?.74:.80)*(g?vec3(.80,.90,.68):vec3(.92));}s.rough=.58;s.spec=.5;s.ao=.52+.42*smoothstep(-.7,.8,s.n.y);
      #ifdef VCOL
      {float k=smoothstep(.25,.95,dot(vK,vec3(.333)));s.ao*=mix(.62,1.12,k);s.trans*=.6+.4*k;s.alb*=vK/max(dot(vK,vec3(.333)),.05)*mix(.62,1.12,k);} // darker towards the middle of the crown
      #endif
      #ifdef PALM
      s.alb*=mix(.62,1.18,h21(floor(vN.xz*9.)+floor(vN.y*7.)));s.trans=.22;s.rough=.44;
      #endif
    #endif
    #ifdef BILL
      {vec3 F=normalize(cross(dFdx(vR),dFdy(vR))),v=normalize(vR);al*=smoothstep(.05,.32,abs(dot(F,v)));float l=dot(s.alb,vec3(.3,.6,.1));s.alb=mix(vec3(l),s.alb,.84)*vC*vC;if(al<.05)discard;vec3 r=normalize(vec3(v.z,0,-v.x));float side=dot(vB,r);s.n=normalize(r*side*.22-v*.55+vec3(0,.55,0));s.trans=.2;s.spec=.2;s.ao=.8;} // both cards take the light like one round crown, and a card seen from its edge fades away
    #endif
    s.trans=max(s.trans,uFl.y);s.emi=uEm*(uFl.x>.5?uLamp:1.);
    vec3 V=normalize(-vR);float open=sat(texture(tVis,volUV(vP+N*.6+vec3(0,.7,0))).a*3.2-.35);wetten(s,vP,N,open,.45,0.);
    #ifdef GLASS
      float nv=sat(dot(s.n,V));float F=.05+.95*pow(1.-nv,5.);vec3 e=env(reflect(-V,s.n),.03);vec3 g=e*F+s.alb*skyIrr(N)*.05;vec3 H=normalize(uSun+V);g+=uSunCol*min(D_GGX(sat(dot(s.n,H)),.006),900.)*F*.05;o=vec4(fogMix(g,vP),clamp(al+F,0.,1.));return;
    #endif
    o=vec4(fogMix(shade(s,vP,V),vP),al);}`, u, { defines: d, side: o.side ?? THREE.FrontSide, alphaToCoverage: !!o.a2c && !o.glass /* glass is blended; both together make a pattern of dots */, transparent: !!o.glass, depthWrite: !o.glass });
  if (!o.inst) { m.uniforms.iA = { value: new THREE.Vector4(0, 0, 0, 0) }; m.uniforms.iB = { value: new THREE.Vector4(1, 0, 0, 0) }; m.uniforms.iC = { value: new THREE.Vector3(1, 1, 1) }; }
  m.userData.depth = mk(IV + `uniform vec4 uFl;uniform float uTime;void main(){${IVM}${SW}PUT vUV=uv;}`, `precision highp float;in vec2 vUV;out vec4 o;uniform sampler2D tM;void main(){
    #if (defined(LEAF)||defined(CUT))&&defined(MAP)
    if(texture(tM,vUV).a<.40)discard;
    #endif
    o=vec4(1);}`, { tM: u.tM, uFl: u.uFl, ...(o.inst ? {} : { iA: m.uniforms.iA, iB: m.uniforms.iB, iC: m.uniforms.iC }) }, { defines: d, side: THREE.DoubleSide });
  return m;
}
// ---- people --------------------------------------------------------------------
const BV = `in vec4 aJ,aW;in vec4 iR;uniform sampler2D tBones;uniform float uBN;out vec3 vP,vN;out vec2 vUV;out vec3 vC;out vec3 vO;flat out float vRow;
mat4 bone(float j,float r){int x=int(j+.5)*3,y=int(r+.5);vec4 a=texelFetch(tBones,ivec2(x,y),0),b=texelFetch(tBones,ivec2(x+1,y),0),c=texelFetch(tBones,ivec2(x+2,y),0);return transpose(mat4(a,b,c,vec4(0,0,0,1)));}
mat4 skin(){return bone(aJ.x,iR.x)*aW.x+bone(aJ.y,iR.x)*aW.y+bone(aJ.z,iR.x)*aW.z+bone(aJ.w,iR.x)*aW.w;}`;
export const bones = { tBones: { value: null }, uBN: { value: 1 } };
// blood on clothes and skin: up to four stains per body (a point on the body as it was modelled, and a radius); a body that has some carries .25 on top of its row number
export const STAINS = 4, stainData = new Float32Array(STAINS * 128 * 4); const stainTex = new THREE.DataTexture(stainData, STAINS, 128, THREE.RGBAFormat, THREE.FloatType); stainTex.minFilter = stainTex.magFilter = THREE.NearestFilter; stainTex.needsUpdate = true; export const stainsChanged = () => { stainTex.needsUpdate = true; };
const STAIN = `in vec3 vO;flat in float vRow;uniform sampler2D tStain;float stain(){float m=0.;if(fract(vRow+.01)<.2)return m;for(int i=0;i<4;i++){vec4 w=texelFetch(tStain,ivec2(i,int(vRow)),0);if(w.w<=0.)continue;vec3 d=vO-w.xyz;d.y*=d.y<0.?.45:1.2;float n=vn(vec2(vO.x*34.+vO.z*21.,vO.y*13.)+w.xy*50.)*.7+vn(vO.xy*95.+vO.z*70.)*.3;m=max(m,smoothstep(1.,.78,length(d)/w.w+(n-.5)*.85));}return m;}
`;
export function skinMat(t, hair, a2c) {
  const u = { ...bones, tStain: { value: stainTex }, tM: { value: t.c }, tNm: { value: t.n }, tH: { value: t.h }, ...(t.dye ? { uDye: { value: t.dye.c }, uDyf: { value: t.dye.f } } : {}) };
  const m = mk(BV + `void main(){mat4 B=skin();vP=(B*vec4(position,1.)).xyz;gl_Position=ATO(vP);vP+=uO;vN=mat3(B)*normal;vUV=uv;vC=iR.yzw;vO=position;vRow=iR.x;}`, head + DITH + STAIN + `in vec3 vP,vN,vC;in vec2 vUV;out vec4 o;uniform sampler2D tM,tNm,tH;
    #ifdef DYE
    uniform vec4 uDye;uniform vec3 uDyf;
    #endif
    void main(){${CLIP}${ONLY}Surf s=surf();vec3 N=normalize(vN);vec3 V=normalize(-vR);float al=1.;
    #ifdef HAIR
      if(!gl_FrontFacing)N=-N;vec4 t=texture(tH,vUV);float a=sat((t.a-.30)/max(fwidth(t.a),.0001)*.5+.5);
      #ifdef A2C
      if(a<.04)discard;al=a;
      #else
      if(a<max(dth(),.08))discard;
      #endif
      s.alb=t.rgb*t.rgb;s.rough=.55;s.n=N;s.spec=.7;s.trans=.12;
    #else
      vec3 t=texture(tM,vUV).rgb;vec3 nm=texture(tNm,vUV).xyz*2.-1.;float D=length(-vR);
      #ifdef NRM
      N=normalize(cotan(N,vR,vUV)*vec3(nm.xy*.9,max(nm.z,.3)));
      #endif
      float skin=0.;if(vUV.x>.5||(t.r>t.g*1.18&&t.g>t.b*1.02&&t.r>.32)){float q=t.r-max(t.g,t.b);skin=smoothstep(.05,.16,q)*smoothstep(.62,.40,(t.r-t.b)/max(t.r,.01));skin*=vUV.x>.5?1.:.8;}
      if(vUV.x<.5&&skin<.3){float l=dot(t,vec3(.3,.6,.1));t=mix(t,l*vC*1.75,step(.01,vC.x)*.62);}
      #ifdef DYE
      if(vC.x<-.001&&(vUV.y>uDye.w||uDyf.z>.5&&vUV.x<.5)){const vec3 K=vec3(.3,.6,.1);float q=dot(t,K)/dot(uDye.rgb,K);float w=smoothstep(uDyf.x,uDyf.x*.55,length(t/max(t.r+t.g+t.b,.01)-uDye.rgb/(uDye.r+uDye.g+uDye.b)))*(uDyf.y>.5?smoothstep(.34,.52,q):1.);t=mix(t,min(-vC*q,vec3(1.)),w);skin*=1.-w;}
      #endif
      s.alb=t*t;s.alb=mix(s.alb,mix(vec3(dot(s.alb,vec3(.3,.6,.1))),s.alb,.80),skin);s.rough=mix(.82,.54,skin);s.spec=mix(.6,.85,skin);s.n=N;
      float bl=stain();if(bl>.01){s.alb=mix(s.alb,s.alb*.22+vec3(.030,.0012,.0011),bl*.94);s.rough=mix(s.rough,.30,bl*.8);skin*=1.-bl;}
      if(skin>.05){s.trans=.0;float nl=dot(N,uSun);s.emi=s.alb*vec3(.34,.17,.11)*uSunCol*skin*smoothstep(-.45,.1,nl)*smoothstep(.5,.0,nl)*.26*sunShadow(normalize(vN));}
    #endif
    float open=sat(texture(tVis,volUV(vP+vec3(0,.7,0))).a*3.2-.35);wetten(s,vP,N,open*.6,.55,0.);
    o=vec4(fogMix(shade(s,vP,V),vP),al);}`, u, { defines: { ...(hair ? { HAIR: 1 } : {}), ...(t.nrm ? { NRM: 1 } : {}), ...(t.dye && !hair ? { DYE: 1 } : {}), ...(a2c && hair ? { A2C: 1 } : {}) }, side: hair ? THREE.DoubleSide : THREE.FrontSide, alphaToCoverage: !!(a2c && hair) });
  m.userData.depth = mk(BV + `void main(){vP=(skin()*vec4(position,1.)).xyz;gl_Position=ATO(vP);vUV=uv;vN=normal;vC=vec3(0);vO=position;vRow=0.;}`, `precision highp float;in vec2 vUV;out vec4 o;uniform sampler2D tH;void main(){
    #ifdef HAIR
    if(texture(tH,vUV).a<.4)discard;
    #endif
    o=vec4(1);}`, { ...bones, tH: u.tH }, { defines: hair ? { HAIR: 1 } : {}, side: THREE.DoubleSide });
  return m;
}
// what somebody wears that is no part of the figure: the bags (src/life/bags.js). aC: colour of a point, uv: how rough and how much of a metal it is
export function wornMat() {
  const m = mk(BV + `in vec3 aC;void main(){mat4 B=skin();vP=(B*vec4(position,1.)).xyz;gl_Position=ATO(vP);vP+=uO;vN=mat3(B)*normal;vUV=uv;vC=aC;vO=position;vRow=iR.x;}`, head + `in vec3 vP,vN,vC,vO;in vec2 vUV;out vec4 o;void main(){${CLIP}${ONLY}Surf s=surf();vec3 N=normalize(vN);vec3 V=normalize(-vR);float w=mix(.86+.22*vn(vec2(vO.x+vO.z,vO.y)*210.),1.,vUV.y);s.alb=vC*vC*w;s.rough=vUV.x;s.metal=vUV.y;s.n=N;float open=sat(texture(tVis,volUV(vP+vec3(0,.7,0))).a*3.2-.35);wetten(s,vP,N,open*.6,.5,0.);o=vec4(fogMix(shade(s,vP,V),vP),1.);}`, { ...bones }, { side: THREE.DoubleSide });
  m.userData.depth = mk(BV + `void main(){vP=(skin()*vec4(position,1.)).xyz;gl_Position=ATO(vP);vUV=uv;vN=normal;vC=vec3(0);vO=position;vRow=0.;}`, `precision highp float;out vec4 o;void main(){o=vec4(1);}`, { ...bones }, { side: THREE.DoubleSide }); return m;
}
// for things of their own that should sit in the same light (src/life/marks.js)
export const litMat = (vs, fs, u, o) => mk(vs, head + fs, u, o);
