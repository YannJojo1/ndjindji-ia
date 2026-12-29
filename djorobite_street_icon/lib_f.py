import os
import bpy, sys, math, random
from mathutils import Vector
name=sys.argv[1]; pct=int(sys.argv[2]); spp=int(sys.argv[3])

R='/tmp/claude-0/s/606774537981/scratchpad/'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'; c=sc.cycles
c.samples=spp; c.use_denoising=True; c.max_bounces=6; c.use_adaptive_sampling=True; c.adaptive_threshold=float(os.environ.get('AT','.04')); c.adaptive_min_samples=6; c.sample_clamp_indirect=4; c.volume_bounces=0; sc.render.use_persistent_data=True; sc.render.threads_mode='FIXED'; sc.render.threads=int(os.environ.get('TH','1'))
sc.render.resolution_x=1080; sc.render.resolution_y=1920; sc.render.resolution_percentage=pct
sc.view_settings.view_transform='AgX'; 
try: sc.view_settings.look='AgX - Punchy'
except Exception as e: print(e)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
def world(col,s):
    b=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    b.inputs[0].default_value=(*col,1); b.inputs[1].default_value=s
world((.01,.01,.013),1)
VIO=(.22,.03,1); COR=(1,.13,.04); WH=(1,1,1)
F=bpy.data.fonts.load(R+'v/f/A62.ttf'); F2=bpy.data.fonts.load(R+'v/f/A100.ttf')
def mat(n,col,metal=0,rough=.5,emit=None,es=0,trans=0,bump=0,scale=40,stretch=(1,1,1),aniso=0,rv=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; b=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); I=b.inputs
    I['Base Color'].default_value=(*col,1); I['Metallic'].default_value=metal; I['Roughness'].default_value=rough; I['Transmission Weight'].default_value=trans
    I['Anisotropic'].default_value=aniso
    if emit: I['Emission Color'].default_value=(*emit,1); I['Emission Strength'].default_value=es
    if bump or rv:
        tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=stretch
        no=nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=scale; no.inputs['Detail'].default_value=8
        L=nt.links; L.new(tc.outputs['Object'],mp.inputs[0]); L.new(mp.outputs[0],no.inputs['Vector'])
        if bump:
            bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.02
            L.new(no.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],I['Normal'])
        if rv:
            mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=.3; mr.inputs['From Max'].default_value=.7
            mr.inputs['To Min'].default_value=max(.02,rough-rv); mr.inputs['To Max'].default_value=rough+rv
            L.new(no.outputs[0],mr.inputs[0]); L.new(mr.outputs[0],I['Roughness'])
    return m
