class_name Fx
extends Node3D

const ARROW_PATH := "res://assets/projectiles/steel_arrow.glb"

var _dust: CPUParticles3D


func _ready() -> void:
	_dust = CPUParticles3D.new()
	_dust.amount = 48
	_dust.lifetime = 18.0
	_dust.preprocess = 9.0
	_dust.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	_dust.emission_box_extents = Vector3(9, 1.2, 9)
	_dust.direction = Vector3(0, 1, 0)
	_dust.spread = 30.0
	_dust.initial_velocity_min = 0.02
	_dust.initial_velocity_max = 0.10
	_dust.gravity = Vector3(0, 0.004, 0)
	_dust.scale_amount_min = 0.012
	_dust.scale_amount_max = 0.028
	_dust.color = Color(1.0, 0.86, 0.66, 0.35)
	var mesh := SphereMesh.new()
	mesh.radius = 0.5
	mesh.height = 1.0
	mesh.radial_segments = 4
	mesh.rings = 2
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.albedo_color = Color(1.0, 0.88, 0.68, 0.5)
	mat.vertex_color_use_as_albedo = true
	mesh.material = mat
	_dust.mesh = mesh
	_dust.position = Vector3(0, 0.5, 0)
	add_child(_dust)


func _glow_material(color: Color, additive := true) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if additive else BaseMaterial3D.BLEND_MODE_MIX
	mat.albedo_color = color
	mat.emission_enabled = true
	mat.emission = color
	mat.emission_energy_multiplier = 2.0
	mat.vertex_color_use_as_albedo = true
	return mat


func _burst(at: Vector3, color: Color, count: int, speed: float, size: float, gravity := -5.0, life := 0.9) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.amount = count
	p.lifetime = life
	p.one_shot = true
	p.explosiveness = 0.95
	p.direction = Vector3(0, 1, 0)
	p.spread = 180.0
	p.initial_velocity_min = speed * 0.45
	p.initial_velocity_max = speed
	p.gravity = Vector3(0, gravity, 0)
	p.scale_amount_min = size * 0.5
	p.scale_amount_max = size
	p.angular_velocity_min = -180
	p.angular_velocity_max = 180
	p.color = color
	var mesh := QuadMesh.new()
	mesh.size = Vector2(1.0, 1.0)
	mesh.material = _sprite_material(Color(1, 1, 1, 1))
	p.mesh = mesh
	p.position = at
	add_child(p)
	p.emitting = true
	get_tree().create_timer(life + 1.0).timeout.connect(p.queue_free)
	return p


func capture(at: Vector3, color: Color) -> void:
	_burst(at + Vector3(0, 0.10, 0), color, 26, 3.4, 0.055, -6.0, 1.0)
	ring(at + Vector3(0, 0.03, 0), color, 0.55, 0.55)
	sparkle(at + Vector3(0, 0.02, 0), color, 10)


