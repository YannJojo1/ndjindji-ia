"""Fiches techniques des personnages : Junior, la petite fille, et les passants."""
from character import *

def scalp_fn(c, front=.070, temple=.05, ear=.012, nape=-.055, soft=.011):
    e, r = c.eye['l']; k = c.hk
    def f(v):
        y = (v[:, 1]-e[1])/k; z = (v[:, 2]-e[2])/k; x = np.abs(v[:, 0])/k
        zl = np.interp(y, [-.03, .005, .03, .055, .075, .11, .135, .19], [front, front, temple+.012, temple, ear+.02, ear, -.03, nape])
        zl = zl - .012*smoothstep(.0, .035, .04-x)*(y < .03)*.4
        return smoothstep(-soft, soft, z-zl+.004*nz(v, 60))
    return f

def scatter(c, fn, dist, seed=0):
    """Points répartis (distance minimale) sur la surface où fn > .5"""
    v = c.v; F = np.array([(f[0], f[1], f[2]) for f in c.bodyF]+[(f[0], f[2], f[3]) for f in c.bodyF if len(f) == 4])
    cen = v[F].mean(1); F = F[(cen[:, 2] > c.eye['l'][0][2]-.12*c.hk)]; cen = v[F].mean(1); F = F[fn(cen) > .5]
    a = v[F]; nr = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); ar = np.linalg.norm(nr, axis=1); rng = np.random.default_rng(seed)
    I = rng.choice(len(F), 9000, p=ar/ar.sum()); u = rng.random((9000, 2)); fl = u.sum(1) > 1; u[fl] = 1-u[fl]
    P = a[I, 0]+u[:, :1]*(a[I, 1]-a[I, 0])+u[:, 1:]*(a[I, 2]-a[I, 0]); N = nr[I]/ar[I][:, None]; out = []
    kd = []
    for p, n in zip(P, N):
        if not kd or np.min(np.linalg.norm(np.array(kd)-p, axis=1)) > dist: kd.append(p); out.append((p, n))
    return out

def dreads(c, dist=.0125, top=.062, side=.02, rad=.0056, seed=3, grav=1.0):
    k = c.hk; e = c.eye['l'][0]; B = Batch(); rng = np.random.default_rng(seed)
    for p, n in scatter(c, c.scalp, dist*k, seed):
        h = (p[2]-e[2])/k; t = smoothstep(.045, .085, h+.15*max(0, 0)); L = (side*(1-t)+top*t)*k*rng.uniform(.8, 1.25)
        d = n*1.0+np.array([rng.normal()*.28, rng.normal()*.28-.12*t, .35*t]); d /= np.linalg.norm(d); P = [p-n*.002]; seg = 10; ph = rng.random()*6.28
        for i in range(seg):
            u = i/seg; d = d+np.array([.12*math.sin(ph+u*7), .12*math.cos(ph*1.7+u*6), -.30*grav*t*u*1.5-.08]); d /= np.linalg.norm(d); P.append(P[-1]+d*L/seg)
        u = np.linspace(0, 1, seg+1); R = rad*k*(1-.35*u)*(1+.13*np.sin(u*L/k*620+ph))*rng.uniform(.85, 1.1)*(.72+.28*t); R[-1] *= .45
        # densifie pour voir la torsade
        uu = np.linspace(0, 1, 22); Pi = np.stack([np.interp(uu, u, np.array(P)[:, a]) for a in range(3)], 1); Ri = np.interp(uu, u, rad*k*(1-.3*u)*(.72+.28*t))*(1+.15*np.sin(uu*L/k*560+ph)); Ri[-1] *= .4; Ri[0] *= 1.15
        B.add(*tube(Pi, Ri, 7), np.repeat(uu**1.6*L/k/.06, 7))
    o = B.obj(c.name+'_dreads', c.hair, c.coll); c.bone_bind(o, 'head'); sway(o, k); return o

def sway(o, k, amp=.02):
    """Clés de forme d'inertie : pilotées par un ressort amorti pendant l'animation."""
    f = np.empty(len(o.data.vertices), 'f'); o.data.attributes['flex'].data.foreach_get('value', f); v = coords(o.data); o.shape_key_add(name='Basis')
    for n, d in (('sway_x', (1, 0, 0)), ('sway_y', (0, 1, 0)), ('sway_z', (0, 0, 1))):
        s = o.shape_key_add(name=n); s.slider_min = -3; s.slider_max = 3; s.data.foreach_set('co', (v+f[:, None]*amp*k*np.array(d)).astype('f').ravel())

def folds(v, no, amp, scale=(9, 9, 3), seed=1, pw=1.):
    q = v*np.array(scale); a = 1-np.abs(nz(q, 1, seed))*2.2; b = 1-np.abs(nz(q*2.1, 1, seed+5))*2.2
    return no*(amp*(np.clip(a, 0, 1)**2*.7+np.clip(b, 0, 1)**2*.3))[:, None]*pw

