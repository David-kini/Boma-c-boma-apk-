# Rapport — Système d'animations des personnages (soldat)

Date : 09/12/2026. Branche : `personnages-animations`. Profil : un seul (le profil actuel, comme demandé). Les 4 profils seront vus après validation.

## 1. Audit de l'existant (avant toute modification)

- `GAME/npc` et `GAME/player` étaient vides. Aucun `Skeleton3D`, `AnimationPlayer` ni `AnimationTree` dans le dépôt.
- Le joueur (`WORLD/player/forest_walk.gd`) est une capsule à la première personne, sans corps visible.
- Conclusion : il n'y avait pas de système d'animation, donc pas de risque de créer un système concurrent. Aucun fichier existant n'a été modifié ni supprimé.

## 2. Ce qui a été fait

| Élément | Fichier |
|---|---|
| Modèle soldat (glb, 18,6 Mo) | `ASSETS/models/characters/soldat/soldat.glb` |
| Système d'animation réutilisable | `GAME/npc/character_animator.gd` (`CharacterAnimator`) |
| PNJ soldat (déplacement + animation) | `GAME/npc/soldat.gd` (`Soldat`) |
| Test et captures Godot | `TESTS/soldat_anim_render.tscn` / `.gd` |
| Chaîne Blender (habillage, poses, export) | `TOOLS/blender/personnages/` |
| Captures, journal, GIF | `REPORTS/screens/soldat/` |

- Modèle : Human ZBuilder (TurboSquid, licence standard), squelette de 52 os aux noms du profil humanoïde Godot, plus un os `Arme` (sans déformation) qui porte le fusil.
- Habillage : veste et pantalon camouflage, rangers et casque, générés à partir du corps. Ils suivent le squelette et les morphs.
- Fusil : générique, en formes simples, sans marque ni modèle réel.
- Morphs : 50 réduits à 12 dans le glb du jeu (Male, Female, Afro, Muscle, Heavy, Skinny, Older, Young, Angry, Joy, Eyes-Closed, Mouth-Open). Le fichier d'origine avec les 50 morphs est conservé hors du dépôt.

## 3. Animations disponibles (30 i/s, sur place, sans root motion)

| Nom Godot | Durée | Boucle | Remarque |
|---|---|---|---|
| Idle | 2,0 s | oui | debout, arme basse, respiration, regard |
| Walk | 1,07 s | oui | 1,24 m/s |
| Run | 0,67 s | oui | 3,45 m/s, arme tenue contre la poitrine |
| CrouchIdle | 1,6 s | oui | un genou presque au sol |
| CrouchWalk | 1,33 s | oui | 0,66 m/s |
| Hide | 1,9 s | non | mise à couvert cinématique, tient la dernière pose |
| Sleep | 2,4 s | oui | allongé, yeux fermés (morph), arme cachée |
| WeaponRest | 2,0 s | oui | crosse au sol, main sur le garde-main |
| CinematicAim | 1,3 s | oui | pose de visée (fiction) |
| CinematicFire | 0,33 s | non | recul visuel et éclair lumineux, retour à Aim |
| HitReaction | 0,87 s | non | recul non graphique, retour à Move |
| Fall | 1,47 s | non | chute non graphique, l'arme tombe au sol |
| GetUp | 2,0 s | non | se relève et reprend l'arme, retour à Move |
| TurnLeft / TurnRight | 0,8 s | non | pivot de 90°, le corps est tourné à la fin |
| Jump | 1,33 s | non | retour à Move |

Les anciennes animations Garde, Frappe et Saut (boxe) restent dans le fichier séparé `humain_anim.glb`. Elles n'ont pas été ajoutées au soldat.

## 4. Architecture Godot

