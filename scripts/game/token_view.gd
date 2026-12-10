class_name TokenView
extends Node3D

const BASE_COLOR_META := "token_owner"

var player := 0
var token := 0
var house: Dictionary
var selectable := false:
	set(v):
		selectable = v
		_refresh_ring()
var hovered := false:
	set(v):
		hovered = v
		_refresh_ring()
var _pivot: Node3D
var _ring: MeshInstance3D
var _ring_mat: StandardMaterial3D
var _body: Node3D
var _time := 0.0
var _phase := 0.0
var _scale_target := 1.0
var _scale_current := 1.0
var _lift := 0.0
var _body_mat: StandardMaterial3D
var _glow := 0.0
var _glow_target := 0.0


func setup(p: int, t: int, info: Dictionary, scene: PackedScene) -> void:
	player = p
	token = t
	house = info
	_phase = float(p * 4 + t) * 0.7
	_body = scene.instantiate()
	add_child(_body)
	_pivot = Node3D.new()
	_pivot.name = "Pivot"
	for child in _body.get_children():
		if child is MeshInstance3D:
			child.reparent(_pivot, true)
	_body.queue_free()
	_body = _pivot
	add_child(_pivot)
	# every mesh on a pawn is either gem or gold; tint by node name
	_body_mat = _gem_material(p)
	for node in _body.get_children():
		if node is MeshInstance3D:
			var n := String(node.name).to_lower()
			if n.contains("body") or n.contains("head"):
				node.material_override = _body_mat
			else:
				node.material_override = _gold_material()
	_ring = MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = 0.225
	torus.outer_radius = 0.275
	torus.rings = 24
	torus.ring_segments = 8
	_ring.mesh = torus
	_ring_mat = StandardMaterial3D.new()
	_ring_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_ring_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_ring_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	_ring_mat.albedo_color = Color(house["color"], 0.0)
	_ring_mat.disable_receive_shadows = true
	_ring_mat.no_depth_test = false
	_ring.material_override = _ring_mat
	_ring.position.y = 0.012
	add_child(_ring)

	var body := StaticBody3D.new()
	body.collision_layer = 2
	body.collision_mask = 0
	body.set_meta("token_owner", self)
	var shape := CollisionShape3D.new()
	var cyl := CylinderShape3D.new()
	cyl.radius = 0.17
	cyl.height = 0.62
	shape.shape = cyl
	shape.position.y = 0.31
	body.add_child(shape)
	add_child(body)


static func _gem_material(p: int) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	var c: Color = LudoLayout.HOUSES[p]["color"].darkened(0.32)
	m.albedo_color = c
	m.metallic = 0.16
	m.roughness = 0.30
	m.rim_enabled = true
	m.rim = 0.08
	m.rim_tint = 0.2
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = 0.06
	m.metallic_specular = 0.55
	m.clearcoat_enabled = true
	m.clearcoat = 0.22
	m.clearcoat_roughness = 0.3
	return m


static func _gold_material() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color("#d7a95a")
	m.metallic = 1.0
	m.roughness = 0.27
	m.rim_enabled = true
	m.rim = 0.2
	m.rim_tint = 0.5
	return m


func set_body_glow(amount: float) -> void:
	_glow_target = amount


func place(world: Vector3, scale_value: float = 1.0, instant := true) -> void:
	if instant:
		position = world
		_scale_current = scale_value
		_scale_target = scale_value
		scale = Vector3.ONE * scale_value
	else:
		_scale_target = scale_value


func animate_hop(world: Vector3, duration: float, height := 0.16) -> void:
	var start := position
	var tween := create_tween()
	tween.tween_method(_hop_at.bind(start, world, height), 0.0, 1.0, duration)
	await tween.finished
	position = world
	_pivot.rotation.z = 0.0


func _hop_at(t: float, start: Vector3, world: Vector3, height: float) -> void:
	position = start.lerp(world, t) + Vector3(0, sin(t * PI) * height, 0)
	_pivot.rotation.z = sin(t * PI) * 0.12 * signf(world.x - start.x)


func animate_flight(world: Vector3, scale_value: float, duration: float, height := 0.9) -> void:
	var start := position
	_scale_target = scale_value
	var tween := create_tween()
	tween.tween_method(_fly_at.bind(start, world, height), 0.0, 1.0, duration)
	await tween.finished
	position = world
	_pivot.rotation.y = 0.0


func _fly_at(t: float, start: Vector3, world: Vector3, height: float) -> void:
	position = start.lerp(world, t) + Vector3(0, sin(t * PI) * height, 0)
	_pivot.rotation.y = t * TAU * 1.5


func set_scale_target(v: float) -> void:
	_scale_target = v


func celebrate() -> void:
	var tw := create_tween()
	tw.tween_property(_pivot, "position:y", 0.16, 0.24).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(_pivot, "position:y", 0.0, 0.30).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)


func _refresh_ring() -> void:
	if _ring_mat == null:
		return
	if selectable:
		_ring_mat.albedo_color = Color(1.0, 0.97, 0.86, 0.95)
	elif hovered:
		_ring_mat.albedo_color = Color(1, 0.95, 0.82, 0.85)
	else:
		_ring_mat.albedo_color = Color(house["color"], 0.0)
	_glow_target = 0.95 if selectable else 0.0


func _process(delta: float) -> void:
	_time += delta
	_scale_current = lerpf(_scale_current, _scale_target, minf(1.0, delta * 9.0))
	scale = Vector3.ONE * _scale_current
	_glow = lerpf(_glow, _glow_target, minf(1.0, delta * 6.0))
	if _body_mat:
		_body_mat.emission_energy_multiplier = 0.30 + _glow * 0.9
	if selectable:
		_pivot.position.y = 0.02 + sin(_time * 3.1 + _phase) * 0.018
		_ring.rotation.y += delta * 1.2
		_ring.scale = Vector3.ONE * (1.0 + sin(_time * 3.0 + _phase) * 0.06)
	elif hovered:
		_pivot.position.y = 0.012
		_ring.scale = Vector3.ONE * 1.04
	else:
		_pivot.position.y = lerpf(_pivot.position.y, 0.0, delta * 8.0)
