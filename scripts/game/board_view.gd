class_name BoardView
extends Node3D

signal captured(at: Vector3, victim: int)
signal heart_pulsed(player: int)
signal dice_impact(at: Vector3, strength: float)
signal move_started(token: TokenView)
signal move_finished()
signal duel_started(at: Vector3, span: float)

const TRAY_XZ := Vector2(5.45, 3.45)
const TABLE_Y := -0.4525

var tokens: Array = []
var die: DiceView
var heart: Node3D
## Shared effects rig, owned by the app so captures and goals sparkle from one place.
var fx: Fx
var tray_pos := Vector3(TRAY_XZ.x, TABLE_Y, TRAY_XZ.y)
var _heart_mat: StandardMaterial3D
var _heart_light: OmniLight3D
var _base_lights: Array[OmniLight3D] = []
var _active_light := 0
var _heart_boost := 0.0
var _marker: Node3D
var _marker_ring: MeshInstance3D
var _marker_gem: MeshInstance3D
var _marker_mat: StandardMaterial3D
var _movable: Array = []
var _movable_player := -1
var _hovered: TokenView
var _debug_cells: MeshInstance3D
var _time := 0.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()
	_build_board()
	_build_tray()
	_build_heart()
	_build_tokens()
	_build_marker()
	_build_debug_cells()
	_build_lights()


func _build_board() -> void:
	var scene: PackedScene = load("res://assets/models/board.glb")
	var root := scene.instantiate()
	root.name = "Board"
	add_child(root)
	var top: MeshInstance3D = root.find_child("BoardTop", true, false)
	if top:
		var base: StandardMaterial3D = top.mesh.surface_get_material(0)
		if base == null:
			base = StandardMaterial3D.new()
		var m: StandardMaterial3D = base.duplicate()
		m.albedo_texture = load("res://assets/textures/board_albedo.png")
		m.roughness_texture = load("res://assets/textures/board_roughness.png")
		m.metallic_texture = load("res://assets/textures/board_metalness.png")
		m.roughness = 1.8
		m.metallic = 0.7
		m.metallic_specular = 0.4
		m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		top.material_override = m
		top.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# the four altar wedges read better matte than lacquered
	for wedge in root.find_children("AltarInlay*", "MeshInstance3D", true, false):
		var idx: int = clampi(int(String(wedge.name).right(1)), 0, 3)
		var house: Dictionary = LudoLayout.HOUSES[idx]
		var wm := StandardMaterial3D.new()
		wm.albedo_color = Color(house["color"]).darkened(0.62)
		wm.cull_mode = BaseMaterial3D.CULL_DISABLED
		wm.metallic = 0.12
		wm.roughness = 0.52
		wm.emission_enabled = true
		wm.emission = Color(house["color"])
		wm.emission_energy_multiplier = 0.0
		wedge.material_override = wm


func _build_tray() -> void:
	var scene: PackedScene = load("res://assets/models/tray.glb")
	var root := scene.instantiate()
	root.name = "Tray"
	root.position = tray_pos
	add_child(root)
	var dice_scene: PackedScene = load("res://assets/models/die.glb")
	die = DiceView.new()
	add_child(die)
	die.setup(dice_scene, tray_pos + Vector3(0, 0.316, 0))
	die.impact.connect(func(at: Vector3, strength: float) -> void: dice_impact.emit(at, strength))


func _build_heart() -> void:
	var scene: PackedScene = load("res://assets/models/heart.glb")
	heart = scene.instantiate()
	heart.name = "Heartstone"
	heart.position = Vector3(0, 0.66, 0)
	heart.scale = Vector3.ONE * 0.85
	add_child(heart)
	var stone: MeshInstance3D = heart.find_child("Heartstone", true, false)
	if stone:
		var base: StandardMaterial3D = stone.mesh.surface_get_material(0)
		if base == null:
			base = StandardMaterial3D.new()
			base.albedo_color = Color("#16b98a")
		_heart_mat = base.duplicate()
		_heart_mat.albedo_color = Color("#12a87c")
		_heart_mat.emission = Color("#1fd39c")
		_heart_mat.emission_energy_multiplier = 0.5
		_heart_mat.metallic = 0.45
		_heart_mat.roughness = 0.14
		_heart_mat.clearcoat_enabled = false
		_heart_mat.rim_enabled = true
		_heart_mat.rim = 0.35
		stone.material_override = _heart_mat
		stone.layers = 2
	_heart_light = OmniLight3D.new()
	_heart_light.light_color = Color("#58f0c0")
	_heart_light.light_energy = 0.6
	_heart_light.light_cull_mask = 1
	_heart_light.omni_range = 1.9
	_heart_light.position = Vector3(0, 0.66, 0)
	add_child(_heart_light)
	# a soft pool of light on the altar
	var pool := OmniLight3D.new()
	pool.light_color = Color("#41dcae")
	pool.light_energy = 0.28
	pool.omni_range = 1.1
	pool.position = Vector3(0, 0.22, 0)
	add_child(pool)


