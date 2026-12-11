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

## What the resting camera frames, set by the board once it is built.
var content := AABB(Vector3(-4.2, -0.6, -4.2), Vector3(8.4, 1.2, 8.4))
var _wide := AABB(Vector3(-4.2, -0.6, -4.2), Vector3(8.4, 1.2, 8.4))
## How much of the viewport the court fills when resting, and on the title screen.
const FRAME_FILL := 0.83
const MENU_FILL := 0.78
## The title panel owns the left of the screen; the court sits this far right of centre.
const MENU_SHIFT := 0.1
## Pinch / wheel zoom, kept between turns and applied on top of the fitted distance.
var user_zoom := 1.0
const ZOOM_MIN := 0.12
const ZOOM_MAX := 2.2
## Closer than this, a drag explores the court instead of orbiting it.
const PAN_ZOOM := 0.7
## Where the player has dragged the court to, on top of the framed centre.
var user_pan := Vector3.ZERO
var _frame_dist := 18.6
## A single fighter brought up for a close look: tap it to inspect, tap away to leave.
var inspect_target: Node3D
const INSPECT_DIST := 2.1
const INSPECT_PITCH := -14.0
## The fighter sits this fraction of the screen left of centre, clear of the HUD.
const INSPECT_SHIFT := 0.12
var _inspect_zoom := 1.0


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
	inspect_target = null
	target_yaw = deg_to_rad(-31.0)
	target_pitch = deg_to_rad(-31.0)
	var centre := content.get_center() + Vector3(0, 0.24, 0)
	var right := Vector3(cos(target_yaw), 0.0, -sin(target_yaw))
	var pivot := centre
	var dist := _fit_distance(target_yaw, target_pitch, MENU_FILL, pivot)
	for i in 2:
		# leave the left third of the screen to the title panel
		var width := 2.0 * dist * tan(deg_to_rad(fov) * 0.5) * _aspect()
		pivot = centre - right * width * MENU_SHIFT
		dist = _fit_distance(target_yaw, target_pitch, MENU_FILL, pivot)
	target_pivot = pivot
	target_dist = dist
	_drift = true
	_speed = 2.2


## The court the camera should frame. `box` sets the height the resting shot needs;
## `wide` (the tray) only has to stay inside the frame sideways.
func set_content(box: AABB, wide := AABB()) -> void:
	if box.size.x > 0.1 and box.size.z > 0.1:
		content = box
		_wide = wide if wide.size.x > 0.1 else box


## Distance at which the court fills `fill` of the viewport at these angles. Aspect
## matters: a wide phone can come closer before the court touches the edges.
func _fit_distance(yaw_angle: float, pitch_angle: float, fill := FRAME_FILL,
		pivot := Vector3.INF) -> float:
	var view := get_viewport().get_visible_rect().size
	var aspect := view.x / maxf(view.y, 1.0)
	var half_v := tan(deg_to_rad(fov) * 0.5) * fill
	var half_h := half_v * aspect
	var basis := Basis.from_euler(Vector3(pitch_angle, yaw_angle, 0.0))
	var centre := pivot if pivot != Vector3.INF else content.get_center()
	var need := 0.0
	for i in 8:
		# camera space: the rig sits `d` along +Z and looks at the centre, so a corner
		# is at depth (d - v.z); it fits once its offsets are inside the reduced frustum
		var v: Vector3 = basis.inverse() * (content.get_endpoint(i) - centre)
		need = maxf(need, absf(v.y) / half_v + v.z)
		need = maxf(need, absf(v.x) / half_h + v.z)
		var w: Vector3 = basis.inverse() * (_wide.get_endpoint(i) - centre)
		need = maxf(need, absf(w.x) / half_h + w.z)
	# the tray's rim may bleed off the bottom; its middle should stay in shot
	var tray: Vector3 = basis.inverse() * (_wide.get_center() - centre)
	need = maxf(need, absf(tray.y) / half_v + tray.z)
	return maxf(need, 3.0)


func frame_game() -> void:
	follow_target = null
	inspect_target = null
	_duel_time = 0.0
	target_yaw = deg_to_rad(24.0)
	target_pitch = deg_to_rad(-50.5)
	_frame_dist = _fit_distance(target_yaw, target_pitch)
	target_pivot = content.get_center() + Vector3(0, 0.05, 0) + user_pan
	target_dist = _frame_dist * (0.88 if cinematic else 1.0) * user_zoom
	_drift = true
	_speed = 3.6


