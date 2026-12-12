class_name Hud
extends Control

signal roll_pressed
signal pause_requested
signal resume_requested
signal restart_requested
signal leave_requested
signal help_requested
signal again_requested
signal cinematic_toggled(on: bool)

var rules: LudoRules
var seats: Array = [0]
var active_player := 0
var _houses_panel: PanelContainer
var _cards: Array = []
var _pips: Array = []
var _names: Array = []
var _roles: Array = []
var _banner_name: Label
var _banner_sub: Label
var _banner_gem: GemMark
var _banner: PanelContainer
var _roll_btn: Button
var _roll_face: DieFace
var _roll_icon: TextureRect
var _roll_label: Label
var _log_label: Label
var _toast: PanelContainer
var _toast_label: Label
var _toast_tween: Tween
var _sound_btn: Button
var _cine_btn: Button
var _cine := false
var _pause: Control
var _over: Control
var _over_title: Label
var _over_sub: Label
var _over_stats: Label
var _over_crown: TextureRect
var _muted := false
var _roll_enabled := false
var _build_time := 0.0


func _ready() -> void:
	set_anchors_preset(Control.PRESET_TOP_LEFT)
	size = get_viewport_rect().size
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build_vignette()
	_build_brand()
	_build_top_buttons()
	_build_banner()
	_build_houses()
	_build_log()
	_build_roll()
	_build_toast()
	visible = false


func _process(delta: float) -> void:
	_build_time += delta
	if _roll_enabled:
		var pulse := 1.0 + sin(_build_time * 3.6) * 0.035
		_roll_btn.scale = Vector2.ONE * pulse
		_roll_btn.pivot_offset = _roll_btn.size * 0.5


func _build_vignette() -> void:
	var grad := Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.55, 1.0])
	grad.colors = PackedColorArray([Color(0, 0, 0, 0.0), Color(0, 0, 0, 0.06), Color(0, 0, 0, 0.55)])
	var tex := GradientTexture2D.new()
	tex.gradient = grad
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 1.0)
	tex.width = 512
	tex.height = 512
	var tr := TextureRect.new()
	tr.texture = tex
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_SCALE
	tr.set_anchors_preset(Control.PRESET_FULL_RECT)
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(tr)


func _build_brand() -> void:
	var box := VBoxContainer.new()
	box.set_anchors_preset(Control.PRESET_TOP_LEFT)
	box.offset_left = 46
	box.offset_top = 34
	box.add_theme_constant_override("separation", -2)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var a := UiKit.label("JEWEL COURT", UiKit.spaced(UiKit.serif(), 4.0), 17, UiKit.GOLD)
	var b := UiKit.label("L U D O   ·   T H R E E   D I M E N S I O N S", UiKit.sans(), 9, Color(UiKit.MUTED, 0.8))
	box.add_child(a)
	box.add_child(b)
	add_child(box)


func _build_top_buttons() -> void:
	var row := HBoxContainer.new()
	row.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	row.offset_left = -258
	row.offset_right = -44
	row.offset_top = 34
	row.offset_bottom = 82
	row.alignment = BoxContainer.ALIGNMENT_END
	row.add_theme_constant_override("separation", 10)
	row.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(row)
	_cine_btn = UiKit.icon_button("icon_cam")
	_cine_btn.tooltip_text = "Cinematic camera (C)"
	_cine_btn.pressed.connect(_on_cinema)
	_sound_btn = UiKit.icon_button("icon_sound_on")
	_sound_btn.pressed.connect(_on_sound)
	var help := UiKit.icon_button("icon_help")
	help.pressed.connect(_on_help)
	var menu := UiKit.icon_button("icon_home")
	menu.pressed.connect(func() -> void: pause_requested.emit())
	row.add_child(_cine_btn)
	row.add_child(_sound_btn)
	row.add_child(help)
	row.add_child(menu)
	set_cinematic(false)


