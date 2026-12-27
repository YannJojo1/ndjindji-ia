"""Montage, étalonnage, titres et mixage du film (45 s, 25 i/s).

Usage : montage.py --images DIR --audio DIR --voix VOIX.wav --logo LOGO.jpg
        --police JOST300.ttf --sortie FILM.mp4 [--larg 1080] [--mention TEXTE]
Une image manquante est remplacée par la précédente (animatique 1 image sur 2).
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS, NB = 25, 1125
ap = argparse.ArgumentParser()
for k in ('images', 'audio', 'voix', 'logo', 'police', 'sortie'):
    ap.add_argument('--' + k, required=True)
ap.add_argument('--larg', type=int, default=1080)
ap.add_argument('--mention', default='')
A = ap.parse_args()
W, H = A.larg, A.larg * 16 // 9
rng = np.random.default_rng(7)


def lisse(x, a, b):
    x = min(max((x - a) / (b - a), 0), 1)
    return x * x * (3 - 2 * x)


# Logo officiel : seule la couleur change (blanc), la forme vient du fichier.
g = 255 - np.asarray(Image.open(A.logo).convert('L'), float)
g = np.clip((g - 12) / (g.max() - 12), 0, 1)
ys, xs = np.where(g > .1)
g = Image.fromarray((g[ys.min():ys.max() + 1, xs.min():xs.max() + 1] * 255).astype('uint8'))
lw = int(W * .46)
logo = g.resize((lw, round(g.height * lw / g.width)), Image.LANCZOS)


def texte(t, corps, espace):
    f = ImageFont.truetype(A.police, corps)
    w = sum(f.getlength(c) for c in t) + espace * (len(t) - 1)
    im = Image.new('L', (int(w) + 8, corps * 2))
    d, x = ImageDraw.Draw(im), 2.
    for c in t:
        d.text((x, corps * .3), c, font=f, fill=255)
        x += f.getlength(c) + espace
    return im


titre = texte('THE ART OF FORCE', round(W * .031), W * .0125)
mention = texte(A.mention, round(W * .02), W * .002) if A.mention else None


def pose(base, masque, y, op, coul):
    m = np.zeros((H, W, 1), np.float32)
    a = np.asarray(masque, np.float32) / 255
    x0, y0 = (W - a.shape[1]) // 2, int(y)
    m[y0:y0 + a.shape[0], x0:x0 + a.shape[1], 0] = a * op
    return base * (1 - m) + np.array(coul, np.float32) * m


yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
vign = 1 - .30 * np.clip(np.hypot((xx / W - .5) * 1.1, (yy / H - .5) * 1.25) - .25, 0, 1)[..., None]
grain = [rng.normal(0, 1.5, (H, W, 1)).astype(np.float32) for _ in range(8)]


# Plans (s) où l'horizon de l'eau se devine dans le noir (3/255) : pied de
# courbe adouci pour retrouver un noir plein, sans toucher aux reflets.
NOIR_PLEIN = [(0, 3), (10, 13), (16, 19), (19, 22), (25, 28)]


def etalonner(im, t):
    x = np.asarray(im, np.float32)
    if any(a <= t < b for a, b in NOIR_PLEIN):
        x = np.maximum(x - 5.5 * np.exp(-x / 14), 0)
    # halo : seulement les hautes lumières, à faible dose
    p = im.resize((W // 4, H // 4), Image.BILINEAR)
    h = np.clip(np.asarray(p, np.float32) - 165, 0, 90) * 1.6
    h = Image.fromarray(h.astype('uint8')).filter(ImageFilter.GaussianBlur(W * .009))
    h = np.asarray(h.resize((W, H), Image.BICUBIC), np.float32)
    x = 255 - (255 - x) * (255 - h * .42) / 255
    lum = x.mean(2, keepdims=True) / 255          # ombres froides, hautes chaudes
    x = x * (1 + np.array([.025, .0, -.03], np.float32) * lum
             + np.array([-.02, 0, .03], np.float32) * (1 - lum))
    return x * vign


mix = f"""[0]aformat=sample_rates=48000:channel_layouts=stereo,volume=1.0[m];
[1]aformat=sample_rates=48000:channel_layouts=stereo,volume=1.25[e];
[2]aformat=sample_rates=48000:channel_layouts=stereo,asplit[v][k];
[m][e]amix=2:normalize=0[f];
[f][k]sidechaincompress=threshold=0.02:ratio=5:attack=60:release=650:makeup=1[d];
[d][v]amix=2:normalize=0,volume=1.6,alimiter=limit=0.84:level=0,atrim=0:45[a]"""
cmd = ['ffmpeg', '-y', '-v', 'error', '-i', f'{A.audio}/musique.wav', '-i', f'{A.audio}/effets.wav',
       '-i', A.voix, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
       '-filter_complex', mix, '-map', '3:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'veryfast',
       '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-t', '45',
       '-movflags', '+faststart', A.sortie]
ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
noir = np.zeros((H, W, 3), np.float32)
cour, cle, manq = noir, None, 0
for i in range(NB):
    t = i / FPS
    if t < 41:
        f = f'{A.images}/{i:04d}.png'
        if os.path.exists(f):
            im = Image.open(f).convert('RGB')
            if im.size != (W, H):
                im = im.resize((W, H), Image.LANCZOS)
            cour = etalonner(im, t)
        else:
            manq += 1
        x = cour * lisse(t, 0, .6)
        x = x * (1 - lisse(t, 40.4, 40.96))
        if mention and 28 <= t < 37:
            x = pose(x, mention, H * .93, .55, (255, 255, 255))
    else:
        x = noir
        o = 1 - lisse(t, 43.4, 44)
        x = pose(x, logo, H * .455 - logo.height / 2, lisse(t, 41, 41.7) * o, (244, 243, 240))
        x = pose(x, titre, H * .455 + logo.height * .5 + W * .055, lisse(t, 41.7, 42.4) * o, (214, 184, 134))
    if t < 44:
        x = x + grain[i % 8] * (.4 if t > 41 else 1)
    ff.stdin.write(np.clip(x, 0, 255).astype('uint8').tobytes())
ff.stdin.close()
print('images absentes remplacées :', manq, '| ffmpeg', ff.wait())
sys.exit(ff.returncode)
