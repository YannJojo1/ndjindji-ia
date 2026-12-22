"""Décor : rue commerçante d'Afrique centrale. Route selon Y ; kiosque à droite. Tous les noms d'enseignes sont fictifs."""
from character import *
RNG = np.random.default_rng(7)
def coll(n): c = bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c); return c
def box(B, a, b, a_=0.):
    x0, y0, z0 = a; x1, y1, z1 = b; B.add([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], a_)
def flat(o, bev=0.):
    o.data.polygons.foreach_set('use_smooth', [False]*len(o.data.polygons))
    if bev: m = o.modifiers.new('b', 'BEVEL'); m.width = bev; m.segments = 2
    return o
def inst(o, loc, rz=0, s=1, c=None, rx=0, ry=0):
    q = o.copy(); q.location = loc; q.rotation_euler = (rx, ry, rz); q.scale = (s, s, s) if np.isscalar(s) else s; (c or o.users_collection[0]).objects.link(q); return q

def wall_mat(name, col, dirt=.45):
    m, nt, N, L = mat(name); p = principled(nt); r = restvec(nt); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(r, sp.inputs[0])
    c = mixrgb(nt, ramp(nt, noise_tex(nt, 1.3, 6, .65, vec=r), .35, .7), [x*.80 for x in col], [min(1, x*1.08) for x in col])
    c = mixrgb(nt, ramp(nt, noise_tex(nt, 5, 8, .75, vec=r), .62, .70), c, [x*.55+.20 for x in col])     # peinture écaillée
    lo = nt.nodes.new('ShaderNodeMapRange'); L.new(sp.outputs[2], lo.inputs[0]); lo.inputs[1].default_value = .0; lo.inputs[2].default_value = .9; lo.inputs[3].default_value = dirt; lo.inputs[4].default_value = 0
    c = mixrgb(nt, lo.outputs[0], c, (.30, .155, .075))   # éclaboussures de latérite
    L.new(c, p.inputs['Base Color']); p.inputs['Roughness'].default_value = .88; bump(nt, noise_tex(nt, 60, 5, .7, vec=r), .3, .004, p); return m
def wood_mat(name, col):
    m, nt, N, L = mat(name); p = principled(nt); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (18, 18, 1.5); L.new(restvec(nt), mp.inputs[0])
    x = noise_tex(nt, 2, 5, .6, vec=mp.outputs[0]); L.new(mixrgb(nt, x, [y*.55 for y in col], [min(1, y*1.35) for y in col]), p.inputs['Base Color']); p.inputs['Roughness'].default_value = .75; bump(nt, x, .4, .003, p); return m
def tin_mat():
    m, nt, N, L = mat('tole'); p = principled(nt); r = restvec(nt); x = ramp(nt, noise_tex(nt, 2.2, 7, .7, vec=r), .46, .60)
    L.new(mixrgb(nt, x, (.46, .47, .48), (.27, .095, .035)), p.inputs['Base Color']); mr = nt.nodes.new('ShaderNodeMapRange'); L.new(x, mr.inputs[0]); mr.inputs[3].default_value = .75; mr.inputs[4].default_value = 0; L.new(mr.outputs[0], p.inputs['Metallic']); p.inputs['Roughness'].default_value = .45; return m
def corrugated(w, d, wave=.075, amp=.011):
    n = int(w/wave*8); xs = np.linspace(0, w, n); V = [(x, y, amp*math.sin(x/wave*2*math.pi)) for y in np.linspace(0, d, 4) for x in xs]; return np.array(V), [(j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i) for j in range(3) for i in range(n-1)]
def text(s, size, m, loc, rot, c, ext=.006, align='CENTER'):
    cu = bpy.data.curves.new(s, 'FONT'); cu.body = s; cu.size = size; cu.extrude = ext; cu.align_x = align; cu.align_y = 'CENTER'; cu.materials.append(m); cu.offset = size*.012
    o = bpy.data.objects.new(s, cu); o.location = loc; o.rotation_euler = rot; c.objects.link(o); return o

