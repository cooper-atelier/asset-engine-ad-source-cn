#!/usr/bin/env python3
"""Synthesize the 100s cyber score + synced SFX for the asset-engine ad.
Original composition, generated from scratch (no external samples).
Outputs:
  build/audio/asset_engine_score_raw.wav   (float32 master before loudness)
  build/audio/asset_engine_score.wav       (24-bit, loudness-normalized)
  build/audio/spectrogram.png              (QA preview)
"""
import json, math, os, re, subprocess, sys, time
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build', 'audio')
os.makedirs(OUT, exist_ok=True)
SR = 48000
DUR = 100.0
N = int(SR * DUR)
TWO_PI = 2.0 * math.pi
FFMPEG = '/opt/homebrew/bin/ffmpeg'

# scene boundaries (must match src/main.js)
BOUNDS = [0.0, 12.4, 23.2, 34.0, 47.5, 60.0, 72.5, 86.5, 100.0]
BPM = 100.0
BEAT = 60.0 / BPM          # 0.6 s
BAR = 4 * BEAT             # 2.4 s
STEP = BAR / 16.0          # 0.15 s

rng = np.random.default_rng(20261226)

def mtof(m):
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))

def add(buf, start, sig, gain=1.0, pan=0.0):
    """Add mono sig into stereo buffers L,R with equal-power pan (-1..1)."""
    i0 = int(round(start * SR))
    if i0 >= N or i0 + len(sig) <= 0:
        return
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    n = min(len(sig), N - i0)
    if n <= 0:
        return
    s = sig[:n] * gain
    a = (pan + 1.0) * math.pi / 4.0
    buf[0][i0:i0 + n] += s * math.cos(a)
    buf[1][i0:i0 + n] += s * math.sin(a)

def add_stereo(buf, start, sigL, sigR, gain=1.0):
    i0 = int(round(start * SR))
    if i0 >= N or i0 + len(sigL) <= 0:
        return
    if i0 < 0:
        cut = -i0
        sigL = sigL[cut:]
        sigR = sigR[cut:]
        i0 = 0
    n = min(len(sigL), N - i0)
    if n <= 0:
        return
    buf[0][i0:i0 + n] += sigL[:n] * gain
    buf[1][i0:i0 + n] += sigR[:n] * gain

def fade_env(n, fade_in=0.01, fade_out=0.02):
    env = np.ones(n)
    a = min(n, int(fade_in * SR))
    b = min(n, int(fade_out * SR))
    if a > 0:
        env[:a] *= np.linspace(0, 1, a) ** 1.5
    if b > 0:
        env[-b:] *= np.linspace(1, 0, b) ** 1.5
    return env

def band_noise(n, lo, hi, seed=0):
    """Stereo/mono noise band-limited via FFT; returns 1-D array normalized ~0.5 RMS/peak."""
    r = np.random.default_rng(seed)
    x = r.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    # smooth band mask
    mask = 1.0 / (1.0 + (lo / np.maximum(f, 1e-3)) ** 8) / (1.0 + (f / hi) ** 8)
    y = np.fft.irfft(X * mask, n)
    pk = np.max(np.abs(y)) or 1.0
    return y / pk

# ---------------- chord map ----------------
# A minor / F / C / G; resolves to C major at the brand reveal.
PROG = [
    (0.0, 4.8, 45, [57, 60, 64, 67, 71]),     # Am9
    (4.8, 9.6, 41, [53, 57, 60, 64, 67]),     # Fmaj9
    (9.6, 14.4, 36, [48, 52, 55, 59, 62]),    # Cmaj9
    (14.4, 19.2, 43, [55, 59, 62, 64, 67]),   # G6
    (19.2, 24.0, 45, [57, 60, 64, 67, 71]),   # Am9
    (24.0, 28.8, 41, [53, 57, 60, 64, 67]),   # Fmaj9
    (28.8, 33.6, 36, [48, 52, 55, 59, 62]),   # Cmaj9
    (33.6, 38.4, 43, [55, 59, 62, 64, 67]),   # G6
    (38.4, 43.2, 45, [57, 60, 64, 67, 71]),   # Am9
    (43.2, 48.0, 41, [53, 57, 60, 64, 67]),   # Fmaj9
    (48.0, 52.8, 36, [48, 52, 55, 59, 62]),   # Cmaj9
    (52.8, 57.6, 43, [55, 59, 62, 64, 67]),   # G6
    (57.6, 62.4, 45, [57, 60, 64, 67, 71]),   # Am9
    (62.4, 67.2, 41, [53, 57, 60, 64, 67]),   # Fmaj9
    (67.2, 72.0, 36, [48, 52, 55, 59, 62]),   # Cmaj9
    (72.0, 76.8, 43, [55, 59, 62, 64, 67]),   # G6
    (76.8, 81.6, 45, [57, 60, 64, 67, 71]),   # Am9
    (81.6, 86.4, 41, [53, 57, 60, 64, 67]),   # Fmaj9
    (86.4, 91.6, 36, [48, 52, 55, 59, 64]),   # Cadd9
    (91.6, 100.0, 36, [48, 52, 55, 60, 62, 64]),  # C major (final resolve)
]

