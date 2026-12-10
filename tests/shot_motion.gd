extends SceneTree
## Grabs three frames in the middle of an AI move, to check the motion.
##   godot --path . --script res://tests/shot_motion.gd

func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 6:
		await process_frame
	scene._start_match(0)
	var guard := 0
	while scene.state != 4 and guard < 900:
		guard += 1
		await process_frame
	print("animating at state ", scene.state, " roll ", scene.last_roll)
	for k in 3:
		await create_timer(0.17).timeout
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/motion_%d.png" % k))
		print("saved motion_", k)
	quit()
