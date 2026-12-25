"""Montage final : finition, fumée, transitions, paroles synchronisées, son.
usage : assemble.py DOSSIER_IMAGES audio.wav paroles.json sortie.mp4 [--w 2160] [--range 0,120] [--still 40,300]
CT_SIGN="RÉALISÉ PAR|NOM" ajoute une signature à la fin."""
import sys, os, json, math, argparse, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
from post import read, finish
cv2.setNumThreads(1)
FPS = 24; F = os.environ.get('CT_FONTS', 'fonts')
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots.py')).read()
ns = {}; exec(SRC[SRC.index('BEATS ='):SRC.index('# ---------- outils')], {'FPS': FPS}, ns); BEATS, CUTS = ns['BEATS'], ns['CUTS']
START = [round(t * FPS) for _, t in CUTS]; N = START[-1]
# réglages par plan : (fumée, zoom d'impact, dédoublement rouge)
LOOK = {'s01': (.55, 0, 0), 's02': (.25, .02, 0), 's04': (.35, .035, 0), 's05': (.25, .02, 0), 's08a': (.45, .02, 0), 's08b': (.45, .03, 0), 's09': (.2, .02, 0), 's10': (.1, .02, 1), 's11': (.5, .05, 0), 's13a': (.3, .035, 0), 's14c': (.25, .03, 0), 's15': (.4, .03, 0)}
HARD = {'s04', 's09', 's13a', 's15'}          # coupes sur l'éclair ; les autres enchaînent en filé

def noise(h, w, seed, sc):
    r = np.random.default_rng(seed); a = np.zeros((h, w), np.float32)
    for o in range(4): k = sc * 2 ** o; a += cv2.resize(r.random((int(h / w * k) + 2, k + 2), np.float32), (w, h), interpolation=cv2.INTER_CUBIC) / 2 ** o
    return np.clip((a / 1.875 - .32) * 2.2, 0, 1)
_n = {}
def fog(im, T, amt, seed):
    """Voile de fumée éclairé par les lumières de l'image elle-même."""
    h, w = im.shape[:2]; hh, ww = h // 6, w // 6
    if seed not in _n: _n[seed] = noise(hh, ww * 3, seed, 9), noise(hh, ww * 3, seed + 50, 6)
    a, b = _n[seed]; x = int(T * ww * .16) % ww; y = int(ww + T * ww * .09) % ww; n = a[:, x:x + ww] * .6 + b[:, y:y + ww] * .6
    L = cv2.GaussianBlur(cv2.resize(np.minimum(im, 6), (ww, hh), interpolation=cv2.INTER_AREA), (0, 0), ww * .11); g = np.linspace(.25, 1, hh, dtype=np.float32)[:, None]
    return im + cv2.resize(L * (n * g)[..., None], (w, h), interpolation=cv2.INTER_CUBIC) * amt * .8

def dirblur(im, L, vert=False):
    L = int(L)
    return im if L < 3 else cv2.blur(im, (1, L) if vert else (L, 1), borderType=cv2.BORDER_REFLECT)
def zoom(im, z, dx=0, dy=0):
    h, w = im.shape[:2]; M = np.float32([[z, 0, w / 2 * (1 - z) + dx], [0, z, h / 2 * (1 - z) + dy]]); return cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

_f = {}
def font(w, s):
    if (w, s) not in _f: _f[w, s] = ImageFont.truetype(f'{F}/saira-extra-condensed-latin-{w}-normal.ttf', s)
    return _f[w, s]
def out(x, p=4): x = min(max(x, 0), 1); return 1 - (1 - x) ** p

