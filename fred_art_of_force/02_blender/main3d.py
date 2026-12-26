"""Main droite et poignet : base MakeHuman (CC0), pose par le squelette,
subdivision, tendons et peau. Voir prep_main.py pour l'origine des données."""
import math
import os

import bmesh
import bpy
import numpy as np

ICI = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
ECH = 15.4                       # unités de scène par unité MakeHuman
# direction voulue de chaque phalange : (flexion cumulée, inclinaison latérale)
# en degrés, de l'index à l'auriculaire ; 0 = doigt pendant à la verticale
DIR = {'2': ((10, 5), (27, 2), (38, 0)), '3': ((14, 1), (35, 0), (48, 0)),
       '4': ((18, -4), (42, -2), (56, 0)), '5': ((20, -9), (44, -5), (58, -2))}
POUCE = ((.46, .40, -.79), (.26, .36, -.90), (.12, .40, -.91))


def _doux(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def _vers(a, b):
    """Plus courte rotation qui amène la direction a sur b."""
    a, b = a / np.linalg.norm(a), np.asarray(b, float) / np.linalg.norm(b)
    v, c = np.cross(a, b), a @ b
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def _cible(f, p):
    if f == '1':
        return POUCE[p]
    fl, la = (math.radians(x) for x in DIR[f][p])
    return (math.sin(la), math.sin(fl) * math.cos(la), -math.cos(fl) * math.cos(la))


def _poser(d):
    noms, par, tet = list(d['os']), d['parents'], d['tetes']
    glob = {}

    def g(i):
        if i not in glob:
            haut = np.eye(4) if par[i] < 0 else g(par[i])
            R = haut[:3, :3]
            if noms[i].startswith('finger'):
                R = _vers(d['queues'][i] - tet[i],
                          _cible(noms[i][6], int(noms[i][8]) - 1))
            T = np.eye(4)
            T[:3, :3] = R
            T[:3, 3] = (haut @ np.r_[tet[i], 1])[:3] - R @ tet[i]
            glob[i] = T
        return glob[i]
    G = np.array([g(i) for i in range(len(noms))])
    Ph = np.c_[d['P'], np.ones(len(d['P']))]
    P = np.einsum('vb,bij,vj->vi', d['W'], G, Ph)[:, :3]
    return P, {n: (G[i] @ np.r_[tet[i], 1])[:3] for i, n in enumerate(noms)}


def _peau():
    m = bpy.data.materials.new('peau')
    if not m.node_tree:
        m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']
    im = n.new('ShaderNodeTexImage')
    im.image = bpy.data.images.load(os.path.join(ICI, 'peau.jpg'))
    im.interpolation = 'Cubic'
    hsv = n.new('ShaderNodeHueSaturation')
    hsv.inputs['Saturation'].default_value = .80
    hsv.inputs['Value'].default_value = 1.7
    l.new(im.outputs[0], hsv.inputs['Color'])
    l.new(hsv.outputs[0], b.inputs['Base Color'])
    b.inputs['Subsurface Weight'].default_value = .16
    b.inputs['Subsurface Radius'].default_value = (.22, .11, .07)
    b.inputs['Subsurface Scale'].default_value = .6
    co = n.new('ShaderNodeTexCoord')

    def bruit(scale, detail):
        x = n.new('ShaderNodeTexNoise')
        x.inputs['Scale'].default_value = scale
        x.inputs['Detail'].default_value = detail
        l.new(co.outputs['Object'], x.inputs['Vector'])
        return x
    # brillance irrégulière
    r = n.new('ShaderNodeMapRange')
    r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = .40, .58
    l.new(bruit(1.6, 4).outputs[0], r.inputs['Value'])
    l.new(r.outputs[0], b.inputs['Roughness'])
    # relief : plis de la texture, réseau cutané, pores
    vo = n.new('ShaderNodeTexVoronoi')
    vo.feature = 'DISTANCE_TO_EDGE'
    vo.inputs['Scale'].default_value = 7.5
    l.new(co.outputs['Object'], vo.inputs['Vector'])
    prev = None
    for src, force, dist in ((im.outputs[0], .55, .10), (vo.outputs[0], .16, .03),
                             (bruit(16, 3).outputs[0], .14, .03)):
        k = n.new('ShaderNodeBump')
        k.inputs['Strength'].default_value = force
        k.inputs['Distance'].default_value = dist
        l.new(src, k.inputs['Height'])
        if prev:
            l.new(prev.outputs[0], k.inputs['Normal'])
        prev = k
    l.new(prev.outputs[0], b.inputs['Normal'])
    return m


def construire(coll, decal=(0, 2.95, -2.1), subdiv=3):
    d = np.load(os.path.join(ICI, 'main.npz'))
    P, os_ = _poser(d)
    me = bpy.data.meshes.new('main')
    me.from_pydata(P.tolist(), [], d['F'].tolist())
    lay = me.uv_layers.new(name='UV')
    lay.data.foreach_set('uv', d['uv'][d['U'].ravel()].ravel())
    # l'avant-bras s'arrête dans la manche
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, context='VERTS',
                     geom=[v for v in bm.verts if v.co.z > .62])
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new('main', me)
    coll.objects.link(o)
    s = o.modifiers.new('s', 'SUBSURF')
    s.levels = s.render_levels = subdiv
    dg = bpy.context.evaluated_depsgraph_get()
    fin = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = fin
    n = len(fin.vertices)
    V, N = np.zeros(n * 3, 'f4'), np.zeros(n * 3, 'f4')
    fin.vertices.foreach_get('co', V)
    fin.vertices.foreach_get('normal', N)
    V, N = V.reshape(-1, 3).astype(float), N.reshape(-1, 3)
    # tendons extenseurs : du milieu du poignet vers chaque articulation
    h = np.zeros(n)
    for f in '2345':
        b = os_[f'finger{f}-1.R']
        a = np.array([b[0] * .28, b[1], -.02])
        ab = (b - a)[[0, 2]]
        q = V[:, [0, 2]] - a[[0, 2]]
        t = q @ ab / (ab @ ab)
        dist = np.abs(q[:, 0] * ab[1] - q[:, 1] * ab[0]) / np.linalg.norm(ab)
        h += (.0023 * np.exp(-(dist / .017) ** 2)
              * _doux((t + .1) / .7) * _doux((1.05 - t) / .4))
    V += N * (h * np.clip(-N[:, 1], 0, 1))[:, None]
    fin.vertices.foreach_set('co', (V * ECH).ravel())
    for p in fin.polygons:
        p.use_smooth = True
    fin.materials.clear()
    fin.materials.append(_peau())
    fin.update()
    o.location = decal
    return o
