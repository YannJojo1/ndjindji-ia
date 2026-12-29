exec(open('/tmp/claude-0/s/606774537981/scratchpad/lib_f.py').read())
from mathutils import Matrix, noise
from mathutils.bvhtree import BVHTree
import bmesh
random.seed(7); FPS=30; P=60/123.02
def cl(x,a=0,b=1): return max(a,min(b,x))
def lin(t,a,b): return cl((t-a)/(b-a))
def eo(x,n=4): return 1-(1-cl(x))**n
def ei(x,n=3): return cl(x)**n
def io(x): x=cl(x); return x*x*x*(x*(6*x-15)+10)
def mx(a,b,k): return a+(b-a)*k
def v3(a,b,k): return Vector(a).lerp(Vector(b),k)
def ctr(o):
    me=o.data; lo=Vector([min(v.co[i] for v in me.vertices) for i in range(3)]); hi=Vector([max(v.co[i] for v in me.vertices) for i in range(3)]); q=(lo+hi)/2
    me.transform(Matrix.Translation(-q)); o.location=o.location+q; o['h']=list(o.location); o['s']=list(hi-lo); return o
def hm(o): return Vector(o['h'])
def cset(loc,tgt,lens=None,roll=0,foc=None):
    o=sc.camera; o.location=loc; aim(o,tgt); o.rotation_euler.rotate_axis('Z',roll)
    if lens: o.data.lens=lens
    if foc: o.data.dof.focus_distance=foc
def em(m,s):
    b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Emission Strength'].default_value=s
def glow(n,s=2,c=WH): return mat(n,c,emit=c,es=s)
def W(*a,**k): return [ctr(o) for o in word(*a,**k)]
def shards(x0,z0,ww,hh,d,m,y=0,n=26):
    # mot masqué : tranches mélangées, volontairement illisibles
    out=[]
    for i in range(n):
        w=random.uniform(.05,.2)*ww; h=hh/7*.8; bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.scale=(w,d,h)
        o.location=(random.uniform(x0+w/2,x0+ww-w/2),y,z0+hh*((i%7)+.5)/7); o.data.materials.append(m); 
        me=o.data
        for v in me.vertices: v.co.x+=v.co.z*random.choice([-.35,.35,0])
        o['h']=list(o.location); out.append(o)
    return out
def slices(o,n):
    # découpe horizontale d'une lettre
    out=[]; hz=o['s'][2]
    for i in range(n):
        bm=bmesh.new(); bm.from_mesh(o.data)
        a=-hz/2+hz*i/n; b=a+hz/n
        for z,nn in((a,(0,0,-1)),(b,(0,0,1))):
            r=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,z),plane_no=nn,clear_outer=True)
            bmesh.ops.holes_fill(bm,edges=[e for e in r['geom_cut'] if isinstance(e,bmesh.types.BMEdge)])
        me=bpy.data.meshes.new('sl'); bm.to_mesh(me); bm.free()
        if not me.vertices: continue
        me.materials.clear(); me.materials.append(o.data.materials[0]); q=bpy.data.objects.new('sl',me); q.location=o.location; sc.collection.objects.link(q); ctr(q); out.append(q)
    bpy.data.objects.remove(o); return out
def torus(R,r,m,loc=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,major_segments=64,minor_segments=20,location=loc); o=bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o
def chain():
    ch=mat('chain',(.7,.71,.75),1,.13,rv=.07); E=bpy.data.objects.new('E',None); sc.collection.objects.link(E)
    for i in range(17):
        t=i-8; k=torus(.42,.135,ch)
        for v in k.data.vertices: v.co.x+=.2*(1 if v.co.x>0 else -1)
        k.location=(t*.62,0,.0605*t*t-1); k.rotation_euler=(math.pi/2+(.75 if i%2 else -.75),-math.atan(.121*t),0); k.parent=E
    ac=coral(.8); G=bpy.data.objects.new('G',None); sc.collection.objects.link(G); G.parent=E; G.location=(0,0,-1.2)
    for q in (accent(-.1,-.95,3.9,mat('pend',(.8,.81,.85),1,.24),d=.5,y=-.1),accent(-.1,-.95,2.6,ac,d=.12,y=-.36)): q.parent=G
    light((-5,-5,5),(0,0,-1),2,700,sy=7); light((5,-3,1),(0,0,-1),1.5,900,VIO,sy=7); light((1,-9,-7),(0,0,-2),6,700)
    return E,G,ac
def city(wins=420,dep=2.4):
    m=conc(); L=word('HIMRA',-5.8,0,11.6,12.5,dep,m,.62,bev=.04,fo=F2)
    for i,o in enumerate(L): o.location.y=[0,.7,-.4,.5,-.2][i]
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); T=[(BVHTree.FromObject(o,dg),o) for o in L]
    G=[glow(f'w{i}',9,(1,.9,.8) if i%4 else (.5,.25,1)) for i in range(8)]; cw=glow('cw',7,COR); n=0
    for k in range(wins):
        x=round(random.uniform(-5.7,5.7)/.2)*.2; z=round(random.uniform(.6,12.1)/.34)*.34
        for t,o in T:
            r=[t.ray_cast(Vector((x+a,-9,z+b)),Vector((0,1,0)))[0] for a in(-.09,.09) for b in(-.13,.13)]
            if all(q is not None and abs(q.y+dep/2)<.02 for q in r):
                bpy.ops.mesh.primitive_cube_add(size=1,location=(x,o.location.y-dep/2-.005,z)); q=bpy.context.object; q.scale=(.07,.02,.19); q.data.materials.append(cw if n==25 else G[random.randrange(8)]); n+=1; break
    plane((0,0,0),200,wet()); light((0,14,5),(0,0,8),14,26000,VIO,sy=12); light((-13,-22,15),(0,0,7),4,15000,(.9,.93,1),sy=8); fog(.013,(0,6,12),(70,46,30)); return L,G
