extends SceneTree
## Lanceur automatique : env PROFILS (liste), NOMBRES (liste), ESPECES (liste ou 'toutes'). Imprime une ligne MULTI {json} par configuration.
func _init() -> void: root.size = Vector2i(640, 480); _go.call_deferred()
func _go() -> void:
	var especes := OS.get_environment("ESPECES").split(",") if OS.get_environment("ESPECES") != "" else PackedStringArray()
	for p in OS.get_environment("PROFILS").split(","):
		for nb in OS.get_environment("NOMBRES").split(","):
			var t := TestMultiInstances.new(); t.profil = p; t.nombre = int(nb)
			if especes.size() > 0: t.especes = especes
			root.add_child(t); t.construire(); var r: Dictionary = await t.mesurer(int(OS.get_environment("FRAMES")) if OS.get_environment("FRAMES") != "" else 4); r["especes_liste"] = Array(t.especes); print("MULTI ", JSON.stringify(r)); t.queue_free(); await process_frame; await process_frame
	quit()