def chord_at(t):
    for a, b, root, notes in PROG:
        if a <= t < b:
            return root, notes
    return PROG[-1][2], PROG[-1][3]

# ---------------- stems ----------------
pad = np.zeros((2, N), dtype=np.float64)
bass = np.zeros((2, N), dtype=np.float64)
arp = np.zeros((2, N), dtype=np.float64)
drums = np.zeros((2, N), dtype=np.float64)
sfx = np.zeros((2, N), dtype=np.float64)

t_start = time.time()

# ---------- 1) PAD (warm detuned additive synth + airy final layer) ----------
for (a, b, root, notes) in PROG:
    seg_len = (b - a)
    fin = 0.55 if a > 0.1 else 1.1
    fout = 0.9 if b < 99.9 else 2.5
    n_over = 0.55 if b < 99.9 else 0.0
    dur = min(seg_len + n_over, DUR - a)
    n = int(dur * SR)
    tt = np.arange(n) / SR
    env = np.ones(n)
    ia = min(n, int(fin * SR)); io = min(n, int(fout * SR))
    env[:ia] = np.sin(np.linspace(0, math.pi / 2, ia)) ** 1.6
    if io:
        env[-io:] = np.cos(np.linspace(0, math.pi / 2, io)) ** 1.6
    # slow breathing
    env *= 1.0 + 0.08 * np.sin(TWO_PI * 0.14 * tt + a * 0.7)
    lvl = 0.58 if a < 12.4 else (0.70 if a < 86.4 else (0.78 if a < 91.6 else 0.92))
    left = np.zeros(n); right = np.zeros(n)
    for ni, midi in enumerate(notes):
        f = mtof(midi)
        for sd, det, amp_side in [(-1, -5.5, 0), (1, 5.5, 1)]:
            det_hz = 2 ** (det / 1200.0)
            ph0 = (ni * 1.7 + sd * 2.1 + a * 0.31) % TWO_PI
            sig = (np.sin(TWO_PI * f * det_hz * tt + ph0)
                   + 0.42 * np.sin(TWO_PI * 2 * f * det_hz * tt + ph0 * 1.3 + 0.5)
                   + 0.18 * np.sin(TWO_PI * 3 * f * det_hz * tt + ph0 * 0.7 + 1.1)
                   + 0.07 * np.sin(TWO_PI * 4 * f * det_hz * tt + ph0 * 1.9))
            sig *= 0.085 * (1.15 - 0.05 * ni)
            if sd < 0:
                left += sig
            else:
                right += sig
    # gentle high shimmer layer for the final C chord
    if a >= 91.6:
        for midi, phs in [(72, 0.2), (76, 1.4), (79, 2.7)]:
            f = mtof(midi)
            sh = 0.035 * (1 + 0.35 * np.sin(TWO_PI * 0.23 * tt + phs)) * np.sin(TWO_PI * f * tt + phs)
            left += sh * 0.8; right += sh
    left *= env * lvl
    right *= env * lvl
    add_stereo(pad, a, left, right, 1.0)

# pad section envelope
tgrid = np.arange(N) / SR
padenv = np.interp(tgrid, [0, 0.25, 1.3, 12.4, 23.2, 34.0, 47.5, 60.0, 72.5, 86.5, 100.0],
                        [0.0, 0.0, 0.85, 0.9, 1.0, 1.0, 1.0, 1.0, 1.04, 1.08, 1.0])
pad *= padenv

