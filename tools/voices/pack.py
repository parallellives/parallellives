"""Makes the pack the game loads: python pack.py lines.json WORK assets/voices/<pack> [--doubtful]

One file of small Opus recordings per voice, and index.json with their names, sizes and lengths. Every recording gets the same loudness. A line that did not pass its check
is left out (the game then takes another line of the same kind) unless there is no other for it, or with --doubtful."""
import argparse, json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from sound import SR, tidy, level, opus, unopus, lufs, letters
A = argparse.ArgumentParser(); A.add_argument('lines'); A.add_argument('work'); A.add_argument('out'); A.add_argument('--doubtful', action='store_true'); A.add_argument('--kbps', type=float); A.add_argument('--only')
O = A.parse_args(); L = json.load(open(O.lines, encoding='utf-8')); k = O.kbps or L['kbps']; log = {}; os.makedirs(O.out, exist_ok=True)
for l in open(O.work + '/log.jsonl', encoding='utf-8'): q = json.loads(l); log[q['v'] + q['key']] = q


def fine(l, q):
    """passed its check, or failed it only by being a shout. Shouts go up and down and get hoarse as they like, and no recogniser understands a short cry (Ow! Hey!): there length, loudness and some sound of a voice are enough"""
    n = len(letters(l['say'])); shout = l['set'].startswith('react'); ok = {'no voice'} | ({'pitch'} if shout else set()) | ({'words'} if shout and n < 12 else set())
    return not q['why'] or set(q['why']) <= ok and .15 < q['secs'] < .9 + n / 5 and q['lufs'] > -42 and ('words' not in q['why'] or q['voiced'] > .12)


def one(f):
    x, r = sf.read(f, dtype='float32'); x = tidy(x)[0]; z = level(x); b = opus(z, k); y = unopus(b)
    for _ in range(3):  # so little room makes Opus overshoot now and then: once more, a little quieter
        if np.abs(y).max() <= .97: break
        z = z * (.93 / np.abs(y).max()); b = opus(z, k); y = unopus(b)
    return b, round(len(x) / r * 100), float(np.abs(y).max()), abs(lufs(y, 48000) + 19)


pool = ThreadPoolExecutor(6); X = {'v': 1, 'pack': L['pack'], 'voices': {}}; size = clips = secs = 0; left = []; worst = [0, 0]
for v, V in L['voices'].items():
    if O.only and v not in O.only.split(','): continue
    keys, lens, ms, data = [], [], [], []; mine = [l for l in L['lines'] if l['v'] == v]; good = {l['set'] for l in mine if (q := log.get(v + l['key'])) and fine(l, q)}; go = []
    for l in mine:
        q = log.get(v + l['key']); f = f"{O.work}/clips/{v}/{l['key']}.flac"
        if not q or q['say'] != l['say'] or not os.path.exists(f): left.append((v, l['say'], 'not recorded')); continue
        # wrong words are taken only where somebody would otherwise have nothing to say, never in Kannada and Tamil
        if q['secs'] < .12 or not fine(l, q) and not O.doubtful and {'words', 'talks on'} & set(q['why']) and (l['lang'] in ('kn', 'ta') or l['set'].startswith('react') and l['set'] in good): left.append((v, l['say'], ', '.join(q['why']))); continue
        go.append((l['key'], f))
    for (key, _), (b, n, peak, off) in zip(go, pool.map(one, [f for _, f in go])): worst = [max(worst[0], peak), max(worst[1], off)]; keys.append(key); lens.append(len(b)); ms.append(n); data.append(b)
    if not keys: continue
    b = b''.join(data); open(f'{O.out}/{v}.bin', 'wb').write(b); size += len(b); clips += len(keys); secs += sum(ms) / 100; X['voices'][v] = {a: V[a] for a in ('g', 'old', 'you', 'says', 'temper', 'moods', 'jobs', 'roles') if V.get(a) not in (None, [], 0)} | {'file': v + '.bin', 'keys': ''.join(keys), 'len': lens, 'ms': ms}; print(f'{v}: {len(keys)} lines, {sum(ms) / 6000:.1f} min, {len(b) / 1e6:.2f} MB', flush=True)
json.dump(X, open(O.out + '/index.json', 'w'), separators=(',', ':')); size += os.path.getsize(O.out + '/index.json')
print(f'{clips} lines, {len(X["voices"])} voices, {secs / 60:.0f} minutes, {size / 1e6:.1f} MB; loudest peak {worst[0]:.2f}, furthest from the wanted loudness {worst[1]:.1f} dB; {len(left)} left out')
json.dump(left, open(O.work + '/left.json', 'w'), ensure_ascii=False, indent=1)
