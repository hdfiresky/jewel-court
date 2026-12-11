extends Node
## The trailer studio: a scripted director that plays the real game and films it.
##
##   godot --path . --fixed-fps 24 --write-movie trailer/out/reel.avi \
##         res://trailer/studio.tscn
##
## The reel is silent; `trailer/render.ps1` renders at 1080p, `trailer/score.py`
## synthesises the score to the same storyboard and ffmpeg muxes the two.
##
## Every shot is a small piece of blocking: stage a legal board state, play it, and
## move a free camera around it. `trailer/story.json` owns the running order and the
## cue sheet, so the music and the picture never drift apart.

const STORY := "res://trailer/story.json"
const FONT_TITLE := "res://assets/fonts/Marcellus-Regular.ttf"
const FONT_UI := "res://assets/fonts/Barlow-SemiBold.ttf"
const FONT_SMALL := "res://assets/fonts/Barlow-Regular.ttf"
const BAR := 0.128  # 2.39:1 letterbox inside a 16:9 frame

const VIGNETTE := """
shader_type canvas_item;
render_mode blend_mix;
void fragment() {
	vec2 uv = UV;
	float d = distance(uv, vec2(0.5, 0.5)) * 1.55;
	float a = smoothstep(0.55, 1.02, d) * 0.62;
	if (uv.y < %.3f || uv.y > %.3f) { a = 1.0; }
	COLOR = vec4(0.0, 0.0, 0.0, a);
}
""" % [BAR, 1.0 - BAR]

const GRAIN := """
shader_type canvas_item;
render_mode blend_mix;
float hash(vec2 p) {
	p = fract(p * vec2(443.897, 441.423));
	p += dot(p, p.yx + 19.19);
	return fract((p.x + p.y) * p.x);
}
void fragment() {
	float n = hash(UV * vec2(1920.0, 1080.0) + vec2(TIME * 37.0, TIME * 17.0));
	COLOR = vec4(vec3(n), 0.030);
}
"""

var app: Node3D
var cam: Camera3D
var overlay: CanvasLayer
var fade: ColorRect
var caption: Label
var sub: Label
var logo: Label
var tagline: Label
var cta: Label
var env: Environment
var ambient := 1.0

var _look := Vector3.ZERO
var _hand := 0.0
var _t := 0.0
var _film := 0.0
var _only := ""
var _shots: Array = []
var _setup_frames := 0

var rules: LudoRules
var board: BoardView
var fx: Fx


func _init() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			_only = a.substr(7)


func _ready() -> void:
	call_deferred("_main")


func _main() -> void:
	get_tree().process_frame.connect(_tick)
	AudioServer.set_bus_mute(0, true)
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(STORY))
	_shots = data["shots"]
	app = load("res://main.tscn").instantiate()
	add_child(app)
	for i in 8:
		await get_tree().process_frame
	app._start_match(1, [0])
	await _wait(0.7)
	_freeze()
	_build_camera()
	_build_overlay()
	rules = app.rules
	board = app.board
	fx = app.fx
	await _wait(0.25)
	_setup_frames = Engine.get_frames_drawn()
	var f := FileAccess.open("res://trailer/out/setup_frames.txt", FileAccess.WRITE)
	if f:
		f.store_string(str(_setup_frames))
		f.close()
	# The setup frames are trimmed in post, so the film clock starts at zero here.
	_film = 0.0
	_t = 0.0
	var clock := 0.0
	for s in _shots:
		var dur := float(s["dur"])
		if _only != "" and str(s["id"]) != _only:
			continue
		var end := clock + dur
		if _only != "":
			end = _film + dur
			if str(s["id"]) != "cold_open":
				fade.color.a = 0.0
		await _shot(str(s["id"]), s)
		await _until(end)
		clock = end
		fade.color.a = 0.0
		_hands_off()
	if _only == "":
		await _wait(0.4)
	get_tree().quit()


