class_name MenuScreen
extends Control

signal start_requested(humans: int, seats: Array)
signal help_requested

var humans := 1
## Which house each human seat plays, in seat order: [0] Emerald, [1] Ruby, ...
var seats: Array[int] = [0, 1, 2, 3]
var _muted := false
var _human_buttons: Array[Button] = []
var _seat_buttons: Array[Button] = []
var _helper: Label
var _content: VBoxContainer
var _sound_btn: Button
var _title: Label


func _ready() -> void:
	set_anchors_preset(Control.PRESET_TOP_LEFT)
	size = get_viewport_rect().size
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build_gradient()
	_build_content()
	_build_sound()
	_build_footer()
	visible = false


func _build_gradient() -> void:
	var grad := Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.46, 0.86])
	grad.colors = PackedColorArray([
		Color(0.012, 0.018, 0.024, 0.96),
		Color(0.012, 0.018, 0.024, 0.84),
		Color(0.012, 0.018, 0.024, 0.0),
	])
	var tex := GradientTexture2D.new()
	tex.gradient = grad
	tex.fill = GradientTexture2D.FILL_LINEAR
	tex.fill_from = Vector2(0, 0.5)
	tex.fill_to = Vector2(1, 0.5)
	tex.width = 512
	tex.height = 8
	var tr := TextureRect.new()
	tr.texture = tex
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_SCALE
	tr.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	tr.offset_right = 1240
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(tr)
	# a low gradient at the foot of the screen for the footer line
	var foot := ColorRect.new()
	foot.color = Color(0.01, 0.016, 0.021, 0.55)
	foot.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	foot.offset_top = -120
	foot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(foot)


func _build_content() -> void:
	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	margin.offset_right = 920
	margin.add_theme_constant_override("margin_left", 108)
	margin.add_theme_constant_override("margin_right", 20)
	margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(margin)
	var center := CenterContainer.new()
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	margin.add_child(center)
	_content = VBoxContainer.new()
	_content.custom_minimum_size = Vector2(660, 0)
	_content.add_theme_constant_override("separation", 0)
	_content.mouse_filter = Control.MOUSE_FILTER_IGNORE
	center.add_child(_content)

	var over := UiKit.label("L U D O   ·   A   S T O R Y   I N   T H R E E   D I M E N S I O N S",
		UiKit.sans(), 10, Color(UiKit.GOLD, 0.9))
	_content.add_child(over)
	_content.add_child(UiKit.spacer(10))
	_title = UiKit.label("JEWEL COURT", UiKit.spaced(UiKit.serif(), 1.5), 88, UiKit.TEXT)
	_title.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.55))
	_title.add_theme_constant_override("shadow_offset_x", 0)
	_title.add_theme_constant_override("shadow_offset_y", 4)
	_content.add_child(_title)
	var ludo := UiKit.label("L U D O", UiKit.spaced(UiKit.sans_bold(), 10.0), 13, Color(UiKit.GOLD, 0.92))
	_content.add_child(ludo)
	_content.add_child(UiKit.spacer(16))
	var copy := UiKit.label("Four houses. One heartstone. Roll well.", UiKit.sans(), 20, Color(UiKit.TEXT, 0.9))
	_content.add_child(copy)
	_content.add_child(UiKit.spacer(22))
	_content.add_child(UiKit.gold_rule(420))
	_content.add_child(UiKit.spacer(26))

	var rowlabel := UiKit.label("P L A Y E R S", UiKit.spaced(UiKit.sans_bold(), 2.6), 10, Color(UiKit.GOLD, 0.82))
	_content.add_child(rowlabel)
	_content.add_child(UiKit.spacer(9))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_content.add_child(row)
	for i in 4:
		var b := Button.new()
		b.text = str(i + 1)
		b.custom_minimum_size = Vector2(52, 44)
		b.focus_mode = Control.FOCUS_NONE
		b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		b.add_theme_font_override("font", UiKit.sans_bold())
		b.add_theme_font_size_override("font_size", 19)
		b.pressed.connect(_on_humans.bind(i + 1))
		row.add_child(b)
		_human_buttons.append(b)
	_helper = UiKit.label("", UiKit.sans(), 13, UiKit.MUTED)
	_content.add_child(UiKit.spacer(8))
	_content.add_child(_helper)
	_content.add_child(UiKit.spacer(18))

	var seat_label := UiKit.label("H O U S E S", UiKit.spaced(UiKit.sans_bold(), 2.6), 10,
		Color(UiKit.GOLD, 0.82))
	_content.add_child(seat_label)
	_content.add_child(UiKit.spacer(9))
	var seats_row := HBoxContainer.new()
	seats_row.add_theme_constant_override("separation", 8)
	seats_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_content.add_child(seats_row)
	for i in 4:
		var b := Button.new()
		b.focus_mode = Control.FOCUS_NONE
		b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		b.add_theme_font_override("font", UiKit.sans_bold())
		b.add_theme_font_size_override("font_size", 13)
		b.custom_minimum_size = Vector2(150, 42)
		b.pressed.connect(_on_seat.bind(i))
		seats_row.add_child(b)
		_seat_buttons.append(b)
	_content.add_child(UiKit.spacer(22))

	var play := UiKit.button_primary("TAKE THE COURT", 360, 64)
	play.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	play.pressed.connect(_on_play)
	_content.add_child(play)
	_content.add_child(UiKit.spacer(10))
	var help := UiKit.button_ghost("HOW TO PLAY", 360, 48)
	help.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	help.pressed.connect(func() -> void: help_requested.emit())
	_content.add_child(help)
	_select_humans(1)