# ---------- 2) BASS ----------
def bass_note(freq, dur=0.30, amp=0.5):
    n = int((dur + 0.08) * SR)
    tt = np.arange(n) / SR
    env = (1 - np.exp(-tt * 260.0)) * np.exp(-tt * 2.4)
    env *= fade_env(n, 0.004, 0.06)
    w = TWO_PI * freq * tt
    sig = (np.sin(w) + 0.42 * np.sin(2 * w + 0.2) + 0.22 * np.sin(3 * w + 0.7)
           + 0.10 * np.sin(4 * w + 1.1))
    # sub octave for body
    sig += 0.32 * np.sin(0.5 * w)
    return sig * env * amp

def arp_note(freq, dur=0.22, amp=0.5):
    n = int((dur + 0.10) * SR)
    tt = np.arange(n) / SR
    env = (1 - np.exp(-tt * 480.0)) * np.exp(-tt * 11.0)
    env *= fade_env(n, 0.002, 0.05)
    w = TWO_PI * freq * tt
    sig = np.sin(w) + 0.36 * np.sin(2 * w + 0.4) + 0.16 * np.sin(3 * w + 0.9) + 0.07 * np.sin(4 * w + 1.2)
    return sig * env * amp

BASS_PAT = [0, 0, 12, 0, 7, 0, 12, 7]
for bi in range(int(math.ceil(DUR / BAR)) + 1):
    b0 = bi * BAR
    for si in range(8):
        t = b0 + si * (STEP * 2)
        if t < 4.8 or t >= 92.6:
            continue
        root, _ = chord_at(t)
        semi = BASS_PAT[si]
        f = mtof(root + semi)
        if t < 12.4:
            # sparse gentle bass in intro
            if si % 2 != 0:
                continue
            amp = 0.34 * min(1.0, (t - 4.8) / 4.0 + 0.35)
        elif t < 23.2:
            amp = 0.46
        elif t < 86.5:
            amp = 0.52 if si in (0, 4) else 0.42
        else:
            amp = 0.40 * (1.0 - 0.35 * min(1.0, (t - 86.5) / 5.5))
        sig = bass_note(f, 0.27 if t < 86.5 else 0.48, amp)
        add(bass, t, sig, 1.0, 0.0)

# final sustained bass note under the resolved C chord
sig = bass_note(mtof(36), 4.0, 0.34)
# stretch envelope for a long note: regenerate softer sustained version
def sustained_bass(freq, dur, amp):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    env = (1 - np.exp(-tt * 8.0)) * (0.80 + 0.20 * np.exp(-tt * 0.6))
    env *= fade_env(n, 0.08, 1.8)
    w = TWO_PI * freq * tt
    sig = np.sin(w) + 0.3 * np.sin(2 * w) + 0.12 * np.sin(3 * w) + 0.28 * np.sin(0.5 * w)
    return sig * env * amp
add(bass, 92.3, sustained_bass(mtof(36), 7.0, 0.28), 1.0, 0.0)

# ---------- 3) ARP ----------
ARP_PAT = [0, 1, 2, 3, 4, 3, 2, 1, 0, 2, 1, 3, 4, 2, 3, 1]
for si in range(int(DUR / STEP) + 1):
    t = si * STEP
    if t < 1.2 or t >= 92.4:
        continue
    root, notes = chord_at(t)
    idx = si % 16
    if t < 6.0:
        if si % 8 != 0:
            continue
        amp = 0.10
    elif t < 12.4:
        if si % 4 != 0:
            continue
        amp = 0.14 + 0.10 * (t - 6.0) / 6.4
    elif t < 23.2:
        if si % 2 != 0:
            continue
        amp = 0.20
    elif t < 86.5:
        amp = 0.17 + (0.05 if idx in (0, 4, 8, 12) else 0.0)
    else:
        if si % 2 != 0:
            continue
        amp = 0.18 * max(0.0, 1.0 - (t - 86.5) / 6.0)
    nidx = ARP_PAT[idx] % len(notes)
    midi = notes[nidx] + 12
    if idx in (4, 12) and t > 34.0 and t < 86.5:
        midi += 12
    sig = arp_note(mtof(midi), 0.15, amp)
    pan = -0.42 if si % 2 == 0 else 0.42
    add(arp, t, sig, 1.0, pan)

# ping-pong dotted echoes
def shift_stereo(src, seconds):
    d = int(seconds * SR)
    out = np.zeros_like(src)
    out[:, d:] = src[:, :-d]
    return out
echo1 = shift_stereo(arp[::-1], 0.45) * 0.30
echo2 = shift_stereo(arp, 0.90) * 0.13
arp_mix = arp + echo1 + echo2