def ground(c):
    m, nt, N, L = mat('asphalte'); p = principled(nt); r = restvec(nt)
    a = mixrgb(nt, noise_tex(nt, .9, 6, .6, vec=r), (.085, .080, .076), (.19, .175, .16)); a = mixrgb(nt, ramp(nt, noise_tex(nt, .45, 7, .7, vec=r), .55, .75), a, (.33, .20, .115))
    sp = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(r, sp.inputs[0])
    e = nt.nodes.new('ShaderNodeMapRange'); L.new(sp.outputs[0], e.inputs[0]); e.inputs[1].default_value = -.9; e.inputs[2].default_value = .3; ed = nt.nodes.new('ShaderNodeMath'); ed.operation = 'MULTIPLY'; L.new(e.outputs[0], ed.inputs[0]); L.new(noise_tex(nt, 3, 6, .7, vec=r), ed.inputs[1]); a = mixrgb(nt, ed.outputs[0], a, (.42, .235, .12))
    L.new(a, p.inputs['Base Color']); p.inputs['Roughness'].default_value = .85; bump(nt, noise_tex(nt, 140, 4, .7, vec=r), .5, .006, p)
    g = mesh_obj('route', [(-7, -40, 0), (.3, -40, 0), (.3, 120, 0), (-7, 120, 0)], [(0, 1, 2, 3)], m, c); set_rest(g.data)
    m2, nt, N, L = mat('trottoir'); p = principled(nt); r = restvec(nt); br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = .5; br.inputs['Row Height'].default_value = .5; br.inputs['Mortar Size'].default_value = .008; br.offset = 0; L.new(r, br.inputs[0]); br.inputs['Color1'].default_value = (.42, .33, .25, 1); br.inputs['Color2'].default_value = (.50, .40, .30, 1); br.inputs['Mortar'].default_value = (.17, .11, .07, 1)
    q = mixrgb(nt, ramp(nt, noise_tex(nt, 1.7, 7, .7, vec=r), .42, .72), br.outputs[0], (.44, .25, .13)); L.new(q, p.inputs['Base Color']); p.inputs['Roughness'].default_value = .9; bump(nt, noise_tex(nt, 90, 4, .7, vec=r), .35, .004, p)
    B = Batch(); box(B, (.45, -40, -.2), (30, 120, .12)); box(B, (-30, -40, -.2), (-7.15, 120, .12)); t = flat(B.obj('trottoirs', m2, c)); 
    cw, cr = plain('bord_blanc', (.62, .60, .55), .8), plain('bord_rouge', (.45, .07, .045), .8)
    for mm, k in ((cw, 0), (cr, 1)):
        B = Batch(); [box(B, (x, y, -.1), (x+.16, y+.98, .135)) for y in range(-20+k, 60, 2) for x in (.3, -7.16)]; flat(B.obj('bordure', mm, c), .012)
    B = Batch(); [box(B, (-3.42, y, .002), (-3.30, y+1.6, .004)) for y in range(-20, 80, 4)]; flat(B.obj('ligne', plain('ligne', (.55, .53, .47), .8), c))

def kiosk(c):
    """Le kiosque : auvent de tôle à 2,06 m côté route, ballon coincé dans la gouttière."""
    x0, x1, y0, y1, h = 1.75, 3.45, -.55, 1.15, 2.0; blue, yel, wd = wood_mat('bois_bleu', (.035, .21, .42)), wood_mat('bois_jaune', (.72, .42, .05)), wood_mat('bois', (.30, .17, .085)); f = .12
    B = Batch(); W = .125   # planches verticales, côté route ouvert au-dessus du comptoir
    for y in np.arange(y0, y1-.02, W): box(B, (x0, y+.004, f), (x0+.03, y+W-.004, 1.0))
    for x in np.arange(x0, x1-.02, W): box(B, (x+.004, y0, f), (x+W-.004, y0+.03, h)); box(B, (x+.004, y1-.03, f), (x+W-.004, y1, h))
    box(B, (x1-.03, y0, f), (x1, y1, h+.1)); flat(B.obj('kiosque_planches', blue, c), .004)
    B = Batch(); box(B, (x0-.16, y0-.05, 1.0), (x0+.35, y1+.05, 1.045)); [box(B, (x0-.02, y-.04, f), (x0+.05, y+.04, h+.02)) for y in (y0+.04, y1-.04)]; box(B, (x0-.03, y0, 1.80), (x0+.02, y1, h+.02)); box(B, (x0-.02, y0-.03, h-.06), (x1, y0, h+.02)); flat(B.obj('kiosque_cadre', yel, c), .006)
    V, F = corrugated(y1-y0+.5, x1-x0+.62); a = math.radians(5); tin = tin_mat(); P = np.stack([x0-.36+V[:, 1]*math.cos(a), y0-.25+V[:, 0], 2.055+V[:, 1]*math.sin(a)+V[:, 2]], 1); o = mesh_obj('toit', P, [f_[::-1] for f_ in F], tin, c); set_rest(o.data); o.modifiers.new('s', 'SOLIDIFY').thickness = .004
    # gouttière qui retient le ballon
    B = Batch(); g = [(-.40, .050), (-.435, .035), (-.45, .0), (-.435, -.03), (-.40, -.045), (-.36, -.03), (-.345, 0)]
    for i in range(2):
        pass
    ys = np.linspace(y0-.27, y1+.27, 3); V = [(x0+p[0], y, 2.055+p[1]) for y in ys for p in g]; n = len(g); o = mesh_obj('gouttiere', V, [(j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i) for j in range(2) for i in range(n-1)], plain('zinc', (.45, .46, .47), .4, metal=.6), c); o.modifiers.new('s', 'SOLIDIFY').thickness = .004
    # enseigne peinte
    B = Batch(); box(B, (x0+.15, y0-.055, 1.35), (x1-.15, y0-.03, 1.78)); flat(B.obj('panneau', plain('panneau', (.80, .68, .42), .7), c), .005); red = plain('peint_rouge', (.50, .04, .03), .7); text('CHEZ TANTINE', .19, red, ((x0+x1)/2, y0-.058, 1.62), (math.pi/2, 0, 0), c, .002); text('eau fraîche · biscuits', .095, plain('peint_bleu', (.03, .12, .32), .7), ((x0+x1)/2, y0-.058, 1.45), (math.pi/2, 0, 0), c, .002)
    li = bpy.data.lights.new('ampoule', 'AREA'); li.energy = 26; li.size = .7; li.color = (1, .80, .55); lo = bpy.data.objects.new('ampoule', li); lo.location = (x0+.75, .3, 1.93); c.objects.link(lo)
    # marchandises
    cols = [(.75, .10, .06), (.9, .55, .06), (.05, .35, .16), (.06, .20, .55), (.80, .78, .7), (.55, .10, .35)]; 
    for i, cc in enumerate(cols):
        B = Batch(); m = plain(f'article{i}', cc, .35, coat=.3)
        for r in range(3):
            for _ in range(5): y = RNG.uniform(y0+.1, y1-.15); w = RNG.uniform(.04, .08); z = 1.05+r*.33; x = x0+.75+RNG.uniform(0, .1); box(B, (x, y, z), (x+.08, y+w, z+RNG.uniform(.12, .24)))
        for _ in range(3): y = RNG.uniform(y0+.25, y1-.2); B.add(*tube([(x0+.02+RNG.uniform(-.05, .2), y, 1.045), (x0+.02, y, 1.045+RNG.uniform(.14, .2)), (x0+.02, y, 1.27)], [.035, .035, .012], 12))
        flat(B.obj(f'articles{i}', m, c), .003)
    B = Batch(); [box(B, (x0+.72, y0+.05, z-.02), (x0+.98, y1-.05, z)) for z in (1.05, 1.38, 1.71)]; flat(B.obj('etageres', wd, c))

