#!/bin/bash
# projet Godot temporaire de test : projet_test.sh <nom> <arbre...>  (liens symboliques, cache d'import jetable)
N=$1; shift; W=/home/claude/work_godot/$N; rm -rf $W; mkdir -p $W/VEGETATION
E11=/home/claude/V1_VEGETATION/experiences/E11_vegetation_finale
printf 'config_version=5\n[application]\nconfig/name="E11_%s"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\nrenderer/rendering_method.mobile="gl_compatibility"\n' $N > $W/project.godot
for K in "$@"; do ln -s $E11/VEGETATION/$K $W/VEGETATION/$K; done
cp $E11/VEGETATION/arbre_lod.gd $E11/VEGETATION/veg_profils.gd $E11/VEGETATION/veg_profils.json $W/VEGETATION/; mkdir -p $W/VEGETATION/tests; cp $E11/VEGETATION/tests/* $W/VEGETATION/tests/ 2>/dev/null
echo $W