# final C-major bells
bell_notes = [(92.05, 72, 0.30), (92.05, 76, 0.24), (92.05, 79, 0.22), (92.05, 84, 0.16),
              (93.4, 76, 0.12), (94.8, 79, 0.11), (96.2, 84, 0.10), (97.6, 79, 0.08)]
def bell(freq, dur=2.6, amp=0.2):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    env = (1 - np.exp(-tt * 600.0)) * np.exp(-tt * 2.6)
    env *= fade_env(n, 0.002, 0.5)
    w = TWO_PI * freq * tt
    sig = np.sin(w) + 0.32 * np.sin(2.01 * w) + 0.12 * np.sin(3.02 * w) + 0.06 * np.sin(4.7 * w)
    return sig * env * amp
for (bt, bm, ba) in bell_notes:
    add(sfx, bt, bell(mtof(bm), 2.8, ba), 1.0, (-0.25 if bm % 2 == 0 else 0.25))

# ---------- 4) DRUMS ----------
def kick(amp=0.8):
    n = int(0.46 * SR)
    tt = np.arange(n) / SR
    f = 48.0 + 112.0 * np.exp(-tt * 32.0)
    phase = TWO_PI * np.cumsum(f) / SR
    env = np.exp(-tt * 7.2)
    sig = np.sin(phase) * env
    # soft click
    cl = band_noise(int(0.012 * SR), 1200, 4500, 11) * np.exp(-np.arange(int(0.012 * SR)) / SR * 600.0)
    sig[:len(cl)] += cl * 0.32
    return sig * amp * fade_env(n, 0.001, 0.08)

def snare(amp=0.5, seed=1):
    n = int(0.26 * SR)
    tt = np.arange(n) / SR
    env = np.exp(-tt * 18.0)
    body = np.sin(TWO_PI * 182.0 * tt) * np.exp(-tt * 24.0) * 0.55
    nz = band_noise(n, 900, 5600, seed) * env
    return (body + nz * 0.55) * amp * fade_env(n, 0.001, 0.05)

def hats_closed(amp=0.14, seed=2):
    n = int(0.075 * SR)
    tt = np.arange(n) / SR
    env = np.exp(-tt * 70.0)
    nz = band_noise(n, 6500, 14500, seed)
    return nz * env * amp

def hat_open(amp=0.18, seed=3):
    n = int(0.20 * SR)
    tt = np.arange(n) / SR
    env = np.exp(-tt * 18.0)
    nz = band_noise(n, 6000, 14000, seed)
    return nz * env * amp

def clap(amp=0.25, seed=4):
    n = int(0.22 * SR)
    tt = np.arange(n) / SR
    env = np.exp(-tt * 22.0)
    nz = band_noise(n, 1000, 4200, seed)
    # double-hit flam
    return nz * env * amp * fade_env(n, 0.002, 0.06)

K = kick(); SN = snare(); CL = clap(); HC = hats_closed(); HO = hat_open()
# deterministic variations of noise hits
SN2 = snare(0.8, 21); CL2 = clap(0.8, 22); HC2 = hats_closed(0.8, 23); HO2 = hat_open(0.8, 24)

def kick_at(t, amp):
    add(drums, t, K, amp, 0.0)
def snare_at(t, amp):
    add(drums, t, SN, amp, -0.08); add(drums, t + 0.002, CL, amp * 0.62, 0.10)
def hat_c_at(t, amp):
    add(drums, t, HC, amp, 0.16 if (int(round(t / STEP)) % 2 == 0) else -0.16)
def hat_o_at(t, amp):
    add(drums, t, HO, amp, -0.22 if (int(round(t / STEP)) % 4 == 0) else 0.22)

