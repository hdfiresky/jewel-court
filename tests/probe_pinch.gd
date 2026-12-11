extends SceneTree
## Two fingers zoom and walk the court, one finger orbits once zoomed out.
##   godot --path . --resolution 1568x720 --script res://tests/probe_pinch.gd

func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 6:
		await process_frame
	scene._start_match(1)
	await create_timer(1.0).timeout
	var rig: CameraRig = scene.camera_rig
	print("before: zoom ", snappedf(rig.user_zoom, 0.001), " dist ", snappedf(rig.dist, 0.01),
		" pan ", rig.user_pan)

	_pinch_apart()
	await create_timer(0.6).timeout
	_pinch_apart()
	await create_timer(1.2).timeout
	print("zoomed: zoom ", snappedf(rig.user_zoom, 0.001), " dist ", snappedf(rig.dist, 0.01))
	await _save("layout_zoom_close.png")

	# both fingers drifting left walks the court under them
	_touch(0, 700, 380, true)
	_touch(1, 900, 380, true)
	await process_frame
	for k in 18:
		_drag(0, 700 - k * 12, 380)
		_drag(1, 900 - k * 12, 380)
		await process_frame
	_touch(0, 484, 380, false)
	_touch(1, 684, 380, false)
	await create_timer(1.0).timeout
	print("panned: pan ", rig.user_pan, " pivot ", rig.pivot,
		" yaw ", snappedf(rig.user_yaw, 0.0001))
	await _save("layout_zoom_panned.png")
	quit()


func _pinch_apart() -> void:
	_touch(0, 600, 360, true)
	_touch(1, 900, 360, true)
	for k in 24:
		_drag(0, 600 - k * 6, 360)
		_drag(1, 900 + k * 6, 360)
		pass
	_touch(0, 456, 360, false)
	_touch(1, 1044, 360, false)


func _touch(index: int, x: float, y: float, pressed: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.index = index
	e.position = Vector2(x, y)
	e.pressed = pressed
	Input.parse_input_event(e)


func _drag(index: int, x: float, y: float) -> void:
	var e := InputEventScreenDrag.new()
	e.index = index
	e.position = Vector2(x, y)
	e.relative = Vector2(6, 0)
	Input.parse_input_event(e)


func _save(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("saved ", name)