- Un `AnimationTree` construit par le code (`CharacterAnimator.setup(modele)`).
- Une machine à états : `Move` (BlendSpace1D Idle → Walk → Run selon la vitesse), `Crouch` (BlendSpace1D CrouchIdle → CrouchWalk), puis un état par animation unique.
- Toutes les transitions sont des fondus de 0,25 s. Les retours automatiques se font en fin d'animation : Fire → Aim, Hit/GetUp/Jump/Turn → Move.
- API : `set_speed(v)`, `go("Hide")`, `fire()`, `current()`, `set_morphs({...})`. Le signal `state_finished` est émis à chaque changement d'état.
- Synchronisation : `Soldat` déplace le `CharacterBody3D` et envoie la vitesse réelle au BlendSpace. Les points du BlendSpace sont placés aux vitesses réelles des cycles, pour limiter le glissement des pieds.

## 5. Tests (réels, dans Godot 4.3)

Commande : `godot --path . --fixed-fps 30 res://TESTS/soldat_anim_render.tscn -- --out=REPORTS/screens/soldat` (ajouter `--seq` pour la séquence complète).

- 25 étapes enchaînées : Idle → Walk → Run → Crouch → CrouchWalk → Hide → WeaponRest → Aim → Fire → Hit → TurnLeft → TurnRight → Jump → Fall → GetUp → Sleep → Idle.
- **0 erreur** : chaque état attendu a été atteint et il n'y a eu aucune erreur de script (voir `journal.txt`).
- 17 captures et une séquence de 377 images (`sequence_godot.gif`).
- Limite du test : le rendu se fait en OpenGL logiciel (llvmpipe, mode Compatibilité), pas en Forward+ sur une vraie carte graphique. Les couleurs et les ombres seront différentes dans le jeu.

## 6. Autocritique (3 contrôles)

**Contrôle visuel**
- Les poses sont lisibles et l'arme reste dans les mains dans 15 animations sur 16.
- Les animations sont faites par poses clés calculées (cinématique inverse), pas en capture de mouvement. La marche et la course restent un peu mécaniques : pas de mouvement secondaire, pas de balancier des épaules, et la tête est fixe.
- La veste et le pantalon collent à la peau : on voit les muscles à travers. Il n'y a ni gilet, ni ceinturon, ni poches. Les rangers gardent la forme des orteils.
- Le fusil est un bloc simple, sans détail.

**Contrôle technique**
- Squelette compatible Godot, transitions sans erreur, boucles correctes.
- Défauts corrigés pendant les tests : fusil enfoncé dans le sol en position accroupie et à couvert (positions mal calculées) ; fusil planté à la verticale à la fin de la chute (il tombe maintenant au sol) ; casque trop haut, puis trop petit (il est maintenant calé sur la forme réelle de la tête).
- Fin des rotations TurnLeft/TurnRight : le corps est tourné de 90° au même instant. Il peut rester un saut d'une image (non vérifié image par image).

**Contrôle qualité / performances**
- Environ 158 000 triangles par soldat (corps de 95 000 + vêtements), et le corps reste entier sous les vêtements. C'est trop lourd pour beaucoup de PNJ à l'écran. L'optimisation est prévue à l'étape des profils, après ta validation.
- Le glb pèse 18,6 Mo à cause des 12 morphs appliqués sur chaque vêtement.
- Les performances n'ont pas été mesurées sur une vraie carte graphique.

## 7. Problèmes restant à corriger

1. Vêtements trop moulants, pas d'équipement (gilet, ceinturon, sac).
2. Marche et course encore mécaniques (à améliorer, ou à remplacer par des animations Mixamo reciblées).
3. Le fusil générique est à remplacer par un vrai modèle de qualité (avec licence vérifiée).
4. Poids : supprimer le corps caché sous les vêtements et créer des niveaux de détail (LOD).
5. La main gauche se décale un peu du garde-main pendant la marche.
6. Le soldat n'est pas encore placé dans les zones (Kivunda, Mabila) et n'a pas d'IA de patrouille.
7. Les captures sont à refaire en Forward+ sur un vrai GPU.

Ce n'est pas un résultat parfait : c'est une base fonctionnelle et testée, à valider avant d'aller plus loin.
