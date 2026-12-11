extends SceneTree
## Yard staging: weapons on the stone, then one fighter stoops and takes its own.
##   godot --path . --resolution 1568x720 --script res://tests/probe_yard_weapon.gd

func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 6:
		await process_frame
	scene._start_match(1, [0])
	await create_timer(1.6).timeout
	var board = scene.board
	for p in 4:
		for t in 4:
			var tok = board.tokens[p][t]
			if t == 0:
				print("p", p, " sword weapon ", tok.has_weapon(), " armed ", tok._armed,
					" prop ", tok._prop != null)
	await _save("yard_full.png")

	var mage = board.tokens[0][2]
	print("mage has weapon ", mage.has_weapon())
	mage.pick_up(1.9)
	print("mage pickup returned at once")

	var token = board.tokens[0][0]
	scene.camera_rig.inspect(token, token.heading())
	await create_timer(1.6).timeout
	await _save("yard_weapon.png")

	token.pick_up(1.9)
	await create_timer(1.1).timeout
	await _save("yard_pickup.png")
	await create_timer(1.2).timeout
	print("after pickup: armed ", token._armed, " hand ",
		token._skeleton.get_bone_pose_scale(token._weapon_bone),
		" prop shown ", token._prop.visible)
	await _save("yard_armed.png")
	quit()


func _save(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("saved ", name)
