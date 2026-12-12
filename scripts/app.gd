extends Node3D

const TABLE_Y := -0.4525
const STATE_MENU := 0
const STATE_IDLE := 1
const STATE_ROLLING := 2
const STATE_SELECTING := 3
const STATE_ANIMATING := 4
const STATE_OVER := 5

var camera_rig: CameraRig
var board: BoardView
var fx: Fx
var hud: Hud
var menu: MenuScreen
var help: HelpOverlay

var rules := LudoRules.new()
var ai := LudoAi.new(2026)
var rng := RandomNumberGenerator.new()
var dice := Dice.new()
var humans := 1
## The houses each human seat plays, in seat order.
var seats: Array[int] = [0]
## The houses the court plays, in seat order.
var rivals: Array[int] = [1, 2, 3]
var state := STATE_MENU
var busy := false
var sixes := 0
var last_roll := 0
var match_id := 0
var _pause_open := false
var _mouse_press := Vector2(-999, -999)
var _dragging := false
var _touches := {}
var _pinch := 0.0
var _pinch_centre := Vector2.ZERO
var cinematic := false
var _duel_until_ms := 0


func _ready() -> void:
	rng.randomize()
	_apply_device_budget()
	_build_environment()
	_build_table()
	board = BoardView.new()
	board.name = "BoardView"
	add_child(board)
	fx = Fx.new()
	fx.name = "Fx"
	add_child(fx)
	board.fx = fx
	camera_rig = CameraRig.new()
	camera_rig.name = "CameraRig"
	add_child(camera_rig)
	camera_rig.set_content(board.bounds(), board.court_bounds())
	# a phone screen is small: start with the follow camera on so a move is actually
	# watchable. One tap on the camera button turns it off.
	if OS.has_feature("mobile"):
		cinematic = true
		camera_rig.cinematic = true
	camera_rig.frame_menu()
	board.captured.connect(_on_capture)
	board.dice_impact.connect(_on_dice_impact)
	board.heart_pulsed.connect(_on_heart)
	board.move_started.connect(_on_move_started)
	board.move_finished.connect(_on_move_finished)
	board.duel_started.connect(_on_duel)
	_build_ui()
	rules.reset()
	board.sync(rules)
	board.set_active_house(-1)
	menu.set_muted(Sound.is_muted())
	hud.set_muted(Sound.is_muted())
	hud.set_cinematic(cinematic)
	menu.open()
	state = STATE_MENU


func _build_ui() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 10
	layer.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(layer)
	var ui := Control.new()
	ui.name = "Ui"
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.set_anchors_preset(Control.PRESET_TOP_LEFT)
	layer.add_child(ui)
	ui.size = get_viewport().get_visible_rect().size
	hud = Hud.new()
	hud.name = "Hud"
	ui.add_child(hud)
	menu = MenuScreen.new()
	menu.name = "Menu"
	ui.add_child(menu)
	help = HelpOverlay.new()
	help.name = "Help"
	ui.add_child(help)
	for screen in [hud, menu, help]:
		screen.size = ui.size
	get_viewport().size_changed.connect(func() -> void:
		ui.size = get_viewport().get_visible_rect().size
		for screen in [hud, menu, help]:
			screen.size = ui.size)

	hud.roll_pressed.connect(_on_roll_pressed)
	hud.pause_requested.connect(_open_pause)
	hud.resume_requested.connect(_resume)
	hud.restart_requested.connect(_restart)
	hud.leave_requested.connect(_go_menu)
	hud.again_requested.connect(_restart)
	hud.help_requested.connect(_open_help)
	hud.cinematic_toggled.connect(_on_cinematic)
	menu.start_requested.connect(_start_match)
	menu.help_requested.connect(_open_help)
	help.closed.connect(_on_help_closed)


## The phone budget.
##
## A board is a slow scene, but the renderer redraws it as fast as the panel asks:
## on a 144 Hz phone that is 144 full frames a second for a board that barely moves,
## which is where the heat and the battery go. Everything here is a rendering choice,
## nothing changes how the game plays.
func _apply_device_budget() -> void:
	if not _mobile_budget():
		return
	# 60 is the rate the eye reads as smooth for this game, and it leaves the GPU
	# idle between frames instead of pinning it against the refresh rate. The 3D
	# resolution is deliberately untouched: the picture is identical, only the
	# number of times it is drawn per second changes.
	Engine.max_fps = 60


