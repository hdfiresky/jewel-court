class_name DiceView
extends Node3D

signal settled(result: int)
signal impact(at: Vector3, strength: float)

const NORMALS := {
	1: Vector3.UP, 6: Vector3.DOWN, 2: Vector3.RIGHT,
	5: Vector3.LEFT, 4: Vector3.BACK, 3: Vector3.FORWARD,
}

var busy := false
var resting := Vector3.ZERO
var _mesh: MeshInstance3D
var _light: OmniLight3D
var _rng := RandomNumberGenerator.new()
var _bounces := 0


func setup(scene: PackedScene, rest_point: Vector3) -> void:
	resting = rest_point
	_rng.randomize()
	var root := scene.instantiate()
	add_child(root)
	for child in root.get_children():
		if child is MeshInstance3D:
			_mesh = child
	_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	_mesh.position = Vector3.ZERO
	position = resting
	_light = OmniLight3D.new()
	_light.light_color = Color("#ffd394")
	_light.omni_range = 1.1
	_light.light_energy = 0.0
	_light.position = Vector3(0, 0.24, 0)
	add_child(_light)


func face_quaternion(value: int) -> Quaternion:
	var n: Vector3 = NORMALS[value]
	var yaw := Quaternion(Vector3.UP, _rng.randf_range(0.0, TAU))
	if n == Vector3.DOWN:
		return yaw * Quaternion(Vector3.RIGHT, PI)
	return yaw * Quaternion(n, Vector3.UP)


func reset() -> void:
	busy = false
	scale = Vector3.ONE
	position = resting
	rotation = face_quaternion(1).get_euler()
	_light.light_energy = 0.0


func roll(result: int, duration := 1.15) -> void:
	if busy:
		return
	busy = true
	_bounces = 0
	_light.light_energy = 0.0
	var target_pos := resting + Vector3(_rng.randf_range(-0.07, 0.07), 0, _rng.randf_range(-0.07, 0.07))
	var start_pos := target_pos + Vector3(_rng.randf_range(-0.5, 0.5), 1.05, _rng.randf_range(-0.5, 0.5))
	position = start_pos
	rotation = Vector3(_rng.randf_range(0, TAU), _rng.randf_range(0, TAU), _rng.randf_range(0, TAU))
	var start_q := Quaternion.from_euler(rotation)
	var target_q := face_quaternion(result)
	Sound.play("roll")
	var tween := create_tween()
	tween.tween_method(_roll_at.bind(start_pos, target_pos, start_q, target_q), 0.0, 1.0, duration)
	await tween.finished
	position = target_pos
	rotation = target_q.get_euler()
	# settle wobble
	var settle := create_tween()
	settle.tween_property(self, "scale", Vector3(1.04, 0.935, 1.04), 0.07)
	settle.tween_property(self, "scale", Vector3(0.985, 1.02, 0.985), 0.10)
	settle.tween_property(self, "scale", Vector3.ONE, 0.16)
	await settle.finished
	if result == 6:
		var glow := create_tween()
		glow.tween_property(_light, "light_energy", 2.4, 0.2)
		glow.tween_property(_light, "light_energy", 0.35, 0.9)
	Sound.play("land")
	busy = false
	settled.emit(result)


func _roll_at(t: float, start: Vector3, finish: Vector3, q0: Quaternion, q1: Quaternion) -> void:
	var ease := 1.0 - pow(1.0 - t, 2.6)
	var bounce := absf(sin(t * PI * 3.0)) * pow(1.0 - t, 1.5) * 0.42
	var y := lerpf(start.y, finish.y, pow(t, 1.35)) + bounce
	position = Vector3(lerpf(start.x, finish.x, ease), y, lerpf(start.z, finish.z, ease))
	var q := q0.slerp(q1, ease)
	rotation = q.get_euler()
	if _bounces == 0 and t > 0.66:
		_bounces = 1
		impact.emit(Vector3(position.x, finish.y - 0.23, position.z), 0.7)
	elif _bounces == 1 and t > 0.90:
		_bounces = 2
		impact.emit(Vector3(position.x, finish.y - 0.23, position.z), 0.35)
