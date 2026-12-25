"""Trois images de contrôle : voiture, montre, titre.  usage : scenes_test.py <scene> <sortie.exr> [echelle%] [samples]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *

def garage(leds=9, rows=7, red_p=2.5):
    f = mat('sol', (.018, .019, .021), .1, wet=(1.3, .03, .26))
    box((0, 6, -.05), (16, 44, .1), f)
    c = mat('beton', (.05, .052, .056), .55, bump=(3, .35)); led = mat('led', emit=ICE, power=leds); red = mat('ledr', emit=RED, power=red_p)
    box((0, 6, 3.6), (16, 44, .2), c); box((0, 24, 1.8), (16, .2, 3.6), c)
    for x in (-5.2, 5.2): box((x * 1.25, 6, 1.8), (.2, 44, 3.6), c)
    for i in range(rows):
        y = -2 + i * 3.6
        for x in (-3.9, 3.9): box((x, y, 1.75), (.55, .55, 3.5), c, .03)
        box((0, y + .6, 3.42), (4.4, .05, .04), led)
        for x in (-3.55, 3.55): box((x, y + .6, 3.42), (.05, 1.9, .04), led)
    for x in (-3.60, 3.60): box((x, 10, .06), (.03, 32, .03), red)

def scene_car():
    garage(); root, o, R = car(38)
    root.rotation_euler[2] = math.radians(-32)
    area((-3.4, -3.2, 2.8), (0, -.4, .6), (.35, 5), 190, ICE); area((3.6, -.5, 2.6), (0, 0, .7), (.3, 5.5), 420)
    area((0, -1.2, 3.3), (0, -1, .5), (.5, 4), 150, ICE); area((0, 5, 2), (0, 2, .8), (4, .3), 22, RED)
    area((-2.5, -6.5, 1.6), (0, -1, .5), (3, .5), 55, ICE)
    camera((-.45, -10.6, .75), (-.22, 0, .38), 48, dof=8.4, fstop=2)

def scene_watch():
    obs = load('ChronographWatch/glTF-Binary/ChronographWatch.glb'); o = {x.name: x for x in obs}
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    for n in ('Watch Face', 'Backplate Khronos', 'Clasp DGG', 'Hand Setting'): o[n].hide_render = True
    bl = mat('noir', (.012, .012, .014), .3, 0, coat=.6); ch = chrome(.8, .09); st = mat('acier', (.33, .34, .36), .24, 1)
    for n, m in (('Bezel Frame', black_chrome()), ('Button Metal', ch), ('Button Plastic', bl), ('Band Plastic', bl), ('Band Carbon Fiber', bl)):
        for s in o[n].material_slots: s.material = m
    for n in ('Hand Hours', 'Hand Minutes'): o[n].hide_render = True
    for s in o['Hand Seconds'].material_slots: s.material = mat('sec', RED, .3, emit=RED, power=1.5)
    import bmesh
    bpy.context.view_layer.update()
    for n, a in (('Hand Seconds', 218),):
        o[n].matrix_world = Matrix.Rotation(math.radians(a), 4, 'Y') @ o[n].matrix_world
    for n in ('Button Metal', 'Bezel Frame', 'Button Plastic', 'Band Plastic'):   # chiffres du cadran d'origine
        ob = o[n]; bm = bmesh.new(); bm.from_mesh(ob.data); M = ob.matrix_world
        kill = [f for f in bm.faces if (lambda p: math.hypot(p.x, p.z) < 1.36 and p.y < -.3)(M @ f.calc_center_median())]
        print('retire', n, len(kill)); bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(ob.data); bm.free()
    # cadran squelette
    def cyl(r, d, y, m, x=0, z=0, v=96, bev=.008):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, vertices=v, location=(x, y, z), rotation=(math.pi / 2, 0, 0)); c = bpy.context.object
        c.data.materials.append(m); b = c.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 2; b.limit_method = 'ANGLE'; bpy.ops.object.shade_auto_smooth(angle=.6); return c
    cyl(1.55, .05, -.32, mat('fond', (.02, .021, .024), .35, 1, bump=(40, .1)))
    def gear(x, z, r, teeth, y, m, th=.05):
        import bmesh
        bm = bmesh.new(); P = []
        for i in range(teeth * 4):
            a = 2 * math.pi * i / (teeth * 4); q = r if i % 4 in (0, 1) else r * .9; P.append((q * math.cos(a), q * math.sin(a)))
        N = len(P); ri = r * .74
        out = [bm.verts.new((a, 0, b)) for a, b in P]; inn = [bm.verts.new((ri * math.cos(2 * math.pi * i / N), 0, ri * math.sin(2 * math.pi * i / N))) for i in range(N)]
        for i in range(N): bm.faces.new((out[i], out[(i + 1) % N], inn[(i + 1) % N], inn[i]))
        me = bpy.data.meshes.new('g'); bm.to_mesh(me); g = add(bpy.data.objects.new('gear', me)); g.location = (x, y, z); me.materials.append(m)
        so = g.modifiers.new('s', 'SOLIDIFY'); so.thickness = th; so.offset = 0; b = g.modifiers.new('b', 'BEVEL'); b.width = r * .012; b.segments = 2
        for k in range(5):
            a = k * 2 * math.pi / 5 + r
            sp = box((x + math.cos(a) * r * .4, y, z + math.sin(a) * r * .4), (r * .75, th * .8, r * .085), m, .006, (0, -a, 0))
        cyl(r * .17, th * 1.5, y, m, x, z); cyl(r * .07, th * 2.0, y, mat('rubis', (.5, .005, .01), .08, 0, coat=1), x, z, 32)
    gear(0, .62, .50, 36, -.50, st); gear(-.60, -.25, .46, 32, -.46, ch); gear(.62, -.2, .42, 30, -.52, mat('g3', (.16, .165, .175), .2, 1))
    gear(.02, -.72, .38, 28, -.48, st); gear(-.62, .52, .26, 22, -.56, ch); gear(.62, .52, .27, 22, -.44, ch)
    for a in (35, 155, 275): 
        t = math.radians(a); box((math.cos(t) * .62, -.60, math.sin(t) * .62), (1.25, .045, .085), mat('pont', (.09, .092, .1), .18, 1), .015, (0, -t, 0))
    # réhaut, index, diamants
    bpy.ops.mesh.primitive_torus_add(major_radius=1.42, minor_radius=.13, major_segments=160, minor_segments=24, location=(0, -.86, 0), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(mat('rehaut', (.3, .31, .33), .12, 1)); bpy.ops.object.shade_smooth()
    for i in range(60):
        t = math.radians(i * 6); L = .2 if i % 5 == 0 else .06; r = 1.27 - L / 2
        box((math.sin(t) * r, -.70, math.cos(t) * r), (.045 if i % 5 == 0 else .012, .05, L), ch, .008 if i % 5 == 0 else 0, (0, t, 0))
    lume = mat('lume', (.8, .85, .9), .3, emit=ICE, power=.9)
    for a, L, w, y in ((305, .68, .13, -.70), (54, 1.02, .10, -.75)):
        t = math.radians(a); d = Vector((math.sin(t), 0, math.cos(t)))
        box(d * (L / 2 - .08) + Vector((0, y, 0)), (w, .035, L + .16), chrome(.85, .12), .012, (0, t, 0))
        box(d * (L * .62) + Vector((0, y - .02, 0)), (w * .42, .02, L * .5), lume, .005, (0, t, 0))
    cyl(.09, .1, -.74, ch, v=48)
    di = diamond()
    bm = bmesh.new(); n = 8  # taille brillant simplifiée
    top = [bm.verts.new((.55 * math.cos(2 * math.pi * i / n), .55 * math.sin(2 * math.pi * i / n), .34)) for i in range(n)]
    mid = [bm.verts.new((math.cos(2 * math.pi * (i + .5) / n), math.sin(2 * math.pi * (i + .5) / n), 0)) for i in range(n)]; bot = bm.verts.new((0, 0, -.85))
    bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((top[i], mid[i], top[j])); bm.faces.new((mid[i], mid[j], top[j])); bm.faces.new((mid[j], mid[i], bot))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('dia'); bm.to_mesh(me); me.materials.append(di)
    N = 52
    for i in range(N):
        t = 2 * math.pi * i / N; d = add(bpy.data.objects.new('dia', me)); d.location = (math.sin(t) * 1.42, -1.0, math.cos(t) * 1.42); d.scale = (.082,) * 3; d.rotation_euler = (math.pi / 2, t, 0)
    box((0, 2.5, -4), (60, 60, .1), mat('sol', (.01, .01, .011), .12))
    area((-5, -4, 5), (0, -1, 0), (.8, 6), 900, ICE); area((5.5, -3, 1), (0, -.5, 0), (.5, 7), 700); area((0, -6, -3.4), (0, -1, 0), (5, .5), 160, ICE)
    area((2.5, 4, 5), (0, 0, 0), (3, 1), 170, RED); area((0, -5, 6), (0, -1, 0), (3, .4), 350)
    area((-2.5, -9, 3.5), (0, 0, 0), (3, 3), 520, ICE)
    camera((-2.6, -12.4, 1.5), (.1, -.4, -.05), 52, dof=11.8, fstop=.8)

def scene_title():
    garage(leds=1.2, rows=7, red_p=1.2)
    ch = mat('titre', (.78, .80, .84), .24, 1); F = 'saira-condensed-latin-900-normal'
    text('CYBER', F, 1.36, ch, .13, .018, (0, -1, 2.62), (math.pi / 2 + .16, 0, 0), shear=.14); text('TESLA', F, 1.36, ch, .13, .018, (0, -1, 1.72), shear=.14)
    text('L2B', 'saira-condensed-latin-800-normal', .42, mat('r', RED, .3, emit=RED, power=2.2), .02, .004, (0, -3.2, .20), spacing=1.6)
    root, o, R = car(45); root.location = (0, 1.6, 0)
    area((0, -6.5, 2.0), (0, -1, 2.2), (4, .9), 20, ICE); area((-3.4, -3, 2.6), (0, -1, 2.1), (.3, 3), 170, ICE); area((3.4, -3, 2.2), (0, -1, 2.1), (.3, 3), 150)
    area((0, 6.5, 2.2), (0, 2, .9), (4, .25), 45, RED); area((0, .6, 3.3), (0, 2.0, .8), (3, .4), 110, ICE)
    area((-3.2, 0, 1), (0, 1, .6), (.3, 4), 60, ICE); area((3.2, 0, 1), (0, 1, .6), (.3, 4), 60, ICE)
    camera((0, -9.4, 1.0), (0, 0, 1.52), 46, dof=8.3, fstop=2.8)

if __name__ == '__main__':
    n, out = sys.argv[1:3]; reset(scale=int(sys.argv[3]) if len(sys.argv) > 3 else 100, samples=int(sys.argv[4]) if len(sys.argv) > 4 else 32)
    globals()['scene_' + n](); render(out)
