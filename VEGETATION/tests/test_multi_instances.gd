extends Node3D
class_name TestMultiInstances
## Scene de test MULTI-INSTANCES, independante de la ville : place N arbres (une espece ou un melange) sur une grille jitteree et mesure le cout de rendu.
## Parametres : profil (PC_2K...), nombre, especes (liste d'ids), espacement (m). Camera au sol, regardant le champ d'arbres.
@export var profil := "PC_2K"
@export var nombre := 100
@export var especes: PackedStringArray = PackedStringArray(["jacaranda_tree", "searsia_burchellii", "searsia_lucida", "pachira_aquatica_01", "shrub_01", "shrub_02", "shrub_04"])
@export var espacement := 14.0
@export var auto := false   # true : la scene se construit toute seule (lancement direct depuis l'editeur)
var _cam: Camera3D
func _ready() -> void:
	if auto: construire()
func construire() -> void:
	var env := Environment.new(); env.background_mode = Environment.BG_COLOR; env.background_color = Color(0.74, 0.80, 0.88); env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.ambient_light_color = Color(0.78, 0.82, 0.9); env.ambient_light_energy = 0.55
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
	var sol := DirectionalLight3D.new(); sol.rotation_degrees = Vector3(-52, -35, 0); sol.light_energy = 1.25; sol.shadow_enabled = true; sol.directional_shadow_max_distance = 400.0; add_child(sol)
	var plan := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(4000, 4000); plan.mesh = pm; var m := StandardMaterial3D.new(); m.albedo_color = Color(0.45, 0.5, 0.4); plan.material_override = m; add_child(plan)
	var rng := RandomNumberGenerator.new(); rng.seed = 20261207
	var cote := int(ceil(sqrt(float(nombre)))); var k := 0
	for i in cote:
		for j in cote:
			if k >= nombre: break
			var id := especes[k % especes.size()]; var a := VegProfils.instancier(id, profil)
			a.position = Vector3((i - cote / 2.0) * espacement + rng.randf_range(-4, 4), 0, -j * espacement - 20 + rng.randf_range(-4, 4)); a.rotation.y = rng.randf() * TAU; add_child(a); k += 1
	_cam = Camera3D.new(); _cam.fov = 60; _cam.far = 3000.0; _cam.position = Vector3(0, 6.0, 8.0); _cam.rotation_degrees = Vector3(-6, 0, 0); add_child(_cam); _cam.current = true
func mesurer(frames := 6) -> Dictionary:
	var vp := get_viewport().get_viewport_rid(); RenderingServer.viewport_set_measure_render_time(vp, true)
	for i in 4: await get_tree().process_frame
	var t0 := Time.get_ticks_usec(); var cpu := 0.0; var gpu := 0.0; var n := 0
	for i in frames:
		await get_tree().process_frame; await RenderingServer.frame_post_draw; cpu += RenderingServer.viewport_get_measured_render_time_cpu(vp); gpu += RenderingServer.viewport_get_measured_render_time_gpu(vp); n += 1
	var wall := (Time.get_ticks_usec() - t0) / 1000.0 / n
	return {"profil": profil, "nombre": nombre, "especes": especes.size(), "draw_calls": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), "primitives": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		"objets": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME), "mem_video_MB": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0, 0.1),
		"mem_textures_MB": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0, 0.1), "mem_buffers_MB": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576.0, 0.1),
		"mem_statique_MB": snappedf(Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, 0.1), "temps_cpu_rendu_ms": snappedf(cpu / n, 0.01), "temps_gpu_rendu_ms": snappedf(gpu / n, 0.01), "temps_image_mur_ms": snappedf(wall, 0.1)}
