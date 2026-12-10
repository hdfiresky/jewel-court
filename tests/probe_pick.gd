extends SceneTree
## Verifies that a token can be picked from screen space with the real camera.
##   godot --path . --script res://tests/probe_pick.gd

func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 6:
		await process_frame
	scene._start_match(1)
	await create_timer(1.4).timeout
	var r: LudoRules = scene.rules
	r.tokens[0][0] = 5
	r.tokens[0][1] = 12
	scene.board.sync(r)
	await create_timer(0.4).timeout
	var cam: Camera3D = scene.camera_rig.cam
	var ok := 0
	for t in 2:
		var token: TokenView = scene.board.tokens[0][t]
		var at := cam.unproject_position(token.global_position + Vector3(0, 0.22, 0))
		var hit: TokenView = scene.board.pick(cam, at)
		print("token ", t, " screen ", at, " -> ", hit.name if hit else "null")
		if hit == token:
			ok += 1
	# and a click far from any token must miss
	var miss: TokenView = scene.board.pick(cam, Vector2(80, 700))
	print("empty space -> ", miss.name if miss else "null")
	print("picks ok ", ok, "/2")
	quit()
