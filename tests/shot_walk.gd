extends SceneTree
## One scripted run with the cinematic camera on, so the walk cycle and the follow shot
## can be judged.  godot --path . --script res://tests/shot_walk.gd

const OUT := "res://docs/"


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 8:
		await process_frame
	scene._start_match(1)
	await create_timer(0.8).timeout
	scene.hud.visible = false
	scene._on_cinematic(true)
	var r: LudoRules = scene.rules
	for p in 4:
		for t in 4:
			r.tokens[p][t] = -1
	r.tokens[0][0] = 8
	r.current = 0
	scene.board.sync(r)
	await create_timer(0.4).timeout
	var ev: Dictionary = r.apply_move(0, 0, 5)
	print("move ", ev["from"], " -> ", ev["to"], " steps ", ev["steps"].size())
	scene.board.play_move(ev, r)
	for mark in [0.22, 0.55, 0.95, 1.5]:
		await create_timer(mark).timeout
		await _shot("walk_%s.png" % str(mark).replace(".", "_"))
	print("cam dist ", snappedf(scene.camera_rig.dist, 0.01),
		" follow ", scene.camera_rig.follow_target != null)
	quit()


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path(OUT + name))
	print("saved ", name)
