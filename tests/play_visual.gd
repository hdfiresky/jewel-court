extends SceneTree
## Plays the game with real mouse clicks and photographs every step.
##   godot --path . --script res://tests/play_visual.gd --resolution 1600x900

var scene: Node


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 10:
		await process_frame
	await _shot("play_1_menu.png")
	print("menu up: ", scene.menu.visible, " state ", scene.state)

	# --- press TAKE THE COURT -------------------------------------------
	var play := _button(scene.menu, "TAKE THE COURT")
	print("play button ", play.get_global_rect())
	await _click(play.get_global_rect().get_center())
	await _wait_state(1, 3.0)
	print("after start: state ", scene.state, " hud ", scene.hud.visible, " menu ", scene.menu.visible)
	await _shot("play_2_turn.png")

	# --- make the next roll a six, then click ROLL ------------------------
	var seed := _seed_for_six()
	scene.rng.seed = seed
	print("seeded ", seed, " -> first roll ", _first_roll(seed))
	await _click(scene.hud._roll_btn.get_global_rect().get_center())
	await create_timer(0.42).timeout
	await _shot("play_3_die.png")
	await _wait_state(3, 8.0)
	await create_timer(0.25).timeout
	print("rolled ", scene.last_roll, " state ", scene.state,
		" moves ", scene.rules.legal_moves(0, scene.last_roll))
	await _shot("play_4_rolled.png")

	# --- click a gem ------------------------------------------------------
	await create_timer(0.4).timeout
	var token: TokenView = scene.board.tokens[0][0]
	var at: Vector2 = scene.camera_rig.cam.unproject_position(token.global_position + Vector3(0, 0.22, 0))
	print("gem at screen ", at, " state ", scene.state)
	await _shot("play_5_select.png")
	await _click(at)
	await create_timer(0.34).timeout
	await _shot("play_6_move.png")
	await create_timer(1.8).timeout
	print("after move: state ", scene.state, " progress ", scene.rules.token_progress(0, 0),
		" log '", scene.hud._log_label.text, "' pips ", scene.rules.finished)
	await _shot("play_7_after.png")
	quit()


# ---------------------------------------------------------------- helpers
func _button(root_node: Node, text: String) -> Button:
	for b in root_node.find_children("*", "Button", true, false):
		if (b as Button).text.contains(text):
			return b
	return null


func _seed_for_six() -> int:
	for s in range(1, 4000):
		if _first_roll(s) == 6:
			return s
	return 1


func _first_roll(s: int) -> int:
	var r := RandomNumberGenerator.new()
	r.seed = s
	return r.randi_range(1, 6)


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
