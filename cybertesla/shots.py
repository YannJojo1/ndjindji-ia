"""Les 15 scènes animées (21 plans).  usage : shots.py <plan> [--w 810 --s 12 --only 12,30 --out DIR]
Reprise automatique : les images déjà calculées sont sautées."""
import sys, os, argparse, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import bmesh, numpy as np
FPS = 24
BEATS = [.23, .72, 1.20, 1.69, 2.18, 2.69, 3.18, 3.67, 4.13, 4.64, 5.13, 5.62, 6.11, 6.59, 7.08, 7.57, 8.03, 8.54, 9.03, 9.52, 10.01, 10.5, 10.98, 11.47, 11.94, 12.45, 12.93, 13.42, 13.91, 14.4, 14.88, 15.37, 15.86, 16.35, 16.83, 17.35, 17.81, 18.3, 18.81, 19.27, 19.76, 20.25, 20.74, 21.22, 21.71, 22.2, 22.69, 23.2, 23.66, 24.15, 24.64, 25.15, 25.61, 26.1, 26.61, 27.1, 27.56, 28.07, 28.54, 29.02, 29.51, 30.0, 30.49, 30.98, 31.46, 31.97, 32.46, 32.95, 33.44, 33.9]
CUTS = [('s01', 0), ('s02', 1.20), ('s03', 3.18), ('s04', 5.13), ('s05', 7.08), ('s06', 9.03), ('s07', 10.5), ('s08a', 12.45), ('s08b', 13.91), ('s09', 14.88), ('s10', 16.83), ('s11', 18.81),
        ('s12a', 20.74), ('s12b', 21.71), ('s12c', 22.69), ('s13a', 24.64), ('s13b', 26.61), ('s14a', 28.54), ('s14b', 29.27), ('s14c', 30.70), ('s15', 32.46), ('fin', 34.8)]
RANGES = {n: (round(t * FPS), round(CUTS[i + 1][1] * FPS)) for i, (n, t) in enumerate(CUTS[:-1])}

# ---------- outils d'animation ----------
TR, SO = [], []                       # objets et réglages à enregistrer image par image
def tr(*o): TR.extend(o); return o[0]
def so(s): SO.append(s); return s
def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10)
def out(x, p=4): return 1 - (1 - clamp(x)) ** p
def inn(x, p=3): return clamp(x) ** p
def back(x, s=1.4): x = clamp(x) - 1; return 1 + (s + 1) * x ** 3 + s * x * x
def lerp(a, b, k): return a + (b - a) * k
def mix(a, b, k): return Vector(a).lerp(Vector(b), k)
def pulse(T, k=8):
    p = [b for b in BEATS if b <= T + 1e-3]; return math.exp(-(T - p[-1]) * k) if p else 0
def cam(loc=(0, -8, 1), tgt=(0, 0, 1), lens=50, fstop=None):
    o, t = camera(loc, tgt, lens); tr(o, t); o['f'] = fstop or 0
    if fstop: o.data.dof.use_dof = True; o.data.dof.focus_object = t; o.data.dof.aperture_fstop = fstop
    return o, t
def emi(m): return so(m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'])
def energy(l): l.data['_e'] = l.data.energy; return tr(l) and l

def wheels(o):
    """Roues droites, étriers fixes ; renvoie turn(angle, braquage)."""
    W = []
    bpy.context.view_layer.update()
    for s in ('FrontL', 'FrontR', 'RearL', 'RearR'):
        e = o['Wheel' + s]; side = s[-1]; pad = o[f'Wheel{s}BrakePad']; mw = pad.matrix_world.copy()
        up = e.parent.matrix_world.to_3x3().inverted() @ Vector((0, 0, 1)); ax = e.parent.matrix_world.to_3x3().inverted() @ Vector((1, 0, 0))
        pad.parent = e.parent; pad.matrix_world = mw
        e.rotation_mode = 'QUATERNION'; tr(e); W.append((e, up, ax, 'Front' in s, o['WheelRear' + side].matrix_basis.to_quaternion().copy()))
    from mathutils import Quaternion
    def turn(a, steer=0):
        for e, up, ax, fr, q in W: e.rotation_quaternion = (Quaternion(up, steer) if fr else Quaternion()) @ Quaternion(ax, a) @ q
    return turn

def beams(root, p=600):
    L = []
    for x in (-.62, .62):
        s = spot((x, -2.35, .62), (x * 1.3, -12, .1), p, 46, ICE, .06); s.constraints[0].target.parent = root; s.parent = root; s.visible_glossy = False; L.append(s)
    return L

def ledmat(p, c=ICE): return mat('led', emit=c, power=p)
def windows(density=.70, power=5, sx=1.0, sz=.75):
    m = bpy.data.materials.new('tours'); m.use_nodes = True; N = m.node_tree; P = N.nodes['Principled BSDF']
    P.inputs['Base Color'].default_value = (.01, .011, .013, 1); P.inputs['Roughness'].default_value = .25
    n = lambda t, **k: [setattr(x := N.nodes.new(t), a, b) for a, b in k.items()] and x or N.nodes.new(t)
    tc = N.nodes.new('ShaderNodeTexCoord'); sp = N.nodes.new('ShaderNodeSeparateXYZ'); N.links.new(tc.outputs['Object'], sp.inputs[0])
    def M(op, a, b=0.):
        x = N.nodes.new('ShaderNodeMath'); x.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: N.links.new(v, x.inputs[i])
        return x.outputs[0]
    u = M('MULTIPLY', M('ADD', sp.outputs[0], sp.outputs[1]), sx); v = M('MULTIPLY', sp.outputs[2], sz)
    oi = N.nodes.new('ShaderNodeObjectInfo'); cb = N.nodes.new('ShaderNodeCombineXYZ')
    N.links.new(M('FLOOR', u), cb.inputs[0]); N.links.new(M('FLOOR', v), cb.inputs[1]); N.links.new(M('MULTIPLY', oi.outputs['Random'], 91.), cb.inputs[2])
    w = N.nodes.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '3D'; N.links.new(cb.outputs[0], w.inputs['Vector']); r = w.outputs['Value']
    on = M('GREATER_THAN', r, density); fr = M('MULTIPLY', M('LESS_THAN', M('FRACT', u), .78), M('LESS_THAN', M('FRACT', v), .6))
    N.links.new(M('MULTIPLY', M('MULTIPLY', on, fr), M('MULTIPLY', M('POWER', r, 6.), power)), P.inputs['Emission Strength'])
    P.inputs['Emission Color'].default_value = (.82, .9, 1, 1); return m

def city(rmin=40, rmax=170, n=110, base=-60, arc=(0, 360), hmax=95, power=5, seed=3):
    R = random.Random(seed); m = windows(power=power); red = ledmat(25, RED); G = empty('ville')
    for i in range(n):
        a = math.radians(R.uniform(*arc)); r = lerp(rmin, rmax, R.random() ** .7); w, d = R.uniform(7, 16), R.uniform(7, 16); h = R.uniform(30, hmax) * (1.1 if r > 90 else .85)
        b = box((math.sin(a) * r, math.cos(a) * r, base + h / 2), (w, d, h), m, 0, (0, 0, R.choice((0, .3, .8)))); b.parent = G
        if R.random() < .3: box((math.sin(a) * r, math.cos(a) * r, base + h + 2), (.12, .12, 4), mat('mat', (.02,) * 3)).parent = G; box((math.sin(a) * r, math.cos(a) * r, base + h + 4), (.45,) * 3, red).parent = G
    return G

def studio_floor(z=0, wet=True): return box((0, 0, z - .05), (120, 120, .1), mat('sol', (.014, .015, .017), .08, wet=(1.1, .03, .28) if wet else None))
def garage(rows=8, y0=-5.6, red_p=2.5):
    """Garage ; chaque rangée de tubes a son propre réglage."""
    f = mat('sol', (.018, .019, .021), .1, wet=(1.3, .03, .26)); c = mat('beton', (.05, .052, .056), .55, bump=(3, .35)); r = ledmat(red_p, RED)
    box((0, 6, -.05), (16, 60, .1), f); box((0, 6, 3.6), (16, 60, .2), c); box((0, 24, 1.8), (16, .2, 3.6), c)
    for x in (-6.5, 6.5): box((x, 6, 1.8), (.2, 60, 3.6), c)
    L = []
    for i in range(rows):
        y = y0 + i * 3.6; m = ledmat(9); L.append(emi(m))
        for x in (-3.9, 3.9): box((x, y, 1.75), (.55, .55, 3.5), c, .03); box((x * .91, y + .6, 3.42), (.05, 1.9, .04), m)
        box((0, y + .6, 3.42), (4.4, .05, .04), m)
    for x in (-3.6, 3.6): box((x, 8, .06), (.03, 40, .03), r)
    return L

def smoke(n, size=1.2, dens=.35, seed=0):
    m = bpy.data.materials.new('fumee'); m.use_nodes = True; N = m.node_tree; N.nodes.clear(); A = N.nodes.new; k = N.links.new
    tc = A('ShaderNodeTexCoord'); nz = A('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 5; nz.noise_dimensions = '4D'
    oi = A('ShaderNodeObjectInfo'); mw = A('ShaderNodeMath'); mw.operation = 'MULTIPLY'; mw.inputs[1].default_value = 50; k(oi.outputs['Random'], mw.inputs[0]); k(mw.outputs[0], nz.inputs['W']); k(tc.outputs['Object'], nz.inputs['Vector'])
    ln = A('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; k(tc.outputs['Object'], ln.inputs[0])
    a = A('ShaderNodeMapRange'); a.inputs['From Min'].default_value = 1; a.inputs['From Max'].default_value = .1; a.interpolation_type = 'SMOOTHSTEP'; k(ln.outputs['Value'], a.inputs['Value'])
    b = A('ShaderNodeMapRange'); b.inputs['From Min'].default_value = .38; b.inputs['From Max'].default_value = .72; k(nz.outputs[0], b.inputs['Value'])
    x = A('ShaderNodeMath'); x.operation = 'MULTIPLY'; k(a.outputs[0], x.inputs[0]); k(b.outputs[0], x.inputs[1])
    y = A('ShaderNodeMath'); y.operation = 'MULTIPLY'; k(x.outputs[0], y.inputs[0]); y.inputs[1].default_value = dens
    y2 = A('ShaderNodeMath'); y2.operation = 'MULTIPLY'; k(y.outputs[0], y2.inputs[0]); k(oi.outputs['Alpha'], y2.inputs[1])
    d = A('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (.75, .78, .82, 1); tl = A('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value = (.75, .78, .82, 1); ad = A('ShaderNodeMixShader'); k(d.outputs[0], ad.inputs[1]); k(tl.outputs[0], ad.inputs[2])
    t = A('ShaderNodeBsdfTransparent'); mx = A('ShaderNodeMixShader'); k(y2.outputs[0], mx.inputs[0]); k(t.outputs[0], mx.inputs[1]); k(ad.outputs[0], mx.inputs[2]); o = A('ShaderNodeOutputMaterial'); k(mx.outputs[0], o.inputs[0])
    me = bpy.data.meshes.new('q'); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m); S = []
    bpy.context.scene.cycles.transparent_max_bounces = 14
    for i in range(n):
        q = add(bpy.data.objects.new('fum', me)); q.visible_shadow = False; q.visible_glossy = False
        c = q.constraints.new('COPY_ROTATION'); c.target = bpy.context.scene.camera; tr(q); S.append(q)
    return S

def shards(n, m, s=.04, seed=0):
    R = random.Random(seed); S = []
    for v in range(4):
        me = bpy.data.meshes.new('ecl'); p = [(R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-.4, .4)) for _ in range(4)]; me.from_pydata(p, [], [(0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)]); me.materials.append(m); S.append(me)
    O = []
    for i in range(n):
        o = add(bpy.data.objects.new('ecl', S[i % 4])); o.scale = (s * R.uniform(.25, 1.2),) * 3; tr(o); O.append((o, R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1), R.random()))
    return O

def cylinder(r, d, loc, m, axis='Y', v=96, bev=.01):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, vertices=v, location=loc, rotation=(math.pi / 2, 0, 0) if axis == 'Y' else (0, 0, 0)); c = bpy.context.object; c.data.materials.append(m)
    b = c.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 3; b.limit_method = 'ANGLE'; bpy.ops.object.shade_auto_smooth(angle=.6); return c

