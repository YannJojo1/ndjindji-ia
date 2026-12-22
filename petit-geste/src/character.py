"""Construction des personnages : corps CC0 (MPFB) + stylisation, yeux, cheveux, costumes, chaussures."""
from base import *
import json, gzip, random, bmesh
from mathutils.bvhtree import BVHTree
from mathutils import noise as mnoise
from mathutils.kdtree import KDTree

DATA = MPFB_EXT + '/mpfb/data/'
AX = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1) * .1

def read_target(path, n):
    d = np.zeros((n, 3))
    with gzip.open(DATA + 'targets/' + path + '.target.gz', 'rt') as f:
        for l in f:
            if l.startswith('#') or not l.strip(): continue
            i, x, y, z = l.split(); d[int(i)] = float(x), float(y), float(z)
    return AX(d)

GROUPS = json.load(open(DATA + 'mesh_metadata/basemesh_vertex_groups.json'))
WEIGHTS = json.load(open(DATA + 'rigs/standard/weights.default.json'))['weights']
RIG = json.load(open(DATA + 'rigs/standard/rig.default.json')); RIG = RIG.get('bones', RIG)
def gidx(n): return np.array([i for a, b in GROUPS[n] for i in range(a, b+1)])
def descendants(root):
    out = {root}; ch = True
    while ch:
        ch = False
        for b, d in RIG.items():
            if d.get('parent') in out and b not in out: out.add(b); ch = True
    return out
def weight_of(names, n):
    w = np.zeros(n)
    for b in names:
        for i, x in WEIGHTS.get(b, []): w[int(i)] += x
    return np.clip(w, 0, 1)

