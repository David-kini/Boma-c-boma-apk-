#!/bin/bash
# import + rendu des 6 versions d'un arbre : rendre_arbre.sh <arbre>
cd /home/claude/V1_VEGETATION/experiences/E11_vegetation_finale; K=$1; W=$(outils/projet_temp.sh $K); TAIL=$(python3 -I -c "import json;print(json.load(open('TAILLES_MODELES.json'))['$K']['tail'])"); mkdir -p rendus/$K /tmp/e11_sil/$K
( cd $W && timeout 400 /tmp/Godot_v4.7.2-stable_linux.x86_64 --headless --path . --import --audio-driver Dummy >/dev/null 2>&1
  TREE=$K SORTIE=$OLDPWD/rendus/$K TMPB=/tmp/e11_sil/$K TAIL=$TAIL timeout 900 xvfb-run -a -s "-screen 0 960x720x24" /tmp/Godot_v4.7.2-stable_linux.x86_64 --path . --rendering-driver opengl3 --audio-driver Dummy --script res://rendu_versions.gd 2>&1 | grep -E 'ERREUR|SCRIPT ERROR|RES ' > $OLDPWD/mesures/$K.log )
rm -rf $W/.godot; echo "$K: $(ls rendus/$K | wc -l) rendus, $(grep -c 'RES ' mesures/$K.log) mesure, $(grep -c ERR mesures/$K.log) erreurs"
