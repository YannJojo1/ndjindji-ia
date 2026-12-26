"""Voix off clonée (Chatterbox multilingue, CPU).
Usage : voix_off.py ECHANTILLON.wav DOSSIER_SORTIE [nb_prises]
"""
import os
import sys

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")  # hôte Xet non autorisé ici
import torch
import torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS

LIGNES = [
    ('S1a', "Certaines forces ne se racontent pas."),
    ('S1b', "Elles se ressentent."),
    ('S2', "L'élégance est une signature. La force, une attitude."),
    ('S3a', "Pensé dans le détail."),
    ('S3b', "Forgé dans l'exigence."),
    ('S3c', "Conçu pour traverser le temps."),
    ('S4a', "Parce que le véritable style ne cherche pas à impressionner."),
    ('S4b', "Il laisse une empreinte."),
    ('S5a', "Fred."),
    ('S5b', "The Art of Force."),      # prononcé avec le modèle anglais
]
ref, out = sys.argv[1], sys.argv[2]
prises = int(sys.argv[3]) if len(sys.argv) > 3 else 2
os.makedirs(out, exist_ok=True)
torch.set_num_threads(4)
m = ChatterboxMultilingualTTS.from_pretrained(device='cpu')
m.prepare_conditionals(ref, exaggeration=.5)
for p in range(prises):
    for nom, txt in LIGNES:
        f = f'{out}/{nom}_p{p + 1}.wav'
        if os.path.exists(f):
            continue
        torch.manual_seed(100 + p)
        w = m.generate(txt, language_id='en' if nom == 'S5b' else 'fr', exaggeration=.5, cfg_weight=.5,
                       temperature=.7)
        ta.save(f, w.cpu(), m.sr)
        print(f, round(w.shape[-1] / m.sr, 2), 's', flush=True)
