extends SceneTree
## Two crowded-cell laws, played through real clicks and a real die roll:
##   safe   — a star packed with rivals captures nobody
##   attack — an open cell packed with rivals is swept clean
##   godot --path . --script res://tests/play_crowd.gd --resolution 1600x900 -- safe
##   godot --path . --script res://tests/play_crowd.gd --resolution 1600x900 -- attack

var scene
var mode := "safe"


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		mode = args[0]
	scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 10:
		await process_frame
	scene._start_match(1)
	await create_timer(0.8).timeout

	var r: LudoRules = scene.rules
	var star: int = LudoLayout.STAR_INDEX[0]
	var target := 2 if mode == "attack" else star
	for p in [1, 2, 3]:
		var prog := posmod(target - LudoLayout.START_INDEX[p], 52)
		for t in 4:
			r.tokens[p][t] = prog
	var own := posmod(target - LudoLayout.START_INDEX[0], 52)
	r.tokens[0][3] = own - 1
	# a second legal move, so the app waits for a click instead of auto-running
	r.tokens[0][2] = own - 1 if mode == "attack" else own - 2
	scene.board.sync(r)
	await create_timer(0.5).timeout
	await _shot("crowd_%s_0.png" % mode)
	print("stage: target ", target, " own ", own, " safe? ", r.is_safe(0, own))

	# roll a one, through the HUD button
	var seed := 1
	while _first_roll(seed) != 1:
		seed += 1
	scene.rng.seed = seed
	await _click(scene.hud._roll_btn.get_global_rect().get_center())
	await _wait_state(3, 6.0)
	await create_timer(1.2).timeout
	print("rolled ", scene.last_roll, " state ", scene.state, " moves ", r.legal_moves(0, scene.last_roll))
	await _shot("crowd_%s_1.png" % mode)

	# click the gem that stands one step short
	var token: TokenView = scene.board.tokens[0][3]
	await create_timer(0.4).timeout
	var at: Vector2 = scene.camera_rig.cam.unproject_position(token.global_position + Vector3(0, 0.20, 0))
	print("gem screen ", at)
	await _click(at)
	await create_timer(0.95).timeout
	await _shot("crowd_%s_2.png" % mode)
	await create_timer(1.6).timeout
	var alive := 0
	for p in [1, 2, 3]:
		for t in 4:
			if r.token_progress(p, t) >= 0:
				alive += 1
	print("result: state ", scene.state, " landed ", r.token_progress(0, 3), " rivals alive ", alive,
		" captures ", r.captures[0], " log '", scene.hud._log_label.text, "'")
	await _shot("crowd_%s_2.png" % mode)

	# straight down on the contested square, after the dust settles. Bumping the
	# match id stops the next turn from stealing the camera back.
	scene.match_id += 1
	var focus := LudoLayout.cell_world(LudoLayout.TRACK[target])
	scene.camera_rig.target_pivot = focus
	scene.camera_rig.target_yaw = 0.0
	scene.camera_rig.target_pitch = deg_to_rad(-90.0)
	scene.camera_rig.target_dist = 2.4
	scene.camera_rig._speed = 9.0
	await create_timer(1.4).timeout
	await _shot("crowd_%s_3.png" % mode)
	quit()


func _first_roll(s: int) -> int:
	var g := RandomNumberGenerator.new()
	g.seed = s
	return g.randi_range(1, 6)


func _click(pos: Vector2) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = pos
	Input.parse_input_event(motion)
	await process_frame
	var down := InputEventMouseButton.new()
	down.button_index = MOUSE_BUTTON_LEFT
	down.pressed = true
	down.position = pos
	Input.parse_input_event(down)
	await process_frame
	var up := InputEventMouseButton.new()
	up.button_index = MOUSE_BUTTON_LEFT
	up.pressed = false
	up.position = pos
	Input.parse_input_event(up)
	await process_frame
	await create_timer(0.12).timeout


func _wait_state(target: int, budget: float) -> void:
	var t0 := Time.get_ticks_msec()
	while scene.state != target and (Time.get_ticks_msec() - t0) / 1000.0 < budget:
		await process_frame


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("shot ", name)
