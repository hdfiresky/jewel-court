class_name TokenView
extends Node3D
## One Skyrim fighter on the board.
##
## The class decides which character model and which clip set is used; the house
## decides the faction. A token is a miniature of that fighter: idle in the yard,
## walks or runs between cells, strikes when it captures, falls when it is taken and
## salutes when its house wins.

const CAST := [
	["green_sword", "green_archer", "green_mage", "green_heavy"],
	["red_sword", "red_archer", "red_mage", "red_heavy"],
	["yellow_sword", "yellow_archer", "yellow_mage", "yellow_heavy"],
	["blue_sword", "blue_archer", "blue_mage", "blue_heavy"],
]
const HEIGHT := 0.80
const SOURCE_HEIGHT := 141.0
const CLIP := {
	"idle": "idle",
	"walk": "walk",
	"run": "run",
	"attack": "attack",
	"death": "death",
	"cheer": "cheer",
	"take": "take",
}
const SKIN_TERMS := ["hand", "head", "eye", "brow", "mouth", "hair",
	"femalebody", "malebody", "feet", "foot", "skin"]

static var _scene_cache := {}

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
var _anim: AnimationPlayer
var _time := 0.0
var _phase := 0.0
var _scale_target := 1.0
var _scale_current := 1.0
var _glow := 0.0
var _glow_target := 0.0
var _facing := 0.0
var _wanted_facing := 0.0
var _char_scale := 1.0
var _dead := false
var _moving := false

# A fighter in its yard has laid its weapon on the stone at its feet; the bone-scale
# trick hides the copy the skinned mesh carries in hand, and the loose prop (a
# weapon-only GLB built from the same cast) stands in for it.
var _skeleton: Skeleton3D
var _weapon_bone := -1
var _prop_scene: PackedScene
var _prop: Node3D
var _armed := true
const HAND_HIDDEN := 0.0012
## Set while a picked-up weapon is travelling from the floor to the hand.
var _lift_t := -1.0
var _lift_dur := 0.32
var _lift_from := Vector3.ZERO
var _lift_roll := 0.0
## Length of the laid weapon in ellipsoid units, measured from the prop.
var _prop_length := 0.5


func setup(p: int, t: int, info: Dictionary) -> void:
	player = p
	token = t
	house = info
	_phase = float(p * 4 + t) * 0.7
	_pivot = Node3D.new()
	_pivot.name = "Pivot"
	add_child(_pivot)
	_body = _load_character(CAST[p][t], house["color"])
	if _body:
		_pivot.add_child(_body)
		# let the camera fill light reach the figures without touching the board
		for node in _body.find_children("*", "MeshInstance3D", true, false):
			(node as MeshInstance3D).layers = 2
		_anim = _body.find_child("AnimationPlayer", true, false) as AnimationPlayer
		if _anim:
			_anim.animation_finished.connect(_on_anim_finished)
		_skeleton = _body.find_child("Skeleton3D", true, false) as Skeleton3D
		if _skeleton:
			_weapon_bone = _skeleton.find_bone("WEAPON")
		var prop_path := "res://assets/props/%s_prop.glb" % CAST[p][t]
		if ResourceLoader.exists(prop_path):
			_prop_scene = load(prop_path)
	_build_ring()
	_build_collision()
	_fit_character()
	_refresh_ring()
	_play(CLIP["idle"])


func _load_character(name: String, tint: Color) -> Node3D:
	if _scene_cache.has(name):
		return (_scene_cache[name] as PackedScene).instantiate() as Node3D
	var path := "res://assets/cast/%s.glb" % name
	if not ResourceLoader.exists(path):
		push_warning("cast missing: " + path)
		return null
	var scene: PackedScene = load(path)
	_scene_cache[name] = scene
	# Skyrim armour is dark and the court is lit for mood, so a -45 degree key leaves the
	# figures as silhouettes. Lift the albedo and tint the gear with the house colour;
	# the camera's character-only fill light does the rest.
	var probe := scene.instantiate() as Node3D
	_style_character(probe, tint)
	probe.free()
	return scene.instantiate() as Node3D


