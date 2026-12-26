"""Images clés dans l'ambiance du film.
Usage : lookdev.py {packshot|macro} SORTIE.png [pct] [samples]"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import bracelet  # noqa: E402
import materials  # noqa: E402
import studio  # noqa: E402

plan, out = sys.argv[1], os.path.abspath(sys.argv[2])
pct = int(sys.argv[3]) if len(sys.argv) > 3 else 50
spp = int(sys.argv[4]) if len(sys.argv) > 4 else 48
s = studio.reset(1080, 1920, pct, spp)
M = materials.build()
root = bracelet.build(M)
WARM, COLD = (1, .9, .76), (.82, .9, 1)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.98))
bpy.context.object.data.materials.append(M['black'])
studio.world((.0015, .0015, .002), (.012, .012, .014), 1.5)
if plan == 'packshot':
    # bracelet suspendu, incliné : la face de la manille reflète la boîte avant
    root.rotation_euler = (math.radians(-12), 0, math.radians(-14))
    root.location = (0, 0, 1.15)
    studio.world((0, 0, 0), (.002, .002, .0024), 14)
    studio.softbox((-3, -20, 2.6), (15, 5), 1050, WARM, (0, 0, 1.1), 'face')
    studio.softbox((-9, -5, 9), (3, 8), 900, WARM, (0, 0, 1.1), 'cle')
    studio.softbox((10, 0, 7), (1.2, 9), 700, COLD, (0, 1, 1), 'lisere')
    studio.softbox((0, 10, 17), (12, 2), 1300, COLD, (0, 4, 0), 'contre')
    studio.camera((0, -31, 13.2), (.62, 2.2, .1), 77, 1.6, (0, -.4, 1.1))
else:
    studio.softbox((6, 4, 5), (.8, 7), 420, WARM, (3.2, .5, 0), 'rasante')
    studio.softbox((9, -7, 1.5), (1, 6), 260, COLD, (3.2, .5, 0), 'froid')
    studio.softbox((-3, -8, 6), (3, 3), 220, WARM, (2.4, 0, 0), 'or')
    studio.camera((6.6, -8.5, 2.5), (2.75, .25, .05), 105, .45, (2.75, -.1, .25))
t = time.time()
studio.render(out)
print('RENDU', plan, round(time.time() - t, 1), 's')
