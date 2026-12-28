# DJOROBITÉ – Street Icon

Maquette animée 9:16, 46,8 s (24 mesures à environ 123 BPM), 30 images/s.

- `lib.py` : matières, lettres, lumières, caméra (Blender `bpy` 5.3, Cycles).
- `an3d.py` : les plans animés. Usage : `python3 an3d.py <plan> <% de 1080x1920> <échantillons>`.
- `cuts.py` : minutage des plans. `mix.py` : effets sonores et mixage. `fin.py` : étalonnage, compteur, signature.
- `all.sh` : calcul de tous les plans. Il appelle `an_m.py`, copie allégée de `an3d.py` (5 rebonds, débruitage rapide).

À fournir : `a.wav` (son de l'enregistrement ; l'extrait commence à 19,76 s) et les polices Archivo et JetBrains Mono dans `v/f/`.
Les chemins pointent vers le dossier de travail temporaire et sont à adapter. Ni le morceau ni les vidéos ne sont dans le dépôt.
