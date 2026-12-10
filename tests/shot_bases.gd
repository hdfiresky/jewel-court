extends SceneTree
## One still per player yard, for the base-slot contact sheet.
##   godot --path . --script res://tests/shot_bases.gd

const YARDS := [
	Vector2(2.5, 2.5), Vector2(11.5, 2.5), Vector2(11.5, 11.5), Vector2(2.5, 11.5),
]
const YAW := [45.0, -45.0, 135.0, -135.0]


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 6:
		await process_frame
	scene._start_match(1)
	await create_timer(0.9).timeout
	scene.hud.visible = false
	var rig = scene.camera_rig
	rig._speed = 9.0
	for p in 4:
		rig.target_pivot = LudoLayout.cell_world(YARDS[p]) + Vector3(0, 0.0, 0)
		rig.target_yaw = deg_to_rad(YAW[p])
		rig.target_pitch = deg_to_rad(-46.0)
		rig.target_dist = 4.4
		await create_timer(1.3).timeout
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(
			ProjectSettings.globalize_path("res://docs/base_%d.png" % p))
		print("saved base_", p)
	quit()
