"""Contrôle de continuité : repère les à-coups (accélérations anormales) de la tête, des mains et des hanches."""
from film import *
a, b = int(sys.argv[1]), int(sys.argv[2]); f = Film(); H = {}
for i in range(a, b):
    f.frame(i); n = next(s for s in SHOTS if s[1] <= i < s[2])
    for A in (f.J, f.G):
        if f.objs[A.name][0].hide_render: continue
        for k, p in (('tete', A.eyepos()), ('mainG', A.hand['L'][3]), ('mainD', A.hand['R'][3]), ('hanche', A.world(A.P['root'])), ('piedG', A.world(A.P['foot.L'])), ('piedD', A.world(A.P['foot.R']))): H.setdefault((n[0], A.name, k), []).append((i, p.copy()))
for k, l in H.items():
    P = np.array([p for _, p in l]); 
    if len(P) < 4: continue
    ac = np.linalg.norm(P[2:]-2*P[1:-1]+P[:-2], axis=1)*100; w = [(l[j+1][0], round(float(ac[j]), 1)) for j in np.argsort(-ac)[:3] if ac[j] > 4]
    if w: print('ACC', *k, w)
print('FIN', a, b)