for bi in range(int(math.ceil(DUR / BAR)) + 1):
    b0 = bi * BAR
    for s in range(16):
        t = b0 + s * STEP
        if t < 12.3 or t >= 92.4:
            continue
        # kick
        if t < 23.2:
            if s in (0, 8):
                kick_at(t, 0.42)
        elif t < 86.5:
            if s in (0, 4, 8, 12):
                kick_at(t, 0.72 if s in (0, 8) else 0.64)
        else:
            if t < 92.0 and s in (0, 8):
                kick_at(t, 0.32)
        # snare + clap
        if 23.2 <= t < 86.5 and s in (4, 12):
            snare_at(t, 0.46 if s == 4 else 0.42)
        # hats
        if 12.3 <= t < 86.5:
            if s % 4 == 2:
                hat_o_at(t, 0.24 if t >= 23.2 else 0.15)
            else:
                accent = 0.16 if s % 2 == 0 else 0.09
                hat_c_at(t, accent if t >= 23.2 else accent * 0.7)
        elif 86.5 <= t < 92.0 and s % 4 == 2:
            hat_c_at(t, 0.10)
        # little glitch tick on 3,7,11,15 at peak energy
        if 34.0 <= t < 86.5 and s in (3, 7, 11, 15) and bi % 2 == 0:
            add(drums, t, band_noise(int(0.03 * SR), 2500, 6000, 40 + s) * np.exp(-np.arange(int(0.03 * SR)) / SR * 120.0), 0.10, 0.0)

# ---------- 5) SFX ----------
def tick(freq=1800, dur=0.035, amp=0.2, seed=0):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    env = np.exp(-tt * 85.0)
    sig = np.sin(TWO_PI * freq * tt) + 0.40 * band_noise(n, 1500, 5500, seed + 5)
    return sig * env * amp

def chime(freqs, dur=0.9, amp=0.2, spacing=0.0):
    n = int((dur + spacing * max(0, len(freqs) - 1)) * SR)
    out = np.zeros(n)
    for i, fr in enumerate(freqs):
        nf = int(dur * SR)
        tt = np.arange(nf) / SR
        env = (1 - np.exp(-tt * 500.0)) * np.exp(-tt * 4.5) * fade_env(nf, 0.002, 0.2)
        w = TWO_PI * fr * tt
        sig = (np.sin(w) + 0.30 * np.sin(2.0 * w) + 0.12 * np.sin(3.0 * w)) * env * amp
        i0 = int(i * spacing * SR)
        out[i0:i0 + nf] += sig
    return out

def whoosh(t_peak, dur=0.8, amp=0.25, seed=31, pan_from=-0.6, pan_to=0.6, f_center=2600):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.linspace(0, math.pi, n)) ** 2
    # sweep noise via 3 overlapping bands crossfaded
    nz_lo = band_noise(n, max(200, f_center * 0.45), f_center * 0.95, seed)
    nz_hi = band_noise(n, f_center * 0.95, min(16000, f_center * 2.1), seed + 1)
    sweep_pos = t / dur
    nz = nz_lo * (1 - sweep_pos) + nz_hi * sweep_pos
    chirp_f = 220.0 + 480.0 * sweep_pos
    chirp = 0.30 * np.sin(TWO_PI * np.cumsum(chirp_f) / SR + 0.3)
    mono = (nz * 0.9 + chirp) * env * amp
    pan_t = np.linspace(pan_from, pan_to, n)
    a = (pan_t + 1.0) * math.pi / 4.0
    L = mono * np.cos(a) * 1.414
    R = mono * np.sin(a) * 1.414
    start = t_peak - dur * 0.62
    add_stereo(sfx, start, L, R, 1.0)

def impact(t, amp=0.45, seed=51):
    # low boom + short air punch
    n = int(0.85 * SR)
    tt = np.arange(n) / SR
    f = 44.0 + 84.0 * np.exp(-tt * 16.0)
    phase = TWO_PI * np.cumsum(f) / SR
    boom = np.sin(phase) * np.exp(-tt * 4.2) * fade_env(n, 0.004, 0.3)
    punch = band_noise(int(0.12 * SR), 400, 3200, seed) * np.exp(-np.arange(int(0.12 * SR)) / SR * 34.0)
    sig = boom * amp
    add(sfx, t, sig, 1.0, 0.0)
    add(sfx, t, punch, amp * 0.30, 0.0)

def riser(t_end, dur=1.1, amp=0.16, seed=61, f0=260, f1=1900):
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = t / dur
    env = np.sin(np.minimum(1.0, u * 1.0) * math.pi / 2.0) ** 2
    env *= np.minimum(1.0, (dur - t) / 0.08)
    f = f0 * (f1 / f0) ** u
    sig = 0.55 * np.sin(TWO_PI * np.cumsum(f) / SR)
    nz = band_noise(n, 1200, 8000, seed) * (0.35 + 0.65 * u)
    out = (sig + nz * 0.55) * env * amp
    add(sfx, t_end - dur, out, 1.0, 0.0)