def umbrella(c, loc, cols, R=1.25, h=2.35, n=12):
    ms = [cloth_mat(f'parasol{i}_{loc[1]:.0f}', q, 700) for i, q in enumerate(cols)]
    for k, m in enumerate(ms):
        B = Batch()
        for i in range(n):
            if i % len(ms) != k: continue
            V = []; F = []; A, S = 7, 6
            for r in range(A):
                t = r/(A-1)
                for s in range(S): a = 2*np.pi*(i+s/(S-1))/n; sag = .05*t*math.sin(math.pi*s/(S-1)); rr = R*t*(1-.035*math.sin(math.pi*s/(S-1))); V.append((loc[0]+rr*math.cos(a), loc[1]+rr*math.sin(a), loc[2]+h-.42*t**1.7-sag))
            F = [(r*S+s, r*S+s+1, (r+1)*S+s+1, (r+1)*S+s) for r in range(A-1) for s in range(S-1)]; b = (A-1)*S; m0 = len(V)
            for s in range(S): V.append((V[b+s][0], V[b+s][1], V[b+s][2]-.10-.03*math.sin(math.pi*s/(S-1))))
            F += [(b+s, b+s+1, m0+s+1, m0+s) for s in range(S-1)]; B.add(V, F)
        B.obj('parasol', m, c).modifiers.new('s', 'SOLIDIFY').thickness = .003
    B = Batch(); B.add(*tube([loc, (loc[0], loc[1], loc[2]+h+.06)], .02, 10)); [B.add(*tube([(loc[0], loc[1], loc[2]+h-.02), (loc[0]+R*math.cos(a), loc[1]+R*math.sin(a), loc[2]+h-.44)], .005, 5)) for a in np.arange(n)*2*np.pi/n]; B.obj('mat_parasol', plain('metal_blanc', (.6, .6, .58), .4), c)

def sph(c, r, sx=1, sz=1, n=14, dent=0, seed=0):
    V = []; F = []
    for i in range(n+1):
        for j in range(2*n): t, f = math.pi*i/n, math.pi*j/n; V.append((c[0]+r*sx*math.sin(t)*math.cos(f), c[1]+r*sx*math.sin(t)*math.sin(f), c[2]+r*sz*math.cos(t)))
    return V, [(i*2*n+j, (i+1)*2*n+j, (i+1)*2*n+(j+1) % (2*n), i*2*n+(j+1) % (2*n)) for i in range(n) for j in range(2*n)]
