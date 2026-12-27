# THE ART OF FORCE – film portfolio, 45 s, 9:16, 25 i/s

Projet personnel non commandé, sans lien avec la maison FRED. La marque, le
logo et les photos de référence appartiennent à leurs propriétaires : ils ne
sont pas versés dans ce dépôt.

## État

| Phase | État |
|---|---|
| 1. Analyse, 2. Storyboard | validées |
| 3. Bracelet, matériaux, éclairage | validés |
| 4. Décors, animation | faits ; rendu final 1080 x 1920 terminé (1 025 images) |
| 5. Montage, musique, voix | film monté avec `06_montage/montage.py` ; script After Effects écrit, **non testé** |
| 6. Contrôle qualité, exports | faits : 45,0 s, 1 125 images, 4 versions |

## Exécution

Testé avec `bpy` 5.3.1 sous Python 3.13 (Linux, sans carte graphique).

    pip install bpy==5.3.1 scipy
    cd 02_blender
    python test_fidelite.py fidelite.png 100 64   # même cadrage que la photo
    python lookdev.py packshot packshot.png 100 96
    python lookdev.py macro macro.png 100 96

Film complet (reprise automatique : relancer la même commande) :

    python film.py tous images --pct 33 --spp 12 --pas 2   # animatique
    python film.py tous images_hd --pct 100 --spp 24       # final 1080 x 1920
    # P10 (tissu en gros plan) : à rendre avec --spp 64
    python film.py tous images_4k --pct 200 --spp 96 --gpu # 4K, non testé

Musique puis montage (depuis ce dossier) :

    python 04_audio/musique.py audio
    python 06_montage/montage.py --images images_hd --audio audio --voix voix_45s.wav \
        --logo logo.jpg --police jost300.ttf --sortie film.mp4
    python 06_montage/versions.py film.mp4 jost300.ttf livraison   # 4 versions

Police : Jost Light (licence OFL). After Effects : Fichier > Scripts >
`05_ae/build_project.jsx`, puis choisir le dossier du projet.

Voix (Python 3.11, environnement séparé) :

    pip install chatterbox-tts "setuptools<81"
    python 04_audio/voix_off.py echantillon.wav prises 2
    04_audio/mix_voix.sh prises voix_45s.wav 1

Réécouter chaque prise : la synthèse peut ajouter une syllabe parasite dans un
silence. Celle de 18,3 s a été coupée ainsi :

    ffmpeg -i voix_45s.wav -af "volume=0:enable='between(t,18.22,19.45)'" voix_nette.wav

## Limites connues

- L'arrière du fermoir et les poinçons ne sont pas modélisés, faute de photo.
- La version 4K, l'option `--gpu` et le script After Effects n'ont pas été testés.
- Proportions relevées sur une seule photo ; aucune cote réelle.

Main et avant-bras : maillage et texture MakeHuman, licence CC0 (paquet npm
`ara3d-data`), préparés par `02_blender/prep_main.py`.