## A bowshot or a spell crossing the court. Returns the time from launch to impact
## (including `delay`), so the caller can time the victim's fall with the hit.
##
## The arrow is the game's own steel arrow (built by tools/skyrim/build_arrow.py, one
## unit long, tip down -Z). A mage casts the school its house favours - fire, frost,
## shock, or the Emerald court's venom - out of the game's own effect textures
## (extracted by tools/skyrim/build_fx.py): a flame sheet, a bolt strip, ice shards and
## mist, each an additive billboard with a light behind it.
func shoot(from: Vector3, to: Vector3, color: Color, kind := "arrow", delay := 0.0) -> float:
	var dist := from.distance_to(to)
	var flight := clampf(0.22 + dist * 0.16, 0.30, 0.85)
	var root := Node3D.new()
	root.position = from
	add_child(root)
	var aim: Node3D = null
	var spin: Node3D = null
	var spark := color
	var arc := 0.0
	if kind == "arrow":
		var scene: PackedScene = _arrow_scene()
		if scene:
			var mi: Node3D = scene.instantiate()
			mi.scale = Vector3.ONE * 0.30
			root.add_child(mi)
			_glint(mi, Color(1.0, 0.94, 0.80))
			aim = mi
		spark = Color(1.0, 0.93, 0.78)
		arc = clampf(dist * 0.05, 0.03, 0.22)
	elif _SPELLS.has(kind):
		var spec: Dictionary = _SPELLS[kind]
		spark = spec["spark"]
		aim = Node3D.new()
		root.add_child(aim)
		spin = Node3D.new()
		aim.add_child(spin)
		_build_school(kind, spec, aim, spin)
		aim.add_child(_puff(spec))
		aim.add_child(_light(spec))
	else:
		var bolt := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2(0.14, 0.14)
		bolt.mesh = quad
		bolt.material_override = _fx_material("glow_spot", Color(color, 0.9))
		bolt.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(bolt)
		aim = bolt
	var place := func(k: float) -> void:
		var point := from.lerp(to, k) + Vector3.UP * (sin(k * PI) * arc)
		root.position = point
		if aim == null:
			return
		if spin != null:
			spin.rotation.z += 0.14
		if kind == "fire" or kind == "poison":
			aim.scale = Vector3.ONE * (0.88 + randf() * 0.24)
		var ahead_k := minf(k + 0.04, 1.0)
		var ahead := from.lerp(to, ahead_k) + Vector3.UP * (sin(ahead_k * PI) * arc)
		if point.distance_squared_to(ahead) > 1e-8:
			aim.look_at(ahead, Vector3.UP)
	var tw := create_tween()
	if delay > 0.0:
		tw.tween_interval(delay)
	tw.tween_method(place, 0.0, 1.0, flight).set_trans(Tween.TRANS_LINEAR)
	tw.tween_callback(func() -> void:
		_burst(to, spark, 15, 2.1, 0.022 if kind != "arrow" else 0.035, -2.0, 0.6)
		sparkle(to, spark, 8)
		if kind != "arrow":
			_school_hit(kind, to, spark)
		root.queue_free())
	return delay + flight


## The four court schools. `rise` is the trail's own drift, `light` its lamp; sizes are
## kept small because the real work is done by the textured quads in `_build_school`.
const _SPELLS := {
	"fire": {"core": Color(1.0, 0.66, 0.26), "spark": Color(1.0, 0.42, 0.08),
		"rise": 0.90, "amount": 16, "life": 0.36, "spread": 40.0,
		"speed": Vector2(0.20, 0.62), "size": 0.040, "glow": 0.60,
		"light": 0.60, "reach": 0.90},
	"frost": {"core": Color(0.55, 0.86, 1.0), "spark": Color(0.70, 0.92, 1.0),
		"rise": -0.15, "amount": 14, "life": 0.50, "spread": 90.0,
		"speed": Vector2(0.03, 0.13), "size": 0.022, "glow": 0.45,
		"light": 0.40, "reach": 0.80},
	"shock": {"core": Color(0.58, 0.63, 1.0), "spark": Color(0.48, 0.54, 1.0),
		"rise": 0.20, "amount": 26, "life": 0.18, "spread": 180.0,
		"speed": Vector2(0.50, 1.30), "size": 0.020, "glow": 0.35,
		"light": 0.60, "reach": 0.85},
	"poison": {"core": Color(0.58, 0.94, 0.30), "spark": Color(0.34, 0.72, 0.14),
		"rise": -0.50, "amount": 14, "life": 0.45, "spread": 60.0,
		"speed": Vector2(0.05, 0.18), "size": 0.028, "glow": 0.45,
		"light": 0.40, "reach": 0.75},
}

static var _arrow_cache: PackedScene
static var _dot_texture: GradientTexture2D
var _textures := {}


func _arrow_scene() -> PackedScene:
	if _arrow_cache == null and ResourceLoader.exists(ARROW_PATH):
		_arrow_cache = load(ARROW_PATH)
	return _arrow_cache


## A soft round sprite, generated once: every ember, snowflake and spark is a billboard
## of this, tinted by the particle colour.
func _soft_dot() -> GradientTexture2D:
	if _dot_texture != null:
		return _dot_texture
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.42, 1.0])
	g.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0.55),
		Color(1, 1, 1, 0)])
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	t.width = 64
	t.height = 64
	_dot_texture = t
	return t


