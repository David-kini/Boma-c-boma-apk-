class_name ArbreLod
extends Node3D
## Arbre GTA BOMA avec niveaux de detail (LOD) : racine d'une scene de version (PC_2K ... ANDROID_LIGHT).
## Enfants : LOD0, LOD1, (LOD2) = instances glTF de paliers de geometrie differents. Le script regle distances, fondu et ombres.
@export var profil: String = ""
@export var distances: PackedFloat32Array = PackedFloat32Array()   # limites de passage LODk -> LODk+1 (m)
@export var ombres_par_lod: PackedInt32Array = PackedInt32Array()  # 1 = projette des ombres, 0 = non
@export var marge_fondu: float = 0.12                              # fraction de la distance utilisee comme zone de fondu
@export var distance_max: float = 0.0                              # 0 = jamais masque
## Reglages joueur independants (voir veg_profils.gd) : multiplicateur de distance de LOD et ombres globales.
static var echelle_distance: float = 1.0
static var ombres_globales: bool = true
func _ready() -> void: appliquer()
func appliquer() -> void:
	var lods: Array = []
	for i in 3:
		var n := get_node_or_null("LOD%d" % i)
		if n: lods.append(n)
	for i in lods.size():
		var deb := 0.0 if i == 0 else distances[i - 1] * echelle_distance
		var fin := distance_max if i == lods.size() - 1 else distances[i] * echelle_distance
		var ombre := GeometryInstance3D.SHADOW_CASTING_SETTING_ON if (ombres_globales and i < ombres_par_lod.size() and ombres_par_lod[i] == 1) else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for gi in (lods[i] as Node).find_children("*", "GeometryInstance3D", true, false):
			var g := gi as GeometryInstance3D
			g.visibility_range_begin = deb; g.visibility_range_end = fin
			g.visibility_range_begin_margin = deb * marge_fondu if i > 0 else 0.0
			g.visibility_range_end_margin = fin * marge_fondu if (i < lods.size() - 1) else 0.0
			g.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF if (i > 0 or i < lods.size() - 1) else GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
			g.cast_shadow = ombre

## --- Outils de controle (demo, tests) ---
var _centre_local := Vector3.ZERO
var _centre_ok := false
func nombre_lod() -> int:
	var n := 0
	for i in 3:
		if get_node_or_null("LOD%d" % i): n += 1
	return n
## Centre (monde) de l'arbre : centre de l'AABB du LOD0, calcule une fois en repere local.
func centre_monde() -> Vector3:
	if not _centre_ok:
		var a := AABB(); var premier := true; var lod0 := get_node_or_null("LOD0")
		if lod0:
			for m in lod0.find_children("*", "MeshInstance3D", true, false):
				var mi := m as MeshInstance3D; var b: AABB = mi.global_transform * mi.get_aabb(); a = b if premier else a.merge(b); premier = false
		_centre_local = to_local(a.get_center()); _centre_ok = true
	return to_global(_centre_local)
## LOD attendu a une position de camera, d'apres les distances configurees (distance camera -> centre de l'arbre).
func lod_estime(pos_cam: Vector3) -> int:
	var d := pos_cam.distance_to(centre_monde()); var n := 0
	for i in distances.size():
		if d >= distances[i] * echelle_distance: n = i + 1
	return mini(n, nombre_lod() - 1)
## Triangles du LODk (somme des surfaces des MeshInstance3D), pour l'affichage.
func triangles_lod(k: int) -> int:
	var lod := get_node_or_null("LOD%d" % k); var t := 0
	if lod:
		for m in lod.find_children("*", "MeshInstance3D", true, false):
			var mi := m as MeshInstance3D
			for s in mi.mesh.get_surface_count(): t += mi.mesh.surface_get_array_index_len(s) / 3
	return t
func gltf_lod(k: int) -> String:
	var lod := get_node_or_null("LOD%d" % k)
	return lod.scene_file_path.get_file() if lod else ""
