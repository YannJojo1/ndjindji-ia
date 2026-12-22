from cast import *
init(); C = {'Junior': junior(), 'Fille': girl(), 'Vendeuse': extra(1, True, True), 'P2': extra(2), 'P3': extra(3, True), 'P4': extra(4), 'P5': extra(5, age=.75), 'P6': extra(6, True)}
for n, c in C.items(): c.rig['k'] = c.k; c.rig['sole'] = c.sole; c.rig['hk'] = c.hk; c.rig['nom'] = n; c.coll.name = 'C_'+n; c.rig.name = 'R_'+n
for c in C.values():   # lissage correctif : évite les pincements du tissu aux épaules, coudes et genoux
    for o in c.parts:
        if o.name.split('.')[0].endswith(('_haut', '_bas', '_short', '_col')) and o.modifiers.get('ep' if not o.name.endswith('_col') else 'rig'):
            m = o.modifiers.new('lisse', 'CORRECTIVE_SMOOTH'); m.factor = .5; m.iterations = 14; m.smooth_type = 'LENGTH_WEIGHTED'; bpy.context.view_layer.objects.active = o; i = [x.type for x in o.modifiers].index('ARMATURE')+1; o.modifiers.move(len(o.modifiers)-1, i)
for n, c in C.items():
    if hasattr(c, 'skirt'): c.skirt['dims'] = c.skirt_dim; c.skirt.name = 'J_'+n; c.skirt.parent = None; c.skirt.modifiers.remove(c.skirt.modifiers['rig'])
bpy.ops.wm.save_as_mainfile(filepath=SCR+'/cast.blend'); print('OK', {n: round(c.H, 2) for n, c in C.items()})
