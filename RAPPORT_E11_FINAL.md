# GTA BOMA – Végétation série 1 : livraison finale E11

Aucune intégration dans la ville principale, branche principale intacte. Rendu : Godot 4.7.2 Compatibility, **rastériseur logiciel llvmpipe** (aucun PC ni téléphone réel utilisé).

## 1. Ce qui a été testé, vérifié, ou reste à tester

**Testé réellement dans Godot (exécution du moteur, résultats exacts)**
- Sélecteur de profil : 56 contrôles, 0 échec (dont l'exclusion du jacaranda sur Android). Les 8 couples plateforme/qualité donnent le bon profil, le choix manuel est prioritaire, le changement de profil à chaud garde la position de l'arbre, la distance LOD et les ombres se règlent sans changer les textures.
- Ressources de chaque profil : la largeur réelle des textures lue dans Godot est 2048 (2K), 1024 (1K), 512 (LIGHT) pour les 6 profils (testé sur shrub_04 et shrub_02 ; les 7 arbres × 6 profils se chargent sans erreur au rendu).
- Compteurs de rendu Godot : draw calls, primitives, objets, mémoire vidéo/textures. Ces nombres ne dépendent pas de la vitesse du processeur.

**Vérifié par rendu logiciel (llvmpipe) : valable pour l'aspect, pas pour la performance**
- Vues face, profil, arrière, feuilles de près, distance moyenne, éloignée, transition LOD pour les 42 versions (294 vues) ; silhouettes mesurées par pixels.
- Temps CPU/GPU affichés dans les tests multi-instances : ce sont des temps de rendu logiciel. Ils ne représentent aucun PC ni téléphone. Aucun FPS n'est donné.

**À tester sur un vrai PC / vrai téléphone Android**
- FPS et temps GPU réels, chaleur, chargement.
- Mémoire réelle avec compression de textures (ETC2/ASTC sur Android, S3TC/BPTC sur PC) : les valeurs mesurées ici sont non compressées.
- Les profils Android, surtout jacaranda (LOD0 de 182 k triangles).
- Confort des transitions LOD en mouvement (je n'ai vérifié que des images fixes à la distance de transition).

## 2. Corrections visuelles
- **Jacaranda, feuilles anguleuses** : cause = feuilles agrandies jusqu'à ×4,3 pour compenser la suppression de feuilles. Correction : chaque feuille est simplifiée (21 → ~10 triangles) au lieu d'être grossie ; plafond d'agrandissement 1,5× (T0), 2× (T1), 3× (T2) ; T0 porté de 300 k à 1 M triangles. Les feuilles gardent leur taille d'origine en proche, la couronne est plus dense et les branches fines restent visibles.
- **LIGHT clairsemés** : les profils LIGHT affichent maintenant le palier dense jusqu'à 2,1 × la plus grande dimension de l'arbre (au lieu du palier réduit). Silhouette de face rapportée à PC 2K : tous ≥ 0,90 sauf jacaranda 0,63. Pachira et shrub_02 gardent leur original en proche (0,68 et 0,78 avant correction, 1,00 et 1,04 après).
- **Taille et proportions** : emprise mesurée sur les sommets réels (tableau ci-dessous). En proche (T0, T1) la plus grande dimension varie de 3 % au plus ; les petites dimensions varient davantage (pachira -10 % d'épaisseur, shrub_02 -5 % de hauteur, shrub_01 +23 % d'épaisseur soit 5 cm) ; aux paliers lointains (T2, T3) shrub_02 perd jusqu'à 18 % de hauteur et 33 % de profondeur, pachira 31 % d'épaisseur, jacaranda 9 % de profondeur. Ces écarts sont signalés dans les fiches, non corrigés (une tentative de conserver les pièces extrêmes a fait gonfler pachira à 19 k triangles au T3 sans gain visible ; elle est annulée).

| Arbre | Original (x/y/z m) | LOD0 (T0) | T1 | T2 | T3 |
|---|---|---|---|---|---|
| jacaranda_tree | 24.42/19.47/19.15 | 24.36/19.48/19.23 | 24.35/19.4/18.6 | 23.74/19.24/18.4 | 23.2/19.34/17.44 |
| searsia_burchellii | 8.36/3.25/5.05 | 8.35/3.29/5.1 | 8.28/3.34/5.11 | 8.27/3.25/5.12 | 8.34/3.09/5.03 |
| searsia_lucida | 4.78/2.34/2.84 | 4.8/2.35/2.81 | 4.79/2.31/2.82 | 4.74/2.29/2.79 | 4.78/2.3/2.84 |
| pachira_aquatica_01 | 6.87/1.9/1.0 | 6.87/1.9/1.0 | 6.73/1.79/0.9 | 6.64/1.79/0.96 | 6.69/1.63/0.69 |
| shrub_01 | 2.59/0.4/0.22 | 2.64/0.42/0.28 | 2.66/0.45/0.27 | 2.46/0.46/0.27 | 2.19/0.39/0.28 |
| shrub_02 | 6.05/1.7/2.29 | 6.05/1.7/2.29 | 6.05/1.61/2.31 | 5.73/1.45/2.26 | 5.53/1.4/1.53 |
| shrub_04 | 0.58/0.22/0.15 | 0.58/0.22/0.15 | 0.58/0.22/0.15 | 0.59/0.21/0.16 | 0.55/0.2/0.15 |
- **Textures et matériaux en gros plan** : fond noir des atlas corrigé (jacaranda, burchellii, lucida) ; plus de contours noirs en gros plan ; matériaux identiques fusionnés.
- **Transitions LOD** : fondu par distance (12 % de marge) ; à la distance de transition, pas de saut visible sur les images fixes.

## 3. Les six profils
| Profil | Textures | Paliers de géométrie | Ombres |
|---|---|---|---|
| PC_2K | 2K | T0 / T1 / T2 | LOD0 et LOD1 |
| PC_1K | 1K | T0 / T1 / T2 | LOD0 et LOD1 |
| PC_LIGHT | 512 | T1 / T2 / T3 | LOD0 |
| ANDROID_2K | 2K | T1 / T2 / T3 | LOD0 |
| ANDROID_1K | 1K | T1 / T2 / T3 | LOD0 |
| ANDROID_LIGHT | 512 | T1 / T2 / T3 | aucune |

Pachira et shrub_02 : l'original (T0) remplace T1 en LOD0 sur Android 2K/1K et sur les deux profils LIGHT. Géométrie et textures sont partagées entre profils (aucun fichier dupliqué).

**Sélecteur** : `VEGETATION/veg_profils.gd` + `veg_profils.json`. `VegProfils.definir_qualite("Élevé")` choisit le profil automatiquement ; `definir_profil_manuel("PC_1K")` le force ; `instancier(id)` crée l'arbre ; `rafraichir(get_tree())` remplace tous les arbres à chaud. **Exclusion** : `veg_profils.json` contient une liste `exclusions` ; le jacaranda est interdit dans ANDROID_2K / ANDROID_1K / ANDROID_LIGHT tant qu'il n'est pas validé sur appareil (`instancier` renvoie `null`, `autorise()` et `arbres_autorises()` permettent de le savoir, `rafraichir` retire l'arbre en cas de bascule vers Android). Correspondance : PC Ultra/Élevé → PC 2K, Moyen → PC 1K, Faible → PC LIGHT ; Android Ultra → 2K, Élevé/Moyen → 1K, Faible → LIGHT.

## 4. Synthèse par arbre (triangles réels lus dans les glTF)
| Arbre | Original (tris) | PC 2K LOD0/1/2 | Android 1K LOD0/1/2 | Android LIGHT LOD0/1/2 | Draw calls proche PC / Android | Décision |
|---|---|---|---|---|---|---|
| jacaranda_tree | 3 863 832 | 997 830 / 182 111 / 56 585 | 182 111 / 56 585 / 14 314 | 182 111 / 56 585 / 14 314 | 4 / 4 | ACCEPTÉ PC UNIQUEMENT |
| searsia_burchellii | 616 336 | 147 916 / 59 797 / 25 230 | 59 797 / 25 230 / 9 340 | 59 797 / 25 230 / 9 340 | 10 / 2 | ACCEPTÉ PC + ANDROID |
| searsia_lucida | 377 192 | 119 904 / 50 096 / 20 321 | 50 096 / 20 321 / 7 432 | 50 096 / 20 321 / 7 432 | 22 / 2 | ACCEPTÉ PC + ANDROID |
| pachira_aquatica_01 | 76 914 | 76 914 / 38 484 / 20 559 | 76 914 / 20 559 / 8 967 | 76 914 / 20 559 / 8 967 | 9 / 9 | ACCEPTÉ PC + ANDROID |
| shrub_01 | 156 012 | 52 146 / 19 843 / 9 599 | 19 843 / 9 599 / 3 069 | 19 843 / 9 599 / 3 069 | 2 / 2 | ACCEPTÉ PC + ANDROID |
| shrub_02 | 27 254 | 27 254 / 13 302 / 7 000 | 27 254 / 7 000 / 2 262 | 27 254 / 7 000 / 2 262 | 5 / 5 | ACCEPTÉ PC + ANDROID |
| shrub_04 | 27 327 | 27 327 / 12 267 / 5 279 | 12 267 / 5 279 / 1 529 | 12 267 / 5 279 / 1 529 | 2 / 2 | ACCEPTÉ PC + ANDROID |

Silhouette de face rapportée à PC 2K (1,00 = identique) :

| Arbre | PC_2K | PC_1K | PC_LIGHT | ANDROID_2K | ANDROID_1K | ANDROID_LIGHT |
|---|---|---|---|---|---|---|
| jacaranda_tree | 1.0 | 1.0 | 0.631 | 0.522 | 0.522 | 0.631 |
| searsia_burchellii | 1.0 | 1.0 | 1.114 | 1.016 | 1.016 | 1.114 |
| searsia_lucida | 1.0 | 1.0 | 1.074 | 0.916 | 0.916 | 1.074 |
| pachira_aquatica_01 | 1.0 | 0.999 | 1.003 | 1.0 | 0.999 | 1.003 |
| shrub_01 | 1.0 | 1.0 | 0.909 | 0.909 | 0.909 | 0.909 |
| shrub_02 | 1.0 | 1.0 | 1.038 | 1.0 | 1.0 | 1.038 |
| shrub_04 | 1.0 | 1.001 | 0.941 | 0.941 | 0.941 | 0.941 |

Seuil retenu : une version Android sous 0,70 est « À CORRIGER ». Aucune version ne passe sous ce seuil sauf le jacaranda Android (0,52 en 2K/1K, 0,63 en LIGHT), classé « à tester sur appareil ».

## 5. Tests multi-instances
Scène `VEGETATION/tests/test_multi_instances.tscn` (indépendante de la ville) : grille de N arbres espacés de 14 m avec décalage aléatoire, caméra au sol, soleil avec ombres. Les « primitives » incluent les passes d'ombre. Les temps sont ceux de llvmpipe, **pas des performances réelles**.

Espèces mélangées (7 espèces), PC :

| Profil | N | Draw calls | Primitives (avec ombres) | Mémoire vidéo (Mo) | Temps CPU rendu (ms)* |
|---|---|---|---|---|---|
| PC_2K | 1 | 17 | 3 720 010 | 249.3 | 223 |
| PC_2K | 10 | 74 | 6 129 837 | 618.8 | 628 |
| PC_2K | 100 | 318 | 18 086 163 | 618.8 | 1705 |
| PC_2K | 500 | 958 | 21 881 029 | 618.8 | 2720 |
| PC_1K | 1 | 17 | 3 720 010 | 141.3 | 244 |
| PC_1K | 10 | 74 | 6 129 837 | 258.8 | 623 |
| PC_1K | 100 | 318 | 18 086 163 | 258.8 | 1550 |
| PC_1K | 500 | 958 | 21 881 029 | 258.8 | 2369 |
| PC_LIGHT | 1 | 17 | 728 454 | 36.7 | 114 |
| PC_LIGHT | 10 | 29 | 805 859 | 72.2 | 128 |
| PC_LIGHT | 100 | 164 | 1 607 559 | 72.2 | 295 |
| PC_LIGHT | 500 | 666 | 3 023 233 | 72.2 | 407 |

Espèces mélangées, Android :

| Profil | N | Draw calls | Primitives (avec ombres) | Mémoire vidéo (Mo) | Temps CPU rendu (ms)* |
|---|---|---|---|---|---|
| ANDROID_2K | 1 | 17 | 728 454 | 171.7 | 123 |
| ANDROID_2K | 10 | 42 | 1 255 455 | 524.9 | 212 |
| ANDROID_2K | 100 | 200 | 2 878 696 | 524.9 | 415 |
| ANDROID_2K | 500 | 700 | 3 809 047 | 524.9 | 603 |
| ANDROID_1K | 1 | 17 | 728 454 | 63.7 | 140 |
| ANDROID_1K | 10 | 42 | 1 255 455 | 164.9 | 224 |
| ANDROID_1K | 100 | 200 | 2 878 696 | 164.9 | 404 |
| ANDROID_1K | 500 | 700 | 3 809 047 | 164.9 | 642 |
| ANDROID_LIGHT | 1 | 8 | 182 121 | 36.7 | 83 |
| ANDROID_LIGHT | 10 | 20 | 259 526 | 72.2 | 147 |
| ANDROID_LIGHT | 100 | 146 | 788 769 | 72.2 | 245 |
| ANDROID_LIGHT | 500 | 639 | 1 726 528 | 72.2 | 398 |

Jacaranda seul (cas le plus lourd) :

| Profil | N | Draw calls | Primitives (avec ombres) | Mémoire vidéo (Mo) | Temps CPU rendu (ms)* |
|---|---|---|---|---|---|
| PC_2K | 1 | 17 | 3 720 010 | 249.3 | 261 |
| PC_2K | 10 | 131 | 25 653 164 | 249.3 | 2678 |
| PC_2K | 100 | 1169 | 103 807 591 | 249.3 | 9919 |
| PC_2K | 500 | 3419 | 141 019 344 | 249.3 | 13029 |
| ANDROID_1K | 1 | 17 | 728 454 | 63.7 | 125 |
| ANDROID_1K | 10 | 119 | 5 326 408 | 63.7 | 617 |
| ANDROID_1K | 100 | 629 | 18 401 360 | 63.7 | 2055 |
| ANDROID_1K | 500 | 1895 | 22 866 580 | 63.7 | 2688 |

\* temps CPU de rendu logiciel, uniquement comparatif entre profils.

Lecture : à 500 arbres mélangés, PC 2K = 958 draw calls et 21,881,029 primitives ; Android LIGHT = 639 draw calls et 1,726,528 primitives. 500 jacarandas seuls (test de stress) = 3419 draw calls et 141,019,344 primitives en PC 2K, 1895 et 22,866,580 en Android 1K. Ce dernier cas montre que le jacaranda doit rester un arbre rare ou lointain, surtout sur mobile.

## 6. Coût et problèmes restants, espèce par espèce
### jacaranda_tree — ACCEPTÉ PC UNIQUEMENT
- Facteur principal : Triangles de feuillage : 2,40 M sur 3,86 M (62 %), 116 084 petites feuilles de ~21 triangles
- Second facteur : Triangles de bois : 1,46 M (dont 1,23 M de petites branches), puis textures 2K (150 Mo non compressés mesurés)
- Corrections : Feuilles simplifiées une à une (21 → ~10 triangles) au lieu d'être agrandies ; plafond d'agrandissement 1,5× en proche ; T0 porté à 1 M triangles ; fond noir de l'atlas corrigé.
- Problèmes restants : Au LOD3 la profondeur tombe à 17,4 m contre 19,2 m (-9 %). Android 2K/1K : LOD0 de 182 k triangles et silhouette de face à 0,52 de PC 2K, non validable sans appareil ; un seul jacaranda PC 2K proche = 3,7 M primitives avec ombres.

### searsia_burchellii — ACCEPTÉ PC + ANDROID
- Facteur principal : Triangles : 616 k répartis sur 9 surfaces, dont 61 812 feuilles de 2 triangles
- Second facteur : Draw calls : 9 surfaces d'origine (10 draw calls en PC T0, 2 dès T1)
- Corrections : Fusion des matériaux identiques ; fond noir de l'atlas corrigé ; plafond d'agrandissement 2× en T1.
- Problèmes restants : Aucun défaut visuel relevé ; LIGHT à 1,11 de la surface de PC 2K en vue de face (feuilles de T1 un peu plus grandes).

### searsia_lucida — ACCEPTÉ PC + ANDROID
- Facteur principal : Triangles : 377 k
- Second facteur : Draw calls : 21 surfaces d'origine (22 draw calls en PC T0, 2 dès T1)
- Corrections : Fusion des matériaux ; fond noir de l'atlas corrigé.
- Problèmes restants : PC T0 garde 22 draw calls (structure d'origine conservée) ; Android 1K à 0,92 de silhouette.

### pachira_aquatica_01 — ACCEPTÉ PC + ANDROID
- Facteur principal : Textures : 102 Mo mesurés en 2K pour un modèle de seulement 76 914 triangles
- Second facteur : Draw calls : 8 surfaces d'origine (9 en PC/Android 2K-1K, 3 dès T2)
- Corrections : LOD0 des versions Android et LIGHT = original (déjà léger) ; T1/T2/T3 fusionnés.
- Problèmes restants : Aucun défaut visuel relevé ; au LOD3 (T3) l'épaisseur tombe à 0,69 m contre 1,00 m (-31 %) et la hauteur à 1,63 m contre 1,90 m (-14 %) : feuilles peu nombreuses, la silhouette change vite avec la distance.

### shrub_01 — ACCEPTÉ PC + ANDROID
- Facteur principal : Triangles : 156 k sur une seule surface (1 736 pièces de ~72 triangles)
- Second facteur : Textures 2K : 54 Mo mesurés pour un petit arbuste
- Corrections : Réduction par paliers ; plafonds d'agrandissement par palier.
- Problèmes restants : Android 1K à 0,91 de silhouette ; aucun défaut visuel relevé.

### shrub_02 — ACCEPTÉ PC + ANDROID
- Facteur principal : Textures 2K : 54 Mo mesurés pour un modèle de 27 254 triangles
- Second facteur : Draw calls : 5 surfaces
- Corrections : LOD0 des versions Android et LIGHT = original (déjà léger).
- Problèmes restants : Aucun défaut visuel relevé en proche ; aux LOD2/3 la hauteur passe de 1,70 m à 1,45 m puis 1,40 m (-15 % / -18 %) et la profondeur à 1,53 m au LOD3 (-33 %) : les pièces les plus hautes sont retirées par la sélection.

### shrub_04 — ACCEPTÉ PC + ANDROID
- Facteur principal : Textures 2K : 54 Mo mesurés pour un modèle de 27 327 triangles
- Second facteur : Triangles : 27 k, 2 surfaces
- Corrections : Réduction par paliers ; plafonds d'agrandissement par palier.
- Problèmes restants : Silhouette ≥ 0,94 sur toutes les versions ; aucun défaut visuel relevé.

## 7. Stockage
Espace libre mesuré avant chaque lot : 350 Mo environ. Chaque test est importé dans un projet temporaire qui ne contient que les ressources du profil testé ; le cache d'import (jusqu'à 170 Mo) est supprimé après chaque lot. Seuls mes fichiers temporaires ont été supprimés (caches d'import, fichiers `.import`, glTF devenus inutiles). Aucun original, ni E10, ni source supprimé. Les textures ne sont pas dupliquées (une résolution par dossier partagé).

## 8. Limites
- Aucun appareil Android, pas de Blender, pas de FPS.
- Les textures 2K des mêmes modèles ont été téléchargées (la série 1 n'avait que du 1K) ; les 512 sont réduites depuis les 1K.
- Les originaux E10 de la planche ont une caméra légèrement différente de celle d'E11.
- Rien n'est poussé sur GitHub : transfert par lots de fichiers ZIP.