func _tick() -> void:
	_film += 1.0 / 24.0
	_t += 1.0 / 24.0
	if cam == null:
		return
	var wobble := Vector3(sin(_t * 11.3), sin(_t * 8.1 + 1.7), sin(_t * 13.7 + 0.4)) * _hand
	if cam.position.distance_squared_to(_look) > 0.0001:
		cam.look_at(_look + wobble, Vector3.UP)


func _freeze() -> void:
	app.state = 4  # STATE_ANIMATING: no turn loop, no dice prompts
	app.busy = true
	app.hud.visible = false
	app.menu.visible = false
	app.help.visible = false
	app.set_process_unhandled_input(false)
	app.camera_rig.cam.current = false
	for child in app.camera_rig.get_children():
		_mute_fill(child)
	for child in app.get_children():
		if child is WorldEnvironment:
			env = child.environment
	if env:
		ambient = env.ambient_light_energy


func _mute_fill(node: Node) -> void:
	if node is DirectionalLight3D and (node as DirectionalLight3D).light_cull_mask == 2:
		(node as DirectionalLight3D).visible = false
	for child in node.get_children():
		_mute_fill(child)


func _build_camera() -> void:
	cam = Camera3D.new()
	cam.name = "TrailerCam"
	cam.fov = 36.0
	cam.near = 0.02
	cam.far = 200.0
	app.add_child(cam)
	cam.make_current()
	var fill := DirectionalLight3D.new()
	fill.light_energy = 2.1
	fill.light_color = Color(1.0, 0.95, 0.88)
	fill.light_cull_mask = 2
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-26.0, 0.0, 0.0)
	cam.add_child(fill)
	# a cool rim from behind the subject, so armour edges read against the dark
	var rim := DirectionalLight3D.new()
	rim.light_energy = 1.3
	rim.light_color = Color(0.72, 0.86, 1.0)
	rim.light_cull_mask = 2
	rim.shadow_enabled = false
	rim.rotation_degrees = Vector3(205.0, 0.0, 0.0)
	cam.add_child(rim)


func _build_overlay() -> void:
	overlay = CanvasLayer.new()
	overlay.layer = 20
	app.add_child(overlay)
	var shade := ColorRect.new()
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var vmat := ShaderMaterial.new()
	var vsh := Shader.new()
	vsh.code = VIGNETTE
	vmat.shader = vsh
	shade.material = vmat
	overlay.add_child(shade)
	var grain := ColorRect.new()
	grain.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	grain.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var gmat := ShaderMaterial.new()
	var gsh := Shader.new()
	gsh.code = GRAIN
	gmat.shader = gsh
	grain.material = gmat
	overlay.add_child(grain)

	fade = ColorRect.new()
	fade.color = Color(0, 0, 0, 1)
	fade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.add_child(fade)

	caption = _label(FONT_UI, 40, Color("#efe2c4"))
	caption.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	caption.offset_left = 150
	caption.offset_right = 1780
	caption.offset_top = -244
	caption.offset_bottom = -194
	caption.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	caption.add_theme_constant_override("outline_size", 10)
	overlay.add_child(caption)

	sub = _label(FONT_SMALL, 30, Color("#b9ab8e"))
	sub.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	sub.offset_left = 154
	sub.offset_right = 1780
	sub.offset_top = -190
	sub.offset_bottom = -148
	sub.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	sub.add_theme_constant_override("outline_size", 8)
	overlay.add_child(sub)

	logo = _label(FONT_TITLE, 132, Color("#f2dfae"))
	logo.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	logo.offset_top = -120
	logo.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	logo.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	logo.add_theme_color_override("font_outline_color", Color(0.0, 0.0, 0.0, 0.9))
	logo.add_theme_constant_override("outline_size", 18)
	overlay.add_child(logo)

	tagline = _label(FONT_SMALL, 34, Color("#d8c9a6"))
	tagline.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	tagline.offset_top = 90
	tagline.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tagline.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	overlay.add_child(tagline)

	cta = _label(FONT_UI, 24, Color("#9c8f74"))
	cta.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	cta.offset_top = 250
	cta.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	cta.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	overlay.add_child(cta)


