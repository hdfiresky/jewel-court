extends SceneTree
## Resting frame at the current window size, so the board can be judged on a phone
## shaped screen.  godot --path . --resolution 1568x720 --script res://tests/shot_layout.gd

const OUT := "res://docs/"


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 8:
		await process_frame
	await create_timer(1.6).timeout
	var menu_dist = scene.camera_rig.target_dist
	print("menu dist ", snappedf(menu_dist, 0.01))
	scene._start_match(1)
	await create_timer(2.4).timeout
	var rig: CameraRig = scene.camera_rig
	var size := root.get_visible_rect().size
	print("viewport ", size, " aspect ", snappedf(size.x / size.y, 0.001),
		" dist ", snappedf(rig.dist, 0.01), " fov ", rig.fov,
		" content ", scene.board.bounds())
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	var name := "layout_%dx%d.png" % [img.get_width(), img.get_height()]
	img.save_png(ProjectSettings.globalize_path(OUT + name))
	print("saved ", name, " ", img.get_size())
	quit()