def limb(c, side, part):
    return {'ua': (c.B[f'upperarm01.{side}'][0], c.B[f'lowerarm01.{side}'][0]), 'la': (c.B[f'lowerarm01.{side}'][0], c.B[f'wrist.{side}'][0]),
            'ul': (c.B[f'upperleg01.{side}'][0], c.B[f'lowerleg01.{side}'][0]), 'll': (c.B[f'lowerleg01.{side}'][0], c.B[f'foot.{side}'][0])}[part]

def tshirt(c, m, sleeve=.62, hem=.0, loose=.012, fold=.006, flare=0, soft=0):
    k = c.k; hip = c.B['upperleg01.L'][0][2]; nb = c.B['neck01'][0]; cuts = [((0, 0, hip+hem*k), (0, 0, -1), lambda p: abs(p[0]) < .27*k)]
    cuts.append(((0, nb[1], nb[2]-.004*k), (0, -.38, 1), lambda p: abs(p[0]) < .12*k and p[2] > nb[2]-.16*k))
    for s in 'LR':
        a, b = limb(c, s, 'ua'); d = b-a; sg = 1 if s == 'L' else -1; cuts.append((a+d*sleeve, d, lambda p, a=a, d=d, sg=sg: p[0]*sg > .15*k and p[2] > a[2]-.30*k and (p-a)@d/d.dot(d) > .25 and np.linalg.norm(p-a-d*((p-a)@d/d.dot(d))) < .13*k))
    chest = c.B['upperarm01.L'][0][2]-.12*k; yc = c.B['spine02'][0][1]
    def shape(v, no):
        v0 = v.copy(); v = v+no*.007*k
        arm = np.zeros(len(v))
        for s, sg in (('L', 1), ('R', -1)):
            a, b = limb(c, s, 'ua'); d = b-a; t = (v0-a)@d/d.dot(d); w = smoothstep(.08, .4, t)*(v0[:, 0]*sg > 0)*(v0[:, 2] > a[2]-.33*k)*smoothstep(.13*k, .09*k, np.linalg.norm(v0-a-np.clip(t, 0, 1.5)[:, None]*d, axis=1)); arm = np.maximum(arm, w)
            ax = a+np.clip(t, 0, 1.2)[:, None]*d; rr = v-ax; rn = rr/np.linalg.norm(rr, axis=1)[:, None]; v = v+w[:, None]*rn*(loose*1.5*smoothstep(0, .6, t)+.004)[:, None]*k + w[:, None]*np.array([0, 0, -.006*k])
        # tombé : sous la poitrine le tissu pend à la verticale au lieu de coller à la taille
        th = np.arctan2(v[:, 1]-yc, v[:, 0]); r = np.hypot(v[:, 0], v[:, 1]-yc); ref = (np.abs(v0[:, 2]-chest) < .035*k) & (arm < .1); bins = np.linspace(-np.pi, np.pi, 49); bi = np.digitize(th, bins)-1
        prof = np.array([r[ref & (bi == i)].max() if (ref & (bi == i)).any() else np.nan for i in range(48)]); ok = ~np.isnan(prof); prof = np.interp(np.arange(48), np.arange(48)[ok], prof[ok]); prof = np.convolve(np.r_[prof[-3:], prof, prof[:3]], np.ones(7)/7, 'valid')
        rt = np.interp(th, (bins[1:]+bins[:-1])/2, prof, period=2*np.pi); w = smoothstep(chest+.03*k, chest-.10*k, v0[:, 2])*(1-arm); dn = np.clip((chest-v0[:, 2])/k, 0, 1)
        tgt = np.maximum(r+loose*k*.7, rt*(1.0-.10*dn+flare*dn)); rn = r+(tgt-r)*w; v[:, 0] *= rn/r; v[:, 1] = yc+(v[:, 1]-yc)*rn/r
        # plis : tension depuis l'aisselle + affaissement à l'ourlet
        lo = smoothstep(chest+.05*k, hip, v0[:, 2]); v = v+folds(v0/k, no, fold*k, (7, 7, 13), 2, 1)*(.25+.9*lo+.7*arm)[:, None]*(1-smoothstep(hip+.03*k, hip+hem*k-.01*k, v0[:, 2])*.6)[:, None]
        return v
    def lisser(bm):   # corsage d'enfant : buste plan, coupe droite
        vs = [w for w in bm.verts if not w.is_boundary and abs(w.co.x) < .115*k and w.co.y < yc and w.co.z < nb[2]-.05*k]
        for _ in range(soft): bmesh.ops.smooth_vert(bm, verts=vs, factor=.5, use_axis_x=False, use_axis_y=True, use_axis_z=False)
    o = c.tights('haut', m, cuts, shape, 1, pre=lisser if soft else None); c.shirt_hem = hip+hem*k; return o