def spheres(txt=True):
    plane((0,0,0),80,wet()); chrome=mat('chr',(.86,.87,.9),1,.02); gl=mat('gl',(1,1,1),0,0,trans=1); S=[]
    Ps=[(0,.2,1.5,1.5),(-1.9,-1.4,.8,.8),(1.75,-1.7,.9,.9),(-1.5,2.6,1.1,1.1),(2.2,1.8,.95,.95),(-.35,-3.1,.55,.55),(.95,-3.7,.38,.38)]; ac=coral(3)
    for i,(x,y,z,r) in enumerate(Ps):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r,segments=64,ring_count=32,location=(x,y,z)); q=bpy.context.object; bpy.ops.object.shade_smooth(); q.data.materials.append(gl if i in(1,2,5) else chrome); q['h']=[x,y,z]; g=[q]
        if i in(1,2,5): g.append(ctr(accent(x,z,r*.42,ac,y=y,d=.08)))
        S.append(g)
    X=W('SEPT',-3.3,3.5,6.6,4.6,.8,steel(),.12,y=5.5); word('HIMRA',-4,0,8,3.6,.2,glow('refl',2.2),.2,y=-13)
    light((-6,-3,8),(0,0,1),2,900,sy=6); light((6,2,3),(0,0,1),2,1300,VIO,sy=6); light((0,9,8),(0,5,4),6,500,VIO); return S,X
def nine(ac=1.1,back=True):
    o=[ctr(q) for q in grid9(steel(),coral(ac))]; Y=[0,.5,-.2,.35,-.45,.25,-.15,.4,-.3,-.55]
    for q,y in zip(o,Y): q['h']=[q.location.x,q.location.y+y,q.location.z]; q.location=q['h']
    light((-7,-10,6),(0,0,1),5,2600,sy=5); light((3,-14,-9),(0,0,-2),7,900,(.8,.82,1),sy=2.5); light((6,-3,-2),(0,0,-1),2,1100,VIO,sy=9); light((0,-9,9),(0,0,2),8,260); light((-5,-2,-6),(0,0,-3),2,300,VIO)
    if back: plane((0,1.2,0),40,black(),(math.pi/2,0,0))
    return o
