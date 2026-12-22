"""LE PETIT GESTE — mise en scène des 450 images (15 s à 30 i/s).
usage : film.py debut fin pas largeur echantillons dossier"""
from anim import *
from expr import E, expand
import time
FPS = 30; GZ = .12
SHOTS = [('S1', 0, 90), ('S2', 90, 180), ('S3a', 180, 250), ('S3b', 250, 272), ('S4', 272, 392), ('S5', 392, 450)]
BALL_ROOF = V3(1.45, -.20, 2.20); GIRL = V3(1.38, -.42, GZ); JUN = V3(.80, -.48, GZ)

def face_track(t, tr, tr_t=.22):
    """Pistes d'expression : [(t, nom, intensité)], fondu entre deux états."""
    o = {}; 
    for i, (t0, n, g) in enumerate(tr):
        t1 = tr[i+1][0] if i+1 < len(tr) else 1e9; a = ease((t-t0)/tr_t+.5) if i else 1.; b = 1-ease((t-t1)/tr_t+.5); w = min(a, b)*g
        for k, v in expand(E[n]).items(): o[k] = o.get(k, 0)+v*w
    return o
def hold(t, a, b, r=.12): return ease((t-a)/r+.5)*(1-ease((t-b)/r+.5))

class Film:
    def __init__(f):
        bpy.ops.wm.open_mainfile(filepath=SCR+'/decor.blend')
        with bpy.data.libraries.load(SCR+'/cast.blend') as (a, b): b.collections = [c for c in a.collections if c.startswith('C_')]
        for c in b.collections: bpy.context.scene.collection.children.link(c)
        bpy.context.view_layer.update(); f.A = {n: Actor(n) for n in ('Junior', 'Fille', 'Vendeuse', 'P2', 'P3', 'P4', 'P5', 'P6')}
        f.objs = {n: [o for o in bpy.data.collections['C_'+n].all_objects]+([a.skirt] if a.skirt else []) for n, a in f.A.items()}; f.J, f.G = f.A['Junior'], f.A['Fille']; f.ball = bpy.data.objects['ballon']; f.cam = camera((0, -5, 1.5), (0, 0, 1), 40, 5, 2.8); f.shot = None; f.br = 0.
        for n in ('taxi1', 'taxi2', 'voiture'): bpy.data.objects[n]['w'] = [o.name for o in bpy.data.objects[n].children_recursive if o.name.startswith('roue')]
    def setcam(f, loc, tgt, lens, foc, fs=2.8, t=0, shake=.004, fill=14):
        loc = np.asarray(loc, float)+shake*V3(wob(t, 11, .35), 0, wob(t, 12, .4)); tgt = np.asarray(tgt, float)+shake*V3(wob(t, 13, .3), 0, wob(t, 14, .3)); f.cam.location = loc; f.cam.rotation_euler = Vector(tgt-loc).to_track_quat('-Z', 'Y').to_euler(); c = f.cam.data; c.lens = float(lens); c.dof.focus_distance = max(.3, float(np.dot(np.asarray(foc)-loc, unit(tgt-loc)))); c.dof.aperture_fstop = fs; l = bpy.data.objects['reflecteur']; l.data.energy = fill; l.location = loc+np.array([-.9, .2, .5]); l.rotation_euler = Vector(np.asarray(foc)-np.array(l.location)).to_track_quat('-Z', 'Y').to_euler()
    def drive(f, n, pos, th, dist):
        o = bpy.data.objects[n]; o.location = pos; o.rotation_euler = (0, 0, math.radians(th)); 
        for w in o['w']: bpy.data.objects[w].rotation_euler[0] = dist/.32
    def show(f, *names):
        if getattr(f, 'vis', None) == names: return
        f.vis = names; bpy.data.objects['cables'].hide_render = 'Vendeuse' not in names   # câbles : plan d'ensemble seulement
        for n in f.A:
            for o in f.objs[n]: o.hide_render = o.hide_viewport = n not in names
    def finish(f, a, t, mixd, blinks=(), reset=False, extra=()):
        a.face(mixd, t, blinks); a.inertia(); a.cloth(t=t, reset=reset, wind=(.5*wob(t, 3, .3), .6, 0), extra=extra)
    # --------- figurants ---------
    def walker(f, n, p0, th, v, t, reset, run=0):
        a = f.A[n]; pos = np.asarray(p0, float)+rot(Z, th)@V3(0, -v*t, 0); q = a.walkpose(pos, th, v*t+a.k*(hash(n) % 7)*0+ord(n[-1])*.37, 1., run, t=t); a.solve(q); f.finish(a, t, {'mouth-corner-puller': .5}, reset=reset)
    def seller(f, n, pos, th, t, reset, wave=0, look=None):
        a = f.A[n]; k = a.k; q = dict(pos=pos, head=th, hips=(.012*wob(t, 2, .3), 0, -.01), pelvis=(0, 1.5*wob(t, 2, .3), 0), spine=(6+2*wob(t, 5, .4), 0, 6*wob(t, 4, .35)), neck=(0, 0, 4*wob(t, 6, .4)), look=look, lookw=.6); q['feet'] = {x: a.foot(x, pos, th) for x in 'LR'}
        s = math.sin(t*5.5); up = dict(r=(.42+.16*s, -.38, .42), elbow=rot(Z, th)@V3(1, .2, -1), dir=rot(Z, th)@V3(.25+.35*s, -.1, 1), palm=rot(Z, th)@V3(0, -1, 0), curl=6, raise_=0); lo = dict(r=(.05+.10*wob(t, 7, .6), -.52, -.60), elbow=rot(Z, th)@V3(.5, 1, -.2), curl=25)
        q['arms'] = {'L': lo, 'R': dict(up, raise_=0) if wave else dict(r=(.02+.10*wob(t, 8, .5), -.55, -.58), elbow=rot(Z, th)@V3(-.5, 1, -.2), curl=25)}; a.solve(q); f.finish(a, t, dict(expand(E['sourire']) if wave else {'mouth-corner-puller': .6}), reset=reset)
    # --------- la fille : tentative de saut ---------
    def girl_jump(f, t, times, th, track, look, tired=0.):
        a = f.G; k = a.k; z = 0; cr = 0; up = .25; T = .46; best = None
        for t0 in times:    # t0 : décollage ; préparation .24 s, vol T, amorti .2 s
            u = t-t0
            cr += .105*(K(u, [(-.30, 0), (-.10, 1), (0, 0)]) if u < 0 else (K(u, [(T, 0), (T+.09, .85), (T+.30, 0)]) if u > T else 0)); up = max(up, float(K(u, [(-.30, .25), (-.12, .05), (.10, 1), (T-.04, .95), (T+.26, .25)])))
            if 0 < u < T: z = 4*.30*(u/T)*(1-u/T)
        F = rot(Z, th); pos = GIRL+V3(0, 0, 0); q = dict(pos=pos, head=th, hips=(0, .02*cr*8, -cr/k*1.0+z/k-.008), pelvis=(16*cr*8, 0, 0), spine=(8*cr*8-10*(up-.25), 3*wob(t, 3, .5), 0), neck=(-4, 0, 0), look=look, lookw=.85)
        q['feet'] = {}
        for x, sg in (('L', 1), ('R', -1)): fl = min(1, z/.10); q['feet'][x] = a.foot(x, pos, th, off=(-.05-.05*(sg > 0))*fl, z=z*(1.0+.22*(sg > 0)), pitch=34*fl+ (22*K(t, [(t0-.08, 0), (t0, 1), (t0+.05, 0)]) if False else 0))
        st = .10*wob(t, 9, .7); hi = V3(.14, -.24, .93); lo = V3(.26, .10, -.90); mid = V3(.30, -.45, -.10); r = lo+(mid-lo)*ease(up*2)+(hi-mid)*ease(up*2-1) if up > .5 else lo+(mid-lo)*ease(up*2)
        w = ease((up-.4)/.5); q['arms'] = {x: dict(r=r*[1, 1, 1]+[0, 0, .03*sg*w], elbow=F@V3(sg*(.9), .7-.5*w, -.3), curl=25-20*w, spread=7*w, **{'raise': 26*w}) for x, sg in (('L', 1), ('R', -1))}
        a.solve(q); return track
    # ================= PLANS =================
    def S1(f, t, r):
        f.show('Fille', 'Vendeuse', 'P2', 'P3', 'P4', 'P5', 'P6'); f.ball.location = BALL_ROOF; f.ball.rotation_euler = (.4, .5, .2)
        J = [.12, .98, 1.72, 2.42]; f.girl_jump(t+.0, J, 66, 0, BALL_ROOF); f.finish(f.G, t, face_track(t, [(0, 'effort', 1.), (.72, 'decue', .8), (.9, 'effort', 1), (1.50, 'decue', .8), (1.66, 'effort', 1), (2.22, 'decue', .9), (2.36, 'effort', 1.), (2.95, 'decue', 1)]), [1.45], r)
        f.seller('Vendeuse', V3(1.42, -6.2, GZ), -14, t, r, 1, V3(.0, -12, 2.0)); f.seller('P6', V3(3.0, 5.0, GZ), -75, t, r); f.walker('P2', V3(.95, 1.2, GZ), 180, 1.15, t, r); f.walker('P3', V3(1.0, 12.8, GZ), 0, 1.0, t, r); f.walker('P5', V3(-.75, -1.2, 0), 8, .95, t, r); f.walker('P4', V3(-5.5, 6., 0), 78, 1.15, t, r)
        f.drive('taxi1', (-2.3, 19-5.4*t, 0), 0, 5.4*t); f.drive('taxi2', (-5.2, -7+6.2*t, 0), 180, 6.2*t); f.drive('voiture', (-6.35, 14, 0), 180, 0)
        u = ease(t/3.0)*.4+.6*t/3; c = K(u, [(0, V3(-.35, -13.2, 2.35)), (.55, V3(-.05, -8.2, 1.75)), (1, V3(.42, -4.35, 1.40))]); tg = K(u, [(0, V3(.75, 0, 1.75)), (.5, V3(1.1, -.2, 1.6)), (1, V3(1.18, -.35, 1.36))]); f.setcam(c, tg, 33+9*u, GIRL+V3(0, 0, 1), 4., t)
    def S2(f, t, r):
        f.show('Junior', 'P5', 'P3', 'P4'); f.ball.location = BALL_ROOF; a = f.J; v = 1.22; T = 1.45; d = v*(t if t < T-.35 else (T-.35)+.35*(1-(1-min(1, (t-T+.35)/.7))**2)*1.0); w = 1-ease((t-T+.10)/.45); x0 = V3(-2.0, -3.75, 0); th = 180-ease((t-2.25)/.75)*62; pos = x0+V3(0, d, 0)
        q = a.walkpose(pos, th, d+.50, w, t=t); turn = ease((t-1.02)/.45); eye = f.girl_eye = V3(1.38, -.42, 1.25); ahead = pos+V3(.1, 6, 1.5); look = ahead+(K(t, [(1.75, eye), (1.95, V3(1.45, -.2, 2.2)), (2.25, V3(1.45, -.2, 2.2)), (2.45, eye)])-ahead)*turn; q['look'] = look; q['lookw'] = .15+.72*turn; q['eyes'] = ahead+(look-ahead)*ease((t-.92)/.22); n = np.array(q['neck']); n[1] += 7*ease((t-1.55)/.4)*(1-ease((t-2.3)/.3)); n[0] += -5*hold(t, 2.0, 2.18)+4*hold(t, 2.28, 2.5); q['neck'] = n
        ch = ease((t-2.0)/.3)*(1-ease((t-2.5)/.3)); s = np.array(q['spine']); s[2] -= 14*turn*(1-ease((t-2.25)/.6)); s[0] += 1.6*math.sin(t*26)*ch*.5; q['spine'] = s; h = np.array(q['hips']); h[0] += .022*(1-w); q['hips'] = h
        a.solve(q); f.finish(a, t, face_track(t, [(0, 'neutre', 1.6), (1.25, 'curieux', 1.), (1.85, 'amuse', 1.1), (2.35, 'sourire', .95)], .32), [.55, 1.12, 2.42], r)
        f.walker('P5', V3(-7.9, 3.4, GZ), 0, .95, t, r); f.walker('P3', V3(-8.2, -5.5, GZ), 180, 1.05, t, r); f.walker('P4', V3(-7.6, 8, GZ), 0, 1.1, t, r); f.drive('taxi2', (-5.2, -11+5.6*t, 0), 180, 5.6*t); f.drive('taxi1', (-4.8, 25, 0), 0, 0); f.drive('voiture', (-6.35, 9, 0), 180, 0)
        e = a.eyepos(); y = K(t, [(0, -3.1), (1.6, -1.62), (3, -1.42)]); f.setcam(V3(float(K(t, [(0, 1.05), (1.6, .75), (3, .10)])), y, 1.52), V3(-2.0+.0, float(K(t, [(0, -3.32), (1.5, -1.95), (3, -2.02)])), 1.44+.08*ease(t/2)), 50+10*ease((t-1)/1.6), e, 2.0, t, fill=48)
    def S3a(f, t, r):
        f.show('Junior', 'Fille', 'P6', 'P3', 'P2'); a = f.J; G = f.G; T = .85; p0 = V3(-.40, -.62, GZ); D = np.linalg.norm(JUN-p0); d = D*(1-(1-min(1, t/T))**1.6); th = 90; w = 1-ease((t-T+.30)/.35); pos = p0+(JUN-p0)*d/D; q = a.walkpose(pos, th, d+.35, w, t=t)
        re = float(K(t, [(1.05, 0), (1.50, .90), (1.62, 1), (1.80, 1), (2.33, .50)])); tip = float(K(t, [(1.12, 0), (1.46, 1), (1.84, 1), (2.15, 0)])); grab = 1.62; lift = K(t, [(grab, V3(0, 0, 0)), (1.80, V3(-.03, -.04, .10)), (2.08, V3(-.22, -.20, -.28)), (2.33, V3(-.32, -.24, -.70))])
        bc = BALL_ROOF+(lift if t > grab else 0); hw = bc+V3(-.055, -.035, -.100)*1.12; pre = JUN+V3(.28, -.18, 1.12); arm = q['arms']['R']; arm.update(mixw=(hw, ease(re*1.15) if t < grab else 1.)); arm['raise'] = 30*tip; arm['elbow'] = V3(-.1, -1, -.55); arm['curl'] = float(K(t, [(1.1, 20), (1.4, 4), (1.62, 27)])); arm['spread'] = 5*re
        if re > .02:
            m = ease(re*1.4); gd = unit(V3(.35, .10, 1.)); arm['dir'] = unit(V3(.1, 0, -1)*(1-m)+gd*m+V3(.3, 0, 0)*m*(1-m)*4); arm['palm'] = unit(V3(0, 1, 0)*(1-m)+V3(.55, .35, .55)*m); arm['dirw'] = ease((re-.02)*3.2)
        for x in 'LR': q['feet'][x] = a.foot(x, pos, th, *([x_*w for x_ in a.gait(d+.35, 1)[0][x][:2]]), pitch=max(a.gait(d+.35, 1)[0][x][2]*w, 0)+30*tip+min(0, a.gait(d+.35, 1)[0][x][2]*w), wide=.09)
        h = np.array(q['hips'], float); h[2] += .073*tip-.006; h[1] -= .035*tip; q['hips'] = h; s = np.array(q['spine'], float); s += [-7*tip, 9*tip, -10*tip]; q['spine'] = s
        ge = V3(1.38, -.42, 1.12); q['look'] = K(t, [(0, ge), (.35, ge), (.58, BALL_ROOF), (.80, BALL_ROOF), (.96, ge), (1.12, ge), (1.30, BALL_ROOF), (1.85, bc), (2.10, bc), (2.30, ge)]); q['lookw'] = .8
        l = q['arms']['L']; l['r'] = np.array(l['r'])+V3(.10, .04, .05)*tip; a.solve(q); f.finish(a, t, face_track(t, [(0, 'amuse', 1.), (.95, 'sourire', 1.), (1.28, 'curieux', .8), (1.7, 'sourire', 1.1)]), [.52, 1.2, 2.2], r)
        f.ball.location = bc if t < grab else a.hand['R'][0]*0+bc; f.ball.rotation_euler = (.4+.6*re*(t > grab), .5, .2)
        # la fille se tourne vers lui puis suit le ballon
        tn = ease((t-.25)/.45); gth = 82+(-55-82)*tn; je = V3(.75, -.45, 1.62); p = GIRL+V3(.10, .02, 0)*tn; gl = K(t, [(0, BALL_ROOF), (.25, BALL_ROOF), (.50, je), (1.0, je), (1.32, BALL_ROOF), (1.8, bc), (2.33, bc)]); ex = hold(t, 1.75, 9); hop = max(0, math.sin((t-1.78)*11))*ex*.03 if t > 1.78 else 0
        g = dict(pos=p, head=gth, hips=(.02*wob(t, 2, .5), 0, -.012+hop/G.k), spine=(-3-4*tn, 2*wob(t, 4, .5), 8*math.sin(math.pi*tn)), neck=(-3, 5*tn, 0), look=gl, lookw=.85*(1-.85*math.sin(math.pi*tn))); g['feet'] = {x: G.foot(x, p, gth, z=.03*math.sin(math.pi*min(1, max(0, (t-.25-(.18 if x == 'L' else 0))/.27)))+hop, pitch=20*hop/.03) for x in 'LR'}
        cl = ease((t-1.35)/.35); F = rot(Z, gth); g['arms'] = {x: dict(r=V3(.24, .06, -.90)+(V3(-.16, -.42, -.30)-V3(.24, .06, -.90))*cl, elbow=F@V3(sg*.8, .4, -.8), curl=25+25*cl) for x, sg in (('L', 1), ('R', -1))}; G.solve(g); f.finish(G, t, face_track(t, [(0, 'decue', 1.), (.48, 'curieux', 1.1), (1.30, 'curieux', 1.3), (1.68, 'surprise', .8), (1.95, 'joie', .9)]), [.40, 1.05], r)
        f.seller('P6', V3(3.0, 5.0, GZ), -75, t, r); f.walker('P3', V3(.95, 10.2, GZ), 0, 1.0, t, r); f.walker('P2', V3(-7.6, 9, GZ), 180, 1.1, t, r); f.drive('taxi1', (-1.95, 34-5.*t, 0), 0, 5*t); f.drive('taxi2', (-5.2, 4+6*t, 0), 180, 6*t); f.drive('voiture', (-6.35, 14, 0), 180, 0)
        u = ease(t/2.4); f.setcam(V3(.38, -4.35, 1.18)+V3(.12, .55, .05)*u, V3(1.02, -.35, 1.34)+V3(.05, 0, .06)*u, 40+2*u, V3(1.1, -.45, 1.3), 2.8, t)
    def S3b(f, t, r):
        f.show('Fille', 'P6', 'P3'); G = f.G; th = -48; p = GIRL+V3(.10, .02, 0); by = V3(.60, -.95, 1.62)+V3(0, 0, -.30)*ease(t/.7); g = dict(pos=p, head=th, hips=(0, 0, -.012+.012*ease((t-.1)/.25)), spine=(-6-3*ease((t-.08)/.2), 0, 0), neck=(-2, 4*ease(t/.6), 0), look=by, lookw=.8); F = rot(Z, th); g['feet'] = {x: G.foot(x, p, th) for x in 'LR'}; c = ease((t-.08)/.25)
        g['arms'] = {x: dict(r=V3(-.12, -.40, -.32+.16*c), elbow=F@V3(sg*.8, .4, -.8), curl=45-25*c, spread=5*c) for x, sg in (('L', 1), ('R', -1))}; G.solve(g); f.finish(G, t, face_track(t, [(0, 'curieux', 1.2), (.12, 'surprise', 1.15), (.52, 'joie', 1.1)], .16), [], r); f.ball.location = by+V3(-.15, .25, .12);
        f.seller('P6', V3(3.0, 5.0, GZ), -75, t, r); f.walker('P3', V3(.95, 7.6, GZ), 0, 1.0, t, r); f.drive('taxi1', (-1.95, 20-5*t, 0), 0, 5*t); f.drive('taxi2', (-5.2, 18+6*t, 0), 180, 6*t)
        e = G.eyepos(); f.setcam(e+V3(-.62, -1.28, .16)+V3(.05, .16, 0)*t/.7, e+V3(.0, 0, -.045), 60, e, 2.2, t, .003)
    def stand_j(f, t):
        for o in f.objs['Junior']: o.hide_render = True
    def kneel(f, t, fwd=0., lean=0., yaw=0., up=0.):
        a = f.J; th = 74+yaw; pos = V3(.70, -.36, GZ); F = rot(Z, th); k = a.k; q = dict(pos=pos, head=th, hips=(0, -.02-fwd*.5, -.455+up), pelvis=(4+lean*.4, 0, 0), spine=(6+lean, 0, 0)); q['feet'] = {'R': dict(p=pos+F@V3(-.11, .40, .115)*k, yaw=th, pitch=62, toe=-52, knee=F@V3(-.12, -1, -.5)), 'L': dict(p=pos+F@V3(.21, -.36, a.h['foot.L'][2]/k+a.sole/k)*k, yaw=th+22, pitch=0, knee=F@V3(.42, -1, .35))}; return q, F, pos, th
    def S4(f, t, r):
        """Remise du ballon, joie, étreinte : un seul plan qui se rapproche."""
        f.show('Junior', 'Fille', 'P6', 'P3', 'P2'); a, G = f.J, f.G; give = float(K(t, [(0, .55), (.55, 1), (.95, 1), (1.25, .15)])); hug = float(K(t, [(1.92, 0), (2.32, 1), (3.25, 1), (3.85, .55)])); lau = ease((t-2.35)/.3); sh = lau*math.sin(t*23)*(.6+.4*math.sin(t*3))
        q, F, jp, jth = f.kneel(t, .10*hug, 5*give*(1-hug)-3*hug+1.6*sh, 4*hug)
        # position de la fille : devant lui, puis dans ses bras
        far, near = V3(1.40, -.50, GZ), V3(1.045, -.52, GZ); st = float(K(t, [(0, 0), (1.80, 0), (2.20, 1), (3.25, 1), (3.7, .75)])); gp = far+(near-far)*st; gth = -72+float(K(t, [(1.85, 0), (2.25, -14)])); GF = rot(Z, gth)
        js = [1.18, 1.56]; TT = .30; z = 0; cr = 0
        for t0 in js:
            u = t-t0; 
            if 0 < u < TT: z = 4*.17*(u/TT)*(1-u/TT)
            cr += .06*float(K(u, [(-.14, 0), (-.05, 1), (.0, .1), (TT, .1), (TT+.05, .9), (TT+.17, 0)]))
        ball0 = V3(1.12, -.62, .98); take = .72; hold_c = None
        # bras de la fille
        gr = ease((t-.25)/.40); chest = gp+GF@V3(0, -.21, .74)+V3(0, 0, z-cr); high = gp+GF@V3(.0, -.10, 1.235)+V3(0, 0, z); back = gp+GF@V3(-.16, -.44, 1.02)
        bpos = K(t, [(0, ball0+V3(-.13, 0, .06)), (.55, ball0), (take+.05, ball0), (1.08, chest), (1.16, chest), (1.34, high), (1.80, high), (2.10, gp+GF@V3(-.30, -.22, 1.12)), (2.35, gp+GF@V3(-.27, -.30, 1.10))]) if t < 2.35 else gp+GF@V3(-.27, -.30, 1.10)
        lat = GF@V3(1, 0, 0); g = dict(pos=gp, head=gth, hips=(0, -.02*hug, (z-cr)/G.k-.010+.035*hug), pelvis=(6*hug, 0, 0), spine=(-3+9*hug-7*ease((t-1.2)/.2)*(1-hug), 0, 0)); wl = ease((t-1.80)/.12)*(1-ease((t-2.2)/.12))
        g['feet'] = {}
        for x, sg in (('L', 1), ('R', -1)): lf = min(1, z/.07); ph = max(0, math.sin((t-1.85)*17+(0 if sg > 0 else math.pi)))*wl; g['feet'][x] = G.foot(x, gp, gth, off=-.06*lf, z=z*(1.15 if sg > 0 else 1)+.05*ph, pitch=30*lf+20*ph+16*hug)
        hR = bpos-lat*.112; hL = bpos+lat*.112; nb = a.world(a.P['neck01']) if a.P_ok else jp+V3(0, 0, 1.0); aL = dict(w=hL, dir=unit(GF@V3(-.10, -.75, .55)), palm=-lat, elbow=GF@V3(1, .5, -.8), curl=22, spread=6); aR = dict(w=hR, dir=unit(GF@V3(.10, -.75, .55)), palm=lat, elbow=GF@V3(-1, .5, -.8), curl=22, spread=6)
        idle = 1-gr
        for A, sg in ((aL, 1), (aR, -1)): A['raise'] = 26*float(K(t, [(1.16, 0), (1.34, 1), (1.8, 1), (2.1, .3)])); r0 = gp+GF@V3(sg*.07, -.25, .76); A['w'] = A['w']+(r0-A['w'])*idle
        if hug > 0:   # bras gauche autour du cou de Junior, le droit garde le ballon
            hx = nb+F@V3(.02, .13, .05); aL['w'] = aL['w']+(hx-aL['w'])*hug; aL['dir'] = unit(aL['dir']*(1-hug)+(F@V3(-.75, .45, -.1))*hug); aL['palm'] = unit(aL['palm']*(1-hug)+(F@V3(0, -1, 0))*hug); aL['elbow'] = GF@V3(1, .2, .1); aL['curl'] = 26
        g['arms'] = {'L': aL, 'R': aR}; je = a.eyepos() if a.P_ok else jp+V3(0, 0, 1.2); camd = np.array(f.cam.location); g['look'] = K(t, [(0, ball0), (.70, ball0), (.90, je), (1.12, bpos), (1.30, bpos), (1.55, je), (1.85, je), (2.25, gp+V3(-.50, -1.2, 1.30)), (3.4, gp+V3(-.45, -1.2, 1.28)), (3.7, je)]); g['lookw'] = .75; g['neck'] = (0, -13*hug, 0); G.solve(g)
        f.finish(G, t, face_track(t, [(0, 'joie', .9), (.75, 'joie', 1.15), (1.15, 'rire', 1.), (1.72, 'joie', 1.1), (2.30, 'rire', .95), (3.05, 'joie', 1.)]), [.30, .98], r, extra=[(jp+F@V3(0, -.02, .50), jp+F@V3(0, -.04, .95), .15, .15), (jp+F@V3(.16, -.05, .48), jp+F@V3(.24, -.40, .50), .10, .085)])
        f.ball.location = bpos; f.ball.rotation_euler = (.9, .5+t*.4, .2)
        # bras de Junior : tend le ballon, puis entoure le dos
        gb = gp+GF@V3(0, .118, .80)+V3(0, 0, z); fr = F@V3(0, -1, 0); jl = F@V3(1, 0, 0); hold_ = 1-ease((t-take-.05)/.25); open_ = float(K(t, [(.95, 0), (1.35, .6), (1.85, 1), (2.2, 0)])); bp = bpos if t < take+.08 else ball0
        wR = bp-V3(0, 0, .118)-fr*.05; rest = jp+F@V3(-.20, -.30, .66); wide = jp+F@V3(-.42, -.36, .92); emb = gb+GF@V3(.10, .0, -.01); tr = rest+(wide-rest)*open_; tr = tr+(emb-tr)*hug; R = dict(w=wR*hold_+tr*(1-hold_), elbow=F@V3(-1, .5, -.6), curl=24); 
        dR = unit((fr+V3(0, 0, .12))*hold_+(1-hold_)*(1-hug)*(fr*.8+V3(0, 0, .1)-jl*.3*open_)+hug*(GF@V3(-.85, 0, .20))); pR = unit(V3(0, 0, 1)*hold_+(1-hold_)*(1-hug)*(jl*.7+V3(0, 0, .5*open_-.4))+hug*(GF@V3(0, -1, 0))); R['dir'], R['palm'] = dR, pR
        restL = jp+F@V3(.24, -.34, .60); wideL = jp+F@V3(.46, -.34, .92); embL = gb+GF@V3(-.10, .0, -.12); tl = restL+(wideL-restL)*open_; tl = tl+(embL-tl)*hug; Lh = dict(w=tl, elbow=F@V3(1, .4, -.7), curl=24, dir=unit((1-hug)*(fr-V3(0, 0, .15))+hug*(GF@V3(.85, 0, .15))), palm=unit((1-hug)*(-jl*.5*open_-V3(0, 0, 1-.6*open_))+hug*(GF@V3(0, -1, 0)))); q['arms'] = {'L': Lh, 'R': R}
        ge = G.eyepos(); q['look'] = K(t, [(0, ge), (1.9, ge), (2.35, jp+V3(.9, -1.6, 1.22)), (3.35, jp+V3(.9, -1.6, 1.25)), (3.7, ge)]); q['lookw'] = .62; q['neck'] = (-7*lau*hug+1.5*sh, 14*hug, 0); q['spine'] = np.array(q['spine'])+[0, 6*hug, 0]; a.solve(q); a.P_ok = True
        f.finish(a, t, face_track(t, [(0, 'sourire', 1.), (1.15, 'joie', .9), (1.9, 'sourire', 1.15), (2.32, 'rire', 1.1), (3.35, 'joie', .9)]), [.62, 1.5], r)
        f.seller('P6', V3(3.0, 5.0, GZ), -75, t, r); f.walker('P3', V3(.95, 14, GZ), 0, 1.0, t, r); f.walker('P2', V3(-7.6, 5, GZ), 180, 1.1, t, r); f.drive('taxi1', (-1.95, 30-5*t, 0), 0, 5*t); f.drive('taxi2', (-5.2, -2+6*t, 0), 180, 6*t); f.drive('voiture', (-6.35, 14, 0), 180, 0)
        u = float(K(t, [(0, 0), (1.7, .22), (3.0, 1), (4, 1.08)])); f.setcam(V3(.70, -3.55, 1.12)+V3(.22, 1.35, .10)*u, V3(1.06, -.40, .98)+V3(-.10, 0, .13)*u, 45+5*u, V3(1.0, -.52, 1.1), 2.8, t)
    def S5(f, t, r):
        """La fille file en courant vers nous, Junior la suit du regard, puis reprend son chemin."""
        f.show('Junior', 'Fille', 'P6', 'P3', 'P2'); a, G = f.J, f.G; d = 2.0*t+.25*t*t; th = 4; gp = V3(1.16, -1.25, GZ)+V3(.07*d, -d, 0); g = G.walkpose(gp, th, d+.2, 1., .75, stride=1.95, t=t); GF = rot(Z, th); bp = gp+GF@V3(-.05, -.27, .80)+V3(0, 0, .025*math.sin(t*16)); lat = GF@V3(1, 0, 0)
        for x, sg in (('L', 1), ('R', -1)): g['arms'][x] = dict(w=bp+lat*.112*sg, dir=unit(GF@V3(-.1*sg, -.8, .45)), palm=-lat*sg, elbow=GF@V3(sg, .6, -.6), curl=22, spread=6)
        g['look'] = K(t, [(0, V3(.7, -1.0, 1.55)), (.12, V3(.7, -1.0, 1.55)), (.45, gp+GF@V3(0, -4, 1.0))]); g['lookw'] = .7; G.solve(g); f.finish(G, t, expand(E['joie']), [], r); f.ball.location = bp; f.ball.rotation_euler = (.4, .5, .2)
        wk = max(0, t-.98); dist = .62*wk**1.55; jth = 14*(1-ease((t-.8)/.5))-10*ease((t-.8)/.5); jp = V3(.70, -1.05, GZ)+V3(-.05, -1, 0)*dist; q = a.walkpose(jp, jth, dist+.36, ease(wk/.35), t=t); ge = G.eyepos(); ge = ge if ge[1] > -3.9 else V3(1.75, -3.9, 1.1); fw = V3(-.1, -6, 1.52); m = ease((t-.95)/.40); q['look'] = ge+(fw-ge)*m; q['lookw'] = .62-.07*m; q['eyes'] = ge+(fw-ge)*ease((t-.90)/.2)
        wv = float(K(t, [(0, 0), (.28, 1), (.75, 1), (1.12, 0)])); JF = rot(Z, jth); s = math.sin(t*14); ar = q['arms']['R']; ar.update(mixw=(jp+JF@V3(-.40-.05*s, -.28, 1.42), wv), curl=22-14*wv)
        if wv > .02: ar['dir'] = unit(JF@V3(-.25-.35*s, -.05, 1)*wv+V3(0, 0, -1)*(1-wv)*.98+JF@V3(-.6, 0, 0)*wv*(1-wv)); ar['palm'] = unit(JF@V3(0, -1, 0)*wv+JF@V3(1, 0, 0)*(1-wv)); ar['elbow'] = JF@V3(-1, .3, -1); ar['spread'] = 6*wv; ar['dirw'] = ease((wv-.02)*1.6)
        n = np.array(q['neck'], float); n[1] += 6*hold(t, .2, 1.0, .3); q['neck'] = n; a.solve(q); f.finish(a, t, face_track(t, [(0, 'rire', .85), (.25, 'joie', 1.), (.95, 'sourire', 1.1), (1.45, 'sourire', 1.0)], .35), [.93], r)
        f.seller('P6', V3(3.0, 5.0, GZ), -75, t, r, 1); f.walker('P3', V3(.95, 9, GZ), 180, 1.0, t, r); f.walker('P2', V3(-7.6, 3, GZ), 180, 1.1, t, r); f.drive('taxi1', (-1.95, 36-5*t, 0), 0, 5*t); f.drive('taxi2', (-5.2, 6+6*t, 0), 180, 6*t); f.drive('voiture', (-6.35, 14, 0), 180, 0)
        u = ease(t/1.75); f.setcam(V3(.66, -4.75, 1.48)+V3(-.10, 1.05, .10)*u, V3(.92, -1.2, 1.24)+V3(-.25, 0, .40)*u, 42+26*u, a.eyepos(), 2.8, t, fill=20)
    def frame(f, i):
        """Prépare l'image i (0..449). Les dynamiques sont amorcées par un pré-calcul au début de chaque plan."""
        n, a, b = next(s for s in SHOTS if s[1] <= i < s[2]); fn = getattr(f, n)
        if f.shot != n or i != f.last+1:
            for A in f.A.values(): A.hp = None; A.sw[:] = 0; A.swv[:] = 0; A.P_ok = getattr(A, 'P_ok', False)
            for j in range(max(0, i-a-40), i-a): fn(j/FPS, j == max(0, i-a-40))
            if i == a: [fn(0., j == 0) for j in range(12)]
        fn((i-a)/FPS, False); f.shot = n; f.last = i; bpy.context.view_layer.update()

if __name__ == '__main__':
    a, b, st, w, spp, out = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]; os.makedirs(out, exist_ok=True); f = Film(); s = setup_cycles(w, w*16//9, spp)
    if os.environ.get('PG_FILS'): s.render.threads_mode = 'FIXED'; s.render.threads = int(os.environ['PG_FILS'])
    if w < 400: s.cycles.max_bounces = 2; s.cycles.use_denoising = True
    for i in range(a, b, st):
        p = f'{out}/{i:04d}.png'
        if os.path.exists(p) and w > 600: f.shot = None; continue
        t0 = time.time(); f.frame(i); t1 = time.time(); still(p+'.tmp.png'); os.replace(p+'.tmp.png', p); print(f'IMG {i} pose {t1-t0:.2f}s rendu {time.time()-t1:.1f}s', flush=True)