func _build_sound() -> void:
	_sound_btn = UiKit.icon_button("icon_sound_on")
	_sound_btn.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_sound_btn.offset_left = -88
	_sound_btn.offset_top = 36
	_sound_btn.offset_right = -44
	_sound_btn.offset_bottom = 80
	_sound_btn.pressed.connect(_on_sound)
	add_child(_sound_btn)


func _build_footer() -> void:
	var foot := UiKit.label("FORGED IN BLENDER   ·   SCORED IN CODE   ·   BUILT IN GODOT",
		UiKit.sans(), 9, Color(UiKit.MUTED, 0.75))
	foot.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	foot.offset_left = 108
	foot.offset_top = -54
	foot.offset_bottom = -30
	foot.add_theme_constant_override("line_spacing", 2)
	add_child(foot)


func _on_humans(n: int) -> void:
	_select_humans(n)
	Sound.play("ui", 1.0, -12.0)


func _select_humans(n: int) -> void:
	humans = n
	for i in 4:
		var b := _human_buttons[i]
		var on := i + 1 == n
		b.add_theme_stylebox_override("normal", _pill(on))
		b.add_theme_stylebox_override("hover", _pill(on, true))
		b.add_theme_stylebox_override("pressed", _pill(true))
		b.add_theme_color_override("font_color", UiKit.INK if on else UiKit.TEXT)
		b.add_theme_color_override("font_hover_color", UiKit.INK if on else UiKit.GOLD_HI)
	var lines := {
		1: "Solo — three rivals will answer.",
		2: "Two houses, two rivals.",
		3: "Three houses against one rival.",
		4: "Pass the device — four thrones, no rivals.",
	}
	_helper.text = lines.get(n, "")
	_refresh_seats()


## One chip per human seat: its number and the house it plays. Tapping cycles that
## seat to the next house, swapping with whoever held it.
func _refresh_seats() -> void:
	for i in 4:
		var b := _seat_buttons[i]
		b.visible = i < humans
		if not b.visible:
			continue
		var house: Dictionary = LudoLayout.HOUSES[seats[i]]
		b.text = "%d  %s" % [i + 1, house["name"].to_upper()]
		b.add_theme_stylebox_override("normal", _pill(true))
		b.add_theme_stylebox_override("hover", _pill(true, true))
		b.add_theme_stylebox_override("pressed", _pill(true))
		b.add_theme_color_override("font_color", UiKit.INK)
		b.add_theme_color_override("font_hover_color", UiKit.INK)
		b.add_theme_icon_override("icon", _gem_icon(Color(house["color"])))


## A small cut gem, so a chip reads as a house rather than a colour swatch.
func _gem_icon(color: Color) -> Texture2D:
	var img := Image.create(12, 12, false, Image.FORMAT_RGBA8)
	for y in 12:
		for x in 12:
			if absf(x - 5.5) + absf(y - 5.5) <= 6.0:
				var shade := color.lightened(0.25) if y < 5 else color.darkened(0.18)
				img.set_pixel(x, y, shade)
	return ImageTexture.create_from_image(img)


func _on_seat(i: int) -> void:
	var want: int = (seats[i] + 1) % 4
	for j in humans:
		if j != i and seats[j] == want:
			# whoever held that house takes this seat's old one
			seats[j] = seats[i]
			break
	seats[i] = want
	_refresh_seats()
	Sound.play("ui", 1.0, -12.0)


func _pill(active: bool, hover := false) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.corner_radius_top_left = 8
	s.corner_radius_top_right = 8
	s.corner_radius_bottom_left = 8
	s.corner_radius_bottom_right = 8
	s.border_width_left = 1
	s.border_width_right = 1
	s.border_width_top = 1
	s.border_width_bottom = 1
	if active:
		s.bg_color = Color("#cfa657") if not hover else Color("#ecd190")
		s.border_color = Color(0, 0, 0, 0)
	else:
		s.bg_color = Color(0.07, 0.09, 0.1, 0.7)
		s.border_color = Color(0.85, 0.7, 0.41, 0.25 if not hover else 0.55)
	return s


func _on_play() -> void:
	Sound.play("ui")
	start_requested.emit(humans, seats.slice(0, humans))


func _on_sound() -> void:
	_muted = not _muted
	set_muted(_muted)
	Sound.set_muted(_muted)


func set_muted(v: bool) -> void:
	_muted = v
	for child in _sound_btn.get_children():
		if child is TextureRect:
			child.texture = UiKit.icon("icon_sound_off" if v else "icon_sound_on")


func open() -> void:
	visible = true
	modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 1.0, 0.45)


func close() -> void:
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 0.0, 0.3)
	await tw.finished
	visible = false
