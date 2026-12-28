"""Speaks a list of lines and checks every recording. Can be stopped at any time (Ctrl+C) and started again: it goes on where it stopped.

  python make.py lines.json WORK --model VoxCPM2 --asr moonshine-base --asr-other whisper-small [--refs DIR] [--only w1,m2] [--groups 012] [--minutes 30] [--again] [--dry]
  python make.py lines.json WORK --engine zonos --model ZONOS3-Mini --codec ZAC-1 --asr-other whisper-small ...      the lines in Kannada and Tamil, afterwards

lines.json comes from lines.mjs; every line says in which language it is. VoxCPM2 invents the voices from their descriptions and speaks English, Korean and Hindi; ZONOS3-Mini borrows
those voices for Kannada and Tamil. In --refs (WORK/ref if not given) appears <voice>_<number>.flac, what a voice sounds like: share the folder between places, and the same voice is the
same everywhere. In WORK appear clips/<voice>/<key>.flac and log.jsonl (measurements). Several pairs of lines.json and WORK are done one after the other. --again: once more everything that did not pass; --dry: tones instead of a speech model, to
try out the rest. Afterwards: pack.py"""
import argparse, json, os, signal, shutil, sys, time, unicodedata, zlib
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from sound import SR, resample, tidy, lufs, pitch, cut_off, wrong, letters, distance, frames, floor_of, alike, ended
A = argparse.ArgumentParser(); A.add_argument('jobs', nargs='+', help='lines.json WORK, and more such pairs: one place after the other'); A.add_argument('--rate', type=int, default=0, help='zonos: 1 = tell it how fast to speak (short lines end better, but more ends are cut off)'); A.add_argument('--groups', default='0123', help='which lines, see FIRST'); A.add_argument('--watch', help='a file whose last line says how many MB of memory the machine has left; stops below --least'); A.add_argument('--least', type=int, default=0); A.add_argument('--model'); A.add_argument('--engine', default='vox', choices=['vox', 'zonos']); A.add_argument('--codec'); A.add_argument('--asr', help='recogniser for English'); A.add_argument('--asr-other', help='recogniser for all other languages'); A.add_argument('--refs'); A.add_argument('--only'); A.add_argument('--minutes', type=float, default=1e9); A.add_argument('--again', action='store_true'); A.add_argument('--dry', action='store_true'); A.add_argument('--memory', type=float, default=9.5, help='most graphics memory, GB'); A.add_argument('--batch', type=int, default=32, help='how many lines are spoken at the same time; fewer when the card is too small'); A.add_argument('--tries', type=int, default=3); A.add_argument('--proposals', type=int, default=6, help='how many proposals for a new voice'); A.add_argument('--floor', type=float, default=0, help='stop when less than this many GB are free on --disk'); A.add_argument('--disk', default='.')
O = A.parse_args(); L = W = R = None; T0 = time.time(); stop = []; MODELS = {}; low = [10 ** 9]
for s in (signal.SIGINT, signal.SIGTERM): signal.signal(s, lambda *a: stop.append(1))
# read aloud once to find each voice; the recording is then the model for all of its lines
REF = {'en': 'So I was walking home last night, and the whole street was quiet for once. I stopped by the water for a minute, just to listen. Then somebody’s dog ran past me with a sandwich, and I laughed all the way to my door.',
       'ko': '어젯밤에 집에 걸어가고 있었는데 웬일로 거리가 조용하더라고요. 잠깐 강가에 서서 물소리를 들었어요. 그런데 어떤 강아지가 샌드위치를 물고 제 옆을 지나가서 집에 올 때까지 웃었어요.',
       'hi': 'कल रात मैं पैदल घर जा रहा था और सड़क पहली बार इतनी शांत थी। मैं एक मिनट के लिए पानी के पास रुका, बस सुनने के लिए। फिर किसी का कुत्ता सैंडविच लेकर मेरे पास से भागा और मैं घर तक हँसता रहा।',
       'kn': 'ನಿನ್ನೆ ರಾತ್ರಿ ನಾನು ಮನೆಗೆ ನಡೆದುಕೊಂಡು ಹೋಗ್ತಿದ್ದೆ, ರಸ್ತೆ ಎಲ್ಲಾ ಶಾಂತವಾಗಿತ್ತು. ಒಂದು ನಿಮಿಷ ಕೆರೆ ಹತ್ತಿರ ನಿಂತೆ. ಆಮೇಲೆ ಯಾರದೋ ನಾಯಿ ಒಂದು ದೋಸೆ ಎತ್ಕೊಂಡು ಓಡಿ ಹೋಯ್ತು, ಮನೆ ತನಕ ನಕ್ಕೊಂಡೇ ಹೋದೆ.',
       'ta': 'நேத்து ராத்திரி நான் வீட்டுக்கு நடந்து போயிட்டிருந்தேன், தெரு ரொம்ப அமைதியா இருந்தது. ஒரு நிமிஷம் தண்ணி பக்கத்துல நின்னேன். அப்புறம் யாரோட நாயோ ஒரு தோசையை தூக்கிட்டு ஓடிச்சு, வீடு வரைக்கும் சிரிச்சுட்டே போனேன்.'}
