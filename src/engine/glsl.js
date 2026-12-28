// Shared shader code: one physically based surface model used by everything in the city.
import { ISLE, BEACH } from '../world/plan.js';
// the light volume covers the whole island, two metres to a cell
const vx = Math.floor(ISLE.x0 - 22), vz = Math.floor(ISLE.z0 - 14), vw = Math.ceil((ISLE.x1 + 22 - vx) / 8) * 8, vd = Math.ceil((BEACH.z1 + 24 - vz) / 8) * 8;
export const VOL = { x: vx, z: vz, w: vw, d: vd, h: 90, nx: vw / 2, nz: vd / 2, ny: 24 };

// Where something is, counted from the camera. A map is up to 40 km wide; numbers that big are only good to about 2 mm on a graphics card, and everything close by would tremble.
// uO: a round place not far from the camera, uEye: the camera counted from there (Gfx.origin and Gfx.eye). AT(p): for a point p of the map, ATM(p): for a point of an object that has a matrix, ATO(p): for a point counted from uO.
export const EYE = /* glsl */`uniform vec3 uO,uEye;out vec3 vR;
#define ATO(p) (vR=(p)-uEye,projectionMatrix*vec4(mat3(viewMatrix)*vR,1.))
#define AT(p) ATO((p)-uO)
#define ATM(p) (vR=(modelViewMatrix*vec4(p,1.)).xyz*mat3(viewMatrix),projectionMatrix*(modelViewMatrix*vec4(p,1.)))
`;
export const COMMON = /* glsl */`
precision highp float; precision highp sampler3D; precision highp sampler2DArray; precision highp sampler2DShadow;
uniform vec3 uCam, uSun, uSunCol, uSky0, uSky1, uBounce, uFogCol, uFogSun, uLampCol;
uniform vec4 uFog;          // density, height falloff, max, start
uniform float uTime, uWet, uRain, uNight, uLamp, uInLamp, uHour, uMirrorY;
uniform vec4 uVolA; uniform float uVolH;
uniform sampler3D tVis, tLampA, tLampD;
uniform samplerCube tEnv; uniform float uEnvMip;
uniform sampler2DShadow tSh0, tSh1, tSh2; uniform mat4 uShM[3]; /* counted from the camera */ uniform vec4 uShS; // texel size, soft, on, mode
uniform sampler2D tRefl; uniform vec4 uRefl; // 1/size, strength, plane y
uniform sampler2D tDirt; uniform vec2 uGO; // wear: r unevenness, g cracks, b spots, a grain (Gfx.dirt). Laid on the ground by vR.xz+uGO, which stays exact far from the middle of a map; it starts again every 96 m, so sizes must go into 96
uniform vec4 uHeadP[6]; uniform vec4 uHeadD[6]; uniform int uHeadN; uniform vec4 uRoomA,uRoomB,uRoomC,uRoomF; // the building you are inside: corners, light level, colour, daylight; F: a shop, measured from the middle of its front: where that is, which way it faces (0 for a building, measured along x and z)
uniform vec4 uHallF,uHallG; // its front door. F: the middle of the leaf, which way it faces; G: half its width, its top, whether you look in from the street, whether there is one
// shops whose real inside shows through their window (src/world/windows.js). A: low corner (across, up, inwards from the middle of the front, so that a shop may stand at any angle), how far the painted window is gone; B: high corner, light level; C: colour, daylight; F: middle of the front, which way it faces; G: half the width of the opening, its top, how deep the front itself is, on which side of what line the door is (50 more than the place of the line); S: round all of them
#define WIN 8
uniform int uWinN; uniform float uWinT; uniform vec4 uWinS,uWinA[WIN],uWinB[WIN],uWinC[WIN],uWinF[WIN],uWinG[WIN];
#define PI 3.14159265
uniform vec4 uDeep; uniform vec3 uDeepC; uniform int uHoleN; uniform vec4 uHole[10]; // the underground (src/play/metro.js): on, light level, half the width of an opening in the pavement, its length; colour of the light; the openings: first step, which way it goes down
// a point as seen from the middle of a front f: how far to the left as you walk in, how high, how far in
vec3 inFront(vec3 p,vec4 f){vec2 d=f.xy-p.xz;return vec3(d.x*f.w-d.y*f.z,p.y,dot(d,f.zw));}
// is this point behind the open front door of a house of a real city, seen through its opening from the street? (uHallG.z 2: such a house) There its hall is drawn, and nothing of the house from outside
bool ajar(vec3 p){if(uHallG.z<1.5)return false;vec2 f=uHallF.xy,n=uHallF.zw;float a=dot(uCam.xz-f,n),b=dot(p.xz-f,n);if(b>-.02||a<.01)return false;vec3 q=mix(uCam,p,a/(a-b));return abs(dot(q.xz-f,vec2(-n.y,n.x)))<uHallG.x&&q.y<uHallG.y&&q.y>uRoomA.y;}
vec3 inRoom(vec3 p){return uRoomF.z==0.&&uRoomF.w==0.?p:inFront(p,uRoomF);}
// which of those shops this point is in, or -1; and whether you would see it through that shop's window from where you are
int winAt(vec3 p,float m){if(uWinN==0||p.x<uWinS.x||p.z<uWinS.y||p.x>uWinS.z||p.z>uWinS.w||p.y>uWinT)return -1;for(int i=0;i<WIN;i++){if(i>=uWinN)break;vec3 q=inFront(p,uWinF[i]);if(all(greaterThan(q,uWinA[i].xyz-m))&&all(lessThan(q,uWinB[i].xyz+m)))return i;}return -1;}
bool winSeen(int i,vec3 p){vec4 f=uWinF[i];float a=dot(uCam.xz-f.xy,f.zw),b=dot(p.xz-f.xy,f.zw);if(b>=0.)return true;if(a<=.01)return false;vec3 q=mix(uCam,p,a/(a-b));return abs(dot(q.xz-f.xy,vec2(-f.w,f.z)))<uWinG[i].x&&q.y<uWinG[i].y;}
float sat(float x){return clamp(x,0.,1.);} vec3 sat(vec3 x){return clamp(x,0.,1.);}
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
vec3 h31(float p){vec3 q=fract(vec3(p)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xxy+q.yzz)*q.zyx);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*vn(p);p=p*2.03+17.1;a*=.5;}return s;}
// a lawn: from the colour of its picture to the colour it has here. A and B: the wear at 12 m and at 48 m
vec3 turf(vec3 c,vec4 A,vec4 B){float l=dot(c,vec3(.3,.6,.1));c=mix(c,vec3(l),.30);c*=mix(vec3(.70,.62,.42),vec3(.42,.54,.31),smoothstep(.15,.75,B.r*.65+A.r*.35));c=mix(c,l*vec3(.92,.86,.46),.38*smoothstep(.66,.98,A.r));return mix(c,vec3(.085,.062,.040)*(.7+.6*A.a),.55*smoothstep(.86,.96,B.a*.45+A.r*.55+.10*A.a));}
`;

