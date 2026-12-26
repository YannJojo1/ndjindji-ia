"""Matériaux Principled BSDF (métaux : couleur = réflectance spéculaire)."""
import bpy


def _principled(name, color, rough, metal, **kw):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for k, v in kw.items():
        b.inputs[k.replace('_', ' ')].default_value = v
    return m


def build():
    return {
        'gold': _principled('or_champagne', (.94, .68, .34), .05, 1),
        'steel': _principled('acier_fils', (.62, .62, .63), .24, 1),
        'core': _principled('ame_cable', (.03, .03, .032), .6, 1),
        'black': _principled('laque_noire', (.004, .004, .005), .06, 0),
        'stone': _principled('monolithe', (.012, .012, .013), .38, 0),
    }
