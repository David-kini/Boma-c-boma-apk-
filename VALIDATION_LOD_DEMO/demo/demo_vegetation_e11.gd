extends Node3D
## DEMO_VEGETATION_E11 : scene independante de demonstration des 7 modeles E11 (ne depend ni de la ville ni du jeu).
## Commandes : clic droit maintenu + souris = regarder ; ZQSD/WASD = avancer ; Espace/Ctrl = monter/descendre ; Maj = rapide ; molette = vitesse
##   1..6 profil manuel (PC_2K, PC_1K, PC_LIGHT, ANDROID_2K, ANDROID_1K, ANDROID_LIGHT) ; 0 = automatique ; P = plateforme simulee PC/ANDROID ; Q = qualite suivante
##   L/K = distance LOD x/÷ ; O = ombres on/off ; V/B/N = vues (proche / groupe / eloignee) ; H = masquer le HUD
const ESPECES := ["jacaranda_tree", "searsia_burchellii", "searsia_lucida", "pachira_aquatica_01", "shrub_01", "shrub_02", "shrub_04"]
const PROFILS := ["PC_2K", "PC_1K", "PC_LIGHT", "ANDROID_2K", "ANDROID_1K", "ANDROID_LIGHT"]
const GRAPPE := 12            # exemplaires par espece dans la rangee de densite
var cam: Camera3D; var hud: Label; var sol_dir: DirectionalLight3D
var vitesse := 6.0; var yaw := 0.0; var pitch := 0.0; var souris := false; var hud_visible := true
var placements: Array = []    # [{arbre, pos, rot_y, ech}]
var exclus_affiches: Array = []
var largeurs := {}

func _ready() -> void:
	_decor(); _calculer_largeurs(); _construire(); _vue("groupe")
	if OS.get_environment("DEMO_AUTO") != "": _automatique.call_deferred()

func _decor() -> void:
	var we := WorldEnvironment.new(); var env := Environment.new(); var sky := Sky.new(); var pm := ProceduralSkyMaterial.new(); sky.sky_material = pm
	env.background_mode = Environment.BG_SKY; env.sky = sky; env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; env.ambient_light_energy = 0.6
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC; we.environment = env; add_child(we)
	sol_dir = DirectionalLight3D.new(); sol_dir.rotation_degrees = Vector3(-52, -35, 0); sol_dir.shadow_enabled = true; sol_dir.light_energy = 0.9; sol_dir.directional_shadow_max_distance = 120.0; add_child(sol_dir)
	var plan := MeshInstance3D.new(); var pl := PlaneMesh.new(); pl.size = Vector2(600, 600); plan.mesh = pl
	var m := StandardMaterial3D.new(); m.albedo_color = Color(0.27, 0.28, 0.26); m.roughness = 1.0; plan.material_override = m; add_child(plan)
	cam = Camera3D.new(); cam.far = 600.0; cam.fov = 60.0; add_child(cam)
	var cl := CanvasLayer.new(); add_child(cl); hud = Label.new(); hud.position = Vector2(10, 8); hud.add_theme_font_size_override("font_size", 15)
	hud.add_theme_color_override("font_color", Color.WHITE); hud.add_theme_color_override("font_outline_color", Color.BLACK); hud.add_theme_constant_override("outline_size", 5); cl.add_child(hud)

# largeur (m) de chaque espece, mesuree sur le LOD0 reel du profil PC_2K (pour espacer sans chevauchement)
func _calculer_largeurs() -> void:
	for e in ESPECES:
		var n := VegProfils.instancier(e, "PC_2K"); add_child(n); var a := AABB(); var p := true
		var lod0 := n.get_node_or_null("LOD0") if n.get_node_or_null("LOD0") != null else n
		for m in lod0.find_children("*", "MeshInstance3D", true, false):
			var mi := m as MeshInstance3D; var b: AABB = mi.global_transform * mi.get_aabb(); a = b if p else a.merge(b); p = false
		largeurs[e] = maxf(a.size.x, a.size.z) if not p else 4.0; n.queue_free()

func _construire() -> void:
	# rangee 1 : un exemplaire de chaque espece (echelle reelle) ; rangee 2 : grappes de GRAPPE exemplaires (densite)
	placements.clear(); var x := 0.0; var rng := RandomNumberGenerator.new(); rng.seed = 11
	for e in ESPECES:
		var w: float = largeurs[e]; x += w * 0.5 + 1.5
		placements.append({"arbre": e, "pos": Vector3(x, 0, 0), "rot": 0.0, "ech": 1.0})
		var cote := int(ceil(sqrt(GRAPPE))); var pas := maxf(w * 0.9, 2.0)
		for i in GRAPPE:
			var gx := (i % cote) - (cote - 1) * 0.5; var gz := (i / cote)
			placements.append({"arbre": e, "pos": Vector3(x + gx * pas + rng.randf_range(-0.2, 0.2) * pas, 0, -18.0 - gz * pas * 1.2 + rng.randf_range(-0.2, 0.2) * pas), "rot": rng.randf() * TAU, "ech": rng.randf_range(0.9, 1.1)})
		x += w * 0.5 + 1.5 + maxf(0.0, (cote - 1) * pas - w) * 0.5
	_poser()

