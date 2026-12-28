// Falling rain: a box of streaks that follows the camera. A streak is hidden where the sky is covered or inside the building you are in.
import * as THREE from 'three';
import { U } from '../engine/gfx.js';
import { COMMON, LIT, EYE } from '../engine/glsl.js';
export class Rain {
  constructor(gfx, n = 7000) {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); const s = new Float32Array(n * 4); for (let i = 0; i < s.length; i++) s[i] = Math.random(); g.setAttribute('aS', new THREE.InstancedBufferAttribute(s, 4)); g.instanceCount = n; this.n = n;
    const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { ...U }, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      vertexShader: EYE + `in vec4 aS;uniform float uTime,uRain;uniform vec3 uCam;uniform vec4 uRoomA,uRoomB,uRoomF,uWinS,uWinA[8],uWinB[8],uWinF[8];uniform int uWinN;out float vA;out vec3 vP;out float vX;
vec3 inFront(vec3 p,vec4 f){vec2 d=f.xy-p.xz;return f.z==0.&&f.w==0.?p:vec3(d.x*f.w-d.y*f.z,p.y,dot(d,f.zw));}
void main(){vec3 B=vec3(22.,13.,22.),v=vec3(1.1,-(8.5+aS.w*2.5),.5);vec3 q=aS.xyz*B+v*uTime;q=mod(q-uCam+B*.5,B)-B*.5+uCam;q.y+=1.5;vec3 d=normalize(v),to=normalize(uCam-q),side=normalize(cross(d,to));float L=length(q-uCam);
vec3 p=q+side*position.x*(.0018+L*.0008)-d*position.y*(.34+.25*aS.w);vP=q;vX=position.x;vA=step(aS.w*.93+aS.x*.07,uRain)*smoothstep(.6,1.8,L)*smoothstep(11.,6.,L);
if(uRoomA.w>.5){vec3 e=inFront(q,uRoomF),a=step(uRoomA.xyz,e)*step(e,uRoomB.xyz);if(a.x*a.y*a.z>.5)vA=0.;}
if(vA>.001&&q.x>uWinS.x&&q.z>uWinS.y&&q.x<uWinS.z&&q.z<uWinS.w)for(int i=0;i<8;i++){if(i>=uWinN)break;vec3 e=inFront(q,uWinF[i]),a=step(uWinA[i].xyz,e)*step(e,uWinB[i].xyz);if(a.x*a.y*a.z>.5)vA=0.;}gl_Position=vA>.001?AT(p):vec4(2.,2.,2.,1.);}`,
      fragmentShader: COMMON + LIT + `in float vA;in vec3 vP;in float vX;out vec4 o;void main(){if(uMirrorY>-900.)discard;float open=vP.y>30.?1.:sat(texture(tVis,volUV(vP)).a*3.2-.35);float a=vA*open*(1.-vX*vX)*.36;if(a<.004)discard;vec3 c=uFogCol*1.12+uSunCol*.03+vec3(.16,.14,.11)*uLamp;o=vec4(c,a);}` });
    const o = this.mesh = new THREE.Mesh(g, m); o.frustumCulled = false; o.matrixAutoUpdate = false; o.renderOrder = 9; o.userData.noRefl = 1; o.visible = false; gfx.scene.add(o);
  }
  update(tier) { this.mesh.visible = U.uRain.value > .02; this.mesh.geometry.instanceCount = tier ? this.n : this.n >> 1; }
}
