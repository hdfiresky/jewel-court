extends SceneTree
## Look at the new "take" clip and check that scaling the WEAPON bone hides the
## weapon while the rest of the body keeps animating.
##   godot --path . --resolution 800x800 --script res://tests/probe_take.gd

const MODEL := "res://assets/cast/red_sword.glb"
const SCALE := 0.80 / 141.0


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var node: Node3D = load(MODEL).instantiate()
	root.add_child(node)
	node.scale = Vector3.ONE * SCALE
	var ap: AnimationPlayer = node.find_child("AnimationPlayer", true, false)
	var skel: Skeleton3D = node.find_child("Skeleton3D", true, false)
	print("clips ", ap.get_animation_list())
	var weapon := skel.find_bone("WEAPON")
	print("weapon bone ", weapon, " shield ", skel.find_bone("SHIELD"))

	var cam := Camera3D.new()
	root.add_child(cam)
	cam.position = Vector3(0.0, 0.55, 1.55)
	cam.fov = 38.0
	cam.look_at(Vector3(0.0, 0.34, 0.0))
	cam.current = true
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-50, -30, 0)
	light.light_energy = 1.6
	root.add_child(light)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.05, 0.06, 0.08)
	env.environment.ambient_light_color = Color(0.5, 0.5, 0.6)
	env.environment.ambient_light_energy = 0.6
	root.add_child(env)

	ap.play("take")
	ap.seek(0.0, true)
	skel.set_bone_pose_scale(weapon, Vector3.ONE * 0.001)
	await _save("take_00_start.png")

	for t in [0.55, 1.10, 1.55, 2.0, 2.6]:
		ap.seek(t, true)
		await create_timer(0.12).timeout
		print("t ", t, " weapon scale ", skel.get_bone_pose_scale(weapon))
		await _save("take_%02d.png" % int(t * 100))

	# bring it back and make sure the animation still hides it a second later
	skel.set_bone_pose_scale(weapon, Vector3.ONE)
	await create_timer(0.4).timeout
	print("restored scale ", skel.get_bone_pose_scale(weapon))
	await _save("take_99_armed.png")
	quit()


func _save(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("saved ", name)
