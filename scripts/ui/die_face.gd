class_name DieFace
extends Control

var value := 1:
	set(v):
		value = v
		queue_redraw()
var pip_color := Color("#f1e8d6"):
	set(v):
		pip_color = v
		queue_redraw()


const LAYOUTS := {
	1: [Vector2(1, 1)],
	2: [Vector2(0, 0), Vector2(2, 2)],
	3: [Vector2(0, 0), Vector2(1, 1), Vector2(2, 2)],
	4: [Vector2(0, 0), Vector2(2, 0), Vector2(0, 2), Vector2(2, 2)],
	5: [Vector2(0, 0), Vector2(2, 0), Vector2(1, 1), Vector2(0, 2), Vector2(2, 2)],
	6: [Vector2(0, 0), Vector2(0, 1), Vector2(0, 2), Vector2(2, 0), Vector2(2, 1), Vector2(2, 2)],
}


func _draw() -> void:
	var s := minf(size.x, size.y)
	var pad := s * 0.22
	var step := (s - 2 * pad) / 2.0
	var r := s * 0.075
	for c in LAYOUTS.get(clampi(value, 1, 6), []):
		var p := Vector2(pad + c.x * step, pad + c.y * step)
		draw_circle(p, r, pip_color)
		draw_circle(p - Vector2(r * 0.25, r * 0.25), r * 0.42, pip_color.lightened(0.35))