def brilliant():
    bm = bmesh.new(); n = 8; c = lambda r, i, z: bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z))
    top = [c(.55, i, .34) for i in range(n)]; mid = [c(1, i + .5, 0) for i in range(n)]; b = bm.verts.new((0, 0, -.85)); bm.faces.new(top)
    for i in range(n): j = (i + 1) % n; bm.faces.new((top[i], mid[i], top[j])); bm.faces.new((mid[i], mid[j], top[j])); bm.faces.new((mid[j], mid[i], b))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('dia'); bm.to_mesh(me); me.materials.append(diamond()); return me

# ---------- scènes : chacune renvoie update(t local, T global, k avancement 0-1) ----------
def s01():
    L = garage(red_p=0.0); root, o, R = car(0); wheels(o)(0); h = emi(R['Headlight']); B = [energy(x) for x in beams(root, 0)]
    rim = [energy(area((x, .5, 2.6), (0, 0, .8), (.25, 5), 0, ICE)) for x in (-3, 3)]
    c, g = cam(lens=50)
    def up(t, T, k):
        on = 0 if t < .23 else (.5 if t < .29 else .05 if t < .40 else .8 if t < .47 else .1 if t < .55 else 1) * (1 + .8 * math.exp(-max(t - .72, 0) * 6) * (t >= .72))
        h.default_value = 70 * on
        for x in B: x.data.energy = 260 * on
        for x in rim: x.data.energy = 130 * ease((t - .6) / .5)
        for s in L: s.default_value = 0
        c.location = mix((0, -9.2, .55), (0, -6.4, .5), inn(k, 2)); g.location = (0, 0, .28); c.data.lens = 46
    return up

def s02():
    L = garage(rows=8); root, o, R = car(38); root.rotation_euler[2] = math.radians(-32); wheels(o)(0, .25)
    area((-3.4, -3.2, 2.8), (0, -.4, .6), (.35, 5), 190, ICE); area((3.6, -.5, 2.6), (0, 0, .7), (.3, 5.5), 380); area((0, 5, 2), (0, 2, .8), (4, .3), 22, RED); area((-2.5, -6.5, 1.6), (0, -1, .5), (3, .5), 55, ICE)
    c, g = cam(lens=48, fstop=2)
    def up(t, T, k):
        for i, s in enumerate(L):
            q = t - (len(L) - 1 - i) * .085; s.default_value = 9 * (0 if q < 0 else 1 + 1.5 * math.exp(-q * 14)) + 2.5 * pulse(T, 10) * (q > .3)
        e = out(t / 1.98, 2.2); c.location = mix((-4.4, -8.4, .22), (.5, -10.4, .85), e); g.location = mix((.2, 0, .1), (-.1, 0, .36), e)
    return up

def penthouse(sofa=False):
    f = mat('marbre', (.02, .021, .023), .07, wet=(.8, .03, .14)); fr = mat('montant', (.02, .02, .022), .25, 1); blk = mat('mur', (.02, .021, .023), .5)
    box((0, 0, -.05), (16, 14, .1), f); box((0, 0, 4.25), (16, 14, .1), blk)
    for x in (-7, -4.2, -1.4, 1.4, 4.2, 7): box((x, 7, 2.1), (.09, .16, 4.2), fr)
    box((0, 7, .06), (16, .2, .12), fr); g = ledmat(6)
    for y in (6.4, 0): box((0, y, 4.17), (13, .05, .04), g)
    box((0, 6.3, .015), (13, .035, .02), ledmat(2.5, RED)); city(45, 190, 120, -75, (-75, 75), 115, 7)
    if sofa:
        obs = load('GlamVelvetSofa/glTF-Binary/GlamVelvetSofa.glb'); v = mat('velours', (.012, .012, .014), .5, coat=.35, coat_rough=.25); r = empty('sofa')
        for o in obs:
            if o.type == 'MESH':
                for i, s in enumerate(o.material_slots): s.material = chrome(.7, .1) if any(w in (s.material.name.lower()) for w in ('leg', 'metal', 'gold')) else v
            if o.parent is None: o.parent = r
        r.scale = (1.25,) * 3; r.location = (0, 3.4, 0); return r

