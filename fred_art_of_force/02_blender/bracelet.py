"""Géométrie du bracelet Force 10, relevée sur la photo de référence n°6.

Échelle : 1 unité = 100 px de la photo. X = axe du fermoir, -Y = vers le
spectateur, Z = haut. Origine au centre du fermoir.
L'arrière du fermoir et les poinçons ne figurent sur aucune photo : ils ne
sont pas modélisés, et les caméras ne doivent pas les montrer.
"""
import math

import bmesh
import bpy
import numpy as np
from scipy.interpolate import splev, splprep

CX = 5.15                 # centre du fermoir dans la photo (x / 100)
KZ = 1 / math.cos(math.radians(21))  # corrige la plongée de la photo

# Demi-profil de la manille : (x photo, demi-hauteur photo) en px
OUTER = [(385, 66), (420, 70), (450, 74), (500, 88), (550, 101), (590, 106),
         (620, 102), (645, 90), (663, 73), (675, 51), (681, 26), (682, 0)]
INNER = [(385, 27), (425, 28), (450, 31), (500, 38), (550, 44), (580, 47),
         (600, 46), (616, 38), (627, 22), (630, 0)]
PLATE_T = .50             # épaisseur de la manille
BARREL_X, BARREL_R = 3.86 - CX, .40
BALL_R = .375
DISC_R, DISC_T, DISC_X = .775, .57, 2.18
BAR_H, BAR_R = .235, .50  # demi-hauteur et rayon frontal des barrettes
CABLE_R, STRANDS, WIRES = .31, 4, 34
LAY = 2.35                # pas de câblage


def _link(obj, coll, mat):
    if mat:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    coll.objects.link(obj)
    return obj


def _mesh(name, bm, coll, mat, bevel=.018, angle=30):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = _link(bpy.data.objects.new(name, me), coll, mat)
    if bevel:
        m = o.modifiers.new('bevel', 'BEVEL')
        m.width, m.segments = bevel, 4
        m.limit_method, m.angle_limit = 'ANGLE', math.radians(angle)
        m.harden_normals = True
    return o


def _smooth(pts, n, s):
    """B-spline tangente à la verticale sur l'axe de symétrie."""
    p = np.array(pts, float)
    full = np.vstack([p, (p * [1, -1])[-2::-1]])
    tck, _ = splprep(full.T, s=s)
    return np.array(splev(np.linspace(0, 1, n), tck)).T


def _extrude(bm, ring, vec):
    f = bm.faces.new([bm.verts.new(p) for p in ring])
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=vec, verts=[
        v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])


def shackle(coll, gold):
    def world(a):
        return [(x / 100 - CX, z / 100 * KZ) for x, z in a]
    out, inn = world(_smooth(OUTER, 241, 12)), world(_smooth(INNER, 201, 8))
    bm = bmesh.new()
    _extrude(bm, [(x, -PLATE_T / 2, z) for x, z in out + inn[::-1]],
             (0, PLATE_T, 0))
    _mesh('manille', bm, coll, gold, .016)
    for sgn in (1, -1):
        z0, z1 = BAR_H + .012, .745
        lathe('oeillet', [(0, z0), (BARREL_R, z0), (BARREL_R, z1), (0, z1)],
              coll, gold, loc=(BARREL_X, 0, 0), flip=sgn, bevel=.035)


def lathe(name, prof, coll, mat, loc=(0, 0, 0), flip=1, axis='Z', bevel=.02,
          n=192):
    bm = bmesh.new()
    rows = []
    for r, h in prof:
        k = 1 if r == 0 else n
        rows.append([bm.verts.new((r * math.cos(2 * math.pi * i / n),
                                   r * math.sin(2 * math.pi * i / n),
                                   h * flip)) for i in range(k)])
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            j = (i + 1) % n
            q = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            bm.faces.new(list(dict.fromkeys(q)))
    o = _mesh(name, bm, coll, mat, bevel)
    o.location = loc
    if axis == 'X':
        o.rotation_euler = (0, math.pi / 2, 0)
    return o


def pin(coll, gold):
    z = .745
    lathe('goupille', [(0, z - .05), (.29, z - .05), (.29, z + .035),
                       (.2, z + .055), (.2, z + .2), (0, z + .2)],
          coll, gold, loc=(BARREL_X, 0, 0), bevel=.012)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64,
                                         radius=BALL_R)
    b = bpy.context.object
    b.name = 'bille'
    for c in list(b.users_collection):
        c.objects.unlink(b)
    for p in b.data.polygons:
        p.use_smooth = True
    b.location = (BARREL_X, 0, z + .055 + BALL_R * .93)
    _link(b, coll, gold)


