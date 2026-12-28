"""Everything that is done to a recording and measured on it, without any speech model: trimming, pauses, loudness, peaks, pitch, Opus."""
import io, re, unicodedata
import numpy as np
from scipy.signal import lfilter, resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d
SR = 24000  # recordings are kept at this rate; Opus at 20 kbit/s carries no more than its 12 kHz anyway


def resample(x, a, b):
    if a == b: return x.astype(np.float32)
    g = np.gcd(int(a), int(b)); return resample_poly(x, b // g, a // g).astype(np.float32)


def db(v): return 20 * np.log10(np.maximum(v, 1e-9))


def frames(x, sr=SR, ms=10):
    """loudness of every 10 ms, in dB below full scale"""
    n = int(sr * ms / 1000); m = max(1, len(x) // n); y = np.zeros(m * n, np.float32); y[:min(len(x), m * n)] = x[:m * n]; return db(np.sqrt((y.reshape(m, n) ** 2).mean(1)))


def floor_of(f): return max(-55.0, np.percentile(f, 95) - 36)  # below this it counts as silence


def tidy(x, sr=SR, pause=.42):
    """no silence in front or behind, no long pause inside, soft edges; gives the recording and how much was cut in front and behind (seconds)"""
    f = frames(x, sr); q = floor_of(f); on = np.flatnonzero(f > q)
    if not len(on): return x[:0], 0, 0
    n = int(sr * .01); a = max(0, on[0] * n - int(.02 * sr)); b = min(len(x), (on[-1] + 1) * n + int(.07 * sr)); y = x[a:b].copy(); f = frames(y, sr); quiet = f <= q; out = []; i = 0; pos = 0; keep = int(pause * 100)
    while i < len(f):
        j = i
        while j < len(f) and quiet[j]: j += 1
        if j - i > keep + 12:  # a long pause: take the middle out, with a short crossfade
            c = (i + keep // 2) * n; d = (j - keep // 2) * n; w = int(.008 * sr); out.append(y[pos:c - w]); r = np.linspace(0, 1, w, dtype=np.float32); out.append(y[c - w:c] * (1 - r) + y[d - w:d] * r); pos = d
        i = max(j, i + 1)
    out.append(y[pos:]); y = np.concatenate(out); e, g = int(.004 * sr), min(int(.03 * sr), len(y) // 3); y[:e] *= np.linspace(0, 1, e); y[-g:] *= np.linspace(1, 0, g) ** 1.5; return y, a / sr, (len(x) - b) / sr


def lufs(x, sr=SR):
    """loudness after ITU-R BS.1770: K-weighting and both gates; a clip shorter than 0.4 s is one block"""
    x = resample(x, sr, 48000); y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x); y = lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y); n, h = 19200, 4800
    if len(y) < n: return float(-.691 + 10 * np.log10(np.mean(y ** 2) + 1e-12))
    c = np.concatenate([[0], np.cumsum(y ** 2)]); i = np.arange(0, len(y) - n + 1, h); p = (c[i + n] - c[i]) / n; L = -.691 + 10 * np.log10(p + 1e-12); p = p[L > -70]
    if not len(p): return -70.0
    return float(-.691 + 10 * np.log10(p[-.691 + 10 * np.log10(p) > -.691 + 10 * np.log10(p.mean()) - 10].mean()))


def level(x, to=-19.0, top=.84, sr=SR):
    """the same loudness for every clip; peaks above `top` are pushed down gently (5 ms ahead) instead of being cut off"""
    for _ in range(3):
        x = x * 10 ** ((to - lufs(x, sr)) / 20); m = np.abs(x)
        if m.max() <= top: continue
        w = int(sr * .005) | 1; g = minimum_filter1d(np.minimum(1, top / np.maximum(m, 1e-9)), w * 2 + 1); x = x * uniform_filter1d(g, w)
    return np.clip(x, -.9, .9).astype(np.float32)


def pitch(x, sr=SR):
    """median pitch of the voiced parts in Hz, or 0; and the share of voiced frames"""
    x = resample(x, sr, 16000); n, h = 800, 320
    if len(x) < n: return 0.0, 0.0
    F = np.stack([x[i:i + n] for i in range(0, len(x) - n + 1, h)]); e = np.sqrt((F ** 2).mean(1)); F = (F - F.mean(1, keepdims=True)) * np.hanning(n); S = np.fft.rfft(F, 2048); A = np.fft.irfft(np.abs(S) ** 2)[:, :n]; W = np.fft.irfft(np.abs(np.fft.rfft(np.hanning(n), 2048)) ** 2)[:n]; A = A / np.maximum(A[:, :1], 1e-9) / np.maximum(W / W[0], .05); lo, hi = 16000 // 500, 16000 // 60; k = A[:, lo:hi].argmax(1); v = A[np.arange(len(A)), k + lo]
    f = np.array([16000 / (lo + next((j for j in range(1, len(a) - 1) if a[j] > .88 * m and a[j] >= a[j - 1] and a[j] >= a[j + 1]), i)) for a, m, i in zip(A[:, lo:hi], v, k)])  # the first strong peak, not an octave below it
    ok = (v > .55) & (e > e.max() * .08); return (float(np.median(f[ok])), float(ok.mean())) if ok.sum() >= 3 else (0.0, 0.0)


def cut_off(x, sr=SR):
    """does it break off in the middle of a sound? loudness of the last 30 ms against the loud parts, in dB (near 0 is bad; a finished sentence has faded by more than 20)"""
    f = frames(x, sr); return float(f[-3:].mean() - np.percentile(f, 90)) if len(f) > 6 else 0.0


ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(); TENS = 'zero ten twenty thirty forty fifty sixty seventy eighty ninety'.split()


def number(m):
    n = int(m.group()); return ONES[n] if n < 20 else TENS[n // 10] + (' ' + ONES[n % 10] if n % 10 else '') if n < 100 else number(re.match(r'\d+', str(n // 100))) + ' ' + number(re.match(r'\d+', str(n % 100))) if 1000 < n < 9999 and n % 100 else m.group()


SAME = [(r'\bf\W*\*+\W*k?', 'fuck '), (r'\bok\b', 'okay'), (r"\bya\b", 'you'), (r'\bgrey\b', 'gray'), (r'\bmr\b', 'mister'), (r'\bdr\b', 'doctor')]


def letters(t):
    """only what can be heard: small letters without spaces and punctuation, numbers as words"""
    t = unicodedata.normalize('NFC', t).lower().replace('’', "'")
    t = re.sub(r'\$(\d+)', r'\1 dollars', t)
    for a, b in SAME: t = re.sub(a, b, t)
    t = re.sub(r'\d+', number, t); return ''.join(c for c in t if unicodedata.category(c)[0] in 'LMN')


def distance(a, b):
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q = [i]
        for j, y in enumerate(b, 1): q.append(min(p[j] + 1, q[-1] + 1, p[j - 1] + (x != y)))
        p = q
    return p[-1]


def wrong(text, heard):
    """share of letters that were heard differently, 0 is perfect; Korean syllables count by their parts"""
    a, b = (unicodedata.normalize('NFD', letters(t)) if re.search('[가-힣]', text) else letters(t) for t in (text, heard)); return distance(a, b) / max(1, len(a))


# Kannada: the recogniser cannot spell it, it writes down what it hears in Hindi letters, roughly. So only the skeleton of sounds is compared; the two scripts have the same layout
SOUNDS = {c: q for l, q in (('कखग़क़', 'k'), ('गघ', 'g'), ('चछ', 'c'), ('जझज़', 'j'), ('टठतथ', 't'), ('डढदध', 'd'), ('नणञङं', 'n'), ('म', 'm'), ('पफ', 'p'), ('बभव', 'b'), ('य', 'y'), ('रऱऋृ', 'r'), ('लळऴ', 'l'), ('सशष', 's'), ('ह', 'h'), ('इईएऐऍऎिीेैॅॆ', 'i'), ('उऊओऔऑऒुूोौॉॊ', 'u')) for c in l if c != '़'}
CLOSE = {frozenset(p): c for l, c in (('kg td pb cj ld lr rd nm iy ub pm bm cs', .5), ('js hp hb', .6), ('iu ln kh', .7)) for p in l.split()}


def skeleton(t):
    o = ''
    for c in unicodedata.normalize('NFD', t): q = SOUNDS.get(chr(ord(c) - 0x380) if 0xC80 <= ord(c) <= 0xCFF else c, ''); o += '' if o.endswith(q) else q
    return o


def alike(text, heard):
    """how different the text is from the beginning of what was heard (0 is perfect), and how much was heard after it, both as a share of the text"""
    a, b = skeleton(text), skeleton(heard); w = lambda c: .5 if c in 'iuhy' else 1; d = [0]
    for c in b: d.append(d[-1] + w(c))
    for x in a:
        e = [d[0] + w(x)]
        for j, y in enumerate(b): e.append(min(d[j] + (0 if x == y else CLOSE.get(frozenset(x + y), 1)), d[j + 1] + w(x), e[-1] + w(y)))
        d = e
    n = sum(map(w, a)) or 1; j = int(np.argmin(d)); return round(d[j] / n, 2), round(sum(map(w, b[j:])) / n, 2)


def ended(x, sr, text):
    """some speakers do not find the end of a short line and babble on: up to the first pause after the time the line needs at least"""
    n = len(unicodedata.normalize('NFD', letters(text)))
    if len(x) < (.5 + n / 9) * sr: return x
    f = frames(x, sr); q = f < max(floor_of(f), np.percentile(f, 90) - 24); on = np.flatnonzero(~q); run = 0
    for k in range((on[0] if len(on) else 0) + int((.2 + n / 16 + .2 * len(re.findall(r'[,.!?…]+\s', text))) * 100), len(q)):
        run = run + 1 if q[k] else 0
        if run >= 12: return x[:(k + 1) * int(sr * .01)]
    return x


def opus(x, kbps, sr=SR):
    """one small Ogg Opus file in memory"""
    import av
    o = io.BytesIO(); c = av.open(o, 'w', format='ogg'); s = c.add_stream('libopus', rate=48000, layout='mono'); s.bit_rate = int(kbps * 1000); s.options = {'application': 'audio', 'vbr': 'on', 'frame_duration': '20', 'compression_level': '10'}
    y = resample(x, sr, 48000); f = av.AudioFrame.from_ndarray((np.clip(y, -1, 1) * 32767).astype(np.int16)[None], format='s16', layout='mono'); f.sample_rate = 48000; f.pts = 0
    for fr in s.encode(f): c.mux(fr)
    for fr in s.encode(None): c.mux(fr)
    c.close(); return o.getvalue()


def unopus(b):
    """back from Opus, at 48 kHz: what the browser will play"""
    import av
    with av.open(io.BytesIO(b)) as c: l = [f.to_ndarray() for f in c.decode(audio=0)]
    y = np.concatenate([a.reshape(-1) if a.shape[0] == 1 else a[0] for a in l]); return (y / 32768 if y.dtype == np.int16 else y).astype(np.float32)