func _sprite_material(color: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	m.billboard_keep_scale = true
	m.vertex_color_use_as_albedo = true
	m.albedo_color = color
	m.albedo_texture = _soft_dot()
	m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.disable_receive_shadows = true
	return m


## The game's own effect textures, loaded once. Missing files simply yield a null
## texture, so a fresh checkout still runs (the bolt then draws as its glow alone).
func _fx_texture(name: String) -> Texture2D:
	if _textures.has(name):
		return _textures[name]
	var path := "res://assets/fx/%s.png" % name
	var tex: Texture2D = load(path) if ResourceLoader.exists(path) else null
	_textures[name] = tex
	return tex


## An additive, unshaded billboard over one of those textures. `billboard` off keeps
## the quad's own orientation, which is how the lightning strip is laid along flight.
func _fx_material(name: String, tint: Color, billboard := true) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.albedo_texture = _fx_texture(name)
	m.albedo_color = tint
	if billboard:
		m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
		m.billboard_keep_scale = true
	m.texture_repeat = true
	m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.disable_receive_shadows = true
	return m


## Pick one cell of an atlas (the ice and mist sheets are grids of variants).
func _sheet(m: StandardMaterial3D, cols: int, rows: int, cell: int) -> void:
	m.uv1_scale = Vector3(1.0 / cols, 1.0 / rows, 1.0)
	m.uv1_offset = Vector3(float(cell % cols) / cols, float(cell / cols) / rows, 0.0)


## Slide a texture along its V axis for `seconds`: the flame rises, the bolt writhes.
func _flow(m: StandardMaterial3D, seconds: float, speed: float, up := false) -> void:
	var tw := create_tween()
	tw.tween_property(m, "uv1_offset", Vector3(0.0, speed * seconds * (1.0 if up else -1.0), 0.0),
		seconds)


## A small hot heart for every bolt, drawn from the game's glow texture.
func _core_glow(spec: Dictionary, aim: Node3D, size: float) -> void:
	var mi := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * size
	mi.mesh = quad
	mi.material_override = _fx_material("glow_spot", Color(
		(spec["core"] as Color).lerp(Color(1, 0.98, 0.92), 0.55), 0.9))
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	aim.add_child(mi)


## The body of each school, built from the game's own art. Fire is the flame sheet
## scrolled upward; frost is a swirl of ice shard sprites; shock is two crossed bolt
## strips laid along the flight line; the Emerald court's venom is a green mist.
func _build_school(kind: String, spec: Dictionary, aim: Node3D, spin: Node3D) -> void:
	if kind == "fire":
		var wide := MeshInstance3D.new()
		var wide_quad := QuadMesh.new()
		wide_quad.size = Vector2(0.23, 0.41)
		wide.mesh = wide_quad
		var halo := _fx_material("fire_wave", Color(1.0, 0.46, 0.16, 0.55))
		wide.material_override = halo
		wide.position = Vector3(0, 0, -0.03)
		wide.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		aim.add_child(wide)
		_flow(halo, 2.6, 1.2, true)
		var core := MeshInstance3D.new()
		var core_quad := QuadMesh.new()
		core_quad.size = Vector2(0.13, 0.27)
		core.mesh = core_quad
		var flame := _fx_material("fire_wave", Color(1.0, 0.84, 0.56, 1.0))
		core.material_override = flame
		core.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		aim.add_child(core)
		_flow(flame, 2.6, 2.0, true)
		_core_glow(spec, aim, 0.10)
	elif kind == "frost":
		for i in 6:
			var shard := MeshInstance3D.new()
			var quad := QuadMesh.new()
			var s := randf_range(0.095, 0.145)
			quad.size = Vector2(s, s * 1.9)
			shard.mesh = quad
			var ice := _fx_material("ice_shards", Color(0.88, 0.97, 1.0, 1.0))
			_sheet(ice, 4, 4, (i * 5 + 2) % 16)
			shard.material_override = ice
			var a := i * TAU / 6.0
			shard.position = Vector3(cos(a) * 0.045, sin(a) * 0.045, randf_range(-0.06, 0.06))
			shard.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			spin.add_child(shard)
		_core_glow(spec, aim, 0.13)
	elif kind == "shock":
		var rail := Node3D.new()
		rail.rotation.x = -PI * 0.5
		aim.add_child(rail)
		for i in 2:
			var strip := MeshInstance3D.new()
			var quad := QuadMesh.new()
			quad.size = Vector2(0.085, 0.44)
			strip.mesh = quad
			var arc := _fx_material("shock_bolt", Color(0.58, 0.52, 1.0, 1.0), false)
			strip.material_override = arc
			# crossed diagonals, so the bolt has a body whichever way it is seen
			strip.rotation.y = (0.5 if i == 0 else -0.5) * PI * 0.5
			strip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			rail.add_child(strip)
			_flow(arc, 2.6, 2.4, true)
		_core_glow(spec, aim, 0.10)
	elif kind == "poison":
		for i in 2:
			var mist := MeshInstance3D.new()
			var quad := QuadMesh.new()
			var s := 0.25 if i == 0 else 0.36
			quad.size = Vector2(s, s)
			mist.mesh = quad
			var wisp := _fx_material("wisps", Color(0.54, 0.96, 0.36, 0.95 if i == 0 else 0.50))
			_sheet(wisp, 2, 2, i)
			mist.material_override = wisp
			mist.position = Vector3(0, 0, 0.02 - 0.04 * i)
			mist.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			aim.add_child(mist)
		_core_glow(spec, aim, 0.08)
		aim.add_child(_drips())


## The moving body of a spell: a small local plume that travels with the bolt.
func _puff(spec: Dictionary) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.amount = int(spec["amount"])
	p.lifetime = float(spec["life"])
	p.local_coords = true
	p.direction = Vector3(0, 1, 0)
	p.spread = float(spec["spread"])
	p.initial_velocity_min = spec["speed"].x
	p.initial_velocity_max = spec["speed"].y
	p.gravity = Vector3(0, spec["rise"], 0)
	p.scale_amount_min = 0.55
	p.scale_amount_max = 1.25
	p.color = Color(spec["core"], 0.55)
	var ramp := Gradient.new()
	ramp.set_color(0, Color(spec["core"], 1.0))
	ramp.set_color(1, Color(spec["spark"], 0.0))
	p.color_ramp = ramp
	var quad := QuadMesh.new()
	quad.size = Vector2(spec["size"], spec["size"])
	quad.material = _sprite_material(Color(1, 1, 1, 1))
	p.mesh = quad
	p.emitting = true
	return p


## A short trail of embers/snow/sparks left behind the bolt, in world space.
func _trail(parent: Node3D, color: Color, rise: float, size: float) -> void:
	var p := CPUParticles3D.new()
	p.amount = 22
	p.lifetime = 0.42
	p.local_coords = false
	p.direction = Vector3(0, 1, 0)
	p.spread = 55.0
	p.initial_velocity_min = 0.02
	p.initial_velocity_max = 0.12
	p.gravity = Vector3(0, rise, 0)
	p.scale_amount_min = 0.45
	p.scale_amount_max = 1.05
	p.color = Color(color, 0.55)
	var quad := QuadMesh.new()
	quad.size = Vector2(size, size)
	quad.material = _sprite_material(Color(1, 1, 1, 1))
	p.mesh = quad
	parent.add_child(p)
	p.emitting = true


func _light(spec: Dictionary) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.light_color = spec["core"]
	l.light_energy = float(spec["light"])
	l.omni_range = float(spec["reach"])
	l.shadow_enabled = false
	return l


## Venom sheds: drops from the game's own fluid sheet fall out of the bolt as it flies.
func _drips() -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.amount = 16
	p.lifetime = 0.55
	p.local_coords = true
	p.direction = Vector3.DOWN
	p.spread = 25.0
	p.initial_velocity_min = 0.02
	p.initial_velocity_max = 0.16
	p.gravity = Vector3(0, -1.9, 0)
	p.scale_amount_min = 0.5
	p.scale_amount_max = 1.1
	var ramp := Gradient.new()
	ramp.set_color(0, Color(0.60, 0.94, 0.34, 0.95))
	ramp.set_color(1, Color(0.24, 0.50, 0.12, 0.0))
	p.color_ramp = ramp
	var quad := QuadMesh.new()
	quad.size = Vector2(0.06, 0.06)
	var mat := _fx_material("drops", Color(0.62, 0.96, 0.38, 0.95))
	_sheet(mat, 2, 2, 0)
	quad.material = mat
	p.mesh = quad
	return p


## What each school leaves where it lands.
func _school_hit(kind: String, at: Vector3, spark: Color) -> void:
	if kind == "fire":
		_fire_burst(at)
		_flash(at + Vector3(0, 0.12, 0), Color(1.0, 0.82, 0.55))
	elif kind == "shock":
		_shock_burst(at)
	elif kind == "frost":
		_ice_burst(at)
		_flash(at + Vector3(0, 0.12, 0), Color(0.78, 0.92, 1.0), 0.32)
	elif kind == "poison":
		_venom(at, spark)
		_flash(at + Vector3(0, 0.12, 0), Color(0.62, 1.0, 0.42), 0.26)
		_pool(at, Color(0.42, 0.82, 0.24))


## A quick ball of light at the point of impact, from the game's flash texture.
func _flash(at: Vector3, tint: Color, size := 0.36) -> void:
	var mi := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * size
	mi.mesh = quad
	var mat := _fx_material("flash", Color(tint, 0.95))
	mi.material_override = mat
	mi.position = at
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	var tw := create_tween()
	tw.set_parallel(true)
	tw.tween_property(mi, "scale", Vector3.ONE * 1.8, 0.20).set_ease(Tween.EASE_OUT)
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.24)
	tw.chain().tween_callback(mi.queue_free)