func _label(font_path: String, size: int, color: Color) -> Label:
	var l := Label.new()
	l.add_theme_font_override("font", load(font_path))
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.modulate.a = 0.0
	return l


# --------------------------------------------------------------------------- clock

func _until(t: float) -> void:
	while _film < t - 0.0005:
		await get_tree().process_frame


func _wait(sec: float) -> void:
	await _until(_film + sec)


func _fade_to(alpha: float, dur: float) -> void:
	var tw := app.create_tween()
	tw.tween_property(fade, "color:a", alpha, dur)
	await tw.finished


func _hands_off() -> void:
	caption.modulate.a = 0.0
	sub.modulate.a = 0.0
	logo.modulate.a = 0.0
	tagline.modulate.a = 0.0
	cta.modulate.a = 0.0


func _say(text: String, line := "") -> void:
	caption.text = text
	sub.text = line
	caption.modulate.a = 0.0
	sub.modulate.a = 0.0
	var tw := app.create_tween().set_parallel(true)
	tw.tween_property(caption, "modulate:a", 1.0, 0.45)
	if line != "":
		tw.tween_property(sub, "modulate:a", 0.92, 0.55).set_delay(0.2)


func _say_off(dur := 0.4) -> void:
	var tw := app.create_tween().set_parallel(true)
	tw.tween_property(caption, "modulate:a", 0.0, dur)
	tw.tween_property(sub, "modulate:a", 0.0, dur)


func _light_level(value: float, dur: float) -> void:
	if env == null:
		return
	var tw := app.create_tween()
	tw.tween_property(env, "ambient_light_energy", value, dur)


# --------------------------------------------------------------------------- camera

func _cut(pos: Vector3, look: Vector3, fov := 36.0, hand := 0.0) -> void:
	_hand = hand
	_look = look
	cam.position = pos
	cam.fov = fov
	if pos.distance_squared_to(look) > 0.0001:
		cam.look_at(look, Vector3.UP)


func _glide(pos: Vector3, look: Vector3, fov: float, dur: float) -> void:
	var p0 := cam.position
	var l0 := _look
	var f0 := cam.fov
	if dur <= 0.01:
		_cut(pos, look, fov, _hand)
		return
	var tw := app.create_tween().set_parallel(true)
	tw.tween_property(cam, "position", pos, dur).set_trans(Tween.TRANS_SINE) \
		.set_ease(Tween.EASE_IN_OUT)
	tw.tween_method(func(v: float) -> void: _look = l0.lerp(look, v), 0.0, 1.0, dur) \
		.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_property(cam, "fov", fov, dur).set_trans(Tween.TRANS_SINE)
	await tw.finished


func _orbit(center: Vector3, look: Vector3, fov: float, dur: float,
		r0: float, r1: float, h0: float, h1: float, a0: float, a1: float) -> void:
	_cut(center + Vector3(cos(a0) * r0, h0, sin(a0) * r0), look, fov, _hand)
	var tw := app.create_tween()
	tw.tween_method(func(v: float) -> void:
		var a: float = lerpf(a0, a1, v)
		var r: float = lerpf(r0, r1, v)
		var h: float = lerpf(h0, h1, v)
		cam.position = center + Vector3(cos(a) * r, h, sin(a) * r)
		_look = look, 0.0, 1.0, maxf(0.05, dur))
	await tw.finished


func _track(node: Node3D, from: Vector3, to: Vector3, look_off: Vector3,
		fov: float, dur: float) -> void:
	var f0 := cam.fov
	var tw := app.create_tween().set_parallel(true)
	tw.tween_method(func(v: float) -> void:
		cam.position = node.position + from.lerp(to, v)
		_look = node.position + look_off, 0.0, 1.0, maxf(0.05, dur))
	tw.tween_property(cam, "fov", fov, maxf(0.05, dur))
	await tw.finished