TONGUES = {'vox': ('en', 'ko', 'hi'), 'zonos': ('kn', 'ta')}[O.engine]


def place(lines, work):
    global L, W, R
    L = json.load(open(lines, encoding='utf-8')); W = work; R = O.refs or W + '/ref'; os.makedirs(R, exist_ok=True); os.makedirs(W, exist_ok=True)


def left(): return int(open(O.watch).read().split()[-1])


def room():
    """how much memory the machine has left (MB). When it gets little, first gives back what the card only keeps in reserve; ends the program when that is not enough"""
    if not O.watch: return 10 ** 9
    try:
        n = left(); t = sys.modules.get('torch')
        if n < O.least + 1000 and t and MODELS and t.cuda.memory_reserved() - t.cuda.memory_allocated() > 2 ** 28: t.cuda.empty_cache(); n < O.least and time.sleep(1.6); n = left()
    except (OSError, ValueError, IndexError): return low[0]
    low[0] = min(low[0], n)
    if n < O.least: print(f'only {n} MB of memory left: stopped, everything finished is saved', flush=True); os._exit(75)
    return n


def full():
    """is the disk getting full? A dip that is over within half a minute does not count, unless it is a deep one"""
    for i in range(3):
        n = shutil.disk_usage(O.disk).free / 2 ** 30 - O.floor
        if not O.floor or n >= 0: return False
        if n < -.4: return True
        if i < 2: time.sleep(14)
    return True


def ref_of(v): return f"{R}/{v}_{zlib.crc32(L['voices'][v]['look'].encode()) % 10 ** 6:06d}.flac"  # another description is another voice


def first(v): n = [l['lang'] for l in L['lines'] if l['v'] == v and l['lang'] in ('en', 'ko', 'hi')]; return max(sorted(set(n)), key=n.count) if n else 'en'  # the language in which a voice is found: the one it speaks most


class Tones:  # --dry. An engine speaks many lines at once: jobs are (recording of the voice or None, how or what the voice is like, text, seed)
    sr = 48000; mixed = True
    def speak(self, jobs): return [self._say(t, (pitch(sf.read(ref)[0].astype(np.float32))[0] or 150) if ref else 120 + seed % 120) for ref, how, t, seed in jobs]
    def _say(self, text, f): n = int(self.sr * (.3 + len(text) / 15)); t = np.arange(n) / self.sr; e = np.minimum(1, np.minimum(t / .05, t[::-1] / .2)) * (.55 + .45 * np.sin(t * 25)); return np.concatenate([np.zeros(9600), .15 * e * sum(np.sin(6.2832 * f * k * t) / k for k in range(1, 9)), np.zeros(9600)]).astype(np.float32)


