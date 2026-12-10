extends SceneTree
## How much does the die actually tumble? Frames across one forced roll.
##   godot --path . --script res://tests/shot_dice.gd
##
## Local copies of the face normals only: naming DiceView here would compile
## dice_view.gd before the Sound autoload exists, which fails under --script.

const FACES := {
	1: Vector3.UP, 6: Vector3.DOWN, 2: Vector3.RIGHT,
	5: Vector3.LEFT, 4: Vector3.BACK, 3: Vector3.FORWARD,
}

var scene
var rig
var die


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	for i in 8:
		await process_frame
	scene._start_match(1)
	await create_timer(0.8).timeout
	scene.hud.visible = false
	rig = scene.camera_rig
	rig._speed = 9.0
	rig.focus_tray(scene.board.tray_pos)
	await create_timer(1.6).timeout

	die = scene.board.die
	var before: Vector3 = die.rotation
	die.roll(6)
	var air: float = die.last_air
	var total: float = die.last_duration
	var ground := total - air
	var marks := [0.0, air * 0.45, maxf(air - 0.05, air * 0.9),
		air + ground * 0.35, air + ground * 0.7, total + 0.35]
	var t0 := Time.get_ticks_msec()
	var prev := Quaternion.from_euler(die.rotation)
	var labels := PackedStringArray()
	for i in marks.size():
		var wait_ms := int(marks[i] * 1000.0) - (Time.get_ticks_msec() - t0)
		if wait_ms > 0:
			await create_timer(wait_ms / 1000.0).timeout
		await _shot("dice_s%d.png" % i)
		labels.append("%.2f" % marks[i])
		var now := Quaternion.from_euler(die.rotation)
		print("  moved ", snappedf(rad_to_deg(prev.angle_to(now)), 0.1), " deg by ", marks[i], " s")
		prev = now
	var f := FileAccess.open(ProjectSettings.globalize_path("res://docs/dice_times.txt"), FileAccess.WRITE)
	f.store_string("\n".join(labels))
	f.close()

	var q := Quaternion.from_euler(die.rotation)
	print("rest rotation ", before.snapped(Vector3.ONE * 0.001))
	print("turns ", die.last_turns, "  air ", snappedf(die.last_air, 0.01),
		" s  ground ", snappedf(ground, 0.01), " s  total ", snappedf(total, 0.01),
		" s  per air turn ", snappedf(die.last_air / maxf(1.0, float(die.last_turns)), 0.001))
	print("final 6 is up: ", snappedf((q * (FACES[6] as Vector3)).dot(Vector3.UP), 0.0001))
	var faces_ok := true
	for value in FACES:
		var up: Vector3 = die.face_quaternion(int(value)) * (FACES[value] as Vector3)
		if up.dot(Vector3.UP) < 0.999:
			faces_ok = false
			print("  face ", value, " maps to ", up)
	print("face map ok ", faces_ok)
	print("busy ", die.busy, "  resting pos ", die.position.snapped(Vector3.ONE * 0.001))

	# Uniform-rate probe: one more throw, sampled every frame. If the tumble
	# is linear in time these rates should sit on a flat line.
	await create_timer(0.4).timeout
	die.roll(3)
	var probe_air: float = die.last_air
	var start_us := Time.get_ticks_usec()
	var t_prev := start_us
	var q_prev := Quaternion.from_euler(die.rotation)
	var rates := PackedFloat32Array()
	while float(Time.get_ticks_usec() - start_us) / 1000000.0 < probe_air - 0.06:
		await process_frame
		var now_us := Time.get_ticks_usec()
		var dt := float(now_us - t_prev) / 1000000.0
		var q_now := Quaternion.from_euler(die.rotation)
		if dt > 0.002:
			rates.append(rad_to_deg(q_prev.angle_to(q_now)) / dt)
		q_prev = q_now
		t_prev = now_us
	var lo := INF
	var hi := -INF
	var sum := 0.0
	for r in rates:
		lo = minf(lo, r)
		hi = maxf(hi, r)
		sum += r
	var mean := sum / maxf(1.0, float(rates.size()))
	print("rate probe: ", rates.size(), " frames  mean ", snappedf(mean, 1.0),
		" deg/s  min ", snappedf(lo, 1.0), "  max ", snappedf(hi, 1.0),
		"  per 60fps frame ", snappedf(mean / 60.0, 0.1), " deg")
	print("probe turns ", die.last_turns, "  air ", snappedf(probe_air, 0.01),
		" s  expected ", snappedf(360.0 * float(die.last_turns) / probe_air, 1.0), " deg/s")
	quit()


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("shot ", name, " at ", Time.get_ticks_msec())
