extends SceneTree
## Full AI-vs-AI match at high time scale.
##   godot --headless --path . --script res://tests/auto_play.gd
##   godot --path . --script res://tests/auto_play.gd      (also saves docs/shot_win.png)

const BUDGET_MS := 420000


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 4:
		await process_frame
	Engine.time_scale = 40.0
	scene._start_match(0)
	var t0 := Time.get_ticks_msec()
	var last := 0
	while scene.rules.winner < 0:
		await process_frame
		if Time.get_ticks_msec() - t0 > BUDGET_MS:
			print("TIMEOUT rolls=", scene.rules.rolls, " state=", scene.state, " current=", scene.rules.current)
			break
		if scene.rules.rolls > 2000:
			print("RUNAWAY")
			break
		if scene.rules.rolls >= last + 100:
			last = scene.rules.rolls
			print("rolls ", last, " state ", scene.state, " homes ",
				[scene.rules.finished[0], scene.rules.finished[1], scene.rules.finished[2], scene.rules.finished[3]])
	var secs := (Time.get_ticks_msec() - t0) / 1000.0
	print("WINNER ", scene.rules.winner, " rolls ", scene.rules.rolls, " captures ",
		scene.rules.captures, " wall ", snappedf(secs, 0.1), "s")
	Engine.time_scale = 1.0
	await create_timer(4.5).timeout
	print("state ", scene.state, " gameover open ", scene.hud._over != null, " visible ", scene.hud.visible)
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/shot_win.png"))
		print("saved shot_win.png")
	quit()
