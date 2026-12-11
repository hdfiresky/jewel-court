extends SceneTree
## Two fingers on the board should zoom, never orbit.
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
		" yaw ", snappedf(rig.user_yaw, 0.0001))
	_touch(0, 600, 400, true)
	_touch(1, 900, 400, true)
	await process_frame
	for k in 24:
		_drag(0, 600 - k * 4, 400)
		_drag(1, 900 + k * 4, 400)
		await process_frame
	_touch(0, 504, 400, false)
	_touch(1, 996, 400, false)
	await create_timer(0.7).timeout
	print("after:  zoom ", snappedf(rig.user_zoom, 0.001), " dist ", snappedf(rig.dist, 0.01),
		" want ", snappedf(rig.target_dist, 0.01), " yaw ", snappedf(rig.user_yaw, 0.0001))
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.save_png(ProjectSettings.globalize_path("res://docs/layout_pinch.png"))
	print("saved layout_pinch.png")
	quit()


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
	e.relative = Vector2(4, 0)
	Input.parse_input_event(e)