def collar(c, m, r=.0055):
    """Bord-côte de l'encolure : suit la boucle supérieure du haut."""
    o = next(p for p in c.parts if p.name.endswith('haut')); bm = bmesh.new(); bm.from_mesh(o.data); be = [e for e in bm.edges if e.is_boundary]; loops = []; used = set()
    for e in be:
        if e in used: continue
        L = [e.verts[0], e.verts[1]]; used.add(e)
        while True:
            nx = next((q for q in L[-1].link_edges if q.is_boundary and q not in used), None)
            if nx is None: break
            used.add(nx); L.append(nx.other_vert(L[-1]))
        loops.append(np.array([w.co for w in L]))
    bm.free(); nk = max(loops, key=lambda l: l[:, 2].mean()); 
    if np.linalg.norm(nk[0]-nk[-1]) < 1e-6: nk = nk[:-1]
    n = len(nk); N = 96; cl = np.r_[nk, nk[:1]]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cl, axis=0), axis=1))]; p = np.stack([np.interp(np.linspace(0, s[-1], N, endpoint=False), s, cl[:, a]) for a in range(3)], 1)
    for _ in range(12): p = (np.roll(p, 1, 0)+2*p+np.roll(p, -1, 0))/4
    ctr = p.mean(0); V = []; S = 8
    for i in range(N):
        t = p[(i+1) % N]-p[i-1]; t /= np.linalg.norm(t); o1 = p[i]-ctr; o1 -= t*o1.dot(t); o1 /= np.linalg.norm(o1); up = np.cross(t, o1); up *= np.sign(up[2])
        for j in range(S): a = 2*np.pi*j/S; V.append(p[i]+c.k*(o1*.0032*math.cos(a)+(up*.55-o1*.5)*(r*1.9*math.sin(a)+r)))
    F = [(i*S+j, i*S+(j+1) % S, ((i+1) % N)*S+(j+1) % S, ((i+1) % N)*S+j) for i in range(N) for j in range(S)]
    q = mesh_obj(c.name+'_col', V, F, m, c.coll); set_rest(q.data); c.bind(q, gidx('helper-tights'), expr=False); return q

def trousers(c, m, length=.93, loose=.02, pockets=True, fold=.013, waist=.06):
    k = c.k; hip = c.B['upperleg01.L'][0][2]; cuts = [((0, 0, hip+waist*k), (0, 0, 1), None)]
    for s in 'LR': a, b = limb(c, s, 'll'); cuts.append((a+(b-a)*length, b-a, lambda p, sg=(1 if s == 'L' else -1): p[0]*sg > 0 and p[2] < a[2]))
    def shape(v, no):
        v0 = v.copy(); v = v+no*.005*k
        for s, sg in (('L', 1), ('R', -1)):
            on = v0[:, 0]*sg > -1e-4
            for pt, f0, f1 in (('ul', .5, .9), ('ll', .9, 1.35)):
                a, b = limb(c, s, pt); d = b-a; t = (v0-a)@d/d.dot(d); w = on*(smoothstep(.05, .5, t) if pt == 'ul' else 1.)*((t <= 1) if pt == 'ul' else (t > 0)); w = w*((v0[:, 2] > c.B[f'lowerleg01.{s}'][0][2]) if pt == 'ul' else (v0[:, 2] <= c.B[f'lowerleg01.{s}'][0][2]))
                ax = a+np.clip(t, 0, 1.1)[:, None]*d; rr = v-ax; ln = np.linalg.norm(rr, axis=1)[:, None]; ad = loose*k*(f0+(f1-f0)*np.clip(t, 0, 1)); base = np.interp(np.clip(t, 0, 1), [0, 1], [ln[:, 0].mean()]*2)
                # jambe droite : rayon tiré vers un cylindre régulier
                tr = .078*k if pt == 'll' else 0; v = v+w[:, None]*rr/ln*(np.maximum(ad, (tr-ln[:, 0])*.9*(1-.15*np.clip(t, 0, 1))))[:, None]
        kn = np.exp(-((v0[:, 2]-c.B['lowerleg01.L'][0][2])/(.09*k))**2); an = smoothstep(.30*k, .10*k, v0[:, 2]); hp = np.exp(-((v0[:, 2]-hip+.05*k)/(.07*k))**2)
        v = v+folds(v0/k, no, fold*k, (6, 6, 17), 8)*(.35+.8*kn+1.3*an+.5*hp)[:, None]; return v
    def pk(bm):
        if not pockets: return
        for s, sg in (('L', 1), ('R', -1)):
            a, b = limb(c, s, 'ul'); d = b-a; 
            for t0, t1, h in ((.50, .84, .011), (.47, .60, .007)):
                fs = [f for f in bm.faces if f.normal.x*sg > .72 and f.calc_center_median().x*sg > abs(a[0]) and t0 < (np.array(f.calc_center_median())-a)@d/d.dot(d) < t1]
                if not fs: continue
                nv = bmesh.ops.extrude_face_region(bm, geom=fs); bmesh.ops.delete(bm, geom=fs, context='FACES_ONLY'); vs = [x for x in nv['geom'] if isinstance(x, bmesh.types.BMVert)]
                for w in vs: w.co += Vector((sg*h*k, 0, 0))
                bm.normal_update()
    o = c.tights('bas', m, cuts, shape, 1, pre=pk); return o

