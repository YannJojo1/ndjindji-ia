"""Outils communs : matières, lumières, modèles, rendu (Blender en module Python)."""
import bpy, math, os, random, warnings
from mathutils import Vector, Matrix
warnings.filterwarnings('ignore')
ASSETS = os.environ.get('CT_ASSETS', '/home/user/khronosgroup/gltf-sample-assets/Models')
FONTS = os.environ.get('CT_FONTS', 'fonts')
RED = (1, .012, .008)
ICE = (.80, .90, 1)

def reset(w=1080, h=1920, samples=16, scale=100):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 6; s.cycles.glossy_bounces = 5; s.cycles.transmission_bounces = 5
    s.cycles.sample_clamp_indirect = 6
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, scale
    s.render.fps = 24
    s.render.image_settings.file_format = 'OPEN_EXR'
    s.render.image_settings.color_mode = 'RGB'
    s.render.image_settings.color_depth = '16'
    w_ = bpy.data.worlds.new('w'); s.world = w_; w_.use_nodes = True
    w_.node_tree.nodes['Background'].inputs[0].default_value = (.004, .005, .007, 1)
    return s

def mat(name, color=(.02, .02, .02), rough=.3, metal=0, coat=0, coat_rough=.03, emit=None, power=0, trans=0, ior=1.45, bump=None, wet=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree; p = n.nodes['Principled BSDF']; I = p.inputs
    I['Base Color'].default_value = (*color, 1); I['Roughness'].default_value = rough
    I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coat
    I['Coat Roughness'].default_value = coat_rough; I['Transmission Weight'].default_value = trans
    I['IOR'].default_value = ior
    if emit: I['Emission Color'].default_value = (*emit, 1); I['Emission Strength'].default_value = power
    if bump or wet:
        tc = n.nodes.new('ShaderNodeTexCoord')
        nz = n.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = (bump or wet)[0]; nz.inputs['Detail'].default_value = 6
        n.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        if bump:
            b = n.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump[1]; b.inputs['Distance'].default_value = .02
            n.links.new(nz.outputs[0], b.inputs['Height']); n.links.new(b.outputs[0], I['Normal'])
        if wet:
            r = n.nodes.new('ShaderNodeMapRange')
            for k, v in zip(('From Min', 'From Max', 'To Min', 'To Max'), (.42, .62, wet[1], wet[2])): r.inputs[k].default_value = v
            n.links.new(nz.outputs[0], r.inputs['Value']); n.links.new(r.outputs[0], I['Roughness'])
    return m

def chrome(t=.75, r=.06): return mat('chrome', (t, t * 1.01, t * 1.03), r, 1)
def black_chrome(): return mat('blackchrome', (.055, .058, .065), .16, 1, coat=1, coat_rough=.02)
def diamond(): return mat('diamond', (1, 1, 1), 0, 0, trans=1, ior=2.2)

def add(o, coll=None): bpy.context.scene.collection.objects.link(o); return o
def empty(name='e', loc=(0, 0, 0)):
    o = add(bpy.data.objects.new(name, None)); o.location = loc; return o

def aim(o, target):
    t = target if isinstance(target, bpy.types.Object) else empty('aim', target)
    c = o.constraints.new('TRACK_TO'); c.target = t; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'; return t

def area(loc, target, size, power, color=(1, 1, 1), spread=180):
    d = bpy.data.lights.new('area', 'AREA'); d.shape = 'RECTANGLE'; d.size, d.size_y = size
    d.energy = power; d.color = color; d.spread = math.radians(spread)
    o = add(bpy.data.objects.new('area', d)); o.location = loc; o.visible_camera = False; aim(o, target); return o

def spot(loc, target, power, angle=40, color=(1, 1, 1), r=.05):
    d = bpy.data.lights.new('spot', 'SPOT'); d.energy = power; d.spot_size = math.radians(angle); d.spot_blend = .6
    d.color = color; d.shadow_soft_size = r
    o = add(bpy.data.objects.new('spot', d)); o.location = loc; aim(o, target); return o

def camera(loc, target, lens=50, dof=None, fstop=2.8, roll=0):
    c = bpy.data.cameras.new('cam'); c.lens = lens; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; c.clip_start = .01
    o = add(bpy.data.objects.new('cam', c)); o.location = loc; t = aim(o, target)
    if dof is not None: c.dof.use_dof = True; c.dof.focus_distance = dof; c.dof.aperture_fstop = fstop
    bpy.context.scene.camera = o; return o, t

def box(loc, size, m, bevel=0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 4
        bpy.ops.object.shade_auto_smooth(angle=.6)
    o.data.materials.append(m); return o

def text(body, font, size, m, extrude=.08, bevel=.02, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), spacing=1, shear=0):
    c = bpy.data.curves.new('txt', 'FONT'); c.body = body; c.font = bpy.data.fonts.load(os.path.abspath(f'{FONTS}/{font}.ttf'))
    c.size = size; c.extrude = extrude; c.bevel_depth = bevel; c.bevel_resolution = 3; c.resolution_u = 16
    c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.space_character = spacing; c.shear = shear
    o = add(bpy.data.objects.new('txt', c)); o.location = loc; o.rotation_euler = rot; c.materials.append(m); return o

def load(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{ASSETS}/{path}')
    return [o for o in bpy.data.objects if o not in before]

def car(lights=60, interior=RED):
    """Voiture concept Khronos (CC-BY 4.0), repeinte en chrome noir, logos retirés. Avant vers -Y."""
    obs = load('CarConcept/glTF-Binary/CarConcept.glb')
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    glass = mat('vitre', (.015, .018, .022), .02, 0, coat=1)
    R = {'Paint 1': black_chrome(), 'Paint 2': mat('carbone', (.012, .012, .014), .22, 0, coat=1),
         'Glass': glass, 'Headlight': mat('phare', (1, 1, 1), .3, emit=ICE, power=lights),
         'Brakelight': mat('feu', (.3, 0, 0), .3, emit=RED, power=lights * .5), 'Signallight': mat('feu2', (.3, 0, 0), .3, emit=RED, power=lights * .1),
         'Rim1': mat('jante', (.10, .10, .11), .16, 1), 'Rim2': chrome(.55, .1), 'Brake': mat('etrier', (.5, .004, .003), .25, coat=1),
         'Mirror': chrome(), 'Material_2': mat('noir', (.01, .01, .01), .4)}
    for o in obs:
        if o.name in ('License Plate', 'InteriorSteeringEmblem'): o.hide_render = True
        if o.type != 'MESH': continue
        for sl in o.material_slots:
            for k, m in R.items():
                if sl.material and sl.material.name.startswith(k): sl.material = m; break
    root = empty('car')
    for o in obs:
        if o.parent is None: o.parent = root
    return root, {o.name: o for o in obs}, R

def render(path, frame=None):
    s = bpy.context.scene; s.render.filepath = os.path.abspath(path)
    if frame is not None: s.frame_set(frame)
    bpy.ops.render.render(write_still=True)
