class_name GemMark
extends Control

var color := Color("#2fcf9d"):
	set(v):
		color = v
		queue_redraw()
var rim := Color(1, 1, 1, 0.55):
	set(v):
		rim = v
		queue_redraw()


func _draw() -> void:
	var w := size.x
	var h := size.y
	var pts := PackedVector2Array([
		Vector2(w * 0.5, 0), Vector2(w, h * 0.36), Vector2(w * 0.5, h), Vector2(0, h * 0.36)
	])
	draw_colored_polygon(pts, color)
	draw_colored_polygon(PackedVector2Array([
		Vector2(w * 0.5, h * 0.06), Vector2(w * 0.86, h * 0.36), Vector2(w * 0.5, h * 0.5),
		Vector2(w * 0.14, h * 0.36)
	]), color.lightened(0.35))
	draw_colored_polygon(PackedVector2Array([
		Vector2(w * 0.5, h * 0.5), Vector2(w * 0.86, h * 0.36), Vector2(w * 0.5, h * 0.94)
	]), color.darkened(0.18))
	draw_polyline(pts + PackedVector2Array([pts[0]]), rim, 1.0, true)