def hearse():
    m=black(); word('CORB',-2.6,3.0,5.2,2.75,1.2,m,.12); word('ILL',-2.6,.05,5.2,2.75,1.2,m,.12); word('ARD',-2.6,-2.9,5.2,2.75,1.2,m,.12); plane((0,0,-2.92),80,wet()); h=glow('hl',60,(1,.96,.9))
    for x in(-1.69,1.69): bpy.ops.mesh.primitive_cylinder_add(vertices=160,radius=.3,depth=.12,location=(x,-1.35,-2.3),rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(h)
    a=light((0,7,2),(0,0,1),5,2600,VIO); b=light((-5,-12,7),(0,0,1),1.2,900,sy=9); light((6,-5,4),(0,0,1),.8,600,sy=9); fog(.035,(0,2,3),(24,22,14)); accent(2.35,-2.35,.35,coral(2),y=-.75,d=.1); return h,a,b
def crown():
    ch=mat('chr',(.8,.81,.85),1,.3,rv=.06); E=bpy.data.objects.new('E',None); sc.collection.objects.link(E); ac=coral(1.2); R=2.7; t='LACOURONNE'; pos=[-1.3,-.35]+[1+i*1.0 for i in range(8)]
    tot=10.4
    for ch_,p in zip(t,pos):
        a=(p-4)/tot*6.283; o=ctr(glyph(ch_,-.75,0,1.45,2.7,.35,ch)); o.location=(R*math.sin(a),-R*math.cos(a),0); o.rotation_euler=(0,0,a); o.parent=E
        k=ctr(accent(0,0,1.1,ac if p==4 else ch,d=.3)); k.location=(R*math.sin(a),-R*math.cos(a),2.05); k.rotation_euler=(0,0,a); k.parent=E
    for z in(-1.55,1.5): q=torus(R,.13,ch,(0,0,z)); q.parent=E
    light((-5,-11,5),(0,0,0),6,3200,sy=7); light((6,-5,0),(0,0,0),3,2200,VIO,sy=8); light((0,-1,14),(0,0,0),7,1500); light((0,4,-5),(0,0,0),5,900,VIO); light((0,-8,-6),(0,0,0),6,350); return E
n=name; fr0,fr1=0,0; upd=None; C=lambda fs=None,l=45: cam((0,-15,0),(0,0,0),l,fs)
T={}  # id:(début,fin)
exec(open(R+'cuts.py').read()); t0,t1=T[n]
if n=='01':
    C(); bg=glow('bg',0,(.75,.7,1)); plane((0,3,0),30,bg,(math.pi/2,0,0))
    pts=[(-3.6,-6),(-3.5,-2.6),(-3.0,-1.5),(-1.7,-.75),(-1.25,-.2),(-1.45,.7),(-1.4,1.8),(-1.0,2.7),(-.45,3.2),(.1,3.35),(.65,3.1),(1.1,2.5),(1.4,1.7),(1.4,.7),(1.2,-.2),(1.75,-.75),(3.0,-1.45),(3.5,-2.6),(3.6,-6)]
    
    def cr_(p):
        o=[]; q=[p[0]]+p+[p[-1]]
        for i in range(1,len(q)-2):
            for j in range(8):
                u=j/8; a,b,c0,d=q[i-1],q[i],q[i+1],q[i+2]; o.append(tuple(.5*(2*b[k]+(c0[k]-a[k])*u+(2*a[k]-5*b[k]+4*c0[k]-d[k])*u*u+(3*b[k]-a[k]-3*c0[k]+d[k])*u**3) for k in(0,1)))
        return o+[p[-1]]
    pts=cr_(pts); me=bpy.data.meshes.new('s'); me.from_pydata([(x,0,z-.4) for x,z in pts],[],[tuple(range(len(pts)))]); o=bpy.data.objects.new('s',me); me.materials.append(mat('k',(.004,.004,.005),0,1)); sc.collection.objects.link(o)
    def upd(t): f=2.6*math.exp(-t/.07) if t>.03 else 0; em(bg,f+(.5*math.exp(-(t-.23)/.05) if t>.23 else 0)); cset((.05*math.sin(t*150),-15,.08*math.sin(t*190)),(0,0,0),45-8*t)
if n=='02':
    o=nine(); C(); L=bpy.data.lights
    def upd(t):
        for i,q in enumerate(o[:9]): k=eo(lin(t,0,.16),3); q.location=hm(q)+Vector((0,-1.4*(1-k)*(1+i%3),0))
        a=o[9]; k=eo(lin(t,.72,.94),3); a.location=hm(a)+Vector((0,-2*(1-k),7*(1-k)));  em(a.data.materials[0],mx(.1,1.1,lin(t,.9,1.0))+3*math.exp(-abs(t-.96)/.08)*(t>.94))
        k=eo(lin(t,.0,1.15),4); q=ei(lin(t,1.75,2.3),3); sh=.08*math.exp(-t/.12)*math.sin(t*110)+.05*math.exp(-abs(t-.96)/.08)*(t>.94)
        p=v3((-1.9,-5,-3.6),(-2.3,-14.6,-2.2),k).lerp(Vector((0,-.6,.0)),q); g=v3((.5,0,-.7),(-.02,0,-.02),k).lerp(Vector((0,3,0)),q); cset(p+Vector((sh,0,sh)),g,mx(30,48,k)-20*q)
if n=='03':
    fab=mat('fab',(.03,.03,.036),0,.9,bump=1,scale=70,stretch=(1,3,1)); th=mat('th',(.9,.9,.93),0,.7,bump=.6,scale=60,stretch=(1,1,6)); st=mat('zz',(.75,.76,.8),1,.2)
    U=bpy.data.objects.new('U',None); D=bpy.data.objects.new('D',None); [sc.collection.objects.link(e) for e in(U,D)]
    for e,s in((U,1),(D,-1)):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(0,.2,s*5.05)); q=bpy.context.object; q.scale=(16,.3,10); q.data.materials.append(fab); q.parent=e
    for q in word('SALE',-2.6,.75,5.2,3.3,.12,th,.12,bev=0): q.parent=U
    for q in word('HATER',-2.6,-4.05,5.2,3.3,.12,th,.12,bev=0): q.parent=D
    TE=[]
    for i in range(64):
        bpy.ops.mesh.primitive_cube_add(size=1); q=bpy.context.object; q.scale=(.13,.3,.34); q.data.materials.append(st); TE.append((q,(i-32)*.17,1 if i%2 else -1))
    vb=glow('vb',1.5,VIO); plane((0,1.5,0),40,vb,(math.pi/2,0,0)); sl=accent(0,0,1.1,coral(1.2),d=.5,y=-.3); light((-6,-6,5),(0,0,0),2,900,sy=6); light((5,-5,-4),(0,0,0),2,500,(.8,.8,1)); C()
    def upd(t):
        x=mx(-5.5,5.5,io(lin(t,.85,1.62))); sl.location=(x,0,0); op=ei(lin(t,1.35,1.95),2)*5; U.location.z=op; D.location.z=-op
        for q,a,s in TE: g=(.9*(1-math.exp(-max(0,x-a)*.9)) if a<x else 0); q.location=(a,-.05,s*(.07+g*.5)+s*op)
        cset((mx(1.6,-.6,io(t/1.7)),mx(-9.5,-13.5,eo(t/1.2)),mx(1.6,0,eo(t/1.0))),(0,0,0),45,.05)
if n=='04':
    E,G,ac=chain(); G.scale=(.8,.8,.8); w=steel(); A=W('MA',-2.2,.2,4.4,2.4,.5,w,.1,y=2.4); B=W('CHUTE?',-2.65,-4.9,5.3,2.6,.5,w,.08,y=2.4); plane((0,3.4,0),40,matte(),(math.pi/2,0,0)); C(2.8,48); light((0,-9,6),(0,2,-2),5,900)
    def upd(t):
        k=lin(t,0,.42); z=9*(1-k)**2 if t<.42 else .5*math.exp(-(t-.42)*5)*abs(math.sin((t-.42)*14)); E.location=(0,0,4.4+z); G.rotation_euler=(0,.45*math.exp(-t*1.6)*math.sin(t*9),0)
        for i,q in enumerate(A+B): s=.18+.05*i; k=lin(t,s,s+.22); q.location=hm(q)+Vector((0,0,11*(1-k**2))); q.rotation_euler=(0,(1-k)*(.6 if i%2 else -.6),0)
        cset((-1.2+.8*t,-15,-1.5),(0,0,0),44,.04*math.exp(-t*2),15)
if n=='05':
    bg=plane((0,2,0),60,glow('c',.95,COR),(math.pi/2,0,0)); k_=mat('kk',(.004,.004,.005),0,.6); A=W('VA',-2.75,2.15,5.5,3.6,.6,k_,.1); B=W('AUX',-2.75,-1.75,5.5,3.6,.6,k_,.1); D=W('DIABLES',-2.75,-5.65,5.5,3.6,.6,k_,.08); C(); light((0,-10,10),(0,0,0),5,500)
    def upd(t):
        for g,s,dx in((A,.02,-8),(B,.16,8),(D,.32,-8)):
            k=eo(lin(t,s,s+.13),3)
            for q in g: q.location=hm(q)+Vector((dx*(1-k),0,0)); q.scale=(1+2.2*(1-k),1,1)
        cset((0,mx(-15.4,-14.6,t/.9),0),(0,0,0),45-14*ei(lin(t,.72,.92)),.0)
