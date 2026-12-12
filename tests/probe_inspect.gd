extends SceneTree
## Tap a fighter to look at it head to toe, then zoom right in on it; and check the
## house picker hands the seats to the right houses.
##   godot --path . --resolution 1568x720 --script res://tests/probe_inspect.gd

func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 6:
		await process_frame

	# menu: set two thrones and check the picker hands the seats to the right houses
	scene.menu._select_count(2)
	scene.menu._on_seat(0)
	print("seats after cycle: ", scene.menu.seats.slice(0, 2), " humans ", scene.menu.humans)
	scene.menu._on_role(1)
	print("one human: ", scene.menu.humans, " roles ",
		scene.menu.human_seats.slice(0, 2), " helper ", scene.menu._helper.text)

	scene._start_match(1, [0], [2])
	await create_timer(1.2).timeout
	var rig: CameraRig = scene.camera_rig
	print("match seats ", scene.seats, " rivals ", scene.rivals, " is_human(0) ", scene.is_human(0),
		" is_human(1) ", scene.is_human(1), " is_human(2) ", scene.is_human(2))
	print("rest: dist ", snappedf(rig.dist, 0.01), " zoom ", rig.user_zoom)

	var token = scene.board.tokens[0][1]
	var at: Vector2 = rig.cam.unproject_position(token.global_position)
	print("token screen ", at, " heading ", snappedf(token.heading(), 0.01))
	scene._click(at)
	await create_timer(1.4).timeout
	print("inspect: target ", rig.inspect_target != null, " dist ", snappedf(rig.dist, 0.01))
	var head: Vector2 = rig.cam.unproject_position(token.global_position + Vector3(0, 0.80, 0))
	var feet: Vector2 = rig.cam.unproject_position(token.global_position)
	print("figure px: top ", snappedf(head.y, 1), " bottom ", snappedf(feet.y, 1),
		" height ", snappedf(feet.y - head.y, 1), " x ", snappedf(head.x, 1))
	await _save("layout_inspect.png")

	# two pinches closer: the fighter should fill the frame, head to toe
	rig.zoom(0.62)
	rig.zoom(0.62)
	await create_timer(1.0).timeout
	print("inspect close: dist ", snappedf(rig.dist, 0.01))
	await _save("layout_inspect_close.png")

	# zoom all the way out, a tap on the cloth returns to the court
	scene._click(Vector2(30, 690))
	await create_timer(1.2).timeout
	print("back: inspecting ", rig.is_inspecting(), " dist ", snappedf(rig.dist, 0.01))
	await _save("layout_inspect_back.png")
	quit()


func _save(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("saved ", name)
