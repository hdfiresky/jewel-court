class_name Fx
extends Node3D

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
	var mesh := BoxMesh.new()
	mesh.size = Vector3.ONE * 0.6
	mesh.material = _glow_material(Color(1, 1, 1, 0.95), false)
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
	var mesh := SphereMesh.new()
	mesh.radius = 0.5
	mesh.height = 1.0
	mesh.radial_segments = 4
	mesh.rings = 2
	mesh.material = _glow_material(Color(1, 1, 1, 0.9))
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