class Vox:  # openbmb/VoxCPM2: a voice from a description, then the same voice again in any mood
    mixed = True  # lines of different voices can go together
    def __init__(self, path): import vox; self.v = vox; self.m = vox.load(path, each=lambda: (time.sleep(.9 if O.watch else 0), room())); self.sr = self.m.sample_rate; self.feat = {}
    def speak(self, jobs):
        for ref, *_ in jobs:
            if ref and ref not in self.feat:
                import torch; f = f'{W}/feat/{os.path.basename(ref)}.npy'
                if not os.path.exists(f): x, r = sf.read(ref, dtype='float32'); os.makedirs(W + '/feat', exist_ok=True); np.save(f, self.v.features(self.m, resample(x, r, 16000)).float().cpu().numpy())  # some ten seconds, so it is kept
                self.feat[ref] = torch.from_numpy(np.load(f)).to('cuda')
        most = lambda t: int((1.6 + len(unicodedata.normalize('NFD', letters(t))) / 5) / .16) + 3  # whoever takes longer than this has lost the thread
        return self.v.speak(self.m, [(f'({how}){t}', self.feat[ref] if ref else None, seed, most(t)) for ref, how, t, seed in jobs])


class Zonos:  # Zyphra/ZONOS3-Mini with the codec ZAC-1: Kannada and Tamil, in a voice found by Vox. It takes no description of a mood
    mixed = True
    def __init__(self, path):
        import torch; from transformers import AutoProcessor, Zonos3MiniForConditionalGeneration, ZacModel; k = dict(use_safetensors=True, use_kernels=False, dtype='auto')
        self.t = torch; self.p = AutoProcessor.from_pretrained(path); self.p.audio_tokenizer = ZacModel.from_pretrained(O.codec, **k).to('cuda').eval(); self.m = Zonos3MiniForConditionalGeneration.from_pretrained(path, **k).to('cuda').eval(); self.sr = self.p.codec_feature_extractor.sampling_rate; self.who = {}
    def voice(self, ref): x, r = sf.read(ref, dtype='float32'); n = self.p.feature_extractor.sampling_rate; f = self.p.feature_extractor([resample(x, r, n)], sampling_rate=n, return_tensors='pt').to('cuda'); return self.m.get_speaker_embeddings(f['input_features'], f['input_features_mask']).speaker_embeddings.float().cpu()
    def rate(self, t):
        if not O.rate: return 'unknown'
        from bisect import bisect_right; return bisect_right(self.p.condition_edges['speaking_rate'], len(t.encode()) / (.35 + len(unicodedata.normalize('NFD', letters(t))) / 11))
    def speak(self, jobs):
        with self.t.inference_mode():
            for ref, *_ in jobs:
                if ref not in self.who: q = L['voices'][os.path.basename(ref).split('_')[0]].get('lean'); self.who[ref] = self.voice(ref) if not q else q[1] * self.voice(ref) + (1 - q[1]) * self.voice(ref_of(q[0]))  # it speaks clearly only with some voices; the others lean on one of those
            i = self.p(text=[prompt(self.p.tokenizer, t, self.rate(t)) for _, _, t, _ in jobs], speaker_embeddings=self.t.cat([self.who[j[0]] for j in jobs]), text_normalization=False, padding=True, return_tensors='pt').to('cuda'); self.t.manual_seed(seed_of(*[j[3] for j in jobs])); most = max(longest(t) for _, _, t, _ in jobs); o = self.m.generate(**i, max_new_tokens=int((most + 1) * self.p.audio_tokenizer.config.frame_rate) + 13, return_dict_in_generate=True)  # now and then it does not find the end and talks on for two minutes
            return [w.squeeze().float().cpu().numpy() for w in self.p.decode(o.audio_sequences, o.sequences)]


