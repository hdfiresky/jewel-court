extends SceneTree
## Prove every class of one house has a whole body: inspect each fighter at close range
## and save a still. Run after copying a rebuilt cast.
##   godot --path . --resolution 1568x720 --script res://tests/probe_cast_close.gd -- 3

var house := 3


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		house = int(args[0])
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 6:
		await process_frame
	scene._start_match(1, [house])
	scene.hud.visible = false
	await create_timer(1.2).timeout
	var rig: CameraRig = scene.camera_rig
	for t in 4:
		scene._click(Vector2(30, 690))
		await create_timer(0.9).timeout
		var token = scene.board.tokens[house][t]
		var at: Vector2 = rig.cam.unproject_position(token.global_position)
		scene._click(at)
		await create_timer(1.2).timeout
		rig.zoom(0.55)
		rig.zoom(0.55)
		await create_timer(0.9).timeout
		print("house ", house, " class ", t, " inspecting ", rig.is_inspecting(),
			" dist ", snappedf(rig.dist, 0.01))
		await _save("cast_close_%d_%d.png" % [house, t])
	quit()


func _save(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("saved ", name)
