class_name HomePips
extends Control

var count := 0:
	set(v):
		count = v
		queue_redraw()
var color := Color.WHITE:
	set(v):
		color = v
		queue_redraw()


func _draw() -> void:
	var gap := 6.0
	var w := (size.x - gap * 3.0) / 4.0
	var h := minf(size.y, w)
	var y := (size.y - h) * 0.5
	for i in 4:
		var x := i * (w + gap)
		var filled := i < count
		var pts := PackedVector2Array([
			Vector2(x + w * 0.5, y), Vector2(x + w, y + h * 0.36),
			Vector2(x + w * 0.5, y + h), Vector2(x, y + h * 0.36)
		])
		if filled:
			draw_colored_polygon(pts, color)
			draw_polyline(pts + PackedVector2Array([pts[0]]), Color(1, 1, 1, 0.55), 1.0, true)
		else:
			draw_polyline(pts + PackedVector2Array([pts[0]]), Color(color, 0.28), 1.0, true)
