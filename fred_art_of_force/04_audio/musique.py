"""Musique et effets originaux, 45 s, 60 BPM, ré mineur. Tout est synthétisé.
Usage : musique.py DOSSIER  ->  musique.wav, effets.wav (48 kHz, stéréo)"""
import os
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

SR, DUR = 48000, 45
N = SR * DUR
T = np.arange(N) / SR
rng = np.random.default_rng(1936)


def filt(x, f, kind='low', o=2):
    return sosfilt(butter(o, f, kind, fs=SR, output='sos'), x)


def env(pts, n=N):
    x, y = zip(*pts)
    return np.interp(np.arange(n) / SR, x, y)


def place(buf, t, mono, gain=1., pan=0.):
    i = int(t * SR)
    m = mono[:max(0, N - i)]
    a = (pan + 1) * np.pi / 4
    buf[i:i + len(m), 0] += m * gain * np.cos(a) * 1.414
    buf[i:i + len(m), 1] += m * gain * np.sin(a) * 1.414


def corde(f, t0, t1, att=1.4, rel=1.8):
    """Pupitre : 7 voix désaccordées, attaque lente, archet légèrement bruité."""
    n = int((t1 - t0 + rel) * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for v in range(7):
        d = f * 2 ** (rng.normal(0, 5) / 1200)
        vib = .0022 * np.sin(2 * np.pi * rng.uniform(4.6, 5.6) * t + rng.uniform(0, 6)) \
            * np.clip(t / 2, 0, 1)
        ph = 2 * np.pi * np.cumsum(d * (1 + vib)) / SR + rng.uniform(0, 6)
        w = sum(np.sin(k * ph) / k ** 1.25 for k in range(1, 13) if k * f < 9000)
        p = rng.uniform(.2, .8)
        out[:, 0] += w * np.sqrt(1 - p)
        out[:, 1] += w * np.sqrt(p)
    e = np.clip(t / att, 0, 1) ** 1.6 * np.clip((t1 - t0 + rel - t) / rel, 0, 1) ** 1.5
    return out * e[:, None] / 7


def cloche(f, d=4., br=1.):
    t = np.arange(int(d * SR)) / SR
    return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * k / br) for r, a, k in
               ((1, 1, 1.3), (2.004, .5, 2), (2.76, .35, 3), (5.4, .2, 5), (8.9, .08, 8)))


def impact(f=46, d=3.5, metal=.25):
    t = np.arange(int(d * SR)) / SR
    b = np.sin(2 * np.pi * (f * t + 14 * (1 - np.exp(-t * 18)) / 18)) * np.exp(-t * 1.8)
    m = sum(np.sin(2 * np.pi * r * t + r) * np.exp(-t * k) for r, k in
            ((523, 4), (811, 5), (1387, 7), (2210, 9), (3490, 12)))
    return b + metal * m * .25


def souffle(d, lo, hi, forme):
    n = int(d * SR)
    x = filt(filt(rng.normal(0, 1, n), hi), lo, 'high')
    x /= np.abs(x).max()
    return x * env(forme, n)


def reverb(x, d=3.2, mix=.3):
    n = int(d * SR)
    t = np.arange(n) / SR
    out = x.copy() * (1 - mix * .4)
    for c in (0, 1):
        ir = filt(rng.normal(0, 1, n) * np.exp(-t * 6.9 / d), 5200)
        ir = filt(ir, 160, 'high')
        ir /= np.sqrt((ir ** 2).sum())
        out[:, c] += mix * fftconvolve(x[:, c], ir)[:N]
    return out


hz = lambda m: 440 * 2 ** ((m - 69) / 12)
mus, sfx = np.zeros((N, 2)), np.zeros((N, 2))

# --- musique ---------------------------------------------------------------
fin = env([(0, 0), (3, .7), (16, .8), (28, .85), (37, 1), (41, 1), (43.6, .15), (44.3, 0), (45, 0)])
drone = (np.sin(2 * np.pi * hz(26) * T) + .55 * np.sin(2 * np.pi * hz(38) * T + .4)
         + .25 * np.sin(2 * np.pi * hz(33) * T)) * (1 + .12 * np.sin(2 * np.pi * .11 * T))
mus += (drone * fin * .20)[:, None]

# accords : ré m, si b, sol m, la sus -> la, ré m (sommet), ré m final
ACC = [(3, 10, (50, 57, 62)), (10, 16, (46, 53, 62, 65)), (16, 22, (50, 57, 65, 69)),
       (22, 28, (43, 55, 62, 70)), (28, 34, (46, 53, 62, 69)), (34, 37, (45, 57, 62, 64)),
       (37, 41, (38, 50, 57, 62, 65, 74)), (41, 43, (38, 50, 57, 62))]