if n=='06':
    h,a,b=hearse(); C(); rp=W('DANS LE RAP',-2.6,6.2,5.2,.62,.1,glow('rr',1.6),.09,y=-.8); [setattr(q.location,'x',q.location.x) for q in rp]
    def upd(t):
        on=(t>1.1); fl=on*(60 if t>1.2 or int(t*30)%2 else 10); em(h,fl+300*ei(lin(t,1.95,2.4))); a.data.energy=mx(150,2600,eo(lin(t,.98,1.12),2)); b.data.energy=mx(30,900,lin(t,1.0,1.15))
        for i,q in enumerate(rp): q.scale=(1,)*3 if t>.02+.05*i else (0,0,0)
        k=ei(lin(t,1.5,2.4),2.6); sh=.07*math.exp(-(t-1.12)*8)*math.sin(t*120)*(t>1.12); cset(v3((1.5,-16.5,-2.2),(1.1,-14.5,-1.9),io(t/1.5)).lerp(Vector((-1.69,-2.6,-2.25)),k)+Vector((sh,0,sh)),v3((0,0,1.2),(-1.69,0,-2.3),k),40)
if n=='07':
    st=mat('wall',(.6,.61,.66),1,.24,bump=.06,rv=.07)
    for s in(-1,1):
        E=bpy.data.objects.new('E',None); sc.collection.objects.link(E); E.rotation_euler=(0,0,s*-math.pi/2 if s<0 else -math.pi/2); 
        E.rotation_euler=(0,0,math.pi/2); E.location=(s*2.5,0,0)
        if s>0: E.rotation_euler=(0,0,-math.pi/2); E.location=(2.5,46,0)
        for q in word('DJOROBITE',0,0,46,7.4,.7,st,.5): q.parent=E
    plane((0,20,-.05),120,wet()); plane((0,20,7.6),120,black()); ac=ctr(accent(0,3.8,2.6,coral(2.4),y=47,d=.6)); light((0,49,4),(0,20,3),5,5200,VIO,sy=7)
    for y in(6,20,34): light((0,y,7.4),(0,y,0),1.6,1500,sy=9)
    C()
    def upd(t):
        k=io(lin(t,-.25,2.35))*.985; y=mx(-7,46.4,k); cset((.5*math.sin(t*2.2),y,3.4),(0,y+12,3.7),mx(24,19,lin(t,0,2)),.12*math.sin(t*2.6)); ac.rotation_euler=(0,0,0)
if n=='08':
    E=crown(); C(3.2,44); plane((0,0,-2.4),60,wet())
    def upd(t):
        k=io(t/2.8); E.rotation_euler=(0,0,mx(2.3,-1.9,lin(t,.0,2.55)**.9)); u=ei(lin(t,2.1,2.8),2); cset(v3((0,-10.5,-1.4),(0,-11.5,3.6),k).lerp(Vector((0,-2,13)),u),(0,0,mx(.3,0,k)),mx(40,46,k),.1*(1-k),10.5)
if n=='09':
    st=steel(); X=W('PIÈGE',-3.0,.3,6.0,4.6,1.4,st,.08); Y=W('CADEAU',-3.0,-4.9,6.0,4.6,1.4,st,.08); rb=coral(1); bpy.ops.mesh.primitive_cube_add(size=1,location=(0,.4,0)); r1=bpy.context.object; r1.scale=(.5,.3,30); r1.data.materials.append(rb)
    bk=mat('bk',(.004,.004,.005),0,.8); J=[]
    for s in(1,-1): bpy.ops.mesh.primitive_cube_add(size=1); q=bpy.context.object; q.scale=(20,.3,10); q.data.materials.append(bk); J.append(q)
    plane((0,2.2,0),40,matte(),(math.pi/2,0,0)); light((-7,-10,6),(0,0,1),5,2200,sy=5); light((6,-4,-3),(0,0,0),2,1300,VIO,sy=8); light((2,-14,-9),(0,0,-2),6,700); C()
    def upd(t):
        a=eo(lin(t,0,.14),3); b=eo(lin(t,.98,1.12),3)
        for q in X: q.location=hm(q)+Vector((0,0,8*(1-a)-.25*lin(t,.98,1.05)))
        for q in Y: q.location=hm(q)+Vector((0,0,-9*(1-b)))
        r1.scale.x=.5*eo(lin(t,1.08,1.2)); c_=ei(lin(t,1.32,1.58),2); [setattr(q,'location',(0,-3,s*mx(12,4.95,c_))) for q,s in zip(J,(1,-1))]
        sh=.1*math.exp(-abs(t-1.05)*12)*(t>1.05)*math.sin(t*120); cset((mx(2.4,.6,t/1.6),-14.5,1+sh),(0,0,sh),44,-.05+.05*t)
