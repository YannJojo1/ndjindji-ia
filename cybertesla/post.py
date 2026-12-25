"""Finition : halo, traînées anamorphiques, étalonnage, vignette, grain.  usage : post.py entree.exr sortie.png"""
import sys, cv2, OpenEXR, numpy as np
def read(p):
    """EXR linéaire -> BGR float32."""
    c = OpenEXR.File(p).channels(); k = next(iter(c))
    if len(c) == 1: return c[k].pixels[..., 2::-1].astype(np.float32)
    f = lambda s: next(v.pixels for n, v in c.items() if n.split('.')[-1] == s)
    return np.stack([f('B'), f('G'), f('R')], -1).astype(np.float32)
def aces(x): return np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1)
def finish(im, seed=0, exposure=1.0, grain=.008, bloom=.085, streak=.022):
    im = np.nan_to_num(im.astype(np.float32)) * exposure; h, w = im.shape[:2]; k = h / 1920
    hi = np.minimum(np.maximum(im - .9, 0), 12); q = cv2.resize(hi, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    B = sum(cv2.GaussianBlur(q, (0, 0), s * k) * a for s, a in ((3, .5), (10, .3), (34, .2)))
    S = cv2.GaussianBlur(np.maximum(q - 3, 0), (0, 0), sigmaX=60 * k, sigmaY=.8 * k + .1) * np.array([1.25, 1.0, .8], np.float32)
    im = im + cv2.resize(B, (w, h), interpolation=cv2.INTER_CUBIC) * bloom * 4 + cv2.resize(S, (w, h), interpolation=cv2.INTER_CUBIC) * streak * 4
    x = aces(np.maximum(im, 0)) ** (1 / 2.2)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); r = ((xx / w - .5) ** 2 * 1.1 + (yy / h - .5) ** 2) * 2
    x *= (1 - .42 * r)[..., None]
    g = np.random.default_rng(seed).normal(0, max(grain, 1e-6), (h, w, 1)).astype(np.float32); return np.clip((x + g) * 255, 0, 255).astype(np.uint8)
if __name__ == '__main__': cv2.imwrite(sys.argv[2], finish(read(sys.argv[1])))