func _build_banner() -> void:
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_TOP_WIDE)
	center.offset_top = 22
	center.offset_bottom = 140
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	_banner = PanelContainer.new()
	_banner.add_theme_stylebox_override("panel", UiKit.panel(Color(0.035, 0.05, 0.057, 0.78), 14))
	_banner.custom_minimum_size = Vector2(356, 0)
	_banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	center.add_child(_banner)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 1)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	_banner.add_child(v)
	var over := UiKit.label("T H E   T U R N   O F", UiKit.sans(), 9, Color(UiKit.GOLD, 0.72))
	over.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(over)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 10)
	v.add_child(row)
	_banner_gem = GemMark.new()
	_banner_gem.custom_minimum_size = Vector2(17, 22)
	_banner_gem.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(_banner_gem)
	_banner_name = UiKit.label("EMERALD", UiKit.spaced(UiKit.serif(), 2.0), 25, UiKit.TEXT)
	row.add_child(_banner_name)
	_banner_sub = UiKit.label("roll the dice", UiKit.sans(), 13, UiKit.MUTED)
	_banner_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_banner_sub)


func _build_houses() -> void:
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	panel.offset_left = -352
	panel.offset_right = -40
	panel.offset_top = 108
	panel.offset_bottom = 560
	panel.add_theme_stylebox_override("panel", UiKit.panel(Color(0.032, 0.046, 0.054, 0.80), 18))
	panel.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(panel)
	_houses_panel = panel
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	panel.add_child(v)
	var head := UiKit.label("T H E   H O U S E S", UiKit.spaced(UiKit.sans_bold(), 2.6), 10, Color(UiKit.GOLD, 0.75))
	v.add_child(head)
	v.add_child(UiKit.gold_rule(250))
	for p in 4:
		var card := PanelContainer.new()
		card.custom_minimum_size = Vector2(268, 76)
		card.add_theme_stylebox_override("panel", _card_style(false, p))
		card.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(card)
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 12)
		h.alignment = BoxContainer.ALIGNMENT_CENTER
		card.add_child(h)
		var gem := GemMark.new()
		gem.color = LudoLayout.HOUSES[p]["color"]
		gem.custom_minimum_size = Vector2(17, 23)
		gem.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(gem)
		var col := VBoxContainer.new()
		col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		col.add_theme_constant_override("separation", -1)
		h.add_child(col)
		var name := UiKit.label(LudoLayout.HOUSES[p]["name"].to_upper(), UiKit.spaced(UiKit.serif(), 1.5), 17, UiKit.TEXT)
		col.add_child(name)
		var role := UiKit.label("R I V A L", UiKit.spaced(UiKit.sans(), 1.4), 8, Color(UiKit.MUTED, 0.85))
		col.add_child(role)
		var right := VBoxContainer.new()
		right.alignment = BoxContainer.ALIGNMENT_CENTER
		right.add_theme_constant_override("separation", 3)
		h.add_child(right)
		var pips := HomePips.new()
		pips.color = LudoLayout.HOUSES[p]["color"]
		pips.custom_minimum_size = Vector2(56, 12)
		right.add_child(pips)
		var count := UiKit.label("0/4", UiKit.sans(), 10, Color(UiKit.MUTED, 0.8))
		count.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		right.add_child(count)
		_cards.append(card)
		_pips.append(pips)
		_names.append(name)
		_roles.append(role)
		_pips[-1].set_meta("count_label", count)
	# fit the panel to its content
	_fit_houses(4)


## Shrink the panel to the thrones in play: a two-house court does not leave two
## empty card slots hanging under the log.
func _fit_houses(n: int) -> void:
	_houses_panel.offset_bottom = (_houses_panel.offset_top + 48 + n * 76
		+ maxi(n - 1, 0) * 10 + 34)


func _card_style(active: bool, p: int) -> StyleBoxFlat:
	var s := UiKit.flat(Color(0.055, 0.073, 0.082, 0.55), 12,
		Color(LudoLayout.HOUSES[p]["color"], 0.28 if active else 0.10), 1)
	s.content_margin_left = 13
	s.content_margin_right = 13
	s.content_margin_top = 8
	s.content_margin_bottom = 8
	if active:
		s.bg_color = Color(0.09, 0.115, 0.125, 0.92)
		s.border_color = Color(LudoLayout.HOUSES[p]["color"], 0.85)
		s.shadow_color = Color(LudoLayout.HOUSES[p]["color"], 0.18)
		s.shadow_size = 12
	return s


