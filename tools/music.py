"""Original ambient score (free, generated): dark pad + soft low drum hits.
Usage: python3 music.py out.wav duration hit1,hit2,... [style]
style: "gelap" (default: dark pad + low drum) | "laut" (soft ambient, slendro-like metallophone
plucks, gong-like hits on scene changes). Ubah gaya tiap video supaya musik tidak berulang.
"""
import numpy as np, sys, wave

SR = 48000

def pad(dur):
    t = np.arange(int(dur * SR)) / SR
    chords = [[73.42, 110.0, 146.83, 174.61],   # Dm
              [58.27, 116.54, 146.83, 174.61],  # Bb
              [65.41, 130.81, 164.81, 196.0],   # C
              [55.0, 110.0, 138.59, 164.81]]    # A
    out = np.zeros_like(t); seg = 8.0
    for i in range(int(dur // seg) + 2):
        ch = chords[i % 4]; s0 = i * seg
        env = np.clip(1 - np.abs((t - s0 - seg / 2) / (seg * 0.75)), 0, 1) ** 1.5
        for k, f in enumerate(ch):
            ph = 2 * np.pi * f * t
            out += env * (np.sin(ph) + 0.3 * np.sin(2 * ph + 0.5) + 0.12 * np.sin(3 * ph)) * (0.5 if k == 0 else 0.28)
    lfo = 0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * t)
    return out * lfo

def drum(dur, hits):
    t = np.arange(int(dur * SR)) / SR; out = np.zeros_like(t)
    for h in hits:
        m = t >= h; tt = t[m] - h
        f = 55 + 60 * np.exp(-tt * 18)
        out[m] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 4.5) * 1.6
    return out

def laut_pad(dur):
    t = np.arange(int(dur * SR)) / SR; out = np.zeros_like(t)
    chords = [[87.31, 130.81, 174.61, 220.0], [77.78, 116.54, 155.56, 233.08], [98.0, 146.83, 196.0, 246.94], [87.31, 130.81, 174.61, 261.63]]
    seg = 10.0
    for i in range(int(dur // seg) + 2):
        ch = chords[i % 4]; s0 = i * seg
        env = np.clip(1 - np.abs((t - s0 - seg / 2) / (seg * 0.8)), 0, 1) ** 2
        for k, f in enumerate(ch):
            out += env * np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.2 * t)) * (0.35 if k == 0 else 0.18)
    # slow "ombak" noise swell
    rng = np.random.default_rng(5); n = rng.standard_normal(len(t))
    k = int(SR * 0.004); n = np.convolve(n, np.ones(k) / k, mode="same")
    out += n * (0.5 + 0.5 * np.sin(2 * np.pi * t / 7.0)) * 0.6
    return out

def plucks(dur, bpm=76):
    # slendro-like scale, soft metallophone (saron/bonang-ish) with inharmonic partials
    sc = [293.7, 330.0, 392.0, 440.0, 523.3, 587.3]
    t = np.arange(int(dur * SR)) / SR; out = np.zeros_like(t)
    beat = 60 / bpm; rng = np.random.default_rng(11); pat = [0, 2, 1, 3, 2, 4, 3, 1]
    i = 0; tt0 = 2.0
    while tt0 < dur - 2:
        if rng.random() < 0.8:
            f = sc[(pat[i % 8] + (i // 16) % 2) % len(sc)]; m = (t >= tt0) & (t < tt0 + 2.5); x = t[m] - tt0
            out[m] += (np.sin(2 * np.pi * f * x) + 0.4 * np.sin(2 * np.pi * f * 2.76 * x) * np.exp(-x * 6)) * np.exp(-x * 2.2) * 0.35
        tt0 += beat; i += 1
    return out

def gong(dur, hits):
    t = np.arange(int(dur * SR)) / SR; out = np.zeros_like(t)
    for h in hits:
        m = (t >= h) & (t < h + 4); x = t[m] - h
        for f, g in [(110, 1.0), (110 * 1.49, 0.45), (110 * 2.31, 0.25), (110 * 3.2, 0.12)]:
            out[m] += g * np.sin(2 * np.pi * f * x * (1 - 0.004 * np.exp(-x))) * np.exp(-x * 1.1) * (1 - np.exp(-x * 80))
    return out * 0.9

def main(path, dur, hits, style="gelap"):
    if style == "laut":
        x = laut_pad(dur) + plucks(dur) + gong(dur, hits)
    else:
        x = pad(dur) + drum(dur, hits)
    fade = np.clip(np.minimum(np.arange(len(x)) / (2 * SR), (len(x) - np.arange(len(x))) / (2.5 * SR)), 0, 1)
    x = x * fade; x = x / (np.max(np.abs(x)) + 1e-9) * 0.8
    y = (x * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes())

if __name__ == "__main__":
    hits = [float(h) for h in sys.argv[3].split(",")] if len(sys.argv) > 3 and sys.argv[3] else []
    main(sys.argv[1], float(sys.argv[2]), hits, sys.argv[4] if len(sys.argv) > 4 else "gelap")
