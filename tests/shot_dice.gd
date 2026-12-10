extends SceneTree
## How much does the die actually tumble? Frames across one forced roll.
##   godot --path . --script res://tests/shot_dice.gd
##
## Local copies of the face normals only: naming DiceView here would compile
## dice_view.gd before the Sound autoload exists, which fails under --script.

const MARKS := [0.00, 0.15, 0.30, 0.45, 0.60, 0.75, 0.90, 1.05, 1.20, 1.55, 1.75]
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
	var t0 := Time.get_ticks_msec()
	var prev := Quaternion.from_euler(die.rotation)
	for i in MARKS.size():
		var wait_ms := int(MARKS[i] * 1000.0) - (Time.get_ticks_msec() - t0)
		if wait_ms > 0:
			await create_timer(wait_ms / 1000.0).timeout
		await _shot("dice_m%d.png" % i)
		var now := Quaternion.from_euler(die.rotation)
		print("  moved ", snappedf(rad_to_deg(prev.angle_to(now)), 0.1), " deg by ", MARKS[i], " s")
		prev = now

	var q := Quaternion.from_euler(die.rotation)
	var target: Quaternion = die.face_quaternion(6)
	print("rest rotation ", before.snapped(Vector3.ONE * 0.001))
	print("final rotation ", die.rotation.snapped(Vector3.ONE * 0.001), "  face dot ", snappedf(absf(q.dot(target)), 0.0001))
	print("final 6 is up: ", snappedf((q * (FACES[6] as Vector3)).dot(Vector3.UP), 0.0001))
	var faces_ok := true
	for value in FACES:
		var up: Vector3 = die.face_quaternion(int(value)) * (FACES[value] as Vector3)
		if up.dot(Vector3.UP) < 0.999:
			faces_ok = false
			print("  face ", value, " maps to ", up)
	print("face map ok ", faces_ok)
	print("busy ", die.busy, "  resting pos ", die.position.snapped(Vector3.ONE * 0.001))
	quit()


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://docs/" + name))
	print("shot ", name, " at ", Time.get_ticks_msec())
