extends SceneTree
## Help and pause panels.  godot --path . --script res://tests/shot_ui.gd

func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 6:
		await process_frame
	scene.help.open()
	await create_timer(0.8).timeout
	await _save("shot_help.png")
	scene._on_help_closed()
	scene.help.close()
	scene._start_match(1)
	await create_timer(1.0).timeout
	scene._open_pause()
	await create_timer(0.6).timeout
	await _save("shot_pause.png")
	quit()


func _save(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("saved ", name)