func _style_character(body: Node, tint: Color) -> void:
	for node in body.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		var mesh: Mesh = mi.mesh
		if mesh == null:
			continue
		for i in mesh.get_surface_count():
			var mat := mi.get_active_material(i)
			if not (mat is StandardMaterial3D):
				continue
			var m: StandardMaterial3D = mat
			var low := m.resource_name.to_lower()
			var gear := true
			for term in SKIN_TERMS:
				if low.contains(term):
					gear = false
					break
			if gear:
				m.albedo_color = Color(1, 1, 1).lerp(tint, 0.34)
			m.rim_enabled = true
			m.rim = 0.3
			m.rim_tint = 0.3


func _fit_character() -> void:
	if _body == null:
		return
	# Skyrim characters are ~141 game units tall; weapons may poke above that, which is
	# expected, so fitting the mesh box would shrink whoever holds a raised axe.
	_char_scale = HEIGHT / SOURCE_HEIGHT
	_body.scale = Vector3.ONE * _char_scale
	_body.position.y = 0.0


## True for the twelve fighters that carry something: spells are kept in hand.
func has_weapon() -> bool:
	return _prop_scene != null and _weapon_bone >= 0


## Archer and mage fight at range: their attack clips are a bow release and a spell
## release, so a victim more than one cell away is shot, not struck at arm's length.
func is_ranged() -> bool:
	return token == 1 or token == 2


## What leaves the hand: an arrow for the archer; for the mage the school its house
## favours - the Emerald court's venom, the Ruby mage's fire, the Thalmor's lightning
## and the Stormcloak mage's frost.
func shot_kind() -> String:
	if token == 1:
		return "arrow"
	return ["poison", "fire", "shock", "frost"][player]


## Weapon in hand, nothing on the ground: a fighter on the board.
func arm() -> void:
	_armed = true
	_lift_t = -1.0
	if _prop:
		_prop.visible = false
	_set_hand_weapon(true)


## Weapon laid on the stone at the fighter's feet, hands empty: a fighter in its yard.
func lay_weapon() -> void:
	if not has_weapon():
		return
	if _prop == null:
		_build_prop()
	if _prop == null:
		return
	_armed = false
	_lift_t = -1.0
	_set_hand_weapon(false)
	var fwd := Vector3(-sin(_facing), 0.0, -cos(_facing))
	var side := Vector3(cos(_facing), 0.0, -sin(_facing))
	var seed := float(player * 4 + token)
	var across := 0.055 * sin(seed * 1.7)
	var lean := 0.30 * sin(seed * 2.3)
	_prop.visible = true
	# laid across the walk at the fighter's feet, broad side up: a bow, a blade or a
	# warhammer all read at board distance this way, and the broad side catches the rim
	_prop.rotation = Vector3(0.0, _facing + PI * 0.5 + lean, 0.0)
	_prop.position = fwd * 0.27 + side * across + Vector3(0, 0.018, 0)


## Stoop, take the weapon from the floor and rise with it. The vanilla ground pickup
## does the kneeling; the prop rides up to the hand and the Skinned weapon takes over.
func pick_up(duration := 1.9) -> void:
	if not has_weapon():
		return
	if _prop == null:
		_build_prop()
	if _prop == null:
		return
	_dead = false
	_armed = false
	var length := 2.75
	if _anim and _anim.has_animation(CLIP["take"]):
		length = _anim.get_animation(CLIP["take"]).length
	_play(CLIP["take"], false, length / maxf(duration, 0.6))
	await get_tree().create_timer(duration * 0.24).timeout
	if not is_inside_tree():
		return
	_lift_from = _prop.global_position
	_lift_roll = _prop.rotation.z
	_lift_dur = duration * 0.30
	_lift_t = 0.0
	await get_tree().create_timer(_lift_dur + 0.05).timeout
	if not is_inside_tree():
		return
	_lift_t = -1.0
	_set_hand_weapon(true)
	_armed = true
	if _prop:
		_prop.visible = false


func _set_hand_weapon(on: bool) -> void:
	if _skeleton == null or _weapon_bone < 0:
		return
	_skeleton.set_bone_pose_scale(_weapon_bone, Vector3.ONE * (1.0 if on else HAND_HIDDEN))


