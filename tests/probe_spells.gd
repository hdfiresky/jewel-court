extends SceneTree
## A spell sheet: every projectile fired in front of a close camera, three frames each.
##   godot --path . --resolution 1280x720 --script res://tests/probe_spells.gd

const KINDS := ["arrow", "poison", "fire", "shock", "frost"]
const TINTS := {
	"arrow": Color(1, 1, 1), "poison": Color(0.58, 0.94, 0.30),
	"fire": Color(1.0, 0.6, 0.2), "shock": Color(0.6, 0.65, 1.0),
	"frost": Color(0.6, 0.9, 1.0),
}


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 8:
		await process_frame
	scene._start_match(1)
	await create_timer(0.8).timeout
	scene.hud.visible = false
	# a dark stage: the court and its cast are hidden so the bolt reads on its own
	scene.board.visible = false
	for child in scene.get_children():
		if child is WorldEnvironment:
			var e: Environment = child.environment
			e.background_mode = Environment.BG_COLOR
			e.background_color = Color(0.05, 0.05, 0.07)
			e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
			e.ambient_light_color = Color(0.45, 0.42, 0.40)
			e.ambient_light_energy = 0.9
	var rig: CameraRig = scene.camera_rig
	rig._drift = false
	rig._speed = 9.0
	rig.target_pivot = Vector3(0, 0.42, 0)
	rig.target_yaw = 0.0
	rig.target_pitch = deg_to_rad(-6.0)
	rig.target_dist = 1.05
	rig.follow_target = null
	await create_timer(1.4).timeout
	for kind in KINDS:
		var from := Vector3(-0.62, 0.42, 0.05)
		var to := Vector3(0.62, 0.42, 0.0)
		var flight = scene.fx.shoot(from, to, TINTS[kind], kind)
		print("shoot ", kind, " flight ", flight)
		for i in 3:
			await create_timer(flight * 0.30).timeout
			await _save("spell_%s_%d.png" % [kind, i])
		await create_timer(flight * 0.20 + 0.16).timeout
		await _save("spell_%s_impact.png" % kind)
		await create_timer(1.0).timeout
	quit()


func _save(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("saved ", name)