def foot_frame(c, s):
    v = c.v; w = weight_of(descendants(f'foot.{s}'), c.n); b = gidx('body'); ids = b[w[b] > .6]; ids = ids[v[ids, 2] < .10*c.k]
    P = v[ids]; heel = P[P[:, 1].argmax()]; toe = P[P[:, 1].argmin()]; ax = toe-heel; ax[2] = 0; L = np.linalg.norm(ax); ax /= L; lat = np.array([-ax[1], ax[0], 0]); return P, heel*np.array([1, 1, 0]), ax, lat, L

def outline(P, o, ax, lat, L, ex, n=28):
    """Contour lissé de semelle autour du pied."""
    u = (P-o)@ax; w = (P-o)@lat; us = np.linspace(0, 1, n); hi = []; lo = []
    for t in us:
        q = np.abs(u-t*L) < .09*L; hi.append(w[q].max() if q.any() else 0); lo.append(w[q].min() if q.any() else 0)
    sm = lambda a: np.convolve(np.r_[[a[0]]*2, a, [a[-1]]*2], [.1, .2, .4, .2, .1], 'valid'); hi, lo = sm(np.array(hi)), sm(np.array(lo)); mid = (hi+lo)/2; hw = (hi-lo)/2+ex
    x = us*2-1; cap = np.clip(1-np.abs(x)**5.5, 0, 1)**.5; U = (us*(L+2*ex)-ex)
    return np.r_[np.stack([U, mid+hw*cap], 1), np.stack([U, mid-hw*cap], 1)[::-1][1:-1]]

def loft(o, ax, lat, rings):
    V = []; n = len(rings[0][0])
    for pts, z in rings: V += [o+ax*p[0]+lat*p[1]+np.array([0, 0, zz]) for p, zz in zip(pts, np.broadcast_to(z, n))]
    F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(rings)-1) for j in range(n)]; F += [tuple(range(n))[::-1], tuple((len(rings)-1)*n+j for j in range(n))]; return np.array(V), F

def sneakers(c, m, ms, md, sole=.030):
    k = c.k; c.sole = sole*k
    for s in 'LR':
        P, o, ax, lat, L = foot_frame(c, s); C = outline(P, o, ax, lat, L, .010*k); mid = C.mean(0); sc = lambda f: mid+(C-mid)*f; tr = C[:, 0]/L; toe = .012*k*np.clip(tr-.75, 0, 1)**1.5*8
        V, F = loft(o, ax, lat, [(sc(.95), -sole*k+toe), (sc(1.02), -sole*k*.8+toe), (sc(1.05), -sole*k*.2+toe*.6), (sc(1.04), .006*k+toe*.4), (sc(1.0), .010*k+toe*.4)]); so = mesh_obj(f'{c.name}_semelle_{s}', V, F, ms, c.coll); so.modifiers.new('ss', 'SUBSURF').render_levels = 1; set_rest(so.data); c.bind(so, expr=False)
        # tige : sections montantes, languette vers la cheville
        an = c.B[f'foot.{s}'][0]; ua = (an-o)@ax/L; rings = []
        top = lambda t: np.interp(t, [-.05, 0, .15, .30, .42, .6, .8, 1.05], [.086, .088, .080, .092, .086, .066, .047, .034])*k
        for h, f in ((0, 1.0), (.25, 1.02), (.5, .97), (.72, .84), (.88, .64), (1., .44)):
            q = sc(1).copy(); q[:, 1] = mid[1]+(q[:, 1]-np.interp(q[:, 0], C[:, 0][:28], (C[:28, 1]+np.r_[C[0, 1], C[28:, 1][::-1], C[27, 1]][:28])/2))*f + (np.interp(q[:, 0], C[:28, 0], (C[:28, 1]+np.r_[C[0, 1], C[28:, 1][::-1], C[27, 1]][:28])/2)-mid[1])
            q[:, 0] = np.where(q[:, 0] > .5*L, q[:, 0]-.05*L*h**2*smoothstep(.6, 1, q[:, 0]/L), q[:, 0]+.03*L*h*(1-q[:, 0]/L/.5).clip(0)); rings.append((q, .004*k+h*(top(q[:, 0]/L)-.004*k)))
        V, F = loft(o, ax, lat, rings); up = mesh_obj(f'{c.name}_basket_{s}', V, F, m, c.coll); up.modifiers.new('ss', 'SUBSURF').render_levels = 2; set_rest(up.data); c.bind(up, expr=False)
        # col de cheville + lacets
        B = Batch(); an2 = an.copy(); th = np.linspace(0, 2*np.pi, 25); q = o+ax*(L*.235)+lat*mid[1]
        B.add(*tube([q+ax*math.cos(a)*.050*k+lat*math.sin(a)*.036*k+np.array([0, 0, (.093+.006*math.cos(a))*k]) for a in th], .0095*k, 8)); co = B.obj(f'{c.name}_coltige_{s}', m, c.coll); c.bind(co, expr=False)
        B = Batch()
        for i in range(5):
            t = .44+i*.062; z = top(t)+.003*k; pts = [o+ax*(L*(t+.010*math.sin(a*1.5)))+lat*(mid[1]+.024*k*math.sin(a))+np.array([0, 0, z-.012*k*(1-math.cos(a))]) for a in np.linspace(-1.35, 1.35, 9)]; B.add(*tube(pts, .0030*k, 6))
        la = B.obj(f'{c.name}_lacets_{s}', md, c.coll); c.bind(la, expr=False)

