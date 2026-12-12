extends SceneTree
## Seat picker: a two-house match with one rival, then a two-human hot seat.
## Checks the menu wiring, the HUD cards, the fighters on the cloth, and that turns
## only pass between the houses in play.
##   godot --path . --resolution 1600x900 --script res://tests/probe_seats.gd

func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 8:
		await process_frame

	var menu = scene.menu
	menu._select_count(2)
	menu._on_seat(1)
	await process_frame
	print("picker: ", menu.seat_count, " seats, ", menu.humans, " human(s), houses ",
		menu.seats.slice(0, menu.seat_count), " roles ", menu.human_seats.slice(0, menu.seat_count))
	print("helper: ", menu._helper.text)

	menu._on_play()
	await create_timer(1.4).timeout
	print("match: seats ", scene.seats, " rivals ", scene.rivals, " active ", scene.rules.active,
		" turn ", scene.rules.current, " human? ", scene.is_human(scene.rules.current))
	print("hud cards: ", scene.hud._cards.map(func(c): return c.visible))
	print("fighters: ", scene.board.tokens.map(func(row): return row[0].visible))
	await _save("seats_one_human.png")

	# drive the table for a few turns: the human rolls, the rival answers, and the
	# turn never lands on a house that is out of play
	for i in 7:
		await create_timer(2.4).timeout
		if scene.state == 3:
			scene._execute(scene.board._movable[0])
		elif scene.state == 1 and not scene.busy and scene.is_human(scene.rules.current):
			scene._do_roll()
		print("  turn %d  state %d  rolls %d" % [scene.rules.current, scene.state, scene.rules.rolls])
		if scene.rules.winner >= 0:
			break
	print("after turns: turn ", scene.rules.current, " rolls ", scene.rules.rolls,
		" active ", scene.rules.active, " winner ", scene.rules.winner)

	# back to the court: two humans, no rivals
	scene._go_menu()
	await create_timer(0.8).timeout
	menu._select_count(2)
	menu._on_role(1)
	await process_frame
	print("two humans: ", menu.humans, " houses ", menu.seats.slice(0, 2),
		" helper: ", menu._helper.text)
	# the last human seat cannot be handed to the court
	menu._on_role(1)
	print("benched: ", menu.humans, " roles ", menu.human_seats.slice(0, 2))
	menu._on_role(0)
	print("last human kept: ", menu.humans, " roles ", menu.human_seats.slice(0, 2))
	menu._on_role(1)
	await process_frame
	print("restored: ", menu.humans, " roles ", menu.human_seats.slice(0, 2))

	menu._on_play()
	await create_timer(1.4).timeout
	print("hot seat: seats ", scene.seats, " rivals ", scene.rivals, " active ", scene.rules.active,
		" turn ", scene.rules.current, " human? ", scene.is_human(scene.rules.current))
	print("hud cards: ", scene.hud._cards.map(func(c): return c.visible))

	# two humans and one rival: three thrones, the old default house count
	scene._go_menu()
	await create_timer(0.8).timeout
	menu._select_count(3)
	await process_frame
	print("three thrones: humans ", menu.humans, " houses ",
		menu.seats.slice(0, 3), " roles ", menu.human_seats.slice(0, 3))
	await _save("seats_menu_three.png")
	menu._on_play()
	await create_timer(1.4).timeout
	print("three-seat match: seats ", scene.seats, " rivals ", scene.rivals,
		" active ", scene.rules.active, " turn ", scene.rules.current)
	print("hud cards: ", scene.hud._cards.map(func(c): return c.visible))

	# cycling a throne and re-setting the count never leaves two seats on one house
	scene._go_menu()
	await create_timer(0.5).timeout
	menu._select_count(2)
	for i in 3:
		menu._on_seat(1)
	menu._select_count(4)
	var unique := {}
	for h in menu.seats:
		unique[h] = true
	print("houses after cycling: ", menu.seats, " unique ", unique.size())
	quit()


func _save(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("saved ", name)
