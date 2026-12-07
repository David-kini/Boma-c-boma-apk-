extends SceneTree
## E11 : rendu des 6 versions d'un arbre dans les memes conditions (meme camera, meme lumiere), mesures de rendu Godot (draw calls, primitives, memoire).
## env : TREE, SORTIE, TMPB (silhouettes), TAIL (plus grande dimension en m)
const VERS := ["PC_2K", "PC_1K", "PC_LIGHT", "ANDROID_2K", "ANDROID_1K", "ANDROID_LIGHT"]
func _init() -> void:
	root.size = Vector2i(960, 720); _go.call_deferred()
func _fr(n := 6) -> void:
	for i in n: await process_frame
	await RenderingServer.frame_post_draw
func _info() -> Dictionary:
	return {"draw_calls": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), "primitives": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		"objets": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME), "mem_video_MB": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0, 0.1),
		"mem_textures_MB": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0, 0.1), "mem_buffers_MB": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576.0, 0.1)}
func _go() -> void:
	var tree := OS.get_environment("TREE"); var sortie := OS.get_environment("SORTIE"); var tmpb := OS.get_environment("TMPB"); var tail := float(OS.get_environment("TAIL"))
	DirAccess.make_dir_recursive_absolute(sortie); DirAccess.make_dir_recursive_absolute(tmpb)
	var env := Environment.new(); env.background_mode = Environment.BG_COLOR; env.background_color = Color(0.74, 0.80, 0.88)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.ambient_light_color = Color(0.78, 0.82, 0.90); env.ambient_light_energy = 0.55
	var we := WorldEnvironment.new(); we.environment = env; root.add_child(we)
	var sol := DirectionalLight3D.new(); sol.rotation_degrees = Vector3(-52, -35, 0); sol.light_energy = 1.25; sol.shadow_enabled = true; sol.directional_shadow_max_distance = 600.0; root.add_child(sol)
	var plan := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(3000, 3000); plan.mesh = pm
	var mat := StandardMaterial3D.new(); mat.albedo_color = Color(0.45, 0.50, 0.40); mat.roughness = 1.0; plan.material_override = mat; root.add_child(plan)
	var cam := Camera3D.new(); cam.fov = 40.0; cam.far = 6000.0; cam.near = 0.05; root.add_child(cam); cam.current = true
	var h := tail * 0.8; var res := {}
	var feu_cible := Vector3.ZERO
	for ver in VERS:
		var t0 := Time.get_ticks_msec()
		var ps: PackedScene = load("res://VEGETATION/%s/%s/%s_%s.tscn" % [tree, ver, tree, ver])
		if ps == null: print("ERREUR_CHARGE ", tree, ver); continue
		var arbre: Node3D = ps.instantiate(); root.add_child(arbre); await _fr(3); var tl := Time.get_ticks_msec() - t0
		var dist: PackedFloat32Array = arbre.distances
		var a := AABB(); var p := true
		for mi in arbre.find_children("LOD0", "Node3D", false, false)[0].find_children("*", "MeshInstance3D", true, false):
			var b: AABB = mi.global_transform * mi.get_aabb(); a = b if p else a.merge(b); p = false
		h = a.size.y; var ctr := Vector3(0, h * 0.5, 0); var d0: float = dist[0]; var d1: float = dist[1] if dist.size() > 1 else d0 * 3.0
		var vues := {"1_face": [Vector3(0, 0, 1), tail * 1.9 + 0.3], "2_profil": [Vector3(1, 0, 0), tail * 1.9 + 0.3], "3_arriere": [Vector3(0, 0, -1), tail * 1.9 + 0.3],
			"5_moyenne": [Vector3(0, 0, 1), (d0 + d1) * 0.5 if dist.size() > 1 else d0 * 1.8], "6_eloignee": [Vector3(0, 0, 1), d1 * 1.5], "7_transition": [Vector3(0, 0, 1), d0 * 1.0]}
		res[ver] = {"charge_ms": tl, "distances_LOD_m": Array(dist), "vues": {}}
		for k in vues:
			var v: Array = vues[k]; var pos: Vector3 = ctr + (v[0] as Vector3) * (v[1] as float) + Vector3(0, tail * 0.1 if (v[1] as float) < d0 else 0.0, 0)
			cam.position = pos; cam.look_at(ctr); sol.shadow_enabled = true; plan.visible = true; env.background_color = Color(0.74, 0.80, 0.88); await _fr(8)
			root.get_viewport().get_texture().get_image().save_jpg("%s/%s_%s_%s.jpg" % [sortie, tree, ver, k], 0.9)
			var i1 := _info(); sol.shadow_enabled = false; await _fr(3); var i2 := _info()
			res[ver]["vues"][k] = {"dist_m": snappedf(ctr.distance_to(pos), 0.1), "avec_ombres": i1, "sans_ombres": i2}
			if k in ["1_face", "5_moyenne", "6_eloignee"]:
				plan.visible = false; env.background_color = Color(0.5, 0.5, 0.5); await _fr(3)
				root.get_viewport().get_texture().get_image().save_png("%s/%s_%s_%s.png" % [tmpb, tree, ver, k])
		# gros plan feuilles : meme point pour les 6 versions (fixe par la 1re version rendue)
		if feu_cible == Vector3.ZERO:
			var cible := Vector3(0, h * 0.65, a.size.z * 0.5); var dm := 1e18
			for mi in arbre.find_children("LOD0", "Node3D", false, false)[0].find_children("*", "MeshInstance3D", true, false):
				var v: PackedVector3Array = mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]; var stp := maxi(1, v.size() / 5000)
				for i in range(0, v.size(), stp):
					var w: Vector3 = mi.global_transform * v[i]; var dd := w.distance_squared_to(cible)
					if dd < dm: dm = dd; feu_cible = w
		var dc := clampf(tail * 0.10, 0.18, 1.6)
		cam.position = feu_cible + Vector3(0, dc * 0.1, dc); cam.look_at(feu_cible); sol.shadow_enabled = true; plan.visible = true; env.background_color = Color(0.74, 0.80, 0.88); await _fr(8)
		root.get_viewport().get_texture().get_image().save_jpg("%s/%s_%s_4_feuilles.jpg" % [sortie, tree, ver], 0.9)
		arbre.queue_free(); await process_frame
	print("RES ", JSON.stringify({"arbre": tree, "versions": res}))
	quit()