def sandals(c, ms, mt, sole=.014):
    k = c.k; c.sole = sole*k
    for s in 'LR':
        P, o, ax, lat, L = foot_frame(c, s); C = outline(P, o, ax, lat, L, .007*k); mid = C.mean(0); sc = lambda f: mid+(C-mid)*f
        V, F = loft(o, ax, lat, [(sc(.97), -sole*k), (sc(1.02), -sole*k*.6), (sc(1.02), .0), (sc(.98), .003*k)]); so = mesh_obj(f'{c.name}_semelle_{s}', V, F, ms, c.coll); set_rest(so.data); c.bind(so, expr=False)
        B = Batch()
        for t, w in ((.66, .011), (.56, .009), (.30, .008)):   # brides qui épousent le dessus du pied
            pts = []
            q = P[np.abs((P-o)@ax-t*L) < .06*L]; z0 = q[:, 2].max(); ws = (q-o)@lat; m0, hw = (ws.max()+ws.min())/2, (ws.max()-ws.min())/2+.003*k
            for a in np.linspace(0, math.pi, 15): pts.append(o+ax*t*L+lat*(m0+hw*math.cos(a))+np.array([0, 0, (z0+.004*k)*math.sin(a)**.8]))
            for off in np.linspace(-1, 1, 4): B.add(*tube([p+ax*off*w*k for p in pts], .0042*k, 6))
        st = B.obj(f'{c.name}_brides_{s}', mt, c.coll); c.bind(st, expr=False)

def watch(c, side='L'):
    k = c.k; a, b = limb(c, side, 'la'); d = (b-a)/np.linalg.norm(b-a); p = a+(b-a)*.93; mk = plain('montre', (.012, .012, .013), .38); mg = plain('cadran', (.02, .025, .03), .08, coat=1); mm = plain('acier', (.6, .6, .62), .25, metal=1)
    q = c.v[gidx('body')]; t = (q-p)@d; ring = q[(np.abs(t) < .012*k) & (np.linalg.norm(q-p, axis=1) < .06*k)]; e1 = np.array([0, 0, 1.])-d*d[2]; e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); ctr = ring.mean(0); r1 = np.abs((ring-ctr)@e1).max()+.003*k; r2 = np.abs((ring-ctr)@e2).max()+.003*k; B = Batch()
    for off in np.linspace(-.008, .008, 4): B.add(*tube([ctr+d*off*k+e1*r1*math.cos(x)+e2*r2*math.sin(x) for x in np.linspace(0, 2*np.pi, 33)], .0036*k, 6))
    o = B.obj(c.name+'_bracelet', mk, c.coll); c.bind(o, expr=False)
    for R, h, m in ((.0185, .010, mk), (.0165, .0112, mm), (.0148, .012, mg)):
        B = Batch(); q = ctr+e1*(r1-.002*k); B.add(*tube([q, q+e1*h*k], [R*k]*2, 32)); o = B.obj(c.name+'_montre', m, c.coll); o.data.polygons.foreach_set('use_smooth', [False]*len(o.data.polygons)); c.bind(o, expr=False)

def covered(c, shirt=True, sleeve=.62, legs=.93, foot=True, dress=False, neck=.05):
    """Test « sous le vêtement » : cette peau est supprimée du maillage."""
    k = c.k; nb = c.B['neck01'][0][2]; sh = c.B['upperarm01.L'][0][2]; L = {s: (limb(c, s, 'ua'), limb(c, s, 'll')) for s in 'LR'}; hip = c.B['upperleg01.L'][0][2]
    def f(p):
        s = 'L' if p[0] > 0 else 'R'; (a, b), (la, lb) = L[s]; d = b-a; t = (p-a)@d/d.dot(d); dist = np.linalg.norm(p-a-min(max(t, 0), 1.5)*d)
        if p[2] > hip+.05*k and t > .15 and dist < .16*k and abs(p[0]) > abs(a[0])*.92: return t < sleeve-.14
        fa, fb = c.B[f'wrist.{s}'][0], c.B[f'lowerarm01.{s}'][0]
        if abs(p[0]) > abs(a[0])+.10*k and p[2] > .5*k: return False
        if p[2] > nb-neck*k: return False
        if p[2] < .5*c.B['lowerleg01.L'][0][2]+.0*k and not dress: return foot or p[2] > lb[2]*1.2
        if dress: return p[2] > dress*k
        return True
    return f

