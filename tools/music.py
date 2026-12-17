"""Original ambient score (free, generated): dark pad + soft low drum hits.
Usage: python3 music.py out.wav duration hit1,hit2,...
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

def main(path, dur, hits):
    x = pad(dur) + drum(dur, hits)
    fade = np.clip(np.minimum(np.arange(len(x)) / (2 * SR), (len(x) - np.arange(len(x))) / (2.5 * SR)), 0, 1)
    x = x * fade; x = x / (np.max(np.abs(x)) + 1e-9) * 0.8
    y = (x * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes())

if __name__ == "__main__":
    hits = [float(h) for h in sys.argv[3].split(",")] if len(sys.argv) > 3 and sys.argv[3] else []
    main(sys.argv[1], float(sys.argv[2]), hits)