export const LIT = /* glsl */`
in vec3 vR; // from the camera to this point
struct Surf{vec3 alb;float rough;float metal;vec3 n;vec3 emi;float ao;float trans;float coat;float spec;};
Surf surf(){Surf s;s.alb=vec3(.5);s.rough=.8;s.metal=0.;s.n=vec3(0,1,0);s.emi=vec3(0);s.ao=1.;s.trans=0.;s.coat=0.;s.spec=1.;return s;}
vec3 volUV(vec3 p){return vec3((p.xz-uVolA.xy)*uVolA.zw,sqrt(max(p.y,0.)/uVolH)).xyz;}
float shTap(int c,vec3 q){return c==0?texture(tSh0,q):c==1?texture(tSh1,q):texture(tSh2,q);}
const vec2 PD[8]=vec2[8](vec2(-.326,-.406),vec2(-.840,-.074),vec2(-.696,.457),vec2(-.203,.621),vec2(.962,-.195),vec2(.473,-.480),vec2(.519,.767),vec2(.185,-.893));
float sunShadow(vec3 N){
  if(uShS.z<.5)return 1.;
  for(int c=0;c<3;c++){
    float off=c==0?.018:c==1?.05:.22; float nl=sat(dot(N,uSun));
    vec3 q=(uShM[c]*vec4(vR+N*off*(1.6-nl)+uSun*off*.4,1.)).xyz; vec3 a=abs(q-.5);
    if(max(a.x,a.y)<.49&&q.z<1.&&q.z>0.){
      float r=(c==0?1.7:c==1?1.35:1.1)*uShS.x*uShS.y; float s=0.;
      for(int i=0;i<8;i++)s+=shTap(c,vec3(q.xy+PD[i]*r,q.z)); s*=.125;
      if(c==2){float e=smoothstep(.40,.49,max(a.x,a.y));s=mix(s,1.,e);}
      return s;
    }
  } return 1.;
}
vec3 skyIrr(vec3 n){return max(uSky0+uSky1*n.y+uSunCol*.018*max(dot(n.xz,uSun.xz),0.),0.);}
float D_GGX(float nh,float a){float a2=a*a;float d=nh*nh*(a2-1.)+1.;return a2/(PI*d*d);}
vec3 brdf(vec3 N,vec3 V,vec3 L,vec3 F0,float rough,vec3 dif){
  vec3 H=normalize(L+V);float nl=sat(dot(N,L)),nv=abs(dot(N,V))+1e-3,nh=sat(dot(N,H)),vh=sat(dot(V,H));
  float a=max(rough*rough,.004);float k=(rough+1.);k=k*k*.125;
  float G=.25/((nl*(1.-k)+k)*(nv*(1.-k)+k));vec3 F=F0+(1.-F0)*pow(1.-vh,5.);
  return (dif*(1.-F)+min(D_GGX(nh,a),4000.)*G*F)*nl;
}
vec2 envB(float r,float nv){vec4 c0=vec4(-1,-.0275,-.572,.022),c1=vec4(1,.0425,1.04,-.04);vec4 q=r*c0+c1;float a=min(q.x*q.x,exp2(-9.28*nv))*q.x+q.y;return vec2(-1.04,1.04)*a+q.zw;}
vec3 env(vec3 R,float r){return textureLod(tEnv,R,sqrt(r)*uEnvMip).rgb;}
vec3 envD(vec3 R,float r,float dp){vec3 e=env(R,r);return dp>0.?mix(e,uDeepC*uDeep.y*mix(.22,1.15,smoothstep(-.3,.9,R.y)),dp):e;}
vec3 fogMix(vec3 c,vec3 P){
  vec3 d=P-uCam;float L=length(d);vec3 r=d/max(L,1e-3);float k=uFog.y;if(L>900.)L=mix(L,900.,.8);
  float a=uCam.y*k,b=r.y*k*L;float od=uFog.x*exp(-max(a,-2.))*L*(abs(b)>1e-3?(1.-exp(-b))/b:1.);
  float f=min(1.-exp(-od),uFog.z);float s=pow(sat(dot(r,uSun)),8.);
  return mix(c,mix(uFogCol,uFogSun,s),f);
}
vec3 shade(Surf s,vec3 P,vec3 V){
  vec3 N=s.n;float nv=sat(dot(N,V));vec3 F0=mix(vec3(.04*s.spec),s.alb,s.metal);vec3 dif=s.alb*(1.-s.metal);
  vec3 vp=volUV(P+N*.95+vec3(0,.25,0));vec4 v=texture(tVis,vp);
  float vis=sat(v.a+dot(v.rgb,N));float open=sat(v.a*2.);
  float sh=dot(N,uSun)>-.35||s.trans>0.?sunShadow(N):0.;
  float dp=uDeep.x>0.?uDeep.x*smoothstep(-.35,-2.1,P.y):0.;if(dp>0.){vis*=1.-dp;sh*=1.-dp;} // under the ground daylight fades and lamps take over
  vec3 c=vec3(0);
  if(s.trans>0.){float nl=dot(N,uSun);float w=sat(nl*.6+.4);c+=dif*uSunCol*sh*w/PI*PI*.32*(1.+0.*PI);vec3 L=uSun;float b=pow(sat(dot(-V,L)),3.);c+=dif*vec3(1.25,1.2,.55)*uSunCol*sh*s.trans*(.10+.5*b);}
  else c+=brdf(N,V,uSun,F0,s.rough,dif/PI)*uSunCol*PI*.32*sh*(s.metal>0.?1.:1.);
  vec3 amb=skyIrr(N)*vis+uBounce*(.12+.88*open)*(.62-.38*N.y);
  vec4 la=texture(tLampA,vp);vec3 ld=texture(tLampD,vp).xyz*2.-1.;
  vec3 tone=uLampCol;
  if(uRoomA.w>.5){vec3 q=P+N*.12;vec3 e=inRoom(q),a=step(uRoomA.xyz-.03,e)*step(e,uRoomB.xyz+.03);float ri=a.x*a.y*a.z;if(uHallG.w>.5){vec2 d=q.xz-uHallF.xy;if(dot(d,uHallF.zw)>0.&&abs(dot(d,vec2(-uHallF.w,uHallF.z)))<uHallG.x+.14)ri=0.;}if(ri>.5){tone=uRoomC.rgb;la=vec4(0,0,0,uRoomB.w*(.80+.20*N.y));ld=vec3(0,1,0);amb=skyIrr(vec3(N.x,.35,N.z))*uRoomC.w+uSunCol*.010;}}
#ifndef OUTER
  {int w=winAt(P+N*.12,.03);if(w>=0){la=vec4(0,0,0,uWinB[w].w*(.80+.20*N.y));ld=vec3(0,1,0);amb=skyIrr(vec3(N.x,.35,N.z))*uWinC[w].w+uSunCol*.010;tone=uWinC[w].rgb;}}
#endif
  if(dp>0.){amb*=1.-dp;la=mix(la,vec4(0,0,0,uDeep.y*(.90+.10*N.y)),dp);ld=mix(ld,vec3(0,1,0),dp);tone=mix(tone,uDeepC,dp);}
  float lw=.42+.58*max(dot(N,ld),-.4);
  vec3 lamp=la.rgb*uLamp*lw; vec3 inl=tone*la.a*uInLamp*(.62+.38*N.y*.6+.12*dot(N,ld));
  amb+=lamp+inl; c+=dif*amb*s.ao;
  for(int i=0;i<uHeadN;i++){vec3 d=uHeadP[i].xyz-P;float l2=dot(d,d);if(l2>1600.)continue;vec3 L=d*inversesqrt(l2);float cs=dot(-L,uHeadD[i].xyz);float q=smoothstep(.80,.97,cs);if(q>0.)c+=brdf(N,V,L,F0,max(s.rough,.12),dif/PI)*uHeadP[i].w*vec3(1.,.95,.86)*q*min(60./(l2+2.),2.2);}
  vec3 R=reflect(-V,N);vec2 ab=envB(s.rough,nv);if(dp>0.)vis=mix(vis,.75,dp);float so=sat(pow(nv+s.ao*mix(vis,1.,.25),exp2(-16.*s.rough-1.))-1.+s.ao*mix(.15,1.,sat(vis*1.4)));
  vec3 e=envD(R,s.rough,dp);e+=(la.rgb*uLamp+uLampCol*la.a*uInLamp)*s.rough*.5;
  c+=e*(F0*ab.x+ab.y*s.spec)*mix(so,1.,s.metal*.5);
  if(s.coat>0.){float f=.04+.96*pow(1.-nv,5.);vec3 ec=envD(R,.03,dp);c=c*(1.-f*s.coat)+ec*f*s.coat*mix(.35,1.,sat(vis*1.5));vec3 H=normalize(uSun+V);c+=min(D_GGX(sat(dot(N,H)),.012),900.)*.045*uSunCol*sh*sat(dot(N,uSun))*s.coat;}
  return c+s.emi;
}
mat3 cotan(vec3 N,vec3 p,vec2 uv){vec3 a=dFdx(p),b=dFdy(p);vec2 c=dFdx(uv),d=dFdy(uv);vec3 e=cross(b,N),f=cross(N,a);vec3 T=e*c.x+f*d.x,B=e*c.y+f*d.y;float m=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-20));return mat3(T*m,B*m,N);}
// rain: ripples on anything flat, streaks and darkening everywhere under open sky
float ripple(vec2 p,float t,out vec2 g){vec2 i=floor(p),f=fract(p)-.5;vec2 h=h22(i);float k=fract(t+h.x);vec2 o=(h-.5)*.4;vec2 d=f-o;float l=length(d);float w=sin((l-k*.55)*42.)*smoothstep(.12,0.,abs(l-k*.5))*(1.-k);g=d/max(l,1e-3)*w;return w;}
void wetten(inout Surf s,vec3 P,vec3 Ng,float open,float porous,float puddle){
  float w=uWet*open;if(w<.01)return;float up=sat(Ng.y);
  float pd=puddle*up*smoothstep(.47,.60,fbm(P.xz*.19+3.7)*.70+fbm(P.xz*1.3)*.30+uWet*.17-.12);
  float ww=sat(w*(.75+.25*up));s.alb*=mix(1.,.44,ww*porous);s.alb*=1.-.35*pd*w;s.rough=mix(s.rough,mix(.36,.15,up),ww*.88);
  s.rough=mix(s.rough,.03,pd*w);s.n=normalize(mix(s.n,Ng,pd*w*.95+ww*.25*up));
  if(uRain>.01&&up>.7){vec2 g,g2;ripple(P.xz*3.1,uTime*1.3,g);ripple(P.xz*2.3+7.3,uTime*1.1+.4,g2);s.n=normalize(s.n+vec3(g.x+g2.x,0,g.y+g2.y)*uRain*(.10+.25*pd)*open);}
}
`;

// planar reflections for wet ground and water
export const REFL = /* glsl */`
vec3 mirror(vec3 N,vec3 P,vec3 V,float rough,vec3 fallback){
  if(uRefl.z<.01)return fallback;vec2 uv=gl_FragCoord.xy*uRefl.xy;uv.y=1.-uv.y;float d=length(uCam-P);
  uv+=N.xz*.22/(1.+d*.03);float r=rough*.035;vec3 c=vec3(0);float w=0.;
  for(int i=0;i<6;i++){vec2 o=PD[i]*vec2(.35,1.6)*r;vec4 t=textureLod(tRefl,uv+o,0.);c+=t.rgb;w+=1.;}
  return mix(fallback,c/w,uRefl.z);
}`;
