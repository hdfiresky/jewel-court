class_name HelpOverlay
extends Control

signal closed

var _panel: PanelContainer


func _ready() -> void:
	set_anchors_preset(Control.PRESET_TOP_LEFT)
	size = get_viewport_rect().size
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var shade := ColorRect.new()
	shade.color = Color(0.008, 0.014, 0.018, 0.72)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	_panel = PanelContainer.new()
	_panel.add_theme_stylebox_override("panel", UiKit.panel(Color(0.035, 0.05, 0.057, 0.98), 18))
	_panel.custom_minimum_size = Vector2(760, 0)
	center.add_child(_panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	_panel.add_child(v)
	var top := HBoxContainer.new()
	v.add_child(top)
	var title := UiKit.label("H O W   T O   P L A Y", UiKit.spaced(UiKit.serif(), 3.0), 26, UiKit.TEXT)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(title)
	var close_btn := UiKit.icon_button("icon_close", 38)
	close_btn.pressed.connect(close)
	top.add_child(close_btn)
	v.add_child(UiKit.gold_rule(680))
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 28)
	grid.add_theme_constant_override("v_separation", 12)
	v.add_child(grid)
	_block(grid, "01 · THE ROLL", "Roll a six to bring a fighter out of its yard. A six, a capture, or reaching the heartstone grants another roll. Three sixes in a row forfeits the turn.")
	_block(grid, "02 · THE RUN", "Run the full circuit, then turn into your own lane. The heartstone needs an exact roll; overshooting is not a move.")
	_block(grid, "03 · THE HUNT", "Land on a rival to send it home and roll again. Star squares and the four start squares are sanctuaries — no captures there.")
	_block(grid, "04 · THE CROWN", "The first house to bring all four fighters to the heartstone wins the court.")
	var footer := UiKit.label("Drag to orbit  ·  Scroll or pinch to zoom, then drag to walk the court\nTap a fighter for its portrait  ·  Space to roll  ·  C for the cinematic camera  ·  Esc to pause", UiKit.sans(), 12, Color(UiKit.MUTED, 0.9))
	footer.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	footer.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(footer)


func _block(parent: GridContainer, head: String, body: String) -> void:
	var box := VBoxContainer.new()
	box.custom_minimum_size = Vector2(330, 0)
	box.add_theme_constant_override("separation", 3)
	var h := UiKit.label(head, UiKit.spaced(UiKit.sans_bold(), 1.6), 10, Color(UiKit.GOLD, 0.9))
	var b := UiKit.label(body, UiKit.sans(), 13, Color(UiKit.TEXT, 0.86))
	b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	b.custom_minimum_size = Vector2(330, 0)
	box.add_child(h)
	box.add_child(b)
	parent.add_child(box)


func open() -> void:
	visible = true
	modulate.a = 0.0
	scale = Vector2.ONE
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 1.0, 0.22)


func _unhandled_input(event: InputEvent) -> void:
	if visible and event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_ESCAPE:
		close()
		get_viewport().set_input_as_handled()


func close() -> void:
	if not visible:
		return
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 0.0, 0.16)
	await tw.finished
	visible = false
	closed.emit()
