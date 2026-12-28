// Who may play: usernames, passwords, names, looks and saved games, kept in online/data on this computer and nowhere else.
import { randomBytes, randomInt, scrypt, createHash, timingSafeEqual } from 'node:crypto';
import { access, mkdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { alike, anybody, isLook, pack } from '../src/core/look.js';
import { startAt } from '../content/starts.js';
const ABC = 'abcdefghjkmnpqrstuvwxyz23456789', word = n => Array.from({ length: n }, () => ABC[randomInt(ABC.length)]).join('');
const same = (a, b) => timingSafeEqual(createHash('sha256').update(String(a)).digest(), createHash('sha256').update(String(b)).digest());
export const BAG = ['', 'laptop', 'utility'], KEY_MIN = 6, SAVE_MAX = 60000;
export const cleanName = s => String(s ?? '').normalize('NFC').replace(/\s+/g, ' ').trim(), low = s => cleanName(s).toLocaleLowerCase(); // names and usernames are the same in capitals and small letters
export class Accounts {
  constructor(dir) { this.dir = dir; this.queue = Promise.resolve(); }
  file(n) { return path.join(this.dir, n); }
  // written next to the old file first, so that a crash can never leave half a file; one after the other
  put(name, data) { return this.queue = this.queue.catch(() => { }).then(async () => { const f = this.file(name); await writeFile(f + '.new', typeof data === 'string' ? data : JSON.stringify(data, null, 1), { mode: 0o600 }); await rename(f + '.new', f); }); }
  async load() {
    await mkdir(path.join(this.dir, 'saves'), { recursive: true, mode: 0o700 }); const read = async (n, d) => { let t; try { t = await readFile(this.file(n), 'utf8'); } catch (e) { if (e.code === 'ENOENT') return d; throw e; } try { return JSON.parse(t); } catch { throw new Error(`${this.file(n)} is not readable as JSON. Correct it or restore a copy; it was left as it is.`); } };
    const s = await read('settings.json', null); this.fresh = !s; this.settings = { passkey: word(8), announceKey: randomBytes(32).toString('hex'), ...s }; if (!s || Object.keys(this.settings).some(k => !(k in s))) await this.put('settings.json', this.settings);
    // the admin's name and password are in a file of their own, to be read and changed with any editor. It is read again at every login, so a change counts at once
    if (!await read('admin.json', null)) await this.put('admin.json', { name: 'admin', password: word(16) });
    this.book = await read('users.json', null) || { next: 1, users: [] };
    // been: has entered the city at least once, and so shows up in the chat. Characters from before there was a chat have, if anything of theirs was saved
    // look: what they look like, as one word (src/core/look.js). If something in it is not in the game any more, they get another one
    for (const u of this.book.users) if (!isLook(u.look)) u.look = pack(anybody());
    for (const u of this.book.users) u.been ??= await access(this.file(`saves/${u.id}.json`)).then(() => true, () => false); return this;
  }
  set(o) { Object.assign(this.settings, o); return this.put('settings.json', this.settings); }
  passkey(p) { return same(p, this.settings.passkey); }
  async admin(name, password) { const a = JSON.parse(await readFile(this.file('admin.json'), 'utf8')); const n = same(low(name), low(a.name)), p = same(password, a.password); return !!a.name && !!a.password && n && p; }
  // passwords are kept only as a scrambled value that cannot be turned back, each with a salt of its own
  hash(password, salt) { return new Promise((ok, no) => scrypt(String(password), salt, 32, (e, b) => e ? no(e) : ok(b.toString('hex')))); }
  // a wrong username takes as long as a wrong password, so that nobody can find out which usernames there are
  async login(user, password) { const u = this.book.users.find(u => low(u.user) === low(user)), h = await this.hash(password, u?.salt || 'nobody'); return u && same(u.hash, h) ? u : null; }
  // no two characters look the same. Returns a word that says what is wrong with a look, or ''
  unlike(look, but) { return !isLook(look) ? 'look' : this.book.users.some(u => u !== but && alike(u.look, look)) ? 'twin' : ''; }
  async dress(u, look) { const why = this.unlike(look, u); if (!why && u.look !== look) { u.look = look; await this.write(); } return why; }
  // start: a place of content/starts.js. Returns the new user, or a word that says what is wrong
  async create({ name, user, password, look, start, bag = '' }) {
    name = cleanName(name); user = cleanName(user); password = String(password ?? ''); if (!/^[\p{L}\p{N}][\p{L}\p{N} ._'’-]{1,15}$/u.test(name)) return 'name'; if (!/^[\p{L}\p{N}][\p{L}\p{N}._-]{2,19}$/u.test(user)) return 'user'; if (password.length < KEY_MIN || password.length > 64) return 'short'; if (!isLook(look) || !BAG.includes(bag)) return 'look'; if (!startAt(start)) return 'where'; if (this.passkey(password)) return 'aspass';
    const salt = randomBytes(16).toString('hex'), hash = await this.hash(password, salt); if (this.book.users.some(u => low(u.name) === low(name))) return 'taken'; if (this.book.users.some(u => low(u.user) === low(user))) return 'used'; const why = this.unlike(look); if (why) return why; const u = { id: this.book.next++, name, user, salt, hash, bag, look, made: Date.now(), seen: Date.now(), been: false }; this.book.users.push(u); await this.write(); await this.save(u, startAt(start, u.id)); return u;
  }
  write() { return this.put('users.json', this.book); }
  touch(u) { u.seen = Date.now(); return this.write(); }
  async remove(id) { const i = this.book.users.findIndex(u => u.id === id); if (i < 0) return null; const [u] = this.book.users.splice(i, 1); await this.write(); await this.queue; await rm(this.file(`saves/${u.id}.json`), { force: true }); return u; }
  async save(u, d) { if (!this.book.users.includes(u)) return; const t = JSON.stringify(d); if (t.length <= SAVE_MAX) await this.put(`saves/${u.id}.json`, t); }
  async saved(u) { try { return JSON.parse(await readFile(this.file(`saves/${u.id}.json`), 'utf8')); } catch { return {}; } }
  list() { return this.book.users.map(({ id, name, user, made, seen }) => ({ id, name, user, made, seen })); }
}
