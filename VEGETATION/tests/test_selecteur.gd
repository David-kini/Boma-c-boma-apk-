extends SceneTree
## Test REEL du selecteur de profil dans Godot : table de correspondance, choix manuel, instanciation, resolution reelle des textures, rafraichissement a chaud.
var ok := 0; var ko := 0
func chk(cond: bool, msg: String) -> void:
	if cond: ok += 1
	else: ko += 1; print("ECHEC : ", msg)
func _init() -> void: _go.call_deferred()
func _go() -> void:
	# 1) table de correspondance (les 8 couples demandes)
	var attendu := {["PC","Ultra"]:"PC_2K", ["PC","Élevé"]:"PC_2K", ["PC","Moyen"]:"PC_1K", ["PC","Faible"]:"PC_LIGHT",
		["ANDROID","Ultra"]:"ANDROID_2K", ["ANDROID","Élevé"]:"ANDROID_1K", ["ANDROID","Moyen"]:"ANDROID_1K", ["ANDROID","Faible"]:"ANDROID_LIGHT"}
	for c in attendu: 
		VegProfils.definir_plateforme(c[0]); VegProfils.definir_qualite(c[1]); chk(VegProfils.profil_actif() == attendu[c], "auto %s/%s -> %s (obtenu %s)" % [c[0], c[1], attendu[c], VegProfils.profil_actif()])
	VegProfils.definir_plateforme(""); chk(VegProfils.plateforme() == "PC", "plateforme auto = PC sur ce poste de test (obtenu %s)" % VegProfils.plateforme())
	# 2) choix manuel prioritaire, puis retour a l'auto
	VegProfils.definir_qualite("Faible"); chk(VegProfils.profil_actif() == "PC_LIGHT", "auto Faible")
	chk(VegProfils.definir_profil_manuel("PC_2K"), "manuel accepte"); chk(VegProfils.profil_actif() == "PC_2K" and VegProfils.est_manuel(), "manuel prioritaire")
	chk(not VegProfils.definir_profil_manuel("PROFIL_INEXISTANT"), "manuel invalide refuse"); VegProfils.definir_profil_manuel(""); chk(VegProfils.profil_actif() == "PC_LIGHT", "retour auto")
	# 3) pour chaque profil et chaque arbre de test : instanciation + resolution reelle des textures lue dans Godot
	var res_att := {"PC_2K": 2048, "PC_1K": 1024, "PC_LIGHT": 512, "ANDROID_2K": 2048, "ANDROID_1K": 1024, "ANDROID_LIGHT": 512}
	for arbre in OS.get_environment("ARBRES").split(","):
		for p in res_att:
			var n := VegProfils.instancier(arbre, p)
			var exclu: bool = (arbre == "jacaranda_tree" and p.begins_with("ANDROID"))
			chk((n == null) == exclu, "instancier %s %s : %s" % [arbre, p, "refus attendu (exclusion)" if exclu else "autorise"])
			chk(VegProfils.autorise(arbre, p) == (not exclu), "autorise(%s,%s)" % [arbre, p])
			if n == null: print("OK  %-14s %-14s EXCLU (refus)" % [arbre, p]); continue
			root.add_child(n); await process_frame
			var r := VegProfils.resolution_textures(n); chk(r == res_att[p], "%s %s : textures %d px (attendu %d)" % [arbre, p, r, res_att[p]])
			var nlod := n.find_children("LOD*", "Node3D", false, false).size(); print("OK  %-14s %-14s LOD=%d textures=%d px" % [arbre, p, nlod, r]); n.queue_free(); await process_frame
	# 3b) liste des arbres autorises par plateforme
	chk("jacaranda_tree" in VegProfils.arbres_autorises("PC_2K"), "jacaranda autorise en PC_2K")
	chk(not ("jacaranda_tree" in VegProfils.arbres_autorises("ANDROID_1K")), "jacaranda exclu en ANDROID_1K")
	chk(VegProfils.arbres_autorises("ANDROID_LIGHT").size() == 6, "6 arbres autorises en ANDROID_LIGHT (obtenu %d)" % VegProfils.arbres_autorises("ANDROID_LIGHT").size())
	# 3c) bascule PC -> Android : le jacaranda doit disparaitre de la scene, les autres arbres changent de profil
	VegProfils.definir_plateforme("PC"); VegProfils.definir_qualite("Ultra"); VegProfils.definir_profil_manuel("")
	var j := VegProfils.instancier("jacaranda_tree"); var s4 := VegProfils.instancier("shrub_04"); root.add_child(j); root.add_child(s4); await process_frame
	VegProfils.definir_plateforme("ANDROID"); var cc := VegProfils.rafraichir(self); await process_frame; await process_frame
	var rest := get_nodes_in_group(VegProfils.GROUPE).filter(func(x): return not x.is_queued_for_deletion())
	chk(rest.size() == 1 and rest[0].get_meta("veg_arbre_id") == "shrub_04" and rest[0].get_meta("veg_profil") == "ANDROID_2K", "bascule PC->Android : jacaranda retire, shrub_04 en ANDROID_2K (restants=%d, remplaces=%d)" % [rest.size(), cc])
	for x in rest: x.queue_free()
	await process_frame; VegProfils.definir_plateforme("")
	# 4) rafraichissement a chaud : l'arbre garde sa position, change de profil
	var arbre0 := OS.get_environment("ARBRES").split(",")[0]
	VegProfils.definir_plateforme("PC"); VegProfils.definir_qualite("Ultra"); var a := VegProfils.instancier(arbre0); a.position = Vector3(5, 0, 7); root.add_child(a); await process_frame
	chk(a.get_meta("veg_profil") == "PC_2K", "profil initial PC_2K")
	VegProfils.definir_qualite("Faible"); var cpt := VegProfils.rafraichir(self); await process_frame; await process_frame
	var b := get_nodes_in_group(VegProfils.GROUPE).filter(func(x): return not x.is_queued_for_deletion())
	chk(cpt == 1 and b.size() == 1 and b[0].get_meta("veg_profil") == "PC_LIGHT" and (b[0] as Node3D).position.is_equal_approx(Vector3(5, 0, 7)), "rafraichissement a chaud (remplaces=%d)" % cpt)
	chk(VegProfils.resolution_textures(b[0]) == 512, "apres rafraichissement : textures 512")
	# 5) reglages independants : la distance LOD change sans changer les textures
	VegProfils.definir_distance_lod(2.0); (b[0] as ArbreLod).appliquer(); chk(ArbreLod.echelle_distance == 2.0 and VegProfils.resolution_textures(b[0]) == 512, "distance LOD x2 independante des textures")
	VegProfils.definir_ombres(false); (b[0] as ArbreLod).appliquer(); chk(not ArbreLod.ombres_globales, "ombres globales desactivees"); VegProfils.definir_distance_lod(1.0); VegProfils.definir_ombres(true)
	print("RESULTAT_SELECTEUR ok=%d echecs=%d" % [ok, ko]); quit(1 if ko > 0 else 0)