def s03():
    penthouse(); bpy.ops.mesh.primitive_torus_add(major_radius=.62, minor_radius=.2, major_segments=160, minor_segments=48); tor = bpy.context.object; bpy.ops.object.shade_smooth(); tor.data.materials.append(chrome(.75, .04)); tr(tor)
    bm = tor.data; import mathutils
    for v in bm.vertices:                               # anneau torsadé
        a = math.atan2(v.co.y, v.co.x); r = Vector((math.cos(a), math.sin(a), 0)); p = v.co - r * .62; u, z = p.dot(r), p.z; c_, s_ = math.cos(a * 1.0), math.sin(a * 1.0); u, z = u * .45, z * 1.35; v.co = r * (.62 + u * c_ - z * s_) + Vector((0, 0, u * s_ + z * c_))
    cylinder(.42, .75, (0, 0, .375), mat('socle', (.02, .02, .022), .12, coat=1), 'Z')
    area((-3, -2, 3.4), (0, 0, 1.3), (.4, 4), 160, ICE); area((3, .5, 2.6), (0, 0, 1.3), (.3, 3), 130); area((1.5, 3, .5), (0, 0, 1.2), (1.4, .2), 40, RED)
    c, g = cam(lens=34, fstop=2.2)
    def up(t, T, k):
        e = out(k, 2.4); tor.location = (0, 0, 1.42); tor.rotation_euler = (math.pi / 2, 0, .4 + t * .9)
        c.location = mix((.9, -1.3, 1.5), (-.5, -4.9, 1.55), e); g.location = mix((.1, 0, 1.6), (0, 0, 1.5), e); c.data.lens = lerp(40, 34, e)
    return up

def s04():
    root, o, R = car(0); wheels(o)(0); studio_floor(); h = emi(R['Headlight'])
    # peinture acier brossé pour l'effet « armure »
    P = R['Paint 1'].node_tree.nodes['Principled BSDF'].inputs; P['Base Color'].default_value = (.17, .175, .185, 1); P['Roughness'].default_value = .2
    parts = [('BodyPanelsColor2', (0, 0, -1.2)), ('BodyRearPanelsColor1', (0, 4.5, 1.6)), ('BodyPillars', (0, 0, 4)), ('BodyRoofPanel', (0, .4, 4.5)), ('BodyDoorLColor1', (4.5, 0, .4)), ('BodyDoorRColor1', (-4.5, 0, .4)), ('BodyHood', (0, -1.2, 4.2))]
    when = [.0, .0, .49, .49, .98, .98, 1.46]; bpy.context.view_layer.update(); A = []
    for (n, off), w in zip(parts, when):
        x = o[n]; A.append((x, x.matrix_basis.to_translation().copy(), x.parent.matrix_world.to_3x3().inverted() @ Vector(off), w)); tr(x)
    for n in ('BodyWindshield', 'BodyWindshieldGasket', 'BodyWindshieldWipers', 'BodyWindshieldWipersBase'): x = o[n]; A.append((x, x.matrix_basis.to_translation().copy(), x.parent.matrix_world.to_3x3().inverted() @ Vector((0, 0, 4.4)), .49)); tr(x)
    area((-4, -3, 3.6), (0, 0, .6), (.5, 6), 700, ICE); area((0, -6, 2.2), (0, -1, .5), (3.5, .5), 160, ICE); area((4, -1, 3), (0, 0, .7), (.4, 6), 380); area((0, 0, 5), (0, 0, .5), (1, 6), 260, ICE); area((0, 6, 1.6), (0, 0, .6), (6, .4), 160, RED)
    fl = energy(area((0, -3, 4), (0, 0, .5), (3, 3), 0)); c, g = cam(lens=34)
    sp = shards(70, ledmat(30, (1, .75, .6)), .016, 5); spots_ = [(.0, (0, 1.4, .5)), (.49, (0, 0, 1.15)), (.98, (0, 0, .6)), (1.46, (0, -2, .6))]
    def up(t, T, k):
        for x, b, d, w in A: x.location = b + d * (1 - inn((t - w + .36) / .36, 3)) 
        last = max([w for w, _ in spots_ if w <= t], default=0); fl.data.energy = 700 * math.exp(-(t - last) * 12); h.default_value = 60 * (t >= 1.46) * (1 + 2 * math.exp(-(t - 1.46) * 8))
        p = dict(spots_)[last]; q = t - last
        for s, a, b, e, r in sp: s.location = Vector(p) + Vector((a * 1.1 * (1 + q * 4), b * .8 * (1 + q * 3), abs(e) * q * 5 - 5 * q * q)) if q < .42 else (0, 0, -9); s.rotation_euler = (a * q * 20, b * q * 20, 0)
        a = math.radians(lerp(-62, -8, ease(k))); r = lerp(8.8, 7.8, k); sh = .03 * math.exp(-q * 14) * math.sin(q * 90)
        c.location = (math.sin(a) * r, -math.cos(a) * r, lerp(2.4, .8, ease(k)) + sh); g.location = (0, 0, .15 + sh)
    return up

