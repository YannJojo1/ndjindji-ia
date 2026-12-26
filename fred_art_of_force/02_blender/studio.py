"""Scène, moteur et éclairages communs."""
import bpy
from mathutils import Vector


def reset(w=1080, h=1920, pct=100, samples=64, fps=25):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = pct
    s.render.fps = fps
    s.render.use_persistent_data = True
    c = s.cycles
    c.samples, c.use_adaptive_sampling = samples, True
    c.adaptive_threshold = .02
    c.use_denoising, c.denoiser = True, 'OPENIMAGEDENOISE'
    c.max_bounces, c.glossy_bounces, c.diffuse_bounces = 8, 6, 2
    c.sample_clamp_indirect = 8
    s.world = bpy.data.worlds.new('monde')
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    return s


def world(seen, fill=(0, 0, 0), ceiling=0.):
    """Fond `seen` vu par la caméra ; `fill` reflété par les métaux.

    `ceiling` ajoute un dégradé clair vers le haut dans les reflets.
    """
    w = bpy.context.scene.world
    if not w.node_tree:
        w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    n.clear()
    out, mix = n.new('ShaderNodeOutputWorld'), n.new('ShaderNodeMixShader')
    path, a, b = (n.new('ShaderNodeLightPath'), n.new('ShaderNodeBackground'),
                  n.new('ShaderNodeBackground'))
    b.inputs[0].default_value = (*seen, 1)
    a.inputs[0].default_value = (*fill, 1)
    co, sep, mr = (n.new('ShaderNodeTexCoord'), n.new('ShaderNodeSeparateXYZ'),
                   n.new('ShaderNodeMapRange'))
    mr.inputs['From Min'].default_value = -.1
    mr.inputs['From Max'].default_value = .9
    mr.inputs['To Min'].default_value = 1
    mr.inputs['To Max'].default_value = 1 + ceiling
    l.new(co.outputs['Generated'], sep.inputs[0])
    l.new(sep.outputs['Z'], mr.inputs['Value'])
    l.new(mr.outputs[0], a.inputs[1])
    l.new(path.outputs['Is Camera Ray'], mix.inputs[0])
    l.new(a.outputs[0], mix.inputs[1])
    l.new(b.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs[0])


def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat(
        '-Z', 'Y').to_euler()


def softbox(loc, size, power, color=(1, 1, 1), target=(0, 0, 0), name='box'):
    d = bpy.data.lights.new(name, 'AREA')
    d.shape, d.size, d.size_y = 'RECTANGLE', *size
    d.energy, d.color = power, color
    o = bpy.data.objects.new(name, d)
    o.location = loc
    aim(o, target)
    bpy.context.scene.collection.objects.link(o)
    return o


def camera(loc, target, lens=85, fstop=None, focus=None):
    d = bpy.data.cameras.new('cam')
    d.lens = lens
    o = bpy.data.objects.new('cam', d)
    o.location = loc
    aim(o, target)
    s = bpy.context.scene
    s.collection.objects.link(o)
    s.camera = o
    if fstop:
        d.dof.use_dof = True
        d.dof.aperture_fstop = fstop
        d.dof.focus_distance = (Vector(focus or target) - o.location).length
    return o


def render(path):
    s = bpy.context.scene
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
