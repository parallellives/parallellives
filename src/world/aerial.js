// A big city from the air. Houses are only built close by, so what lies further away is painted on the ground: the overview map as roofs, streets, parks and rivers, by night as lights.
import * as THREE from 'three';
import { U } from '../engine/gfx.js';
import { COMMON, LIT, EYE } from '../engine/glsl.js';
// many small squares: across a triangle of 100 km a graphics card works out the depth so roughly that a whole district would come and go
const plate = (x, z, S, q) => { const n = Math.round(S * 2 / q), P = new Float32Array((n + 1) ** 2 * 3), I = new Uint32Array(n * n * 6); for (let j = 0, k = 0; j <= n; j++) for (let i = 0; i <= n; i++) { P[k++] = x - S + i * q; k++; P[k++] = z - S + j * q; } for (let j = 0, k = 0; j < n; j++) for (let i = 0; i < n; i++) { const a = j * (n + 1) + i, b = a + n + 1; I.set([b, b + 1, a + 1, b, a + 1, a], k); k += 6; } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setIndex(new THREE.BufferAttribute(I, 1)); return g; };
export class Aerial {
  constructor(gfx) { this.gfx = gfx; this.mesh = null; }
  // live: the city; it needs the place and size of its overview map
  async open(live) {
    this.close(); const m = live.map; if (!m) return; const t = await new THREE.TextureLoader().loadAsync(live.data.tiles + 'map.webp').catch(() => null); if (!t || live.gone) return t?.dispose(); t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = this.gfx.aniso || 4;
    const w = t.image.width * m.m, h = t.image.height * m.m, x = m.x + w / 2, z = m.z + h / 2, S = 60000, g = plate(x, z, S, 1000);
    const q = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { ...U, tMap: { value: t }, uBox: { value: new THREE.Vector4(m.x, m.z, 1 / w, 1 / h) }, uIn: { value: 0 } }, vertexShader: EYE + 'out vec3 vP;void main(){vP=(modelMatrix*vec4(position,1.)).xyz;gl_Position=ATM(position);}',
      fragmentShader: COMMON + LIT + `in vec3 vP;out vec4 o;uniform sampler2D tMap;uniform vec4 uBox;uniform float uIn;
vec2 cells(vec2 p,float s,out vec2 f){p/=s;vec2 i=floor(p);f=p-i;return i;}
void main(){vec2 uv=(vP.xz-uBox.xy)*uBox.zw;vec2 e=max(abs(uv-.5)-.5,0.);vec3 m=mix(texture(tMap,uv).rgb,vec3(.894,.878,.82),step(1e-5,e.x+e.y));
 float D=length(vR),px=length(fwidth(vR.xz));
 float wat=smoothstep(.06,.16,m.b-m.r),grn=smoothstep(.05,.11,m.g-max(m.r,m.b))*(1.-wat),road=smoothstep(.915,.96,m.r)*(1.-wat)*(1.-grn);
 // a patchwork of roofs, as far as single ones can be told apart
 vec2 f,g;float turn=floor(vn(vP.xz*.0021)*6.)*.27;mat2 R=mat2(cos(turn),-sin(turn),sin(turn),cos(turn));vec2 q=R*vP.xz;vec2 i=cells(q,17.,f),j=cells(q+7.,61.,g);float h=h21(i),b=h21(j+9.),near=1.-smoothstep(5.,16.,px);
 vec3 roof=mix(vec3(.30,.285,.26),mix(vec3(.22,.24,.23),vec3(.44,.40,.35),h),near*.85);roof*=.82+.36*b;float gap=max(smoothstep(.88,.93,f.x),smoothstep(.86,.92,f.y));roof=mix(roof,vec3(.13,.135,.14),gap*near*.8);
 vec3 tree=mix(vec3(.052,.085,.032),vec3(.10,.135,.055),vn(vP.xz*.045))*(.7+.6*vn(vP.xz*.006));vec3 c=mix(roof,vec3(.25,.25,.25),road);c=mix(c,tree,grn);
 vec3 sunC=uSunCol*sat(uSun.y),li=sunC/PI+(uSky0+uSky1*.6)*.32;c*=li;
 vec3 V=normalize(-vR),r=reflect(-V,vec3(0,1,0));r.y=abs(r.y)+.02;float fr=.03+.97*pow(1.-sat(V.y),5.);vec3 w=mix(vec3(.010,.028,.034)*li*3.,env(normalize(r),.25),fr)+uSunCol*pow(sat(dot(normalize(r),uSun)),140.)*.5;c=mix(c,w,wat);
 // by night: lamps along the streets, windows between them
 vec2 l;vec2 n=cells(q,34.,l);vec2 k=vec2(h21(n+3.),h21(n+71.))*.7+.15;float s=max(3.2,px*1.1),dot1=smoothstep(s*1.6,s*.4,length((l-k)*34.)),on=step(.46,h21(n+13.)),far=smoothstep(9.,24.,px),lamp=mix(dot1*on,.11,far);vec3 warm=mix(vec3(1.,.62,.28),vec3(.8,.9,1.),step(.78,h21(n+29.)));
 vec2 a=abs(fract(vP.xz/30.)-.5)*30.;float beads=mix(smoothstep(7.,1.,length(a)),.2,far);c=mix(vec3(.56,.54,.50)*li,c,uIn);c+=uIn*uNight*(1.-wat)*((1.-grn*.93)*(1.-road)*lamp*warm*.9+road*(vec3(1.,.60,.26)*(.10+beads*1.0)));
 o=vec4(fogMix(c,vP),1.);}` });
    const M = this.mesh = new THREE.Mesh(g, q); M.position.y = -.2; /* above the plain ground, below streets and parks */ M.updateMatrix(); M.matrixAutoUpdate = false; M.updateMatrixWorld(); M.frustumCulled = false; M.userData.noRefl = 1; M.visible = false; this.gfx.scene.add(M);
  }
  // how high the eye is: from high enough up the painted ground takes the place of the plain one
  show(y, floor) { const M = this.mesh; if (!M) return; const on = y > 14; M.visible = on; M.material.uniforms.uIn.value = Math.min(1, Math.max(0, (y - 14) / 70)); /* comes and goes gently */ if (floor) floor.visible = !on; }
  close(floor) { const M = this.mesh; if (floor) floor.visible = true; if (!M) return; this.gfx.scene.remove(M); M.material.uniforms.tMap.value.dispose(); M.material.dispose(); M.geometry.dispose(); this.mesh = null; }
}
