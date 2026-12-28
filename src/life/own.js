// A character that somebody made themselves (src/core/look.js) as a member of the cast: its name says all there is to know about it, mix/<look>. The game draws it like everybody else (bodies.js).
// It is not listed when somebody goes through PEOPLE with for...in, so nobody in the streets ever looks like a player.
import { PEOPLE } from '../../content/people.js';
import { pack, unpack } from '../core/look.js';
export const own = code => { const mix = unpack(code), id = 'mix/' + pack(mix); if (!Object.hasOwn(PEOPLE, id)) Object.defineProperty(PEOPLE, id, { value: { g: mix.sex, hair: 1, tags: ['staff'], label: 'Your own', tint: 0, mix }, enumerable: false }); return id; };
/** the name of a member of the cast, as it was saved; null if there is none of that name (any more) */
export const known = av => typeof av !== 'string' ? null : av.startsWith('mix/') ? own(av.slice(4)) : Object.hasOwn(PEOPLE, av) ? av : null;