func _mobile_budget() -> bool:
	# --device-budget applies the phone budget on a desktop build, so the change can
	# be measured without an export round trip.
	return OS.has_feature("mobile") or OS.get_cmdline_user_args().has("--device-budget")


func _build_environment() -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color = Color("#060b10")
	sky_material.sky_horizon_color = Color("#17242b")
	sky_material.sky_curve = 0.18
	sky_material.ground_horizon_color = Color("#0e161a")
	sky_material.ground_bottom_color = Color("#020405")
	var sky := Sky.new()
	sky.sky_material = sky_material
	# A smooth gradient sky does not need a 256px radiance cubemap on a phone.
	if _mobile_budget():
		sky.radiance_size = Sky.RADIANCE_SIZE_128
	e.sky = sky
	e.background_mode = Environment.BG_SKY
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_energy = 0.55
	e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_ACES
	e.tonemap_exposure = 0.9
	e.glow_enabled = true
	e.glow_intensity = 0.5
	e.glow_strength = 1.0
	e.glow_bloom = 0.04
	e.glow_hdr_threshold = 1.35
	e.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	# SSAO is Forward+ only: enabling it on the mobile renderer just logs an error.
	e.ssao_enabled = not _mobile_budget()
	e.ssao_radius = 0.8
	e.ssao_intensity = 2.2
	e.ssao_power = 2.0
	e.ssao_detail = 0.6
	e.fog_enabled = true
	e.fog_light_color = Color("#0a1318")
	e.fog_light_energy = 0.6
	e.fog_density = 0.0045
	e.fog_sky_affect = 0.35
	e.adjustment_enabled = true
	e.adjustment_contrast = 1.05
	e.adjustment_saturation = 1.05
	env.environment = e
	add_child(env)

	var key := DirectionalLight3D.new()
	key.name = "Key"
	key.rotation_degrees = Vector3(-50.0, -38.0, 0.0)
	key.light_color = Color("#ffe6c6")
	key.light_energy = 1.05
	key.shadow_enabled = true
	key.shadow_blur = 2.0
	# The board is seven units across: a 34 unit shadow range spends most of its
	# resolution on empty room. Pull the range in and the same shadow map is sharper.
	key.directional_shadow_max_distance = 20.0 if _mobile_budget() else 34.0
	if _mobile_budget():
		# Four cascades means the whole board is shadowed four times a frame. Over a
		# twenty unit range one split is both cheaper and sharper than four over 34.
		key.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
		RenderingServer.directional_soft_shadow_filter_set_quality(
			RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM)
	key.shadow_bias = 0.04
	add_child(key)

	var fill := OmniLight3D.new()
	fill.name = "Fill"
	fill.position = Vector3(0.5, 6.0, 3.2)
	fill.light_color = Color("#ffd9ab")
	fill.light_energy = 2.1
	fill.omni_range = 18.0
	fill.omni_attenuation = 1.2
	add_child(fill)

	var rim := SpotLight3D.new()
	rim.name = "Rim"
	rim.position = Vector3(-8.5, 7.5, -8.0)
	rim.light_color = Color("#7f9dff")
	rim.light_energy = 9.0
	rim.spot_range = 30.0
	rim.spot_angle = 48.0
	rim.spot_angle_attenuation = 1.6
	rim.spot_attenuation = 1.2
	add_child(rim)
	rim.look_at_from_position(rim.position, Vector3(0, 0, 0), Vector3.UP)

	var tray_light := OmniLight3D.new()
	tray_light.name = "TrayLight"
	tray_light.position = Vector3(5.95, 1.15, 4.45)
	tray_light.light_color = Color("#ffbb84")
	tray_light.light_energy = 1.15
	tray_light.omni_range = 2.2
	add_child(tray_light)

	var front := OmniLight3D.new()
	front.name = "FrontFill"
	front.position = Vector3(-0.5, 2.4, 9.4)
	front.light_color = Color("#ffd2a4")
	front.light_energy = 0.8
	front.omni_range = 9.0
	front.omni_attenuation = 1.4
	add_child(front)