## Fire lands as three overlapping flame sheets blooming and fading out.
func _fire_burst(at: Vector3) -> void:
	for i in 3:
		var mi := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2(0.18, 0.20)
		mi.mesh = quad
		var mat := _fx_material("fire_wave", Color(1.0, 0.60, 0.24, 0.85))
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.position = at + Vector3(randf_range(-0.06, 0.06), randf_range(0.02, 0.16),
			randf_range(-0.06, 0.06))
		add_child(mi)
		var life := randf_range(0.34, 0.52)
		var tw := create_tween()
		tw.set_parallel(true)
		tw.tween_property(mi, "scale", Vector3.ONE * randf_range(2.0, 2.8), life) \
			.set_ease(Tween.EASE_OUT)
		tw.tween_property(mat, "albedo_color:a", 0.0, life)
		tw.tween_property(mat, "uv1_offset", Vector3(0.0, -1.1, 0.0), life)
		tw.chain().tween_callback(mi.queue_free)


## Shock lands as a white flash ringed by short vertical strikes.
func _shock_burst(at: Vector3) -> void:
	_flash(at + Vector3(0, 0.10, 0), Color(0.86, 0.84, 1.0), 0.4)
	for i in 5:
		var mi := MeshInstance3D.new()
		var strip := QuadMesh.new()
		strip.size = Vector2(0.055, 0.26)
		mi.mesh = strip
		var mat := _fx_material("shock_bolt", Color(0.76, 0.72, 1.0, 0.85), false)
		mi.material_override = mat
		var yaw := randf() * TAU
		mi.position = at + Vector3(cos(yaw) * 0.07, 0.02, sin(yaw) * 0.07)
		mi.rotation = Vector3(0, -yaw, 0)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		var life := randf_range(0.20, 0.34)
		var tw := create_tween()
		tw.set_parallel(true)
		tw.tween_property(mi, "scale", Vector3(1.0, 1.35, 1.0), life).set_ease(Tween.EASE_OUT)
		tw.tween_property(mat, "albedo_color:a", 0.0, life)
		tw.tween_property(mat, "uv1_offset", Vector3(0.0, 1.6, 0.0), life)
		tw.chain().tween_callback(mi.queue_free)


