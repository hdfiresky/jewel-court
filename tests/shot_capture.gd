extends SceneTree
## Frame-by-frame record of a capture: the attacker strikes, the rival falls, the
## camera pushes in and the body fades back to its yard.
##   godot --path . --script res://tests/shot_capture.gd

const MARKS := [0.00, 0.35, 0.70, 1.05, 1.35, 1.70, 2.00, 2.35]

var scene
var rig


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 8:
		await process_frame
	scene._start_match(1)
	await create_timer(0.9).timeout
	scene.hud.visible = false
	var r: LudoRules = scene.rules
	# emerald one step short of an open cell; a ruby gem stands on it
	r.tokens[0][3] = 29
	r.tokens[1][0] = posmod(31 - LudoLayout.START_INDEX[1], 52)
	for p in [0, 1]:
		for t in 4:
			if (p == 0 and t == 3) or (p == 1 and t == 0):
				continue
			r.tokens[p][t] = -1
	scene.board.sync(r)

	rig = scene.camera_rig
	rig._speed = 9.0
	rig.target_pivot = Vector3(0.2, 0.15, 0.0)
	rig.target_yaw = 0.0
	rig.target_pitch = deg_to_rad(-62.0)
	rig.target_dist = 9.6
	await create_timer(1.7).timeout
	var cell := LudoLayout.cell_world(LudoLayout.TRACK[31])
	var base := LudoLayout.base_slot(1, 0)
	print("cell screen ", rig.cam.unproject_position(cell + Vector3(0, 0.4, 0)),
		"  base screen ", rig.cam.unproject_position(base + Vector3(0, 0.4, 0)))
	await _shot("cap_m0.png")

	var ev: Dictionary = r.apply_move(0, 3, 1)
	print("captured ", ev["captured"], "  cell safe? ", r.is_safe(0, 30),
		"  victim yard? ", r.token_progress(1, 0) == -1)
	var t0 := Time.get_ticks_msec()
	scene.board.play_move(ev, r)
	for i in range(1, MARKS.size()):
		var wait_ms := int(MARKS[i] * 1000.0) - (Time.get_ticks_msec() - t0)
		if wait_ms > 0:
			await create_timer(wait_ms / 1000.0).timeout
		await _shot("cap_m%d.png" % i)
	print("rake end state ", scene.state, " ruby yard ", r.token_progress(1, 0))
	quit()


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("shot ", name, " cam ", snappedf(rig.dist, 0.01),
		" duel ", snappedf(rig._duel_time, 0.01))
