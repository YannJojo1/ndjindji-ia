"""THE ART OF FORCE – les 13 plans 3D (le plan 14, titre, est fait au montage).

Usage : film.py PLAN DOSSIER [--pct 100] [--spp 96] [--pas 1] [--image 0..1]
               [--gpu]
PLAN = P01..P13, une liste « P01,P02 » ou « tous ». Images numérotées sur la
timeline du film (25 i/s). Une image déjà rendue n'est jamais recalculée : on
peut interrompre et relancer la même commande.
"""
import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import bracelet  # noqa: E402
import decors  # noqa: E402
import materials  # noqa: E402
import studio  # noqa: E402

FPS = 25
PLANS = {'P01': (0, 3), 'P02': (3, 7), 'P03': (7, 10), 'P04': (10, 13),
         'P05': (13, 16), 'P06': (16, 19), 'P07': (19, 22), 'P08': (22, 25),
         'P09': (25, 28), 'P10': (28, 31), 'P11': (31, 34), 'P12': (34, 37),
         'P13': (37, 41)}
WARM, COLD = (1, .9, .76), (.82, .9, 1)
EAU = -.98
COUVRE, AMPLE = (0, -1.2, -1.9), (1.13, 1.13, 1)   # manche baissée


def key(o, prop, seq):
    """seq : [(image, valeur)…], interpolation Bézier (défaut Blender)."""
    for f, v in seq:
        setattr(o, prop, v)
        o.keyframe_insert(prop, frame=f)


def cam(N, pos, cible, lens, fstop, focus=None, marge=30):
    """Caméra à cible. Les clés débordent du plan : elle est déjà en
    mouvement à la coupe et n'a pas de freinage visible."""
    s = bpy.context.scene
    d = bpy.data.cameras.new('cam')
    c = bpy.data.objects.new('cam', d)
    t, f = (bpy.data.objects.new(n, None) for n in ('cible', 'point'))
    for o in (c, t, f):
        s.collection.objects.link(o)
    k = c.constraints.new('TRACK_TO')
    k.target, k.track_axis, k.up_axis = t, 'TRACK_NEGATIVE_Z', 'UP_Y'
    s.camera, d.lens = c, lens
    d.dof.use_dof, d.dof.focus_object, d.dof.aperture_fstop = True, f, fstop

    def spread(seq):
        m = len(seq) - 1
        return [(-marge + (N + 2 * marge) * i / max(m, 1), v)
                for i, v in enumerate(seq)]
    key(c, 'location', spread(pos))
    key(t, 'location', spread(cible))
    key(f, 'location', focus if focus and isinstance(focus[0][0], (int, float))
        and isinstance(focus[0][1], tuple) else spread(focus or cible))
    return c


def orbite(r, h, a0, a1, c=(0, 0), n=5):
    out = []
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * i / (n - 1))
        out.append((c[0] + r * math.sin(a), c[1] - r * math.cos(a), h))
    return out


def fondu(l, seq):
    p = l.data.energy
    key(l.data, 'energy', [(f, p * v) for f, v in seq])


def pose(root, tilt=-12, yaw=0, z=1.15):
    root.rotation_euler = (math.radians(tilt), 0, math.radians(yaw))
    root.location = (0, 0, z)


ARCHI = [(-9, 17, 3, 3, 26, 8), (9.5, 19, 4, 3, 30, -6), (-17, 30, 5, 4, 34, 0),
         (17, 34, 5, 5, 40, 12), (-4.5, 44, 3, 3, 28, 0), (6, 52, 4, 3, 36, 0)]