func _build_tokens() -> void:
	for p in LudoRules.PLAYERS:
		var row := []
		for t in LudoRules.TOKENS:
			var token := TokenView.new()
			token.name = "T%d_%d" % [p, t]
			add_child(token)
			token.setup(p, t, LudoLayout.HOUSES[p])
			token.place(LudoLayout.base_slot(p, t), 1.0)
			row.append(token)
		tokens.append(row)


func _build_debug_cells() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var half := LudoLayout.CELL * 0.5
	var marks := {}
	for p in 4:
		for s in 4:
			marks[Vector2i(LudoLayout.BASE_SLOTS[p][s])] = Color(0.2, 0.95, 1.0, 0.42)
		for c in LudoLayout.HOME_CELLS[p]:
			marks[Vector2i(c)] = Color(LudoLayout.HOUSES[p]["color"], 0.34)
		marks[LudoLayout.TRACK[LudoLayout.START_INDEX[p]]] = Color(LudoLayout.HOUSES[p]["color"], 0.55)
	for idx in LudoLayout.STAR_INDEX:
		marks[LudoLayout.TRACK[idx]] = Color(1.0, 0.86, 0.35, 0.55)
	for idx in LudoLayout.TRACK_LEN:
		var cell: Vector2i = LudoLayout.TRACK[idx]
		if not marks.has(cell):
			marks[cell] = Color(1, 1, 1, 0.13)
	var corners: Array[Vector3] = [
		Vector3(-half, 0, -half), Vector3(half, 0, -half),
		Vector3(half, 0, half), Vector3(-half, 0, half),
	]
	for key in marks:
		var c := LudoLayout.cell_world(Vector2(key)) + Vector3(0, 0.006, 0)
		var col: Color = marks[key]
		for i in [0, 1, 2, 0, 2, 3]:
			st.set_color(col)
			st.add_vertex(c + corners[i])
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.vertex_color_use_as_albedo = true
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	_debug_cells = MeshInstance3D.new()
	_debug_cells.name = "DebugCells"
	_debug_cells.mesh = st.commit()
	_debug_cells.material_override = mat
	_debug_cells.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_debug_cells.visible = false
	add_child(_debug_cells)


func set_debug_cells(on: bool) -> void:
	if _debug_cells:
		_debug_cells.visible = on


func toggle_debug_cells() -> bool:
	set_debug_cells(not (_debug_cells != null and _debug_cells.visible))
	return _debug_cells != null and _debug_cells.visible


func _build_marker() -> void:
	_marker = Node3D.new()
	_marker.name = "Destination"
	_marker.visible = false
	add_child(_marker)
	_marker_ring = MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = 0.13
	torus.outer_radius = 0.185
	torus.rings = 32
	torus.ring_segments = 8
	_marker_ring.mesh = torus
	_marker_gem = MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(0.085, 0.085, 0.085)
	_marker_gem.mesh = box
	_marker_gem.position.y = 0.30
	_marker_gem.rotation = Vector3(0.6, 0.6, 0.0)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.albedo_color = Color(1, 1, 1, 0.9)
	mat.vertex_color_use_as_albedo = false
	_marker_ring.material_override = mat
	_marker_gem.material_override = mat
	_marker_mat = mat
	_marker_ring.position.y = 0.02
	_marker.add_child(_marker_ring)
	_marker.add_child(_marker_gem)


func _build_lights() -> void:
	var centers := [Vector2(3, 3), Vector2(12, 3), Vector2(12, 12), Vector2(3, 12)]
	for p in 4:
		var light := OmniLight3D.new()
		light.light_color = LudoLayout.HOUSES[p]["color"]
		light.light_energy = 0.0
		light.omni_range = 3.4
		light.omni_attenuation = 1.4
		light.position = LudoLayout.cell_world(centers[p]) + Vector3(0, 0.55, 0)
		add_child(light)
		_base_lights.append(light)