def bars(coll, gold):
    """Barrettes : face avant cylindrique, coaxiale aux disques."""
    amax = math.asin(BAR_H / BAR_R)
    sec = [(-BAR_R * math.cos(a), BAR_R * math.sin(a))
           for a in np.linspace(-amax, amax, 33)]
    sec += [(.36, BAR_H), (.36, -BAR_H)]
    # (x côté disque, x extrême du nez) ; le nez est chanfreiné vers l'avant
    for name, xd, xn in (('barrette_G', -2.0, -.87), ('barrette_D', 2.0, .84)):
        s = 1 if xn > xd else -1
        rows = [(xd, 1.), (xn - s * .17, 1.), (xn, .66)]
        bm = bmesh.new()
        vs = [[bm.verts.new((x, y * k, z * (1 if k == 1 else .93)))
               for y, z in sec] for x, k in rows]
        for a, b in zip(vs, vs[1:]):
            for i in range(len(sec)):
                j = (i + 1) % len(sec)
                bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(vs[0])
        bm.faces.new(vs[-1])
        _mesh(name, bm, coll, gold, .022, 25)


def discs(coll, gold):
    h = DISC_T / 2
    for s in (-1, 1):
        o = lathe('disque', [(0, -h), (DISC_R, -h), (DISC_R, h), (0, h)],
                  coll, gold, axis='X', bevel=.03, n=256)
        o.rotation_euler = (0, math.pi / 2, s * math.radians(9))
        o.location = (s * DISC_X, .02, 0)


def cable_path(n=2400):
    """Ligne moyenne, du disque droit au disque gauche."""
    def bez(p0, p1, p2, p3, t):
        t = t[:, None]
        return ((1 - t)**3 * p0 + 3 * (1 - t)**2 * t * p1
                + 3 * (1 - t) * t**2 * p2 + t**3 * p3)
    A = [np.array(p, float) for p in
         ((2.3, 0), (3.4, .22), (4.25, 1.5), (4.25, 3.4))]
    B = [np.array(p, float) for p in
         ((4.25, 3.4), (4.25, 6.1), (2.5, 7.75), (0, 7.75))]
    t = np.linspace(0, 1, 2000)
    half = np.vstack([bez(*A, t), bez(*B, t)[1:]])
    full = np.vstack([half, (half * [-1, 1])[-2::-1]])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(full, axis=0).T))]
    u = np.linspace(0, s[-1], n)
    return u, np.c_[np.interp(u, s, full[:, 0]), np.interp(u, s, full[:, 1])]


def cable(coll, steel, core, wires=WIRES, n=2400):
    """Câble toronné : 4 torons, chacun gainé de fils fins individuels."""
    rng = np.random.default_rng(10)
    u, P = cable_path(n)
    T = np.gradient(P, u, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    P3 = np.c_[P, np.zeros(n)]
    N = np.c_[-T[:, 1], T[:, 0], np.zeros(n)]
    Z = np.array([0, 0, 1.])
    T3 = np.c_[T, np.zeros(n)]
    rs = CABLE_R / (1 + math.sqrt(2)) * 1.01   # torons à peine comprimés
    rc = CABLE_R - rs
    wr = math.pi * rs / wires * 1.05

    def curves(name, lines, rad, mat):
        c = bpy.data.curves.new(name, 'CURVE')
        c.dimensions, c.bevel_depth, c.bevel_resolution = '3D', rad, 1
        for L in lines:
            sp = c.splines.new('POLY')
            sp.points.add(len(L) - 1)
            sp.points.foreach_set('co', np.c_[L, np.ones(len(L))].ravel())
            sp.use_smooth = True
        _link(bpy.data.objects.new(name, c), coll, mat)

    lines, cores = [], []
    tilt = math.atan(2 * math.pi * rc / LAY)
    for k in range(STRANDS):
        a = 2 * math.pi * (u / LAY + k / STRANDS)      # sens du toronnage : S
        er = np.cos(a)[:, None] * N + np.sin(a)[:, None] * Z
        et = -np.sin(a)[:, None] * N + np.cos(a)[:, None] * Z
        C = P3 + rc * er
        cores.append(C)
        # repère perpendiculaire à l'axe du toron
        eb = et * math.cos(tilt) - T3 * math.sin(tilt)
        for w in range(wires):
            ph = 2 * math.pi * (w + rng.uniform(-.28, .28)) / wires
            q = ph - 2 * math.pi * u / 5.5
            q = q + .05 * np.sin(u * rng.uniform(1.5, 4) + rng.uniform(0, 6))
            r = rs - wr + rng.normal(0, .0022) + .002 * np.sin(
                u * rng.uniform(4, 9) + rng.uniform(0, 6))
            r = np.asarray(r)[..., None]
            lines.append(C + r * (np.cos(q)[:, None] * er
                                  + np.sin(q)[:, None] * eb))
    curves('cable_fils', lines, wr, steel)
    curves('cable_ames', cores, rs * .86, core)


def build(mats, name='BRACELET', wires=WIRES):
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    shackle(coll, mats['gold'])
    pin(coll, mats['gold'])
    bars(coll, mats['gold'])
    discs(coll, mats['gold'])
    cable(coll, mats['steel'], mats['core'], wires)
    root = bpy.data.objects.new('BRACELET_CTRL', None)
    coll.objects.link(root)
    for o in coll.objects:
        if o is not root:
            o.parent = root
    return root