def lyrics(im, T, LY):
    """im : BGR uint8 à la taille finale. Zone sûre : x 70-930, y 1090-1560 (base 1080x1920)."""
    cur = next((l for l in reversed(LY) if l['t'] <= T), None)
    if not cur or T >= cur['end']: return im
    h, w = im.shape[:2]; k = w / 1080; q = T - cur['t']; left = cur['end'] - T; rows = []; tot = 0
    for t, big in cur['rows']:
        s = (300 if big else 84); fw = 900 if big else 600
        while font(fw, int(s * k)).getlength(t) > 860 * k: s -= 2
        f = font(fw, int(s * k)); b = f.getbbox(t); acc = 0; rows.append((t, f, b, big)); tot += b[3] - b[1] + (24 if big else 20) * k
    y0 = int(1545 * k - tot); X = int(70 * k); oy = int(190 * k); A = np.zeros((h - y0 + oy, w), np.float32); red = np.zeros_like(A); y = 0
    for i, (t, f, b, big) in enumerate(rows):
        d = q - i * .07; e = out(d / .22); bh = b[3] - b[1]
        if d > -.001:
            W, H = int(b[2] - b[0]) + 8, bh + 8; L = Image.new('L', (W, H), 0); ImageDraw.Draw(L).text((4 - b[0], 4 - b[1]), t, font=f, fill=255); L = np.asarray(L, np.float32) / 255
            if big:                                          # mot clé : percute puis respire sur le tempo
                p = max([x for x in BEATS if x <= T + .001], default=0); z = 1 + .22 * (1 - e) + .018 * math.exp(-(T - p) * 9); L = cv2.resize(L, None, fx=z, fy=z, interpolation=cv2.INTER_LINEAR); L = dirblur(L, 60 * k * (1 - e)) * min(1, d / .06 + .3)
                xx, yy = X, int(oy + y - (z - 1) * bh / 2)
            else:                                            # petite ligne : volet + glissement
                c = int(W * e); L = L.copy(); L[:, c:] = 0; xx, yy = X + int(-50 * k * (1 - e)), int(oy + y)
            x0, y_ = max(xx, 0), max(yy, 0); L = L[y_ - yy:, x0 - xx:]; hh, ww = min(L.shape[0], A.shape[0] - y_), min(L.shape[1], w - x0); A[y_:y_ + hh, x0:x0 + ww] = np.maximum(A[y_:y_ + hh, x0:x0 + ww], L[:hh, :ww])
        y += bh + (24 if big else 20) * k
    e = out(q / .25); red[oy - int(34 * k):oy - int(28 * k), X:X + int(90 * k * e)] = 1
    if left < .12: g = left / .12; A = dirblur(A, 90 * k * (1 - g)) * g; red *= g
    top = y0 - oy; R = im[top:top + A.shape[0]].astype(np.float32); A = A[:R.shape[0]]; red = red[:R.shape[0]]
    sm = cv2.resize(A, None, fx=1 / 8, fy=1 / 8, interpolation=cv2.INTER_AREA); sh = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 3.2 * k), (w, R.shape[0])) * .8; R *= (1 - np.clip(sh * 1.25, 0, .85))[..., None]
    m = min(q / .15, left / .12, 1); vy = np.clip(np.minimum(np.arange(R.shape[0]) / (185 * k), (oy + tot + 330 * k - np.arange(R.shape[0])) / (330 * k)), 0, 1); vx = np.clip((1080 * k - np.arange(w)) / (260 * k), 0, 1)
    lum = R.mean(2, keepdims=True) / 255; R *= 1 - (.62 * m) * (vy * vy * (3 - 2 * vy))[:, None, None] * vx[None, :, None] * np.clip(lum * 1.6, .15, 1)      # n'assombrit que les zones claires
    g = np.clip((np.arange(R.shape[0]) - oy) / max(tot, 1), 0, 1)[:, None, None]; col = np.array([255, 252, 250], np.float32) * (1 - g) + np.array([200, 186, 174], np.float32) * g
    s = np.clip(1 - np.abs((np.arange(w)[None, :] - np.arange(R.shape[0])[:, None] * .4) / w - (q * 1.5 - .3)) * 9, 0, 1)[..., None]; col = col + (255 - col) * s       # reflet qui traverse
    R = R * (1 - A[..., None]) + col * A[..., None]; R = R * (1 - red[..., None]) + np.array([20, 22, 235], np.float32) * red[..., None]
    im[top:top + R.shape[0]] = np.clip(R, 0, 255).astype(np.uint8); return im

SIGN = os.environ.get('CT_SIGN', '')          # « petite ligne|NOM », affichée sur la carte titre
def signature(im, t):
    """Signature centrée sous le titre ; reste allumée pendant le fondu au noir."""
    if not SIGN or t < .62: return im
    h, w = im.shape[:2]; k = w / 1080; small, name = SIGN.split('|'); d = t - .62; e = out(d / .45); al = min(d / .25, 1); y0 = int(1464 * k); H = int(190 * k); A = np.zeros((H, w), np.float32); red = np.zeros_like(A)
    def line(txt, wt, s, tr_, y):
        f = font(wt, int(s * k)); W = sum(f.getlength(c) + tr_ * k for c in txt) - tr_ * k; L = Image.new('L', (w, H), 0); D = ImageDraw.Draw(L); x = (w - W) / 2
        for c in txt: D.text((x, y * k), c, font=f, fill=255, anchor='ls'); x += f.getlength(c) + tr_ * k
        return np.asarray(L, np.float32) / 255
    A = np.maximum(line(small, 600, 40, 9 + 10 * (1 - e), 58), line(name, 900, 84, 5 + 16 * (1 - e), 142)); c = w // 2; L = int(60 * k * e); red[int(162 * k):int(168 * k), c - L:c + L] = 1
    sh = cv2.GaussianBlur(cv2.resize(A, None, fx=1 / 8, fy=1 / 8, interpolation=cv2.INTER_AREA), (0, 0), 4 * k); sh = np.clip(cv2.resize(sh, (w, H)) * 2.2, 0, .8) * np.clip(np.minimum(np.arange(H), H - 1 - np.arange(H)) / (30 * k), 0, 1)[:, None]
    R = im[y0:y0 + H].astype(np.float32) * (1 - sh * al)[..., None]; s = np.clip(1 - np.abs(np.arange(w) / w - (d * 1.3 - .2)) * 9, 0, 1)[None, :, None]; col = np.array([240, 232, 226], np.float32); col = col + (255 - col) * s
    A = (A * al)[..., None]; red = (red * al)[..., None]; R = R * (1 - A) + col * A; R = R * (1 - red) + np.array([20, 22, 235], np.float32) * red; im[y0:y0 + H] = np.clip(R, 0, 255).astype(np.uint8); return im