func _poser() -> void:
	for n in get_tree().get_nodes_in_group(VegProfils.GROUPE): n.queue_free()
	exclus_affiches.clear()
	for p in placements:
		var n := VegProfils.instancier(p["arbre"])
		if n == null:
			if not (p["arbre"] in exclus_affiches): exclus_affiches.append(p["arbre"])
			continue
		n.position = p["pos"]; n.rotation.y = p["rot"]; n.scale = Vector3.ONE * p["ech"]; add_child(n)

func _vue(nom: String) -> void:
	var xmax := 0.0
	for p in placements: xmax = maxf(xmax, p["pos"].x)
	match nom:
		"proche": cam.position = Vector3(placements[0]["pos"].x, 2.0, 7.0); yaw = 0.0; pitch = -0.05
		"eloignee": cam.position = Vector3(xmax * 0.5, 14.0, 150.0); yaw = 0.0; pitch = -0.12
		_: cam.position = Vector3(xmax * 0.5, 5.0, 38.0); yaw = 0.0; pitch = -0.1
	_maj_cam()

func _maj_cam() -> void: cam.rotation = Vector3(pitch, yaw, 0)

func _input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton:
		if ev.button_index == MOUSE_BUTTON_RIGHT: souris = ev.pressed; Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if souris else Input.MOUSE_MODE_VISIBLE
		elif ev.button_index == MOUSE_BUTTON_WHEEL_UP: vitesse = minf(vitesse * 1.2, 120.0)
		elif ev.button_index == MOUSE_BUTTON_WHEEL_DOWN: vitesse = maxf(vitesse / 1.2, 0.5)
	elif ev is InputEventMouseMotion and souris:
		yaw -= ev.relative.x * 0.003; pitch = clampf(pitch - ev.relative.y * 0.003, -1.5, 1.5); _maj_cam()
	elif ev is InputEventKey and ev.pressed and not ev.echo:
		match ev.keycode:
			KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6: changer_profil(PROFILS[ev.keycode - KEY_1])
			KEY_0: changer_profil("")
			KEY_P: VegProfils.definir_plateforme("ANDROID" if VegProfils.plateforme() == "PC" else "PC"); changer_profil(VegProfils._manuel)
			KEY_Q:
				var q := VegProfils.qualites(); VegProfils.definir_qualite(q[(q.find(VegProfils.qualite()) + 1) % q.size()]); changer_profil(VegProfils._manuel)
			KEY_L: VegProfils.definir_distance_lod(ArbreLod.echelle_distance * 1.25); _reappliquer()
			KEY_K: VegProfils.definir_distance_lod(ArbreLod.echelle_distance / 1.25); _reappliquer()
			KEY_O: VegProfils.definir_ombres(not ArbreLod.ombres_globales); _reappliquer()
			KEY_V: _vue("proche")
			KEY_B: _vue("groupe")
			KEY_N: _vue("eloignee")
			KEY_H: hud_visible = not hud_visible; hud.visible = hud_visible

## changement de profil A L'EXECUTION : remplace les arbres en place (positions/echelles conservees) ; les arbres exclus (jacaranda sur Android) sont retires, et reviennent quand le profil les autorise
func changer_profil(p: String) -> void:
	VegProfils.definir_profil_manuel(p)
	var cible := VegProfils.profil_actif(); var actuels := {}
	for n in get_tree().get_nodes_in_group(VegProfils.GROUPE): actuels[n.get_instance_id()] = n
	exclus_affiches.clear()
	for e in ESPECES:
		if not VegProfils.autorise(e, cible): exclus_affiches.append(e)
	VegProfils.rafraichir(get_tree())
	# ajouter les arbres devenus autorises (retires auparavant)
	var presents := {}
	for n in get_tree().get_nodes_in_group(VegProfils.GROUPE):
		if n.is_queued_for_deletion(): continue
		presents[_cle(n.get_meta("veg_arbre_id"), n.position)] = true
	for pl in placements:
		if VegProfils.autorise(pl["arbre"], cible) and not presents.has(_cle(pl["arbre"], pl["pos"])):
			var n := VegProfils.instancier(pl["arbre"], cible); n.position = pl["pos"]; n.rotation.y = pl["rot"]; n.scale = Vector3.ONE * pl["ech"]; add_child(n)