# --- transitions: whoosh + impact (optional riser) ---
for i, b in enumerate(BOUNDS[1:-1], start=1):
    if b < 0.1:
        continue
    riser(b, 0.85, 0.11, seed=60 + i, f0=240, f1=1500 + i * 90)
    whoosh(b + 0.06, 0.82, 0.22, seed=30 + i, pan_from=-0.55, pan_to=0.55)
    impact(b, 0.36 if i == 1 else (0.42 if i == 3 else 0.32), seed=50 + i)
# opening soft intro whoosh
whoosh(0.55, 0.95, 0.16, seed=99, pan_from=-0.3, pan_to=0.3, f_center=1800)
impact(0.05, 0.20, seed=98)

# --- chat typing clicks + reply chirps ---
def typing_clicks(in_a, in_b, gain=0.12, step=0.072, seed_base=100):
    r = np.random.default_rng(seed_base)
    t = in_a
    k = 0
    while t < in_b:
        fr = 1500 + r.uniform(-260, 320)
        g = gain * r.uniform(0.65, 1.15)
        add(sfx, t, tick(fr, 0.03, g, seed_base + k), 1.0, r.uniform(-0.2, 0.2))
        t += step * r.uniform(0.8, 1.25)
        k += 1
for a, b, s in [(1.30, 2.45, 100), (3.80, 5.20, 140), (7.50, 9.20, 180)]:
    typing_clicks(a, b, 0.105, 0.066, s)
for t, freqs in [(2.75, [659.25, 987.77]), (5.55, [783.99, 1046.5]), (9.65, [880.0, 1318.5])]:
    add(sfx, t, chime(freqs, 0.55, 0.12, spacing=0.085), 1.0, 0.05)

# --- command line typing ticks (quiet) ---
for a, b, s in [(19.16, 19.94, 230), (34.36, 35.05, 250), (47.86, 49.25, 270),
                (60.16, 61.55, 290), (66.56, 67.08, 310)]:
    typing_clicks(a, b, 0.055, 0.085, s)

# --- scene 3: search scan + lock chime ---
def scan_sweep(t0, dur, amp=0.14):
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = t / dur
    env = np.sin(math.pi * u) ** 1.6
    f = 280.0 * (3.0 ** np.sin(math.pi * u))
    sig = np.sin(TWO_PI * np.cumsum(f) / SR) * 0.5
    # slight tremolo
    sig *= 0.72 + 0.28 * np.sin(TWO_PI * 7.5 * t)
    nz = band_noise(n, 900, 4800, 301) * (0.25 + 0.4 * np.sin(math.pi * u) ** 2)
    add(sfx, t0, (sig + nz * 0.55) * env * amp, 1.0, 0.0)
scan_sweep(37.45, 2.6, 0.14)
add(sfx, 40.05, tick(1320, 0.05, 0.14, 302), 1.0, 0.1)
add(sfx, 41.4, chime([880.0, 1318.5], 0.8, 0.17, spacing=0.07), 1.0, 0.0)
add(sfx, 41.4, tick(1700, 0.04, 0.13, 303), 1.0, 0.15)

# --- scene 4: build layer ticks + completion ---
layer_t = [50.0, 50.72, 51.44, 52.16, 52.88]
layer_m = [72, 74, 76, 79, 83]
for lt, lm in zip(layer_t, layer_m):
    add(sfx, lt, arp_note(mtof(lm + 12), 0.25, 0.20), 1.0, -0.2 if lm % 2 == 0 else 0.2)
    add(sfx, lt, tick(2100, 0.025, 0.10, 340 + lm), 1.0, 0.0)
add(sfx, 53.9, chime([783.99, 1046.5, 1318.5], 1.1, 0.16, spacing=0.06), 1.0, 0.0)
add(sfx, 53.9, tick(1900, 0.05, 0.11, 351), 1.0, 0.1)

# --- scene 5: import hit, count-up tick, search hit ---
add(sfx, 61.68, chime([659.25, 987.77], 0.65, 0.13, spacing=0.07), 1.0, 0.0)
r5 = np.random.default_rng(410)
tt = 62.25
k = 0
while tt < 64.1:
    u = (tt - 62.25) / 1.85
    fr = 900.0 * (1.8 ** u)
    add(sfx, tt, tick(fr, 0.025, 0.075 + 0.03 * u, 420 + k), 1.0, -0.25 + 0.5 * u)
    tt += 0.115 - 0.035 * u
    k += 1
