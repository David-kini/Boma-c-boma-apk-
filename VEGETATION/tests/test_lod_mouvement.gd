extends SceneTree
## E11 : test des LOD EN MOUVEMENT (rendu logiciel). Pour chaque arbre/profil : approche, eloignement, deplacement lateral, orbite 360, rotation de camera sur place,
## stabilite d'image (scintillement), changement de profil a chaud (position/echelle conservees), captures avant / pendant / apres chaque transition.
## env : TREES (liste), PROFILS (liste), SORTIE (captures jpg), PROFIL_BASCULE (profil vers lequel on bascule a chaud, defaut ANDROID_1K ou PC_LIGHT pour le jacaranda)
var cam: Camera3D; var sol: DirectionalLight3D; var plan: MeshInstance3D; var env: Environment
var sortie := ""
func _init() -> void: root.size = Vector2i(480, 270); _go.call_deferred()
func _fr(n := 3) -> void:
	for i in n: await process_frame
	await RenderingServer.frame_post_draw
func _prims() -> int: return int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
## silhouette de l'arbre sur fond transparent : boite englobante (native) + couverture (alpha moyen sur une version reduite)
func _sil(img: Image) -> Dictionary:
	var im := img.duplicate() as Image; im.convert(Image.FORMAT_RGBA8); var ur := im.get_used_rect()
	var pt := im.duplicate() as Image; pt.resize(60, 34, Image.INTERPOLATE_LANCZOS); var somme := 0.0
	for y in 34:
		for x in 60: somme += pt.get_pixel(x, y).a
	return {"aire": int(somme * float(480 * 270) / float(60 * 34)), "bw": ur.size.x, "bh": ur.size.y}
func _diff_ratio(a: Image, b: Image) -> float:
	var a2 := a.duplicate() as Image; var b2 := b.duplicate() as Image; a2.resize(160, 90, Image.INTERPOLATE_NEAREST); b2.resize(160, 90, Image.INTERPOLATE_NEAREST); a2.convert(Image.FORMAT_RGB8); b2.convert(Image.FORMAT_RGB8)
	var da := a2.get_data(); var db := b2.get_data(); var n := da.size(); var c := 0
	for i in range(0, n, 3):
		if absi(da[i] - db[i]) > 6 or absi(da[i + 1] - db[i + 1]) > 6 or absi(da[i + 2] - db[i + 2]) > 6: c += 1
	return float(c) / float(n / 3)
func _mode_sweep(on: bool) -> void:
	plan.visible = not on; sol.shadow_enabled = not on; root.transparent_bg = on
	env.background_mode = Environment.BG_CLEAR_COLOR if on else Environment.BG_COLOR; env.background_color = Color(0.74, 0.80, 0.88)
func _place(t: ArbreLod, d: float, dir: Vector3 = Vector3(0, 0.12, 1.0)) -> void:
	var c := t.centre_monde(); cam.position = c + dir.normalized() * d; cam.look_at(c)
func _mesure(t: ArbreLod, d: float, dir: Vector3 = Vector3(0, 0.12, 1.0), flick := false) -> Dictionary:
	_place(t, d, dir); await _fr(2)
	var img := root.get_viewport().get_texture().get_image(); var r := {"d": snappedf(cam.position.distance_to(t.centre_monde()), 0.01), "prims": _prims(), "lod_estime": t.lod_estime(cam.position)}; r.merge(_sil(img))
	if flick: await _fr(2); r["diff_statique"] = snappedf(_diff_ratio(img, root.get_viewport().get_texture().get_image()), 0.0001)
	return r
