"""Moteur d'animation : FK/IK analytique, marche à appuis ancrés, regard, inerties, jupe en dynamique par positions (PBD)."""
from base import *
V3 = lambda *a: np.array(a, float)
def rot(ax, deg):
    a = math.radians(deg); ax = np.asarray(ax, float); ax = ax/np.linalg.norm(ax); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
X, Y, Z = np.eye(3)
def euler(p=0, r=0, y=0): return rot(Z, y)@rot(X, p)@rot(Y, r)   # p>0 : penche vers l'avant ; y : lacet ; r : roulis
def ease(t): t = min(max(t, 0.), 1.); return t*t*(3-2*t)
def K(t, keys):
    """Interpolation de clés (t, valeur) : spline monotone, scalaires ou vecteurs."""
    ts = [k[0] for k in keys]; vs = [np.asarray(k[1], float) for k in keys]
    if t <= ts[0]: return vs[0]
    if t >= ts[-1]: return vs[-1]
    i = max(j for j in range(len(ts)) if ts[j] <= t); h = ts[i+1]-ts[i]; u = (t-ts[i])/h; sl = lambda j: (vs[j+1]-vs[j])/(ts[j+1]-ts[j])
    def tan(j):
        if j == 0 or j == len(ts)-1: return np.zeros_like(vs[0])
        a, b = sl(j-1), sl(j); return np.where(a*b > 0, 2*a*b/np.where(a+b == 0, 1, a+b), 0)
    m0, m1 = tan(i)*h, tan(i+1)*h; return vs[i]*(2*u**3-3*u**2+1)+m0*(u**3-2*u**2+u)+vs[i+1]*(3*u**2-2*u**3)+m1*(u**3-u**2)
def unit(v): v = np.asarray(v, float); return v/(np.linalg.norm(v)+1e-12)
def frame(d, n): d = unit(d); n = np.asarray(n, float); n = unit(n-d*n.dot(d)); return np.stack([d, n, np.cross(d, n)], 1)
def wob(t, seed, f=.6): return math.sin(t*f*6.28+seed*1.7)*.6+math.sin(t*f*2.3*6.28+seed*4.1)*.4