def prompt(k, text, rate='unknown'): return f'<|audio|><|loudness_unknown|><|fmax_unknown|><|speaking_rate_{rate}|>{k.bos_token}{text}{k.eos_token}'  # what the model's chat template gives for a voice and a text


class Ears:  # a small speech recogniser that has to understand every line: moonshine for English, whisper for the others
    def __init__(self, path, others=()):
        import torch; from transformers import AutoProcessor, AutoModelForSpeechSeq2Seq
        self.t = torch; self.p = AutoProcessor.from_pretrained(path); self.m = AutoModelForSpeechSeq2Seq.from_pretrained(path, use_safetensors=True); self.moon = 'moonshine' in self.m.config.model_type; self.m = self.m.to('cuda', torch.float32 if self.moon else torch.float16).eval(); self.others = others; self.k = self.p.tokenizer
        # whisper writes 11 for a spoken eleven, in Korean one of two words; without digits it has to write what it hears
        if not self.moon: self.mute = sorted({i for w, i in self.k.get_vocab().items() if any(c.isdigit() for c in w) and i < 50257} | {i for i in self.m.generation_config.suppress_tokens or [] if i >= 0})
    def _in(self, l): return self.p([resample(np.concatenate([np.zeros(int(SR * .15)), x, np.zeros(int(SR * .25))]), SR, 16000) for x in l], return_tensors='pt', sampling_rate=16000, **({'padding': True} if self.moon else {})).to(self.m.device, self.m.dtype)
    def __call__(self, l, lang='en'):
        """what is said in each of these recordings"""
        few = 32 if self.moon else 8  # whisper always hears half a minute, however short a recording is
        if len(l) > few: return [t for k in range(0, len(l), few) for t in self(l[k:k + few], lang)]
        try: return self._hear(l, lang)
        except self.t.OutOfMemoryError: pass
        self.t.cuda.empty_cache(); return self._hear(l, lang)
    def _hear(self, l, lang):
        i = self._in(l); most = max(map(len, l)) / SR
        with self.t.inference_mode(): o = self.m.generate(**i, max_new_tokens=int(most * 7) + 11) if self.moon else self.m.generate(**i, max_new_tokens=min(300, int(most * 14) + 20), language=lang, task='transcribe', suppress_tokens=self.mute)
        return [q.strip() for q in self.k.batch_decode(o, skip_special_tokens=True)]
    def odd(self, t):
        """share of a line's letters in names and rare words: a recogniser cannot be expected to spell those"""
        w = t.replace('’', "'").split(); n = [len(letters(q)) for q in w]; o = [m if i and q[:1].isupper() and w[i - 1][-1] not in '.!?…' and q[:2] not in ('I', "I'") or len(self.k(q.strip('.,!?…').lower(), add_special_tokens=False)['input_ids']) > 2 else 0 for i, (q, m) in enumerate(zip(w, n))]; return sum(o) / max(1, sum(n))
    def likely(self, x, text, lang):
        """for languages it writes badly (Kannada, Tamil): how likely it finds the text for this recording. Two numbers in nats per token: how much more likely than the best of a few other lines of the
        same language, and how much the recording helps against silence, in the worse half of the line (a half that was not spoken gives about 0)"""
        F = self.t.nn.functional; rest = [q for q in self.others[lang] if q != text]; rest = sorted(rest, key=lambda q: (abs(len(q) - len(text)) // 6, zlib.crc32((q + text).encode())))[:7]; h = self.k.convert_tokens_to_ids(['<|startoftranscript|>', f'<|{lang}|>', '<|transcribe|>', '<|notimestamps|>']); T = [self.k(q, add_special_tokens=False)['input_ids'] for q in [text, *rest]]
        def score(y, T):
            m = max(map(len, T)); d = self.t.tensor([h + q + [self.k.eos_token_id] * (m - len(q)) for q in T], device=self.m.device); e = self.m.get_encoder()(self._in([y])['input_features']); e = e.last_hidden_state.expand(len(T), -1, -1)
            p = F.log_softmax(self.m(encoder_outputs=(e,), decoder_input_ids=d).logits.float(), -1)[:, len(h) - 1:-1].gather(2, d[:, len(h):, None])[..., 0]; return [p[i, :len(q)].cpu().numpy() for i, q in enumerate(T)]
        with self.t.inference_mode(): a = score(x, T); b = score(np.zeros(len(x), np.float32), T[:1])[0]
        g = a[0] - b; c = max(1, len(g) // 2); return round(float(a[0].mean() - max((q.mean() for q in a[1:]), default=-9)), 2), round(float(min(g[:c].mean(), g[c:].mean() if len(g) > c else 9)), 2)


def forget(d):
    """the models are on the graphics card now: their files need not stay in memory as well"""
    for r, _, fs in os.walk(d or '/nowhere', followlinks=True):
        for f in fs:
            try: k = os.open(os.path.join(r, f), os.O_RDONLY); os.posix_fadvise(k, 0, 0, os.POSIX_FADV_DONTNEED); os.close(k)
            except OSError: pass


def seed_of(*a): return zlib.crc32('|'.join(map(str, a)).encode()) % 1000000


def measure(raw, sr):
    """everything that needs no model. Runs on several processor cores at once"""
    if not len(raw): return np.zeros(0, np.float32), {'secs': 0}
    x = resample(raw, sr, SR); y, _, _ = tidy(x); secs = len(y) / SR
    if secs < .12: return y, {'secs': secs}
    f, voiced = pitch(y); return y, {'secs': round(secs, 3), 'f0': round(f), 'voiced': round(voiced, 2), 'cut': round(cut_off(x)), 'clip': round(float((np.abs(raw) > .995).mean()), 5), 'lufs': round(lufs(y), 1)}


def longest(t): n = len(unicodedata.normalize('NFD', letters(t))); return .9 + n / (7 if any('\u0b80' <= c <= '\u0cff' for c in t) else 4 if n < 9 else 6.5)  # Tamil and Kannada write short words with many signs


def judge(y, m, line, f0, heard, E):
    """what is wrong with a recording: a list of reasons, and a score (0 is perfect) to choose between bad ones"""
    if m['secs'] < .12: return {**m, 'why': ['empty'], 'score': 99}
    t = line['say']; g = line['lang']; n = len(unicodedata.normalize('NFD', letters(t))); why = []; score = 0; more = {}; heard = t if heard is None else heard; w = wrong(t, heard); rate = n / m['secs']; short = n < 9
    if E and g == 'kn':  # it hears Kannada quite well but writes it in Hindi letters
        w, over = alike(t, heard); near = min((alike(q, heard)[0] for q in E.others[g] if q != t and abs(len(q) - len(t)) < 6), default=1); more = {'next': near, 'over': over}; bad = w > .36 or w > .2 and near < w + .06; score += 4 * w
        if over > .7 and m['secs'] > .6 + n / 8: why.append('talks on'); score += min(1, over / 4)
    elif E and g == 'ta': more['ahead'], more['helps'] = E.likely(y, t, g); bad = more['ahead'] < .1 or more['helps'] < .4; score += max(0, 2 - more['ahead']) + max(0, 2 - more['helps'])
    else:
        most = .6 if short else .34 if n < 16 else .15 + .5 * (E.odd(t) if E else 0) if g == 'en' else .3
        if w > most and E and E.moon: h = E([y])[0]; heard, w = (h, wrong(t, h)) if wrong(t, h) < w else (heard, w)  # among longer ones a short recording is filled up with silence, which this recogniser likes less: ask again about it alone
        bad = w > most; score += 4 * w if bad else w
    cry = line.get('set', '').startswith('react') and n < 12  # Ow! Hey! No recogniser understands those
    if bad and not cry: why.append('words')
    if cry: score -= 4 * w if bad else w
    if rate > 27 or m['secs'] > longest(t): why.append('speed'); score += 1
    if m['lufs'] < -42: why.append('too quiet'); score += 1
    if m['cut'] > -14: why.append('cut off'); score += 1.5
    if m['clip'] > .0005: why.append('clipped'); score += 1
    if m['voiced'] < .12 and (bad or cry): why.append('no voice'); score += 1  # hoarse is fine as long as it is understood
    if m['f0'] and f0:
        k = m['f0'] / f0; lo, hi = (.7, 2.6) if line['loud'] > 1 or line.get('set', '').startswith('react') else (.72, 1.45)
        if not lo < k < hi: why.append('pitch'); score += abs(np.log2(k))
    return {**m, 'heard': heard, 'wrong': round(w, 3), **more, 'why': why, 'score': round(score, 3)}


CLOCK = [0, 0, 0]


class Pace:
    """how many lines at once, and how fast that is"""
    def __init__(self): self.n = O.batch; self.now = [0, 0, 0]
    def tell(self, speech, secs):
        self.now = [self.now[0] + speech, self.now[1] + secs, self.now[2] + 1]
        if self.now[2] == 8: print(f'{self.n} lines at once: {self.now[0] / max(1e-9, self.now[1]):.1f} seconds of speech per second; {room()} MB of memory left, lowest {low[0]}', flush=True); self.now = [0, 0, 0]


PACE = Pace()


def many(E, ears, pool, jobs):
    """jobs: (recording of the voice, how, line, seed, its pitch): speaks them together, measures them and listens to them; gives (recording, measurements) for each"""
    room(); t = time.time()
    try: w = E.speak([(ref, how, l['say'], seed) for ref, how, l, seed, _ in jobs])
    except RuntimeError as e:
        if 'out of memory' not in str(e) or len(jobs) == 1: raise
        import torch; torch.cuda.empty_cache(); PACE.n = max(1, min(PACE.n, len(jobs)) * 3 // 4); print(f'{len(jobs)} lines were too many for the card, now {PACE.n}', flush=True); k = len(jobs) // 2
    else: k = 0
    if k: return many(E, ears, pool, jobs[:k]) + many(E, ears, pool, jobs[k:])
    CLOCK[0] += (u := time.time()) - t; w = [ended(x, E.sr, j[2]['say']) if j[2]['lang'] in ('kn', 'ta') else x for x, j in zip(w, jobs)]; done = list(pool.map(lambda w: measure(w, E.sr), w)); CLOCK[1] += (t := time.time()) - u; heard = [None] * len(jobs)
    for g in {j[2]['lang'] for j in jobs}:
        i = [q for q, j in enumerate(jobs) if j[2]['lang'] == g and done[q][1]['secs'] >= .12]
        if ears and ears.get(g) and i:
            for q, h in zip(i, ears[g]([done[q][0] for q in i], g)): heard[q] = h
    o = [(y, judge(y, m, j[2], j[4], h, ears and ears.get(j[2]['lang']))) for (y, m), j, h in zip(done, jobs, heard)]; CLOCK[2] += time.time() - t; return o


# what is recorded first, in case there is no time for all: shouts and reactions, greetings, shops and restaurants, then conversations
FIRST = [('react', 'leaving', 'thief', 'owes'), ('mood',), ('role', 'price', 'air', 'flight', 'captain', 'name', 'again')]


def rank(l): s = l['set'].split(':')[0]; return next((i for i, q in enumerate(FIRST) if s in q), len(FIRST))


def color(x): S = np.abs(np.fft.rfft(resample(x, SR, 16000)[:16000 * 10], 16000 * 10)) ** 2; b = np.geomspace(150, 7000, 17) * 10; return np.array([10 * np.log10(S[int(p):int(q)].mean() + 1e-9) for p, q in zip(b, b[1:])])


def main():
    log = {}; path = W + '/log.jsonl'
    if os.path.exists(path):
        for l in open(path, encoding='utf-8'):
            try: q = json.loads(l); log[q['v'] + q['key']] = q
            except ValueError: pass
    only = O.only.split(',') if O.only else list(L['voices']); mine = [l for l in L['lines'] if l['v'] in only and l['lang'] in TONGUES and str(rank(l)) in O.groups]; todo = [l for l in mine if not ((q := log.get(l['v'] + l['key'])) and q['say'] == l['say'] and os.path.exists(f"{W}/clips/{l['v']}/{l['key']}.flac") and (not O.again or not q['why']))]
    use = {l['v'] for l in todo}; need = [v for v in only if v in use and not os.path.exists(ref_of(v))]; print(f"{len(todo)} of {len(mine)} lines in {', '.join(TONGUES)} to do, {len(need)} voices to find", flush=True)
    if need and O.engine != 'vox': sys.exit(f"first make these voices with --engine vox: {', '.join(need)}")
    if not todo and not need: return
    if O.dry: E, ears = MODELS.setdefault('E', Tones()), None
    else:
        import torch; G = {l['lang'] for l in todo} | {first(v) for v in need}
        if 'E' not in MODELS: torch.cuda.set_per_process_memory_fraction(min(1, O.memory * 2 ** 30 / torch.cuda.get_device_properties(0).total_memory)); torch.set_num_threads(4); T1 = time.time(); MODELS['E'] = {'vox': Vox, 'zonos': Zonos}[O.engine](O.model); forget(O.model); forget(O.codec); print(f'model ready after {time.time() - T1:.0f} s, {torch.cuda.memory_allocated() / 2 ** 30:.1f} GB on the card, {room()} MB of memory left', flush=True)
        if 'en' in G and O.asr and 'en' not in MODELS: MODELS['en'] = Ears(O.asr); forget(O.asr)
        if G - {'en'} and O.asr_other:
            if 'other' not in MODELS: MODELS['other'] = Ears(O.asr_other); forget(O.asr_other)
            MODELS['other'].others = {g: sorted({l['say'] for l in L['lines'] if l['lang'] == g}) for g in G}
        E = MODELS['E']; ears = {g: MODELS.get('en' if g == 'en' else 'other') for g in G}
    pool = ThreadPoolExecutor(4); end = lambda: stop or time.time() - T0 > O.minutes * 60
    book = open(W + '/voices.jsonl', 'a', encoding='utf-8'); known = {v: sf.read(ref_of(v))[0].astype(np.float32) for v in L['voices'] if os.path.exists(ref_of(v))}; tests = [(v, k, seed_of(v, 'ref', k)) for v in need for k in range(O.proposals)]; tests.sort(key=lambda q: len(REF[first(q[0])])); found = {}
    while tests:  # several proposals for every new voice
        if end() or full(): stop.append(1); return print('stopped', flush=True)
        now, tests = tests[:PACE.n], tests[PACE.n:]
        for (v, k, seed), r in zip(now, many(E, ears, pool, [(None, L['voices'][v]['look'], {'say': REF[first(v)], 'loud': 1, 'lang': first(v)}, seed, 0) for v, k, seed in now])): found.setdefault(v, []).append((seed, *r))
    for v in need:  # the one that reads cleanly, has the wanted pitch and sounds least like the voices there already are
        V = L['voices'][v]; lo, hi = V['f0']; best = None
        for seed, y, m in found[v]:
            f = m.get('f0', 0) or 1; m['pitch off'] = round(max(0, np.log2(lo / f), np.log2(f / hi)) * 12, 1); near = min((float(np.abs(color(y) - color(o) - (color(y) - color(o)).mean()).mean() + 6 * abs(np.log2(f / (pitch(o)[0] or 1)))) for u, o in known.items() if L['voices'][u]['g'] == V['g']), default=9) if len(y) else 0; m['apart'] = round(near, 1); s = m['score'] * 3 + m['pitch off'] - min(near, 6) * .6; book.write(json.dumps({'v': v, 'seed': seed, **m}, ensure_ascii=False) + '\n')
            if best is None or s < best[0]: best = (s, y, m)
        known[v] = best[1]; y = best[1]; sf.write(ref_of(v), y * min(1, .8 / np.abs(y).max()), SR, subtype='PCM_16'); print(f"voice {v}: {best[2]['f0']} Hz, wrong {best[2]['wrong']}, apart {best[2]['apart']}, {best[2]['why'] or 'good'}", flush=True)
    book.close(); high = {v: pitch(y)[0] for v, y in known.items()}; T1 = time.time(); out = open(path, 'a', encoding='utf-8'); done = audio = weak = spoken = 0; todo.sort(key=lambda l: (rank(l), len(l['say']))); block = 512
    for i in range(0, len(todo), block):  # lines of like length go together; whatever fails goes again with other seeds, at the end of its block
        wait = [[l, base := (log.get(l['v'] + l['key'], {}).get('tries', 0) if O.again else 0), base, None] for l in todo[i:i + block]]
        while wait:
            if end() or full(): stop.append(1); return print(f"{'disk is getting full, ' if full() else ''}stopped after {done} lines, {audio / 60:.1f} minutes of speech", flush=True)
            now, wait = wait[:PACE.n], wait[PACE.n:]; c = CLOCK[0]; before = spoken
            for q, (y, m) in zip(now, many(E, ears, pool, [(ref_of(l['v']), l['how'], l, seed_of(l['v'], l['key'], k), high[l['v']]) for l, _, k, _ in now])):
                l, base, k, best = q; m['tries'] = k + 1; spoken += m['secs']; old = log.get(l['v'] + l['key']); again = m['why'] and k + 1 < base + O.tries
                if best is None or m['score'] < best['score']:  # the best so far is saved at once: the program may be ended at any moment
                    best = m
                    if not (old and base and old['say'] == l['say'] and old['score'] <= m['score']): os.makedirs(f"{W}/clips/{l['v']}", exist_ok=True); sf.write(f"{W}/clips/{l['v']}/{l['key']}.flac", y * min(1, .95 / max(1e-6, np.abs(y).max(initial=0))), SR, subtype='PCM_16')
                m = {**old, 'tries': k + 1} if old and base and old['say'] == l['say'] and old['score'] <= best['score'] else {'v': l['v'], 'key': l['key'], 'set': l['set'], 'lang': l['lang'], 'say': l['say'], **best, 'tries': k + 1}; out.write(json.dumps(m, ensure_ascii=False) + '\n')
                if again: q[2:] = [k + 1, best]; wait.append(q)
                else: done += 1; audio += m['secs']; weak += bool(m['why'])
            out.flush(); PACE.tell(spoken - before, CLOCK[0] - c); t = time.time() - T1
        print(f"{done}/{len(todo)}  {audio / 60:.1f} min of speech ({spoken / 60:.1f} with repeats) in {t / 60:.1f} min, {weak} doubtful, about {t / done * (len(todo) - done) / 60:.0f} min to go", flush=True)
    print(f'finished: {done} lines, {audio / 60:.1f} minutes of speech ({spoken / 60:.1f} with repeats) in {(time.time() - T1) / 60:.1f} minutes, {weak} doubtful', flush=True)
    if not O.dry: print(f'{torch.cuda.max_memory_reserved() / 2 ** 30:.1f} GB on the card at most; seconds for speaking, measuring, listening: {', '.join(f'{c:.0f}' for c in CLOCK)}', flush=True)


if __name__ == '__main__':
    for i in range(0, len(O.jobs), 2):
        place(O.jobs[i], O.jobs[i + 1]); print(f'== {L["pack"]}', flush=True); r = main()
        if stop or time.time() - T0 > O.minutes * 60: break
        open(f"{W}/ready-{O.engine}-{O.groups}", 'w').write(time.strftime('%H:%M:%S'))
    if stop: sys.exit(76)
