# E11 — Validation LOD en mouvement + scène de démonstration

**Environnement réel de test : Godot 4.7.2 (Compatibility, OpenGL3) sous rendu LOGICIEL (llvmpipe), sans GPU, sans PC cible, sans téléphone.**
Mesurable ici : positions, échelles, LOD réellement rendus (comptage de primitives), silhouettes, textures chargées, exclusions, erreurs Godot.
Non mesurable ici (non annoncé) : FPS, fluidité, chaleur/mémoire GPU, comportement réel Android/PC → **à tester sur appareil** (reporté à plus tard, décision de Dev).

## 1. Ce qui a été exécuté (19 combinaisons arbre × profil, `VEGETATION/tests/test_lod_mouvement.gd`)
PC_2K (7 arbres dont jacaranda), ANDROID_1K et ANDROID_LIGHT (6 arbres compatibles Android). Par combinaison : approche (60 pas, logarithmiques), éloignement (60 pas, sens inverse), déplacement latéral (30 pas), orbite 360° proche et moyenne (36 pas chacune), rotation sur place (25 pas), 6 captures avant/pendant/après pour T0 et T1 (`captures_transitions/`), bascule de profil à chaud (jacaranda PC_2K→PC_LIGHT ; autres PC→ANDROID_1K, ANDROID→PC_1K). Silhouette mesurée sur fond transparent (boîte englobante en pixels natifs + couverture alpha).

## 2. Résultats — VALIDÉ (mesuré dans Godot, rendu logiciel)
| Contrôle | Résultat |
|---|---|
| Disparition soudaine d'un arbre | **0** sur 19 combinaisons (aucun pas où l'arbre passe d'un objet visible à rien) |
| Scintillement (2 rendus successifs, scène immobile) | **≤ 0,02 %** de pixels différents |
| Cohérence aller / retour (même distance, sens différent) | **écart 0,0 %** : transitions identiques dans les deux sens |
| Rotation sur place / orbite | aire de retour à 0,00–0,02 % près ; pas de saut de LOD pendant la rotation (le LOD dépend de la distance, pas de l'angle) |
| Transitions de LOD | marches de primitives mesurées à **+3 à +16 %** de la distance configurée (fin du fondu de 12 %), pour les 2 transitions de chaque arbre (`mesures/marches_primitives.json`) ; fondu actif (dither), pas de coupure sèche |
| Changement de profil à l'exécution | position, rotation et échelle **conservées dans 19/19** cas ; textures chargées = celles du profil (512/1024/2048 px vérifiées) |
| Textures chargées par profil | PC_2K 2048, ANDROID_1K 1024, ANDROID_LIGHT 512 : conformes |
| Matériaux non opaques | shrub_01 : 3, shrub_02 : 6, shrub_04 : 3 (feuillage découpé), **identiques dans tous les profils** ; 0 pour les autres : aucune transparence ajoutée par E11 |
| Jacaranda | transitions PC_2K mesurées (marches à 79–83 m et 211–220 m, config 73,3/195,4) ; bascule vers PC_LIGHT OK ; **exclu de ANDROID_2K/1K/LIGHT** : confirmé dans la scène démo (0 jacaranda, 78 arbres au lieu de 91, aucun chargé) |

## 3. Scène `VEGETATION/demo/DEMO_VEGETATION_E11.tscn`
Indépendante (ni ville, ni jeu, ni main). Contenu : 7 modèles, 1 exemplaire de chaque (échelle réelle, espacés selon leur largeur mesurée) + grappe de 12 exemplaires par espèce (91 arbres sur PC, 78 sur Android), sol neutre, soleil + ciel, caméra libre, vues proche/groupe/éloignée (V/B/N). HUD : profil actif (auto/manuel), plateforme, qualité, ombres, distance LOD, arbres par LOD, arbre le plus proche (fichier glTF du LOD, triangles), arbres exclus. Touches 1–6 profils, 0 auto, P plateforme simulée, Q qualité, L/K distance LOD, O ombres.
Contrôle automatisé (`DEMO_AUTO`) : PC_2K → ANDROID_1K → ANDROID_LIGHT → PC_2K, 3 vues chacun : tous les arbres au bon profil (12/12 relevés), jacaranda retiré sur Android puis **remis** au retour sur PC (91 arbres), aucun SCRIPT ERROR. Seuls avertissements : `VegProfils : jacaranda_tree est exclu du profil …` (attendus, c'est le mécanisme d'exclusion), et V-Sync non supporté (xvfb).

## 4. INCERTAIN (non tranché)
- **Comptage de primitives** : divisé par ~2 au-delà d'environ 2 m, même sans LOD (cause non identifiée, probablement liée à la passe d'ombre) ; marches secondaires (≈3–8 m et très loin) non expliquées. Elles n'invalident pas les transitions principales (concordantes avec la configuration) mais le « LOD rendu » repose sur ce comptage + captures, pas sur une API directe.
- **Boîte englobante** : peu fiable (a) en zone de fondu (pixels dithérés), (b) quand l'arbre dépasse le cadre (pachira à < 2 m : « saut 137 % » = boîte coupée par l'écran, **artefact**), (c) pour de très petits objets (shrub_02 à 100 m : quelques pixels). Les « sauts max » du tableau `RESUME_LOD.json` (jusqu'à 45 %) sont donc des artefacts de mesure pour pachira et shrub_02 ; shrub_01 : +40 % de hauteur apparente à la fin du fondu, mais objet de 0,4 m de haut (≈ 25–37 px) → quantification + dither, à revoir à l'œil sur appareil.
- Captures : l'arbre y est petit dans le cadre (distance de transition) ; une capture fixe ne valide rien seule, les conclusions ci-dessus viennent des séries.

## 5. DÉFAUTS À CORRIGER / SURVEILLER
1. **searsia_lucida / burchellii, ANDROID** : à 27 m la couverture de feuillage (alpha) vaut environ 63 % de PC_2K pour lucida (ANDROID_1K, LOD1 = T2 contre T1 sur PC) ; enveloppe (boîte) conservée mais feuillage plus clairsemé, et la bascule de profil change donc la densité visible (ratios 0,54–1,86 mesurés sur lucida, 1,05–1,55 sur shrub_01). À juger visuellement sur appareil.
2. **shrub_02 (T2/T3)** : hauteur 85 %/82 %, profondeur T3 67 % de l'original ; **pachira T3** : hauteur 86 %, profondeur 69 % (défaut déjà documenté, visible seulement loin).
3. **shrub_01** : hauteur/profondeur ≥ 112–127 % de l'original dès T0–T3 (plus haut que l'original, pas un effet de LOD).
4. Distances de LOD : fin de fondu 3–16 % au-delà de la valeur configurée (comportement normal du fondu, mais à garder en tête si on règle `distances`).

## 6. Fichiers
`VEGETATION/demo/` (scène + script), `VEGETATION/tests/test_lod_mouvement.gd`, `outils/analyser_lod.py`, `VEGETATION/arbre_lod.gd` (ajouts : `nombre_lod`, `centre_monde`, `lod_estime`, `triangles_lod`, `gltf_lod`), `VALIDATION_LOD_DEMO/mesures/*`, `captures_transitions/<profil>/`, `demo_captures/`. Planche comparative des 7 espèces : `PLANCHE_FINALE_E11.jpg` (inchangée, colonne Original + 6 profils).
Aucun original, ressource E10/E11 ou branche main modifié.