## Frost lands as a handful of shards thrown out and dropping to the floor.
func _ice_burst(at: Vector3) -> void:
	for i in 7:
		var mi := MeshInstance3D.new()
		var quad := QuadMesh.new()
		var s := randf_range(0.05, 0.09)
		quad.size = Vector2(s, s * 1.7)
		mi.mesh = quad
		var mat := _fx_material("ice_shards", Color(0.82, 0.94, 1.0, 0.95))
		_sheet(mat, 4, 4, (i * 3) % 16)
		mi.material_override = mat
		mi.position = at + Vector3(0, 0.10, 0)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		var out := Vector3(randf_range(-0.26, 0.26), randf_range(0.10, 0.28),
			randf_range(-0.26, 0.26))
		var life := randf_range(0.42, 0.62)
		var tw := create_tween()
		tw.set_parallel(true)
		tw.tween_property(mi, "position", mi.position + out, life) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw.tween_property(mi, "scale", Vector3.ONE * 0.6, life)
		tw.tween_property(mat, "albedo_color:a", 0.0, life)
		tw.chain().tween_callback(mi.queue_free)


## Venom striking: green mist climbs off the victim while droplets arc away.
func _venom(at: Vector3, color: Color) -> void:
	for i in 7:
		var mi := MeshInstance3D.new()
		var quad := QuadMesh.new()
		var s := randf_range(0.16, 0.26)
		quad.size = Vector2(s, s)
		mi.mesh = quad
		var mat := _fx_material("wisps", Color(0.50, 0.94, 0.32, randf_range(0.35, 0.55)))
		_sheet(mat, 2, 2, i % 4)
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.position = at + Vector3(randf_range(-0.10, 0.10), randf_range(0.05, 0.20),
			randf_range(-0.10, 0.10))
		add_child(mi)
		var life := randf_range(0.55, 0.95)
		var tw := create_tween()
		tw.set_parallel(true)
		tw.tween_property(mi, "position", mi.position + Vector3(
			randf_range(-0.10, 0.10), randf_range(0.20, 0.38), randf_range(-0.10, 0.10)),
			life).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		tw.tween_property(mi, "scale", Vector3.ONE * randf_range(1.4, 1.9), life)
		tw.tween_property(mat, "albedo_color:a", 0.0, life)
		tw.chain().tween_callback(mi.queue_free)
	for i in 8:
		var drop := MeshInstance3D.new()
		var quad := QuadMesh.new()
		var s := randf_range(0.035, 0.055)
		quad.size = Vector2(s, s)
		drop.mesh = quad
		var mat := _fx_material("drops", Color(0.56, 0.92, 0.34, 0.9))
		_sheet(mat, 2, 2, i % 4)
		drop.material_override = mat
		drop.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		drop.position = at + Vector3(0, 0.10, 0)
		add_child(drop)
		var out := Vector3(randf_range(-0.22, 0.22), randf_range(0.16, 0.32),
			randf_range(-0.22, 0.22))
		var tw := create_tween()
		tw.set_parallel(true)
		tw.tween_property(drop, "position", drop.position + out, 0.30) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw.tween_property(mat, "albedo_color:a", 0.0, 0.42)
		tw.chain().tween_callback(drop.queue_free)