func _build_table() -> void:
	var shader := Shader.new()
	shader.code = """
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform vec3 base : source_color = vec3(0.030, 0.022, 0.018);
uniform vec3 warm : source_color = vec3(0.075, 0.048, 0.030);
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float r = length(wpos.xz);
	float rings = sin(r * 6.4 + sin(wpos.x * 1.6) * 1.1) * 0.5 + 0.5;
	float grain = sin(wpos.x * 24.0 + wpos.z * 4.0 + sin(wpos.z * 7.0) * 2.0) * 0.5 + 0.5;
	float band = smoothstep(0.0, 0.55, rings) * 0.55 + 0.45;
	vec3 c = mix(base, warm, band * 0.55 + grain * 0.10);
	ALBEDO = c;
	METALLIC = 0.14;
	ROUGHNESS = 0.42;
}
"""
	var mat := ShaderMaterial.new()
	mat.shader = shader
	var table := MeshInstance3D.new()
	table.name = "Table"
	var cyl := CylinderMesh.new()
	cyl.top_radius = 12.6
	cyl.bottom_radius = 12.2
	cyl.height = 0.7
	cyl.radial_segments = 128
	cyl.rings = 2
	table.mesh = cyl
	table.material_override = mat
	table.position = Vector3(0, TABLE_Y - 0.35, 0)
	table.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	add_child(table)

	var gold := StandardMaterial3D.new()
	gold.albedo_color = Color("#c9a45c")
	gold.metallic = 1.0
	gold.roughness = 0.32
	for r in [5.2, 5.32]:
		var ring := MeshInstance3D.new()
		var torus := TorusMesh.new()
		torus.inner_radius = r
		torus.outer_radius = r + 0.016
		torus.rings = 160
		torus.ring_segments = 6
		ring.mesh = torus
		ring.material_override = gold
		ring.position = Vector3(0, TABLE_Y + 0.0015, 0)
		add_child(ring)

	# a darker under-table to catch the eye
	var floor_mat := StandardMaterial3D.new()
	floor_mat.albedo_color = Color("#04080a")
	floor_mat.roughness = 0.9
	var floor := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(80, 80)
	floor.mesh = plane
	floor.material_override = floor_mat
	floor.position = Vector3(0, TABLE_Y - 0.8, 0)
	add_child(floor)


# ------------------------------------------------------------------ match
func is_human(p: int) -> bool:
	return seats.has(p)


## True when every fighter of a house is still in its yard: only a six helps then.
func _yard_bound(p: int) -> bool:
	for t in 4:
		if rules.token_progress(p, t) >= 0:
			return false
	return true


func _start_match(p_humans: int, p_seats: Array = [], p_rivals: Variant = null) -> void:
	match_id += 1
	humans = clampi(p_humans, 0, LudoRules.PLAYERS)
	seats = []
	for i in humans:
		seats.append(int(p_seats[i]) if p_seats.size() > i else i)
	rivals = []
	if p_rivals == null:
		# A caller that names only the human houses gets a full court: every
		# house nobody sits at answers from the court.
		for h in LudoRules.PLAYERS:
			if not seats.has(h):
				rivals.append(h)
	else:
		for h in p_rivals:
			if not seats.has(int(h)) and not rivals.has(int(h)):
				rivals.append(int(h))
	var order: Array[int] = seats.duplicate()
	for h in rivals:
		order.append(h)
	rules.set_active(order)
	get_tree().paused = false
	_pause_open = false
	help.close()
	menu.close()
	rules.reset()
	dice.reset()
	camera_rig.reset_view()
	sixes = 0
	last_roll = 0
	busy = false
	state = STATE_IDLE
	board.set_playing(rules.active)
	board.sync(rules)
	board.die.reset()
	board.set_active_house(rules.current)
	hud.rules = rules
	hud.setup(seats, rules.active)
	hud.set_muted(Sound.is_muted())
	hud.refresh()
	hud.set_turn(rules.current, is_human(rules.current))
	hud.log(_thrones_line(), UiKit.GOLD)
	hud.clear_roll()
	camera_rig.frame_game()
	Sound.play("turn")
	await _delay(0.5)
	if state == STATE_MENU:
		return
	_begin_turn()