add(sfx, 64.12, chime([1046.5, 1318.5, 1568.0], 1.2, 0.18, spacing=0.055), 1.0, 0.0)
add(sfx, 67.44, chime([987.77, 1318.5, 1760.0], 1.0, 0.16, spacing=0.07), 1.0, 0.0)
add(sfx, 67.44, tick(2050, 0.04, 0.10, 430), 1.0, 0.12)

# --- scene 6: flywheel node pings ---
for nt, nm in zip([74.8, 76.2, 77.6, 79.0], [72, 74, 76, 79]):
    add(sfx, nt, chime([mtof(nm), mtof(nm + 7)], 0.7, 0.11, spacing=0.06), 1.0, 0.0)
    add(sfx, nt, tick(2300, 0.03, 0.08, 450 + nm), 1.0, 0.18 if nm % 2 else -0.18)

# --- scene 7: brand riser + logo swell + final shimmer ---
whoosh(92.05, 0.9, 0.20, seed=510, pan_from=-0.35, pan_to=0.35, f_center=2300)
impact(92.05, 0.46, seed=511)
add(sfx, 92.05, chime([523.25, 659.25, 783.99, 1046.5], 2.4, 0.17, spacing=0.04), 1.0, 0.0)
add(sfx, 99.1, chime([1046.5, 1318.5], 1.8, 0.06, spacing=0.1), 1.0, 0.0)

# ---------- sidechain pump on pad + bass + arp during drum sections ----------
ph = (tgrid % BEAT) / BEAT
duck_curve = 1.0 - 0.14 * np.exp(-ph / 0.16)
duck_gate = np.interp(tgrid, [0, 12.0, 12.6, 91.6, 92.6, 100.0], [0, 0, 1, 1, 0, 0])
duck = 1.0 - (1.0 - duck_curve) * duck_gate
pad *= duck
bass *= (1.0 - 0.55 * (1.0 - duck_curve) * duck_gate)
arp_mix *= (1.0 - 0.35 * (1.0 - duck_curve) * duck_gate)

# ---------- mix ----------
def stem_rms(name, arr):
    print(f'[stem] {name:8s} rms={np.sqrt(np.mean(arr ** 2)):.4f} peak={np.max(np.abs(arr)):.3f}')
stem_rms('pad', pad); stem_rms('bass', bass); stem_rms('arp', arp_mix); stem_rms('drums', drums); stem_rms('sfx', sfx)
mix = np.zeros((2, N), dtype=np.float64)
mix += pad * 1.00
mix += bass * 0.50
mix += arp_mix * 1.05
mix += drums * 1.25
mix += sfx * 1.75

# global fades
master_env = np.ones(N)
fi = int(0.25 * SR); fo = int(2.8 * SR)
master_env[:fi] = np.linspace(0, 1, fi) ** 1.2
master_env[-fo:] = np.cos(np.linspace(0, math.pi / 2, fo)) ** 1.4
mix *= master_env

# gentle stereo width & high-pass (remove DC / sub rumble below 28 Hz)
X = np.fft.rfft(mix, axis=1)
freqs = np.fft.rfftfreq(N, 1.0 / SR)
hp = 1.0 / np.sqrt(1.0 + (28.0 / np.maximum(freqs, 1e-3)) ** 6)
mix = np.fft.irfft(X * hp[None, :], n=N, axis=1)

peak = np.max(np.abs(mix))
rms = np.sqrt(np.mean(mix ** 2))
print(f'[synth] peak={peak:.3f} rms={rms:.4f} crest={20*math.log10(peak/max(rms,1e-9)):.1f}dB  ({time.time()-t_start:.1f}s)')
# premaster headroom: leave ~1.5 dB for the loudness pass
mix *= 0.84 / max(peak, 1e-9)
peak = np.max(np.abs(mix)); rms = np.sqrt(np.mean(mix ** 2))
print(f'[premaster] peak={peak:.3f} rms={rms:.4f}')

# write raw PCM WAV (32-bit int, standard PCM tag so ffmpeg decodes correctly)
import wave
def write_wav(path, data, sampwidth=4):
    # data shape (2,N) float in [-1,1]
    d = np.clip(data.T, -1.0, 1.0)
    if sampwidth == 4:
        raw = np.round(d * (2**31 - 1)).astype('<i4').tobytes()
    elif sampwidth == 3:
        i = np.round(d * (2**23 - 1)).astype('<i4')
        raw = i.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    else:
        raw = np.round(d * 32767).astype('<i2').tobytes()
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(sampwidth)
        w.setframerate(SR)
        w.writeframes(raw)