func _build_prop() -> void:
	if _prop_scene == null:
		return
	_prop = _prop_scene.instantiate() as Node3D
	if _prop == null:
		return
	_prop.scale = Vector3.ONE * _char_scale
	for node in _prop.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		mi.layers = 2
		_prop_length = mi.get_aabb().size.x * _char_scale
	_style_character(_prop, Color(house["color"]))
	for node in _prop.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		if mi.mesh == null:
			continue
		for i in mi.mesh.get_surface_count():
			var m := mi.get_active_material(i)
			if m is StandardMaterial3D:
				# a soft self-lit sheen so a dark blade still reads on a dark yard
				m.emission_enabled = true
				m.emission = Color(house["color"]).lerp(Color(1, 0.96, 0.86), 0.45)
				m.emission_energy_multiplier = 0.22
	add_child(_prop)
	_prop.visible = false


## Where the grip is, in world space, right now.
func _hand_point() -> Vector3:
	if _skeleton == null or _weapon_bone < 0:
		return global_position
	var pose := _skeleton.get_bone_global_pose(_weapon_bone)
	return _skeleton.global_transform * pose.origin


func _build_ring() -> void:
	_ring = MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = 0.235
	torus.outer_radius = 0.285
	torus.rings = 24
	torus.ring_segments = 8
	_ring.mesh = torus
	_ring_mat = StandardMaterial3D.new()
	_ring_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_ring_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_ring_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	_ring_mat.albedo_color = Color(house["color"], 0.0)
	_ring_mat.disable_receive_shadows = true
	_ring.material_override = _ring_mat
	_ring.position.y = 0.012
	add_child(_ring)


func _build_collision() -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 2
	body.collision_mask = 0
	body.set_meta("token_owner", self)
	var shape := CollisionShape3D.new()
	var cyl := CylinderShape3D.new()
	cyl.radius = 0.17
	cyl.height = 0.72
	shape.shape = cyl
	shape.position.y = 0.36
	body.add_child(shape)
	add_child(body)


func set_body_glow(amount: float) -> void:
	_glow_target = amount


func place(world: Vector3, scale_value: float = 1.0, instant := true) -> void:
	if instant:
		position = world
		_scale_current = scale_value
		_scale_target = scale_value
		scale = Vector3.ONE * scale_value
		# stand facing the middle of the board, not all staring the same way
		var to_centre := Vector2(-world.x, -world.z)
		if to_centre.length() > 0.05:
			_wanted_facing = atan2(to_centre.x, to_centre.y)
			_facing = _wanted_facing
			_pivot.rotation.y = _facing
	else:
		_scale_target = scale_value


func face_towards(world: Vector3) -> void:
	var d := world - position
	if d.length() > 0.001:
		# the Skyrim rig faces its -Z axis, so aim the model's back down the travel vector
		_wanted_facing = atan2(-d.x, -d.z)


## Which way the fighter is turned, in radians (the model's forward is -Z).
func heading() -> float:
	return _facing


## Glide one cell while the fighter walks or runs. `duration` is the time on the board,
## not the clip length: the loop's playback rate is matched to the distance covered.
func step_to(world: Vector3, duration: float, running := false) -> void:
	var start := position
	var dist := start.distance_to(world)
	face_towards(world)
	_moving = true
	var clip_speed := clampf(dist / maxf(duration, 0.01) / (1.6 if running else 1.0), 0.7, 2.2)
	_play(CLIP["run"] if running else CLIP["walk"], true, clip_speed)
	var tw := create_tween()
	tw.tween_method(_slide.bind(start, world), 0.0, 1.0, duration).set_trans(Tween.TRANS_SINE)
	await tw.finished
	_moving = false
	_play(CLIP["idle"], true, 1.0)


func _slide(t: float, start: Vector3, world: Vector3) -> void:
	position = start.lerp(world, t)


## Kept for the goal ceremony: a small hop and a cheer.
func celebrate() -> void:
	_dead = false
	_play(CLIP["cheer"], false, 1.0)
	var tw := create_tween()
	tw.tween_property(_pivot, "position:y", 0.10, 0.24).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(_pivot, "position:y", 0.0, 0.30).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)


