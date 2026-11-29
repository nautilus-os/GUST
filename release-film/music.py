#!/usr/bin/env python3
"""Score for the GUST V4 release film — sparse felt piano + warm pads,
in the register of Anthropic's research-film soundtracks (calm, curious,
a little wonder, no percussion). Renders a stereo WAV.

Usage: python3 music.py <duration_seconds> <out.wav>
"""
import sys
import numpy as np

SR = 48000

def note_hz(name):
    # "A4" -> 440.0
    names = {'C':0,'C#':1,'Db':1,'D':2,'D#':3,'Eb':3,'E':4,'F':5,'F#':6,
             'Gb':6,'G':7,'G#':8,'Ab':8,'A':9,'A#':10,'Bb':10,'B':11}
    pitch, octave = name[:-1], int(name[-1])
    semis = names[pitch] + (octave - 4) * 12 - 9  # relative to A4
    return 440.0 * 2 ** (semis / 12)

rng = np.random.default_rng(41)

def felt_piano(f, dur, vel=1.0):
    """Soft felt-piano tone: few harmonics, quick soft attack, long decay."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    detune = 2 ** (rng.uniform(-2.5, 2.5) / 1200)
    f = f * detune
    # harmonic stack with steep rolloff (felt = heavily damped)
    amps = [1.0, 0.42, 0.16, 0.07, 0.028]
    sig = np.zeros(n)
    for k, a in enumerate(amps, start=1):
        # slight inharmonicity + per-partial decay (highs die faster)
        fk = f * k * (1 + 0.00045 * k * k)
        if fk > SR / 2 - 2000:
            break
        tau = 1.45 / (1 + 0.75 * (k - 1))
        sig += a * np.sin(2 * np.pi * fk * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / tau)
    # soft attack (felt hammers ~12ms), overall decay envelope
    atk = int(0.012 * SR)
    env = np.ones(n)
    env[:atk] = np.linspace(0, 1, atk) ** 1.5
    sig *= env
    # felt thump: tiny lowpassed noise puff at the onset
    th_n = int(0.05 * SR)
    thump = rng.standard_normal(th_n) * np.exp(-np.arange(th_n) / (0.012 * SR))
    kernel = np.ones(48) / 48
    thump = np.convolve(thump, kernel, mode='same')
    sig[:th_n] += thump * 0.35
    return sig * vel * 0.5

def pad(f, dur, vel=1.0):
    """Slow warm swell — detuned sines with drifting amplitude."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for det, a in ((-4, 0.5), (0, 1.0), (5, 0.45), (1202, 0.18)):
        fk = f * 2 ** (det / 1200)
        sig += a * np.sin(2 * np.pi * fk * t + rng.uniform(0, 2 * np.pi))
    swell = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.6      # rise & fall
    drift = 1 + 0.12 * np.sin(2 * np.pi * 0.13 * t + rng.uniform(0, 6))
    return sig * swell * drift * vel * 0.16

def place(buf, sig, at, pan=0.0):
    """Add mono sig into stereo buf at time `at` with constant-power pan."""
    i0 = int(at * SR)
    n = min(len(sig), buf.shape[1] - i0)
    if n <= 0:
        return
    th = (pan + 1) * np.pi / 4
    buf[0, i0:i0 + n] += sig[:n] * np.cos(th)
    buf[1, i0:i0 + n] += sig[:n] * np.sin(th)

def reverb(x, mix=0.30):
    """Small Schroeder verb — 4 combs + 2 allpasses, per channel."""
    def comb(sig, delay_s, fb):
        d = int(delay_s * SR)
        out = sig.copy()
        for i in range(d, len(sig)):
            out[i] += out[i - d] * fb
        return out
    def allpass(sig, delay_s, g):
        d = int(delay_s * SR)
        out = np.zeros_like(sig)
        for i in range(len(sig)):
            back = out[i - d] if i >= d else 0.0
            xin = sig[i] + g * back
            out[i] = -g * xin + (sig[i - d] if i >= d else 0.0) + g * back * 0  # simplified
        return out
    # numpy-friendly cheap version: sum of dampened delayed copies (comb bank)
    wet = np.zeros_like(x)
    for ds, fb in ((0.0297, 0.72), (0.0371, 0.70), (0.0411, 0.68), (0.0437, 0.66)):
        d = int(ds * SR)
        y = np.zeros_like(x)
        y[:, d:] = x[:, :-d]
        acc = y * 0.6
        # two feedback echoes, enough for a soft room
        for k in (2, 3, 4, 5):
            kd = d * k
            if kd < x.shape[1]:
                e = np.zeros_like(x)
                e[:, kd:] = x[:, :-kd]
                acc += e * (0.6 * fb ** (k - 1))
        wet += acc
    wet /= 4
    # gentle lowpass on the wet tail
    kernel = np.ones(96) / 96
    wet = np.apply_along_axis(lambda r: np.convolve(r, kernel, mode='same'), 1, wet)
    return x * (1 - mix) + wet * mix

