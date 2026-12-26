"""Décors : eau noire, monolithes, ligne d'or, particules, bras."""
import math

import bpy
from mathutils import Vector
import main3d
import numpy as np


def _coll():
    return bpy.context.scene.collection


def eau(z, frames, houle=.035):
    """Eau noire presque immobile : bruit 4D très lent dans la normale."""
    m = bpy.data.materials.new('eau_noire')
    if not m.node_tree:
        m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (.002, .002, .0025, 1)
    b.inputs['Roughness'].default_value = .035
    noise, bump, co = (n.new('ShaderNodeTexNoise'), n.new('ShaderNodeBump'),
                       n.new('ShaderNodeTexCoord'))
    noise.noise_dimensions = '4D'
    noise.inputs['Scale'].default_value = .55
    noise.inputs['Detail'].default_value = 2
    w = noise.inputs['W']
    w.default_value = 0
    w.keyframe_insert('default_value', frame=-50)
    w.default_value = .35 * (frames + 100) / 25
    w.keyframe_insert('default_value', frame=frames + 50)
    bump.inputs['Strength'].default_value = houle
    l.new(co.outputs['Object'], noise.inputs['Vector'])
    l.new(noise.outputs[0], bump.inputs['Height'])
    l.new(bump.outputs[0], b.inputs['Normal'])
    bpy.ops.mesh.primitive_plane_add(size=1200, location=(0, 0, z))
    o = bpy.context.object
    o.name = 'eau'
    o.data.materials.append(m)
    return o


def monolithes(mat, z, places):
    """places : (x, y, largeur, profondeur, hauteur, rotation°)"""
    for x, y, w, d, h, r in places:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z + h / 2 - .3))
        o = bpy.context.object
        o.name = 'monolithe'
        o.scale = (w, d, h)
        o.rotation_euler.z = math.radians(r)
        bpy.ops.object.transform_apply(location=False, rotation=False)
        b = o.modifiers.new('b', 'BEVEL')
        b.width, b.segments = .06, 3
        o.data.materials.append(mat)


def emission(name, color, power):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    e = n.new('ShaderNodeEmission')
    e.inputs[0].default_value, e.inputs[1].default_value = (*color, 1), power
    l.new(e.outputs[0], n['Material Output'].inputs[0])
    return m


def ligne_or(y, z, half, power=14, r=.05):
    c = bpy.data.curves.new('ligne_or', 'CURVE')
    c.dimensions, c.bevel_depth = '3D', r
    sp = c.splines.new('POLY')
    sp.points.add(200)
    for i, p in enumerate(sp.points):
        p.co = (-half + 2 * half * i / 200, y, z, 1)
    c.materials.append(emission('lumiere_or', (1, .62, .26), power))
    o = bpy.data.objects.new('ligne_or', c)
    _coll().objects.link(o)
    return o


def particules(n, box, frames, r=.012, seed=4):
    """Quelques grains en suspension, dérive lente et continue."""
    rng = np.random.default_rng(seed)
    m = emission('grain', (1, .82, .6), 2.2)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=1)
    src = bpy.context.object
    src.data.materials.append(m)
    lo, hi = np.array(box[0]), np.array(box[1])
    for i in range(n):
        o = src if i == 0 else bpy.data.objects.new('grain', src.data)
        if i:
            _coll().objects.link(o)
        o.scale = (r * rng.uniform(.5, 1.5),) * 3
        p, v = rng.uniform(lo, hi), rng.normal(0, .25, 3)
        o.location = p
        o.keyframe_insert('location', frame=-40)
        o.location = p + v
        o.keyframe_insert('location', frame=frames + 40)


def couture(bouton, parent):
    """Quatre trous et deux points de fil sur la face d'un bouton."""
    def mat(nom, c, rug):
        m = bpy.data.materials.get(nom) or bpy.data.materials.new(nom)
        if not m.node_tree:
            m.use_nodes = True
        q = m.node_tree.nodes['Principled BSDF']
        q.inputs['Base Color'].default_value = (*c, 1)
        q.inputs['Roughness'].default_value = rug
        q.inputs['Specular IOR Level'].default_value = .1
        return m
    trou, fil = mat('trou', (0, 0, 0), 1), mat('fil', (.05, .048, .045), .7)
    rot = bouton.rotation_euler.to_matrix()
    ext = rot @ Vector((0, 0, 1))
    s = 1 if ext.y < 0 else -1                  # face tournée vers la caméra

    def pose(o, x, y, z, m):
        o.location = bouton.location + rot @ Vector((x, y, s * z))
        o.data.materials.append(m)
        o.parent = parent
        for p in o.data.polygons:
            p.use_smooth = True
    for x in (-.105, .105):
        for y in (-.105, .105):
            bpy.ops.mesh.primitive_cylinder_add(
                radius=.058, depth=.01, rotation=bouton.rotation_euler)
            pose(bpy.context.object, x, y, .062, trou)
        for d in (-.018, .018):
            bpy.ops.mesh.primitive_uv_sphere_add(
                radius=1, rotation=bouton.rotation_euler)
            o = bpy.context.object
            o.scale = (.02, .13, .035)
            pose(o, x + d, 0, .066, fil)


