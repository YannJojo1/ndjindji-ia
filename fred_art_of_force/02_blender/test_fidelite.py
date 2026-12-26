"""Rendu au même cadrage que la photo n°6. Usage : test_fidelite.py SORTIE.png [pct] [samples]"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import bracelet  # noqa: E402
import materials  # noqa: E402
import studio  # noqa: E402

out = os.path.abspath(sys.argv[1])
pct = int(sys.argv[2]) if len(sys.argv) > 2 else 50
spp = int(sys.argv[3]) if len(sys.argv) > 3 else 32
s = studio.reset(1024, 1024, pct, spp)
s.render.film_transparent = False
studio.world((0, 0, 0), (.3, .29, .28), .6)
bracelet.build(materials.build())
E = math.radians(21)
D = 34.0
cam = studio.camera((0, -D * math.cos(E), D * math.sin(E)), (0, 0, 0))
cam.data.sensor_width = 36
cam.data.lens = 36 * D / 10.24
cam.data.shift_x = -(5.15 - 5.12) / 10.24
cam.data.shift_y = (6.03 - 5.12) / 10.24
# boîte à lumière : plafond, face, contre
studio.softbox((0, -2, 12), (18, 9), 700, (1, .98, .95))
studio.softbox((0, -15, -7), (22, 12), 1000, (1, .98, .95))   # face avant
studio.softbox((0, -13, 6.5), (20, 3.2), 500, (1, .98, .95))
studio.softbox((-13, -3, 3), (7, 7), 350)
studio.softbox((13, -3, 3), (7, 7), 350)
t = time.time()
studio.render(out)
print('RENDU', round(time.time() - t, 1), 's')