class Actor:
    def __init__(s, name):
        s.name = name; s.o = bpy.data.objects['R_'+name]; b = s.o.data.bones; s.k = s.o['k']; s.sole = s.o['sole']; s.hk = s.o['hk']
        s.h = {x.name: np.array(x.head_local) for x in b}; s.t = {x.name: np.array(x.tail_local) for x in b}; s.R = {x.name: np.array(x.matrix_local.to_3x3()) for x in b}; s.par = {x.name: (x.parent.name if x.parent else None) for x in b}
        s.order = [x.name for x in b]; s.order.sort(key=lambda n: s.depth(n)); s.keyed = [o for o in bpy.data.collections['C_'+name].all_objects if o.type == 'MESH' and o.data.shape_keys]
        for p in s.o.pose.bones: p.rotation_mode = 'QUATERNION'
        s.palm = {}
        for q, sg in (('L', 1), ('R', -1)):
            d = unit(s.h[f'finger3-1.{q}']-s.h[f'wrist.{q}']); w = s.h[f'finger5-1.{q}']-s.h[f'finger2-1.{q}']; s.palm[q] = (d, -sg*unit(np.cross(d, w)))
        s.skirt = bpy.data.objects.get('J_'+name); s.sk = None; s.sw = np.zeros(3); s.swv = np.zeros(3); s.hp = None; s.hv = None
    def depth(s, n): return 0 if s.par[n] is None else 1+s.depth(s.par[n])
    def solve(s, q):
        """q : dictionnaire de pose. Positions en repère monde ; renvoie les positions utiles."""
        k = s.k; D = {}; th = q.get('head', 0.); W = rot(Z, th); org = np.asarray(q['pos'], float)+V3(0, 0, s.sole); toA = lambda p: W.T@(np.asarray(p, float)-org); toAd = lambda v: W.T@np.asarray(v, float); G = {None: np.eye(3)}; P = {}; I3 = np.eye(3); s.W, s.org = W, org
        roff = np.asarray(q.get('hips', (0, 0, 0)), float)*k; D['root'] = euler(*q.get('pelvis', (0, 0, 0)))
        sp = q.get('spine', (0, 0, 0)); 
        for b in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01'): D[b] = euler(*(x/5 for x in sp))
        def fk(b):
            if b in P: return
            p = s.par[b]
            if p is None: P[b] = s.h[b]+roff; G[b] = D.get(b, I3); return
            fk(p); P[b] = P[p]+G[p]@(s.h[b]-s.h[p]); G[b] = G[p]@D.get(b, I3)
        # tête et regard
        nk = np.array(q.get('neck', (0, 0, 0)), float); lk = q.get('look'); fk('neck01')
        if lk is not None:
            wt = q.get('lookw', .8); e = P['neck01']+G['spine01']@((s.h['eye.L']+s.h['eye.R'])/2-s.h['neck01']); d = unit(G['spine01'].T@(toA(lk)-e)); yaw = math.degrees(math.atan2(d[0], -d[1])); pit = math.degrees(-math.asin(d[2])); nk = nk+np.array([np.clip(pit*wt, -38, 40), 0, np.clip(yaw*wt, -70, 70)])
        for b, w in (('neck01', .2), ('neck02', .2), ('neck03', .15), ('head', .45)): D[b] = euler(*(nk*w))
        fk('head'); fk('eye.L')
        if lk is not None or 'eyes' in q:
            tg = toA(q.get('eyes', lk)); e = P['head']+G['head']@((s.h['eye.L']+s.h['eye.R'])/2-s.h['head']); d = unit(G['head'].T@(tg-e)); yaw = np.clip(math.degrees(math.atan2(d[0], -d[1])), -28, 28)+q.get('sacc', (0, 0))[0]; pit = np.clip(math.degrees(-math.asin(d[2])), -22, 20)+q.get('sacc', (0, 0))[1]
            for x in 'LR': D['eye.'+x] = rot(Z, yaw)@rot(X, pit); P.pop('eye.'+x, None)
        # jambes
        for x, sg in (('L', 1), ('R', -1)):
            f = q['feet'][x]; ank = toA(f['p']); Gf = W.T@rot(Z, f.get('yaw', th))@rot(X, f.get('pitch', 0)); a, b, c = (s.h[n+'.'+x] for n in ('upperleg01', 'lowerleg01', 'foot')); fk('pelvis.'+x); p = 'pelvis.'+x; H = P[p]+G[p]@(a-s.h[p]); pole = toAd(f['knee']) if 'knee' in f else rot(Z, 7*sg)@V3(0, -1, 0)
            G1, G2 = s.ik(H, ank, a, b, c, V3(0, -1, 0), pole); D['upperleg01.'+x] = G[p].T@G1; D['lowerleg01.'+x] = G1.T@G2; D['foot.'+x] = G2.T@Gf; tb = f.get('toe', 0)
            if tb:
                for i in range(1, 6): D[f'toe{i}-1.{x}'] = rot(X, tb)
        # bras
        s.hand = {}
        for x, sg in (('L', 1), ('R', -1)):
            A = q['arms'][x]; ra = A.get('raise', 0); D['clavicle.'+x] = rot(Y, -sg*ra*.55)@rot(Z, sg*A.get('fwd', 0)*-.6); D['shoulder01.'+x] = rot(Y, -sg*ra*.45); fk('shoulder01.'+x); p = 'shoulder01.'+x; a, b, c = (s.h[n+'.'+x] for n in ('upperarm01', 'lowerarm01', 'wrist')); S = P[p]+G[p]@(a-s.h[p]); L = np.linalg.norm(b-a)+np.linalg.norm(c-b)
            if 'w' in A: T = toA(A['w'])
            else: T = S+G['spine01']@(np.asarray(A['r'], float)*np.array([sg, 1, 1])*L)      # relatif à l'épaule, en longueurs de bras
            if 'mixw' in A: T = T+(toA(A['mixw'][0])-T)*A['mixw'][1]
            pole = toAd(A['elbow']) if 'elbow' in A else V3(sg*.45, 1, -.25); rn = np.cross(b-a, c-b); G1, G2 = s.ik(S, T, a, b, c, None, pole, elbow=True); D['upperarm01.'+x] = G[p].T@G1
            d0, n0 = s.palm[x]
            if 'dir' in A:
                Gh = frame(toAd(A['dir']), toAd(A['palm']))@frame(d0, n0).T
                if A.get('dirw', 1.) < 1:      # raccord progressif depuis la main au repos
                    q0, q1 = (Matrix(m_.tolist()).to_quaternion() for m_ in (G2, Gh)); Gh = np.array(q0.slerp(q1, max(0., float(A['dirw']))).to_matrix())
            else: Gh = G2@rot(np.cross(d0, n0), A.get('flex', 0))
            # répartit la torsion sur l'avant-bras
            ax = unit(c-b); Rl = G2.T@Gh; tw = math.degrees(2*math.atan2(np.dot([Rl[2,1]-Rl[1,2], Rl[0,2]-Rl[2,0], Rl[1,0]-Rl[0,1]], ax), 1+np.trace(Rl)+1e-9))
            tw = np.clip((tw+180) % 360-180, -120, 120); D['lowerarm01.'+x] = G1.T@G2@rot(ax, tw*.25); D['lowerarm02.'+x] = rot(ax, tw*.45); fk('lowerarm02.'+x); D['wrist.'+x] = G['lowerarm02.'+x].T@Gh
            cu = A.get('curl', 18); sprd = A.get('spread', 0); cx = np.cross(d0, n0)
            for i in range(2, 6):
                for j in (1, 2, 3): D[f'finger{i}-{j}.{x}'] = rot(cx, cu*(1.0 if j < 3 else .7)*(1+.10*(i-3)))@(rot(n0, sprd*(i-3.4)*(1 if x == 'L' else -1)) if j == 1 else I3)
            tc = A.get('thumb', 10); ta = np.cross(unit(s.t[f'finger1-2.{x}']-s.h[f'finger1-2.{x}']), n0); [D.__setitem__(f'finger1-{j}.{x}', rot(ta, tc)) for j in (2, 3)]
            fk('wrist.'+x); pc = P['wrist.'+x]+Gh@((s.h[f'finger3-1.{x}']-s.h[f'wrist.{x}'])*.85); s.hand[x] = (W@pc+org, W@Gh@n0, W@Gh@d0, W@P['wrist.'+x]+org)
        # application aux os
        for b in s.o.pose.bones:
            n = b.name; M = s.R[n].T@D[n]@s.R[n] if n in D else I3; b.matrix_basis = Matrix(M.tolist()).to_4x4()
        s.o.pose.bones['root'].matrix_basis = Matrix.Translation(Vector(s.R['root'].T@roff))@s.o.pose.bones['root'].matrix_basis; s.o.matrix_world = Matrix.Translation(Vector(org))@Matrix(W.tolist()).to_4x4(); s.G, s.P, s.D = G, P, D; fk('lowerleg01.L'); fk('lowerleg01.R'); fk('foot.L'); fk('foot.R'); return s
    def world(s, p): return s.W@p+s.org
    def eyepos(s): return s.world(s.P['head']+s.G['head']@((s.h['eye.L']+s.h['eye.R'])/2-s.h['head']))
    def chest(s, off=(0, 0, 0)): return s.world(s.P['spine01']+s.G['spine01']@(np.array(off)*s.k))
    def ik(s, H, T, a, b, c, fr, pole, elbow=False):
        l1, l2 = np.linalg.norm(b-a), np.linalg.norm(c-b); v = T-H; d = np.clip(np.linalg.norm(v), abs(l1-l2)+.02*s.k, (l1+l2)*.9985); u = unit(v); x = (l1*l1-l2*l2+d*d)/(2*d); h = math.sqrt(max(l1*l1-x*x, 0)); pp = unit(pole-u*pole.dot(u)); Kp = H+u*x+pp*h; T2 = H+u*d; n = np.cross(u, pp)
        if fr is None: r = unit((b-a)+(c-b)); fr = (b-a)-r*(b-a).dot(r)     # sens naturel du coude au repos
        r = unit(c-a); n0 = np.cross(r, unit(fr-r*np.dot(fr, r))); return frame(Kp-H, n)@frame(b-a, n0).T, frame(T2-Kp, n)@frame(c-b, n0).T
    # ---- marche ----
    def gait(s, dist, w=1., stride=1.42, lift=.085, run=0.):
        """Décalages des pieds pour une distance parcourue : le pied d'appui reste fixe au sol."""
        st = stride*s.k; out = {}; dt = .60-.22*run
        for x, o in (('L', 0.), ('R', .5)):
            u = (dist/st+o) % 1
            if u < dt: off = st*(dt/2-u); z = 0; pit = K(u/dt, [(0, -18*(1-run)), (.18, 0), (.62, 0), (1, 38)]); 
            else: v = (u-dt)/(1-dt); off = st*(-dt/2+dt*(v*v*(3-2*v))); z = lift*s.k*(1+1.6*run)*math.sin(math.pi*v)**1.0; pit = K(v, [(0, 38), (.3, 38+30*run), (.8, -14), (1, -18*(1-run))])
            out[x] = (off*w, z*w, float(pit)*w)
        ph = dist/st*2*math.pi; return out, ph
    def foot(s, x, pos, th, off=0, z=0, pitch=0, wide=.105, yaw=None, side=0):
        """Cheville calculée depuis le point de contact (talon ou avant-pied) selon l'inclinaison."""
        k = s.k; F = rot(Z, th); sg = 1 if x == 'L' else -1; ank = s.h[f'foot.{x}'].copy(); yw = th+(9*sg if yaw is None else yaw); piv = np.array([ank[0], (s.h[f'toe2-1.{x}'][1] if pitch > 0 else ank[1]+.045*k), -s.sole]); rl = ank-piv; rl = rot(Z, yw)@rot(X, pitch)@rl; gp = np.asarray(pos, float)+F@V3(sg*wide*k*.82+side, s.h[f'upperleg01.{x}'][1]+.012*k-off, 0)+rot(Z, yw)@(np.array([0, piv[1]-ank[1], 0])); 
        return dict(p=gp+rl+V3(0, 0, z), yaw=yw, pitch=pitch, toe=-pitch*.62 if pitch > 0 else 0)
    def walkpose(s, pos, th, dist, w=1., run=0., stride=1.42, swing=1., wide=.075, t=0, carry=None):
        g, ph = s.gait(dist, w, stride, run=run); q = dict(pos=pos, head=th); q['feet'] = {x: s.foot(x, pos, th, *g[x], wide=wide+.03*(1-w)) for x in 'LR'}; c, sn = math.cos(ph-.6), math.sin(ph-.6); bob = math.cos(2*ph-1.1)
        q['hips'] = (.014*math.sin(ph-.3)*w, 0, (-.019-.007*bob*1.6*(1+2*run)-.02*run)*w-.003); q['pelvis'] = (2*w+8*run, 2.6*math.sin(ph-.3)*w, 6*c*w); q['spine'] = (1.5*w+5*run+wob(t, 1, .22)*.8, -2.4*math.sin(ph-.3)*w, -11*c*w); q['neck'] = (-2*w-7*run, 0, 5*c*w)
        def arm(sg): sw = -c*sg*w*swing; r = .34+.30*run; return dict(r=(.20-.04*w, .02-(sw*r+.05), -.955+.10*max(0, sw)*w+.34*run), elbow=(rot(Z, th)@V3(sg*.35, 1, -.1)), curl=22+20*run, raise_=0)
        q['arms'] = {'L': arm(1), 'R': arm(-1)}; return q
    # ---- expression ----
    def face(s, mixd, t=0, blinks=(), lids=0.):
        d = dict(mixd); 
        for b in blinks:
            u = (t-b)/.20; 
            if 0 < u < 1: v = math.sin(math.pi*u)**.7; [d.__setitem__(f'eye-{e}-closure', max(d.get(f'eye-{e}-closure', 0), v*1.0)) for e in ('left', 'right')]
        for o in s.keyed:
            for kb in o.data.shape_keys.key_blocks[1:]:
                if not kb.name.startswith('sway'): kb.value = d.get(kb.name, 0.)
    def inertia(s, dt=1/30, stiff=170, damp=11, gain=.020):
        """Ressort amorti : cheveux entraînés par l'accélération de la tête."""
        p = s.world(s.P['head']+s.G['head']@V3(0, 0, .12*s.k)); G = s.W@s.G['head']
        if s.hp is None: s.hp = p; s.hv = np.zeros(3); s.sw[:] = 0
        v = (p-s.hp)/dt; acc = np.clip((v-s.hv)/dt, -45, 45); s.hp, s.hv = p, v; f = -(G.T@acc)*gain*60
        g = G.T@V3(0, 0, -1)-V3(0, 0, -1); f = f+g*stiff*.30
        for _ in range(4): s.swv += (f-stiff*s.sw-damp*s.swv)*dt/4; s.sw += s.swv*dt/4
        x = np.clip(s.sw, -1.7, 1.7)
        for o in s.keyed:
            kb = o.data.shape_keys.key_blocks
            if 'sway_x' in kb: kb['sway_x'].value, kb['sway_y'].value, kb['sway_z'].value = x
    # ---- jupe PBD ----
    def cloth(s, dt=1/30, sub=5, it=5, wind=(0, 0, 0), t=0., reset=False, extra=()):
        o = s.skirt
        if o is None or o.hide_render: return
        if s.sk is None:
            v = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3).astype(float); R, S = o['dims']; s.sk = dict(r=v, R=R, S=S, x=None); g = v.reshape(R, S, 3); s.sk['dv'] = np.linalg.norm(g[1:]-g[:-1], axis=2); s.sk['dh'] = np.linalg.norm(np.roll(g, -1, 1)-g, axis=2); s.sk['dd'] = np.linalg.norm(np.roll(g, -1, 1)[1:]-g[:-1], axis=2)
        k = s.sk; R, S = k['R'], k['S']; M = s.W@s.G['root']; base = s.world(s.P['root']); tgt = (base+(k['r']-s.h['root'])@M.T).reshape(R, S, 3)
        cap = []
        for x in 'LR':
            a, b, c = (s.world(s.P[f'{n}.{x}']) for n in ('upperleg01', 'lowerleg01', 'foot')); cap += [(a, b, .104*s.k, .086*s.k), (b, c, .078*s.k, .055*s.k)]
        cap += list(extra)
        if k['x'] is None or reset: k['x'] = tgt.copy(); k['v'] = np.zeros_like(tgt); k['pt'] = tgt.copy(); k['pc'] = cap
        x, h = k['x'], dt/sub; w = np.ones((R, S, 1)); w[0] = w[1] = 0; tt = np.linspace(0, 1, R)[:, None, None]
        for n in range(sub):
            f = (n+1)/sub; tg = k['pt']+(tgt-k['pt'])*f; cp = [(p[0]+(q[0]-p[0])*f, p[1]+(q[1]-p[1])*f, q[2], q[3]) for p, q in zip(k['pc'], cap)] if len(k['pc']) == len(cap) else cap; v = k['v']; v = v*(1-1.6*h); v = v+h*np.array([0, 0, -7.])+h*np.array(wind)*tt*(1+.6*np.sin(t*5+tg[..., :1]*9)); px = x.copy(); x = x+v*h*w; x[:2] = tg[:2]
            x = x+(tg-x)*w*(.045*(1-.55*tt))        # mémoire de forme : garde l'évasement
            for _ in range(it):
                for i0 in (0, 1):
                    a, b = x[i0:-1:2], x[i0+1::2]; m = min(len(a), len(b)); a, b = a[:m], b[:m]; d = b-a; l = np.linalg.norm(d, axis=2, keepdims=True); wa, wb = w[i0:-1:2][:m], w[i0+1::2][:m]; c = d/(l+1e-9)*(l-k['dv'][i0::2][:m][..., None])/(wa+wb+1e-9)*((wa+wb) > 0); a += c*wa; b -= c*wb
                for j0 in (0, 1):
                    I = np.arange(j0, S, 2); J = (I+1) % S; a, b = x[:, I], x[:, J]; d = b-a; l = np.linalg.norm(d, axis=2, keepdims=True); c = d/(l+1e-9)*(l-k['dh'][:, I][..., None])*.5*w[:, I]*.8; x[:, I] += c; x[:, J] -= c
                d = np.roll(x, -1, 1)[1:]-x[:-1]; l = np.linalg.norm(d, axis=2, keepdims=True); c = d/(l+1e-9)*(l-k['dd'][..., None])*.12; x[:-1] += c*w[:-1]; q = np.roll(x, -1, 1); q[1:] -= c*w[1:]; x = np.roll(q, 1, 1)
                for a, b, ra, rb in cp:
                    ab = b-a; u = np.clip(((x-a)@ab)/ab.dot(ab), 0, 1)[..., None]; q = x-(a+u*ab); l = np.linalg.norm(q, axis=2, keepdims=True); r = ra+(rb-ra)*u+.006; x = x+np.where(l < r, q/(l+1e-9)*(r-l), 0)*w
                x[:2] = tg[:2]
            k['v'] = np.clip((x-px)/h, -9, 9)
        k['x'] = x; k['pt'] = tgt; k['pc'] = cap; o.data.vertices.foreach_set('co', x.reshape(-1).astype('f')); o.data.update()