if n=='10':
    L,G=city(); hx=-5.65; lx=-5.8+.185; ww=glow('tw',1.3); tx=[]
    for i,(s,z) in enumerate((('TU',3.18),('VAS',3.05),('RAGER',2.92))): tx.append(word(s,-5.735,z,.27,.105,.01,ww,.008,y=-1.215,bev=0))
    sd=shards(-5.735,2.76,.27,.12,.01,ww,y=-1.215,n=24); lb=W('LOUBOUTINS',-3.0,.12,5.6,1.7,.3,mat('lb',(.9,.9,.93),0,.4,emit=WH,es=.7),.08,y=-14,bev=0); so=accent(-.05,-14.6,1.3,coral(2.2),flat=True,y=.06,d=.1); so.scale=(3.2,1,1)
    ta=ctr(accent(-5.62,3.34,.05,coral(2.5),y=-1.215,d=.02)); kl=light((-6.6,-3,3.6),(-5.6,-1.2,3),.4,14); C()
    def upd(t):
        for g,s in zip(tx,(1.12,1.2,1.34)):
            for q in g: q.scale=(1,1,1) if t>s else (0,0,0)
        for i,q in enumerate(sd): v=t>1.8+.012*i; q.scale=(q.scale.x or .03,.01,.0137) if v else (0,0,0)
        ta.scale=(1,)*3 if t>.12 else (0,0,0); k=lin(t,2.15,4.9); q=io(k)**1.0; p0=Vector((mx(-5.66,-5.55,t/2.4),mx(-1.75,-2.75,eo(t/2.4,2)),mx(3.3,2.98,io(lin(t,.5,1.5))))); a=eo(k,2.4)*q**.4; p=p0.lerp(Vector((-.9,-25.5,1.5)),q); cset(p,v3((-5.6,0,mx(3.33,3.0,io(lin(t,.5,1.5)))),(-.05,0,6.6),q),mx(42,31,q)); kl.data.energy=14*(1-q)
        for i,o in enumerate(lb): s=eo(lin(t,4.3+.04*i,4.5+.04*i),3); o.location=hm(o)+Vector((9*(1-s),0,0)); 
        s=eo(lin(t,4.42,4.75),3); so.location=(-12*(1-s)-.2,0,0); em(G[0],9)
if n=='12':
    cc=conc(); o=word('M',-3,0,6,11,16,cc,0,bev=.03,fo=F2)[0]; o.location.y=8; w1=glow('w1',7,(1,.9,.8)); w2=glow('w2',7,(.5,.25,1)); cw=glow('cw',6,COR); bpy.context.view_layer.update(); t_=BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get()); X0=None
    # trouve le passage gauche sous le V
    hits=t_.ray_cast(Vector((-1.4,0,1.2)),Vector((-1,0,0)))[0]; hr=t_.ray_cast(Vector((-1.4,0,1.2)),Vector((1,0,0)))[0]; xl=hits.x if hits else -2; xr=hr.x if hr else 0; xc=(xl+xr)/2; print('PASS',xl,xr)
    for y in range(0,32):
        for z in(.7,1.35,2.0,2.65):
            for sx,x in((1,xl),(-1,None)):
                if random.random()<.45: continue
                Y=y*.5-7.6+8-.0; r=t_.ray_cast(Vector((xc,Y-8,z)),Vector((-sx,0,0)))[0]
                if not r: continue
                bpy.ops.mesh.primitive_cube_add(size=1,location=(r.x,Y,z)); q=bpy.context.object; q.scale=(.03,.26,.12); q.data.materials.append(cw if (y,z,sx)==(18,1.35,1) or (y==20 and z==2.0) else (w1 if random.random()<.7 else w2))
    plane((0,0,0),200,wet()); g=[]; w=steel(); gw=xr-xl
    zz=glow('ty',1.6); g=[W('TU',xc-.42,1.95,.84,.55,.1,zz,.04,y=19),W('VAS',xc-.42,1.33,.84,.55,.1,zz,.03,y=19),W('RAGER',xc-.42,.71,.84,.55,.1,zz,.02,y=19)]; sd=shards(xc-.42,.2,.84,.42,.05,zz,y=19,n=28); light((xc,22,3),(xc,10,1),6,1500,VIO); light((-8,-14,9),(-1,0,3),3,3500,(.9,.93,1)); C()
    def upd(t):
        for a,s in zip(g,(0,.08,.2)):
            for q in a: q.scale=(1,1,1) if t>s else (0,0,0)
        k=ei(lin(t,0,1.9),1.5); y=mx(-9,15.8,k); cset((xc,y,mx(1.5,1.28,k)),(xc,y+8,mx(2.0,1.3,k)),mx(26,30,k),.08*math.sin(t*3))
        for q in sd: q.location=Vector(q['h'])+Vector((.02*math.sin(t*40+q['h'][0]*50),0,0))
if n=='13':
    S,X=spheres(); C(2.4,42)
    def upd(t):
        for i,q in enumerate(X): k=eo(lin(t,.02+.04*i,.2+.04*i),3); q.location=hm(q)+Vector((0,0,-7*(1-k)))
        for i,g in enumerate(S):
            s=.18+.17*i; k=lin(t,s,s+.2); z=9*(1-k*k) if k<1 else .5*math.exp(-(t-s-.2)*7)*abs(math.sin((t-s-.2)*15))
            for q in g: q.location=hm(q)+Vector((0,0,z))
        a=io(t/2); cset((mx(-1.4,1.3,a),-11.5,mx(1.6,2.6,a)),(0,0,3.3),mx(39,43,a),0,mx(8,11,io(lin(t,.6,1.6))))
if n=='14':
    L,G=city(); ww=glow('dw',2.2); A=W('DISPA',-3.1,2.45,6.2,2.5,.3,ww,.1,y=-9); B=W('RAÎTRE',-3.1,-.3+.4,6.2,2.2,.3,ww,.1,y=-9); C()
    def upd(t):
        for i,q in enumerate(A+B): q.scale=(1,1,1) if t>.12+.03*i else (0,0,0)
        for i,m in enumerate(G): em(m,9 if t<.25+.09*i else 0)
        for l in bpy.data.lights: l.energy=(26000 if l.color[0]<.5 else 15000)*mx(1,.12,io(lin(t,.25,1)))
        cset((mx(3.5,2.2,t),mx(-25,-28,t),3.2),(0,0,6.4),33)