## A pool of venom spreading under the victim, fading into the floor.
func _pool(at: Vector3, color: Color) -> void:
	var mi := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(0.44, 0.44)
	mi.mesh = quad
	var mat := _fx_material("glow_spot", Color(color, 0.30), false)
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.rotation.x = -PI * 0.5
	mi.position = at + Vector3(0, 0.006, 0)
	mi.scale = Vector3.ONE * 0.55
	add_child(mi)
	var tw := create_tween()
	tw.set_parallel(true)
	tw.tween_property(mi, "scale", Vector3.ONE, 0.45).set_trans(Tween.TRANS_SINE) \
		.set_ease(Tween.EASE_OUT)
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.85).set_delay(0.20)
	tw.chain().tween_callback(mi.queue_free)


## Lift the steel of the arrow a touch so it still reads against the dark court.
func _glint(node: Node, tint: Color) -> void:
	for child in node.find_children("*", "MeshInstance3D", true, false):
		var mi := child as MeshInstance3D
		if mi.mesh == null:
			continue
		for i in mi.mesh.get_surface_count():
			var mat := mi.get_active_material(i)
			if mat is StandardMaterial3D:
				var m: StandardMaterial3D = (mat as StandardMaterial3D).duplicate()
				m.emission_enabled = true
				m.emission = tint
				m.emission_energy_multiplier = 0.25
				mi.set_surface_override_material(i, m)


func goal(at: Vector3, color: Color) -> void:
	_burst(at + Vector3(0, 0.18, 0), Color("#ffe6a6"), 30, 2.2, 0.04, 1.4, 1.4)
	sparkle(at, color, 18)
	ring(at + Vector3(0, 0.04, 0), Color("#ffe9b8"), 0.4, 0.8)