func _build_log() -> void:
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	panel.offset_left = 44
	panel.offset_top = -82
	panel.offset_right = 520
	panel.offset_bottom = -38
	panel.add_theme_stylebox_override("panel", UiKit.panel(Color(0.03, 0.043, 0.05, 0.66), 10))
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(panel)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	panel.add_child(row)
	var dot := ColorRect.new()
	dot.color = UiKit.GOLD
	dot.custom_minimum_size = Vector2(3, 18)
	dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	dot.name = "Dot"
	row.add_child(dot)
	_log_label = UiKit.label("The court is quiet.", UiKit.sans(), 14, Color(UiKit.TEXT, 0.9))
	_log_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_log_label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	row.add_child(_log_label)


func _build_roll() -> void:
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	center.offset_top = -196
	center.offset_bottom = -20
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	var col := VBoxContainer.new()
	col.alignment = BoxContainer.ALIGNMENT_CENTER
	col.add_theme_constant_override("separation", 6)
	center.add_child(col)
	_roll_btn = Button.new()
	_roll_btn.custom_minimum_size = Vector2(114, 114)
	_roll_btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_roll_btn.focus_mode = Control.FOCUS_NONE
	_roll_btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	_roll_btn.pivot_offset = Vector2(57, 57)
	_roll_btn.add_theme_stylebox_override("normal", _roll_style(0.0))
	_roll_btn.add_theme_stylebox_override("hover", _roll_style(1.0))
	_roll_btn.add_theme_stylebox_override("pressed", _roll_style(0.5))
	_roll_btn.add_theme_stylebox_override("disabled", _roll_style(-1.0))
	_roll_btn.pressed.connect(_on_roll)
	col.add_child(_roll_btn)
	_roll_face = DieFace.new()
	_roll_face.value = 0
	_roll_face.pip_color = Color("#f2e6c8")
	_roll_face.set_anchors_preset(Control.PRESET_FULL_RECT)
	_roll_face.offset_left = 24
	_roll_face.offset_top = 24
	_roll_face.offset_right = -24
	_roll_face.offset_bottom = -24
	_roll_face.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_roll_face.visible = false
	_roll_btn.add_child(_roll_face)
	_roll_icon = TextureRect.new()
	_roll_icon.texture = UiKit.icon("icon_dice")
	_roll_icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_roll_icon.set_anchors_preset(Control.PRESET_FULL_RECT)
	_roll_icon.offset_left = 26
	_roll_icon.offset_top = 26
	_roll_icon.offset_right = -26
	_roll_icon.offset_bottom = -26
	_roll_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_roll_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_roll_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_roll_btn.add_child(_roll_icon)
	_roll_label = UiKit.label("R O L L", UiKit.spaced(UiKit.sans_bold(), 3.0), 11, Color(UiKit.GOLD, 0.9))
	_roll_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(_roll_label)


func _roll_style(state: float) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.corner_radius_top_left = 54
	s.corner_radius_top_right = 54
	s.corner_radius_bottom_left = 54
	s.corner_radius_bottom_right = 54
	s.border_width_left = 2
	s.border_width_right = 2
	s.border_width_top = 2
	s.border_width_bottom = 2
	s.anti_aliasing = true
	if state < 0.0:
		s.bg_color = Color(0.035, 0.05, 0.057, 0.7)
		s.border_color = Color(0.85, 0.7, 0.41, 0.16)
	elif state == 0.0:
		s.bg_color = Color(0.07, 0.09, 0.10, 0.92)
		s.border_color = Color(0.85, 0.7, 0.41, 0.55)
	elif state < 1.0:
		s.bg_color = Color(0.14, 0.16, 0.15, 0.95)
		s.border_color = UiKit.GOLD_HI
	else:
		s.bg_color = Color(0.10, 0.13, 0.13, 0.95)
		s.border_color = UiKit.GOLD_HI
		s.shadow_color = Color(0.85, 0.7, 0.41, 0.18)
		s.shadow_size = 18
	return s


func _build_toast() -> void:
	_toast = PanelContainer.new()
	_toast.set_anchors_preset(Control.PRESET_CENTER)
	_toast.offset_left = -220
	_toast.offset_right = 220
	_toast.offset_top = 96
	_toast.offset_bottom = 148
	_toast.add_theme_stylebox_override("panel", UiKit.panel(Color(0.04, 0.055, 0.062, 0.88), 12))
	_toast.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_toast.modulate.a = 0.0
	add_child(_toast)
	_toast_label = UiKit.label("", UiKit.sans(), 15, UiKit.TEXT)
	_toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_toast.add_child(_toast_label)