def fruit_mat(n, a, b, scale=6): m, nt, N, L = mat(n); p = principled(nt); L.new(mixrgb(nt, ramp(nt, noise_tex(nt, scale, 3, vec=restvec(nt)), .4, .62), a, b), p.inputs['Base Color']); p.inputs['Roughness'].default_value = .32; p.inputs['Subsurface Weight'].default_value = .08; p.inputs['Subsurface Scale'].default_value = .01; return m
def stall(c, x, y, L=2.0, D=.85, seed=0, face=-1):
    rng = np.random.default_rng(seed); wd = bpy.data.materials.get('bois') or wood_mat('bois', (.30, .17, .085)); z = .12+.72; B = Batch()
    [box(B, (x-D/2, y-L/2+i*L/14+.004, z), (x+D/2, y-L/2+(i+1)*L/14-.004, z+.03)) for i in range(14)]
    [box(B, (x+a*D*.44-.03, y+b*L*.45-.03, .12), (x+a*D*.44+.03, y+b*L*.45+.03, z)) for a in (-1, 1) for b in (-1, 1)]; box(B, (x-D/2, y-L/2, z-.1), (x-D/2+.03, y+L/2, z)); flat(B.obj('table', wd, c), .004)
    kinds = [('mangue', (.85, .33, .03), (.35, .42, .05), .048, 1.15), ('tomate', (.62, .035, .02), (.75, .09, .03), .034, .85), ('citron', (.25, .42, .04), (.50, .55, .06), .028, 1.05), ('orange', (.85, .32, .02), (.9, .45, .04), .038, 1.), ('avocat', (.05, .12, .025), (.12, .20, .04), .045, 1.35), ('piment', (.8, .45, .03), (.7, .06, .02), .022, 1.2)]
    for i in range(6):
        n, a, b, r, sz = kinds[(i+seed) % 6]; m = bpy.data.materials.get(n) or fruit_mat(n, a, b); cx = x+(-.21 if i % 2 else .2); cy = y-L/2+.28+(i//2)*(L-.5)/2.2+(.12 if i % 2 else 0); B = Batch(); lev = 4
        for l in range(lev):
            k = lev-l
            for p in range(k):
                for q in range(k): B.add(*sph((cx+(p-(k-1)/2)*r*1.95+rng.normal()*.003, cy+(q-(k-1)/2)*r*1.95+rng.normal()*.003, z+.03+r*sz+l*r*1.5), r, 1, sz, 8))
        B.obj('fruits', m, c)
    ba = bpy.data.materials.get('banane') or fruit_mat('banane', (.72, .47, .04), (.55, .52, .06), 5); B = Batch()
    for g in range(3):
        for i in range(9):
            a = (i-4)*.16; p0 = np.array([x-.05+g*.02, y+L/2-.22+g*.03, z+.24-g*.03]); pts = [p0+np.array([-.23*math.sin(u*1.35)*math.cos(a), .20*math.sin(u*1.2)*math.sin(a)*1.3, -.20*u**1.7+.03]) for u in np.linspace(0, 1, 9)]; B.add(*tube(pts, np.array([.007, .012, .017, .019, .019, .018, .016, .011, .005]), 7))
    B.obj('plantains', ba, c)

def leaf_mat(n, a, b):
    m, nt, N, L = mat(n); p = principled(nt); col = mixrgb(nt, noise_tex(nt, .9, 3, vec=restvec(nt)), a, b); L.new(col, p.inputs['Base Color']); p.inputs['Roughness'].default_value = .45
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); L.new(mixrgb(nt, .5, col, (.35, .55, .04)), tr.inputs[0]); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .35; L.new(p.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], next(x for x in N if x.type == 'OUTPUT_MATERIAL').inputs[0]); return m
def palm(c, H=7.5, seed=0):
    rng = np.random.default_rng(seed); lean = rng.uniform(-.5, .5, 2); u = np.linspace(0, 1, 60); P = np.stack([lean[0]*u**2*1.6, lean[1]*u**2*1.6, H*u], 1); R = (.17-.07*u)*(1+.07*(np.arange(60) % 2)); R[:4] *= [1.5, 1.35, 1.2, 1.1]; B = Batch(); B.add(*tube(P, R, 12)); tr = B.obj('tronc', bpy.data.materials.get('ecorce') or wood_mat('ecorce', (.25, .19, .14)), c); B = Batch(); top = P[-1]
    for i in range(24):
        az = i*2.399; el = rng.uniform(.1, 1.15)*(1-(i/24)*.2)-i*.035; L = rng.uniform(2.5, 3.2); d = np.array([math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el)]); n = 26; pts = [top]
        for j in range(n): d = d+np.array([0, 0, -.062]); d /= np.linalg.norm(d); pts.append(pts[-1]+d*L/n)
        pts = np.array(pts); B.add(*tube(pts, np.linspace(.03, .006, n+1), 5))
        for j in range(3, n+1):
            t = j/n; T = pts[min(j, n)]-pts[j-1]; T /= np.linalg.norm(T); s = np.cross(T, [0, 0, 1.]); s /= np.linalg.norm(s)+1e-9; ll = .72*math.sin(math.pi*min(1, .12+t*.86))**.7+.08
            for sg in (1, -1):
                for off in (0, .5): q = pts[j]-T*off*L/n; e = s*sg*.8+T*.55+np.array([0, 0, -.42+rng.normal()*.10]); e /= np.linalg.norm(e); w = T*.028; B.add([q-w, q+w, q+e*ll*.55+w*.8+np.array([0, 0, .0]), q+e*ll+np.array([0, 0, -.12]), q+e*ll*.55-w*.8], [(0, 1, 2, 4), (4, 2, 3)])
    lv = B.obj('palmes', bpy.data.materials.get('palme') or leaf_mat('palme', (.045, .12, .018), (.13, .24, .035)), c); lv.parent = tr; return tr
