"""VoxCPM2 with many lines at once. The package's own loop speaks one line at a time and starts some seven thousand tiny jobs on the graphics card for every 0.16 seconds of speech; the card then waits
for the processor almost all the time. Here 16 to 48 lines of any voices go through the same steps together, which costs the processor no more than one. Same layers, same weights, same arithmetic."""
import json, os
import torch
from torch.nn.functional import scaled_dot_product_attention as attend


def load(path, device='cuda', config=None, each=None):
    """builds the model where it will be used and reads the weights straight there, in half precision: nothing large passes through ordinary memory. each: called after every 250 MB taken, so that somebody can watch over the memory and stop in time. With config: a random model of that shape, for trying out"""
    from voxcpm.model.voxcpm2 import VoxCPM2Model, VoxCPMConfig; from voxcpm.modules import minicpm4; from voxcpm.modules.audiovae import AudioVAEV2; from transformers import LlamaTokenizerFast; from safetensors import safe_open
    c = config or VoxCPMConfig.model_validate_json(open(os.path.join(path, 'config.json'), encoding='utf-8').read()); half = torch.float32 if config else torch.bfloat16; cache = minicpm4.MiniCPMModel.setup_cache
    if not config: minicpm4.MiniCPMModel.setup_cache = lambda *a, **k: None  # room for 8192 steps of one line; not used here
    if each:
        hold = []
        for _ in range(sum(os.path.getsize(os.path.join(path, f)) for f in ('model.safetensors', 'audiovae.safetensors')) // 250_000_000 + 1): hold.append(torch.empty(250_000_000, dtype=torch.uint8, device=device)); hold[-1].zero_(); each()
        del hold  # stays with this program, and the model moves in
    try:
        with torch.device(device):
            a = c.audio_vae_config; vae = AudioVAEV2(config=a) if a else AudioVAEV2(); torch.set_default_dtype(half); m = VoxCPM2Model(c, LlamaTokenizerFast.from_pretrained(path), vae, None, device=device)
    finally: torch.set_default_dtype(torch.float32); minicpm4.MiniCPMModel.setup_cache = cache
    m = m.to(half); m.audio_vae.to(torch.float32)
    if not config:
        own = dict(m.named_parameters()) | dict(m.named_buffers()); had = set()
        for file, pre in (('model.safetensors', ''), ('audiovae.safetensors', 'audio_vae.')):
            with safe_open(os.path.join(path, file), 'pt', device=device) as f:
                for k in f.keys():
                    if pre + k in own: own[pre + k].data.copy_(f.get_tensor(k)); had.add(pre + k)
        left = [k for k, _ in m.named_parameters() if k not in had]
        if left: raise SystemExit(f'weights missing in the file: {left[:5]}')
        m.base_lm.embed_tokens.to('cpu')  # 300 MB, read once per batch
    return m.eval() if config else split(m.eval())


def split(m):
    """the half of the codec that listens is needed once per voice: it goes to the processor, where 14 seconds of sound do not cost 0.5 GB of the card"""
    from voxcpm.modules.audiovae import AudioVAEV2; a = m.config.audio_vae_config; v = AudioVAEV2(config=a) if a else AudioVAEV2(); v.load_state_dict({k: q.cpu() for k, q in m.audio_vae.state_dict().items()}); v.decoder = None; m.ear = [v.float().eval()]; m.audio_vae.encoder = None; return m


@torch.inference_mode()
def features(m, x):
    """a recording (numpy, 16000 Hz) as the model takes it in: (steps, patch, width)"""
    v = m.ear[0]; n = m.patch_size * m.chunk_size; x = torch.from_numpy(x)[None].float(); x = torch.nn.functional.pad(x, (0, -x.size(1) % n)); return v.encode(x, m._encode_sample_rate).view(v.latent_dim, -1, m.patch_size).permute(1, 2, 0).to(m.enc_to_lm_proj.weight.device)


def through(lm, x, K, V, at, mask, pos):
    """x (lines, steps, width) through all layers; K and V keep what was before, from step `at` on"""
    end = at + x.size(1); n = x.size(1); b = x.size(0); cos = sin = None
    if lm.rope_emb is not None: cos, sin = lm.rope_emb.cos_cached[pos][:, None].float(), lm.rope_emb.sin_cached[pos][:, None].float()
    turn = lambda q: ((q.float() * cos) + (torch.cat((-q.float()[..., q.size(-1) // 2:], q.float()[..., :q.size(-1) // 2]), -1) * sin)).to(q.dtype) if cos is not None else q
    for i, l in enumerate(lm.layers):
        a = l.self_attn; h = l.input_layernorm(x); q, k, v = (f(h).view(b, n, -1, a.head_dim).transpose(1, 2) for f in (a.q_proj, a.k_proj, a.v_proj)); K[i][:, :, at:end] = turn(k); V[i][:, :, at:end] = v
        o = attend(turn(q), K[i][:, :, :end], V[i][:, :, :end], attn_mask=mask, enable_gqa=True); x = x + a.o_proj(o.transpose(1, 2).reshape(b, n, -1)); x = x + l.mlp(l.post_attention_layernorm(x))
    return lm.norm(x)


@torch.inference_mode()
def speak(m, jobs, steps=10, cfg=2.0, least=2, noise=None, raw=False):
    """jobs: a list of (text, features of a recording or None, seed, most steps); gives a list of recordings (numpy, m.sample_rate). One step is 0.16 seconds"""
    d = m.enc_to_lm_proj.weight.device; t = m.enc_to_lm_proj.weight.dtype; b = len(jobs); P, D = m.patch_size, m.audio_vae.latent_dim; rows = []
    for text, ref, *_ in jobs: ids = list(m.text_tokenizer(text)) + [m.audio_start_token]; r = 0 if ref is None else ref.size(0); rows.append((([m.ref_audio_start_token] + [0] * r + [m.ref_audio_end_token] if r else []) + ids, r))
    T = max(len(r) for r, _ in rows); most = max(j[3] for j in jobs); L = T + most; tok = torch.zeros(b, T, dtype=torch.long); tm = torch.zeros(b, T, 1); am = torch.zeros(b, T, 1); fe = torch.zeros(b, T, m.enc_to_lm_proj.out_features, device=d, dtype=t); pad = torch.tensor([T - len(r) for r, _ in rows]); known = {}
    for i, ((r, n), j) in enumerate(zip(rows, jobs)):  # short ones are filled up in front, so that all begin to speak at the same step
        p = T - len(r); tok[i, p:] = torch.tensor(r); tm[i, p:] = 1
        if n:
            tm[i, p + 1:p + 1 + n] = 0; am[i, p + 1:p + 1 + n] = 1
            if id(j[1]) not in known: known[id(j[1])] = m.enc_to_lm_proj(m.feat_encoder(j[1][None].to(d, t)))[0]
            fe[i, p + 1:p + 1 + n] = known[id(j[1])]
    tok, tm, am, pad = tok.to(d), tm.to(d, t), am.to(d, t), pad.to(d); on = torch.arange(L, device=d)[None] >= pad[:, None]; pos = (torch.arange(T, device=d)[None] - pad[:, None]).clamp(min=0); eye = torch.eye(T, dtype=torch.bool, device=d); mask = (torch.ones(T, T, dtype=torch.bool, device=d).tril()[None] & on[:, None, :T] | eye[None])[:, None]
    A, R = m.base_lm, m.residual_lm; room = lambda lm: [torch.zeros(b, lm.layers[0].self_attn.num_key_value_heads, L, lm.layers[0].self_attn.head_dim, device=d, dtype=t) for _ in lm.layers]; KA, VA, KR, VR = room(A), room(A), room(R), room(R)
    x = through(A, tm * A.embed_tokens(tok.to(A.embed_tokens.weight.device)).to(d) * (m.config.lm_config.scale_emb if m.config.lm_config.use_mup else 1.0) + fe, KA, VA, 0, mask, pos); x = m.fsq_layer(x) * am + x * tm; lm = x[:, -1]; res = through(R, m.fusion_concat_proj(torch.cat((x, fe), -1)), KR, VR, 0, mask, pos)[:, -1]
    cond = torch.zeros(b, P, D, device=d, dtype=t); span = torch.linspace(1, 0, steps + 1, device=d, dtype=t); span = span + (torch.cos(torch.pi / 2 * span) - 1 + span)
    if noise is None: noise = torch.stack([torch.randn((most, D, P), device=d, dtype=torch.float32, generator=torch.Generator(d).manual_seed(j[2])) for j in jobs]).to(t)
    who = torch.arange(b, device=d); out = [[] for _ in jobs]; live = list(range(b)); limit = torch.tensor([j[3] for j in jobs], device=d); got = []; n = [0] * b
    for i in range(most):
        y = m.feat_decoder.solve_euler(x=noise[:, i], t_span=span, mu=torch.cat((m.lm_to_dit_proj(lm), m.res_to_dit_proj(res)), -1), cond=cond.transpose(1, 2).contiguous(), cfg_value=cfg, use_cfg_zero_star=True).transpose(1, 2); cond = y; got.append(y)
        stop = ((m.stop_head(m.stop_actn(m.stop_proj(lm))).argmax(-1) == 1) & (i > least) | (limit <= i + 1)).tolist(); left = [q for q, s in enumerate(stop) if not s]
        if len(left) < len(stop) and (len(left) <= len(stop) * .75 or i + 1 == most):  # the finished ones leave together
            z = torch.stack(got, 1)
            for q, w in enumerate(live): out[w].append(z[q])
            for q, s in enumerate(stop):
                if s and not n[live[q]]: n[live[q]] = i + 1
            if not left: break
            k = torch.tensor(left, device=d); live = [live[q] for q in left]; got = []; lm, res, cond, noise, on, pad, limit = (q[k] for q in (lm, res, cond, noise, on, pad, limit)); KA, VA, KR, VR = ([q[k] for q in c] for c in (KA, VA, KR, VR))
        else:
            for q, s in enumerate(stop):
                if s and not n[live[q]]: n[live[q]] = i + 1
            limit = torch.where(torch.tensor(stop, device=d), torch.zeros_like(limit), limit)  # once finished, always finished
        e = m.enc_to_lm_proj(m.feat_encoder(cond[:, None]))[:, 0]; at = T + i; w = on[:, None, None, :at + 1]; p = (at - pad)[:, None]
        lm = m.fsq_layer(through(A, e[:, None], KA, VA, at, w, p)[:, 0]); res = through(R, m.fusion_concat_proj(torch.cat((lm, e), -1))[:, None], KR, VR, at, w, p)[:, 0]
    del KA, VA, KR, VR; z = [torch.cat(o)[:k].float() for o, k in zip(out, n)]; one = P * m._decode_chunk_size; order = sorted(range(b), key=lambda q: -n[q]); sound = [None] * b
    if raw: return z
    while order:  # back to sound, a few of like length at a time: at most about 10 seconds together
        g = order[:max(1, min(8, 64 // n[order[0]]))]; order = order[len(g):]; w = m.audio_vae.decode(torch.nn.utils.rnn.pad_sequence([z[q].reshape(-1, D) for q in g], batch_first=True).transpose(1, 2))[:, 0]
        for q, y in zip(g, w): sound[q] = y[:n[q] * one].cpu().numpy()
    return sound


if __name__ == '__main__':  # python vox.py MODEL: compares this with the package's own loop, on a tiny random model (on the processor, no weights are read)
    import sys; from voxcpm.model.voxcpm2 import VoxCPMConfig; torch.set_num_threads(1); c = json.load(open(sys.argv[1] + '/config.json', encoding='utf-8')); q = dict(hidden_size=64, intermediate_size=96, num_attention_heads=4, num_key_value_heads=2, kv_channels=16, num_hidden_layers=2, max_position_embeddings=2048); c['lm_config'] |= q; r = c['lm_config']['rope_scaling']; r['long_factor'] = r['long_factor'][:8]; r['short_factor'] = r['short_factor'][:8]; r['original_max_position_embeddings'] = min(1024, r.get('original_max_position_embeddings', 1024))
    for k in ('encoder_config', 'dit_config'): c[k] |= dict(hidden_dim=64, ffn_dim=96, num_heads=4, num_layers=2, kv_channels=16)
    c |= dict(residual_lm_num_layers=2, max_length=256, dtype='float32', device='cpu'); c['audio_vae_config'] |= dict(encoder_dim=8, decoder_dim=64); torch.manual_seed(3); m = load(sys.argv[1], 'cpu', VoxCPMConfig(**c)); m.config.dtype = 'float32'; F = m.audio_vae.latent_dim; rnd = torch.randn; import soundfile, numpy; x = numpy.random.default_rng(1).normal(size=30000).astype('float32') * .1; soundfile.write('/dev/shm/vox-test.wav', x, 16000, subtype='FLOAT'); a = m._encode_wav('/dev/shm/vox-test.wav'); split(m); b = features(m, x); os.remove('/dev/shm/vox-test.wav'); print('a recording taken in:', tuple(a.shape), tuple(b.shape), 'largest difference', float((a - b).abs().max() / a.std())); jobs = [('(happy)Hello there, how are you doing today?', torch.randn(9, 4, F), 1, 14), ('No.', torch.randn(5, 4, F), 2, 9), ('One two three four.', None, 3, 11), ('안녕하세요.', torch.randn(7, 4, F), 4, 14)]
    noise = torch.randn(4, 14, F, 4); many = speak(m, jobs, noise=noise, least=99, raw=True); other = speak(m, [(t.replace('e', 'a').replace('.', '!'), *q) for t, *q in jobs], noise=noise, least=99, raw=True); worst = 0; dull = 9
    m.stop_head.weight.data[1] = m.stop_head.weight.data[0]; import voxcpm.modules.locdit.unified_cfm as U
    for i, (text, ref, seed, n) in enumerate(jobs):
        step = iter(range(99)); torch.randn = lambda s, *a, **k: noise[i:i + 1, next(step)] if tuple(s) == (1, F, 4) else rnd(s, *a, **k)
        ids = torch.tensor([list(m.text_tokenizer(text)) + [101]]); k = ids.size(1); z = torch.zeros(k, 4, F); o = torch.ones(k, dtype=torch.int32)
        if ref is None: a = (ids, o[None], z[None], 0 * o[None])
        else: tk, ft, tm_, am_ = m._make_ref_prefix(ref, 'cpu'); a = (torch.cat([tk, ids[0]])[None], torch.cat([tm_, o])[None], torch.cat([ft, z])[None], torch.cat([am_, 0 * o])[None])
        _, y, _ = next(m._inference(*a, min_len=99, max_len=n)); torch.randn = rnd; far = lambda p, q: float((p - q).abs().max() / y.std()) if p.shape == q.shape else 9.0; e, f = far(y, many[i]), far(other[i], many[i]); worst = max(worst, e); dull = min(dull, f)
        print(f'{text!r}: {len(y)} and {len(many[i])} steps, spread {float(y.std()):.2f}, largest difference {e:.1e}, against another text {f:.1e}')
    good = worst < 1e-3 and dull > 20 * worst; print('same as the original' if good else 'DIFFERENT, or the test cannot tell'); sys.exit(0 if good else 1)
