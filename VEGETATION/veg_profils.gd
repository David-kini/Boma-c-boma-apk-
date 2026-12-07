class_name VegProfils
extends RefCounted
## Selecteur de profil de vegetation GTA BOMA (Godot 4).
## - choix AUTOMATIQUE : plateforme (PC / ANDROID) + niveau de qualite graphique (Ultra / Eleve / Moyen / Faible) -> profil (table dans veg_profils.json)
## - choix MANUEL : definir_profil_manuel("PC_1K") ; revenir a l'auto avec definir_profil_manuel("")
## - reglages INDEPENDANTS du profil : definir_distance_lod(), definir_ombres()  (ne changent pas les textures choisies)
## Utilisation : var arbre := VegProfils.instancier("jacaranda_tree") ; add_child(arbre) ; pour changer de profil en cours de jeu : VegProfils.rafraichir(get_tree())
const CHEMIN_JSON := "res://VEGETATION/veg_profils.json"
const GROUPE := "veg_arbre"            # les arbres crees par instancier() sont dans ce groupe
static var _cfg: Dictionary = {}
static var _plateforme: String = ""     # "" = detectee automatiquement
static var _qualite: String = "Élevé"
static var _manuel: String = ""
static func _charger() -> Dictionary:
	if _cfg.is_empty():
		var f := FileAccess.open(CHEMIN_JSON, FileAccess.READ)
		assert(f != null, "veg_profils.json introuvable")
		_cfg = JSON.parse_string(f.get_as_text())
	return _cfg
static func plateforme_auto() -> String:
	return "ANDROID" if (OS.has_feature("android") or OS.has_feature("web_android") or OS.has_feature("ios")) else "PC"
static func plateforme() -> String: return _plateforme if _plateforme != "" else plateforme_auto()
static func definir_plateforme(p: String) -> void: _plateforme = p      # pour forcer (tests, menu de debug) ; "" = auto
static func qualites() -> Array: return _charger()["qualites"]
static func profils() -> Array: return _charger()["profils"].keys()
static func definir_qualite(q: String) -> bool:
	if not (q in qualites()): return false
	_qualite = q; return true
static func qualite() -> String: return _qualite
static func definir_profil_manuel(p: String) -> bool:
	if p != "" and not _charger()["profils"].has(p): return false
	_manuel = p; return true
static func profil_pour(plateforme_: String, qualite_: String) -> String:
	return _charger()["correspondance"][plateforme_][qualite_]
static func profil_actif() -> String:
	return _manuel if _manuel != "" else profil_pour(plateforme(), _qualite)
static func est_manuel() -> bool: return _manuel != ""
static func chemin_scene(arbre: String, profil: String = "") -> String:
	var p := profil if profil != "" else profil_actif()
	return "res://VEGETATION/%s/%s/%s_%s.tscn" % [arbre, p, arbre, p]
## Exclusions : un arbre peut etre interdit dans certains profils (cle "exclusions" de veg_profils.json). Ex. jacaranda interdit sur Android tant qu'il n'est pas valide sur appareil.
static func autorise(arbre: String, profil: String = "") -> bool:
	var p := profil if profil != "" else profil_actif()
	var ex: Dictionary = _charger().get("exclusions", {})
	return not (ex.has(arbre) and p in ex[arbre])
static func arbres_autorises(profil: String = "") -> Array:
	return _charger()["arbres"].filter(func(a): return autorise(a, profil))
static func instancier(arbre: String, profil: String = "") -> Node3D:
	if not autorise(arbre, profil):
		push_warning("VegProfils : %s est exclu du profil %s (voir veg_profils.json)" % [arbre, profil if profil != "" else profil_actif()])
		return null
	var ps := load(chemin_scene(arbre, profil)) as PackedScene
	if ps == null: return null
	var n := ps.instantiate() as Node3D
	n.set_meta("veg_arbre_id", arbre); n.set_meta("veg_profil", profil if profil != "" else profil_actif()); n.add_to_group(GROUPE)
	_appliquer_reglages(n)
	return n
## Reglages independants (distance des LOD, ombres). Ne modifient pas la resolution des textures.
static func definir_distance_lod(echelle: float) -> void: ArbreLod.echelle_distance = clampf(echelle, 0.25, 4.0)
static func definir_ombres(actives: bool) -> void: ArbreLod.ombres_globales = actives
static func _appliquer_reglages(n: Node3D) -> void:
	if n.has_method("appliquer"): n.call("appliquer")
## Remplace tous les arbres du groupe par ceux du profil actif (meme position/rotation/echelle). Retourne le nombre d'arbres remplaces.
static func rafraichir(arbre_scene: SceneTree) -> int:
	var cible := profil_actif(); var cpt := 0
	for n in arbre_scene.get_nodes_in_group(GROUPE).duplicate():
		var nd := n as Node3D
		if nd == null or nd.get_meta("veg_profil", "") == cible: continue
		var neuf := instancier(str(nd.get_meta("veg_arbre_id")), cible)
		if neuf == null:   # arbre exclu du nouveau profil : on le retire de la scene plutot que de garder une version non autorisee
			nd.queue_free(); cpt += 1; continue
		neuf.transform = nd.transform; var parent := nd.get_parent(); var idx := nd.get_index()
		parent.add_child(neuf); parent.move_child(neuf, idx); nd.queue_free(); cpt += 1
	return cpt
## Resolution reelle (largeur en pixels) de la texture de couleur la plus grande d'un arbre instancie : verification des ressources utilisees.
static func resolution_textures(n: Node) -> int:
	var maxi := 0
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		for s in m.mesh.get_surface_count():
			var mat := m.get_active_material(s) as BaseMaterial3D
			if mat and mat.albedo_texture: maxi = maxi if maxi > mat.albedo_texture.get_width() else mat.albedo_texture.get_width()
	return maxi
