"""Extrait l'avant-bras et la main droite du corps MakeHuman (CC0).

Source : paquet npm « ara3d-data » 1.4.0. Aucun code tiers n'est exécuté.
Usage : prep_main.py DOSSIER/ara3d-data/package/assets assets/main.npz
"""
import gzip
import json
import sys

import numpy as np

A, OUT = sys.argv[1:3]


def pack(p):
    b = gzip.decompress(open(f'{A}/{p}', 'rb').read())
    assert b[:4] == b'MHP1'
    n = int.from_bytes(b[4:8], 'little')
    h = json.loads(b[8:8 + n])
    base = 8 + n + (-(8 + n)) % 4
    ty = {'Uint32Array': 'u4', 'Uint16Array': 'u2', 'Uint8Array': 'u1',
          'Float32Array': 'f4', 'Int16Array': 'i2', 'Int32Array': 'i4'}
    return h['meta'], {a['name']: np.frombuffer(
        b, '<' + ty[a['type']], a['length'], base + a['offset'])
        for a in h['arrays']}


M, D = pack('base.pack')
if __name__ == '__main__' and OUT == '-':
    print({k: (v.dtype, v.shape) for k, v in D.items()})
    print({k: str(v)[:400] for k, v in M.items() if k != 'joints'})
    print([j for j in M['joints'] if '.R' in j and 'arm' in j or 'wrist.R' in j or 'finger' in j and '.R' in j])
    sys.exit()

pos = next(v for k, v in D.items() if k.lower() in ('pos', 'positions', 'verts', 'coords')).reshape(-1, 3).astype(float).copy()
for t in ('macrodetails_african-male-young',
          'macrodetails_universal-male-young-averagemuscle-averageweight'):
    m, d = pack(f'web/targets/{t}.pack')
    for lo, n, q in m['targets'].values():
        i = d['idx'][lo:lo + n].astype(int)
        for c, ax in enumerate('xyz'):
            v = (d[ax + 'lo'][lo:lo + n].astype('u2') | d[ax + 'hi'][lo:lo + n].astype('u2') << 8).astype('i2')
            pos[i, c] += v * q

noms = [b['name'] for b in M['bones']]
garde = [n for n in noms if n.endswith('.R') and n.startswith(
    ('lowerarm', 'wrist', 'metacarpal', 'finger'))]
idx = {noms.index(n): k for k, n in enumerate(garde)}
off, bone, val = D['wOff'], D['wBone'], D['wVal']
W = np.zeros((len(pos), len(garde)))
for v in range(len(pos)):
    for j in range(off[v], off[v + 1]):
        if int(bone[j]) in idx:
            W[v, idx[int(bone[j])]] = val[j]
F, U = D['faceVerts'].reshape(-1, 4).astype(int), D['faceUVs'].reshape(-1, 4).astype(int)
ok = (W.sum(1) > .5)[F].all(1) & (F < 13380).all(1)   # peau seule, sans gabarits
F, U = F[ok], U[ok]
vu, F = np.unique(F, return_inverse=True)
uu, U = np.unique(U, return_inverse=True)
F, U = F.reshape(-1, 4), U.reshape(-1, 4)
W = W[vu]
W /= W.sum(1, keepdims=True)
J = lambda n, e: pos[M['joints'][f'{n}____{e}']].mean(0)
tetes = np.array([J(n, 'head') for n in garde])
queues = np.array([J(n, 'tail') for n in garde])
parents = [garde.index(b['parent']) if b['parent'] in garde else -1
           for b in (M['bones'][noms.index(n)] for n in garde)]

# Repère : poignet à l'origine, avant-bras vers +Z, pouce vers +X, dos vers -Y
o = J('wrist.R', 'head')
z = J('lowerarm01.R', 'head') - o
z /= np.linalg.norm(z)
x = J('finger2-1.R', 'head') - J('finger5-1.R', 'head')
x -= z * (x @ z)
x /= np.linalg.norm(x)
R = np.array([x, np.cross(z, x), z])
P, tetes, queues = ((a - o) @ R.T for a in (pos[vu], tetes, queues))
uv = D['uvs'].reshape(-1, 2)[uu]
np.savez_compressed(OUT, P=P.astype('f4'), F=F.astype('i4'), U=U.astype('i4'),
                    uv=uv.astype('f4'), W=W.astype('f4'), tetes=tetes,
                    queues=queues, parents=parents, os=garde)
print(len(P), 'sommets', len(F), 'faces ; os :', garde)
print('étendue', P.min(0).round(2), P.max(0).round(2))
for h in (0, .1, .2, .3, .5, 1.):
    s = P[(abs(P[:, 2] - h) < .08)]
    print('coupe z', h, 'largeur', np.ptp(s[:, 0]).round(3), 'épaisseur', np.ptp(s[:, 1]).round(3), 'centre', ((s.max(0) + s.min(0)) / 2).round(3))
print('uv', uv.min(0), uv.max(0))