func _go() -> void:
	sortie = OS.get_environment("SORTIE"); DirAccess.make_dir_recursive_absolute(sortie)
	env = Environment.new(); env.background_mode = Environment.BG_COLOR; env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.ambient_light_color = Color(0.78, 0.82, 0.9); env.ambient_light_energy = 0.55; env.background_mode = Environment.BG_COLOR
	var we := WorldEnvironment.new(); we.environment = env; root.add_child(we)
	sol = DirectionalLight3D.new(); sol.rotation_degrees = Vector3(-52, -35, 0); sol.light_energy = 1.25; sol.directional_shadow_max_distance = 600.0; root.add_child(sol)
	plan = MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(4000, 4000); plan.mesh = pm; var mt := StandardMaterial3D.new(); mt.albedo_color = Color(0.45, 0.5, 0.4); plan.material_override = mt; root.add_child(plan)
	cam = Camera3D.new(); cam.fov = 40.0; cam.far = 5000.0; cam.near = 0.05; root.add_child(cam); cam.current = true
	var res := {}
	for p in OS.get_environment("PROFILS").split(","):
		VegProfils.definir_plateforme("ANDROID" if p.begins_with("ANDROID") else "PC"); VegProfils.definir_profil_manuel(p)
		for a in OS.get_environment("TREES").split(","):
			var cle := "%s|%s" % [a, p]
			if not VegProfils.autorise(a, p):
				var t0 := VegProfils.instancier(a, p); res[cle] = {"exclu": true, "instancier_renvoie_null": t0 == null}; continue
			var t := VegProfils.instancier(a, p) as ArbreLod; t.position = Vector3(3.0, 0.0, -2.0); t.rotation.y = 0.7; root.add_child(t); await _fr(3)
			var c0 := t.centre_monde(); var aabb_h := 0.0; var tail := 0.0
			for m in (t.get_node("LOD0") as Node).find_children("*", "MeshInstance3D", true, false):
				var mi := m as MeshInstance3D; var bb: AABB = mi.global_transform * mi.get_aabb(); tail = maxf(tail, bb.size.length() * 0.5)
			tail = maxf(tail, 0.4)
			var dist: PackedFloat32Array = t.distances; var d0 := dist[0] * ArbreLod.echelle_distance; var d1 := dist[1] * ArbreLod.echelle_distance
			var r := {"distances_LOD": [d0, d1], "taille_demi_diag_m": snappedf(tail, 0.01), "nombre_lod": t.nombre_lod(), "gltf_par_lod": [t.gltf_lod(0), t.gltf_lod(1), t.gltf_lod(2)], "triangles_par_lod": [t.triangles_lod(0), t.triangles_lod(1), t.triangles_lod(2)],
				"textures_px": VegProfils.resolution_textures(t), "transparence_non_opaque": 0}
			for m in t.find_children("*", "MeshInstance3D", true, false):
				var mi2 := m as MeshInstance3D
				for s in mi2.mesh.get_surface_count():
					var bm := mi2.get_active_material(s) as BaseMaterial3D
					if bm and bm.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED: r["transparence_non_opaque"] += 1
			_mode_sweep(true)
			var dmin := maxf(1.3 * tail, 1.5); var dmax := d1 * 2.2; var N := 60; var ds: Array = []
			for i in N: ds.append(dmax * pow(dmin / dmax, float(i) / float(N - 1)))     # loin -> proche, pas logarithmique
			var app: Array = []; var ret: Array = []
			for dd in ds: app.append(await _mesure(t, dd, Vector3(0, 0.12, 1.0), true))
			var dsr := ds.duplicate(); dsr.reverse()
			for dd in dsr: ret.append(await _mesure(t, dd, Vector3(0, 0.12, 1.0), true))
			r["approche"] = app; r["eloignement"] = ret
			# lateral : la camera glisse de -2 a +2 tailles, a distance du LOD1
			var lat: Array = []; var dl := (d0 + d1) * 0.5; var dl2 := maxf(dl, 3.0 * tail)
			for i in 30:
				var x := lerpf(-2.0, 2.0, float(i) / 29.0) * tail * 1.5; _place(t, dl2); cam.position += Vector3(x, 0, 0); cam.look_at(t.centre_monde()); await _fr(2)
				var im := root.get_viewport().get_texture().get_image(); var sl := _sil(im); lat.append({"x": snappedf(x, 0.01), "aire": sl["aire"], "bw": sl["bw"], "bh": sl["bh"], "prims": _prims()})
			r["lateral"] = lat
			# orbite 360 a deux distances (LOD0 proche et LOD1 intermediaire)
			var orb := {}
			for nom in ["proche", "moyenne"]:
				var serie: Array = []; var dd2 := 2.2 * tail if nom == "proche" else maxf((d0 + d1) * 0.5, 3.0 * tail)
				for i in 36:
					var ang := TAU * float(i) / 36.0; var dir := Vector3(sin(ang), 0.12, cos(ang)); serie.append(await _mesure(t, dd2, dir))
				orb[nom] = serie
			r["orbite"] = orb
			# rotation de la camera sur place (360 deg) : l'arbre doit reapparaitre identique
			_place(t, 2.2 * tail); var base_pos := cam.position; var rot: Array = []
			for i in 25:
				cam.position = base_pos; cam.look_at(t.centre_monde()); cam.rotate_y(TAU * float(i) / 24.0); await _fr(2)
				rot.append({"i": i, "aire": _sil(root.get_viewport().get_texture().get_image())["aire"]})
			r["rotation_sur_place"] = rot
			# captures avant / pendant / apres chaque transition (decor + ombres)
			_mode_sweep(false)
			var caps := []
			for k in 2:
				var dk: float = [d0, d1][k]
				for etat in [["avant", 0.78], ["pendant", 1.0], ["apres", 1.25]]:
					_place(t, dk * float(etat[1])); await _fr(4); var f := "%s/%s_%s_T%d_%s.jpg" % [sortie, a, p, k, etat[0]]; root.get_viewport().get_texture().get_image().save_jpg(f, 0.9); caps.append(f.get_file())
			r["captures_transition"] = caps
			# changement de profil a chaud : position / echelle / rotation conservees, silhouette comparable
			var pb := OS.get_environment("PROFIL_BASCULE"); if pb == "": pb = "PC_LIGHT" if a == "jacaranda_tree" else ("ANDROID_1K" if p.begins_with("PC") else "PC_1K")
			_mode_sweep(true); var dm := maxf((d0 + d1) * 0.5, 3.0 * tail) * 0.6
			var avant := await _mesure(t, dm); var tr_av := t.global_transform; var sc_av := t.scale
			VegProfils.definir_profil_manuel(pb); VegProfils.definir_plateforme("ANDROID" if pb.begins_with("ANDROID") else "PC")
			var nb := VegProfils.rafraichir(self); await _fr(3)
			var apres_arbre: ArbreLod = null
			for n in get_nodes_in_group(VegProfils.GROUPE):
				if not (n as Node).is_queued_for_deletion() and n.get_meta("veg_arbre_id") == a: apres_arbre = n as ArbreLod
			var sw := {"vers": pb, "remplaces": nb, "arbre_present_apres": apres_arbre != null}
			if apres_arbre:
				var tr_ap := apres_arbre.global_transform; sw["position_conservee"] = tr_av.origin.is_equal_approx(tr_ap.origin); sw["rotation_conservee"] = tr_av.basis.is_equal_approx(tr_ap.basis); sw["echelle_conservee"] = sc_av.is_equal_approx(apres_arbre.scale)
				var ap := await _mesure(apres_arbre, dm); sw["aire_avant"] = avant["aire"]; sw["aire_apres"] = ap["aire"]; sw["ratio_aire"] = snappedf(float(ap["aire"]) / maxf(1.0, float(avant["aire"])), 0.001); sw["textures_px_apres"] = VegProfils.resolution_textures(apres_arbre)
			r["bascule_profil"] = sw
			if is_instance_valid(t): t.queue_free()
			await process_frame; await process_frame
			# on remet le profil de depart
			VegProfils.definir_profil_manuel(p); VegProfils.definir_plateforme("ANDROID" if p.begins_with("ANDROID") else "PC")
			res[cle] = r; print("FAIT ", cle, " t=", Time.get_ticks_msec() / 1000)
	var f := FileAccess.open("%s/resultats_lod.json" % sortie, FileAccess.WRITE); f.store_string(JSON.stringify(res)); f.close()
	print("RESULTAT_LOD ecrit ", sortie); quit()