## The opening line for the number of thrones actually set.
func _thrones_line() -> String:
	match rules.active.size():
		2:
			return "Two houses take their thrones."
		3:
			return "Three houses take their thrones."
		_:
			return "The four houses take their thrones."


func _begin_turn() -> void:
	if rules.winner >= 0 or state == STATE_MENU or state == STATE_OVER:
		return
	busy = false
	state = STATE_IDLE
	board.set_active_house(rules.current)
	hud.set_turn(rules.current, is_human(rules.current))
	hud.set_roll_enabled(false)
	hud.set_status("roll the dice" if is_human(rules.current) else "the rival considers")
	if is_human(rules.current):
		hud.set_roll_enabled(true)
		hud.set_roll_label("R O L L")
	else:
		var mid := match_id
		await _delay(0.75)
		if mid != match_id or state != STATE_IDLE:
			return
		_do_roll()


func _on_roll_pressed() -> void:
	if state == STATE_IDLE and not busy and is_human(rules.current):
		_do_roll()


func _do_roll() -> void:
	if busy:
		return
	busy = true
	state = STATE_ROLLING
	var mid := match_id
	hud.set_roll_enabled(false)
	hud.set_roll_label("C A S T I N G")
	hud.set_status("the dice are cast")
	camera_rig.focus_tray(board.tray_pos)
	var roll := dice.roll(rng, rules.current, _yard_bound(rules.current))
	last_roll = roll
	rules.rolls += 1
	await board.die.roll(roll)
	if mid != match_id:
		return
	hud.show_roll(roll)
	board.set_active_house(rules.current)
	camera_rig.frame_game()
	if roll == 6:
		sixes += 1
	else:
		sixes = 0
	if sixes >= 3:
		hud.toast("Three sixes — the turn is forfeit.", UiKit.GOLD)
		hud.log("Three sixes. The court turns away.", UiKit.GOLD)
		Sound.play("invalid")
		await _delay(1.35)
		if mid != match_id:
			return
		busy = false
		_next_turn()
		return
	var moves := rules.legal_moves(rules.current, roll)
	if moves.is_empty():
		hud.toast("No fighter can move.", UiKit.MUTED)
		hud.log("%s has no road this roll." % LudoLayout.HOUSES[rules.current]["name"], UiKit.MUTED)
		Sound.play("invalid")
		await _delay(1.15)
		if mid != match_id:
			return
		busy = false
		_next_turn()
		return
	if not is_human(rules.current):
		await _delay(0.6)
		if mid != match_id:
			return
		var pick := ai.choose(rules, rules.current, roll)
		_execute(pick)
		return
	if moves.size() == 1:
		await _delay(0.45)
		if mid != match_id:
			return
		_execute(moves[0])
		return
	board.set_movable(rules.current, moves)
	hud.set_status("choose a fighter to run")
	hud.set_roll_label("C H O O S E")
	state = STATE_SELECTING
	busy = false


func _execute(token: int) -> void:
	var mid := match_id
	busy = true
	state = STATE_ANIMATING
	var p := rules.current
	board.clear_movable()
	hud.set_roll_enabled(false)
	hud.set_roll_label("R U N N I N G")
	var event := rules.apply_move(p, token, last_roll)
	Sound.play("select", 1.0, -6.0)
	await board.play_move(event, rules)
	if mid != match_id:
		return
	hud.refresh()
	var house: Dictionary = LudoLayout.HOUSES[p]
	var captured: Array = event["captured"]
	var messages: Array[String] = []
	if not captured.is_empty():
		var taken := {}
		for hit in captured:
			taken[hit["player"]] = true
		if captured.size() == 1 and taken.size() == 1:
			messages.append("%s takes %s on the run." % [house["name"], LudoLayout.HOUSES[captured[0]["player"]]["name"]])
		else:
			messages.append("%s sweeps %d fighters off the court." % [house["name"], captured.size()])
		hud.toast("A capture — roll again." if captured.size() == 1 else "%d fighters sent home — roll again." % captured.size(), house["color"])
		Sound.play("capture")
		camera_rig.shake(0.55)
	if event["goal"]:
		messages.append("%s reaches the heartstone." % house["name"])
		hud.toast("A fighter reaches the heartstone.", Color("#ffe6a8"))
		Sound.play("goal")
	if messages.is_empty():
		if event["yard"]:
			messages.append("%s brings a fighter into the court." % house["name"])
		else:
			messages.append("%s runs %d." % [house["name"], int(event["to"]) - int(event["from"])])
	hud.log(messages[0], house["color"])
	if rules.winner >= 0:
		_finish()
		return
	var extra: bool = last_roll == 6 or not captured.is_empty() or event["goal"]
	busy = false
	if extra:
		hud.toast("Extra roll.", UiKit.GOLD)
		hud.set_status("an extra roll")
		Sound.play("extra")
		await _delay(0.65)
		if mid != match_id:
			return
		_begin_turn()
	else:
		await _delay(0.35)
		if mid != match_id:
			return
		_next_turn()