def tree(c, loc, H=5., R=2.6, seed=1, n=9000):
    rng = np.random.default_rng(seed); B = Batch(); base = np.array(loc); tp = base+[0, 0, H*.5]; B.add(*tube([base, base+[.05, .03, H*.25], tp], [.26, .19, .15], 12)); cl = []
    for i in range(9): a = i*2.4; e = tp+np.array([math.cos(a)*R*.62, math.sin(a)*R*.62, H*rng.uniform(.15, .42)]); B.add(*tube([tp-[0, 0, .1], (tp+e)/2+[0, 0, .15], e], [.10, .06, .03], 7)); cl.append((e, rng.uniform(.8, 1.2)))
    cl.append((tp+[0, 0, H*.42], 1.3)); B.obj('tronc_m', bpy.data.materials.get('ecorce') or wood_mat('ecorce', (.25, .19, .14)), c); V = []; F = []; I = rng.integers(0, len(cl), n)
    for i in I:
        d = rng.normal(size=3); d /= np.linalg.norm(d); p = cl[i][0]+d*cl[i][1]*rng.uniform(.6, 1.05)*np.array([1, 1, .72]); a = rng.normal(size=3)+d*.6+[0, 0, -.5]; a /= np.linalg.norm(a); b = np.cross(a, rng.normal(size=3)); b /= np.linalg.norm(b); L = rng.uniform(.13, .22)*(H/5.6)**2.2; k = len(V); V += [p, p+a*L*.5+b*L*.19, p+a*L, p+a*L*.5-b*L*.19]; F.append((k, k+1, k+2, k+3))
    o = mesh_obj('feuillage', V, F, bpy.data.materials.get('mangue_f') or leaf_mat('mangue_f', (.030, .085, .014), (.10, .19, .03)), c); set_rest(o.data)

SIGNS = ['ALIMENTATION', 'COIFFURE ÉLÉGANCE', 'QUINCAILLERIE', 'PHARMACIE', 'TISSUS & WAX', 'BOULANGERIE', 'TÉLÉPHONES', 'CHEZ MAMAN', 'RESTAURANT', 'COUTURE']
PAINT = [(.72, .38, .12), (.08, .36, .42), (.70, .20, .14), (.76, .62, .36), (.16, .42, .24), (.62, .30, .36), (.30, .42, .62), (.78, .52, .10), (.70, .66, .58)]
def building(c, side, y, w, floors, i):
    """side=+1 : façade droite (x=5,2), -1 : gauche (x=-9,6)."""
    rng = np.random.default_rng(50+i); X = 5.4 if side > 0 else -9.8; D = 7; H = 3.3*floors+.4; m = wall_mat(f'mur{i}', PAINT[i % 9]); tr = plain(f'moulure{i}', [min(1, x*.5+.42) for x in PAINT[i % 9]], .8); dark = bpy.data.materials.get('interieur') or plain('interieur', (.12, .085, .055), .8); gl = bpy.data.materials.get('vitre') or plain('vitre', (.04, .06, .07), .06, coat=1); wd = bpy.data.materials.get('volet') or wood_mat('volet', (.10, .25, .24)); S = lambda x: X+side*x
    def bx(B, a, b): p, q = sorted((S(a[0]), S(b[0]))); box(B, (p, a[1], a[2]), (q, b[1], b[2]))
    B = Batch(); bx(B, (0, y+.02, .1), (D, y+w-.02, H)); o = flat(B.obj('immeuble', m, c)); T, K, G, O = Batch(), Batch(), Batch(), Batch()
    bx(T, (-.10, y, H-.25), (0.02, y+w, H+.05)); [bx(T, (-.06, y, 3.3*f+.12), (.02, y+w, 3.3*f+.30)) for f in range(1, floors)]; n = max(2, int(w/2.4)); q = w/n
    for j in range(n):   # rez-de-chaussée : boutiques ouvertes
        a, b = y+j*q+.28, y+(j+1)*q-.28; bx(K, (-.015, a, .12), (.02, b, 2.55)); bx(T, (-.05, a-.08, .12), (.0, a, 2.63)); bx(T, (-.05, b, .12), (.0, b+.08, 2.63)); bx(T, (-.05, a-.08, 2.55), (0, b+.08, 2.63))
        BB = [Batch() for _ in range(6)]      # rayonnages garnis
        for zz in (.35, .80, 1.25, 1.70):
            bx(T, (-.10, a+.12, zz-.03), (-.02, b-.12, zz)); yy = a+.16
            while yy < b-.34: ww = rng.uniform(.06, .17); bx(BB[rng.integers(6)], (-.085, yy, zz), (-.022, yy+ww, zz+rng.uniform(.16, .34))); yy += ww+rng.uniform(.005, .05)
        [flat(q_.obj('etal', bpy.data.materials.get(f'article{n_}'), c)) for n_, q_ in enumerate(BB) if q_.V]
        for f in range(1, floors):
            z = 3.3*f+1.0; cy = (a+b)/2; bx(G, (-.012, cy-.5, z), (.02, cy+.5, z+1.45)); bx(T, (-.06, cy-.58, z-.08), (0, cy+.58, z)); bx(T, (-.05, cy-.03, z), (0, cy+.03, z+1.45)); bx(O, (-.05, cy-1.0, z), (-.01, cy-.52, z+1.45)); bx(O, (-.05, cy+.52, z), (-.01, cy+1.0, z+1.45))
            if (i+j+f) % 3 == 0: bx(T, (-.95, cy-1.1, z-.95), (0, cy+1.1, z-.83)); [bx(O, (-.93, cy-1.08+k*.18, z-.83), (-.90, cy-1.05+k*.18, z+.05)) for k in range(12)]; bx(O, (-.95, cy-1.1, z+.05), (-.88, cy+1.1, z+.10))
    for bb, mm in ((T, tr), (K, dark), (G, gl), (O, wd)):
        if bb.V: flat(bb.obj('detail', mm, c), 0)
    # auvent + enseigne
    if i % 2 == 0:
        V, F = corrugated(w-.3, 1.5); P = np.stack([S(-V[:, 1]), y+.15+V[:, 0], 2.98-V[:, 1]*.20+V[:, 2]], 1); o = mesh_obj('auvent', P, F, bpy.data.materials['tole'], c); set_rest(o.data); o.modifiers.new('s', 'SOLIDIFY').thickness = .004
    else:
        for k in range(2):
            B = Batch(); st = .34
            for j in range(int((w-.4)/st)):
                if j % 2 == k: yy = y+.2+j*st; B.add([(S(0), yy, 3.02), (S(0), yy+st, 3.02), (S(-1.25), yy+st, 2.62), (S(-1.25), yy, 2.62), (S(-1.27), yy+st, 2.44), (S(-1.27), yy, 2.44)], [(0, 1, 2, 3), (3, 2, 4, 5)])
            o = flat(B.obj('store', cloth_mat(f'store{i}{k}', [PAINT[(i+4) % 9], (.78, .74, .66)][k]), c)); o.modifiers.new('s', 'SOLIDIFY').thickness = .004
    B = Batch(); bx(B, (-.09, y+w*.14, 3.02), (0, y+w*.86, 3.62)); flat(B.obj('enseigne', plain(f'ens{i}', [(.05, .14, .36), (.62, .06, .04), (.82, .60, .08), (.04, .26, .14)][i % 4], .5), c), .01); s = SIGNS[i % 10]; text(s, min(.42, w*.95/len(s)), plain(f'let{i}', (.86, .83, .75) if i % 4 != 2 else (.10, .04, .03), .5), (S(-.095), y+w/2, 3.32), (math.pi/2, 0, -math.pi/2 if side > 0 else math.pi/2), c, .01)