if n=='15':
    L,G=city(180); cc=mat('dc',(.5,.5,.53),0,.75,bump=.8,scale=9); PZ=[]
    for w,z in(('DÉ',5.0),('FAI',2.55),('TE',.1)):
        for q in W(w,-2.7,z,5.4,2.3,.9,cc,.1,y=-10): PZ+=slices(q,5)
    D=[(random.uniform(-1,1),random.uniform(-2.2,.2),random.uniform(-3,3),random.uniform(-4,4)) for _ in PZ]; ac=accent(1.9,.35,.9,coral(2),y=-12.2,d=.2); light((-7,-20,8),(0,-10,3),3,1600,sy=5); C()
    def upd(t):
        for m in G: em(m,1.2)
        for q,(a,b,r,s) in zip(PZ,D):
            h=hm(q); s0=.95+.32*(h.z/7.5); u=max(0,t-s0); z=h.z-7*u*u; g=q['s'][2]/2*.9
            if z<g: z=g
            q.location=(h.x+a*u*1.1+(.02*math.sin(t*160+h.z) if .5<t<s0 else 0),h.y+b*u,z); q.rotation_euler=(r*min(u,.7),s*min(u,.7)*.5,0)
        cset((0,-27,2.4),(0,0,5.3),34)
if n=='16':
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90,y_subdivisions=150,size=2); o=bpy.context.object; me=o.data; base=[(v.co.x*4.2,v.co.y*7.28) for v in me.vertices]; bpy.ops.object.shade_smooth()
    m=mat('pg',(1,1,1),0,.62,bump=.25,scale=120); nt=m.node_tree; im=nt.nodes.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(R+'pagne.png'); b=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); uv=nt.nodes.new('ShaderNodeUVMap'); nt.links.new(uv.outputs[0],im.inputs[0]); nt.links.new(im.outputs[0],b.inputs['Base Color']); me.materials.append(m)
    light((-7,-7,8),(0,0,0),1.6,1500,sy=6); light((6,-5,-3),(0,0,0),2,900,(.75,.7,1),sy=6); light((0,-9,9),(0,0,0),6,260); C(4,44)
    def upd(t):
        ph=1.6*t+.9*t*t
        for v,(x,z) in zip(me.vertices,base): v.co=(x+.12*math.sin(z*1.3+ph),.42*math.sin(x*1.1+z*.55-ph*2.1)+.22*math.sin(z*1.7-x*.8+ph*1.6)+.1*math.sin(x*4+ph*3),z)
        me.update(); a=lin(t,0,2.9); q=io(lin(t,.75,1.5)); cset((mx(-1.6,.6,a),mx(-9.5,-12.3,q)+4.5*ei(lin(t,2.3,2.95),2),mx(4.5,.6,q)),(0,0,mx(3.6,.45,q)),44,mx(-.16,.04,io(a)),mx(8.5,11.5,q))
if n=='17a':
    o=nine(1.6); C()
    def upd(t): cset((mx(9.5,8.2,eo(t/.4)),-9.5,mx(3,2.3,t)),(0,0,0),mx(34,44,eo(t/.35)),.16)
if n=='17b':
    E,G,ac=chain(); C(1.6,60)
    def upd(t): G.rotation_euler=(0,.25*math.sin(t*9),0); cset((3.2-1.4*t,-5.4,-3.4),(0,0,-1.7),mx(34,42,eo(t/.35)),-.22,6.2)
if n=='17c':
    h,a,b=hearse(); C()
    def upd(t): em(h,60 if int(t*15)%2==0 or t>.3 else 5); cset((mx(-5.5,-4.4,t),-8.5,-2.5),(0,0,.3),mx(26,31,eo(t/.35)),.1)
if n=='17d':
    L,G=city(); C()
    def upd(t): cset((mx(9,7,t),-15,mx(20,17,eo(t/.4))),(0,0,4.6),31,-.18)
if n=='17e':
    S,X=spheres(); C(2,60)
    def upd(t): cset((mx(.9,.2,t),-8.6,1.9),(0,.2,1.75),mx(52,68,eo(t/.4)),0,7.2)
if n=='17f':
    E=crown(); plane((0,0,-2.4),60,wet()); C()
    def upd(t): E.rotation_euler=(0,0,.3-t*2.4); cset((0,-1.2,mx(11.5,10,eo(t/.4))),(0,0,0),40,t*.4)
if n=='18':
    st=steel(); A=W("PEP'S",-3.0,-1.9,6.0,4.4,1.1,st,.08); B=W('PEPE',-3.0,-1.9,6.0,3.7,1.1,st,.1); ac=coral(1.3); K=[ctr(accent(B[i].location.x+.05,2.45,1.35,ac,d=1.0)) for i in(1,3)]; fl=plane((0,0,-1.95),60,wet()); bpy.ops.mesh.primitive_cube_add(size=1); 
    bpy.data.objects.remove(bpy.context.object); light((-7,-9,7),(0,0,1),4,2300,sy=6); light((6,-4,0),(0,0,0),2,1400,VIO,sy=8); light((0,7,2),(0,0,1),7,2200,VIO); fog(.02,(0,2,3),(26,24,14)); C()
    def bnc(u,H): # rebond
        T_=.36; k=(u%T_)/T_; h=H*4*k*(1-k); c_=math.exp(-min(k,1-k)*16); return h,c_
    def upd(t):
        for i,q in enumerate(A):
            on=t<.72; h,c_=bnc(t+.05*i,2.6); k=eo(lin(t,0,.1)); q.scale=((1+.28*c_)*1,1,(1-.32*c_)) if on else (0,0,0); q.location=hm(q)+Vector((0,0,h-q['s'][2]*.16*c_))
        for g,i in[(B,i) for i in range(4)]+[(K,i) for i in range(2)]:
            q=g[i]; j=i if g is B else (1,3)[i]; on=t>=.72; u=t-.72; dm=math.exp(-max(0,u-.55)*2.2); h,c_=bnc(u+.06*j,3.0*dm+.02); c_*=dm; q.scale=(1+.28*c_,1,1-.32*c_) if on else (0,0,0); q.location=hm(q)+Vector((0,0,h*(1.0 if g is B else 1.25)-(q['s'][2]*.16*c_ if g is B else 1.2*c_)))
        cset((mx(-3,2.2,io(t/2.4)),-14.5,mx(-.6,.6,t/2.4)),(0,0,1.3),44-10*ei(lin(t,2.3,2.5)),.05*math.sin(t*5))