def frame(a):
    f, src, W, LY = a; i = max(j for j, s in enumerate(START[:-1]) if s <= f); n = CUTS[i][0]; T = f / FPS; H = W * 16 // 9; q, r = f - START[i], START[i + 1] - f
    p = f'{src}/{n}/{f:04d}.exr'
    if not os.path.exists(p): return None
    im = read(p); amt, punch, ghost = LOOK.get(n, (.15, .015, 0)); im = fog(im, T, amt, i)
    pr = max([x for x in BEATS if x <= T + .001], default=0); b = math.exp(-(T - pr) * 11) if T > .7 else 0
    im = finish(im, seed=f, exposure=1.12, grain=0).astype(np.float32); h, w = im.shape[:2]
    if ghost: s = int(w * .03 * (.4 + b)); g = np.roll(im, s, 1); im[..., 2] = np.maximum(im[..., 2], g[..., 2] * .75); g = np.roll(im, -s // 2, 1); im[..., 0] = im[..., 0] * .85 + g[..., 0] * .15
    z = 1 + punch * b; nx = CUTS[i + 1][0]
    if n in HARD or i == 0: 
        if q < 5 and i: im = im + 255 * math.exp(-q * 1.1) * .85; z += .05 * math.exp(-q * .8)
    elif q < 4: im = dirblur(im, w * (.34, .17, .07, .025)[q], i % 2 == 0)
    if nx not in HARD and nx != 'fin' and r <= 3: im = dirblur(im, w * (.30, .12, .04)[r - 1], (i + 1) % 2 == 0)
    if n == 's13b': e = min(max((q / FPS - .25) / .8, 0), 1); im = zoom(im, z, 0, -h * .122 * e * e * (3 - 2 * e))      # dégage le pendentif au-dessus des paroles
    elif z > 1.001: im = zoom(im, z)
    if n == 's11' and 11 <= q < 15: im = im + 255 * math.exp(-(q - 11) * 1.0) * .7
    if n == 's15' and r < 14: im *= max((r - 3) / 11, 0)
    im = cv2.resize(np.clip(im, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_LANCZOS4); sm = cv2.GaussianBlur(im, (0, 0), W / 1080 * 1.3); im = cv2.addWeighted(im, 1.45, sm, -.45, 0)
    im = lyrics(im, T, LY); im = signature(im, q / FPS) if n == 's15' else im; g = np.random.default_rng(f).normal(0, 1, (H // 2, W // 2)).astype(np.float32); g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR) * 3.2
    return np.clip(im.astype(np.float32) + g[..., None], 0, 255).astype(np.uint8)

if __name__ == '__main__':
    P = argparse.ArgumentParser(); P.add_argument('src'); P.add_argument('audio'); P.add_argument('ly'); P.add_argument('out'); P.add_argument('--w', type=int, default=2160); P.add_argument('--range'); P.add_argument('--still'); P.add_argument('--j', type=int, default=4); a = P.parse_args()
    LY = json.load(open(a.ly))
    if a.still:
        I = [x for x in (frame((int(f), a.src, a.w, LY)) for f in a.still.split(',')) if x is not None]; cv2.imwrite(a.out, np.hstack(I)); sys.exit()
    f0, f1 = map(int, a.range.split(',')) if a.range else (0, N); H = a.w * 16 // 9
    e = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{a.w}x{H}', '-r', str(FPS), '-i', '-', '-ss', str(f0 / FPS), '-t', str((f1 - f0) / FPS), '-i', a.audio, '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-af', f'afade=t=out:st={(f1 - f0) / FPS - .5}:d=0.5', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', a.out], stdin=subprocess.PIPE)
    with Pool(a.j) as p:
        for f, x in enumerate(p.imap(frame, ((f, a.src, a.w, LY) for f in range(f0, f1)), chunksize=2), f0):
            if x is None: print('IMAGE MANQUANTE', f); x = np.zeros((H, a.w, 3), np.uint8)
            e.stdin.write(x.tobytes())
    e.stdin.close(); sys.exit(e.wait())