def s05():
    studio_floor(); st = mat('acier', (.30, .31, .33), .2, 1); ch = chrome(.75, .07); bl = black_chrome(); wall = mat('blinde', (.035, .036, .04), .32, 1, bump=(6, .06))
    import mathutils
    for x, z, w, h in ((-3.4, 2, 3.6, 5), (3.4, 2, 3.6, 5), (0, 4.4, 3.4, 1.2), (0, -.1, 3.4, .7)): box((x, 0, z), (w, .7, h), wall, .03)
    for r_, y in ((1.72, -.38), (1.62, -.42)):
        bpy.ops.mesh.primitive_torus_add(major_radius=r_, minor_radius=.1, major_segments=128, minor_segments=20, location=(0, y, 2), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(ch); bpy.ops.object.shade_smooth()
    hinge = tr(empty('charniere', (-1.75, -.45, 2))); D = []
    D.append(cylinder(1.56, .5, (0, -.45, 2), st, bev=.05)); D.append(cylinder(1.25, .12, (0, -.74, 2), bl, bev=.03)); D.append(cylinder(.5, .2, (0, -.84, 2), ch, bev=.04))
    for i in range(16): a = i * math.pi / 8; D.append(cylinder(.07, .16, (1.4 * math.sin(a), -.74, 2 + 1.4 * math.cos(a)), ch, v=32))
    bolts = [cylinder(.09, .34, (1.60 * math.sin(a), -.35, 2 + 1.60 * math.cos(a)), ch, v=32) for a in [i * math.pi / 6 for i in range(12)]]
    vol = tr(empty('volant', (0, -1.0, 2))); V = []
    bpy.ops.mesh.primitive_torus_add(major_radius=.62, minor_radius=.05, major_segments=96, minor_segments=16, location=(0, -1.0, 2), rotation=(math.pi / 2, 0, 0)); V.append(bpy.context.object); bpy.ops.object.shade_smooth(); V[-1].data.materials.append(ch)
    for i in range(3): V.append(box((0, -1.0, 2), (1.24, .06, .08), ch, .02, (0, i * math.pi / 3, 0)))
    bpy.context.view_layer.update()
    for x in V: m = x.matrix_world.copy(); x.parent = vol; x.matrix_parent_inverse = vol.matrix_world.inverted()
    for x in D + bolts + [vol]: x.parent = hinge; x.matrix_parent_inverse = hinge.matrix_world.inverted()
    # chambre forte
    box((0, 3.6, 2), (4.2, .1, 4.2), wall); ing = mat('lingot', (.62, .63, .65), .16, 1); cell = ledmat(5)
    for z in (.62, 1.45, 2.28, 3.1): 
        box((0, 3, z), (3.6, 1, .04), bl); box((0, 2.5, z - .03), (3.4, .02, .02), cell)
        for x in np.arange(-1.3, 1.4, .37): 
            for j in range(2): box((x, 2.75, z + .09 + j * .14), (.3, .55, .12), ing, .02)
    inr = energy(area((0, 1.0, 3.6), (0, 2.6, 1.6), (3, 1), 200, ICE)); area((0, .8, .5), (0, 3, 2), (3, .3), 50, RED); area((-3.5, -4, 4), (0, 0, 2), (.4, 4), 260, ICE); area((3.5, -4, 2), (0, 0, 2), (.35, 4), 200); area((0, -5, 4.6), (0, 0, 2), (3, .5), 90)
    c, g = cam(lens=36)
    def up(t, T, k):
        vol.rotation_euler = (0, -5 * ease(t / .55), 0); op = ease((t - .5) / .95); hinge.rotation_euler = (0, 0, -math.radians(112) * op); inr.data.energy = 60 + 500 * op
        c.location = mix((.5, -7.4, 1.5), (.25, -1.5, 2.0), .22 * out(t / .5, 2) + .78 * inn((t - .55) / 1.35, 2.2)); g.location = mix((0, 0, 1.9), (0, 3, 1.75), op)
    return up

def s06():
    root, o, R = car(30); wheels(o)(0); studio_floor(); h = emi(R['Headlight']); R['Paint 1'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .1
    area((-3, -4, 2.8), (0, -2, .6), (.25, 4), 150, ICE); area((0, -3.2, 3.2), (0, -1.9, .6), (3.5, .25), 120); area((3, -2.5, 1.8), (.6, -2, .5), (.25, 3), 160, ICE); area((0, -5.5, 2.2), (0, -2, .5), (4, .6), 110, ICE); red = tr(area((0, -4.8, .9), (0, -2, .6), (.22, 2.2), 90, RED))
    c, g = cam(lens=62, fstop=1.6)
    def up(t, T, k):
        e = lerp(k, ease(k), .7); x = lerp(-1.25, 1.0, e); c.location = (x * 1.05 - .25, -3.75 - .25 * math.sin(k * math.pi), lerp(.92, .66, e)); g.location = (x * .72, -2.15, .60 - .10); red.location.x = lerp(-3, 3, ease(k)); h.default_value = 26 + 40 * pulse(T, 9)
    return up

def watch():
    from scenes_test import scene_watch
    scene_watch(); o = bpy.data.objects
    s = o['Backplate Khronos']; s.hide_render = False
    for sl in s.material_slots: sl.material = mat('fond', (.3, .31, .33), .25, 1)
    return o
def s07():
    o = watch(); sc = bpy.context.scene; old = sc.camera; sec = tr(o['Hand Seconds']); sec.rotation_mode = 'QUATERNION'; b = sec.matrix_world.copy(); par = sec.parent; bpy.context.view_layer.update()
    c, g = cam(lens=52); old.data.dof.use_dof = False; area((4, 7, 3), (0, 0, 0), (.6, 6), 600, ICE); Pw = par.matrix_world.inverted()
    def up(t, T, k):
        n = len([x for x in BEATS if 10.49 < x <= T + 1e-3]); q = T - max(x for x in BEATS if x <= T + 1e-3); a = (n - 1 + back(q / .16, 2.2)) * 30
        M = Pw @ Matrix.Rotation(math.radians(a), 4, 'Y') @ b; l, r, s = M.decompose(); sec.location, sec.rotation_quaternion, sec.scale = l, r, s
        e = 1 - (1 - clamp(t / 1.15)) ** 3.2; th = math.radians(-14 - 360 * (1 - e) + 16 * clamp((t - .9) / 1.1)); r = lerp(16, 11.6, e) - 2.6 * inn((t - 1.2) / .75, 2)
        c.location = (math.sin(th) * r, -math.cos(th) * r, lerp(4.5, 1.3, e)); g.location = (0, -.4, lerp(.2, -.55, e))
    return up

def s08(b=False):
    root, o, R = car(30, RED); turn = wheels(o); studio_floor(); dm = mat('disque', (.2, .008, .005), .35, .6, emit=(1, .016, .006), power=5); D = emi(dm)
    for n in o:
        if n.endswith('BrakeDisc'):
            for s in o[n].material_slots: s.material = dm
    area((3.8, -3.6, 2.4), (1, -1.3, .5), (.3, 4), 190, ICE); area((4.2, 1.8, 1.8), (1, .5, .5), (.3, 4), 230); area((2, 0, 3.4), (1, 0, .4), (.4, 6), 150, ICE); area((3, 4.5, .8), (1, 1.3, .3), (2, .3), 70, RED)
    c, g = cam(lens=50 if not b else 40, fstop=2.8); S = smoke(16 if not b else 22, dens=.5); R_ = random.Random(4); P = [(R_.random(), R_.uniform(-1, 1), R_.uniform(0, 1), R_.uniform(.6, 1.3)) for _ in S]; hub = Vector((1.0, 1.31, .05)) if b else Vector((1.0, -1.49, .05))
    def up(t, T, k):
        turn(6 * t + 26 * t * t if not b else 30 + 62 * t, .18 if not b else 0); D.default_value = 3 + 9 * inn(k, 1.5) + 5 * pulse(T)
        for q, (ph, x, z, s) in zip(S, P):
            u = (ph + t * 1.1) % 1; q.location = hub + Vector((.12 + x * .3 + u * .3, .35 + u * 2.4, .12 + z * .5 * u + u * .5)); q.scale = (s * (.25 + u * .95),) * 3; a = math.sin(u * math.pi) * ease(t / .5 if not b else 1); q.color = (1, 1, 1, a); q.keyframe_insert('color', frame=round(T * FPS))
        if not b: c.location = mix((3.7, -3.3, .75), (2.75, -2.1, .42), ease(k)); g.location = mix((1, -1.2, .42), (1, -1.49, .30), k)
        else: c.location = mix((2.9, 3.4, .22), (3.5, 2.2, .4), k); g.location = (1.0, .95, .36)
    return up
def s08a(): return s08()
def s08b(): return s08(True)

def s09():
    root, o, R = car(34); turn = wheels(o); fl = mat('route', (.02, .021, .023), .12, wet=(.5, .06, .3)); box((0, 0, -.05), (14, 400, .1), fl); G = tr(empty('tunnel')); w = mat('paroi', (.014, .0145, .016), .42, .3)
    for x in (-5.1, 5.1): box((x, 0, 2.5), (.2, 400, 5), w)
    box((0, 0, 5), (10.4, 400, .2), w); led = ledmat(5.5); red = ledmat(5, RED); col = mat('arche', (.04, .041, .045), .25, .8); dash = mat('ligne', (.6, .62, .65), .4)
    me = {}
    for i in range(48):
        y = -40 + i * 6.0
        for n, p, s, m in (('h', (0, y, 4.8), (7, .1, .06), led), ('l', (-4.85, y, 2.4), (.06, .1, 4.6), led), ('r', (4.85, y, 2.4), (.06, .1, 4.6), led)):
            if n in me: q = add(bpy.data.objects.new(n, me[n])); q.location = p
            else: q = box(p, s, m); me[n] = q.data
            q.parent = G
        for x in (-1.75, 1.75):
            if 'd' in me: q = add(bpy.data.objects.new('d', me['d'])); q.location = (x, y, .004)
            else: q = box((x, y, .004), (.1, 2.0, .008), dash); me['d'] = q.data
            q.parent = G
    for x in (-4.95, 4.95): box((x, 0, .5), (.04, 400, .05), red)
    area((0, 0, 4.4), (0, 0, .5), (2.5, 5), 160, ICE); area((-4, -4, 1.6), (0, -1, .5), (.3, 4), 80, ICE); c, g = cam(lens=30)
    def dist(t): return 24 * t + 16 * t * t * .8 if t < .97 else 24 * t + 16 * .97 ** 2 * .8 + 25 * (t - .97)
    def up(t, T, k):
        d = dist(t); G.location.y = d - 28; turn(d / .38); e = ease((t - .35) / 1.15); a = math.radians(lerp(165, 18, e)); r = lerp(6.6, 7.0, e) - 1.6 * math.sin(e * math.pi); j = .012 * math.sin(t * 71)
        root.location = (.05 * math.sin(t * 5), 0, .006 * math.sin(t * 60)); c.location = (math.sin(a) * r * (.62 if e < 1 else .62), -math.cos(a) * r, lerp(1.5, .6, e) + j); g.location = (0, 0, .42); c.data.lens = lerp(26, 34, e)
    return up

def s10():
    root, o, R = car(18); wheels(o)(0); R['Paint 1'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .035; R['Paint 1'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.16, .165, .175, 1)
    studio_floor(); V = tr(city(24, 110, 130, -8, (0, 360), 70, 9, 8)); G = tr(empty('defile')); led = ledmat(12); red = ledmat(6, RED)
    for i in range(26): box((0, i * 3.4 - 60, 6.5), (5.5, .16, .05), red if i % 5 == 2 else led).parent = G
    area((-3, -4, 3), (0, -1.6, .8), (.2, 4), 60, ICE); c, g = cam(lens=34)
    def up(t, T, k):
        G.location.y = 16 * t; V.rotation_euler[2] = .22 * t; e = ease(k); c.location = mix((-1.5, -3.7, 1.75), (1.0, -3.1, 1.35), e); g.location = mix((.15, -1.5, .55), (-.1, -1.2, .75), e)
        c.constraints[0].influence = 1; c.data.lens = 34 - 6 * math.sin(k * math.pi)
    return up

def s11():
    studio_floor(); wall = mat('mur', (.03, .031, .034), .4, .6, bump=(5, .1)); st = mat('porte', (.13, .135, .145), .22, 1, bump=(9, .03))
    for x, z, w, h in ((-4.2, 2.6, 4, 6), (4.2, 2.6, 4, 6), (0, 5.2, 4.6, 1.4)): box((x, .15, z), (w, .6, h), wall, .03)
    R_ = random.Random(11); nx, nz = 9, 10; W, H = 4.4, 4.5
    P = {(i, j): ((i / nx - .5) * W + (R_.uniform(-.17, .17) if 0 < i < nx else 0), j / nz * H + (R_.uniform(-.16, .16) if 0 < j < nz else 0)) for i in range(nx + 1) for j in range(nz + 1)}; F = []
    for i in range(nx):
        for j in range(nz):
            q = [P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]]
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])) if R_.random() < .6 else (q,):
                cx, cz = sum(p[0] for p in tri) / len(tri), sum(p[1] for p in tri) / len(tri); n = len(tri); v = [(p[0] - cx, y, p[1] - cz) for y in (-.09, .09) for p in tri]
                me = bpy.data.meshes.new('ecl'); me.from_pydata(v, [], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(a + n, (a + 1) % n + n, (a + 1) % n, a) for a in range(n)]); me.materials.append(st); f = tr(add(bpy.data.objects.new('ecl', me)))
                dv = Vector((cx, 0, cz - 1.0)); r = dv.length; F.append((f, Vector((cx, 0, cz)), Vector((cx * R_.uniform(1.0, 2.0), -R_.uniform(3.2, 8) / (1 + .5 * r), (cz - 1.0) * R_.uniform(.7, 1.6) + R_.uniform(.2, 1.4))), Vector((R_.gauss(0, 3), R_.gauss(0, 2), R_.gauss(0, 3))), r))
    ch = chrome(.7, .1)
    for x in (-.22, .22):
        h_ = tr(box((x, -.2, 1.9), (.07, .07, 1.5), ch, .02)); F.append((h_, Vector((x, -.2, 1.9)), Vector((x * 5, -9, 1.2)), Vector((2, 1, x * 9)), .3))
    for x in (-1.1, 1.1):
        for z in (.75, 2.15, 3.55): h_ = tr(box((x, -.13, z), (1.7, .06, 1.05), mat('pan', (.09, .094, .1), .2, 1), .025)); F.append((h_, Vector((x, -.13, z)), Vector((x * 2.2, -6 - abs(x), (z - 1) * 1.3)), Vector((R_.gauss(0, 3), R_.gauss(0, 2), R_.gauss(0, 2))), .6))
    seam = tr(box((0, -.10, 2.2), (.014, .02, 4.4), ledmat(5, RED))); F.append((seam, Vector((0, -.10, 2.2)), Vector((0, 30, 0)), Vector((0, 0, 0)), 0)); area((0, -6, 5.2), (0, 0, 2.2), (4, .5), 260, ICE)
    root, o, R = car(60); turn = wheels(o); tr(root); B = [energy(x) for x in beams(root, 900)]; back_ = energy(area((0, 8, 3), (0, 0, 2), (5, 4), 900, ICE)); rd = energy(area((0, 5, 4.6), (0, 0, 1), (4, 1), 260, RED))
    area((-3.5, -5, 4), (0, 0, 2), (.4, 5), 240, ICE); area((3.6, -5, 2.5), (0, 0, 2), (.35, 4), 190); sp = shards(110, ledmat(24, (1, .8, .66)), .02, 2); c, g = cam(lens=33); hit = .46
    def up(t, T, k):
        q = t - hit; s = 0 if q < 0 else (q if q < .22 else .22 + (q - .22) * .16 if q < 1.2 else .22 + .98 * .16)          # impact, ralenti, quasi-arrêt
        for f, p, v, w, r in F:
            u = max(s - r * .022, 0) * 2.3; f.location = p + v * u + Vector((0, 0, -1.6 * u * u)); f.rotation_euler = w * u
            if q < 0: f.location.y += -.05 * math.exp(-r) * (1 if t > .30 else 0)
        root.location = (0, lerp(9.5, 5.0, inn(t / hit, 2)) if q < 0 else 5.0 - 2.6 * out(s * 3, 2), 0); turn(t * 8)
        on = 1 if q >= 0 else .15
        for x in B: x.data.energy = 900 * on
        back_.data.energy = 900 * on + 2500 * math.exp(-q * 9) * (q >= 0); rd.data.energy = 260 * on
        for x, a, b, e, r in sp: x.location = (a * .5 + a * 5 * s, -.2 - abs(b) * 12 * s, 1.2 + e * .5 + e * 4 * s - 2 * s * s) if q >= 0 else (0, 3, -8); x.rotation_euler = (a * s * 30, b * s * 30, 0)
        sh = .06 * math.exp(-q * 7) * math.sin(q * 80) if q >= 0 else 0; c.location = (sh, lerp(-8.6, -8.0, k) - .5 * out(max(q, 0) * 4), 1.3 + sh * .7); g.location = (0, 0, 1.75)
    return up