if n=='19':
    a=accent(0,0,1.0,coral(3),d=.35); world((0,0,0),0); C(l=50)
    def upd(t): cset((0,-14,0),(0,0,0),50)
if n=='20':
    a=accent(0,0,1.0,coral(3),d=.35); st=steel(); X=W('VOILÀ',-2.7,1.0,5.4,3.6,.8,st,.1,y=.3); Y=W('DIGBA',-2.7,-4.6,5.4,3.6,.8,st,.1,y=.3); C(); L=[light((-6,-8,6),(0,0,1),3,1500,sy=6),light((6,-3,-2),(0,0,0),2,1300,VIO,sy=8),light((1,-10,-8),(0,0,-2),5,600)]; E0=[l.data.energy for l in L]
    def upd(t):
        for g,s in((X,.0),(Y,.32)):
            for i,q in enumerate(g): k=eo(lin(t,s,s+.12),3); q.scale=(1,1,1) if t>=s else (0,0,0); q.location=hm(q)+Vector((0,-4*(1-k),0))
        r=ei(t/1.0,2)*.09; a.location=(r*math.sin(t*170),0,r*math.sin(t*211)); a.scale=(1+.35*ei(t,3),)*3; cset((0,mx(-15.2,-13.2,ei(t)),0),(0,0,0),45)
if n=='21':
    o=nine(1.6,False); st=o[0].data.materials[0]; vi=mat('v',(.25,.05,1),1,.25); SH=[]
    for i in range(170):
        s=random.uniform(.05,.3); vs=[Vector([random.uniform(-1,1)*s*e for e in(1.8,.35,1)]) for _ in range(5)]; me=bpy.data.meshes.new('f'); me.from_pydata(vs,[],[(0,1,2),(0,2,3),(0,3,1),(4,1,2),(4,2,3),(4,3,1)]); me.materials.append(vi if i%6==0 else st); q=bpy.data.objects.new('f',me); sc.collection.objects.link(q); r=random.uniform(.6,6.5); a=random.uniform(0,6.283); y=random.uniform(-9,3); SH.append((q,Vector((r*math.cos(a),y if r>3.2 else abs(y)*.4+1,r*1.4*math.sin(a))),Vector([random.uniform(-3,3) for _ in range(3)])))
    TG=[]
    for q in o: h=hm(q); f=h.normalized(); TG.append((TG[-1][0]+Vector((.25,-.1,1.75)),TG[-1][1]) if len(TG)==9 else (h+Vector((f.x,-random.choice([.5,1.5,3,4.5]),f.z*.9)),Vector([random.uniform(-.55,.55) for _ in range(3)])))
    hero=SH[0][0]; hero.scale=(2,2,2); light((0,5,0),(0,-10,0),7,5200,VIO); light((-8,-13,7),(0,-2,0),4,2600,sy=8); fog(.012,(0,0,0),(30,20,30)); C(3,34)
    RT=[1.46,1.46,1.46,1.95,1.95,1.95,2.44,2.44,2.44,2.62]
    def upd(t):
        b=eo(lin(t,.0,.42),4); dr=t*.1
        for i,(q,(g,r)) in enumerate(zip(o,TG)): c_=eo(lin(t,RT[i]-.16,RT[i]),3); k=b*(1+dr)*(1-c_); q.location=hm(q).lerp(g,k); q.rotation_euler=r*k*(1+dr)
        em(o[9].data.materials[0],1.6+5*math.exp(-abs(t-2.62)/.1)*(t>2.57))
        c_=ei(lin(t,1.3,2.5),2)
        for i,(q,p,r) in enumerate(SH): q.location=(p*b*(1+dr*1.5)) if i else Vector((mx(3,-3,lin(t,0,.5)),-1.2,mx(1.5,-1.2,lin(t,0,.5)))); q.rotation_euler=r*(b+t*.35); q.scale=(max(0,1-c_),)*3 if i else (2*(1-c_),)*3
        sh=.16*math.exp(-t*7)*math.sin(t*130)+sum(.07*math.exp(-(t-s)*14)*math.sin(t*130)*(t>s) for s in(1.46,1.95,2.44)); cset((mx(.2,1.0,t/3)+sh,mx(-10.5,-15.5,b)+2.6*io(lin(t,1.4,2.6)),-.6+sh),(0,0,0),mx(28,37,b)+3*lin(t,2,3),mx(-.12,.1,b)*(1-lin(t,1.3,2.4)),12)
