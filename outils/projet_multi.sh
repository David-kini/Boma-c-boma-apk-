#!/bin/bash
# projet Godot temporaire pour les tests multi-instances d'UN profil (n'importe que les ressources de ce profil) : projet_multi.sh <profil>
P=$1; E11=/home/claude/V1_VEGETATION/experiences/E11_vegetation_finale; W=/home/claude/work_godot/multi_$P; rm -rf $W; mkdir -p $W/VEGETATION/tests
case $P in *_2K) R=2K;; *_1K) R=1K;; *) R=512;; esac
printf 'config_version=5\n[application]\nconfig/name="E11_multi"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\nrenderer/rendering_method.mobile="gl_compatibility"\n' > $W/project.godot
for K in jacaranda_tree searsia_burchellii searsia_lucida pachira_aquatica_01 shrub_01 shrub_02 shrub_04; do
  mkdir -p $W/VEGETATION/$K/SHARED/tex; ln -s $E11/VEGETATION/$K/$P $W/VEGETATION/$K/$P; ln -s $E11/VEGETATION/$K/SHARED/geo $W/VEGETATION/$K/SHARED/geo; ln -s $E11/VEGETATION/$K/SHARED/tex/$R $W/VEGETATION/$K/SHARED/tex/$R; done
cp $E11/VEGETATION/arbre_lod.gd $E11/VEGETATION/veg_profils.gd $E11/VEGETATION/veg_profils.json $W/VEGETATION/; cp $E11/VEGETATION/tests/* $W/VEGETATION/tests/
echo $W