# --------------------------------------------------------------------------- staging

func _clear_board() -> void:
	for p in 4:
		for t in 4:
			rules.tokens[p][t] = -1
	rules.current = 0
	board.sync(rules)
	for p in 4:
		for t in 4:
			board.tokens[p][t].visible = true
	board.hide_destination()


func _stage(entries: Array) -> void:
	_clear_board()
	for e in entries:
		rules.tokens[int(e[0])][int(e[1])] = int(e[2])
	board.sync(rules)


func _angle_for(house: int) -> float:
	match house:
		0: return deg_to_rad(28.0)
		1: return deg_to_rad(-142.0)
		2: return deg_to_rad(-34.0)
		_: return deg_to_rad(150.0)


func _side_of(a: Vector3, b: Vector3) -> Vector3:
	return (b - a).normalized().cross(Vector3.UP).normalized()


## A unit vector pointing away from the board centre, so a camera placed along it
## stands outside the rail and looks back in over the tiles.
func _outward(at: Vector3) -> Vector3:
	return Vector3(at.x, 0.0, at.z).normalized()


func Vec(x: float, y: float, z: float) -> Vector3:
	return Vector3(x, y, z)


func _spot(house: int, progress: int) -> Vector3:
	return LudoLayout.cell_world(LudoLayout.progress_cell(house, progress)) + Vector3(0, 0.02, 0)


## Fighters still in their yards are benches, not actors: hide them for close work.
func _hide_yard() -> void:
	for p in 4:
		for t in 4:
			if rules.token_progress(p, t) < 0:
				board.tokens[p][t].visible = false


# --------------------------------------------------------------------------- shots

func _shot(id: String, s: Dictionary) -> void:
	match id:
		"cold_open": await _cold_open(s)
		"reveal": await _reveal(s)
		"cast_sword": await _cast("sword", s)
		"cast_bow": await _cast("bow", s)
		"cast_mage": await _cast("mage", s)
		"cast_shield": await _cast("shield", s)
		"die": await _die(s)
		"run": await _run(s)
		"kill": await _kill(s)
		"fire": await _bolt("fire", s)
		"frost": await _bolt("frost", s)
		"venom": await _bolt("venom", s)
		"sword": await _sword(s)
		"heart": await _heart(s)
		"race": await _race(s)
		"win": await _win(s)
		"title": await _title(s)
		_:
			push_warning("unknown shot " + id)
			await _wait(float(s["dur"]))


func _cold_open(s: Dictionary) -> void:
	_clear_board()
	if env:
		env.ambient_light_energy = 0.22
	fade.color.a = 1.0
	var heart: Vector3 = board.heart.position
	_cut(heart + Vector3(2.3, 0.55, 2.5), heart + Vector3(0.0, -0.06, 0.0), 30.0)
	await _wait(0.3)
	await _fade_to(0.0, 1.3)
	await _glide(heart + Vector3(1.35, 0.72, 1.45), heart + Vector3(0.0, -0.02, 0.0), 27.0, 2.0)
	await _say_off(0.05)


func _reveal(s: Dictionary) -> void:
	_clear_board()
	if env:
		env.ambient_light_energy = 0.22
	var centre := Vector3(0, 0.12, 0)
	# Start outside the yards: a slow orbit at board radius passes through the
	# benches, and a shoulder plate filling the frame is not an establishing shot.
	_cut(centre + Vector3(cos(-0.55) * 5.4, 1.55, sin(-0.55) * 5.4), centre, 46.0)
	await _wait(0.2)
	_light_level(ambient, 2.4)
	_say(str(s.get("caption", "")), str(s.get("sub", "")))
	await _orbit(centre, centre + Vector3(0, 0.06, 0), 39.0, float(s["dur"]) - 0.2,
		5.4, 10.2, 1.55, 6.2, -0.55, 0.35)


