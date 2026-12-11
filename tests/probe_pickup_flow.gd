extends SceneTree
## The spawn beat in the game camera: stoop, take the weapon, rise.
##   godot --path . --resolution 1568x720 --script res://tests/probe_pickup_flow.gd

func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 6:
		await process_frame
	scene._start_match(1, [0])
	await create_timer(1.4).timeout
	var board = scene.board
	var token = board.tokens[1][0]
	scene.camera_rig.cinematic = true
	scene.camera_rig.follow(token)
	token.pick_up(1.9)
	await create_timer(0.75).timeout
	await _save("pickup_1_kneel.png")
	await create_timer(0.5).timeout
	await _save("pickup_2_lift.png")
	await create_timer(0.9).timeout
	print("armed ", token._armed, " hand ", token._skeleton.get_bone_pose_scale(token._weapon_bone))
	await _save("pickup_3_risen.png")
	quit()


func _save(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("saved ", name)