steel=lambda:mat('steel',(.62,.63,.67),1,.27,bump=.12,scale=30,stretch=(1,1,14),rv=.1)
black=lambda:mat('blk',(.012,.012,.014),0,.14,bump=.03,scale=60,rv=.08)
conc=lambda:mat('conc',(.17,.17,.18),0,.8,bump=.9,scale=9,rv=.15)
coral=lambda s=3:mat('coral',COR,0,.35,emit=COR,es=s)
def conc():
    m=mat('conc',(.17,.17,.18),0,.8,bump=.9,scale=9,rv=.15); nt=m.node_tree; b=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); tc=nt.nodes.new('ShaderNodeTexCoord'); no=nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=2.3; no.inputs['Detail'].default_value=14; no.inputs['Roughness'].default_value=.72
    r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.33; r.color_ramp.elements[0].color=(.045,.045,.05,1); r.color_ramp.elements[1].position=.68; r.color_ramp.elements[1].color=(.27,.27,.285,1); nt.links.new(tc.outputs['Object'],no.inputs['Vector']); nt.links.new(no.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color']); return m
matte=lambda:mat('matte',(.012,.012,.014),0,1)
wet=lambda:mat('wet',(.012,.012,.015),0,.16,bump=.12,scale=5,rv=.14)
def glyph(t,x0,z0,ww,hh,d,m,y=0,bev=.02,flat=False,fo=None):
    cu=bpy.data.curves.new(t,'FONT'); cu.body=t; cu.font=fo or F; cu.extrude=.5; cu.bevel_depth=0; cu.resolution_u=10
    o=bpy.data.objects.new(t,cu); sc.collection.objects.link(o)
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    xs=[v.co.x for v in me.vertices]; ys=[v.co.y for v in me.vertices]; a,b,e,f=min(xs),max(xs),min(ys),max(ys)
    for v in me.vertices:
        X=x0+(v.co.x-a)/(b-a)*ww; Z=z0+(v.co.y-e)/(f-e)*hh; D=v.co.z*d
        v.co=(X,Z,D) if flat else (X,y-D,Z)
    me.materials.clear(); me.materials.append(m)
    ob=bpy.data.objects.new(t,me); sc.collection.objects.link(ob)
    if t=='G': bev*=float(os.environ.get('GB','.25'))
    if bev:
        wd=ob.modifiers.new('w','WELD'); wd.merge_threshold=.0004
        bv=ob.modifiers.new('b','BEVEL'); bv.width=bev; bv.segments=3; bv.limit_method='ANGLE'; bv.angle_limit=.6
    return ob
def word(t,x0,z0,ww,hh,d,m,gap=.06,**k):
    cu=[{' ':.3,'I':.52,'M':1.32,'É':1,'E':.92}.get(ch,1) for ch in t]; g=gap; tot=sum(cu); u=(ww-g*(len(t)-1))/tot; x=x0; out=[]
    k.setdefault('bev',min(.02,.011*u))
    for ch,q in zip(t,cu):
        if ch!=' ': out.append(glyph(ch,x,z0,u*q,hh,d,m,**k))
        x+=u*q+g
    return out
def accent(x,z,s,m,y=0,d=.3,flat=False):
    P=[(-.32,-.2),(.0,-.2),(.42,.24),(-.02,.24)]
    vs=[];
    for k in (-1,1):
        for p in P: vs.append((x+p[0]*s,y+k*d/2,z+p[1]*s) if not flat else (x+p[0]*s,z+p[1]*s,y+k*d/2))
    me=bpy.data.meshes.new('acc'); me.from_pydata(vs,[],[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]); me.materials.append(m)
    o=bpy.data.objects.new('acc',me); sc.collection.objects.link(o)
    b=o.modifiers.new('b','BEVEL'); b.width=.02*s; b.segments=3
    return o
def aim(o,t): o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def light(loc,tgt,size,e,col=WH,sy=None,cam=False):
    l=bpy.data.lights.new('l','AREA'); l.energy=e; l.color=col; l.size=size
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=bpy.data.objects.new('l',l); o.location=loc; sc.collection.objects.link(o); aim(o,tgt); o.visible_camera=cam; return o
def cam(loc,tgt,lens,fs=None,foc=None,roll=0):
    k=bpy.data.cameras.new('c'); k.lens=lens; k.sensor_fit='VERTICAL'; k.sensor_height=36; o=bpy.data.objects.new('c',k); o.location=loc; sc.collection.objects.link(o); aim(o,tgt)
    o.rotation_euler.rotate_axis('Z',roll); sc.camera=o
    if fs: k.dof.use_dof=True; k.dof.aperture_fstop=fs; k.dof.focus_distance=foc or (Vector(tgt)-Vector(loc)).length
def plane(loc,sz,m,rot=(0,0,0)):
    bpy.ops.mesh.primitive_plane_add(size=sz,location=loc,rotation=rot); o=bpy.context.object; o.data.materials.append(m); return o
def fog(d,loc,s,col=(1,1,1)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.scale=s
    m=bpy.data.materials.new('fog'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); O=nt.nodes.new('ShaderNodeOutputMaterial'); v=nt.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value=d; v.inputs['Color'].default_value=(*col,1); v.inputs['Anisotropy'].default_value=.5; nt.links.new(v.outputs[0],O.inputs['Volume']); o.data.materials.append(m)
def grid9(m,ac,j=None):
    o=[]; W=1.72;H=3.05;g=.1
    for k,ch in enumerate('DJOROBITE'):
        r,q=divmod(k,3); x=-(3*W+2*g)/2+q*(W+g); z=(1-r)*(H+g)-H/2; h=H; ww=W
        if ch=='I': x+=.35; ww=W-.7
        if k==8: h=H*.77
        o.append(glyph(ch,x,z,ww,h,.9,m))
        if k==8: o.append(accent(x+W*.5,z+H*.89,1.45,ac,d=.9))
    return o