def car(c, name, body, roof, taxi=True):
    """Berline : carrosserie par sections, vitrages, roues. Avant vers -Y."""
    st = [(-2.12,.50,.62,.60),(-2.05,.34,.74,.72),(-1.75,.27,.80,.80),(-1.0,.24,.90,.84),(-.55,.22,.94,.86),(.3,.22,.95,.86),(1.2,.24,.95,.85),(1.75,.28,.93,.82),(2.05,.36,.86,.74),(2.12,.50,.74,.62)]; V = []; n = 14
    for y, zb, zt, w in st:
        for j in range(n): a = 2*math.pi*j/n; ca, sa = math.cos(a), math.sin(a); V.append((w*np.sign(ca)*abs(ca)**.35, y, (zb+zt)/2+(zt-zb)/2*np.sign(sa)*abs(sa)**.45))
    F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(st)-1) for j in range(n)]+[tuple(range(n))[::-1], tuple((len(st)-1)*n+j for j in range(n))]; root = mesh_obj(name, V, F, body, c); root.modifiers.new('s', 'SUBSURF').render_levels = 2; P = []
    def cab(sc, z1, m, nm, zz=.88):
        r = [(-.72, zz, .76), (-.05, z1, .60), (.75, z1+.01, .60), (1.45, zz, .74)]; V = []; 
        for y, z, w in r: V += [(-w*sc, y, z), (w*sc, y, z)]
        lo = [(-.80, .80), (1.55, .78)]; V += [(-.80, -.85, .84), (.80, -.85, .84), (.78, 1.60, .84), (-.78, 1.60, .84)]
        o = mesh_obj(nm, V, [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6), (0, 2, 4, 6), (1, 7, 5, 3), (8, 9, 1, 0), (10, 11, 6, 7), (9, 10, 7, 1), (11, 8, 0, 6)], m, c, False); o.modifiers.new('b', 'BEVEL').width = .05; return o
    P.append(cab(1, 1.36, bpy.data.materials['vitre'], 'vitres')); B = Batch(); V = [(-.64, -.10, 1.34), (.64, -.10, 1.34), (.64, .80, 1.35), (-.64, .80, 1.35)]; box(B, (-.63, -.10, 1.345), (.63, .82, 1.40)); [B.add(*tube(q, .032, 6)) for s in (1, -1) for q in ([(s*.79, -.76, .88), (s*.625, -.06, 1.37)], [(s*.77, 1.48, .88), (s*.625, .78, 1.38)], [(s*.79, .34, .88), (s*.625, .36, 1.38)])]; o = B.obj('pavillon', roof, c); o.modifiers.new('b', 'BEVEL').width = .02; P.append(o)
    ch = bpy.data.materials.get('chrome') or plain('chrome', (.65, .65, .66), .2, metal=1); B = Batch(); box(B, (-.72, -2.15, .42), (.72, -2.06, .50)); box(B, (-.40, -2.13, .58), (.40, -2.05, .68)); [box(B, (s*.87-.012, y-.07, .74), (s*.87+.012, y+.07, .765)) for s in (1, -1) for y in (.0, .95)]; P.append(B.obj('chromes', ch, c)); B = Batch(); [B.add(*sph((s*.56, -2.02, .64), .10, 1.2, .8, 8)) for s in (1, -1)]; P.append(B.obj('phares', plain('phare', (.85, .85, .8), .1, coat=1), c)); B = Batch(); [box(B, (s*.62-.10, 2.02, .62), (s*.62+.10, 2.12, .74)) for s in (1, -1)]; P.append(B.obj('feux', plain('feu', (.5, .01, .01), .2, coat=1), c))
    if taxi: B = Batch(); box(B, (-.22, .28, 1.40), (.22, .42, 1.54)); P.append(flat(B.obj('lumineux', plain('lum', (.85, .62, .08), .4), c), .02)); P.append(text('TAXI', .12, plain('noir', (.02, .02, .02)), (0, .275, 1.47), (math.pi/2, 0, 0), c, .002)); B = Batch(); [box(B, (s*.862-.006, -1.4, .56), (s*.862+.006, 1.5, .66)) for s in (1, -1)]; P.append(B.obj('bande', roof, c))
    for q in P: q.parent = root
    root['roues'] = 1; ty = bpy.data.materials.get('pneu') or plain('pneu', (.02, .02, .02), .8)
    for s in (1, -1):
        for y in (-1.32, 1.32):
            B = Batch(); a = np.linspace(0, 2*np.pi, 29); B.add(*tube([(0, .235*math.cos(x), .235*math.sin(x)) for x in a], .085, 10)); w = B.obj('roue', ty, c); w.location = (s*.76, y, .32); w.parent = root; B = Batch(); B.add(*tube([(-.05, 0, 0), (.05, 0, 0)], .17, 20)); [box(B, (-.06, -.02+0, -.15), (.06, .02, .15)) for _ in (0,)]; j = flat(B.obj('jante', ch, c), .008); j.parent = w
    return root

