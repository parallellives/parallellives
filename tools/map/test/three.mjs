// lets the checks without a browser load the game's own copy of three.js: node --import ./tools/map/test/three.mjs tools/map/test/ways.test.mjs seoul 60
import { registerHooks } from 'node:module'; const V = new URL('../../../vendor/', import.meta.url).href;
registerHooks({ resolve(s, c, n) { return n(s === 'three' ? V + 'three.module.min.js' : s.startsWith('three/addons/') ? V + 'addons/' + s.slice(13) : s, c); } });
