class_name CameraRig
extends Node3D

var yaw_node: Node3D
var pitch_node: Node3D
var cam: Camera3D

var pivot := Vector3(0, 0, 0)
var target_pivot := Vector3(0, 0, 0)
var yaw := deg_to_rad(26.0)
var target_yaw := deg_to_rad(26.0)
var pitch := deg_to_rad(-54.0)
var target_pitch := deg_to_rad(-54.0)
var dist := 15.5
var target_dist := 15.5
var fov := 38.0

var user_yaw := 0.0
var user_pitch := 0.0
var _time := 0.0
var _shake := 0.0
var _drift := true
var _speed := 4.5
var follow_target: Node3D
var _duel_time := 0.0
var cinematic := false


func _ready() -> void:
	yaw_node = Node3D.new()
	add_child(yaw_node)
	pitch_node = Node3D.new()
	yaw_node.add_child(pitch_node)
	cam = Camera3D.new()
	cam.fov = fov
	cam.near = 0.05
	cam.far = 120.0
	cam.position.z = dist
	pitch_node.add_child(cam)
	# a soft key that rides the camera and lights only the characters (layer 2), so the
	# court keeps its mood while the miniatures stay readable from any angle
	var fill := DirectionalLight3D.new()
	fill.light_energy = 1.0
	fill.light_color = Color(1.0, 0.95, 0.88)
	fill.light_cull_mask = 2
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-22.0, 0.0, 0.0)
	yaw_node.add_child(fill)


func frame_menu() -> void:
	follow_target = null
	target_pivot = Vector3(0.0, 0.30, 0.10)
	target_yaw = deg_to_rad(-31.0)
	target_pitch = deg_to_rad(-31.0)
	target_dist = 22.5
	_drift = true
	_speed = 2.2


func frame_game() -> void:
	follow_target = null
	_duel_time = 0.0
	target_pivot = Vector3(0.30, 0.12, 0.25)
	target_yaw = deg_to_rad(24.0)
	target_pitch = deg_to_rad(-50.5)
	target_dist = 14.6 if cinematic else 18.6
	_drift = true
	_speed = 3.6


## Track a moving piece closely: the cinematic camera mode.
func follow(node: Node3D) -> void:
	follow_target = node
	target_pitch = deg_to_rad(-34.0)
	target_dist = 4.6
	_drift = false
	_speed = 5.0


func stop_follow() -> void:
	if follow_target == null:
		return
	follow_target = null
	if _duel_time <= 0.0:
		frame_game()


## Push in on a capture: the attacker's strike and the fall happen in this shot.
func duel(at: Vector3) -> void:
	follow_target = null
	_drift = false
	target_pivot = at + Vector3(0, 0.45, 0)
	target_pitch = deg_to_rad(-24.0)
	target_dist = 3.3
	_speed = 7.5
	_duel_time = 2.4


func focus_tray(tray: Vector3) -> void:
	target_pivot = Vector3(tray.x + 0.15, tray.y + 0.18, tray.z)
	target_yaw = deg_to_rad(12.0)
	target_pitch = deg_to_rad(-47.0)
	target_dist = 7.4
	_drift = false


func celebrate() -> void:
	target_pivot = Vector3(0, 0.35, 0)
	target_pitch = deg_to_rad(-33.0)
	target_dist = 12.0
	_drift = true
	_speed = 10.0


func shake(amount: float) -> void:
	_shake = minf(_shake + amount, 1.0)


func orbit(dx: float, dy: float) -> void:
	user_yaw = clampf(user_yaw - dx * 0.006, -1.1, 1.1)
	user_pitch = clampf(user_pitch - dy * 0.004, -0.34, 0.3)


func zoom(step: float) -> void:
	target_dist = clampf(target_dist + step, 8.5, 24.0)


func _process(delta: float) -> void:
	_time += delta
	if follow_target:
		target_pivot = follow_target.position + Vector3(0, 0.22, 0)
	if _duel_time > 0.0:
		_duel_time -= delta
		if _duel_time <= 0.0:
			frame_game()
	var k := 1.0 - exp(-delta * _speed)
	pivot = pivot.lerp(target_pivot, k)
	yaw = lerp_angle(yaw, target_yaw, k)
	pitch = lerpf(pitch, target_pitch, k)
	dist = lerpf(dist, target_dist, k)
	var drift_yaw := sin(_time * 0.23) * 0.012 if _drift else 0.0
	var drift_pitch := sin(_time * 0.31 + 1.3) * 0.008 if _drift else 0.0
	yaw_node.position = pivot
	yaw_node.rotation.y = yaw + drift_yaw + user_yaw
	pitch_node.rotation.x = pitch + drift_pitch + user_pitch
	cam.position.z = dist
	cam.fov = fov
	cam.h_offset = sin(_time * 0.17) * 0.02 if _drift else 0.0
	_shake = maxf(0.0, _shake - delta * 2.6)
	if _shake > 0.001:
		var s := _shake * _shake * 0.22
		cam.h_offset += randf_range(-s, s)
		pitch_node.position.y = randf_range(-s, s) * 0.5
	else:
		pitch_node.position.y = 0.0
