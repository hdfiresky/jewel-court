class_name DiceView
extends Node3D

signal settled(result: int)
signal impact(at: Vector3, strength: float)

const NORMALS := {
	1: Vector3.UP, 6: Vector3.DOWN, 2: Vector3.RIGHT,
	5: Vector3.LEFT, 4: Vector3.BACK, 3: Vector3.FORWARD,
}
const DIE_EDGE := 0.524
const TURN_TIME := 0.18
const ROLL_TIME := 0.55

var busy := false
var resting := Vector3.ZERO
var last_turns := 0
var last_air := 0.0
var last_duration := 0.0
var _mesh: MeshInstance3D
var _light: OmniLight3D
var _rng := RandomNumberGenerator.new()
var _bounces := 0
var _edge_hits := 0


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


func roll(result: int) -> void:
	if busy:
		return
	busy = true
	_bounces = 0
	_edge_hits = 0
	_light.light_energy = 0.0

	# The die lands on the felt and then rolls over one or two edges across the
	# tray. Each edge is a quarter turn, so the roll ends flat on a face; the
	# landing orientation is picked backwards from the result.
	var dir := Vector3(_rng.randf_range(-1.0, 1.0), 0.0, _rng.randf_range(-1.0, 1.0))
	if dir.length_squared() < 0.01:
		dir = Vector3.RIGHT
	dir = dir.normalized()
	var edges := _rng.randi_range(1, 2)
	var travel := DIE_EDGE * float(edges)
	var finish := resting + dir * (travel * 0.5)
	finish.x += _rng.randf_range(-0.02, 0.02)
	finish.z += _rng.randf_range(-0.02, 0.02)
	var land := finish - dir * travel
	var roll_axis := Vector3.UP.cross(dir)
	var roll_angle := float(edges) * PI * 0.5
	var target_q := face_quaternion(result)
	var land_q := Quaternion(roll_axis, -roll_angle) * target_q

	var axis_a := _random_axis()
	var axis_b := _random_axis()
	var turns_a := _rng.randi_range(3, 5)
	var turns_b := _rng.randi_range(1, 3)
	# A fixed time per whole turn keeps the tumble at the same angular speed
	# whatever the dice gods roll: 4 turns is a short throw, 8 a longer one.
	var air := float(turns_a + turns_b) * TURN_TIME
	var total := air + ROLL_TIME
	var air_share := air / total
	last_turns = turns_a + turns_b
	last_air = air
	last_duration = total

	var height := 0.95 + air * 0.38
	var start := land + Vector3(
		_rng.randf_range(-0.38, 0.38), height * _rng.randf_range(0.92, 1.05),
		_rng.randf_range(-0.38, 0.38))
	position = start
	rotation = Vector3(_rng.randf_range(0, TAU), _rng.randf_range(0, TAU), _rng.randf_range(0, TAU))
	var start_q := Quaternion.from_euler(rotation)
	Sound.play("roll")
	var tween := create_tween()
	tween.tween_method(
		_roll_at.bind(start, land, finish, start_q, land_q, roll_axis, roll_angle,
			axis_a, axis_b, turns_a, turns_b, air_share),
		0.0, 1.0, total)
	await tween.finished
	position = finish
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


func _random_axis() -> Vector3:
	var a := Vector3(_rng.randf_range(-1.0, 1.0), _rng.randf_range(-1.0, 1.0), _rng.randf_range(-1.0, 1.0))
	if a.length_squared() < 0.02:
		a = Vector3.UP
	return a.normalized()


func _roll_at(t: float, start: Vector3, land: Vector3, finish: Vector3, q0: Quaternion,
		q_land: Quaternion, roll_axis: Vector3, roll_angle: float,
		axis_a: Vector3, axis_b: Vector3, turns_a: int, turns_b: int, air_share: float) -> void:
	if t < air_share:
		var u := t / air_share
		var ease := 1.0 - pow(1.0 - u, 2.2)
		position = start.lerp(land, ease)
		position.y = lerpf(start.y, land.y, pow(u, 1.45))
		var spin_b := 1.0 - pow(1.0 - u, 2.1)
		var spin := Quaternion(axis_a, TAU * turns_a * ease) * Quaternion(axis_b, TAU * turns_b * spin_b)
		rotation = (spin * q0.slerp(q_land, ease)).get_euler()
	else:
		# contact: a quarter turn per edge, advancing one edge length each, with
		# the centre rising over the pivot edge and dropping flat again
		var u := (t - air_share) / (1.0 - air_share)
		var g := 1.0 - pow(1.0 - u, 2.0)
		var phi := roll_angle * g
		position = land.lerp(finish, g)
		position.y = finish.y + _roll_bob(phi)
		rotation = (Quaternion(roll_axis, phi) * q_land).get_euler()
		if _bounces == 0:
			_bounces = 1
			impact.emit(Vector3(position.x, finish.y - 0.23, position.z), 0.8)
		var hits := int(phi / (PI * 0.5))
		if hits > _edge_hits:
			_edge_hits = hits
			impact.emit(Vector3(position.x, finish.y - 0.23, position.z), 0.3)


func _roll_bob(phi: float) -> float:
	var rem := fposmod(phi, PI * 0.5)
	return (DIE_EDGE / sqrt(2.0)) * sin(PI * 0.25 + rem) - DIE_EDGE * 0.5
