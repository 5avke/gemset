"""GemSet theme: a calm lo-fi loop (88 bpm, 16 bars), rendered offline so it can loop seamlessly.
Layers: soft kick, brushed snare, shaker, round bass, Rhodes-style keys, kalimba melody with echo, warm pad."""
import numpy as np, wave, sys
from scipy.signal import butter, sosfilt, fftconvolve

SR = 44100
BPM = 88
BEAT = 60 / BPM
STEP = BEAT / 4
BARS = 16
LOOP = BARS * 16 * STEP
N = int(round(LOOP * SR))
TAIL = int(4 * SR)
rng = np.random.default_rng(7)

def buf(): return np.zeros((N + TAIL, 2))
def t_(d): return np.arange(int(d * SR)) / SR
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x, axis=0)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x, axis=0)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x, axis=0)
def place(dst, sig, t, pan=0.0, g=1.0):
    i = int(round(t * SR)); sig = sig[: len(dst) - i]
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    dst[i:i + len(sig), 0] += sig * g * l * 1.414
    dst[i:i + len(sig), 1] += sig * g * r * 1.414
def adsr(n_s, a, d_rate, rel, length):
    t = t_(length + rel); e = np.minimum(1, t / a) * np.exp(-t * d_rate)
    k = t > length; e[k] *= np.clip(1 - (t[k] - length) / rel, 0, 1); return e

NOTE = {'G4': 392.0, 'A4': 440.0, 'B4': 493.88, 'C5': 523.25, 'D5': 587.33, 'E5': 659.25, 'G5': 783.99}
# ii–V–I–IV in C, warm rootless voicings, one bar each
CH = [dict(bass=73.42, keys=[174.61, 220.0, 261.63, 329.63]),   # Dm9
      dict(bass=98.0, keys=[174.61, 246.94, 293.66, 329.63]),   # G13
      dict(bass=65.41, keys=[164.81, 196.0, 246.94, 293.66]),   # Cmaj9
      dict(bass=87.31, keys=[220.0, 261.63, 329.63, 392.0])]    # Fmaj9

def swing(step):  # lazy 8th swing on the off-8ths
    return step * STEP + (0.035 if step % 4 == 2 else 0.0)

# ---------- instruments ----------
def kick(v=1.0):
    t = t_(0.5); f = 46 + 70 * np.exp(-t * 30); ph = 2 * np.pi * np.cumsum(f) / SR
    knock = bp(rng.standard_normal(len(t)), 900, 2600) * np.exp(-t * 160) * 0.35
    return (np.sin(ph) * np.exp(-t * 6.5) + knock) * v
def snare(v=1.0):
    t = t_(0.45); n = bp(rng.standard_normal(len(t)), 700, 3800) * np.exp(-t * 16)
    body = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 22)
    return lp(n * 0.55 + body * 0.45, 4500) * v
def shaker(v=1.0):
    t = t_(0.12); n = bp(rng.standard_normal(len(t)), 2800, 6500)
    e = np.minimum(1, t / 0.01) * np.exp(-t * 38); return n * e * v
def bass(f, length, v=1.0):
    e = adsr(0, 0.012, 0.9, 0.05, length); t = t_(length + 0.05)
    s = np.sin(2 * np.pi * f * t) + 0.32 * np.sin(4 * np.pi * f * t) + 0.08 * np.sin(6 * np.pi * f * t)
    return lp(s * e, 900) * v
def rhodes(f, length, v=1.0):
    t = t_(length + 0.6); idx = 1.5 * np.exp(-t * 5) + 0.25
    s = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
    e = adsr(0, 0.006, 1.1, 0.6, length); trem = 1 - 0.12 * (1 + np.sin(2 * np.pi * 4.2 * t)) / 2
    return lp(s * e * trem, 2600) * v
def kalimba(f, v=1.0):
    t = t_(1.6); s = np.sin(2 * np.pi * f * t) * np.exp(-t * 3.2) + 0.12 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 22)
    s *= np.minimum(1, t / 0.004); return lp(s, 3200) * v
def pad(fs, length, v=1.0):
    t = t_(length + 1.2); s = np.zeros(len(t))
    for f in fs:
        for dt in (-0.18, 0.18):
            ff = f * 2 ** (dt / 12); s += (2 * ((t * ff) % 1) - 1)
    e = np.minimum(1, t / 0.7); k = t > length; e[k] *= np.clip(1 - (t[k] - length) / 1.2, 0, 1)
    return lp(s * e, 1000, 4) * v / len(fs)