def expr_zero(c):
    for o in c.keyed:
        for kb in o.data.shape_keys.key_blocks[1:]: kb.value = 0


def skirt(c, m, z0=.99, z1=.47, flare=.115, ruffle=.05, rings=15, segs=72):
    """Jupe : grille régulière, simulée plan par plan (voir simulate_skirt)."""
    k = c.k; q = c.v[gidx('helper-tights')]; z0 = c.shirt_hem+.030*k; z1 *= k; V = []; b = q[(np.abs(q[:, 2]-z0) < .025*k) & (np.abs(q[:, 0]) < .2*k)]; yc = (b[:, 1].max()+b[:, 1].min())/2; rx = b[:, 0].max()+.010*k; ry = (b[:, 1].max()-b[:, 1].min())/2+.010*k
    hp = q[(np.abs(q[:, 2]-c.B['upperleg01.L'][0][2]) < .06*k) & (np.abs(q[:, 0]) < .25*k)]; hx = hp[:, 0].max()+.02*k; hy = np.abs(hp[:, 1]-yc).max()+.02*k
    for i in range(rings):
        t = i/(rings-1); z = z0+(z1-z0)*t; zt = smoothstep(0, .45, t)
        for j in range(segs):
            a = 2*np.pi*j/segs; g = 1+ruffle*t*math.sin(13*a)*min(1, t*1.6)+.02*t*math.sin(5*a+1); V.append(((rx+(hx-rx)*zt+flare*k*t**1.1)*g*math.cos(a), yc+(ry+(hy-ry)*zt+flare*k*t**1.1)*g*math.sin(a), z))
    F = [(i*segs+j, i*segs+(j+1) % segs, (i+1)*segs+(j+1) % segs, (i+1)*segs+j) for i in range(rings-1) for j in range(segs)]; F = [f[::-1] for f in F]
    o = mesh_obj(c.name+'_jupe', V, F, m, c.coll); set_rest(o.data); c.bone_bind(o, 'root'); sd = o.modifiers.new('ep', 'SOLIDIFY'); sd.thickness = .003; o.modifiers.new('ss', 'SUBSURF').render_levels = 1
    c.skirt = o; c.skirt_dim = (rings, segs)
    B = Batch(); B.add(*tube([((rx+.013*k)*math.cos(a), yc+(ry+.013*k)*math.sin(a), c.shirt_hem+.004*k) for a in np.linspace(0, 2*np.pi, 49)], .009*k, 8)); w = B.obj(c.name+'_ceinture', c.trim, c.coll); c.bind(w, gidx('helper-tights'), expr=False); return o

def cap(c, m, h=.006, part=False, bumpy=.0025, name='calotte'):
    """Chevelure rase : surface du crâne soulevée, avec raie éventuelle."""
    v = c.v; s = c.scalp(v[gidx('body')]); ids = gidx('body')[s > .004]; o = c.subset(name, ids, m); 
    if o.data.shape_keys: o.shape_key_clear()
    for md in list(o.modifiers): o.modifiers.remove(md)
    bm = bmesh.new(); bm.from_mesh(o.data)
    for _ in range(3): bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True, smooth=1)
    bm.normal_update(); p = np.array([w.co for w in bm.verts]); n = np.array([w.normal for w in bm.verts]); sc = c.scalp(p); lift = h*c.hk*smoothstep(.12, .9, sc)+bumpy*c.hk*np.abs(nz(p/c.hk, 170))*sc
    if part: lift = lift-(.0065*c.hk)*np.exp(-(p[:, 0]/(.0022*c.hk))**2)
    for w, x in zip(bm.verts, p+n*(lift-.0035*c.hk*(1-smoothstep(.1, .5, sc)))[:, None]): w.co = x
    bm.to_mesh(o.data); bm.free(); set_rest(o.data); c.parts.remove(o); c.bone_bind(o, 'head'); return o

