extends SceneTree
## Extreme occupancy: every gem of every house crowded onto one safe star, then
## a pile of twelve rivals on an open cell taken in a single move.
##   godot --path . --script res://tests/probe_stack.gd

var _scene
var _rig
var _rules


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	_scene = load("res://main.tscn").instantiate()
	root.add_child(_scene)
	for i in 6:
		await process_frame
	_scene._start_match(1)
	await create_timer(0.9).timeout
	_scene.hud.visible = false
	_rules = _scene.rules
	_rig = _scene.camera_rig
	_rig._speed = 9.0

	# --- every house, every gem, one safe star
	var star: int = LudoLayout.STAR_INDEX[0]
	for p in 4:
		var prog := posmod(star - LudoLayout.START_INDEX[p], 52)
		for t in 4:
			_rules.tokens[p][t] = prog
	_scene.board.sync(_rules)
	await create_timer(0.6).timeout
	var at := LudoLayout.cell_world(LudoLayout.TRACK[star])
	var far := 0.0
	var lo_scale := 9.0
	for p in 4:
		for t in 4:
			var tok: TokenView = _scene.board.tokens[p][t]
			far = maxf(far, maxf(absf(tok.position.x - at.x), absf(tok.position.z - at.z)) + 0.124 * tok.scale.x)
			lo_scale = minf(lo_scale, tok.scale.x)
	print("crowd of 16: furthest outline ", snappedf(far, 0.001), " of 0.22 half-cell, scale ", snappedf(lo_scale, 0.001))
	await _framing(at, 2.05, -42.0, 24.0)
	await _shot("crowd_sixteen.png")
	await _framing(at, 2.2, -90.0, 0.0)
	await _shot("crowd_sixteen_top.png")

	# --- four houses on one star: the everyday safe-cell meeting
	_rules.reset()
	for p in 4:
		_rules.tokens[p][0] = posmod(star - LudoLayout.START_INDEX[p], 52)
	_scene.board.sync(_rules)
	await create_timer(0.6).timeout
	print("crowd of 4: scale ", snappedf(_scene.board.tokens[0][0].scale.x, 0.001))
	await _framing(at, 2.2, -90.0, 0.0)
	await _shot("crowd_four_top.png")
	await _framing(at, 1.95, -40.0, 24.0)
	await _shot("crowd_four.png")

	# --- twelve rivals on an open cell, taken whole
	_rules.reset()
	var open_idx := 2
	for p in [1, 2, 3]:
		var prog := posmod(open_idx - LudoLayout.START_INDEX[p], 52)
		for t in 4:
			_rules.tokens[p][t] = prog
	var own := posmod(open_idx - LudoLayout.START_INDEX[0], 52)
	_rules.tokens[0][0] = own
	_rules.tokens[0][1] = own
	_rules.tokens[0][2] = own
	_rules.tokens[0][3] = own - 1
	_rules.current = 0
	_scene.board.sync(_rules)
	await create_timer(0.6).timeout
	var cell := LudoLayout.cell_world(LudoLayout.TRACK[open_idx])
	await _framing(cell, 2.35, -42.0, 24.0)
	await _shot("crowd_open.png")
	var ev: Dictionary = _rules.apply_move(0, 3, 1)
	print("open cell safe? ", _rules.is_safe(0, own), "  captures ", ev["captured"].size())
	await _scene.board.play_move(ev, _rules)
	await create_timer(0.4).timeout
	await _shot("crowd_captured.png")
	quit()


func _framing(at: Vector3, dist: float, pitch: float, yaw: float) -> void:
	_rig.target_pivot = at + Vector3(0, 0.14, 0)
	_rig.target_dist = dist
	_rig.target_pitch = deg_to_rad(pitch)
	_rig.target_yaw = deg_to_rad(yaw)
	await create_timer(1.05).timeout


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("saved ", name)