def s12a():
    penthouse(True); d = mat('porte', (.42, .43, .45), .16, 1); fr = black_chrome(); L = tr(box((-.75, -4.2, 1.6), (1.5, .08, 3.2), d, .01)); Rr = tr(box((.75, -4.2, 1.6), (1.5, .08, 3.2), d, .01))
    for x in (-2.6, 2.6): box((x, -4.3, 1.9), (2.2, .3, 4.4), fr, .02)
    box((0, -4.3, 3.6), (3.4, .3, .8), fr, .02); box((0, -4.48, 3.42), (1.6, .02, .03), ledmat(9, RED)); box((0, -7, 4), (3, .1, .05), ledmat(5))
    for x in (-1.6, 1.6): box((x, -6.4, 2), (.04, .04, 4), ledmat(7))
    area((0, 2.2, 4), (0, 3.4, .5), (3, 1), 420, ICE); area((-4, 2, 1.8), (0, 3.4, .6), (.3, 3), 330, ICE); area((0, -7.5, 2.2), (0, -4, 1.6), (2, 2), 45, ICE); area((3.6, 5, .5), (0, 3.4, .5), (.3, 2), 45, RED); c, g = cam(lens=34)
    def up(t, T, k):
        e = ease((t - .06) / .55) * 1.42; L.location.x = -.75 - e; Rr.location.x = .75 + e; c.location = mix((0, -8.6, 1.45), (0, -1.0, 1.05), inn(k, 1.4)); g.location = mix((0, 0, 1.5), (0, 3.4, .75), k)
    return up

