class_name GoldRule
extends Control


func _draw() -> void:
	var y := size.y * 0.5
	var w := size.x
	draw_line(Vector2(10, y), Vector2(w - 10, y), Color(0.85, 0.7, 0.41, 0.30), 1.0)
	for x in [0.5, w - 6.0]:
		draw_colored_polygon(PackedVector2Array([
			Vector2(x, y - 3), Vector2(x + 3, y), Vector2(x, y + 3), Vector2(x - 3, y)
		]), Color(0.85, 0.7, 0.41, 0.65))
