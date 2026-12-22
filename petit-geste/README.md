# Le petit geste

Court-métrage d'animation 3D, 15 s, vertical 1080 × 1920, 30 i/s, H.264 + AAC.
Film final : `le-petit-geste.mp4`.

## Storyboard

| Plan | Temps | Images | Cadre et caméra | Action | Émotion |
|---|---|---|---|---|---|
| 1 | 0,0 à 3,0 s | 0-89 | Plan d'ensemble, travelling avant qui descend vers le kiosque | La rue s'anime : vendeuse, passants, taxi. La fillette saute trois fois vers son ballon | Vie, puis petite frustration |
| 2 | 3,0 à 6,0 s | 90-179 | Travelling latéral, plan taille qui se resserre | Junior traverse, tourne la tête, voit la fillette puis le ballon, sourit | Curiosité, amusement |
| 3a | 6,0 à 8,3 s | 180-249 | Plan large à deux, léger rapprochement | Il arrive, regarde le ballon puis la fillette, monte sur la pointe des pieds et attrape le ballon | Attente |
| 3b | 8,3 à 9,1 s | 250-271 | Gros plan sur la fillette | Elle ouvre grand les yeux | Surprise |
| 4 | 9,1 à 13,1 s | 272-391 | Un seul plan continu, poussée vers les visages | Genou à terre, il tend le ballon. Elle le prend, saute de joie, l'enlace. Il éclate de rire | Joie, tendresse |
| 5 | 13,1 à 15,0 s | 392-449 | Plan rapproché frontal, fondu au noir | Elle file avec son ballon, il la suit du regard, fait signe et repart | Chaleur |

## Fiches des personnages

**Junior, 25 ans.** 1,80 m, silhouette athlétique, peau chocolat, dreadlocks courtes et côtés ras, yeux bruns.
T-shirt vert olive, pantalon cargo beige, baskets blanches, montre noire au poignet gauche.
Jeu : gestes posés, regard qui précède la tête, sourire qui monte par étapes.

**La petite fille, 7 ans.** 1,13 m, deux couettes bouclées à élastiques roses, robe jaune ceinturée, sandales roses, ballon rouge à liseré blanc.
Jeu : tout le corps participe, expressions franches, bras très mobiles.

Chaque personnage est un modèle 3D unique réutilisé dans tous les plans : son apparence ne peut pas varier.

**Décor.** Rue commerçante imaginaire inspirée de Libreville : kiosque en bois et tôle, étals de fruits, parasols, taxis rouge et blanc, palmiers, manguiers, façades peintes. Les enseignes sont fictives.

## Stratégie technique

Choix de production : Blender, sans service de génération vidéo ni clé API.

| Étape | Fichier | Rôle |
|---|---|---|
| Personnages | `src/character.py`, `src/cast.py`, `src/build_cast.py` | Base anatomique MPFB (CC0), stylisation, peau, yeux, cheveux, costumes |
| Expressions | `src/expr.py` | Neuf expressions, de « déçue » à « rire » |
| Décor | `src/decor.py` | Rue, kiosque, véhicules, végétation, ciel, soleil |
| Animation | `src/anim.py` | Cinématique inverse, marche à appuis fixes, regard, inertie des cheveux, simulation de la jupe |
| Mise en scène | `src/film.py` | Jeu, caméra et figurants des cinq scènes |
| Contrôle | `src/verif.py` | Détection des à-coups |
| Son | `src/audio.py` | Musique, ambiance et bruitages entièrement synthétisés |
| Montage | `src/montage.sh` | Étalonnage, fondu, son, export |

La vidéo de référence n'a servi qu'à observer l'ambiance : soleil franc, couleurs vives, profondeur de champ, expressivité. Aucun personnage, marque, cadrage ni élément de scénario n'en est repris.

## Refaire le rendu

Python 3.13 et `pip install bpy==5.3.1 numpy scipy`. Cloner `makehumancommunity/mpfb2`, puis créer un dossier contenant un lien `mpfb` vers `src/mpfb`.

    export PG_WORK=/chemin/de/travail MPFB_EXT=/chemin/vers/dossier_du_lien
    python src/decor.py && python src/build_cast.py
    python src/film.py 0 450 1 1080 6 $PG_WORK/images   # reprend là où il s'est arrêté
    src/montage.sh

## Droits

Base humaine MPFB / MakeHuman : données sous licence CC0. Décor, costumes, animation, musique et sons : créés pour ce film, sans échantillon ni musique tierce.