## Point the camera at one fighter, head to toe, from the front. `facing` is the
## model's heading in radians; the camera sits in front of it and looks back.
func inspect(node: Node3D, facing: float) -> void:
	follow_target = null
	inspect_target = node
	_duel_time = 0.0
	_inspect_zoom = 1.0
	target_pitch = deg_to_rad(INSPECT_PITCH)
	target_yaw = facing + PI
	target_dist = INSPECT_DIST
	target_pivot = _inspect_pivot(node.position)
	_drift = false
	_speed = 6.5


## Where the camera must look so a fighter stands off-centre, whole and clear of the
## panels: the pivot sits to the right of the fighter by a fraction of the frame.
func _inspect_pivot(at: Vector3) -> Vector3:
	var span := 2.0 * target_dist * tan(deg_to_rad(fov) * 0.5) * _aspect()
	var right := Vector3(cos(target_yaw), 0.0, -sin(target_yaw))
	return at + Vector3(0, 0.42, 0) + right * span * INSPECT_SHIFT


func is_inspecting() -> bool:
	return inspect_target != null


## Track a moving piece closely: the cinematic camera mode.
func follow(node: Node3D) -> void:
	follow_target = node
	inspect_target = null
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


## Push in on a capture: the attacker's strike and the fall happen in this shot. `span`
## is how far apart shooter and victim stand, so a bowshot frames both ends of the shot.
func duel(at: Vector3, span := 0.0) -> void:
	follow_target = null
	inspect_target = null
	_drift = false
	target_pivot = at + Vector3(0, 0.45, 0)
	target_pitch = deg_to_rad(-24.0)
	target_dist = clampf(3.3 + span * 0.55, 3.3, 7.4)
	_speed = 7.5
	_duel_time = 2.4 + span * 0.35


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
	# close to the board a drag should walk the court, not swing around it; a fighter
	# under inspection is worth circling, though
	if user_zoom < PAN_ZOOM and not is_inspecting():
		pan_screen(Vector2(dx, dy))
		return
	user_yaw = clampf(user_yaw - dx * 0.006, -1.1, 1.1)
	user_pitch = clampf(user_pitch - dy * 0.004, -0.34, 0.3)


## Slide the court under the finger, in screen pixels. Used by a drag when zoomed in
## and by the middle of a two-finger gesture.
func pan_screen(delta: Vector2) -> void:
	var view := get_viewport().get_visible_rect().size
	var per_pixel := 2.0 * dist * tan(deg_to_rad(fov) * 0.5) / maxf(view.y, 1.0)
	# seen at a shallow angle the floor slides further than the pixels suggest
	per_pixel /= clampf(sin(-pitch), 0.25, 1.0)
	var right := Vector3(cos(yaw), 0.0, -sin(yaw))
	var forward := Vector3(-sin(yaw), 0.0, -cos(yaw))
	user_pan += (-right * delta.x + forward * delta.y) * per_pixel
	_clamp_pan()
	if follow_target == null and _duel_time <= 0.0:
		target_pivot = content.get_center() + Vector3(0, 0.05, 0) + user_pan


## Back to the framed court, at the default distance and heading.
func reset_view() -> void:
	inspect_target = null
	user_zoom = 1.0
	user_pan = Vector3.ZERO
	user_yaw = 0.0
	user_pitch = 0.0


func _aspect() -> float:
	var view := get_viewport().get_visible_rect().size
	return view.x / maxf(view.y, 1.0)


func _clamp_pan() -> void:
	var half := content.size * 0.5
	user_pan.x = clampf(user_pan.x, -half.x, half.x)
	user_pan.z = clampf(user_pan.z, -half.z, half.z)
	user_pan.y = 0.0


## `factor` under 1 moves the camera closer, over 1 pulls it back. Kept between turns.
func zoom(factor: float) -> void:
	if is_inspecting():
		# up close the zoom belongs to the fighter, not to the whole court
		_inspect_zoom = clampf(_inspect_zoom * factor, 0.55, 3.2)
		target_dist = INSPECT_DIST * _inspect_zoom
		target_pivot = _inspect_pivot(inspect_target.position)
		return
	user_zoom = clampf(user_zoom * factor, ZOOM_MIN, ZOOM_MAX)
	if user_zoom >= 1.0:
		# back to the whole court: let it sit centred again
		user_pan = Vector3.ZERO
	if follow_target == null and _duel_time <= 0.0:
		target_pivot = content.get_center() + Vector3(0, 0.05, 0) + user_pan
		target_dist = clampf(_frame_dist * user_zoom * (0.88 if cinematic else 1.0),
			0.9, 40.0)


func _process(delta: float) -> void:
	_time += delta
	if follow_target:
		target_pivot = follow_target.position + Vector3(0, 0.22, 0)
	if inspect_target:
		target_pivot = _inspect_pivot(inspect_target.position)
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
