// What another player looks like: the character they made (src/core/look.js), as the server tells it. Whatever comes in is brought back to things that exist.
import { own } from '../life/own.js';
export const lookOf = p => own(p?.look);