def puffs(c, m, tie, R=.056, n=620, pos=(.083, .085, .075)):
    e = c.eye['l'][0]; k = c.hk; rng = np.random.default_rng(5); B = Batch(); T = Batch()
    for sg in (1, -1):
        root = np.array([sg*pos[0]*k, e[1]+pos[1]*k, e[2]+pos[2]*k]); ax = np.array([sg*.80, .22, .50]); ax /= np.linalg.norm(ax); ctr = root+ax*R*k*1.0
        g = np.linspace(0, 2*np.pi, 25); u = np.cross(ax, [0, 0, 1.]); u /= np.linalg.norm(u); w = np.cross(ax, u)
        T.add(*tube([root+ax*.004*k+(u*np.cos(a)+w*np.sin(a))*.019*k for a in g], .0075*k, 8))
        for i in range(12):   # noyau opaque
            pass
        th = np.linspace(0, np.pi, 14); V = []; F = []
        for t in th: V += [ctr+R*k*.80*np.array([math.sin(t)*math.cos(f), math.sin(t)*math.sin(f), math.cos(t)]) for f in np.linspace(0, 2*np.pi, 20, endpoint=False)]
        F = [(i*20+j, (i+1)*20+j, (i+1)*20+(j+1) % 20, i*20+(j+1) % 20) for i in range(13) for j in range(20)]; B.add(V, F, np.array([(p-root)@ax/(R*k)*.5 for p in V]))
        for i in range(n):
            d = rng.normal(size=3); d /= np.linalg.norm(d); 
            if d@ax < -.93: continue
            a = np.cross(d, rng.normal(size=3)); a /= np.linalg.norm(a); b = np.cross(d, a); L = R*k*rng.uniform(.98, 1.16); uu = np.linspace(.60, 1, 15); ph = rng.random()*6.28; cr = .0042*k
            P = ctr+(uu*L)[:, None]*d+cr*(np.cos(ph+uu*30)[:, None]*a+np.sin(ph+uu*30)[:, None]*b); B.add(*tube(P, .0021*k*np.linspace(1, .7, 15), 4, False), np.repeat(((P-root)@ax/(R*k)*.5).clip(0), 4))
    o = B.obj(c.name+'_couettes', m, c.coll); c.bone_bind(o, 'head'); sway(o, k, .024); t = T.obj(c.name+'_elastiques', tie, c.coll); c.bone_bind(t, 'head')

def headwrap(c, m):
    o = cap(c, m, .026, False, .002, 'foulard'); e = c.eye['l'][0]; k = c.hk; B = Batch(); p = np.array([.0, e[1]+.02*k, e[2]+.135*k])
    for i in range(3):
        a = np.linspace(0, 2*np.pi, 25); B.add(*tube([p+np.array([math.cos(x)*(.050-.012*i)*k, math.sin(x)*(.050-.012*i)*k+.03*k, (.014*i+.010*math.sin(x+i*2))*k]) for x in a], .021*k, 8))
    q = B.obj(c.name+'_noeud', m, c.coll); c.bone_bind(q, 'head')

def dims(c): c.k = c.H/1.80; c.hk = (c.H-c.eye['l'][0][2])/HREF

# ---------------- distribution -----------------
HREF = 0.11310670663439787   # distance oeil-sommet du crâne de Junior, unité de proportion des têtes
def junior():
    c = Char('Junior', dict(gender=1., age=.47, muscle=.66, weight=.42, height=.5, proportions=.85),
        {'eyes/*eye-scale-incr': .95, 'eyes/*eye-height2-incr': .55, 'eyes/*eye-height3-incr': .3, 'eyes/*eye-eyefold-up': .3, 'mouth/mouth-angles-up': .35, 'chin/chin-width-incr': .1, 'chin/chin-prominent-incr': .15, 'head/head-oval': .35, 'nose/nose-scale-horiz-decr': .25, 'nose/nose-scale-depth-decr': .2, 'mouth/mouth-scale-horiz-incr': .1, 'neck/neck-scale-horiz-decr': .15, 'cheek/*cheek-bones-incr': .25, 'head/head-age-decr': .3},
        (.165, .066, .031), (.16, .055, .040), head=1.13, eye=1.0, seed=1)
    dims(c); c.scalp = scalp_fn(c)
    tshirt(c, cloth_mat('tshirt_olive', (.085, .098, .022)), .66, -.035, .012, .013); collar(c, cloth_mat('col_olive', (.066, .076, .017)))
    trousers(c, cloth_mat('cargo_beige', (.42, .30, .17), 600)); c.skin_part(covered(c, True, .66))
    sneakers(c, plain('cuir_blanc', (.82, .81, .78), .45), plain('gomme', (.78, .77, .74), .6), plain('lacets', (.88, .87, .85), .8)); watch(c)
    dreads(c); c.brows(); c.lashes(); c.mouth(); return c.finish()

def girl():
    c = Char('Fille', dict(gender=0., age=.135, muscle=.5, weight=.5, height=.5, proportions=.6, cupsize=0., firmness=0.),
        {'eyes/*eye-scale-incr': .85, 'eyes/*eye-height2-incr': .5, 'mouth/mouth-angles-up': .4, 'nose/nose-scale-horiz-decr': .2, 'cheek/*cheek-volume-incr': .35, 'head/head-round': .3},
        (.150, .060, .029), (.17, .055, .042), head=1.10, eye=1., seed=2)
    dims(c); c.scalp = scalp_fn(c, .066, .046, .012, -.05); jaune = cloth_mat('robe_jaune', (.80, .44, .025), 1100); c.trim = cloth_mat('galon', (.86, .60, .12), 1100)
    trousers(c, jaune, -.62, .004, False, .001, .09); c.parts[-1].name = 'Fille_short'
    tshirt(c, jaune, .50, .165, .012, .004, -.16, soft=60); collar(c, c.trim, .0065); skirt(c, jaune, 1.075, .50)
    c.skin_part(covered(c, True, .50, dress=.60)); sandals(c, plain('semelle_rose', (.75, .16, .30), .6), plain('bride_rose', (.85, .16, .34), .4))
    cap(c, c.hair, .007, True); puffs(c, c.hair, plain('elastique', (.85, .16, .34), .5)); c.brows(1.42, .0040, 260, wid=.9); c.lashes(); c.mouth(); return c.finish()