func _cast(kind: String, s: Dictionary) -> void:
	if env:
		env.ambient_light_energy = ambient
	var house := 0
	var token := 0
	match kind:
		"sword":
			house = 0
			token = 0
		"bow":
			house = 2
			token = 1
		"mage":
			house = 1
			token = 2
		"shield":
			house = 3
			token = 3
	_stage([[house, token, 9]])
	for p in 4:
		for t in 4:
			board.tokens[p][t].visible = p == house and t == token
	var hero = board.tokens[house][token]
	var dir := Vector3(cos(_angle_for(house)), 0, sin(_angle_for(house)))
	hero.face_towards(hero.position + dir * 3.0)
	var a0 := atan2(dir.z, dir.x) + deg_to_rad(46.0)
	var off := Vector3(cos(a0), 0.0, sin(a0))
	# The die belongs to the dice beat, not to a character card.
	board.die.visible = false
	_cut(hero.position + off * 2.55 + Vector3(0, 1.12, 0),
		hero.position + Vector3(0, 0.40, 0), 32.0, 0.006)
	_say(str(s.get("caption", "")))
	await _wait(0.3)
	hero.attack()
	if kind == "bow":
		await _wait(0.55)
		fx.shoot(hero.position + Vector3(0, 0.50, 0) + dir * 0.16,
			hero.position + dir * 3.6 + Vector3(0, 0.55, 0), Color(1, 1, 1), "arrow", 0.0)
	elif kind == "mage":
		await _wait(0.45)
		fx.shoot(hero.position + Vector3(0, 0.48, 0) + dir * 0.16,
			hero.position + dir * 2.8 + Vector3(0, 0.55, 0),
			LudoLayout.HOUSES[house]["color"], "fire", 0.0)
	await _glide(hero.position + off * 2.0 + Vector3(0, 0.95, 0),
		hero.position + Vector3(0, 0.40, 0), 34.0, 1.1)


func _die(s: Dictionary) -> void:
	_clear_board()
	if env:
		env.ambient_light_energy = ambient
	var die = board.die
	die.visible = true
	die.reset()
	var at: Vector3 = die.position
	_cut(at + Vec(1.55, 1.25, 1.85), at + Vector3(0, 0.06, 0), 34.0, 0.004)
	_say(str(s.get("caption", "")))
	await _wait(0.2)
	die.roll(6)
	await _glide(at + Vec(1.22, 1.02, 1.45), at + Vector3(0, 0.05, 0), 30.0, 2.3)
	await _wait(0.1)
	# Rise over the die for the held beat: a roll is read from above.
	await _glide(at + Vec(1.05, 1.70, 1.30), at + Vector3(0, 0.02, 0), 34.0, 1.3)


func _run(s: Dictionary) -> void:
	_stage([[0, 0, 6]])
	_hide_yard()
	var hero = board.tokens[0][0]
	var ev: Dictionary = rules.apply_move(0, 0, 4)
	board.show_destination(0, 10)
	var side := Vector3(0.85, 0, -0.55).normalized()
	_cut(hero.position + side * 2.4 + Vector3(0, 0.85, 0),
		hero.position + Vector3(0, 0.40, 0), 36.0)
	_say(str(s.get("caption", "")), str(s.get("sub", "")))
	await _wait(0.1)
	board.play_move(ev, rules)
	await _track(hero, side * 2.4 + Vector3(0, 0.85, 0), side * 2.0 + Vector3(0, 0.75, 0),
		Vector3(0, 0.40, 0), 34.0, 2.6)
	await _wait(1.6)
	await _glide(hero.position + side * 1.75 + Vector3(0, 0.72, 0),
		hero.position + Vector3(0, 0.42, 0), 33.0, 1.2)
	await _say_off(0.5)
	board.hide_destination()


