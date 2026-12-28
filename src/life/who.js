// Who somebody is: their name, their work and their temper follow from their number, so that they are the same person on everybody's screen, with the same voice (src/voice.js).
import { PEOPLE, NAMES } from '../../content/people.js';
import { JOBS, MOODS } from '../../content/dialogue.js';
import { spoken, shown } from './lines.js';
const NOT = { old: ['student', 'lifeguard', 'courier'], young: ['retired'] };
export const jobsFor = (old, jobs = JOBS) => jobs.filter(j => old ? !NOT.old.includes(j.id) && !j.young : !NOT.young.includes(j.id) && !j.old), isOld = av => !!PEOPLE[av]?.tags.includes('old');
/** a name as it is written on the screen, and as it is said */
export const named = n => ({ name: shown(n), called: spoken(n) });
/** job: what they do just now, if that is known (at the wheel of a taxi) */
export function whoIs(av, seed, job) { const P = PEOPLE[av], l = P.jobs && JOBS.filter(j => P.jobs.includes(j.id)).length ? JOBS.filter(j => P.jobs.includes(j.id)) : jobsFor(isOld(av)), works = P.tags.includes('work') && !P.tags.includes('casual') && JOBS.find(j => j.id === 'works'), N = NAMES[P.g]; return { ...named(N[seed % N.length]), job: job && P.place && JOBS.find(j => j.id === job) || works || l[(seed >> 5) % l.length], mood: MOODS[(seed >> 9) % MOODS.length] }; }