def construire(p, N):
    def sb(*a, bord=.3, **k):
        a = list(a)
        if len(a) > 3 and a[3] == COLD:      # les contres froids portent le câble
            a[2] *= 1.8
        return studio.softbox(*a, bord=bord, **k)
    M = materials.build()
    root = None
    if p != 'P01':
        root = bracelet.build(M)
    studio.world((0, 0, 0), (.002, .002, .0024), 14)

    if p == 'P01':
        decors.eau(EAU, N)
        o = decors.ligne_or(70, 1.2, 27, 30, .07)
        o.data.bevel_factor_end = 0
        key(o.data, 'bevel_factor_end', [(10, 0.), (N + 6, 1.)])
        decors.particules(30, ((-5, -12, -.5), (5, 6, 8)), N)
        cam(N, [(0, -30, 2.2), (0, -28, 2.0)], [(0, 70, 1.2)] * 2, 40, 8)

    elif p == 'P02':
        decors.eau(EAU, N)
        decors.ligne_or(70, 1.2, 60, 30, .07)
        decors.monolithes(M['stone'], EAU, ARCHI)
        decors.particules(46, ((-6, -18, 0), (6, 10, 10)), N)
        pose(root, -12, -20)
        sb((0, 62, 9), (60, 22), 5200, WARM, (0, 10, 3), 'aube', bord=.5)
        sb((-14, 6, 12), (2, 16), 900, COLD, (-8, 18, 6), 'arete')
        e = sb((3, -20, 5), (5, 3), 520, WARM, (0, 0, 1), 'eclat')
        fondu(e, [(20, 0), (N, 1)])
        cam(N, [(0, -42, 4.4), (0, -30, 3.4)], [(0, 6, 4.6), (0, 6, 3.4)], 44,
            .035, [(0, 44, 4)] * 2)

    elif p in ('P03', 'P04'):
        decors.eau(-2.2, N)
        r = sb((6, 4, 5), (.8, 7), 420, WARM, (3.2, .5, 0), 'rasante')
        sb((9, -7, 1.5), (1, 6), 260, COLD, (3.2, .5, 0), 'froid')
        if p == 'P03':
            r.location = (7, 8, 5)
            f2 = sb((12, 2, 4), (1.2, 6), 420, COLD, (4.2, 3, 0), 'liseré')
            for l in (r, f2):
                fondu(l, [(0, .05), (30, 1)])
            cam(N, [(13.5, 5.0, 2.6), (12.0, -2.5, 2.2)],
                [(4.25, 4.6, 0), (3.7, .95, 0)], 100, .5)
        else:
            sb((-3, -8, 6), (3, 3), 220, WARM, (2.4, 0, 0), 'or')
            g = sb((1, -16, -2.6), (9, 4), 620, WARM, (0, 0, 0), 'manille')
            fondu(g, [(25, 0), (62, 1)])
            cam(N, [(6.6, -8.5, 2.5), (3.4, -12.5, 2.0)],
                [(3.3, .25, .05), (.5, 0, .05)], 92, .5,
                [(0, (2.9, -.15, .25)), (22, (2.9, -.15, .25)),
                 (55, (.9, -.25, .3)), (N, (.7, -.25, .3))])

    elif p == 'P05':
        decors.eau(EAU, N)
        pose(root)
        l = sb((-6, -20, 2.6), (12, 5), 950, WARM, (0, 0, 1.1), 'face', bord=.4)
        key(l, 'location', [(-20, (-13, -19, 2.6)), (N + 20, (2, -20, 2.6))])
        sb((-9, -5, 9), (3, 8), 700, WARM, (0, 0, 1.1), 'cle')
        sb((10, 0, 7), (1.2, 9), 600, COLD, (0, 1, 1), 'lisere')
        sb((0, 10, 17), (12, 2), 900, COLD, (0, 4, 0), 'contre')
        cam(N, orbite(23, 9.4, 20, -8), [(0, .4, 1.0)] * 2, 72, 1.0,
            [(0, -.3, 1.1)] * 2)

    elif p == 'P06':
        decors.eau(EAU, N)
        decors.ligne_or(75, 1.2, 70, 18, .07)
        decors.monolithes(M['stone'], EAU, ARCHI)
        pose(root, -12, -10)
        sb((0, 60, 10), (60, 22), 4200, WARM, (0, 10, 3), 'aube', bord=.5)
        sb((-14, 6, 12), (2, 16), 700, COLD, (-8, 18, 6), 'arete')
        sb((-3, -22, 2.8), (16, 5), 1100, WARM, (0, 0, 1.1), 'face')
        sb((10, 0, 7), (1.2, 9), 700, COLD, (0, 1, 1), 'lisere')
        cam(N, orbite(38, 9.5, -26, 14, (0, 3)), [(0, 5, 3.2)] * 2, 50, 1.2,
            [(0, 0, 1.1)] * 2)

    elif p == 'P07':
        decors.eau(-14, N)
        pose(root, 0, 0, 0)
        # ligne lumineuse étroite : son reflet parcourt la manille
        l = sb((0, -11, -3), (1.5, 16), 620, WARM, (0, 0, 0), 'ligne', bord=.5)
        for f, x in ((-4, -2.6), (N + 4, 7.2)):
            l.location = (x, -11, -2.6)
            studio.aim(l, (x * .1, 0, 0))
            l.keyframe_insert('location', frame=f)
            l.keyframe_insert('rotation_euler', frame=f)
        sb((-5, 2, 9), (1.2, 8), 420, COLD, (0, 0, 0), 'arete')
        sb((9, -3, 6), (1, 7), 300, WARM, (1, 0, 0), 'arete2')
        sb((2, -20, -5), (26, 9), 330, WARM, (0, 0, 0), 'fond', bord=.5)
        cam(N, [(-3.4, -12.5, 3.2), (-1.2, -12.8, 2.6)],
            [(-.1, 0, .05), (.75, 0, .05)], 78, .8,
            [(.4, -.25, .3), (1., -.25, .3)])

    elif p == 'P08':
        decors.eau(-14, N)
        pose(root, 0, 0, 0)
        sb((-2, -10, -7), (10, 7), 300, WARM, (-.5, 0, 0), 'dessous', bord=.5)
        sb((-5, -7, 7), (2.5, 6), 420, WARM, (-1.3, 0, 1), 'or')
        sb((4, -3, 8), (1, 7), 380, COLD, (-1.3, 0, 1), 'argent')
        sb((-1, -13, 0), (9, 3), 260, WARM, (-1.3, 0, .6), 'face')
        cam(N, [(1.8, -8.5, 7.4), (.3, -9.4, 4.4)],
            [(-1.28, 0, .95), (-1.28, 0, .75)], 105, .32,
            [(-1.28, -.33, 1.2)] * 2)

    elif p == 'P09':
        decors.eau(EAU, N, .05)
        pose(root, -6, -16, 1.5)
        a = sb((0, 26, 7), (34, 13), 1900, WARM, (0, 0, 1), 'contre', bord=.5)
        b = sb((-9, 9, 10), (1.2, 10), 900, COLD, (0, 2, 1), 'gauche')
        c = sb((10, 6, 8), (1.2, 10), 900, WARM, (0, 2, 1), 'droite')
        for l in (a, b, c):
            fondu(l, [(0, 1), (N - 22, 1), (N - 3, 0)])
        cam(N, [(1, -24, 4.4), (2.5, -36, 6.2)], [(0, 2.5, 1.0)] * 2, 62, 1.2,
            [(0, 0, 1.4)] * 2)

    elif p in ('P10', 'P11', 'P12'):
        manche = decors.bras(M, gros_plan=p == 'P10')
        pose(root, 5, 0, -.35)
        root.rotation_euler.y = math.radians(5)   # il glisse vers la main
        k = sb((-24, -7, 4), (4, 46), 24000, WARM, (0, 3, -6), 'laterale')
        sb((24, 5, -2), (2.5, 40), 6500, COLD, (0, 4, -5), 'lisere')
        if p == 'P10':
            manche.location, manche.scale = COUVRE, AMPLE
            # au plus près des boutons ; un reflet glisse sur le drap
            k.data.energy = 5000
            g = sb((-22, -9, 13), (2.5, 2.5), 420, WARM, (-3, 1, 3), 'glisse')
            g.data.spread = math.radians(17)
            v = bpy.data.objects.new('vise', None)
            bpy.context.scene.collection.objects.link(v)
            key(v, 'location', [(-10, (-3, 0, 9.5)), (N + 25, (-3, 0, .5))])
            t = g.constraints.new('TRACK_TO')
            t.target, t.track_axis, t.up_axis = v, 'TRACK_NEGATIVE_Z', 'UP_Y'
            sb((9, -30, 20), (3, 26), 2200, COLD, (4, 0, 4), 'revers')
            cam(N, [(-15, -17, 9), (-12, -20, 4)], [(-2.7, 1, 4.6), (-2.3, 1, 2.6)],
                62, 1.2, [(-4.2, 0, 4.2), (-4.2, 0, 2)])
        else:
            g = sb((7, -21, -6.5), (15, 9), 1150, WARM, (0, 0, -.3), 'manille',
                   bord=.5)
            if p == 'P11':
                key(manche, 'location', [(0, COUVRE), (48, (0, 0, 1.7)),
                                         (N, (0, 0, 1.75))])
                # la manche reste ample tant qu'elle recouvre le bracelet
                key(manche, 'scale', [(0, AMPLE), (30, AMPLE), (54, (1, 1, 1))])
                # léger décollement vers la caméra au passage du bracelet, sinon
                # les disques traversent le tissu (images 20 à 30)
                key(manche, 'delta_location', [(12, (0, 0, 0)), (21, (0, -.4, 0)),
                                               (29, (0, -.4, 0)), (40, (0, 0, 0))])
                fondu(g, [(8, .1), (50, 1)])
                cam(N, [(-7, -34, 7), (-5, -33, 4.5)], [(0, 2, 1.0), (0, 2, -2.6)],
                    42, .9, [(0, -.3, 0)] * 2)
            else:
                manche.location.z = 1.75
                cam(N, [(-5, -33, 4.5), (-2.5, -25, 3.2)],
                    [(0, 2, -2.2), (0, 2, -1.5)], 50, .8, [(0, -.3, -.2)] * 2)

    elif p == 'P13':
        decors.eau(EAU, N, 0)
        pose(root, -12, -14)
        a = sb((-3, -20, 2.6), (15, 5), 900, WARM, (0, 0, 1.1), 'face')
        # la boîte suit la direction miroir de la caméra : la manille reste
        # allumée jusqu'à la dernière image
        def miroir(az):
            m = math.radians(-28 - az)
            return (20.2 * math.sin(m), -20.2 * math.cos(m), 2.6)
        key(a, 'location', [(0, (9, -18, 2.6)), (52, miroir(-1.5)),
                            (N, miroir(5.5))])
        k = a.constraints.new('TRACK_TO')
        k.target, k.track_axis, k.up_axis = root, 'TRACK_NEGATIVE_Z', 'UP_Y'
        b = sb((-9, -5, 9), (3, 8), 900, WARM, (0, 0, 1.1), 'cle')
        c = sb((10, 0, 7), (1.2, 9), 700, COLD, (0, 1, 1), 'lisere')
        d = sb((0, 10, 17), (12, 2), 1300, COLD, (0, 4, 0), 'contre')
        fondu(a, [(0, .1), (50, 1)])
        fondu(b, [(10, .1), (60, 1)])
        fondu(c, [(0, .3), (45, 1)])
        cam(N, orbite(33.5, 13.2, -10, 7, (0, 2.2)), [(.62, 2.2, .1)] * 2, 74,
            1.6, [(0, -.4, 1.1)] * 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('plan')
    ap.add_argument('dossier')
    ap.add_argument('--pct', type=int, default=100)
    ap.add_argument('--spp', type=int, default=96)
    ap.add_argument('--pas', type=int, default=1)
    ap.add_argument('--image', type=float, help='0..1 : une seule image du plan')
    ap.add_argument('--flou', action='store_true',
                    help='flou de mouvement (bien plus lent)')
    ap.add_argument('--gpu', action='store_true', help='carte graphique')
    a = ap.parse_args()
    os.makedirs(a.dossier, exist_ok=True)
    for p in (list(PLANS) if a.plan == 'tous' else a.plan.split(',')):
        t0, t1 = PLANS[p]
        N = (t1 - t0) * FPS
        fr = range(0, N, a.pas) if a.image is None else [int(a.image * (N - 1))]
        todo = []
        for f in fr:
            nom = (f'{t0 * FPS + f:04d}.png' if a.image is None else f'{p}.png')
            path = os.path.abspath(os.path.join(a.dossier, nom))
            if not (os.path.exists(path) and a.image is None):
                todo.append((f, path))
        if not todo:
            continue
        s = studio.reset(1080, 1920, a.pct, a.spp)
        if a.gpu:
            studio.carte_graphique()
        construire(p, N)
        s.render.use_motion_blur = a.flou
        s.render.motion_blur_shutter = .5
        t = time.time()
        for f, path in todo:
            s.frame_set(f)
            tmp = path[:-4] + '.part.png'
            studio.render(tmp)
            os.replace(tmp, path)
        print('PLAN', p, len(todo), 'images', round(time.time() - t, 1), 's',
              flush=True)


if __name__ == '__main__':
    main()