func _next_turn() -> void:
	var mid := match_id
	sixes = 0
	rules.advance()
	await _delay(0.25)
	if mid != match_id:
		return
	_begin_turn()


func _finish() -> void:
	state = STATE_OVER
	busy = true
	board.clear_movable()
	hud.set_roll_enabled(false)
	hud.set_roll_label("T H E   C O U R T   I S   W O N")
	hud.set_status("the heartstone is claimed")
	camera_rig.celebrate()
	fx.confetti(Vector3.ZERO)
	Sound.play("win")
	var p := rules.winner
	for t in 4:
		board.tokens[p][t].celebrate()
	hud.log("%s claims the heartstone." % LudoLayout.HOUSES[p]["name"], LudoLayout.HOUSES[p]["color"])
	await _delay(1.4)
	hud.open_gameover(p, rules.rolls, rules.captures[p])


func _on_capture(at: Vector3, victim: int) -> void:
	fx.capture(at, LudoLayout.HOUSES[victim]["color"])


func _on_move_started(token: TokenView) -> void:
	if cinematic:
		camera_rig.follow(token)


func _on_move_finished() -> void:
	if cinematic and Time.get_ticks_msec() >= _duel_until_ms:
		camera_rig.stop_follow()


func _on_duel(at: Vector3, span := 0.0) -> void:
	_duel_until_ms = Time.get_ticks_msec() + int(2400 + span * 350)
	camera_rig.duel(at, span)


func _toggle_cinematic() -> void:
	_on_cinematic(not cinematic)


func _on_cinematic(on: bool) -> void:
	cinematic = on
	camera_rig.cinematic = on
	hud.set_cinematic(on)
	camera_rig.frame_game()
	if on:
		hud.toast("Cinematic camera on.", UiKit.GOLD)
	else:
		hud.toast("Cinematic camera off.", UiKit.MUTED)


func _on_heart(player: int) -> void:
	fx.goal(Vector3(0, 0.62, 0), LudoLayout.HOUSES[player]["color"])
	camera_rig.shake(0.25)

func _on_dice_impact(at: Vector3, strength: float) -> void:
	fx.dust_puff(at, strength)
	camera_rig.shake(strength * 0.18)


func _restart() -> void:
	_start_match(humans, seats, rivals)


func _go_menu() -> void:
	match_id += 1
	get_tree().paused = false
	_pause_open = false
	help.close()
	hud.close_pause()
	hud.close_gameover()
	hud.visible = false
	state = STATE_MENU
	busy = false
	rules.set_active([0, 1, 2, 3])
	rules.reset()
	board.set_playing([])
	board.sync(rules)
	board.set_active_house(-1)
	menu.set_muted(Sound.is_muted())
	menu.open()
	camera_rig.frame_menu()
	Sound.play("turn", 1.0, -6.0)


# ------------------------------------------------------------------ pause & help
func _open_pause() -> void:
	if state == STATE_MENU or state == STATE_OVER:
		return
	_pause_open = true
	get_tree().paused = true
	hud.open_pause()


func _resume() -> void:
	_pause_open = false
	get_tree().paused = false


func _open_help() -> void:
	if state != STATE_MENU:
		get_tree().paused = true
	help.open()


func _on_help_closed() -> void:
	if state != STATE_MENU and not _pause_open:
		get_tree().paused = false