def ingot(m):
    v = [(-.5, -1, 0), (.5, -1, 0), (.5, 1, 0), (-.5, 1, 0), (-.38, -.88, .42), (.38, -.88, .42), (.38, .88, .42), (-.38, .88, .42)]; me = bpy.data.meshes.new('lingot'); me.from_pydata(v, [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); me.materials.append(m); return me
def s12b():
    studio_floor(wet=False); m = mat('platine', (.68, .69, .71), .13, 1, bump=(30, .02)); me = ingot(m); O = []; R_ = random.Random(2)
    for L_ in range(6):
        n = 6 - L_
        for i in range(n):
            for j in range(3):
                o = add(bpy.data.objects.new('l', me)); b = o.modifiers.new('b', 'BEVEL'); b.width = .035; b.segments = 3; o.location = ((i - (n - 1) / 2) * 1.08, j * 2.08 - 2.08, L_ * .43); tr(o); O.append((o, o.location.copy(), L_ * .055 + R_.random() * .05))
    area((-5, -5, 5), (0, 0, 1), (.5, 6), 620, ICE); area((5, -4, 3), (0, 0, 1), (.4, 6), 520); area((0, -7, 6), (0, 0, 1), (5, .5), 260, ICE); area((2, 7, 2), (0, 0, 1), (6, .4), 300, RED); c, g = cam(lens=44, fstop=2.8)
    def up(t, T, k):
        for o, p, d in O: q = inn((t - d) / .16, 2); o.location = p + Vector((0, 0, 5.5 * (1 - q)))
        a = math.radians(lerp(-48, 16, out(k, 2))); r = lerp(10.5, 12.0, k); c.location = (math.sin(a) * r, -math.cos(a) * r, lerp(1.0, 2.9, out(k, 2))); g.location = (0, -.5, lerp(1.2, .8, k))
    return up

def tube(rings, m, name='t'):
    """rings : liste de contours (même nombre de points) -> surface lisse."""
    n = len(rings[0]); v = [p for r in rings for p in r]; f = [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(len(rings) - 1) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(m); o = add(bpy.data.objects.new(name, me)); bpy.context.view_layer.objects.active = o
    for p in me.polygons: p.use_smooth = True
    return o
def s12c():
    from mathutils import noise
    studio_floor(); ny = mat('nylon', (.006, .006, .007), .24, 0, coat=.8, coat_rough=.12, bump=(26, .1)); ch = chrome(.75, .06); N = 144; G = tr(empty('buste'))
    def quilt(s, n): return abs(math.sin(math.pi * s * n)) ** .55
    def wr(p, a): return a * noise.noise(Vector((p[0] * 4, p[1] * 4, p[2] * 7))) + a * .25 * noise.noise(Vector(p) * 11)
    def prof(s):     # demi-largeur, demi-profondeur
        ks = [(0, .43, .27), (.08, .47, .30), (.35, .48, .31), (.65, .53, .33), (.82, .52, .31), (.92, .40, .26), (1, .20, .19)]
        for (a, w1, d1), (b, w2, d2) in zip(ks, ks[1:]):
            if s <= b: e = (s - a) / (b - a); e = e * e * (3 - 2 * e); return lerp(w1, w2, e), lerp(d1, d2, e)
        return ks[-1][1:]
    rings = []; H = 1.25; M = 190
    for i in range(M + 1):
        s = i / M; w, d = prof(s); q = quilt(s, 8) * .036 - .01; r = []
        for j in range(N):
            a = 2 * math.pi * j / N; x, y = math.cos(a), math.sin(a); e = 2 / 2.5; X = math.copysign(abs(x) ** e, x); Y = math.copysign(abs(y) ** e, y); p = (X * w, Y * d, .5 + s * H); k = q + wr(p, .03); r.append((X * (w + k), Y * (d + k), p[2] + .012 * noise.noise(Vector((x * 3, y * 3, s * 9)))))
        rings.append(r)
    J = [tube(rings, ny, 'torse')]
    for sg in (-1, 1):
        rs = []; pts = [Vector((sg * .36, 0, 1.53)), Vector((sg * .60, 0, 1.46)), Vector((sg * .66, -.02, 1.0)), Vector((sg * .60, -.16, .56))]
        for i in range(151):
            s = i / 150; b = [(1 - s) ** 3, 3 * s * (1 - s) ** 2, 3 * s * s * (1 - s), s ** 3]; c0 = sum((p * w for p, w in zip(pts, b)), Vector()); d = [3 * (1 - s) ** 2, 6 * s * (1 - s), 3 * s * s]; tn = sum(((pts[n + 1] - pts[n]) * d[n] for n in range(3)), Vector()).normalized(); u = tn.cross(Vector((0, 1, 0))).normalized(); v = tn.cross(u); R_ = lerp(.20, .135, s) * (1 if s < .95 else .82) + quilt(s, 7) * .03 - .005
            rs.append([tuple(c0 + (u * math.cos(a) + v * math.sin(a)) * (R_ + wr(tuple(c0 + u * math.cos(a) * .2 + v * math.sin(a) * .2), .03))) for a in [2 * math.pi * j / 72 for j in range(72)]])
        J.append(tube(rs, ny, 'manche'))
    J.append(tube([[(math.cos(a) * (r + quilt(i / 60, 2) * .035), math.sin(a) * (r * .95 + quilt(i / 60, 2) * .035) - .01, 1.70 + z) for a in [2 * math.pi * j / 96 for j in range(96)]] for i in range(61) for r, z in [(lerp(.20, .185, i / 60), i / 60 * .24)]], ny, 'col'))
    zipp = []
    for i in range(0, 118):
        s = i / 117; z = lerp(.52, 1.90, s); y = -(prof(clamp((z - .5) / H))[1] + .085) if z < 1.68 else -.255
        zipp.append((y, z))
    for i in range(3, 115): y = np.mean([p[0] for p in zipp[i - 3:i + 4]]); J.append(box((.006 * (-1) ** i, y - .005, zipp[i][1]), (.036, .03, .007), ch))
    J.append(box((0, -.295, 1.80), (.03, .012, .10), ch, .005)); J.append(cylinder(.095, .62, (0, 0, 1.75), ch, 'Z', bev=.03))
    for x in J: x.parent = G
    cylinder(.05, .6, (0, 0, .25), ch, 'Z'); cylinder(.5, .06, (0, 0, .03), ch, 'Z')
    area((-2.6, -2.4, 3.2), (0, 0, 1.3), (.35, 3.5), 150, ICE); area((2.8, -1.2, 2.2), (0, 0, 1.3), (.3, 3.5), 170); area((0, -2.8, 3.6), (0, 0, 1.5), (2.2, .35), 65, ICE); area((1.6, 2.4, 1.8), (0, 0, 1.4), (.5, 3), 130, RED); area((-1.8, 2.4, 2.2), (0, 0, 1.4), (.4, 3), 130, ICE); c, g = cam(lens=50, fstop=4)
    def up(t, T, k):
        G.rotation_euler[2] = math.radians(lerp(-38, 26, out(k, 2))); e = out(t / .9, 3); c.location = mix((.4, -1.55, 1.72), (0, -4.5, 1.25), e) + Vector((0, .5 * inn((t - 1) / 1, 2), 0)); g.location = mix((0, -.1, 1.65), (0, 0, 1.15), e)
    return up

def s13a():
    studio_floor(); m = bpy.data.materials.new('disque'); m.use_nodes = True; N = m.node_tree; P = N.nodes['Principled BSDF']; P.inputs['Base Color'].default_value = (.74, .75, .77, 1); P.inputs['Metallic'].default_value = 1; P.inputs['Roughness'].default_value = .2; P.inputs['Anisotropic'].default_value = .85
    tg = N.nodes.new('ShaderNodeTangent'); tg.direction_type = 'RADIAL'; tg.axis = 'Z'; N.links.new(tg.outputs[0], P.inputs['Tangent'])
    tc = N.nodes.new('ShaderNodeTexCoord'); w = N.nodes.new('ShaderNodeTexWave'); w.wave_type = 'RINGS'; w.rings_direction = 'Z'; w.inputs['Scale'].default_value = 14; b = N.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .16; b.inputs['Distance'].default_value = .01; N.links.new(tc.outputs['Object'], w.inputs['Vector']); N.links.new(w.outputs['Color'], b.inputs['Height']); N.links.new(b.outputs[0], P.inputs['Normal'])
    lab = mat('label', (.012, .012, .014), .2, coat=1); red = mat('lis', (.4, .004, .003), .25, emit=RED, power=1.2); ch = chrome(.8, .05); D = []
    for p in ((-.42, .9, 2.95), (.42, 0, 1.95), (-.3, -.9, .98)):
        G = tr(empty('d')); 
        for x in (cylinder(.95, .035, (0, 0, 0), m, 'Z', 192, .008), cylinder(.33, .045, (0, 0, 0), lab, 'Z'), cylinder(.345, .040, (0, 0, 0), red, 'Z'), cylinder(.05, .08, (0, 0, 0), ch, 'Z', 48)): x.parent = G
        t_ = text('L2B', 'saira-condensed-latin-900-normal', .24, ch, .004, .001, (0, .17, .024), (0, 0, 0)); t_.parent = G; bpy.ops.mesh.primitive_torus_add(major_radius=.97, minor_radius=.03, major_segments=160, minor_segments=16); q = bpy.context.object; bpy.ops.object.shade_smooth(); q.data.materials.append(ch); q.parent = G; D.append((G, Vector(p)))
    area((-3.4, -3.4, 4), (0, 0, 2), (.5, 5), 150, ICE); area((3.5, -2.5, 2.6), (0, 0, 2), (.4, 5), 130); area((0, -5, 5), (0, 0, 2), (3, .4), 80); area((0, 4, 2), (0, 0, 2), (4, .4), 210, RED); W = [0, .51, .97]; fl = energy(area((0, -4, 3), (0, 0, 2), (2, 2), 0)); c, g = cam(lens=44)
    def up(t, T, k):
        for (G, p), w0 in zip(D, W):
            q = t - w0 + .12; e = back(q / .34, 1.6) if q > 0 else 0; G.location = p + Vector((0, 2.5 * (1 - e), -.8 * (1 - e))); G.scale = (max(e, .001),) * 3; G.rotation_euler = (math.pi / 2 - .06, 0, .3 * math.sin(t * 2 + p.x * 3))
            G.rotation_euler[1] += (1 - clamp(e)) * 3
        l = max([w for w in W if w <= t], default=0); fl.data.energy = 110 * math.exp(-(t - l) * 11); a = math.radians(lerp(-26, 22, ease(k))); r = 7.7 - .9 * k; c.location = (math.sin(a) * r, -math.cos(a) * r, lerp(1.0, 2.1, k)); g.location = (0, 0, 1.62)
    return up

def s13b():
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.13, .145, .165, 1)
    box((0, 1.6, 1), (12, .1, 12), mat('velours', (.003, .003, .0035), .6, bump=(18, .1))); pl = chrome(.78, .07); di = brilliant(); R_ = random.Random(1); G = tr(empty('chaine', (0, 0, 2.9)))
    bpy.ops.mesh.primitive_torus_add(major_radius=.1, minor_radius=.034, major_segments=48, minor_segments=16); lk = bpy.context.object; lk.data.materials.append(pl); bpy.ops.object.shade_smooth()
    for v in lk.data.vertices: v.co.x *= 1.35; v.co.z = max(-.026, min(.026, v.co.z))
    L = lk.data; bpy.data.objects.remove(lk); n = 23
    def P(s, sg): return Vector((sg * (.10 + 1.15 * s ** .85), .02 - .18 * s, 1.42 + 1.75 * s ** 1.25))
    for sg in (-1, 1):
        for i in range(n):
            s = i / (n - 1); a, b = P(max(s - .01, 0), sg), P(s + .01, sg); d = (b - a).normalized(); o = add(bpy.data.objects.new('m', L)); fwd = Vector((0, -1, 0)); y = fwd.cross(d).normalized(); z = d.cross(y).normalized(); M = Matrix((d, y, z)).transposed().to_4x4() @ Matrix.Rotation(.55, 4, 'X') @ Matrix.Rotation(.35, 4, 'Z'); o.matrix_world = Matrix.Translation(P(s, sg)) @ M; o.parent = G; o.matrix_parent_inverse = Matrix.Translation((0, 0, -2.9))
            for q in (-.6, 0, .6):
                p = o.matrix_world @ Vector((.13 * math.sin(q), -.1 * math.cos(q), .028)); e = add(bpy.data.objects.new('dia', di)); e.matrix_world = Matrix.Translation(p) @ M @ Matrix.Scale(.019, 4); e.parent = G; e.matrix_parent_inverse = Matrix.Translation((0, 0, -2.9))
    t_ = text('L2B', 'saira-condensed-latin-900-normal', 1.05, pl, .07, .014, (0, -.05, .985)); t_.parent = G; t_.matrix_parent_inverse = Matrix.Translation((0, 0, -2.9))
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = t_.evaluated_get(dg); inv = t_.matrix_world.inverted(); st = .037
    from mathutils.bvhtree import BVHTree
    me = ev.to_mesh(); bv = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); cnt = 0
    for a in range(-30, 31):
        for b in range(-18, 19):
            u, v = (a + .5 * (b % 2)) * st, b * st * .87
            if all((h := bv.ray_cast(Vector((u + x, v + y, 1)), Vector((0, 0, -1))))[0] is not None and h[0].z > .07 for x, y in ((0, 0), (.015, 0), (-.015, 0), (0, .015), (0, -.015))): e = add(bpy.data.objects.new('dia', di)); e.matrix_world = t_.matrix_world @ Matrix.Translation((u, v, .088)) @ Matrix.Rotation(R_.random(), 4, 'Z') @ Matrix.Scale(.0195, 4); e.parent = G; e.matrix_parent_inverse = Matrix.Translation((0, 0, -2.9)); cnt += 1
    print('diamants', cnt); cylinder(.07, .05, (0, -.05, 1.41), pl).parent = G; bpy.context.object.matrix_parent_inverse = Matrix.Translation((0, 0, -2.9))
    for z, rx in ((1.375, .5), (1.285, 0)):                       # bélière
        bpy.ops.mesh.primitive_torus_add(major_radius=.075, minor_radius=.02, major_segments=48, minor_segments=14, location=(0, -.05, z), rotation=(math.pi / 2, rx, .25 if rx else math.pi / 2.6)); q = bpy.context.object; bpy.ops.object.shade_smooth(); q.data.materials.append(pl); q.parent = G; q.matrix_parent_inverse = Matrix.Translation((0, 0, -2.9))
    area((-2.4, -3, 3), (0, 0, 1.2), (.3, 3), 130, ICE); area((2.6, -2.6, 1.4), (0, 0, 1.2), (.25, 3), 120); area((0, -3.4, 3.6), (0, 0, 1.2), (2, .3), 80); area((1.5, .9, .4), (0, 0, 1.0), (.3, 1.5), 45, RED); mv = tr(area((0, -2.5, .2), (0, 0, 1), (.12, 1.4), 60)); c, g = cam(lens=52, fstop=3.2)
    def up(t, T, k):
        G.rotation_euler = (.05 * math.sin(t * 3), .07 * math.sin(t * 2.6 + .4) * (1 - .4 * k), .22 * math.sin(t * 2.0)); mv.location.x = 2.4 * math.sin(t * 3.2 - 1); e = ease(t / 1.15); c.location = mix((-.75, -1.25, 2.35), (0, -4.5, 1.3), e) + Vector((0, .5 * inn((t - 1.2) / .75, 2), 0)); g.location = mix((-.55, 0, 2.05), (0, 0, 1.22), e)
    return up