def main():
    dur = float(sys.argv[1])
    out_path = sys.argv[2]
    total = dur + 4  # tail room
    buf = np.zeros((2, int(SR * total)))

    # ── harmonic plan: Dm9 → Bbmaj7 → F → C/E, one chord per 8s "chapter-ish" ──
    beat = 60 / 66          # ~66 bpm feel
    chords = [
        (['D3', 'F4', 'A4', 'E5'],  'D2'),
        (['Bb2', 'D4', 'F4', 'A4'], 'Bb1'),
        (['F3', 'A4', 'C5', 'E5'],  'F2'),
        (['C3', 'E4', 'G4', 'B4'],  'C2'),
    ]
    # motif the right hand keeps circling back to (scale degrees over F)
    motif = ['A4', 'C5', 'E5', 'D5', 'C5', 'A4']

    seg = 8.0
    n_seg = int(np.ceil(dur / seg))
    for s in range(n_seg):
        t0 = s * seg
        notes, bass = chords[s % len(chords)]
        # pad under everything (skip the very first bar for a bare open)
        if s > 0:
            place(buf, pad(note_hz(bass) * 2, seg + 3, vel=0.8), t0 - 0.5, pan=-0.15)
            place(buf, pad(note_hz(notes[1]), seg + 3, vel=0.5), t0 + 0.8, pan=0.25)
        # left hand: bass once per segment
        place(buf, felt_piano(note_hz(bass), 6.0, vel=0.75), t0 + 0.05, pan=-0.3)
        # chord tones, gently rolled
        for i, nm in enumerate(notes):
            if rng.random() < 0.8:
                place(buf, felt_piano(note_hz(nm), 5.0, vel=0.34 + 0.1 * rng.random()),
                      t0 + 0.1 + i * 0.055, pan=(i - 1.5) * 0.2)
        # right hand: 2-4 sparse motif notes per segment, off the beat
        picks = rng.choice(len(motif), size=rng.integers(2, 5), replace=False)
        for j, mi in enumerate(sorted(picks)):
            at = t0 + 1.6 + j * beat * rng.integers(2, 4) + rng.uniform(-0.06, 0.06)
            if at < t0 + seg - 0.5:
                place(buf, felt_piano(note_hz(motif[mi]), 4.0, vel=0.30 + 0.14 * rng.random()),
                      at, pan=0.35 * np.sin(j + s))

    # closing resolve: single low F + high A, let ring
    place(buf, felt_piano(note_hz('F2'), 8.0, vel=0.9), dur - 3.4, pan=-0.1)
    place(buf, felt_piano(note_hz('A4'), 8.0, vel=0.5), dur - 2.6, pan=0.2)
    place(buf, pad(note_hz('F3'), 8.0, vel=0.9), dur - 4.0, pan=0.0)

    # air: faint warm noise floor, FFT-lowpassed (no comb artifacts)
    hiss = rng.standard_normal(buf.shape[1])
    H = np.fft.rfft(hiss)
    f = np.fft.rfftfreq(len(hiss), 1 / SR)
    H *= 1 / (1 + (f / 600) ** 2)          # gentle 12dB/oct rolloff above 600Hz
    hiss = np.fft.irfft(H, n=len(hiss))
    hiss /= np.abs(hiss).max()
    buf += hiss[None, :] * 0.004

    buf = reverb(buf, mix=0.34)

    # master envelope: 1.5s fade-in, fade to nothing across the last 3s of `dur`
    n = buf.shape[1]
    env = np.ones(n)
    fi = int(1.5 * SR)
    env[:fi] = np.linspace(0, 1, fi)
    fo0, fo1 = int((dur - 3.0) * SR), int(dur * SR)
    env[fo0:fo1] = np.linspace(1, 0, fo1 - fo0) ** 1.4
    env[fo1:] = 0
    buf *= env[None, :]
    buf = buf[:, :int(dur * SR)]

    # normalize to -14 dBFS-ish peak-safe
    peak = np.abs(buf).max() or 1.0
    buf = buf / peak * 0.5
    # soft-knee tanh glue
    buf = np.tanh(buf * 1.4) / np.tanh(1.4)

    pcm = (buf.T * 32767).astype(np.int16)
    import wave
    with wave.open(out_path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"wrote {out_path}: {dur}s @ {SR}Hz stereo")

if __name__ == '__main__':
    main()
