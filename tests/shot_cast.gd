extends SceneTree
## One still per house: its four classes together in their yard.
##   godot --path . --script res://tests/shot_cast.gd

const OUT := "res://docs/"


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 8:
		await process_frame
	scene._start_match(1)
	scene.hud.visible = false
	await create_timer(1.2).timeout
	var rig = scene.camera_rig
	for p in 4:
		var centre := Vector3.ZERO
		for t in 4:
			centre += scene.board.tokens[p][t].position
		centre /= 4.0
		rig.follow_target = null
		rig.target_pivot = centre + Vector3(0, 0.30, 0)
		rig.target_dist = 3.6
		rig.target_pitch = deg_to_rad(-38.0)
		rig.target_yaw = 0.35 + p * TAU / 4.0
		rig._drift = false
		rig._speed = 9.0
		await create_timer(1.1).timeout
		await _save("cast_house_%d.png" % p)
	quit()


func _save(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.save_png(ProjectSettings.globalize_path(OUT + name))
	print("saved ", name, " ", img.get_size())
