# E11c — Mission corrective : lucida Android, shrub_02 T2/T3, pachira T3

**Environnement : Godot 4.7.2 (Compatibility) en rendu LOGICIEL (llvmpipe) + calculs géométriques (Python). Rien testé sur PC ni téléphone réel : aucun FPS, aucune fluidité annoncés.**
Base : commit `3b1410b` ; sauvegardes `backup-avant-lod-demo` (`9825d0e`). Originaux, E10, `main` non touchés. Les 42 modèles n'ont PAS été refaits : seuls 5 paliers ont été régénérés (lucida T2/T3, shrub_02 T2/T3, pachira T3) ; T0/T1 de tous les arbres et les 4 autres arbres sont **identiques octet pour octet** (MD5 vérifiés). Textures inchangées (aucune augmentation).

## 1. Diagnostics (causes réelles)
1. **Lucida** — le budget de triangles est réparti à 65 % sur le bois fin (≈ 247 k de 377 k triangles d'origine, pièces de ~4 triangles) ; avec l'exposant bois 0,8, à T2 le bois prenait ≈ 78 % des 20 k triangles et les feuilles ≈ 17 % (λ feuilles = 0,032 → 3 % des feuilles). Le tirage était aléatoire (amas et trous). La couverture projetée à T2 valait 0,56–0,67 de l'original, à T3 0,27–0,34.
2. **Shrub_02** — 4 plantes ; ~450 petites pièces (28–38 triangles) ; les pièces qui définissent hauteur/profondeur sont uniques ; avec λ = 0,22 (T2) / 0,09 (T3) le tirage aléatoire les perd (hauteur 85/82 %, profondeur T3 67 %). Ce n'est pas un défaut de transition.
3. **Pachira T3** — feuilles = 56 k des 77 k triangles, en grappes de 370–519 triangles ; λ = 0,067 ne garde que ~7 grappes par plante au hasard → profondeur 69–70 %, hauteur 86 %. L'ancienne tentative (garde d'emprise sur toute pièce) gonflait T3 à 19 k triangles car elle gardait des pièces énormes : non répétée.
4. **« Primitives ÷2 au-delà de ~2 m »** — **cause trouvée : ce n'est pas notre LOD.** Godot génère un LOD de maillage automatique à l'import (`meshes/generate_lods=true`) et l'applique selon la taille à l'écran. Test isolé (shrub_04 ANDROID_1K T1, sans notre système) : `generate_lods=true` → 12 267 primitives à 0,8 m puis 6 133 dès 1,2 m ; `generate_lods=false` → 12 267 constant jusqu'à 9 m. Les passes d'ombre ajoutent le même nombre (12 266 avec ombre, 2 passes). Notre système LOD (distances, fondu, paliers) fonctionne comme configuré : **non modifié**. Conséquence à connaître : les « primitives » mesurées dans ce projet incluent ce LOD Godot ; le désactiver doublerait les triangles lointains (non fait, à décider après test sur appareil).

## 2. Corrections effectuées (outils/paliers.py, options par palier — `OPT`)
- **Lucida T2/T3** : exposant bois 2,0 (le bois fin cède du budget aux feuilles) + sélection stratifiée (ordre de Morton) ; triangles égaux (cible inchangée). λ feuilles 0,032 → 0,125 (T2), 0,009 → 0,049 (T3).
- **Shrub_02 T2/T3** : sélection stratifiée + conservation de la pièce d'emprise de chaque plante (≤ 60 triangles) ; T3 : budget net réduit à 1 500 pour absorber ces pièces → **2 076 triangles (avant 2 262)**.
- **Pachira T3** : décimation quadrique des feuilles à 70 % (370 → ~110 triangles/grappe, plus de grappes gardées), bois exposant 1,0/0,7, stratification, conservation des pièces d'emprise ≤ 120 triangles ; budget net 4 200 → **5 197 triangles (avant 8 967)**.

## 3. Avant → après (mesures géométriques sur les fichiers, 3 vues orthographiques, référence = original)
| palier | triangles | sommets | dimensions serrées (% original) | couverture face/côté/dessus | .bin Mo |
|---|---|---|---|---|---|
| searsia_lucida T2 | 20321 → 20054 | 24676 → 25845 | [99, 98, 98] → [99, 99, 100] | 0.562/0.668/0.663 → 0.807/0.887/0.931 | 1.03 → 1.07 |
| searsia_lucida T3 | 7432 → 7004 | 8742 → 9142 | [100, 98, 100] → [99, 98, 99] | 0.269/0.338/0.332 → 0.625/0.737/0.782 | 0.37 → 0.38 |
| shrub_02 T2 | 7000 → 6828 | 4702 → 4732 | [95, 85, 99] → [100, 101, 102] | 0.358/0.401/0.356 → 0.383/0.45/0.401 | 0.23 → 0.23 |
| shrub_02 T3 | 2262 → 2076 | 1640 → 1536 | [91, 82, 67] → [100, 101, 102] | 0.171/0.204/0.164 → 0.151/0.209/0.178 | 0.08 → 0.07 |
| pachira_aquatica_01 T3 | 8967 → 5197 | 5554 → 3391 | [97, 86, 70] → [99, 100, 99] | 0.217/0.264/0.203 → 0.301/0.364/0.338 | 0.29 → 0.17 |