def sky():
    """Ciel tropical : dégradé + cumulus procéduraux ; éclaire aussi la scène."""
    w = bpy.data.worlds.new('ciel'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; L = nt.links; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sp.inputs[0])
    col = ramp(nt, sp.outputs[2], .0, .55, (.50, .68, .80), (.045, .20, .56)); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 2.7); mp.inputs['Location'].default_value = (.35, .2, 0); L.new(tc.outputs['Generated'], mp.inputs[0])
    cl = ramp(nt, noise_tex(nt, 2.6, 9, .56, vec=mp.outputs[0]), .52, .66); sh = mixrgb(nt, noise_tex(nt, 5, 6, .6, vec=mp.outputs[0]), (.70, .76, .84), (1, .97, .92)); L.new(mixrgb(nt, cl, col, sh), bg.inputs[0]); bg.inputs[1].default_value = 1.0
    l = bpy.data.lights.new('soleil', 'SUN'); l.energy = 5.6; l.angle = .012; l.color = (1, .86, .66); o = link(bpy.data.objects.new('soleil', l)); d = Vector((-.20, .62, -.76)); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return o

def build():
    c = coll('decor'); ground(c); kiosk(c)
    y = -24; i = 0
    while y < 70: w = float(RNG.uniform(6, 9)); building(c, 1, y, w, int(RNG.choice([1, 2, 2, 3])), i); y += w+.01; i += 1
    y = -20
    while y < 75: w = float(RNG.uniform(6.5, 10)); building(c, -1, y, w, int(RNG.choice([2, 2, 3, 3])), i); y += w+.01; i += 1
    # fond de rue
    for k in range(5):
        B = Batch(); [box(B, (x+k*3.1, 92+RNG.uniform(0, 14), 0), (x+k*3.1+5, 118, RNG.uniform(5, 13))) for x in range(-42, 40, 16)]; flat(B.obj('lointain', plain(f'lointain{k}', [(.42, .48, .54), (.55, .42, .34), (.38, .50, .50), (.58, .54, .44), (.44, .40, .46)][k], .9), c))
    for k in range(7): tree(c, (-15+k*4.6, 84+(k % 3)*3, 0), 9, 4.6, 20+k, 2500)
    stall(c, 2.35, -7.0, 2.0, .9, 0); umbrella(c, (2.75, -6.9, .12), [(.80, .10, .05), (.85, .62, .10)], 1.35, 2.45); stall(c, 2.1, 5.0, 2.2, .9, 2); umbrella(c, (2.35, 5.0, .12), [(.04, .22, .55), (.82, .58, .06), (.05, .40, .18)], 1.4, 2.4); stall(c, 2.1, 10.5, 2, .9, 4); umbrella(c, (2.35, 10.5, .12), [(.75, .25, .05), (.80, .76, .66)], 1.4, 2.4); stall(c, -8.1, 3.5, 2.2, .9, 1); umbrella(c, (-8.2, 3.5, .12), [(.70, .10, .25), (.82, .70, .3)], 1.35, 2.4); stall(c, -8.1, 10, 2.2, .9, 3); umbrella(c, (-8.2, 10, .12), [(.05, .36, .30), (.85, .6, .1)], 1.35, 2.4)
    P = [palm(c, h, s) for h, s in ((7.5, 1), (6.4, 2), (8.6, 3))]
    for k, (x, y) in enumerate([(-8, -3), (-7.9, 7), (4.6, 7.6), (-8, 15), (4.2, 16), (-8, 24), (4.3, 26), (-8, 36), (4.3, 38), (-8, 50), (4.3, 54)]):
        s = P[k % 3]; q = s if k < 3 else inst(s, (0, 0, 0)); 
        if k >= 3: [inst(ch, (0, 0, 0)).__setattr__('parent', q) for ch in s.children]
        q.location = (x, y, .1); q.rotation_euler[2] = k*1.7
    tree(c, (3.9, 3.0, .1), 5.6, 2.6, 1, 10000); tree(c, (-8.7, -8.5, .1), 5.6, 2.6, 2, 7000)
    B = Batch(); W = Batch()   # poteaux et câbles
    ys = list(range(-28, 80, 17))
    for y in ys: B.add(*tube([(-7.75, y, .1), (-7.75, y, 7.4)], [.11, .08], 10)); box(B, (-8.55, y-.04, 6.8), (-6.95, y+.04, 6.9))
    for a, b in zip(ys, ys[1:]):
        for x, s in ((-8.45, .5), (-8.0, .62), (-7.5, .45), (-7.05, .55)): t = np.linspace(0, 1, 18); W.add(*tube(np.stack([np.full(18, x), a+(b-a)*t, 6.95-s*4*t*(1-t)], 1), .017, 5))
        t = np.linspace(0, 1, 14); W.add(*tube(np.stack([-7.75+13.1*t, a+3*t, 6.8-2.2*t*(1-t)], 1), .017, 5))
    B.obj('poteaux', bpy.data.materials['bois'], c); W.obj('cables', plain('cable', (.015, .015, .015), .6), c)
    red, white = plain('taxi_rouge', (.55, .025, .02), .28, coat=1), plain('taxi_blanc', (.78, .77, .74), .3, coat=1); car(coll('taxi1'), 'taxi1', white, red); car(coll('taxi2'), 'taxi2', red, white); q = car(coll('voiture'), 'voiture', plain('bleu_auto', (.05, .14, .24), .3, coat=1), plain('bleu_auto2', (.05, .14, .24), .3, coat=1), False); q.location = (-6.2, 9, 0)
    ball(); sky(); fill()