NIV = env([(0, .3), (7, .45), (16, .7), (27, 1.), (28, .6), (34, .75), (37, 1.35), (41, 1.2), (45, .8)])
c = np.zeros((N, 2))
for a, b, notes in ACC:
    for m in notes:
        x = corde(hz(m), a, b, 1.0 if a in (37,) else 1.6)
        i = int(a * SR)
        x = x[:N - i]
        c[i:i + len(x)] += x * (.9 if m < 50 else .6)
for k in (0, 1):
    c[:, k] = filt(c[:, k], 2600)
mus += c * NIV[:, None] * .34

# pulsation : battement grave sur le temps, contretemps feutré dès 16 s
for s in range(7, 41):
    if s in (28, 29, 30):
        continue
    t = np.arange(int(.5 * SR)) / SR
    g = .16 if s < 16 else .26 if s < 28 else .2 if s < 37 else .34
    place(mus, s, np.sin(2 * np.pi * (48 * t + 3 * (1 - np.exp(-t * 40)))) * np.exp(-t * 9), g)
    if 16 <= s < 28 or 37 <= s < 41:
        for j, off in enumerate((.25, .5, .75)):
            h = souffle(.09, 5000, 12000, [(0, 1), (.09, 0)])
            place(mus, s + off, h, .018 + .012 * (j == 1), (-.5, .5, 0)[j])
# arpège électronique feutré
for i, s in enumerate(np.arange(16, 28, .5)):
    m = (62, 69, 74, 69, 65, 74, 77, 74)[i % 8] - (0 if s < 22 else 2)
    t = np.arange(int(.9 * SR)) / SR
    place(mus, s, np.sin(2 * np.pi * hz(m) * t + .8 * np.sin(2 * np.pi * hz(m) * t))
          * np.exp(-t * 6), .035, .6 * (-1) ** i)

# --- effets, calés sur les plans --------------------------------------------
place(sfx, .3, souffle(3.2, 200, 1800, [(0, 0), (2.4, 1), (3.2, 0)]), .10, -.4)
place(sfx, 2.96, impact(40, 4, .15), .30)
place(sfx, 5.8, cloche(hz(86), 4), .045, .4)
place(sfx, 7.0, impact(55, 2, .1), .16)
for k in range(26):                               # frottement des fils du câble
    place(sfx, 7.4 + k * .1 + rng.uniform(0, .03),
          filt(cloche(rng.uniform(2600, 5200), .12, .12), 9000), .012, rng.uniform(-.7, .7))
place(sfx, 11.6, cloche(hz(81), 3), .05, -.3)     # bascule de mise au point
place(sfx, 13.0, cloche(hz(74), 5, 1.4), .10)     # le fermoir apparaît
place(sfx, 13.0, cloche(hz(81), 5, 1.4), .06, .3)
place(sfx, 16.0, impact(46, 3.5, .3), .34)
place(sfx, 19.0, souffle(2.8, 3000, 11000, [(0, 0), (1.5, 1), (2.8, 0)]), .035, -.2)
for k, m in enumerate((86, 89, 93)):              # la ligne parcourt la manille
    place(sfx, 19.7 + k * .55, cloche(hz(m), 3), .028, -.5 + .5 * k)
place(sfx, 22.0, impact(50, 2.5, .45), .22)
place(sfx, 23.4, cloche(hz(93), 3), .035, .2)
place(sfx, 25.0, souffle(3., 150, 2600, [(0, 0), (2.6, 1), (3., 0)]), .12)
place(sfx, 28.0, impact(38, 4, .05), .30)
place(sfx, 31.2, souffle(1.6, 700, 4200, [(0, 0), (.5, 1), (1.6, 0)]), .055, -.2)  # tissu
place(sfx, 32.9, cloche(hz(79), 3), .055)
place(sfx, 34.6, souffle(2.4, 300, 6000, [(0, 0), (2.36, 1), (2.4, 0)]), .13)      # montée
place(sfx, 37.0, impact(36.7, 5, .4), .55)
place(sfx, 39.5, cloche(hz(86), 4), .05, .4)
place(sfx, 41.0, cloche(hz(62), 4, 1.5), .13)     # logo
place(sfx, 41.0, cloche(hz(74), 4, 1.5), .06)

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
queue = env([(0, 1), (43.2, 1), (44.6, 0), (45, 0)])[:, None]
for nom, x, mix in (('musique', mus, .28), ('effets', sfx, .42)):
    y = reverb(x, 3.4, mix) * queue
    y = np.tanh(y * 1.1)
    wavfile.write(f'{out}/{nom}.wav', SR, (y / max(1, np.abs(y).max()) * .9 * 32767).astype('int16'))
    print(nom, 'crête', round(float(np.abs(y).max()), 2))