def bras(M, gros_plan=False):
    """Manche de costume noir et main droite (main3d.py).

    Le poignet est vertical, centré dans l'ovale du bracelet.
    gros_plan : tissage en sergé et boutons percés, cousus (plan 10).
    """
    cx, cy = 0, 3.85

    def tube(name, rows, mat, n=160, plis=0.):
        rng = np.random.default_rng(2)
        ph = rng.uniform(0, 6.28, 6)
        V, F = [], []
        for j, (z, a, b) in enumerate(rows):
            for i in range(n):
                t = 2 * math.pi * i / n
                k = 1 + plis * (math.sin(2 * t + z * .35 + ph[0])
                                * math.sin(z * .8 + ph[1])
                                + .6 * math.sin(3 * t - z * .5 + ph[2]))
                V.append((cx + a * k * math.cos(t), cy + b * k * math.sin(t), z))
        for j in range(len(rows) - 1):
            for i in range(n):
                q = (i + 1) % n
                F.append((j * n + i, j * n + q, (j + 1) * n + q, (j + 1) * n + i))
        me = bpy.data.meshes.new(name)
        me.from_pydata(V, [], F)
        uv = me.uv_layers.new(name='UVMap').data     # à plat : arc, hauteur
        for p in me.polygons:
            p.use_smooth = True
            j, i = divmod(p.index, n)
            for li, (di, dj) in zip(p.loop_indices,
                                    ((0, 0), (1, 0), (1, 1), (0, 1))):
                uv[li].uv = (2 * math.pi * (i + di) / n * 4.9, rows[j + dj][0])
        o = bpy.data.objects.new(name, me)
        me.materials.append(mat)
        _coll().objects.link(o)
        return o

    tissu = bpy.data.materials.new('laine_noire')
    if not tissu.node_tree:
        tissu.use_nodes = True
    b = tissu.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.006, .006, .007, 1)
    b.inputs['Roughness'].default_value = .85
    b.inputs['Sheen Weight'].default_value = .5
    b.inputs['Sheen Roughness'].default_value = .35

    # grain de laine
    n, l = tissu.node_tree.nodes, tissu.node_tree.links
    co, wa, bu = (n.new('ShaderNodeTexCoord'), n.new('ShaderNodeTexWave'),
                  n.new('ShaderNodeBump'))
    wa.bands_direction = 'DIAGONAL'
    wa.inputs['Scale'].default_value = 5
    wa.inputs['Distortion'].default_value = 1.2
    bu.inputs['Strength'].default_value = .1
    bu.inputs['Distance'].default_value = .05
    l.new(co.outputs['Object'], wa.inputs['Vector'])
    l.new(wa.outputs['Fac'], bu.inputs['Height'])
    l.new(bu.outputs[0], b.inputs['Normal'])

    if gros_plan:
        l.new(co.outputs['UV'], wa.inputs['Vector'])
        wa.inputs['Scale'].default_value = 7
        wa.inputs['Distortion'].default_value = .4
        bu.inputs['Strength'].default_value = .3

    main3d.construire(_coll())

    zs = np.linspace(0, 75, 300)
    ext = [(z, 4.75 + .035 * z, 4.35 + .04 * z) for z in zs]
    rows = [(1.5, 4.4, 4.0), (.05, 4.5, 4.1), (0, 4.62, 4.22)] + ext
    manche = tube('manche', rows, tissu, plis=.012)
    corne = bpy.data.materials.new('corne')
    if not corne.node_tree:
        corne.use_nodes = True
    q = corne.node_tree.nodes['Principled BSDF']
    q.inputs['Base Color'].default_value = (.006, .005, .005, 1)
    q.inputs['Roughness'].default_value = .18
    for i in range(4):
        z, th = 1.6 + 1.75 * i, math.radians(218)
        ax, by = 4.8 + .035 * z, 4.4 + .04 * z
        bpy.ops.mesh.primitive_torus_add(
            major_radius=.44, minor_radius=.17,
            location=(ax * math.cos(th), by * math.sin(th), z),
            rotation=(math.pi / 2, 0, th + math.pi / 2))
        k = bpy.context.object
        bpy.ops.mesh.primitive_cylinder_add(radius=.46, depth=.12, location=k.location,
                                            rotation=k.rotation_euler)
        c = bpy.context.object
        c.data.materials.append(corne)
        c.parent = manche
        c.location.x, c.location.y = ax * math.cos(th), cy + by * math.sin(th)
        for p in k.data.polygons:
            p.use_smooth = True
        k.data.materials.append(corne)
        k.parent = manche
        k.location.x, k.location.y = ax * math.cos(th), cy + by * math.sin(th)
        if gros_plan:
            couture(c, manche)
    torse = tube('torse', [(z, 13, 8) for z in np.linspace(-20, 80, 130)],
                 tissu, plis=.01)
    torse.location = (19.5, 3, 0)
    return manche
