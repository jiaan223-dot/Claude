"""Synthesized dark phonk ("aura edit") track, reusable across videos.

make_track(path, duration, drop, hits=(), calm=(), intense=(), outro=None)
  drop     : second where the beat drops in (intro before it: pad, muffled bell, riser)
  hits     : list of (time, gain) for cinematic booms (round starts, knockouts...)
  calm     : list of (t0, t1) where the beat cuts out (pad + heartbeat only)
  intense  : list of (t0, t1) with double hats, extra kick and octave bell
  outro    : second where the beat stops for the ending (slow 808 + bell in reverb)

CLI:  python3 phonk.py out.wav timeline.json   (keys as above)
"""
import json, sys, wave
import numpy as np

SR = 44100

def fft_filter(x, lo=None, hi=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6; Hr = np.ones_like(f)
    if lo: Hr *= 1 / np.sqrt(1 + (lo / f) ** 4)
    if hi: Hr *= 1 / np.sqrt(1 + (f / hi) ** 4)
    return np.fft.irfft(X * Hr, len(x))

def make_track(path, duration, drop, hits=(), calm=(), intense=(), outro=None, seed=7):
    rs = np.random.RandomState(seed)
    n = int(duration * SR); mix = np.zeros(n); send = np.zeros(n); duck = np.ones(n)
    outro = outro if outro is not None else duration
    in_any = lambda t, rngs: any(a <= t < b for a, b in rngs)
    def put(buf, sig, t0, g=1.0):
        s = int(t0 * SR)
        if s >= n or s + len(sig) <= 0: return
        a = max(0, -s); e = min(n, s + len(sig)); buf[s + a:e] += sig[a:e - s] * g
    tt = lambda d: np.arange(int(d * SR)) / SR
    def kick():
        x = tt(.45); f = 48 + 140 * np.exp(-x * 38); return np.tanh(2.5 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-x * 7)
    def b808(freq, d=1.1):
        x = tt(d); f = freq * (1 + .9 * np.exp(-x * 30)); s = np.sin(2 * np.pi * np.cumsum(f) / SR)
        return np.tanh(3.2 * s) * np.exp(-x * 1.4) * np.minimum(1, x * 300)
    def clap():
        x = tt(.35); e = np.exp(-x * 16) + sum(np.exp(-np.maximum(0, x - o) * 120) * (x >= o) for o in (0, .011, .023))
        return fft_filter(rs.randn(len(x)) * e, 900, 5000) * .6
    def hat(d=.05):
        x = tt(d); return fft_filter(rs.randn(len(x)), 7000, None) * np.exp(-x * 70) * .5
    def cowbell(freq, d=.32):
        x = tt(d); sq = lambda f: np.sign(np.sin(2 * np.pi * f * x))
        s = (sq(freq) + .8 * sq(freq * 1.48)) * np.exp(-x * 11) * (1 + 2 * np.exp(-x * 60))
        return np.tanh(fft_filter(s, 450, 3500) * 1.6) * .5
    def pad(freqs, d):
        x = tt(d); s = np.zeros(len(x))
        for f in freqs:
            for det in (-.12, 0, .13): s += 2 * ((x * f * (1 + det / 100 * 6)) % 1) - 1
        return fft_filter(s / (len(freqs) * 3), 60, 900) * (.6 + .4 * np.sin(2 * np.pi * x * .15))
    def boom():
        x = tt(2.5); f = 32 + 70 * np.exp(-x * 5)
        return np.tanh(2 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-x * 1.6) + rs.randn(len(x)) * np.exp(-x * 9) * .25
    def heart():
        x = tt(.5); f = 45 + 30 * np.exp(-x * 30); s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 14)
        out = np.zeros(int(.5 * SR)); out[:len(s)] += s; o = int(.18 * SR); out[o:] += s[:len(out) - o] * .7; return out

    bpm = 140; s16 = 60 / bpm / 4; bar = 16 * s16
    NOTE = {"C#": 69.3, "B": 61.7, "A": 55.0}
    prog = ["C#", "C#", "A", "B"]
    cb = 554.4 * .75
    patA = [0, None, 0, None, 0, 3, None, 0, None, 7, None, 5, None, 3, None, 0]
    patB = [0, None, 0, None, 0, 3, None, 0, None, 10, None, 8, None, 7, None, 5]

    put(send, pad([138.6, 164.8, 207.7, 277.2], duration), 0, .55)
    # intro: muffled bell then riser into the drop
    st0 = min(1.5, drop * .3); k = 0
    while st0 + k * s16 < drop:
        p = (patA if (k // 16) % 2 == 0 else patB)[k % 16]
        if p is not None: put(send, fft_filter(cowbell(cb * 2 ** (p / 12)), None, 1200), st0 + k * s16, .5)
        k += 1
    rl = min(2.4, drop); r = tt(rl)
    if rl > .3: put(mix, fft_filter(rs.randn(len(r)), 2000, None) * (r / rl) ** 3 * .45, drop - rl)
    # main beat
    k = 0
    while drop + k * s16 < outro:
        t0 = drop + k * s16; st = k % 16; b = k // 16
        if in_any(t0, calm):
            if st in (0, 8): put(mix, heart(), t0, .7)
            k += 1; continue
        hot = in_any(t0, intense)
        if st in (0, 10) or (hot and st == 6): put(mix, kick(), t0, .9); put(duck, -.65 * np.exp(-tt(.35) * 9), t0)
        if st in (0, 3, 10): put(mix, b808(NOTE[prog[b % 4]], 1.0 if st else 1.4), t0, .62)
        if st == 8: put(mix, clap(), t0, .9); put(send, clap(), t0, .3)
        if st % 2 == 0 or (st >= 12 and b % 2 == 1) or hot: put(mix, hat(), t0, .35 if st % 4 == 2 else .22)
        p = (patA if b % 2 == 0 else patB)[st]
        if p is not None:
            c = cowbell(cb * 2 ** (p / 12)); put(mix, c, t0, .55); put(send, c, t0, .35)
            if hot: put(mix, cowbell(cb * 2 * 2 ** (p / 12)), t0, .25)
        k += 1
    for t0, g in hits: put(mix, boom(), t0, g)
    if outro < duration:
        put(mix, boom(), outro, 1.1)
        for j in range(8):
            t0 = outro + .6 + j * bar / 2
            if t0 < duration - 1:
                put(mix, b808(NOTE[prog[j % 4]], 1.6), t0, .5); put(send, cowbell(cb * 2 ** ([0, 7, 5, 3][j % 4] / 12), .5), t0 + bar / 4, .6)
    duck = np.clip(duck, .25, 1); send *= duck
    ir = rs.randn(int(2.6 * SR)) * np.exp(-np.arange(int(2.6 * SR)) / SR * 2.0)
    L = 1 << int(np.ceil(np.log2(n + len(ir))))
    wet = np.fft.irfft(np.fft.rfft(send, L) * np.fft.rfft(ir, L), L)[:n]
    wet = wet / (np.abs(wet).max() + 1e-9) * .5
    out = mix + send * .6 + wet
    fade = np.ones(n); fl = int(2.5 * SR); fade[-fl:] = np.linspace(1, 0, fl)
    out = np.tanh(out * 1.1) * fade
    out = out / (np.abs(out).max() + 1e-9) * .92
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    cfg = json.load(open(sys.argv[2]))
    make_track(sys.argv[1], cfg["duration"], cfg["drop"], [tuple(h) for h in cfg.get("hits", [])],
               [tuple(c) for c in cfg.get("calm", [])], [tuple(c) for c in cfg.get("intense", [])], cfg.get("outro"))