# ------------------------------------------------------------------ input
func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			if help.visible:
				help.close()
				get_viewport().set_input_as_handled()
			elif _pause_open:
				hud.close_pause()
				_resume()
				get_viewport().set_input_as_handled()
			else:
				_open_pause()
				get_viewport().set_input_as_handled()
		elif event.keycode == KEY_SPACE:
			if state == STATE_IDLE and is_human(rules.current):
				_do_roll()
				get_viewport().set_input_as_handled()
		elif event.keycode == KEY_F3:
			board.toggle_debug_cells()
			get_viewport().set_input_as_handled()
		elif event.keycode == KEY_C:
			_toggle_cinematic()
			get_viewport().set_input_as_handled()
	elif event is InputEventScreenTouch:
		if state == STATE_MENU or _pause_open:
			return
		if event.pressed:
			_touches[event.index] = event.position
		else:
			_touches.erase(event.index)
		if _touches.size() >= 2:
			# two fingers are a pinch, never a tap: drop the pending click and orbit
			_pinch = _spread()
			_pinch_centre = _touch_centre()
			_mouse_press = Vector2(-999, -999)
			_dragging = true
			get_viewport().set_input_as_handled()
		elif _touches.is_empty():
			_pinch = 0.0
			_pinch_centre = Vector2.ZERO
	elif event is InputEventScreenDrag:
		if state == STATE_MENU or _pause_open:
			return
		if _touches.has(event.index):
			_touches[event.index] = event.position
		if _touches.size() >= 2:
			var spread := _spread()
			if _pinch > 1.0 and spread > 1.0:
				camera_rig.zoom(clampf(_pinch / spread, 0.9, 1.1))
			var centre := _touch_centre()
			if _pinch_centre != Vector2.ZERO:
				# both fingers drifting together walks the court
				camera_rig.pan_screen(centre - _pinch_centre)
			_pinch = spread
			_pinch_centre = centre
			get_viewport().set_input_as_handled()
	elif event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			if event.pressed:
				_mouse_press = event.position
				_dragging = false
			else:
				var travel: float = event.position.distance_to(_mouse_press)
				_mouse_press = Vector2(-999, -999)
				if travel < 7.0 and not _dragging and state in [STATE_IDLE, STATE_SELECTING]:
					_click(event.position)
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_UP:
			camera_rig.zoom(0.93)
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			camera_rig.zoom(1.07)
	elif event is InputEventMouseMotion:
		if _touches.size() >= 2:
			return
		if Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) and _mouse_press.x > -900.0:
			if event.position.distance_to(_mouse_press) > 6.0:
				_dragging = true
			if _dragging:
				camera_rig.orbit(event.relative.x, event.relative.y)
		elif state == STATE_SELECTING:
			var token := board.hover_token(camera_rig.cam, event.position)
			if token and board.is_movable(token.player, token.token):
				var prog := rules.token_progress(token.player, token.token)
				var target := 0 if prog < 0 else prog + last_roll
				board.show_destination(token.player, target)
			else:
				board.hide_destination()


func _click(pos: Vector2) -> void:
	var token := board.pick(camera_rig.cam, pos)
	if token == null:
		# a tap on the cloth leaves the close-up and returns to the whole court
		if camera_rig.is_inspecting():
			camera_rig.frame_game()
		return
	if state == STATE_SELECTING and board.is_movable(token.player, token.token):
		_execute(token.token)
		return
	if state != STATE_MENU:
		# bring that fighter up head to toe, the way a miniature would be picked up
		camera_rig.inspect(token, token.heading())
		Sound.play("select", 1.0, -10.0)
	else:
		Sound.play("invalid", 1.0, -18.0)


## Widest gap between the fingers currently down, in screen pixels.
func _spread() -> float:
	var points := _touches.values()
	var widest := 0.0
	for i in points.size():
		for j in range(i + 1, points.size()):
			widest = maxf(widest, (points[i] as Vector2).distance_to(points[j]))
	return widest


## Middle of the fingers currently down, in screen pixels.
func _touch_centre() -> Vector2:
	if _touches.is_empty():
		return Vector2.ZERO
	var sum := Vector2.ZERO
	for point in _touches.values():
		sum += point as Vector2
	return sum / float(_touches.size())


func _delay(sec: float) -> void:
	await get_tree().create_timer(sec, false).timeout