func _cle(a: String, pos: Vector3) -> String: return "%s|%.2f|%.2f" % [a, pos.x, pos.z]
func _reappliquer() -> void:
	for n in get_tree().get_nodes_in_group(VegProfils.GROUPE):
		if n.has_method("appliquer"): n.call("appliquer")

func _process(dt: float) -> void:
	var d := Vector3.ZERO
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_Z): d.z -= 1
	if Input.is_key_pressed(KEY_S): d.z += 1
	if Input.is_key_pressed(KEY_A): d.x -= 1
	if Input.is_key_pressed(KEY_D): d.x += 1
	if Input.is_key_pressed(KEY_SPACE): d.y += 1
	if Input.is_key_pressed(KEY_CTRL): d.y -= 1
	if d != Vector3.ZERO:
		var v := vitesse * (4.0 if Input.is_key_pressed(KEY_SHIFT) else 1.0)
		cam.position += (cam.global_transform.basis * Vector3(d.x, 0, d.z) + Vector3(0, d.y, 0)).normalized() * v * dt
	_hud()

func _hud() -> void:
	if not hud_visible: return
	var arbres := get_tree().get_nodes_in_group(VegProfils.GROUPE).filter(func(n): return not n.is_queued_for_deletion())
	var compte := [0, 0, 0, 0]; var proche: Node3D = null; var dmin := 1e9
	for n in arbres:
		var a := n as Node3D
		if a == null or not a.has_method("lod_estime"): continue
		var l: int = a.lod_estime(cam.global_position); compte[mini(l, 3)] += 1
		var d := cam.global_position.distance_to(a.call("centre_monde")); if d < dmin: dmin = d; proche = a
	var t := "PROFIL ACTIF : %s (%s)   plateforme : %s   qualite : %s\n" % [VegProfils.profil_actif(), "manuel" if VegProfils.est_manuel() else "auto", VegProfils.plateforme(), VegProfils.qualite()]
	t += "distance LOD x%.2f   ombres : %s   arbres : %d   FPS (indicatif) : %d\n" % [ArbreLod.echelle_distance, "oui" if ArbreLod.ombres_globales else "non", arbres.size(), Engine.get_frames_per_second()]
	t += "arbres par LOD (estime) : LOD0 %d | LOD1 %d | LOD2 %d | LOD3 %d\n" % compte
	if proche != null:
		var k: int = proche.call("lod_estime", cam.global_position)
		t += "plus proche : %s  d=%.1f m  LOD%d  (%s, %d triangles)\n" % [proche.get_meta("veg_arbre_id"), dmin, k, proche.call("gltf_lod", k), proche.call("triangles_lod", k)]
	if not exclus_affiches.is_empty(): t += "EXCLU de ce profil : %s\n" % ", ".join(exclus_affiches)
	hud.text = t

## mode automatique (DEMO_AUTO=dossier) : captures de verification (vues x profils) puis quitte
func _automatique() -> void:
	var sortie := OS.get_environment("DEMO_AUTO"); DirAccess.make_dir_recursive_absolute(sortie); var rapport := []
	for p in ["PC_2K", "ANDROID_1K", "ANDROID_LIGHT", "PC_2K"]:
		VegProfils.definir_plateforme("ANDROID" if p.begins_with("ANDROID") else "PC"); changer_profil(p)
		for v in ["proche", "groupe", "eloignee"]:
			_vue(v); await get_tree().process_frame; await get_tree().process_frame; await get_tree().process_frame; _hud()
			get_viewport().get_texture().get_image().save_jpg("%s/demo_%s_%s_%d.jpg" % [sortie, p, v, rapport.size()], 0.88)
			var arbres := get_tree().get_nodes_in_group(VegProfils.GROUPE).filter(func(n): return not n.is_queued_for_deletion())
			var par_espece := {}
			for n in arbres: par_espece[n.get_meta("veg_arbre_id")] = par_espece.get(n.get_meta("veg_arbre_id"), 0) + 1
			var profils_ok := arbres.all(func(n): return n.get_meta("veg_profil") == p)
			rapport.append({"profil": p, "vue": v, "arbres": arbres.size(), "par_espece": par_espece, "tous_au_profil": profils_ok, "exclus": exclus_affiches.duplicate(), "hud": hud.text})
	var f := FileAccess.open(sortie + "/demo_controle.json", FileAccess.WRITE); f.store_string(JSON.stringify(rapport, "  ")); f.close()
	get_tree().quit()