def ball(R=.115):
    m, nt, N, L = mat('ballon'); p = principled(nt); p.inputs['Roughness'].default_value = .3; p.inputs['Coat Weight'].default_value = .6; r = restvec(nt); sp = nt.nodes.new('ShaderNodeAttribute'); sp.attribute_name = 'band'; L.new(mixrgb(nt, sp.outputs['Fac'], (.72, .018, .015), (.85, .80, .72)), p.inputs['Base Color']); bump(nt, noise_tex(nt, 700, 2, vec=r), .15, .0006, p); V, F = sph((0, 0, 0), R, n=40); V = np.array(V); o = mesh_obj('ballon', V, F, m, coll('ballon_c')); set_rest(o.data); q = V/R; b = (np.abs(q[:, 2]) < .035)*1.+(np.abs(q[:, 2]-.55) < .02) + (np.abs(q[:, 2]+.55) < .02); set_attr(o.data, 'band', b.clip(0, 1)); return o

def fill():
    """Réflecteur de plateau : débouche les visages, suit la caméra."""
    l = bpy.data.lights.new('reflecteur', 'AREA'); l.energy = 0; l.size = 1.6; l.color = (1, .88, .72); o = link(bpy.data.objects.new('reflecteur', l)); o.visible_glossy = False
def look():
    v = bpy.context.scene.view_settings; v.view_transform = 'AgX'; v.look = 'AgX - Medium High Contrast'; v.exposure = .25
if __name__ == '__main__':
    init(); build(); look(); bpy.ops.wm.save_as_mainfile(filepath=SCR+'/decor.blend'); print('verts', sum(len(m.vertices) for m in bpy.data.meshes))
