// The shadow of vehicles farther away than the fine shadow maps reach (about 55 m ahead of you; the wide one is drawn too seldom for things that move).
// A flat piece on the road under each of them: it works out where the vehicle, taken as a box, keeps the sun off, and is darker right underneath, also without sun.
import * as THREE from 'three';
import { litMat } from '../engine/mats.js';
import { U } from '../engine/gfx.js';
const CAP = 160, O = U.uO.value;
const VS = `in vec4 iA,iB;uniform vec3 uSun;out vec3 vP;out vec2 vQ;flat out vec3 vB;flat out vec2 vS;
void main(){float c=cos(iA.w),s=sin(iA.w);vec2 w=-uSun.xz/max(uSun.y,.16);vS=vec2(w.x*c-w.y*s,w.x*s+w.y*c);vB=iB.xyz;vec2 e=vS*iB.z,a=min(-iB.xy,e-iB.xy)-.4,b=max(iB.xy,e+iB.xy)+.4;vQ=mix(a,b,position.xy*.5+.5);
vec3 p=vec3(iA.x+vQ.x*c+vQ.y*s,iA.y+.02+vQ.y*iB.w,iA.z-vQ.x*s+vQ.y*c)+uO;gl_Position=AT(p);vP=p;
vec3 q=vR;float d=length(q);gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*(q*(1.-min(.025,1.6/d))),1.);}`; // drawn a little nearer than it is, or the road would show through; nothing stands between
const FS = `in vec3 vP;in vec2 vQ;flat in vec3 vB;flat in vec2 vS;out vec4 o;
void main(){if(uMirrorY>-900.)discard;float d=length(vR);vec3 q=abs((uShM[1]*vec4(vR,1.)).xyz-.5);float far=max(q.x,q.y)<.49?0.:1.;
vec2 g=abs(vQ)-vB.xy;float under=smoothstep(.25,-.45,max(g.x,g.y))*.62*smoothstep(38.,58.,d),k=0.;
if(far>.5&&uShS.z>.5){vec2 z=mix(vS,vec2(1e-3),lessThan(abs(vS),vec2(1e-3))),a=(vQ-vB.xy)/z,b=(vQ+vB.xy)/z,lo=min(a,b),hi=max(a,b);float m=min(min(hi.x,hi.y),vB.z)-max(max(lo.x,lo.y),.12);k=smoothstep(0.,.35,m*max(length(vS),.6))*sunShadow(vec3(0,1,0));}
const vec3 L=vec3(.3,.6,.1);float amb=dot(skyIrr(vec3(0,1,0)),L),sun=dot(uSunCol,L)*.32*max(uSun.y,0.),dark=1.-(1.-under)*(1.-k*sun/max(sun+amb,1e-4));
if(dark<.004)discard;o=vec4(fogMix(vec3(0),vP)*dark,dark);}`;
export class Shade {
  constructor(gfx) {
    const g = this.geo = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); this.A = new THREE.InstancedBufferAttribute(new Float32Array(CAP * 4), 4); this.B = new THREE.InstancedBufferAttribute(new Float32Array(CAP * 4), 4); for (const a of [this.A, this.B]) a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('iA', this.A); g.setAttribute('iB', this.B); g.instanceCount = 0;
    const m = this.mesh = new THREE.Mesh(g, litMat(VS, FS, {}, { transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor })); m.frustumCulled = false; m.matrixAutoUpdate = false; m.renderOrder = .5; m.visible = false; m.userData.noRefl = true; m.userData.env = false; gfx.scene.add(m); this.n = 0;
  }
  put(it, K) { if (this.n >= CAP) return; const i = this.n++ * 4; this.A.array.set([it.x - O.x, it.y, it.z - O.z, it.a], i); this.B.array.set([K.W * .94, K.L * .49, K.H * (K.bike ? 1.2 : .86), -Math.tan(it.pitch || 0)], i); }
  end() { const n = this.n; this.n = 0; this.mesh.visible = n > 0; this.geo.instanceCount = n; if (n) for (const a of [this.A, this.B]) { a.clearUpdateRanges(); a.addUpdateRange(0, n * 4); a.needsUpdate = true; } }
}
