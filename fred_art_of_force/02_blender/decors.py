"""Décors : eau noire, monolithes, ligne d'or, particules, doublure du bras."""
import math

import bpy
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


def bras(M):
    """DOUBLURE provisoire : manche, poignet et main très peu éclairés.

    Le poignet est vertical, centré dans l'ovale du bracelet.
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
        for p in me.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new(name, me)
        me.materials.append(mat)
        _coll().objects.link(o)
        return o

    peau = bpy.data.materials.new('peau')
    if not peau.node_tree:
        peau.use_nodes = True
    b = peau.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.17, .075, .042, 1)
    b.inputs['Roughness'].default_value = .46
    b.inputs['Subsurface Weight'].default_value = .12
    b.inputs['Subsurface Radius'].default_value = (.5, .2, .1)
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
    bu.inputs['Strength'].default_value = .25
    bu.inputs['Distance'].default_value = .05
    l.new(co.outputs['Object'], wa.inputs['Vector'])
    l.new(wa.outputs['Fac'], bu.inputs['Height'])
    l.new(bu.outputs[0], b.inputs['Normal'])

    # main : volumes fusionnés par remaillage
    bpy.ops.object.select_all(action='DESELECT')
    parts = []

    def ell(p, s, r=(0, 0, 0)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20,
                                             radius=1, location=p, rotation=r)
        o = bpy.context.object
        o.scale = s
        parts.append(o)
    ell((cx, cy, 6), (3.35, 2.75, 14))
    ell((cx, cy + .1, -7.5), (4.1, 1.9, 5.2))
    ell((cx, cy, -4.2), (3.5, 2.2, 4))
    for i, (dx, L) in enumerate(((-2.9, 4.2), (-1., 4.9), (1., 4.7), (2.8, 3.7))):
        ell((cx + dx, cy - .5, -12.2), (.95, .95, L * .62), (.16, 0, 0))
        ell((cx + dx, cy - 1.7, -12 - L * .95), (.86, .86, L * .5), (.5, 0, 0))
    ell((cx - 4.1, cy - 1.0, -7.2), (1.1, 1.15, 3.4), (.1, .42, 0))
    ell((cx - 5.0, cy - 1.5, -10.4), (.92, .92, 2.3), (.25, .1, 0))
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    main = bpy.context.object
    main.name = 'main_doublure'
    r = main.modifiers.new('r', 'REMESH')
    r.mode, r.voxel_size, r.use_smooth_shade = 'VOXEL', .16, True
    s = main.modifiers.new('s', 'SMOOTH')
    s.factor, s.iterations = .6, 14
    main.data.materials.clear()
    main.data.materials.append(peau)

    zs = np.linspace(0, 44, 180)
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
            major_radius=.52, minor_radius=.2,
            location=(ax * math.cos(th), by * math.sin(th), z),
            rotation=(math.pi / 2, 0, th + math.pi / 2))
        k = bpy.context.object
        for p in k.data.polygons:
            p.use_smooth = True
        k.data.materials.append(corne)
        k.parent = manche
        k.location.x, k.location.y = ax * math.cos(th), cy + by * math.sin(th)
    torse = tube('torse', [(z, 13, 8) for z in np.linspace(-20, 50, 90)],
                 tissu, plis=.01)
    torse.location = (19.5, 3, 0)
    return manche