if n=='22':
    slab=conc(); bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,-.5)); S=bpy.context.object; S.scale=(30,40,1); bpy.ops.object.transform_apply(scale=True); S.data.materials.append(slab)
    for o in word('HIMRA',-2.75,-.1,5.5,5.0,1.3,slab,.24,bev=0,flat=True,fo=F2): q=S.modifiers.new('c','BOOLEAN'); q.object=o; q.operation='DIFFERENCE'; q.solver='EXACT'; o.hide_render=True
    bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(S.evaluated_get(bpy.context.evaluated_depsgraph_get())); S.modifiers.clear(); S.data=me
    water=mat('wat',(.5,.4,1),0,.02,trans=1,bump=.35,scale=2.2); bot=mat('bot',(.2,.05,.9),0,.6,emit=VIO,es=0); plane((0,2,-.62),12,bot); wa=plane((0,2,-.6),12,water)
    nt=bot.node_tree; b=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); N=nt.nodes.new('ShaderNodeTexNoise'); N.inputs['Scale'].default_value=1.1; V=nt.nodes.new('ShaderNodeTexVoronoi'); V.feature='DISTANCE_TO_EDGE'; V.inputs['Scale'].default_value=5.5; V.voronoi_dimensions='4D'
    m_=nt.nodes.new('ShaderNodeMix'); m_.data_type='VECTOR'; m_.inputs[0].default_value=.45; l=nt.links.new; l(tc.outputs['Object'],m_.inputs[4]); l(tc.outputs['Object'],N.inputs['Vector']); l(N.outputs[1],m_.inputs[5]); l(m_.outputs[1],V.inputs['Vector']); cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(.27,.12,1,1); cr.color_ramp.elements[1].color=(.09,.012,.55,1); cr.color_ramp.elements[1].position=.09; l(V.outputs[0],cr.inputs[0]); l(cr.outputs[0],b.inputs['Emission Color'])
    D=W('DJOROBITE',-2.75,-2.35,5.5,1.45,.35,mat('st2',(.7,.71,.75),1,.24,bump=.02,scale=60,rv=.05),.07,flat=True)
    for o in D: o['h']=[o['h'][0],o['h'][1],.18]
    ac=coral(1.4); a=ctr(accent(2.5,-.64,.5,ac,y=.17,d=.35,flat=True)); tw=glow('tl',1.0); I=W('ON INVESTIT',-2.75,5.45,5.5,.62,.05,tw,.07,bev=0,flat=True); 
    for o in I[2:]: o['h']=[o['h'][0],o['h'][1],o['h'][2]]
    VI=W('VILLA PISCINE',-2.75,5.45,5.5,.62,.05,tw,.06,bev=0,flat=True); LL=[light((-7,3,6),(0,0,0),1.2,900,(1,.93,.88),sy=5),light((5,-6,8),(0,0,0),5,200,VIO),light((0,-2.2,15.6),(0,-2.2,0),9,1000,sy=4.6)]; E0=[l.data.energy for l in LL]; C()
    def upd(t): # 0 = 42.15
        f=io(lin(t,.05,1.7)); off=1-lin(t,4.15,4.35); wa.location.z=mx(-.6,-.12,f); em(bot,1.5*io(lin(t,.0,.8))*off); V.inputs['W'].default_value=t*.5
        for i,o in enumerate(I): o.scale=(1,1,1) if .02+.03*i<t<1.6 else (0,0,0)
        for i,o in enumerate(VI): o.scale=(1,1,1) if t>(1.65 if i<5 else 2.08)+.02*i else (0,0,0)
        for i,o in enumerate(D): k=eo(lin(t,.62+.03*i,.8+.03*i),3); o.location=hm(o)+Vector((0,0,-.6*(1-k)))
        for l,e in zip(LL,E0): l.data.energy=e*off
        em(tw,1.0*off); k=eo(lin(t,.95,1.12),3); q=io(lin(t,4.32,4.64)); a.scale=(1+.0*q,)*3 if t>.95 else (0,0,0); a.location=(hm(a)+Vector((0,0,5*(1-k)))).lerp(Vector((0,-.33,9)),q); em(ac,mx(1.4,3,1-off)*(1-lin(t,4.6,4.66)))
        u=io(lin(t,-.1,1.75)); cset(v3((3.4,-9.5,3.6),(0,-1.6,15),u),v3((0,1.2,0),(0,.95,0),u),mx(34,45,u),mx(.2,0,u)); 
        if u>.999: sc.camera.rotation_euler=(sc.camera.rotation_euler.x,sc.camera.rotation_euler.y,sc.camera.rotation_euler.z)
f0=round(t0*FPS); f1=round(t1*FPS); fl=list(range(f0,f1))
if len(sys.argv)>4 and sys.argv[4]!='all': fl=[f0+int((f1-f0)*float(x)) for x in sys.argv[4].split(',')]
D_=sys.argv[5] if len(sys.argv)>5 else 'fr'
sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=.45
def main_():
    # clés de mouvement : nécessaires au flou réel
    OB=[o for o in sc.objects if o.type in('MESH','EMPTY','CAMERA')]; st_={o.name:None for o in OB}; MV=set(); pe=None; K={}
    rng_=range(max(f0,min(fl)-1),min(f1,max(fl)+2)) if len(fl)<12 else range(f0,f1)
    for f in rng_:
        upd(f/FPS-t0); e=sc.camera.rotation_euler.copy()
        if pe: e.make_compatible(pe)
        pe=e; sc.camera.rotation_euler=e
        for o in OB:
            v=(tuple(o.location),tuple(o.rotation_euler),tuple(o.scale)); K.setdefault(o.name,[]).append((f,v))
    for o in OB:
        k=K[o.name]
        if all(v==k[0][1] for _,v in k): continue
        MV.add(o.name)
        for j,pth in enumerate(('location','rotation_euler','scale')):
            if all(v[j]==k[0][1][j] for _,v in k): continue
            for f,v in k: setattr(o,pth,v[j]); o.keyframe_insert(pth,frame=f)
            # pas d'interpolation adoucie
    def curves(o):
        an=o.animation_data.action
        if hasattr(an,'fcurves'): return an.fcurves
        return [fc for l in an.layers for q in l.strips for b in q.channelbags for fc in b.fcurves]
    for n_ in MV:
        for fc in curves(bpy.data.objects[n_]):
            for kp in fc.keyframe_points: kp.interpolation='LINEAR'
    for f in fl:
        p=R+f'{D_}/{f:04d}.png'
        if os.path.exists(p) and os.path.getsize(p)>1000: continue
        upd(f/FPS-t0); sc.frame_set(f); c.seed=f; sc.render.filepath=p[:-4]+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p[:-4]+'.tmp.png',p)
main_()
