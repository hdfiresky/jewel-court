extends SceneTree
## Staged stills for the README.
##   godot --path . --script res://tests/shot_states.gd --resolution 1600x900

const OUT := "res://docs/"


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 6:
		await process_frame
	scene._start_match(1)
	await create_timer(1.2).timeout

	# --- a lived-in board -------------------------------------------------
	var r: LudoRules = scene.rules
	var layout := [
		[4, 12, 51, -1],
		[30, 46, 56, -1],
		[20, 53, -1, -1],
		[8, 38, 55, -1],
	]
	for p in 4:
		for t in 4:
			r.tokens[p][t] = layout[p][t]
	r.current = 0
	r.finished = [0, 0, 0, 0]
	scene.board.sync(r)
	scene.board.set_active_house(0)
	scene.hud.rules = r
	scene.hud.refresh()
	scene.hud.set_turn(0, true)
	scene.hud.set_status("choose a fighter to run")
	scene.hud.set_roll_label("C H O O S E")
	scene.hud.show_roll(4)
	scene.hud.log("Emerald runs the long road.", LudoLayout.HOUSES[0]["color"])
	scene.board.set_movable(0, [0, 1])
	scene.board.show_destination(0, 8)
	scene.camera_rig.frame_game()
	await create_timer(1.6).timeout
	await _save("shot_select.png")

	# --- the court is won -------------------------------------------------
	r.finished = [0, 4, 0, 0]
	r.winner = 1
	r.rolls = 84
	r.captures = [4, 7, 2, 5]
	r.tokens[1] = [56, 56, 56, 56]
	scene.board.sync(r)
	scene.state = 5
	scene._finish()
	await create_timer(3.4).timeout
	await _save("shot_win.png")
	quit()


func _save(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path(OUT + name))
	print("saved ", name)