def coords(me): a = np.empty(len(me.vertices)*3, 'f'); me.vertices.foreach_get('co', a); return a.reshape(-1, 3).astype(float)
def set_coords(me, v): me.vertices.foreach_set('co', np.asarray(v, 'f').ravel()); me.update()
def smoothstep(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def nz(p, s=1., seed=0): return np.array([mnoise.noise(Vector((q[0]*s+seed, q[1]*s-seed, q[2]*s+3*seed))) for q in p])

EXPR = ['eye-left-closure','eye-right-closure','eye-left-opened-up','eye-right-opened-up','eyebrows-left-up','eyebrows-right-up',
 'eyebrows-left-inner-up','eyebrows-right-inner-up','eyebrows-left-down','eyebrows-right-down','eyebrows-left-extern-up','eyebrows-right-extern-up',
 'mouth-corner-puller','mouth-open','mouth-elevation','mouth-upward-retraction','mouth-retraction','mouth-pursing','mouth-part-later',
 'nose-left-elevation','nose-right-elevation','eye-left-slit','eye-right-slit','mouth-parling','mouth-depression','mouth-protusion']

# ---------- matériaux ----------
def mat(name): m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree, m.node_tree.nodes, m.node_tree.links
def principled(nt): return next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
def mixrgb(nt, fac, a, b, mode='MIX'):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode
    for k, x in ((0, fac), (6, a), (7, b)):
        if hasattr(x, 'is_output'): nt.links.new(x, n.inputs[k])
        else: n.inputs[k].default_value = x if k == 0 else (*x[:3], 1)
    return n.outputs[2]
def noise_tex(nt, scale, detail=3, rough=.5, coord='Object', vec=None):
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
    if vec is None: tc = nt.nodes.new('ShaderNodeTexCoord'); vec = tc.outputs[coord]
    nt.links.new(vec, n.inputs['Vector']); return n.outputs[0]
def ramp(nt, x, a, b, ca=(0,0,0), cb=(1,1,1)):
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = a; r.color_ramp.elements[1].position = b
    r.color_ramp.elements[0].color = (*ca, 1); r.color_ramp.elements[1].color = (*cb, 1); nt.links.new(x, r.inputs[0]); return r.outputs[0]
def attr(nt, name): a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = name; return a.outputs['Fac']
def restvec(nt):  # coordonnées au repos : les textures ne glissent pas pendant l'animation
    a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'rest'; return a.outputs['Vector']
def bump(nt, h, strength, dist, bsdf):
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = dist
    nt.links.new(h, b.inputs['Height']); nt.links.new(b.outputs[0], bsdf.inputs['Normal'])

def skin_mat(name, col, lip):
    m, nt, N, L = mat(name); p = principled(nt); r = restvec(nt)
    c = mixrgb(nt, ramp(nt, noise_tex(nt, 9, 4, vec=r), .35, .7), [x*.86 for x in col], [min(1, x*1.14) for x in col])
    c = mixrgb(nt, attr(nt, 'warm'), c, (col[0]*1.45, col[1]*1.0, col[2]*.95))
    c = mixrgb(nt, attr(nt, 'lips'), c, lip)
    c = mixrgb(nt, attr(nt, 'palm'), c, (min(1, col[0]*2.1), col[1]*2.2, col[2]*2.3))
    c = mixrgb(nt, attr(nt, 'scalp'), c, (.030, .016, .010))
    L.new(c, p.inputs['Base Color'])
    p.inputs['Subsurface Weight'].default_value = .18; p.inputs['Subsurface Radius'].default_value = (.9, .32, .16); p.inputs['Subsurface Scale'].default_value = .012
    rg = nt.nodes.new('ShaderNodeMapRange'); L.new(noise_tex(nt, 60, 3, vec=r), rg.inputs[0]); rg.inputs[3].default_value = .38; rg.inputs[4].default_value = .56
    L.new(rg.outputs[0], p.inputs['Roughness']); p.inputs['Coat Weight'].default_value = .08; p.inputs['Coat Roughness'].default_value = .35
    bump(nt, noise_tex(nt, 520, 3, .6, vec=r), .12, .001, p); return m

def cloth_mat(name, col, weave=900, var=.12, rough=.85, sheen=.25, pattern=None):
    m, nt, N, L = mat(name); p = principled(nt); r = restvec(nt)
    c = mixrgb(nt, noise_tex(nt, 7, 4, vec=r), [x*(1-var) for x in col], [min(1, x*(1+var)) for x in col])
    if pattern:   # motif wax : cellules + anneaux
        v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = pattern[0]; v.inputs['Randomness'].default_value = .25; L.new(r, v.inputs['Vector'])
        s = nt.nodes.new('ShaderNodeMath'); s.operation = 'SINE'; ml = nt.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = 22
        L.new(v.outputs['Distance'], ml.inputs[0]); L.new(ml.outputs[0], s.inputs[0])
        c = mixrgb(nt, ramp(nt, s.outputs[0], .1, .2), c, pattern[1]); c = mixrgb(nt, ramp(nt, v.outputs['Distance'], .16, .18, (1,1,1), (0,0,0)), c, pattern[2])
    L.new(c, p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough
    p.inputs['Sheen Weight'].default_value = sheen; p.inputs['Sheen Roughness'].default_value = .5
    bump(nt, noise_tex(nt, weave, 2, .6, vec=r), .25, .0006, p); return m

def plain(name, col, rough=.5, spec=.5, metal=0, coat=0, emit=0):
    m, nt, N, L = mat(name); p = principled(nt); p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough
    p.inputs['Specular IOR Level'].default_value = spec; p.inputs['Metallic'].default_value = metal; p.inputs['Coat Weight'].default_value = coat
    if emit: p.inputs['Emission Color'].default_value = (*col, 1); p.inputs['Emission Strength'].default_value = emit
    return m

def hair_mat(name='cheveux', col=(.014, .010, .009)):
    m, nt, N, L = mat(name); p = principled(nt); r = restvec(nt)
    L.new(mixrgb(nt, noise_tex(nt, 160, 3, vec=r), [x*.5 for x in col], [x*2.6 for x in col]), p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = .62; p.inputs['Sheen Weight'].default_value = .25; p.inputs['Sheen Tint'].default_value = (.5, .36, .28, 1)
    bump(nt, noise_tex(nt, 420, 4, .7, vec=r), .8, .002, p); return m

def eye_mat():
    m, nt, N, L = mat('oeil'); p = principled(nt)
    a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'ang'; an = a.outputs['Fac']   # 0 = axe du regard, 1 = 90°
    sep = nt.nodes.new('ShaderNodeAttribute'); sep.attribute_name = 'az'
    iris = mixrgb(nt, noise_tex(nt, 9, 4, .7, vec=sep.outputs['Vector']), (.10, .033, .010), (.42, .17, .045))
    iris = mixrgb(nt, ramp(nt, an, .15, .36), iris, (.13, .045, .014))
    c = mixrgb(nt, ramp(nt, an, .175, .195, (1,1,1), (0,0,0)), iris, (.001, .001, .001))
    c = mixrgb(nt, ramp(nt, an, .345, .385), c, (.018, .008, .005))
    c = mixrgb(nt, ramp(nt, an, .385, .42), c, (.80, .76, .72))
    c = mixrgb(nt, ramp(nt, an, .6, .98), c, (.52, .33, .28))
    L.new(c, p.inputs['Base Color']); p.inputs['Roughness'].default_value = .25; p.inputs['Coat Weight'].default_value = .7; p.inputs['Coat Roughness'].default_value = .02; p.inputs['Specular IOR Level'].default_value = .2
    p.inputs['Subsurface Weight'].default_value = .1; p.inputs['Subsurface Scale'].default_value = .004
    return m

# ---------- géométrie ----------
def set_rest(me, v=None):
    v = coords(me) if v is None else v
    a = me.attributes.get('rest') or me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.asarray(v, 'f').ravel())
def set_attr(me, n, x): a = me.attributes.get(n) or me.attributes.new(n, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(x, 'f'))

def tube(path, rad, sides=6, cap=True):
    P = np.asarray(path, float); n = len(P); rad = np.broadcast_to(rad, n); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]+1e-12
    u = np.cross(T[0], [0.31, .2, .93]); u /= np.linalg.norm(u)+1e-9; V = []; ang = np.arange(sides)*2*np.pi/sides
    for i in range(n):
        u = u - T[i]*u.dot(T[i]); u /= np.linalg.norm(u)+1e-9; w = np.cross(T[i], u)
        V.append(P[i] + rad[i]*(np.cos(ang)[:, None]*u + np.sin(ang)[:, None]*w))
    V = np.concatenate(V); F = [(i*sides+j, i*sides+(j+1) % sides, (i+1)*sides+(j+1) % sides, (i+1)*sides+j) for i in range(n-1) for j in range(sides)]
    if cap: F += [tuple(range(sides))[::-1], tuple((n-1)*sides+j for j in range(sides))]
    return V, F
class Batch:
    def __init__(s): s.V = []; s.F = []; s.n = 0; s.A = []
    def add(s, V, F, a=0.):
        s.V.append(np.asarray(V)); s.F += [tuple(i+s.n for i in f) for f in F]; s.n += len(V); s.A.append(np.broadcast_to(a, len(V)))
    def obj(s, name, m, coll=None, rest=True):
        v = np.concatenate(s.V); o = mesh_obj(name, v, s.F, m, coll); 
        if rest: set_rest(o.data)
        set_attr(o.data, 'flex', np.concatenate(s.A)); return o

class Char:
    def __init__(c, name, macro, details, skin, lip, head=1.12, eye=1.0, seed=0, expr=True, sub=1):
        """Prépare le corps de base SANS le rendre : seules les zones non couvertes par le costume sont conservées dans finish()."""
        from bl_ext.loc.mpfb.services.humanservice import HumanService
        from bl_ext.loc.mpfb.services.targetservice import TargetService
        c.name = name; c.rng = np.random.default_rng(seed); c.parts = []; c.sub = sub
        c.coll = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c.coll)
        m = TargetService.get_default_macro_info_dict(); m.update(macro); m['race'] = dict(asian=0., caucasian=0., african=1.)
        h = HumanService.create_human(mask_helpers=False, macro_detail_dict=m); TargetService.bake_targets(h); h.name = name + '_base'; c.h = h
        v = coords(h.data); n = c.n = len(v)
        for t, w in details.items():
            for side in ('l-', 'r-') if t.split('/')[1].startswith('*') else ('',): v += w*read_target(t.replace('*', side), n)
        # tête et mains légèrement agrandies : proportions stylisées
        hw = weight_of(descendants('head'), n); hw = np.where(np.arange(n) >= 13380, np.maximum(hw, 0), hw)
        jc = {b: gidx(b) for b in GROUPS if b.startswith('joint-')}
        piv = v[jc['joint-head']].mean(0)
        J_head = [j for j in jc if j in ('joint-head-2','joint-jaw','joint-mouth') or 'eye' in j or 'lid' in j or 'tongue' in j]
        for j in J_head: hw[jc[j]] = 1
        for g in ('helper-l-eye','helper-r-eye','helper-l-eyelashes-1','helper-l-eyelashes-2','helper-r-eyelashes-1','helper-r-eyelashes-2','helper-upper-teeth','helper-lower-teeth','helper-tongue'): hw[gidx(g)] = 1
        v = piv + (v-piv)*(1+(head-1)*hw[:, None]); c.headw = hw; c.head_scale = head
        v[:, 2] -= v[gidx('body'), 2].min(); set_coords(h.data, v); c.v = v
        if expr:
            h.shape_key_add(name='Basis')
            for e in EXPR:
                k = h.shape_key_add(name=e); d = v + read_target('expression/units/african/'+e, n)*head; k.data.foreach_set('co', d.astype('f').ravel()); k.slider_min = -1; k.slider_max = 2
        set_rest(h.data, v)
        c.rig = HumanService.add_builtin_rig(h, 'default'); c.rig.name = name + '_rig'
        for o in (h, c.rig):
            for col in list(o.users_collection): col.objects.unlink(o)
            c.coll.objects.link(o)
        c.B = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in c.rig.data.bones}
        c.tris = [tuple(p.vertices) for p in h.data.polygons]; bi = set(gidx('body')); c.bodyF = [f for f in c.tris if all(i in bi for i in f)]
        c.bvh = BVHTree.FromPolygons([Vector(x) for x in v], c.bodyF)
        c.skin = skin_mat(name+'_peau', skin, lip); c.hair = hair_mat(name+'_cheveux'); c.H = v[gidx('body'), 2].max()
        c.eyes(eye)

    # copie d'un sous-ensemble du maillage de base (conserve poids et clés de forme)
    def subset(c, name, idx, m, drop=None):
        o = c.h.copy(); o.data = c.h.data.copy(); o.name = c.name+'_'+name; c.coll.objects.link(o); o.hide_render = False
        keep = np.zeros(c.n, bool); keep[idx] = True
        bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[w for w in bm.verts if not keep[w.index]], context='VERTS')
        if drop is not None:
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if drop(np.array(f.calc_center_median()))], context='FACES')
            bmesh.ops.delete(bm, geom=[w for w in bm.verts if not w.link_faces], context='VERTS')
        bm.to_mesh(o.data); bm.free(); o.data.materials.clear(); o.data.materials.append(m)
        o.data.polygons.foreach_set('use_smooth', [True]*len(o.data.polygons)); o.data.polygons.foreach_set('material_index', [0]*len(o.data.polygons)); c.parts.append(o); return o

    # attache une géométrie quelconque à la surface : poids et expressions interpolés depuis la base
    def bind(c, o, src=None, k=4, expr=True):
        src = gidx('body') if src is None else src
        kd = KDTree(len(src)); [kd.insert(Vector(c.v[i]), int(i)) for i in src]; kd.balance()
        P = coords(o.data); W = {}; near = []
        if not hasattr(c, 'vw'):
            c.vw = [[] for _ in range(c.n)]
            for b, l in WEIGHTS.items():
                for i, x in l: c.vw[int(i)].append((b, x))
        for a, p in enumerate(P):
            q = kd.find_n(Vector(p), k); d = np.array([1/(x[2]+1e-4)**2 for x in q]); d /= d.sum(); near.append([(x[1], y) for x, y in zip(q, d)])
            for (_, i, _), y in zip(q, d):
                for b, x in c.vw[i]: W.setdefault(b, {}).setdefault(a, 0); W[b][a] += x*y
        for b, l in W.items():
            g = o.vertex_groups.new(name=b); [g.add([a], x, 'REPLACE') for a, x in l.items()]
        if expr and c.h.data.shape_keys:
            I = np.array([[i for i, _ in q] for q in near]); Y = np.array([[y for _, y in q] for q in near]); o.shape_key_add(name='Basis')
            for kb in c.h.data.shape_keys.key_blocks[1:]:
                a = np.empty(c.n*3, 'f'); kb.data.foreach_get('co', a); d = a.reshape(-1, 3)-c.v; dd = (d[I]*Y[..., None]).sum(1)
                if np.abs(dd).max() > 1e-4: s = o.shape_key_add(name=kb.name); s.data.foreach_set('co', (P+dd).astype('f').ravel()); s.slider_min = -1; s.slider_max = 2
        c.attach(o)
    def attach(c, o):
        o.parent = c.rig; md = o.modifiers.new('rig', 'ARMATURE'); md.object = c.rig; md.use_deform_preserve_volume = False
        if o not in c.parts: c.parts.append(o)
        if o.name not in c.coll.objects: c.coll.objects.link(o)
        if o.name in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.unlink(o)
    def bone_bind(c, o, bone):
        o.vertex_groups.clear(); g = o.vertex_groups.new(name=bone); g.add(list(range(len(o.data.vertices))), 1, 'REPLACE'); c.attach(o)

    def eyes(c, scale):
        c.eye = {}; em = eye_mat()
        for s, b in (('l', 'eye.L'), ('r', 'eye.R')):
            q = c.v[gidx(f'helper-{s}-eye')]; ctr = (q.min(0)+q.max(0))/2; r = (q[:, 0].max()-q[:, 0].min())/2*scale; c.eye[s] = (ctr, r)
            V = []; F = []; R, S = 26, 40
            for i in range(R+1):
                t = math.pi*(i/R)**1.25
                for j in range(S): f = 2*math.pi*j/S; V.append((math.sin(t)*math.cos(f), -math.cos(t), math.sin(t)*math.sin(f)))
            for i in range(R):
                for j in range(S): F.append((i*S+j, i*S+(j+1) % S, (i+1)*S+(j+1) % S, (i+1)*S+j))
            V = np.array(V); ang = np.arccos(np.clip(-V[:, 1], -1, 1))/(math.pi/2); bulge = 1+.045*np.exp(-(ang/.36)**2)
            o = mesh_obj(f'{c.name}_oeil_{s}', ctr+V*r*bulge[:, None], F, em, c.coll); set_attr(o.data, 'ang', ang)
            a = o.data.attributes.new('az', 'FLOAT_VECTOR', 'POINT'); az = np.arctan2(V[:, 2], V[:, 0]); a.data.foreach_set('vector', np.stack([np.cos(az)*2.2, np.sin(az)*2.2, ang*.8], 1).astype('f').ravel())
            c.bone_bind(o, b)

    def ray_face(c, x, z):
        h = c.bvh.ray_cast(Vector((x, -2, z)), Vector((0, 1, 0))); return None if h[0] is None else (np.array(h[0]), np.array(h[1]))

    def brows(c, up=1.45, thick=.0062, n=420, arch=.0035, wid=1.0):
        B = Batch(); k = c.eye['l'][1]/.0172
        for s, sg in (('l', 1), ('r', -1)):
            e, r = c.eye[s]
            for i in range(n):
                t = c.rng.random(); w = c.rng.normal()*.42; th = thick*k*(1.1-.75*t**2)*min(1, .55+t*3)
                x = abs(e[0]) + r*(-1.05+2.45*t*wid); z = e[2] + r*up + arch*k*math.sin(math.pi*min(1, t*1.15)) - .0045*k*max(0, t-.6)/.4 + w*th
                L = .0065*k*(1-.35*t); dx = L*(.35+.65*t); dz = L*(.75*(1-t)-.35*t) + (-w)*.0015
                p = []
                for u in np.linspace(0, 1, 4):
                    hit = c.ray_face(sg*(x+dx*u), z+dz*u)
                    if hit: p.append(hit[0]+hit[1]*(.0004+.0012*math.sin(math.pi*u*.8))*k)
                if len(p) == 4: B.add(*tube(p, np.array([1, .9, .6, .15])*.0006*k, 3))
        c.bind(B.obj(c.name+'_sourcils', c.hair, c.coll))

    def lashes(c):
        m = plain(c.name+'_cils', (.006, .004, .004), .6)
        for s in 'lr':
            for j in '2': c.subset(f'cils_{s}{j}', gidx(f'helper-{s}-eyelashes-{j}'), m)
    def mouth(c):
        tm = plain('dents', (.86, .82, .74), .22, .5, coat=.5); gm = plain('langue', (.35, .09, .08), .4)
        for n, m in (('helper-upper-teeth', tm), ('helper-lower-teeth', tm), ('helper-tongue', gm)):
            o = c.subset(n[7:], gidx(n), m); o.modifiers.new('ss', 'SUBSURF').render_levels = 1

    def skin_part(c, cover):
        """Peau visible uniquement : tout ce qui est sous le costume est supprimé."""
        o = c.subset('peau', gidx('body'), c.skin, drop=cover); me = o.data; v = coords(me); n = len(v)
        # masques peints : lèvres, cuir chevelu, paumes, zones chaudes
        lips = np.zeros(n); img = bpy.data.images.load(DATA+'textures/mpfb_lips.jpg', check_existing=True); W, H = img.size; px = np.empty(W*H*4, 'f'); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)[..., 0]
        uv = me.uv_layers[0].data; lv = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', lv); u = np.empty(len(me.loops)*2, 'f'); uv.foreach_get('uv', u); u = u.reshape(-1, 2) % 1
        lips[lv] = px[(u[:, 1]*(H-1)).astype(int), (u[:, 0]*(W-1)).astype(int)]
        set_attr(me, 'lips', lips*.75)
        e, r = c.eye['l']; hz = v[:, 2]-e[2]
        warm = .35*np.exp(-((np.abs(v[:, 0])-e[0]*1.35)**2+(hz+r*2.1)**2)/(r*1.3)**2)*(v[:, 1] < e[1]+r*2) + .4*np.exp(-(v[:, 0]**2+(hz+r*2.0)**2)/(r*.9)**2)*(v[:, 1] < e[1])
        set_attr(me, 'warm', warm); set_attr(me, 'scalp', c.scalp(v) if c.scalp else np.zeros(n))
        no = np.empty(n*3, 'f'); me.vertices.foreach_get('normal', no); no = no.reshape(-1, 3)
        palm = np.zeros(n)
        for s, sg in (('L', 1), ('R', -1)):
            a, b = c.B[f'wrist.{s}'][0], c.B[f'finger3-3.{s}'][1]; d = b-a; t = (v-a)@d/d.dot(d); near = (np.linalg.norm(v-a-np.clip(t, 0, 1.1)[:, None]*d, axis=1) < .35*np.linalg.norm(d)) & (t > .02)
            side = np.cross(d, c.B[f'finger5-1.{s}'][0]-c.B[f'finger2-1.{s}'][0]); side *= -sg/np.linalg.norm(side)
            palm = np.maximum(palm, near*smoothstep(.1, .7, no@side)*.55)
        set_attr(me, 'palm', palm)
        if c.sub: o.modifiers.new('ss', 'SUBSURF').render_levels = c.sub
        return o

    # -------- vêtements -----------
    def tights(c, name, m, cuts, shape, sub=1, thick=.0025, expr=False, pre=None):
        """Patron « tights » découpé par des plans (point, normale, filtre), remodelé par shape(v, normales)."""
        o = c.subset(name, gidx('helper-tights'), m)
        if o.data.shape_keys: o.shape_key_clear()
        bm = bmesh.new(); bm.from_mesh(o.data)
        for p, nrm, flt in cuts:
            vs = [w for w in bm.verts if flt is None or flt(np.array(w.co))]; s = set(vs); es = [e for e in bm.edges if e.verts[0] in s or e.verts[1] in s]; fs = [f for f in bm.faces if any(w in s for w in f.verts)]
            bmesh.ops.bisect_plane(bm, geom=vs+es+fs, plane_co=Vector(p), plane_no=Vector(nrm).normalized(), clear_outer=True)
        # ne garder que l'îlot principal
        bm.verts.ensure_lookup_table(); seen = set(); best = []
        for w in bm.verts:
            if w in seen: continue
            st = [w]; isl = []; seen.add(w)
            while st:
                x = st.pop(); isl.append(x)
                for e in x.link_edges:
                    y = e.other_vert(x)
                    if y not in seen: seen.add(y); st.append(y)
            if len(isl) > len(best): best = isl
        bs = set(best); bmesh.ops.delete(bm, geom=[w for w in bm.verts if w not in bs], context='VERTS')
        for _ in range(sub): bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True, smooth=.6)
        for _ in range(2): bmesh.ops.smooth_vert(bm, verts=[w for w in bm.verts if not w.is_boundary], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm.normal_update()
        v = np.array([w.co for w in bm.verts]); no = np.array([w.normal for w in bm.verts]); v2 = shape(v, no)
        for w, x in zip(bm.verts, v2): w.co = x
        if pre: pre(bm)
        bm.normal_update(); bm.to_mesh(o.data); bm.free(); set_rest(o.data)
        o.data.polygons.foreach_set('use_smooth', [True]*len(o.data.polygons))
        # épaisseur visible à l'ourlet
        sd = o.modifiers.new('ep', 'SOLIDIFY'); sd.thickness = thick; sd.offset = 1; sd.use_rim = True
        o.modifiers.new('ss', 'SUBSURF').render_levels = 1
        return o

    def finish(c):
        c.h.hide_render = True; c.h.hide_viewport = False
        bpy.data.objects.remove(c.h, do_unlink=True); c.h = None
        for o in c.parts: pass
        c.keyed = [o for o in c.parts if o.data.shape_keys]
        for o in c.keyed:
            for kb in o.data.shape_keys.key_blocks[1:]: kb.value = 0
        return c
