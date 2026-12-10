extends SceneTree
## Close look at the altar, the heartstone and the finished gems.
##   godot --path . --script res://tests/shot_close.gd

func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 6:
		await process_frame
	scene._start_match(1)
	await create_timer(1.0).timeout
	var r: LudoRules = scene.rules
	for p in 4:
		for t in 4:
			r.tokens[p][t] = 52 + t if t < 3 else -1
	r.tokens[0] = [56, 55, 52, 3]
	r.tokens[1] = [56, 54, 51, -1]
	r.tokens[2] = [53, 52, -1, -1]
	scene.board.sync(r)
	var rig = scene.camera_rig
	rig.target_pivot = Vector3(0.0, 0.42, 0.0)
	rig.target_dist = 5.2
	rig.target_pitch = deg_to_rad(-34)
	rig.target_yaw = deg_to_rad(28)
	rig._speed = 6.0
	await create_timer(2.2).timeout
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/close_heart.png"))
	print("saved close_heart.png")
	quit()