def note_img():
    w, h = 1024, 440; y, x = np.mgrid[0:h, 0:w].astype(np.float32); u, v = x / w * 2 - 1, y / h * 2 - 1; g = np.zeros((h, w), np.float32)
    for i in range(26): g = np.maximum(g, np.exp(-((v - (.62 * np.sin(u * 7 + i * .24) * np.cos(u * 2 + i * .12))) * 60) ** 2) * .55)
    r = np.hypot(u * w / h * .95, v); th = np.arctan2(v, u * w / h); g = np.where(r < .74, 0, g); g = np.maximum(g, np.where(r < .72, np.exp(-(np.sin(r * 60 + 5 * np.sin(12 * th))) ** 2 * 6), 0) * .9); b = np.maximum(abs(u), 0) > .95; b |= abs(v) > .89; g = np.where(b, .75 * (np.sin(x * .6) * np.sin(y * .6) > -.2), g)
    a = np.ones((h, w, 4), np.float32); base = np.array([.055, .06, .066]); a[..., :3] = base + g[..., None] * np.array([.62, .66, .70]); im = bpy.data.images.new('billet', w, h); im.pixels.foreach_set(a.ravel()); im.update(); return im
def s14a():
    m = mat('billet', rough=.32, metal=.45); T_ = m.node_tree.nodes.new('ShaderNodeTexImage'); T_.image = note_img(); m.node_tree.links.new(T_.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Base Color']); R_ = random.Random(9); ms = []
    for v in range(5):
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=10, size=1); o = bpy.context.object; ph = R_.uniform(0, 6)
        for q in o.data.vertices: q.co.y *= .43; q.co.z = .09 * math.sin(q.co.x * 5 + ph) + .05 * math.sin(q.co.x * 2 + q.co.y * 5 + ph)
        bpy.ops.object.shade_smooth(); o.data.materials.append(m); ms.append(o.data); bpy.data.objects.remove(o)
    B = []
    for i in range(150): o = tr(add(bpy.data.objects.new('b', ms[i % 5]))); o.scale = (.85,) * 3; B.append((o, Vector((R_.uniform(-1.9, 1.9), R_.uniform(-3.5, 6), R_.uniform(-2.5, 3.6))), [R_.uniform(0, 6.3) for _ in range(3)], [R_.uniform(-3, 3) for _ in range(3)]))
    area((-3, -5, 4), (0, 1, 1), (.8, 4), 320, ICE); area((3, -4, 2), (0, 1, 1), (.6, 4), 260); area((0, 7, 2), (0, 0, 1), (4, 1), 420, RED); area((0, -3, 6), (0, 1, 1), (3, 1), 230, ICE); c, g = cam(lens=36, fstop=2.4)
    def up(t, T, k):
        s = 2.6 * out(t / .25, 2) * .5 + t * 1.6
        for o, p, r, w in B: o.location = p + Vector((0, -s * .9, .5 * s)); o.rotation_euler = [a + b * s for a, b in zip(r, w)]
        a = lerp(-.7, .5, out(k, 2)); c.location = (math.sin(a) * 6.2, -math.cos(a) * 6.2, .8 + .5 * k); g.location = (0, 0, 1)
    return up