func _kill(s: Dictionary) -> void:
	var target := 22
	_clear_board()
	rules.tokens[0][0] = 20
	# One defender alone on the square: a single kill reads, a pile of six does not.
	var q := posmod(LudoLayout.START_INDEX[0] + target - LudoLayout.START_INDEX[1], 52)
	rules.tokens[1][0] = q
	board.sync(rules)
	_hide_yard()
	var mage = board.tokens[0][0]
	var vspot := _spot(1, q)
	var mid: Vector3 = mage.position.lerp(vspot, 0.5)
	var out := _outward(mid)
	_cut(mid + out * 2.9 + Vector3(0, 2.0, 0), mid + Vector3(0, 0.16, 0), 41.0, 0.004)
	_say(str(s.get("caption", "")))
	await _wait(0.15)
	var ev: Dictionary = rules.apply_move(0, 0, 2)
	board.play_move(ev, rules)
	# Walk in during the approach, then hold on the square for the clash.
	await _glide(vspot + out * 1.45 + Vector3(0, 0.9, 0), vspot + Vector3(0, 0.44, 0),
		32.0, 1.4)
	await _wait(1.3)
	await _glide(vspot + out * 2.05 + Vector3(0, 1.25, 0), vspot + Vector3(0, 0.40, 0),
		35.0, 2.0)
	await _wait(2.2)
	await _say_off(0.5)
	await _wait(1.6)


## A ranged kill in one breath, for the montage.
func _bolt(kind: String, s: Dictionary) -> void:
	var house: int = {"fire": 1, "frost": 3, "venom": 0}[kind]
	var victim: int = {"fire": 0, "frost": 2, "venom": 1}[kind]
	var attacker_token := 2
	var target := 22
	_clear_board()
	rules.tokens[house][attacker_token] = 20
	var q := posmod(LudoLayout.START_INDEX[house] + target - LudoLayout.START_INDEX[victim], 52)
	rules.tokens[victim][0] = q
	board.sync(rules)
	_hide_yard()
	var a = board.tokens[house][attacker_token]
	var vspot := _spot(victim, q)
	var mid: Vector3 = a.position.lerp(vspot, 0.5)
	var out := _outward(mid)
	_cut(mid + out * 2.6 + Vector3(0, 2.1, 0), mid + Vector3(0, 0.14, 0), 41.0, 0.005)
	var ev: Dictionary = rules.apply_move(house, attacker_token, 2)
	board.play_move(ev, rules)
	# Hold on the caster through the wind-up (the release is 0.34 s into the clip),
	# then push in on the victim as the spell lands.
	await _wait(0.7)
	await _glide(vspot + out * 1.35 + Vector3(0, 0.9, 0), vspot + Vector3(0, 0.44, 0),
		32.0, 0.6)
	await _wait(0.75)
	await _track(a, out * 1.8 + Vector3(0, 1.05, 0), out * 1.55 + Vector3(0, 0.95, 0),
		Vector3(0, 0.42, 0), 34.0, 0.9)
	await _wait(0.4)


func _sword(s: Dictionary) -> void:
	var target := 25
	_clear_board()
	rules.tokens[2][0] = target - 1
	rules.tokens[3][0] = posmod(LudoLayout.START_INDEX[2] + target - LudoLayout.START_INDEX[3], 52)
	board.sync(rules)
	_hide_yard()
	var a = board.tokens[2][0]
	var b = board.tokens[3][0]
	var mid: Vector3 = a.position.lerp(b.position, 0.5)
	var out := _outward(mid)
	_cut(a.position + out * 1.7 + Vector3(0, 1.45, 0), a.position + Vector3(0, 0.38, 0),
		34.0, 0.008)
	var ev: Dictionary = rules.apply_move(2, 0, 1)
	board.play_move(ev, rules)
	await _glide(_spot(2, target) + out * 1.8 + Vector3(0, 0.58, 0),
		_spot(2, target) + Vector3(0, 0.44, 0), 30.0, 1.5)
	await _wait(1.1)
	await _glide(_spot(2, target) + out * 2.1 + Vector3(0, 0.72, 0),
		_spot(2, target) + Vector3(0, 0.44, 0), 33.0, 0.9)