## 4. Tests LOD en mouvement (Godot, rendu logiciel) — 9 combinaisons (3 arbres × PC_2K, ANDROID_1K, ANDROID_LIGHT)
Réussis (9/9) : 0 disparition soudaine, scintillement ≤ 0,02 %, écart aller/retour 0,0 %, rotation stable, transitions aux mêmes distances que la configuration (distances non modifiées). Même méthode que `VALIDATION_LOD_DEMO`.
Comparaison avant → après (rapports LOD1 et LOD2 par rapport à LOD0 : largeur, hauteur, aire apparente ; aire moyenne de l'orbite à ~27 m ; triangles par LOD) :
| arbre | profil | zones relatives [LOD1, LOD2] | aire orbite 27 m | triangles par LOD |
|---|---|---|---|---|
| searsia_lucida | PC_2K | [[0.93, 0.92, 0.9], [0.9, 0.83, 0.64]] → [[0.93, 0.92, 0.9], [0.91, 0.88, 1.05]] | 619 → 619 | [119904, 50096, 20321] → [119904, 50096, 20054] |
| shrub_02 | PC_2K | [[0.96, 0.8, 0.61], [0.84, 0.65, 0.29]] → [[0.96, 0.8, 0.61], [0.9, 0.69, 0.31]] | 53 → 53 | [27254, 13302, 7000] → [27254, 13302, 6828] |
| pachira_aquatica_01 | PC_2K | [[0.98, 0.94, 0.65], [0.9, 0.91, 0.36]] → [[0.98, 0.94, 0.65], [0.9, 0.91, 0.36]] | 83 → 83 | [76914, 38484, 20559] → [76914, 38484, 20559] |
| searsia_lucida | ANDROID_1K | [[0.97, 0.88, 0.67], [0.95, 0.75, 0.28]] → [[0.98, 0.93, 1.1], [0.95, 0.88, 0.98]] | 398 → 633 | [50096, 20321, 7432] → [50096, 20054, 7004] |
| shrub_02 | ANDROID_1K | [[0.93, 0.72, 0.32], [0.75, 0.56, 0.12]] → [[0.96, 0.82, 0.32], [0.89, 0.68, 0.14]] | 26 → 27 | [27254, 7000, 2262] → [27254, 6828, 2076] |
| pachira_aquatica_01 | ANDROID_1K | [[0.93, 0.94, 0.38], [0.96, 0.84, 0.16]] → [[0.93, 0.94, 0.38], [0.92, 0.88, 0.28]] | 46 → 46 | [76914, 20559, 8967] → [76914, 20559, 5197] |
| searsia_lucida | ANDROID_LIGHT | [[0.95, 0.91, 0.65], [0.93, 0.8, 0.25]] → [[0.97, 0.95, 1.07], [0.93, 0.9, 0.84]] | 958 → 1506 | [50096, 20321, 7432] → [50096, 20054, 7004] |
| shrub_02 | ANDROID_LIGHT | [[0.93, 0.73, 0.32], [0.85, 0.59, 0.15]] → [[0.95, 0.83, 0.32], [0.92, 0.66, 0.12]] | 65 → 67 | [27254, 7000, 2262] → [27254, 6828, 2076] |
| pachira_aquatica_01 | ANDROID_LIGHT | [[0.93, 0.92, 0.42], [0.96, 0.83, 0.19]] → [[0.93, 0.92, 0.42], [0.92, 0.9, 0.3]] | 116 → 116 | [76914, 20559, 8967] → [76914, 20559, 5197] |
- **Lucida ANDROID_1K à 27 m : aire apparente 398 → 633 px, soit la parité avec PC_2K (619)** ; ANDROID_LIGHT 958 → 1 506. PC_2K inchangé jusqu'à LOD1 (T0/T1 identiques), LOD2 aire 0,64 → 1,05 de LOD0.
- Shrub_02 / pachira : hauteur apparente à distance en hausse (shrub_02 LOD2 0,56 → 0,68 ; pachira LOD2 0,84 → 0,88 sur Android).

## 5. Coûts rendus (Godot, rendu logiciel ; draw calls, primitives avec ombres, mémoire vidéo Mo)
| arbre | profil | vue | draw calls | primitives | mém. vidéo |
|---|---|---|---|---|---|
| searsia_lucida | PC_2K | 5_moyenne (d=27.1 m) | 7 → 7 | 40862 → 40862 | 68.3 → 68.2 |
| searsia_lucida | PC_2K | 6_eloignee (d=60.0 m) | 6 → 6 | 9996 → 20064 | 68.3 → 68.2 |
| searsia_lucida | ANDROID_1K | 5_moyenne (d=27.1 m) | 6 → 6 | 9996 → 20064 | 27.5 → 27.5 |
| searsia_lucida | ANDROID_1K | 6_eloignee (d=60.0 m) | 6 → 6 | 2402 → 7014 | 27.5 → 27.5 |
| searsia_lucida | ANDROID_LIGHT | 5_moyenne (d=17.5 m) | 6 → 6 | 20331 → 20064 | 18.5 → 18.5 |
| searsia_lucida | ANDROID_LIGHT | 6_eloignee (d=37.5 m) | 6 → 6 | 7442 → 7014 | 18.5 → 18.5 |
| shrub_02 | PC_2K | 5_moyenne (d=36.2 m) | 7 → 7 | 13310 → 13310 | 61.9 → 61.9 |
| shrub_02 | PC_2K | 6_eloignee (d=78.9 m) | 6 → 6 | 3510 → 3424 | 61.9 → 61.9 |
| shrub_02 | ANDROID_1K | 5_moyenne (d=36.2 m) | 6 → 6 | 3510 → 3424 | 25.6 → 25.6 |
| shrub_02 | ANDROID_1K | 6_eloignee (d=78.9 m) | 6 → 6 | 1140 → 1048 | 25.6 → 25.6 |
| shrub_02 | ANDROID_LIGHT | 5_moyenne (d=23.4 m) | 6 → 6 | 3510 → 3424 | 16.6 → 16.6 |
| shrub_02 | ANDROID_LIGHT | 6_eloignee (d=49.4 m) | 6 → 6 | 1140 → 1048 | 16.6 → 16.6 |
| pachira_aquatica_01 | PC_2K | 5_moyenne (d=37.8 m) | 9 → 9 | 27894 → 27894 | 113.3 → 113.3 |
| pachira_aquatica_01 | PC_2K | 6_eloignee (d=82.5 m) | 7 → 7 | 7429 → 7429 | 113.3 → 113.3 |
| pachira_aquatica_01 | ANDROID_1K | 5_moyenne (d=37.8 m) | 7 → 7 | 7429 → 7429 | 40.3 → 40.2 |
| pachira_aquatica_01 | ANDROID_1K | 6_eloignee (d=82.5 m) | 7 → 7 | 2666 → 1955 | 40.3 → 40.2 |
| pachira_aquatica_01 | ANDROID_LIGHT | 5_moyenne (d=24.4 m) | 7 → 7 | 8383 → 8383 | 22.3 → 22.2 |
| pachira_aquatica_01 | ANDROID_LIGHT | 6_eloignee (d=51.6 m) | 7 → 7 | 3275 → 1955 | 22.3 → 22.2 |
Matériaux et textures : inchangés (1 primitive fusionnée par palier T1–T3 pour lucida ; fichiers de textures non touchés, 2048/1024/512 selon profil).

## 6. Corrections refusées
- **Augmenter textures ou triangles** : aucune justification mesurée, refusé.
- **Garde d'emprise générale (toutes pièces)** : déjà testée et annulée (pachira 19 k triangles) ; remplacée par une garde limitée aux petites pièces.
- **Changer distances/fondu du LOD ou désactiver `generate_lods`** : le système LOD est correct ; la baisse de primitives vient de Godot ; non modifié.
- **Rehausser le plafond d'agrandissement des feuilles (cap)** : non nécessaire, le rééquilibrage bois→feuilles suffit et garde les feuilles à taille naturelle.
- **Recalcul des multi-instances et du manifeste complet** : non refaits (pas de nouvelle série) ; les chiffres multi-instances du rapport E11 pour ces 3 arbres sont donc légèrement périmés (T2/T3 : lucida −1 %, shrub_02 −2/−8 %, pachira T3 −42 %).

## 7. Limites restantes
- Shrub_02 : couverture projetée T2 0,38–0,45, T3 0,15–0,25 de l'original (emprise correcte mais feuillage clairsemé, budget très serré) ; hauteur apparente en pixels à > 60 m reste ≈ 0,68 de LOD0 (pointes sub-pixel, aliasing).
- Pachira T3 : couverture 0,30–0,36 (original T3 : 0,20–0,26) ; des taches sombres sont visibles à grande distance en ANDROID_LIGHT avant ET après (non lié aux corrections ; à examiner).
- Mesures en pixels : boîte englobante fragile (fondu, cadre, sous-pixel) ; « saut 137 % » de pachira à 1,8 m = artefact de cadrage ; shrub_02 jusqu'à 27 % non expliqué (quantification).
- Pas de test sur téléphone/PC réel. La scène démo et le sélecteur n'ont pas été modifiés (mêmes chemins, mêmes profils).
- Lucida PC_LIGHT : T1 inchangé ; seul T2/T3 profite.

## 8. Fichiers
`outils/paliers.py` (options `OPT`), `outils/couverture.py`, `outils/balayage_couverture.py`, `CORRECTIF_E11C/` (ce rapport, comparaisons avant/après, mesures), régénérés : `VEGETATION/{searsia_lucida,shrub_02,pachira_aquatica_01}/**` (T2/T3 + glTF/scènes), `MANIFESTE_MD5_E11.txt`.