raw_path = os.path.join(OUT, 'asset_engine_score_raw.wav')
write_wav(raw_path, mix, 4)
print('[raw]', raw_path, os.path.getsize(raw_path))

# ---------- bus compression + limiting, then linear loudness trim ----------
comp_path = os.path.join(OUT, 'asset_engine_score_comp.wav')
comp_chain = ('acompressor=threshold=0.08:ratio=2.8:attack=12:release=140:makeup=1.5,'
              'alimiter=limit=0.89:attack=4:release=70:asc=0:level=false,volume=4.7dB')
p0 = subprocess.run([FFMPEG, '-y', '-hide_banner', '-nostats', '-i', raw_path,
                     '-af', comp_chain, '-ar', str(SR), '-ac', '2', '-c:a', 'pcm_s24le', comp_path],
                    capture_output=True, text=True)
if p0.returncode != 0:
    print(p0.stderr[-1500:])
    raise SystemExit('compressor pass failed')

final_path = os.path.join(OUT, 'asset_engine_score.wav')
target_I = -15.5
target_TP = -1.2
target_LRA = 9.0
p1 = subprocess.run([FFMPEG, '-hide_banner', '-nostats', '-i', comp_path,
                     '-af', f'loudnorm=I={target_I}:TP={target_TP}:LRA={target_LRA}:print_format=json',
                     '-f', 'null', '-'], capture_output=True, text=True)
m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', p1.stderr, re.S)
if not m:
    print(p1.stderr[-1200:])
    raise SystemExit('loudnorm pass 1 failed')
info = json.loads(m.group(0))
print('[loudnorm 1]', {k: info[k] for k in ('input_i', 'input_tp', 'input_lra', 'input_thresh')})
flt = (f'loudnorm=I={target_I}:TP={target_TP}:LRA={target_LRA}'
       f':measured_I={info["input_i"]}:measured_TP={info["input_tp"]}'
       f':measured_LRA={info["input_lra"]}:measured_thresh={info["input_thresh"]}'
       f':offset={info["target_offset"]}:linear=true:print_format=summary')
p2 = subprocess.run([FFMPEG, '-y', '-hide_banner', '-nostats', '-i', comp_path,
                     '-af', flt, '-ar', str(SR), '-ac', '2', '-c:a', 'pcm_s24le', final_path],
                    capture_output=True, text=True)
if p2.returncode != 0:
    print(p2.stderr[-1500:])
    raise SystemExit('loudnorm pass 2 failed')
try:
    os.remove(comp_path)
except OSError:
    pass
print('[final]', final_path, os.path.getsize(final_path))
print('\n'.join([l for l in p2.stderr.splitlines() if 'Normalization' in l or 'Output Integrated' in l or 'Output True Peak' in l][-6:]))

# ---------- QA spectrogram ----------
def make_spec(path):
    mono = mix.mean(axis=0)
    nwin = 4096; hop = 2048
    nseg = (len(mono) - nwin) // hop
    win = np.hanning(nwin)
    frames = np.empty((nwin // 2 + 1, nseg), dtype=np.float32)
    for i in range(nseg):
        seg = mono[i * hop:i * hop + nwin] * win
        frames[:, i] = np.abs(np.fft.rfft(seg))[:nwin // 2 + 1]
    db = 20 * np.log10(frames + 1e-5)
    db -= db.max()
    db = np.clip((db + 90) / 90, 0, 1)
    # limit to 0-12 kHz for readability
    f = np.fft.rfftfreq(nwin, 1.0 / SR)
    sel = f <= 12000
    db = db[sel]
    # resize image
    height, width = 400, 1200
    img = Image.fromarray((db[::-1] * 255).astype(np.uint8)).resize((width, height), Image.BILINEAR)
    im = Image.merge('RGB', (img, img.point(lambda v: int(v * 0.75)), img.point(lambda v: int(v * 0.95))))
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    for b in BOUNDS:
        x = int(b / DUR * width)
        d.line([(x, 0), (x, height)], fill=(255, 100, 80), width=1)
    im.save(path)
make_spec(os.path.join(OUT, 'spectrogram.png'))
print('[spectrogram]', os.path.join(OUT, 'spectrogram.png'))
