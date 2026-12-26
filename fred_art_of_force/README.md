# THE ART OF FORCE – film portfolio, 45 s, 9:16, 25 i/s

Projet personnel non commandé, sans lien avec la maison FRED. La marque, le
logo et les photos de référence appartiennent à leurs propriétaires : ils ne
sont pas versés dans ce dépôt.

## État

| Phase | État |
|---|---|
| 1. Analyse, 2. Storyboard | validées |
| 3. Bracelet, matériaux, éclairage d'essai | faits, à valider |
| 4. Décors, animation, rendu | à faire |
| 5. Montage, musique, After Effects | à faire (voix en cours) |
| 6. Contrôle qualité, exports | à faire |

## Exécution

Testé avec `bpy` 5.3.1 sous Python 3.13 (Linux, sans carte graphique).

    pip install bpy==5.3.1 scipy
    cd 02_blender
    python test_fidelite.py fidelite.png 100 64   # même cadrage que la photo
    python lookdev.py packshot packshot.png 100 96
    python lookdev.py macro macro.png 100 96

Voix (Python 3.11, environnement séparé) :

    pip install chatterbox-tts "setuptools<81"
    python 04_audio/voix_off.py echantillon.wav prises 2
    04_audio/mix_voix.sh prises voix_45s.wav 1

## Limites connues

- L'arrière du fermoir et les poinçons ne sont pas modélisés, faute de photo.
- Proportions relevées sur une seule photo ; aucune cote réelle.