func setup(p_seats: Array, p_order: Array = []) -> void:
	seats = p_seats
	var order: Array = p_order if not p_order.is_empty() else [0, 1, 2, 3]
	for p in 4:
		_cards[p].visible = order.has(p)
		_roles[p].text = "Y O U" if seats.has(p) else "R I V A L"
	_fit_houses(order.size())
	_pips_update()
	visible = true
	_toast.modulate.a = 0.0
	if _pause:
		_pause.queue_free()
		_pause = null
	if _over:
		_over.queue_free()
		_over = null


func _pips_update() -> void:
	if rules == null:
		return
	for p in 4:
		_pips[p].count = rules.finished[p]
		var lbl: Label = _pips[p].get_meta("count_label")
		lbl.text = "%d/4" % rules.finished[p]


func set_turn(p: int, human: bool) -> void:
	active_player = p
	var house: Dictionary = LudoLayout.HOUSES[p]
	_banner_name.text = house["name"].to_upper()
	_banner_gem.color = house["color"]
	_banner.add_theme_stylebox_override("panel", UiKit.panel(Color(house["deep"], 0.55), 14,
		Color(house["color"], 0.35)))
	_banner_sub.text = "roll the dice" if human else "the rival considers"
	for i in 4:
		_cards[i].add_theme_stylebox_override("panel", _card_style(i == p, i))
	clear_roll()


func set_status(text: String) -> void:
	_banner_sub.text = text


func set_roll_enabled(on: bool) -> void:
	_roll_enabled = on
	_roll_btn.disabled = not on
	_roll_btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if on else Control.CURSOR_ARROW
	if not on:
		_roll_btn.scale = Vector2.ONE
	_roll_face.modulate.a = 1.0 if on else 0.35
	_roll_label.text = "R O L L" if on else "A W A I T"


func set_roll_label(text: String) -> void:
	_roll_label.text = text


func show_roll(value: int) -> void:
	_roll_icon.visible = false
	_roll_face.visible = true
	_roll_face.value = value
	_roll_face.pivot_offset = _roll_face.size * 0.5
	var tw := create_tween()
	_roll_face.scale = Vector2.ONE * 0.7
	tw.tween_property(_roll_face, "scale", Vector2.ONE, 0.24).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func clear_roll() -> void:
	_roll_icon.visible = true
	_roll_face.visible = false


func log(text: String, accent := UiKit.GOLD) -> void:
	_log_label.text = text
	var dot: ColorRect = _log_label.get_parent().get_node("Dot")
	dot.color = accent
	_log_label.modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(_log_label, "modulate:a", 1.0, 0.22)


func toast(text: String, color := UiKit.TEXT, hold := 1.8) -> void:
	_toast_label.text = text
	_toast_label.add_theme_color_override("font_color", color)
	if _toast_tween and _toast_tween.is_valid():
		_toast_tween.kill()
	_toast.modulate.a = 0.0
	_toast_tween = create_tween()
	_toast_tween.tween_property(_toast, "modulate:a", 1.0, 0.18)
	_toast_tween.tween_interval(hold)
	_toast_tween.tween_property(_toast, "modulate:a", 0.0, 0.4)


func refresh() -> void:
	_pips_update()


func _on_roll() -> void:
	if _roll_btn.disabled:
		return
	Sound.play("ui", 1.0, -10.0)
	roll_pressed.emit()


func _on_sound() -> void:
	_muted = not _muted
	set_muted(_muted)
	Sound.set_muted(_muted)


func _on_cinema() -> void:
	_cine = not _cine
	cinematic_toggled.emit(_cine)


func set_cinematic(on: bool) -> void:
	_cine = on
	if _cine_btn == null:
		return
	_cine_btn.modulate = Color(1.0, 0.94, 0.78) if on else Color(1, 1, 1, 0.62)
	var style := _cine_btn.get_theme_stylebox("normal")
	if style is StyleBoxFlat:
		var s: StyleBoxFlat = style.duplicate()
		s.border_color = Color(0.85, 0.7, 0.41, 0.9 if on else 0.18)
		s.bg_color = Color(0.14, 0.13, 0.09, 0.9) if on else Color(0.06, 0.08, 0.09, 0.66)
		_cine_btn.add_theme_stylebox_override("normal", s)
		_cine_btn.add_theme_stylebox_override("pressed", s)