func attack() -> void:
	_dead = false
	_play(CLIP["attack"], false, 1.0)


func die() -> void:
	_dead = true
	_play(CLIP["death"], false, 1.0)


## The body fades out where it fell and the fighter reforms in its yard.
func vanish_home(world: Vector3, duration := 0.34) -> void:
	if _body:
		var tw := create_tween()
		tw.tween_property(_body, "scale", Vector3.ZERO, duration).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
		await tw.finished
	position = world
	_dead = false
	if _body:
		var grow := create_tween()
		grow.tween_property(_body, "scale", Vector3.ONE * _char_scale, duration * 0.9).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		await grow.finished
	_play(CLIP["idle"], true, 1.0)
	lay_weapon()


func set_scale_target(v: float) -> void:
	_scale_target = v


func _play(clip: String, loop := true, speed := 1.0) -> void:
	if _anim == null or not _anim.has_animation(clip):
		return
	var anim: Animation = _anim.get_animation(clip)
	if anim:
		anim.loop_mode = Animation.LOOP_LINEAR if loop else Animation.LOOP_NONE
	if _anim.current_animation == clip and _anim.is_playing() and loop:
		_anim.speed_scale = speed
		return
	_anim.speed_scale = speed
	_anim.play(clip, 0.12 if loop else 0.06)


func _on_anim_finished(clip: String) -> void:
	if clip == CLIP["attack"] and not _dead:
		_play(CLIP["idle"], true, 1.0)
	elif clip == CLIP["take"] and not _moving and not _dead:
		_play(CLIP["idle"], true, 1.0)


func _refresh_ring() -> void:
	if _ring_mat == null:
		return
	if selectable:
		_ring_mat.albedo_color = Color(1.0, 0.97, 0.86, 0.95)
	elif hovered:
		_ring_mat.albedo_color = Color(1, 0.95, 0.82, 0.85)
	else:
		_ring_mat.albedo_color = Color(house["color"], 0.0)


func _process(delta: float) -> void:
	_time += delta
	# Sixteen fighters write a transform and a ring colour every frame. The setters
	# mark the scene dirty even when the value has settled, so only write a change
	# that can be seen: below these thresholds it cannot.
	_scale_current = lerpf(_scale_current, _scale_target, minf(1.0, delta * 9.0))
	if absf(scale.x - _scale_current) > 0.0006:
		scale = Vector3.ONE * _scale_current
	_glow = lerpf(_glow, _glow_target, minf(1.0, delta * 6.0))
	if _ring:
		var ring_scale := 1.0
		var ring_colour := Color(house["color"], 0.0)
		if selectable:
			_ring.rotation.y += delta * 1.2
			ring_scale = 1.0 + sin(_time * 3.0 + _phase) * 0.06
			ring_colour = Color(1.0, 0.97, 0.86, 0.95)
		elif hovered:
			ring_scale = 1.04
			ring_colour = Color(1, 0.95, 0.82, 0.85)
		else:
			ring_colour = Color(house["color"], 0.16 + 0.1 * sin(_time * 1.6 + _phase))
		if absf(_ring.scale.x - ring_scale) > 0.002:
			_ring.scale = Vector3.ONE * ring_scale
		if not _ring_mat.albedo_color.is_equal_approx(ring_colour):
			_ring_mat.albedo_color = ring_colour
	_facing = lerp_angle(_facing, _wanted_facing, minf(1.0, delta * 10.0))
	if absf(angle_difference(_pivot.rotation.y, _facing)) > 0.0006:
		_pivot.rotation.y = _facing
	if _lift_t >= 0.0 and _prop:
		# the weapon rises with the hand, tracking it frame by frame
		_lift_t += delta
		var k := clampf(_lift_t / maxf(_lift_dur, 0.01), 0.0, 1.0)
		_prop.global_position = _lift_from.lerp(_hand_point(), k * k)
		_prop.rotation.z = lerpf(_lift_roll, 0.0, k)
		if k >= 1.0:
			_lift_t = -1.0