func _heart(s: Dictionary) -> void:
	_clear_board()
	for p in 4:
		for t in 2:
			rules.tokens[p][t] = LudoRules.GOAL
	board.sync(rules)
	var heart: Vector3 = board.heart.position
	fx.goal(heart, Color("#6ef0c2"))
	_cut(heart + Vector3(2.4, 0.45, 1.9), heart, 30.0, 0.005)
	_say(str(s.get("caption", "")))
	await _wait(0.2)
	await _orbit(Vector3(0, 0.4, 0), heart, 33.0, 2.6,
		3.6, 2.55, 1.1, 1.9, 0.65, 1.45)


func _race(s: Dictionary) -> void:
	_clear_board()
	for t in 3:
		rules.tokens[0][t] = LudoRules.GOAL
	rules.tokens[0][3] = 53
	board.sync(rules)
	var hero = board.tokens[0][3]
	var heart: Vector3 = board.heart.position
	# Stand off the line of the run, outside the rail: a low camera on the home
	# stretch fills half the frame with the void.
	var run: Vector3 = (heart - hero.position)
	run.y = 0.0
	var side: Vector3 = run.normalized().cross(Vector3.UP).normalized()
	_cut(hero.position + side * 2.4 + Vector3(0, 1.2, 0), hero.position + Vector3(0, 0.42, 0),
		40.0, 0.004)
	_say(str(s.get("caption", "")), str(s.get("sub", "")))
	await _wait(0.25)
	var ev: Dictionary = rules.apply_move(0, 3, 3)
	board.play_move(ev, rules)
	await _track(hero, side * 2.4 + Vector3(0, 1.2, 0), side * 2.0 + Vector3(0, 1.05, 0),
		Vector3(0, 0.42, 0), 37.0, 2.2)
	await _wait(0.2)
	await _orbit(Vector3(0, 0.4, 0), heart, 36.0, 1.8, 2.3, 3.3, 0.8, 1.4, 0.6, 1.3)
	await _say_off(0.5)
	await _wait(2.2)


func _win(s: Dictionary) -> void:
	_clear_board()
	for p in 4:
		for t in 4:
			rules.tokens[p][t] = LudoRules.GOAL
	board.sync(rules)
	fx.confetti(Vector3.ZERO)
	var heart: Vector3 = board.heart.position
	_cut(heart + Vector3(2.1, 0.9, 2.4), heart, 40.0, 0.003)
	_say(str(s.get("caption", "")))
	for p in 4:
		for t in 4:
			board.tokens[p][t].celebrate()
		await _wait(0.12)
	fx.goal(heart, Color("#6ef0c2"))
	await _orbit(Vector3(0, 0.3, 0), heart, 38.0, 5.4, 2.9, 4.4, 1.05, 1.9, 0.9, 2.2)
	await _say_off(0.6)


func _title(s: Dictionary) -> void:
	await _fade_to(1.0, 0.55)
	_cut(Vector3(0, 2.0, 3.0), Vector3.ZERO, 40.0)
	logo.text = "JEWEL COURT"
	tagline.text = "A three-dimensional Ludo story"
	cta.text = "WINDOWS  ·  ANDROID          github.com/hdfiresky/jewel-court"
	var tw := app.create_tween().set_parallel(true)
	tw.tween_property(logo, "modulate:a", 1.0, 1.2)
	tw.tween_property(tagline, "modulate:a", 1.0, 1.0).set_delay(0.9)
	tw.tween_property(cta, "modulate:a", 0.9, 0.9).set_delay(1.8)
	await _wait(6.0)
	tw = app.create_tween().set_parallel(true)
	tw.tween_property(logo, "modulate:a", 0.0, 1.0)
	tw.tween_property(tagline, "modulate:a", 0.0, 0.8)
	tw.tween_property(cta, "modulate:a", 0.0, 0.8)
	await _wait(2.6)
	await _fade_to(1.0, 1.2)
