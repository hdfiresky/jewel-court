extends SceneTree
## Positions every kind of gem and photographs the board straight down, with and
## without the layout overlay.  godot --path . --script res://tests/audit_positions.gd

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
	var r: LudoRules = scene.rules
	r.tokens[0] = [0, 7, 25, 51]
	r.tokens[1] = [-1, 26, 52, 56]
	r.tokens[2] = [20, 35, 53, 54]
	r.tokens[3] = [30, 40, 55, 50]
	scene.board.sync(r)
	await create_timer(0.3).timeout

	var rig = scene.camera_rig
	rig.target_pivot = Vector3(0, 0, 0)
	rig.target_yaw = 0.0
	rig.target_pitch = deg_to_rad(-90.0)
	rig.target_dist = 13.5
	rig._speed = 9.0
	await create_timer(1.0).timeout

	# a magenta dot exactly at every gem origin, so the eye can compare it to the cells
	var dot_mat := StandardMaterial3D.new()
	dot_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dot_mat.albedo_color = Color(1, 0.15, 0.75)
	for p in 4:
		for t in 4:
			var token: TokenView = scene.board.tokens[p][t]
			var dot := MeshInstance3D.new()
			var cyl := CylinderMesh.new()
			cyl.top_radius = 0.028
			cyl.bottom_radius = 0.028
			cyl.height = 0.01
			dot.mesh = cyl
			dot.material_override = dot_mat
			dot.position = token.position + Vector3(0, 0.45, 0)
			dot.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			scene.board.add_child(dot)
	await create_timer(0.4).timeout
	await _shot("audit_top.png")
	scene.board.set_debug_cells(true)
	await create_timer(0.3).timeout
	await _shot("audit_overlay.png")
	scene.board.set_debug_cells(false)

	rig.target_pitch = deg_to_rad(-52.0)
	rig.target_yaw = deg_to_rad(20.0)
	rig.target_dist = 12.0
	await create_timer(1.2).timeout
	await _shot("audit_angle.png")

	# two gems sharing one cell, to read the stack
	r.tokens[0][0] = 5
	r.tokens[1][0] = 44
	r.tokens[0][1] = -1
	r.tokens[1][1] = -1
	scene.board.sync(r)
	rig.target_pivot = LudoLayout.cell_world(Vector2(6, 5))
	rig.target_pitch = deg_to_rad(-38.0)
	rig.target_yaw = deg_to_rad(30.0)
	rig.target_dist = 2.2
	await create_timer(1.4).timeout
	await _shot("audit_stack.png")
	quit()


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("saved ", name)