def roof():
    box((0, 0, -.25), (34, 34, .5), mat('toit', (.02, .021, .023), .1, wet=(.7, .03, .28))); city(42, 190, 150, -85, (0, 360), 150, 7, 5); r = ledmat(5, RED)
    for i in range(48): a = i * math.pi / 24; box((math.sin(a) * 6.2, math.cos(a) * 6.2, .012), (.42, .07, .024), r, 0, (0, 0, -a))
def s14b():
    roof(); root, o, R = car(45); wheels(o)(0); beams(root, 350); area((-3.6, -3, 3.4), (0, 0, .6), (.35, 5), 240, ICE); area((3.6, 1, 3), (0, 0, .6), (.35, 5), 240); area((0, 0, 4.6), (0, 0, .6), (.6, 5), 150, ICE); c, g = cam(lens=35)
    def up(t, T, k):
        e = lerp(k, ease(k), .6); a = math.radians(lerp(-72, 34, e)); r = lerp(8.2, 7.6, k); c.location = (math.sin(a) * r, -math.cos(a) * r, lerp(3.0, .75, e)); g.location = (0, 0, lerp(.9, .75, e))
    return up

def s14c():
    f = mat('piste', (.02, .021, .023), .12, wet=(.5, .05, .32)); box((0, 0, -.05), (300, 300, .1), f); city(45, 170, 130, -12, (0, 360), 75, 7, 12); root, o, R = car(55); turn = wheels(o); tr(root); beams(root, 700); K = empty('rig'); tr(K)
    for a in (area((-3.6, -2, 3.2), (0, 0, .6), (.35, 5), 480, ICE), area((3.8, 1, 2.8), (0, 0, .6), (.35, 5), 520), area((0, 0, 4.4), (0, 0, .6), (.6, 5), 150, ICE), area((0, 5, 1.2), (0, 1, .5), (4, .4), 160, RED), area((-6, -2, 1.5), (0, 0, .5), (5, 1.0), 650, ICE), area((6, -2, 1.5), (0, 0, .5), (5, 1.0), 650, ICE)): a.parent = K; a.constraints[0].target.parent = K
    c, g = cam(lens=36); S = smoke(44, dens=.6); R_ = random.Random(3); Q = [(i / 44 * 2.0 - .35, R_.choice((-1, 1)), R_.uniform(-.4, .4), R_.uniform(.8, 1.4), R_.uniform(.2, 1)) for i in range(44)]; sp = shards(60, ledmat(22, (1, .7, .5)), .014, 7)
    def pose(t):       # arc de cercle, voiture en travers
        a = -.9 + 1.15 * t; r = 9; return Vector((math.cos(a) * r - 9, math.sin(a) * r, 0)), a + math.pi / 2 + math.radians(90) + math.radians(38) * ease(t / .5) - math.radians(16) * ease((t - 1.2) / .6)
    def up(t, T, k):
        p, h = pose(t); root.location = p; root.rotation_euler = (0, .02, h - math.pi / 2 + math.pi / 2 - math.pi / 2 * 0); turn(t * 60, -.45 * ease(t / .5)); K.location = p; K.rotation_euler[2] = h
        for q, (t0, sd, x, s, z) in zip(S, Q):
            age = t - t0
            if age <= 0: q.location = (0, 0, -20); q.color = (1, 1, 1, 0)
            else: p0, h0 = pose(t0); q.location = p0 + Matrix.Rotation(h0, 3, 'Z') @ Vector((sd * .9 + x, 1.5 + x, .2)) + Vector((x * age, x * age, z * age * 1.1 + .1)); q.scale = (s * (.5 + 2.3 * age ** .6),) * 3; q.color = (1, 1, 1, clamp(age * 6) * math.exp(-age * .9))
            q.keyframe_insert('color', frame=round(T * FPS))
        for x, a, b, e, r in sp:
            age = (t * 2.2 + r) % 1; p0, h0 = pose(t - age * .3); x.location = p0 + Matrix.Rotation(h0, 3, 'Z') @ Vector((math.copysign(.95, a), 1.4 + abs(b) * age * 1.6, .06 + abs(e) * age * .8 - age * age * .5))
        b = math.radians(lerp(128, 212, ease(k))); d = lerp(9.4, 7.8, k); c.location = p + Vector((math.sin(b) * d, -math.cos(b) * d, lerp(.45, 1.5, ease(k)))); g.location = p + Matrix.Rotation(h, 3, 'Z') @ Vector((0, -.35, .45))
    return up

def s15():
    from scenes_test import scene_title
    scene_title(); s = bpy.context.scene; h = emi(next(m for m in bpy.data.materials if m.name.startswith('phare'))); T1, T2 = [o for o in bpy.data.objects if o.type == 'FONT' and o.data.body in ('CYBER', 'TESLA')]; l2 = next(o for o in bpy.data.objects if o.type == 'FONT' and o.data.body == 'L2B'); tr(T1, T2, l2); r2 = emi(l2.data.materials[0]); P1, P2 = T1.location.copy(), T2.location.copy()
    if T1.data.body != 'CYBER': T1, T2, P1, P2 = T2, T1, P2, P1
    c, g = cam(lens=46); sp = shards(300, chrome(.8, .08), .06, 21)
    def up(t, T, k):
        e = out(t / .32, 3); T1.location = P1 + Vector((-2.2 * (1 - e), -2.5 * (1 - e), 0)); T2.location = P2 + Vector((2.2 * (1 - e), -2.5 * (1 - e), 0)); r2.default_value = 2.2 * (0 if t < .49 else 1 + 3 * math.exp(-(t - .49) * 9)); l2.scale = (1, 1, 1) if t >= .45 else (.001,) * 3
        h.default_value = 45 + 120 * math.exp(-t * 5) + 25 * pulse(T)
        d = .55 * out(t / .5, 3) + .10 * t                            # explosion puis suspension
        for x, a, b, e_, r in sp: v = Vector((a, b * .9 - .5, e_)); v = v.normalized() * (.9 + 2.4 * r); x.location = Vector((0, -1.4, 2.1)) + v * (d * 2.3) + Vector((0, 0, -.12 * t * t)); x.rotation_euler = (a * 3 + a * t * 3, b * 3 + b * t * 3, t)
        c.location = (.0, lerp(-8.2, -9.7, out(k, 2)), lerp(.8, 1.05, k)); g.location = (0, 0, 1.5)
    return up

def run(name, w, samples, only, outdir):
    s = reset(w, round(w * 16 / 9), samples); f0, f1 = RANGES[name]; bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    s.render.image_settings.exr_codec = 'DWAA'; s.cycles.adaptive_threshold = .03; s.cycles.use_light_tree = False; s.render.use_motion_blur = True; s.render.motion_blur_shutter = .5; s.frame_start, s.frame_end = f0, f1
    t0 = time.time(); up = globals()[name](); dur = (f1 - f0) / FPS; T0 = CUTS[[c[0] for c in CUTS].index(name)][1]
    for f in range(f0 - 1, f1 + 2):
        T = f / FPS; t = T - f0 / FPS; up(t, T, clamp(t / dur))
        for o in dict.fromkeys(TR):
            o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f); o.keyframe_insert('rotation_quaternion' if o.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=f)
            if o.type == 'LIGHT': o.data.keyframe_insert('energy', frame=f)
            if o.type == 'CAMERA': o.data.keyframe_insert('lens', frame=f)
        for x in SO: x.keyframe_insert('default_value', frame=f)
    print('CONSTRUIT', name, round(time.time() - t0, 1), flush=True); os.makedirs(outdir, exist_ok=True)
    for f in only or range(f0, f1):
        p = f'{outdir}/{f:04d}.exr'
        if os.path.exists(p) and not only: continue
        t0 = time.time(); render(p[:-4] + '.tmp.exr', f); os.replace(p[:-4] + '.tmp.exr', p); print('IMAGE', name, f, round(time.time() - t0, 1), flush=True)

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('name'); a.add_argument('--w', type=int, default=810); a.add_argument('--s', type=int, default=10); a.add_argument('--only'); a.add_argument('--out', default='frames'); a = a.parse_args()
    f0, f1 = RANGES[a.name]; only = [f0 + round(float(x) * (f1 - f0 - 1)) for x in a.only.split(',')] if a.only else None; run(a.name, a.w, a.s, only, a.out)