func _process(delta: float) -> void:
	_time += delta
	if heart:
		heart.rotation.y += delta * 0.22
		heart.position.y = 0.66 + sin(_time * 0.9) * 0.025
	if _heart_light:
		_heart_boost = maxf(_heart_boost - delta * 2.4, 0.0)
		_heart_light.light_energy = 0.6 + sin(_time * 1.7) * 0.08 + _heart_boost * 2.6
	for p in 4:
		var target := (0.95 + sin(_time * 2.2) * 0.12) if p == _active_light else 0.0
		var light := _base_lights[p]
		light.light_energy = lerpf(light.light_energy, target, delta * 3.0)
		# A faded-down omni still sits in the light list and is still evaluated for
		# every pixel it reaches. Park it until its house is up again.
		var lit := light.light_energy > 0.02
		if light.visible != lit:
			light.visible = lit
	if _marker.visible:
		_marker.rotation.y += delta * 1.4
		_marker_gem.position.y = 0.30 + sin(_time * 2.6) * 0.03
		_marker_ring.scale = Vector3.ONE * (1.0 + sin(_time * 3.2) * 0.08)


func sync(rules: LudoRules) -> void:
	var plan := _plan(rules)
	for p in 4:
		for t in 4:
			var token: TokenView = tokens[p][t]
			token.place(plan[p][t]["pos"], plan[p][t]["scale"], true)
			if rules.token_progress(p, t) < 0:
				token.lay_weapon()
			else:
				token.arm()
	_active_light = rules.current
	clear_movable()


func set_active_house(p: int) -> void:
	_active_light = p


## Only the houses in play put fighters on the cloth: the rest stay in the box.
## An empty list shows every house, which is the court the menu frames behind.
func set_playing(houses: Array) -> void:
	for p in LudoRules.PLAYERS:
		var on := houses.is_empty() or houses.has(p)
		for t in LudoRules.TOKENS:
			tokens[p][t].visible = on


func _plan(rules: LudoRules) -> Array:
	var plan := []
	for p in 4:
		plan.append([])
		for t in 4:
			plan[p].append({"pos": LudoLayout.base_slot(p, t), "scale": 1.0})
	var groups := {}
	for p in 4:
		for t in 4:
			var prog := rules.token_progress(p, t)
			if prog < 0:
				plan[p][t] = {"pos": LudoLayout.base_slot(p, t), "scale": 1.0}
			elif prog == LudoRules.GOAL:
				plan[p][t] = {"pos": LudoLayout.goal_slot(p, t), "scale": 0.40}
			else:
				var cell := LudoLayout.progress_cell(p, prog)
				var key := Vector2i(cell)
				if not groups.has(key):
					groups[key] = []
				groups[key].append(Vector2i(p, t))
				plan[p][t] = {"pos": LudoLayout.cell_world(cell), "scale": 1.0}
	for key in groups:
		var list: Array = groups[key]
		var n := list.size()
		if n <= 1:
			continue
		# gems sharing a square stand on a compact grid centred on the cell,
		# shrunk just enough that no two outlines touch.
		var crowd: Dictionary = _cluster(n)
		var slots: Array[Vector2] = crowd["pts"]
		for i in n:
			var who: Vector2i = list[i]
			var pos: Vector3 = plan[who.x][who.y]["pos"]
			pos.x += slots[i].x
			pos.z += slots[i].y
			plan[who.x][who.y] = {"pos": pos, "scale": crowd["scale"]}
	return plan


## Grid slots and pawn scale for n gems sharing one square, centred on that square.
## Gems stay inside the cell even when every house piles onto a single star.
func _cluster(n: int) -> Dictionary:
	var cols := 1
	while cols * cols < n:
		cols += 1
	var rows := int(ceil(float(n) / float(cols)))
	var spacing := 0.19 / ((cols - 1) * 0.5 + 0.43)
	var out: Array[Vector2] = []
	for i in n:
		var row := int(floor(float(i) / float(cols)))
		var in_row := mini(cols, n - row * cols)
		var col := i % cols
		out.append(Vector2(
			(col - (in_row - 1) * 0.5) * spacing,
			(row - (rows - 1) * 0.5) * spacing
		))
	return {"pts": out, "scale": 0.86 * spacing / 0.248}