func sparkle(at: Vector3, color: Color, count := 12) -> void:
	var p := CPUParticles3D.new()
	p.amount = count
	p.lifetime = 1.3
	p.one_shot = true
	p.explosiveness = 0.9
	p.direction = Vector3(0, 1, 0)
	p.spread = 55.0
	p.initial_velocity_min = 0.4
	p.initial_velocity_max = 1.3
	p.gravity = Vector3(0, 0.9, 0)
	p.scale_amount_min = 0.012
	p.scale_amount_max = 0.028
	p.color = color
	var mesh := QuadMesh.new()
	mesh.size = Vector2(1.0, 1.0)
	mesh.material = _sprite_material(Color(1, 1, 1, 1))
	p.mesh = mesh
	p.position = at
	add_child(p)
	p.emitting = true
	get_tree().create_timer(2.4).timeout.connect(p.queue_free)


func ring(at: Vector3, color: Color, start_scale: float, duration: float) -> void:
	var mi := MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = 0.30
	torus.outer_radius = 0.36
	torus.rings = 40
	torus.ring_segments = 8
	mi.mesh = torus
	var mat := _glow_material(color, true)
	mat.albedo_color = Color(color, 0.85)
	mi.material_override = mat
	mi.position = at
	mi.scale = Vector3.ONE * start_scale
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	var tw := create_tween()
	tw.set_parallel(true)
	tw.tween_property(mi, "scale", Vector3.ONE * (start_scale + 2.2), duration).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.tween_property(mat, "albedo_color:a", 0.0, duration)
	await tw.finished
	mi.queue_free()


func dust_puff(at: Vector3, strength: float) -> void:
	var p := CPUParticles3D.new()
	p.amount = 9
	p.lifetime = 0.55
	p.one_shot = true
	p.explosiveness = 0.9
	p.direction = Vector3(0, 0.25, 0)
	p.spread = 80.0
	p.initial_velocity_min = 0.3 * strength
	p.initial_velocity_max = 1.1 * strength
	p.gravity = Vector3(0, -0.6, 0)
	p.scale_amount_min = 0.02
	p.scale_amount_max = 0.05
	p.color = Color(0.75, 0.68, 0.55, 0.30)
	var mesh := SphereMesh.new()
	mesh.radius = 0.5
	mesh.height = 1.0
	mesh.radial_segments = 6
	mesh.rings = 3
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(0.8, 0.74, 0.62, 0.26)
	mesh.material = mat
	p.mesh = mesh
	p.position = at
	add_child(p)
	p.emitting = true
	get_tree().create_timer(1.2).timeout.connect(p.queue_free)


func confetti(center: Vector3) -> void:
	var colors := [
		LudoLayout.HOUSES[0]["color"], LudoLayout.HOUSES[1]["color"],
		LudoLayout.HOUSES[2]["color"], LudoLayout.HOUSES[3]["color"], Color("#ffe6a8"),
	]
	for i in colors.size():
		var p := CPUParticles3D.new()
		p.amount = 34
		p.lifetime = 4.2
		p.one_shot = true
		p.explosiveness = 0.75
		p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
		p.emission_sphere_radius = 1.1
		p.direction = Vector3(0, 1, 0)
		p.spread = 70.0
		p.initial_velocity_min = 3.0
		p.initial_velocity_max = 6.0
		p.gravity = Vector3(0, -1.4, 0)
		p.scale_amount_min = 0.03
		p.scale_amount_max = 0.06
		p.angular_velocity_min = -220
		p.angular_velocity_max = 220
		p.damping_min = 0.4
		p.damping_max = 0.9
		p.color = colors[i]
		var mesh := BoxMesh.new()
		mesh.size = Vector3(0.5, 0.08, 0.28)
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color = Color(1, 1, 1, 1)
		mat.emission_enabled = true
		mat.emission = Color(1, 1, 1)
		mat.emission_energy_multiplier = 0.6
		mat.vertex_color_use_as_albedo = true
		mesh.material = mat
		p.mesh = mesh
		p.position = center + Vector3(0, 4.4, 0)
		add_child(p)
		p.emitting = true
		get_tree().create_timer(6.0).timeout.connect(p.queue_free)