SHIRTS = [(.55, .06, .05), (.06, .16, .42), (.80, .78, .72), (.75, .33, .04), (.04, .28, .22), (.30, .07, .28), (.62, .45, .08)]
PANTS = [(.05, .07, .13), (.12, .11, .10), (.28, .20, .13), (.09, .13, .22)]
WAX = [((.03, .12, .42), 17, (.85, .50, .05), (.85, .80, .68)), ((.55, .05, .04), 14, (.90, .62, .10), (.03, .06, .20)), ((.02, .30, .24), 19, (.85, .75, .55), (.80, .20, .05)), ((.45, .10, .35), 15, (.9, .7, .3), (.1, .03, .15))]
def extra(i, woman=False, seller=False, age=.55):
    rng = np.random.default_rng(100+i); g = 0. if woman else 1.
    c = Char(f'Passant{i}', dict(gender=g, age=age, muscle=rng.uniform(.4, .65), weight=rng.uniform(.45, .7), height=rng.uniform(.38, .62), proportions=.6, cupsize=.4), {'eyes/*eye-scale-incr': .6, 'mouth/mouth-angles-up': .5, 'eyes/*eye-height2-incr': .3},
        [(.16, .065, .031), (.10, .042, .021), (.21, .092, .046)][i % 3], (.15, .05, .038), head=1.08, seed=i, expr=seller, sub=1 if seller else 0)
    dims(c); c.scalp = scalp_fn(c)
    if woman:
        a, sc, b1, b2 = WAX[i % 4]; w = cloth_mat(f'wax{i}', a, pattern=(sc, b1, b2)); c.trim = cloth_mat(f'ourlet{i}', b1)
        trousers(c, plain(f'jupon{i}', (.05, .04, .05)), .1, .01, False, .003, .09); tshirt(c, w, .55, .17, .014, .005, -.10); collar(c, c.trim); skirt(c, w, 1.075, .26 if not seller else .3, .07, .03); c.skin_part(covered(c, True, .55, dress=.40)); sandals(c, plain('sandale_s', (.06, .035, .02)), plain('sandale_b', (.10, .05, .02))); headwrap(c, w)
    else:
        tshirt(c, cloth_mat(f'chemise{i}', SHIRTS[i % 7]), .7, -.03); collar(c, cloth_mat(f'colp{i}', [x*.7 for x in SHIRTS[i % 7]])); trousers(c, cloth_mat(f'pant{i}', PANTS[i % 4]), .95, .016, False); c.skin_part(covered(c, True, .7)); sneakers(c, plain(f'chauss{i}', [(.7, .7, .68), (.04, .04, .05), (.25, .12, .06)][i % 3]), plain('sem', (.6, .6, .57)), plain('lac', (.5, .5, .5))); cap(c, c.hair, .007)
    c.brows(1.45, .005, 160); 
    if seller: c.lashes(); c.mouth()
    return c.finish()

def mix(c, **kw):
    """Applique une expression (L et R symétriques si le nom contient *)."""
    for o in c.keyed:
        for n, x in kw.items():
            n = n.replace('_', '-'); 
            for q in ([n.replace('SS', 'left'), n.replace('SS', 'right')] if 'SS' in n else [n]):
                kb = o.data.shape_keys.key_blocks.get(q)
                if kb: kb.value = x

if __name__ == '__main__':
    init(); who, w = sys.argv[1], sys.argv[2]; c = {'j': junior, 'g': girl, 'w': lambda: extra(1, True, True), 'm': lambda: extra(2)}[who]()
    e = c.eye['l'][0]; print('H', c.H, 'ez', e[2], 'k', c.k, 'hk', c.hk); studio_light()
    if len(sys.argv) > 3: mix(c, **json.loads(sys.argv[3]))
    if w == 'face': camera((.25, -1.5, e[2]+.03), (0, 0, e[2]+.0), 75); s = setup_cycles(660, 880, 16)
    else: camera((1.6, -4.3, 1.2), (0, 0, .92*c.k), 70/c.k); s = setup_cycles(660, 880, 12)
    mesh_obj('sol', [(-9, -9, -c.sole), (9, -9, -c.sole), (9, 9, -c.sole), (-9, 9, -c.sole)], [(0, 1, 2, 3)], plain('sol', (.5, .5, .5)))
    still(SCR+f'/{who}_{w}.png')
