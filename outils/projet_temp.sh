#!/bin/bash
# cree un projet Godot temporaire pour UN arbre (liens symboliques, cache d'import jetable) : usage projet_temp.sh <arbre>
K=$1; W=/home/claude/work_godot/$K; rm -rf $W; mkdir -p $W/VEGETATION
E11=/home/claude/V1_VEGETATION/experiences/E11_vegetation_finale
printf 'config_version=5\n[application]\nconfig/name="E11_%s"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\nrenderer/rendering_method.mobile="gl_compatibility"\n' $K > $W/project.godot
ln -s $E11/VEGETATION/$K $W/VEGETATION/$K; cp $E11/VEGETATION/arbre_lod.gd $W/VEGETATION/; cp $E11/godot_scripts/*.gd $W/
echo $W
