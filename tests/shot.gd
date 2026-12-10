extends SceneTree
## Renders menu and match stills.  godot --path . --script res://tests/shot.gd

const OUT := "res://docs/"


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 8:
		await process_frame
	await create_timer(1.0).timeout
	await _save("shot_menu.png")

	scene._start_match(1)
	await create_timer(2.0).timeout
	await _save("shot_game.png")
	quit()


func _save(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.save_png(ProjectSettings.globalize_path(OUT + name))
	print("saved ", name, " ", img.get_size())
