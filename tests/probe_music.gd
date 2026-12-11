extends SceneTree
## Audio wiring: the menu theme gives way to the active house, and the four loops load.
##   godot --headless --path . --script res://tests/probe_music.gd

func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var sound = root.get_node("Sound")
	for i in 4:
		print("house stream ", i, " ", sound._house_streams[i] != null,
			" len ", snappedf(sound._house_streams[i].get_length(), 0.1) if sound._house_streams[i] else "")
	sound.play_house(2)
	await create_timer(1.2).timeout
	print("playing house 2: current ", sound._house_current,
		" stream ", sound._house_player.stream != null,
		" playing ", sound._house_player.playing,
		" db ", snappedf(sound._house_player.volume_db, 0.1))
	sound.play_house(1)
	await create_timer(1.6).timeout
	print("switched: current ", sound._house_current, " playing ", sound._house_player.playing,
		" db ", snappedf(sound._house_player.volume_db, 0.1))
	sound.set_menu(true)
	await create_timer(1.2).timeout
	print("menu: court db ", snappedf(sound._music.volume_db, 0.1),
		" court playing ", sound._music.playing, " house playing ", sound._house_player.playing)
	quit()
