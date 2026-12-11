extends SceneTree
## Prove the ranged capture: an archer (1) or mage (2) six cells from a pile of five
## enemies kills from where it stands, then walks onto the emptied cell.
##   godot --path . --resolution 1568x720 --script res://tests/probe_ranged.gd -- 1

const MARKS := [0.00, 0.30, 0.55, 0.85, 1.50, 2.40, 3.60, 4.80]

var cls := 1
var house := 0
var scene
var rig
var token


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		cls = int(args[0])
	if args.size() > 1:
		house = int(args[1])
	call_deferred("_go")


func _go() -> void:
	scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 8:
		await process_frame
	scene._start_match(1, [house])
	await create_timer(1.0).timeout
	scene.hud.visible = false
	var r: LudoRules = scene.rules
	# emerald's chosen fighter six cells short of an open cell; ruby and amber are piled
	# on it, five victims in total: the extreme case for one volley
	r.tokens[house][cls] = 24
	for t in 4:
		if t != cls:
			r.tokens[house][t] = -1
	# fill the landing cell from the other houses: two, two and one fighter, the extreme
	# pile one capture can sweep
	var idx: int = (LudoLayout.START_INDEX[house] + 30) % 52
	var others := []
	for p in 4:
		if p != house:
			others.append(p)
	var quotas := [2, 2, 1]
	for n in others.size():
		var op: int = others[n]
		var q: int = posmod(idx - LudoLayout.START_INDEX[op], 52)
		for t in 4:
			r.tokens[op][t] = q if (q <= 50 and t < quotas[n]) else -1
	scene.board.sync(r)
	token = scene.board.tokens[house][cls]

	rig = scene.camera_rig
	rig._speed = 9.0
	rig.target_pivot = token.position.lerp(LudoLayout.cell_world(LudoLayout.progress_cell(house, 30)), 0.5) + Vector3(0, 0.2, 0)
	rig.target_pitch = deg_to_rad(-34.0)
	rig.target_dist = 5.4
	rig.target_yaw = 0.0
	rig._drift = false
	await create_timer(1.6).timeout
	print("ranged? ", token.is_ranged(), " kind ", token.shot_kind(),
		" start ", token.position, " target ",
		LudoLayout.cell_world(LudoLayout.progress_cell(house, 30)))
	await _shot("ranged_h%dc%d_m0.png" % [house, cls])

	var ev: Dictionary = r.apply_move(house, cls, 6)
	print("captured ", ev["captured"].size(), " victims ", ev["captured"],
		" roll cells ", ev["steps"].size())
	var t0 := Time.get_ticks_msec()
	scene.board.play_move(ev, r)
	for i in range(1, MARKS.size()):
		var wait_ms := int(MARKS[i] * 1000.0) - (Time.get_ticks_msec() - t0)
		if wait_ms > 0:
			await create_timer(wait_ms / 1000.0).timeout
		print("t ", snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.01),
			" attacker ", token.position)
		await _shot("ranged_h%dc%d_m%d.png" % [house, cls, i])
	print("end progress ", r.token_progress(house, cls), " victims ", ev["captured"].size())
	quit()


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("saved ", name)