func set_muted(v: bool) -> void:
	_muted = v
	var tex := UiKit.icon("icon_sound_off" if v else "icon_sound_on")
	for child in _sound_btn.get_children():
		if child is TextureRect:
			child.texture = tex


func _on_help() -> void:
	help_requested.emit()


func _unhandled_input(event: InputEvent) -> void:
	if _pause and event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_ESCAPE:
		close_pause()
		resume_requested.emit()
		get_viewport().set_input_as_handled()


# ---------------------------------------------------------------- overlays
func _overlay(bg_alpha := 0.72) -> Control:
	var overlay := Control.new()
	overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	var shade := ColorRect.new()
	shade.color = Color(0.01, 0.017, 0.022, bg_alpha)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_STOP
	overlay.add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.add_child(center)
	add_child(overlay)
	return overlay


func open_pause() -> void:
	if _pause:
		return
	_pause = _overlay(0.6)
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", UiKit.panel(Color(0.035, 0.05, 0.057, 0.97), 18))
	panel.custom_minimum_size = Vector2(400, 0)
	_pause.get_child(1).add_child(panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	panel.add_child(v)
	var title := UiKit.label("P A U S E D", UiKit.spaced(UiKit.serif(), 4.0), 30, UiKit.TEXT)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(title)
	var sub := UiKit.label("The court waits.", UiKit.sans(), 13, UiKit.MUTED)
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(sub)
	v.add_child(UiKit.gold_rule(260))
	var resume := UiKit.button_primary("RESUME", 300, 56)
	resume.pressed.connect(func() -> void:
		close_pause()
		resume_requested.emit())
	var restart := UiKit.button_ghost("NEW MATCH", 300, 48)
	restart.pressed.connect(func() -> void:
		close_pause()
		restart_requested.emit())
	var leave := UiKit.button_ghost("LEAVE TO COURT", 300, 48)
	leave.pressed.connect(func() -> void:
		close_pause()
		leave_requested.emit())
	for b in [resume, restart, leave]:
		v.add_child(b)


func close_pause() -> void:
	if _pause:
		_pause.queue_free()
		_pause = null


func open_gameover(player: int, rolls: int, captures: int) -> void:
	if _over:
		return
	var house: Dictionary = LudoLayout.HOUSES[player]
	_over = _overlay(0.55)
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", UiKit.panel(Color(house["deep"], 0.94), 20,
		Color(house["color"], 0.55)))
	panel.custom_minimum_size = Vector2(560, 0)
	_over.get_child(1).add_child(panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	panel.add_child(v)
	var crown := TextureRect.new()
	crown.texture = UiKit.icon("icon_crown")
	crown.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	crown.custom_minimum_size = Vector2(64, 64)
	crown.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	crown.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	crown.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	crown.modulate = Color(1.0, 0.9, 0.65)
	v.add_child(crown)
	var over := UiKit.label("T H E   C O U R T   I S   W O N", UiKit.spaced(UiKit.sans(), 2.4), 10, Color(UiKit.GOLD, 0.85))
	over.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(over)
	_over_title = UiKit.label("%s REIGNS" % house["name"].to_upper(), UiKit.spaced(UiKit.serif(), 2.0), 44, UiKit.TEXT)
	_over_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_over_title)
	_over_sub = UiKit.label("Four fighters at the heartstone.", UiKit.sans(), 15, Color(house["pale"], 0.9))
	_over_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_over_sub)
	v.add_child(UiKit.gold_rule(420))
	_over_stats = UiKit.label("", UiKit.sans(), 14, UiKit.MUTED)
	_over_stats.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_over_stats.text = "%d rolls  ·  %d captures  ·  %d fighters home" % [rolls, captures, 4]
	v.add_child(_over_stats)
	var again := UiKit.button_primary("PLAY AGAIN", 340, 56)
	again.pressed.connect(func() -> void: again_requested.emit())
	var leave := UiKit.button_ghost("LEAVE TO COURT", 340, 46)
	leave.pressed.connect(func() -> void: leave_requested.emit())
	v.add_child(UiKit.spacer(6))
	v.add_child(again)
	v.add_child(leave)
	_over.modulate.a = 0.0
	var tw := create_tween()
	tw.tween_interval(0.55)
	tw.tween_property(_over, "modulate:a", 1.0, 0.5)


func close_gameover() -> void:
	if _over:
		_over.queue_free()
		_over = null