func settle(rules: LudoRules, duration := 0.18) -> void:
	var plan := _plan(rules)
	for p in 4:
		for t in 4:
			var token: TokenView = tokens[p][t]
			var entry: Dictionary = plan[p][t]
			token.set_scale_target(entry["scale"])
			var tw := create_tween()
			tw.tween_property(token, "position", entry["pos"], duration).set_trans(Tween.TRANS_SINE)
	await get_tree().create_timer(duration).timeout


func set_movable(player: int, ids: Array) -> void:
	clear_movable()
	_movable_player = player
	_movable = ids.duplicate()
	for t in 4:
		var token: TokenView = tokens[player][t]
		token.selectable = ids.has(t)


func clear_movable() -> void:
	_movable_player = -1
	_movable = []
	for p in 4:
		for t in 4:
			tokens[p][t].selectable = false
			tokens[p][t].hovered = false
	_hovered = null
	hide_destination()


func is_movable(player: int, token: int) -> bool:
	return player == _movable_player and _movable.has(token)


func pick(camera: Camera3D, screen_pos: Vector2) -> TokenView:
	var from := camera.project_ray_origin(screen_pos)
	var to := from + camera.project_ray_normal(screen_pos) * 40.0
	var query := PhysicsRayQueryParameters3D.create(from, to, 2)
	query.collide_with_areas = false
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit and hit.collider and hit.collider.has_meta("token_owner"):
		var token: TokenView = hit.collider.get_meta("token_owner")
		# a house out of play leaves its fighters in the box: nothing to pick up
		return token if token.visible else null
	return null


func hover_token(camera: Camera3D, screen_pos: Vector2) -> TokenView:
	var found := pick(camera, screen_pos)
	if found == _hovered:
		return _hovered
	if _hovered:
		_hovered.hovered = false
	_hovered = found
	if _hovered and is_movable(_hovered.player, _hovered.token):
		_hovered.hovered = true
		Input.set_default_cursor_shape(Input.CURSOR_POINTING_HAND)
	else:
		Input.set_default_cursor_shape(Input.CURSOR_ARROW)
	return _hovered


func show_destination(player: int, progress: int) -> void:
	var pos: Vector3
	if progress >= LudoRules.GOAL:
		pos = LudoLayout.goal_slot(player, 0)
	else:
		pos = LudoLayout.cell_world(LudoLayout.progress_cell(player, progress))
	_marker.position = pos
	_marker.visible = true
	var c: Color = LudoLayout.HOUSES[player]["color"]
	_marker_mat.albedo_color = Color(c.lerp(Color.WHITE, 0.25), 0.95)
	_marker_ring.scale = Vector3.ONE


func hide_destination() -> void:
	if _marker:
		_marker.visible = false


## World box of the court the camera frames: the board itself.
func bounds() -> AABB:
	return _mesh_bounds(["Board"])


## Board plus die tray: the camera keeps this inside the frame sideways.
func court_bounds() -> AABB:
	return _mesh_bounds(["Board", "Tray"])


func _mesh_bounds(names: Array) -> AABB:
	var box := AABB()
	var found := false
	for node_name in names:
		var root := get_node_or_null(node_name)
		if root == null:
			continue
		for node in root.find_children("*", "MeshInstance3D", true, false):
			var mesh_node := node as MeshInstance3D
			if mesh_node.mesh == null:
				continue
			var piece: AABB = mesh_node.global_transform * mesh_node.get_aabb()
			box = piece if not found else box.merge(piece)
			found = true
	if not found:
		return AABB(Vector3(-4, -0.5, -4), Vector3(8, 1, 8))
	return box


