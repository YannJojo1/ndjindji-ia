"""Versions de livraison à partir du film monté (sans filigrane).

Usage : versions.py FILM.mp4 JOST300.ttf DOSSIER ["Nom Prénom"]
  1_filigrane.mp4      nom répété en diagonale, 13 % d'opacité, 45 s
  2_signe.mp4          sans filigrane, carton de signature ajouté (48,5 s)
  3_sans_filigrane.mp4 copie exacte du film monté, 45 s
  4_whatsapp.mp4       version avec filigrane allégée (720 px)
"""
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

film, police, dos = sys.argv[1:4]
nom = sys.argv[4] if len(sys.argv) > 4 else 'Yann Junior NGOUBOU'
W, H, OPACITE, CARTON = 1080, 1920, .13, 3.5
os.makedirs(dos, exist_ok=True)


def ff(*a):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', *a], check=True)


X264 = ['-c:v', 'libx264', '-preset', 'medium', '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart']

# filigrane
D = 2400
m = Image.new('L', (D, D))
d, f = ImageDraw.Draw(m), ImageFont.truetype(police, 40)
pas = int(f.getlength(nom)) + 190
for j, y in enumerate(range(0, D, 250)):
    for x in range(-pas + (j % 2) * pas // 2, D, pas):
        d.text((x, y), nom, font=f, fill=255)
m = m.rotate(30, Image.BICUBIC).crop(((D - W) // 2, (D - H) // 2,
                                      (D + W) // 2, (D + H) // 2))
fil = Image.new('RGBA', (W, H), (255, 255, 255, 0))
fil.putalpha(m.point(lambda v: round(v * OPACITE)))
fil.save(f'{dos}/_filigrane.png')

# carton de signature
c = Image.new('RGB', (W, H))
d = ImageDraw.Draw(c)


def ligne(t, corps, y, coul, esp):
    f = ImageFont.truetype(police, corps)
    x = (W - sum(f.getlength(k) for k in t) - esp * (len(t) - 1)) / 2
    for k in t:
        d.text((x, y), k, font=f, fill=coul)
        x += f.getlength(k) + esp


ligne('Conception & réalisation', 34, 885, (214, 184, 134), 3)
ligne(nom, 54, 950, (244, 243, 240), 3)
c.save(f'{dos}/_signature.png')

un, deux, trois, quatre = (f'{dos}/{n}.mp4' for n in (
    '1_filigrane', '2_signe', '3_sans_filigrane', '4_whatsapp'))
shutil.copy(film, trois)
ff('-i', film, '-i', f'{dos}/_filigrane.png', '-filter_complex',
   '[0][1]overlay=format=auto,format=yuv420p[v]', '-map', '[v]', '-map', '0:a',
   *X264, '-crf', '16', '-c:a', 'copy', un)
ff('-i', film, '-loop', '1', '-framerate', '25', '-t', str(CARTON),
   '-i', f'{dos}/_signature.png', '-filter_complex',
   f'[0]setsar=1[a];[1]fade=t=in:d=0.6,fade=t=out:st={CARTON - .6}:d=0.6,'
   f'format=yuv420p,setsar=1[b];[a][b]concat=n=2:v=1:a=0[v];[0:a]apad=pad_dur={CARTON}[s]',
   '-map', '[v]', '-map', '[s]', *X264, '-crf', '16', '-r', '25',
   '-t', str(45 + CARTON), '-c:a', 'aac', '-b:a', '256k', deux)
ff('-i', un, '-vf', 'scale=720:-2:flags=lanczos', *X264, '-crf', '21',
   '-maxrate', '2500k', '-bufsize', '5000k', '-c:a', 'aac', '-b:a', '160k', quatre)
