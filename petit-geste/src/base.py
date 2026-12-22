"""Outils communs : démarrage de Blender + MPFB (base humaine CC0), rendu de contrôle."""
import bpy, sys, os, math, logging
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
SCR = os.environ.get('PG_WORK', '/tmp/claude-0/s/144617865937/scratchpad')
MPFB_EXT = os.environ.get('MPFB_EXT', SCR + '/ext')   # dossier contenant un lien « mpfb »

def init():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        bpy.context.preferences.extensions.repos.new(name='loc', module='loc', custom_directory=MPFB_EXT, remote_url='')
        import addon_utils
        addon_utils.enable('bl_ext.loc.mpfb', default_set=True)

def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o

def mesh_obj(name, v, f, mat=None, coll=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in v], [], [tuple(int(i) for i in q) for q in f]); me.update()
    if smooth: me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    o = bpy.data.objects.new(name, me)
    if mat: me.materials.append(mat)
    return link(o, coll)

def setup_cycles(w=1080, h=1920, spp=16, pct=100):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles
    c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transmission_bounces = 1; c.transparent_max_bounces = 3; c.use_light_tree = False
    c.denoising_quality = 'BALANCED'; c.denoising_prefilter = 'FAST'
    c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, pct
    s.render.fps = 30; s.render.use_persistent_data = True
    return s

def camera(loc, target, lens=50, dof=None, fstop=2.8):
    cd = bpy.data.cameras.new('cam'); cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.sensor_width = 24
    o = link(bpy.data.objects.new('cam', cd)); o.location = loc
    o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if dof: cd.dof.use_dof = True; cd.dof.focus_distance = dof; cd.dof.aperture_fstop = fstop
    bpy.context.scene.camera = o; return o

def studio_light():
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .7, .9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = 4; l.angle = .02; l.color = (1, .9, .75)
    o = link(bpy.data.objects.new('sun', l)); o.rotation_euler = (math.radians(45), 0, math.radians(-35)); return o

def still(path):
    s = bpy.context.scene; s.render.filepath = path; s.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
