"""Paroles à l'écran : petites lignes argent glacé, mot clé géant, un filet rouge. Zone sûre : x 70-930, y < 1440 (base 1080x1920)."""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F = os.environ.get('CT_FONTS', 'fonts')
def font(w, s): return ImageFont.truetype(f'{F}/saira-extra-condensed-latin-{w}-normal.ttf', s)
def lyric(img, rows, y, alpha=1.0, x=70, maxw=860):
    """rows : liste de (texte, taille, grand?). img : PIL RGB."""
    W, H = img.size; k = W / 1080; L = Image.new('L', img.size, 0); d = ImageDraw.Draw(L); yy = y * k; top = yy
    for t, s, big in rows:
        f = font(900 if big else 600, int(s * k))
        while d.textlength(t, font=f) > maxw * k: s -= 2; f = font(900 if big else 600, int(s * k))
        b = f.getbbox(t); d.text((x * k - b[0], yy - b[1]), t, font=f, fill=255); yy += b[3] - b[1] + (26 if big else 20) * k
    a = np.asarray(L, np.float32)[..., None] / 255 * alpha
    sh = np.asarray(L.filter(ImageFilter.GaussianBlur(22 * k)), np.float32)[..., None] / 255 * .75 * alpha
    g = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]; t = np.clip((g - top / H) / max((yy - top) / H, 1e-6), 0, 1)
    col = np.array([250, 252, 255]) * (1 - t) + np.array([168, 180, 194]) * t
    im = np.asarray(img, np.float32) * (1 - sh); im = im * (1 - a) + col * a
    o = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)); ImageDraw.Draw(o).rectangle((x * k, top - 34 * k, (x + 90) * k, top - 28 * k), fill=(235, 22, 20)); return o