func play_move(event: Dictionary, rules: LudoRules) -> void:
	var p: int = event["player"]
	var t: int = event["token"]
	var token: TokenView = tokens[p][t]
	var steps: Array = event["steps"]
	var hits: Array = event["captured"]
	var from: int = event["from"]
	var count := maxi(steps.size(), 1)
	var step_time := clampf(1.9 / count, 0.10, 0.26)
	var running := count > 2
	move_started.emit(token)

	# Archer and mage strike across the court: with the victim more than one cell away
	# they shoot from where they stand, wait for the fall, and then walk over the cell.
	# A capture on the very next cell is still at arm's length and keeps the old beat.
	var destination := _step_world(p, t, int(steps[steps.size() - 1]))
	var ranged := token.is_ranged() and from >= 0 and steps.size() > 1 and not hits.is_empty()
	if ranged:
		await _shoot(token, hits, destination)

	for i in steps.size():
		var progress: int = steps[i]
		var target := _step_world(p, t, progress)
		var is_first := i == 0
		var yard_entry: bool = is_first and bool(event["yard"])
		if yard_entry:
			# stoop for the weapon laid at its feet, then run out with it
			await token.pick_up()
			await token.step_to(target, 0.55, true)
		else:
			await token.step_to(target, step_time, running and i < steps.size() - 1)
		Sound.hop(i)
		if event["goal"] and progress >= LudoRules.GOAL:
			token.set_scale_target(0.40)
			token.celebrate()
			_pulse_heart()
			heart_pulsed.emit(p)
	if not ranged and not hits.is_empty():
		await _clash(token, hits)
	await settle(rules)
	move_finished.emit()


## Where a step ends: a track cell, or the fighter's own slot on the heartstone.
func _step_world(p: int, t: int, progress: int) -> Vector3:
	if progress >= LudoRules.GOAL:
		return LudoLayout.goal_slot(p, t)
	return LudoLayout.cell_world(LudoLayout.progress_cell(p, progress))


## Shoot every victim on the square from where the fighter stands, then let them fall.
## A pile of victims is a volley, not one arrow doing twelve jobs.
func _shoot(token: TokenView, hits: Array, destination: Vector3) -> void:
	var span := token.position.distance_to(destination)
	token.face_towards(destination)
	duel_started.emit(token.position.lerp(destination, 0.5) + Vector3(0, 0.12, 0), span)
	token.attack()
	# the release comes a beat into the clip; the projectile leaves the hand then
	await get_tree().create_timer(0.34).timeout
	var tint: Color = LudoLayout.HOUSES[token.player]["color"]
	var kind := token.shot_kind()
	var muzzle := token.position + Vector3(0, 0.48, 0)
	var aim_dir := destination - token.position
	if aim_dir.length() > 0.01:
		muzzle += aim_dir.normalized() * 0.18
	var stagger := clampf(0.70 / float(maxi(hits.size() - 1, 1)), 0.05, 0.14)
	var delay := 0.0
	var flight := 0.0
	for hit in hits:
		var victim: TokenView = tokens[hit["player"]][hit["token"]]
		var aim := victim.position + Vector3(0, 0.42, 0)
		# shoot() returns its own delay plus its flight, so the last call alone is the
		# moment the final victim is hit
		flight = fx.shoot(muzzle, aim, tint, kind, delay)
		delay += stagger
	await get_tree().create_timer(flight).timeout
	for i in hits.size():
		var hit: Dictionary = hits[i]
		var victim: TokenView = tokens[hit["player"]][hit["token"]]
		# a pile of victims is one event, not twelve stacked fireworks
		if i < 3:
			captured.emit(victim.position, hit["player"])
		victim.die()
	await get_tree().create_timer(1.0).timeout
	for hit in hits:
		var victim: TokenView = tokens[hit["player"]][hit["token"]]
		victim.vanish_home(LudoLayout.base_slot(hit["player"], hit["token"]))
	await get_tree().create_timer(0.42).timeout


## Adjacent capture, at arm's length: strike, let the victims fall, fade them home.
func _clash(token: TokenView, hits: Array) -> void:
	var at := token.position
	duel_started.emit(at, 0.0)
	token.attack()
	for i in hits.size():
		var hit: Dictionary = hits[i]
		var victim: TokenView = tokens[hit["player"]][hit["token"]]
		if i < 3:
			captured.emit(at, hit["player"])
		victim.die()
	await get_tree().create_timer(1.3).timeout
	for hit in hits:
		var victim: TokenView = tokens[hit["player"]][hit["token"]]
		victim.vanish_home(LudoLayout.base_slot(hit["player"], hit["token"]))
	await get_tree().create_timer(0.8).timeout


func send_home(player: int, token: int) -> void:
	var victim: TokenView = tokens[player][token]
	var home := LudoLayout.base_slot(player, token)
	await victim.vanish_home(home)


func _pulse_heart() -> void:
	_heart_boost = 1.35
	var tw := create_tween()
	tw.tween_property(heart, "scale", Vector3.ONE * 0.98, 0.16)
	tw.tween_property(heart, "scale", Vector3.ONE * 0.85, 0.34)
