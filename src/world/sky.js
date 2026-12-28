// Time of day and weather: drives the sun, sky, fog, rain and street lights.
import * as THREE from 'three';
import { U, sunLight } from '../engine/gfx.js';
import { clamp, damp, lerp, smooth } from '../engine/util.js';
export const WEATHER = { // cover = clouds, dark = heavy sky, mie = haze, fog = metres-scale mist, rain
  clear: { label: 'Clear', cover: .34, dark: 0, mie: 5e-6, fog: .00055, rain: 0 }, fair: { label: 'Fair', cover: .52, dark: 0, mie: 7e-6, fog: .0007, rain: 0 }, cloudy: { label: 'Overcast', cover: .82, dark: .5, mie: 1.2e-5, fog: .0013, rain: 0 },
  rain: { label: 'Rain', cover: .97, dark: .85, mie: 1.8e-5, fog: .0032, rain: 1 }, drizzle: { label: 'Light rain', cover: .9, dark: .65, mie: 1.5e-5, fog: .0025, rain: .4 }, fog: { label: 'Fog', cover: .7, dark: .45, mie: 2.2e-5, fog: .0125, rain: 0 },
};
const NEXT = { clear: ['fair', 'fair', 'clear', 'cloudy'], fair: ['clear', 'cloudy', 'fair', 'drizzle'], cloudy: ['rain', 'fair', 'drizzle', 'fair', 'fog'], rain: ['drizzle', 'cloudy'], drizzle: ['cloudy', 'rain', 'fair'], fog: ['fair', 'cloudy'] };
export class Clock {
  constructor(gfx) { this.gfx = gfx; this.hour = 9.4; this.day = 0; this.rate = 1 / 60; this.kind = 'fair'; this.auto = true; this.left = 420; this.s = { ...WEATHER.fair }; this.wet = 0; this.sun = new THREE.Vector3; this.moon = new THREE.Vector3; this.glow = new THREE.Vector3(.020, .013, .008); this.T = new THREE.Vector3; this.tm = 0; }
  set(kind, now) { this.kind = kind; this.left = 300 + Math.random() * 420; if (now) { this.s = { ...WEATHER[kind] }; this.wet = this.s.rain > 0 ? 1 : 0; } }
  get name() { return WEATHER[this.kind].label; } get days() { return ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'][this.day % 7]; }
  get temp() { return Math.round(15 + 6 * Math.sin((this.hour - 9) / 24 * 6.283) - this.s.dark * 4 + (this.day * 37 % 5)); }
  text() { const h = Math.floor(this.hour), m = Math.floor(this.hour % 1 * 60 / 5) * 5; return String(h).padStart(2, '0') + ':' + String(m).padStart(2, '0'); }
  dir(h, v) { const a = (h - 12) / 12 * Math.PI, la = .66, d = .20; return v.set(-Math.cos(d) * Math.sin(a), Math.sin(la) * Math.sin(d) + Math.cos(la) * Math.cos(d) * Math.cos(a), Math.sin(la) * Math.cos(d) * Math.cos(a) - Math.cos(la) * Math.sin(d)).normalize(); }
  update(dt, frozen) {
    if (!frozen) { this.hour += dt * this.rate; if (this.hour >= 24) { this.hour -= 24; this.day++; } if (this.auto && (this.left -= dt) < 0) { const n = NEXT[this.kind]; this.set(n[Math.floor(Math.random() * n.length)]); } }
    this.tm += dt * (1 + this.rate * 20); const w = WEATHER[this.kind], s = this.s; for (const k of ['cover', 'dark', 'mie', 'fog', 'rain']) s[k] = damp(s[k], w[k], k === 'rain' ? .08 : .05, dt); if (s.rain < .02 && !w.rain) s.rain = 0; this.wet = s.rain > .1 ? Math.min(1, this.wet + dt * .03 * s.rain) : Math.max(0, this.wet - dt * .004 * (1 + Math.max(0, this.sun.y) * 2)); this.apply();
  }
  apply() {
    const s = this.s, sun = this.dir(this.hour, this.sun); this.dir(this.hour + 12, this.moon); this.moon.y = Math.abs(this.moon.y) * .8 + .1; if (this.sun.y > .1) this.moon.y = -.3; this.moon.normalize(); const day = smooth(-.12, .1, sun.y), night = 1 - smooth(-.09, .07, sun.y), clear = 1 - s.dark * .97, L = this.gfx.sky.light;
    sunLight(sun.y, s.mie, this.T).multiplyScalar(21 * clear * (1 - smooth(.6, .85, s.cover) * .75)); const useMoon = sun.y < -.05; U.uSun.value.copy(useMoon ? this.moon : sun); if (U.uSun.value.y < .035) { U.uSun.value.y = .035; U.uSun.value.normalize(); }
    if (useMoon) U.uSunCol.value.set(.45, .56, .8).multiplyScalar(.30 * clear * smooth(-.05, -.14, sun.y)); else U.uSunCol.value.copy(this.T); U.uNight.value = night; U.uHour.value = this.hour;
    const z = L.zen, h = L.hor, v = U.uSky0.value; v.copy(h).multiplyScalar(.55).addScaledVector(L.avg, .55).addScalar(.0045 + .024 * night); v.z += .012 * night; U.uSky1.value.copy(z).multiplyScalar(1.18).addScalar(.005).sub(v); U.uBounce.value.copy(this.T).multiplyScalar(Math.max(sun.y, 0) * .062).addScaledVector(L.avg, .13).addScalar(.0025); U.uBounce.value.x *= 1.05; U.uBounce.value.z *= .9;
    U.uFogCol.value.copy(h).multiplyScalar(.92).addScaledVector(this.glow, night * 1.6); U.uFogSun.value.copy(U.uFogCol.value).addScaledVector(this.T, .045 * (1 - s.dark)); U.uFog.value.set(s.fog + smooth(6.5, 5, Math.abs(this.hour - .5)) * .0004, .018, .97, 0); U.uRain.value = s.rain; U.uWet.value = this.wet; const lamp = clamp(1 - smooth(-.01, .10, sun.y) * (1 - s.dark * .25)); U.uLamp.value = lamp * 1.5; U.uInLamp.value = 1.15; this.lampOn = lamp > .3;
    this.gfx.sky.du.uSunD.value.copy(sun); this.gfx.sky.du.uDisc.value.copy(this.T).multiplyScalar(1); this.gfx.sky.set({ sun: sun.clone(), moon: this.moon, cover: s.cover, mie: s.mie, dark: s.dark, glow: this.glow.clone().multiplyScalar(night), t: this.tm });
    // the eye gets used to the colour of the light: an evening is golden, but white things do not turn orange
    const g = this.gfx.grade, w = g.wb ??= new THREE.Vector3(1, 1, 1), A = L.avg, k = .26 * Math.max(sun.y, .12), I = [this.T.x * k + A.x, this.T.y * k + A.y, this.T.z * k + A.z], l = I[0] * .3 + I[1] * .6 + I[2] * .1, q = .42 * day; w.set(...I.map(v => Math.min(1.7, Math.max(.6, (l / Math.max(v, 1e-4)) ** q))));
    g.warm = smooth(.35, .02, Math.abs(sun.y - .08)) * .35 - night * .30 - s.dark * .15; g.sat = 1.08 - s.dark * .12; g.con = 1.05;
  }
}