# ---------- arrangement ----------
dr, bs, ks, ml, pd = buf(), buf(), buf(), buf(), buf()
kicks = []
P1 = {0: [(2, 'A4'), (4, 'C5'), (7, 'D5'), (10, 'E5')], 1: [(0, 'D5'), (8, 'G4')],
      2: [(2, 'E5'), (4, 'D5'), (6, 'C5'), (10, 'G4')], 3: [(0, 'A4'), (12, 'C5')]}
P2 = {0: [(0, 'E5'), (3, 'D5'), (6, 'C5')], 1: [(0, 'D5'), (4, 'E5'), (8, 'G5'), (11, 'E5')],
      2: [(0, 'D5'), (6, 'C5'), (10, 'A4')], 3: [(4, 'G4'), (8, 'A4'), (10, 'C5')]}
for bar in range(BARS):
    t0 = bar * 16 * STEP; c = CH[bar % 4]
    # drums: steady, soft boom-bap
    for st, vv in [(0, 0.42), (10, 0.34)] + ([(13, 0.2)] if bar % 2 else []):
        place(dr, kick(vv), t0 + st * STEP); kicks.append(t0 + st * STEP)
    for st in (4, 12): place(dr, snare(0.3), t0 + st * STEP + 0.012, pan=0.05)
    for st in range(0, 16, 2):
        place(dr, shaker(0.07 if st % 4 == 0 else 0.045), t0 + swing(st), pan=0.35)
    # bass follows the kick
    place(bs, bass(c['bass'], 6 * STEP, 0.26), t0)
    place(bs, bass(c['bass'], 4 * STEP, 0.2), t0 + 10 * STEP)
    # keys: a held chord plus a lazy re-strike
    hits = [(0, 7, 1.0), (7, 8, 0.55)] if bar < 8 else [(0, 10, 1.0), (10, 6, 0.5)]
    for st, ln, vv in hits:
        for j, f in enumerate(c['keys']):
            place(ks, rhodes(f, ln * STEP, 0.1 * vv), t0 + st * STEP + j * 0.008, pan=-0.25 + 0.17 * j)
    # melody enters after 4 bars, second phrase in bars 8-11
    if bar >= 4:
        ph = P2 if 8 <= bar < 12 else P1
        for st, n in ph[bar % 4]:
            place(ml, kalimba(NOTE[n], 0.16), t0 + swing(st), pan=0.2)
    # warm pad under the second half
    if bar >= 8:
        place(pd, pad(c['keys'], 16 * STEP, 0.08), t0)

# echo on the melody (dotted 8th, panned ping-pong)
d = int(round(3 * STEP * SR)); echo = ml.copy()
for k in range(1, 5):
    sh = np.zeros_like(ml); sh[d * k:] = ml[:-d * k] * (0.32 ** k)
    if k % 2: sh = sh[:, ::-1]
    echo += lp(sh, 2400)
ml = echo

# side-chain duck from the kick (gentle pump)
tt = np.arange(N + TAIL) / SR; duck = np.ones(N + TAIL)
for k in kicks:
    for kk in (k, k + LOOP):
        m = tt >= kk; duck[m] *= 1 - 0.32 * np.exp(-(tt[m] - kk) / 0.11)
for x in (bs, ks, pd): x *= duck[:, None]

# reverb: soft room, 1.8 s, darkened
it = t_(1.8); ir = rng.standard_normal((len(it), 2)) * np.exp(-it / 0.45)[:, None]
ir = lp(ir, 4200); ir[: int(0.018 * SR)] = 0; ir /= np.abs(ir).sum(0).max() / 18
send = ks * 0.28 + ml * 0.5 + pd * 0.45 + dr * 0.12
wet = np.stack([fftconvolve(send[:, ch], ir[:, ch])[: N + TAIL] for ch in (0, 1)], 1)

mix = dr + bs * 1.0 + ks + ml + pd + wet * 0.35
# fold the tail into the start so the loop is seamless
out = mix[:N].copy(); out[:TAIL] += mix[N:N + TAIL]
out = hp(out, 32); out = lp(out, 9000)
out = np.tanh(out * 1.3) / np.tanh(1.3)
out /= np.abs(out).max() / 0.89
rms = 20 * np.log10(np.sqrt(np.mean(out ** 2))); print('loop', round(LOOP, 4), 's  rms', round(rms, 1), 'dB')

def wav(path, x):
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()); w.close()
wav(sys.argv[1] if len(sys.argv) > 1 else 'lofi.wav', out)
wav('lofi-x2.wav', np.concatenate([out, out]))  # for listening to the loop point
