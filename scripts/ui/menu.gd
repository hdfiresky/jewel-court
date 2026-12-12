class_name MenuScreen
extends Control

signal start_requested(humans: int, seats: Array, rivals: Array)
signal help_requested

## How many thrones are set: two to four houses share the court.
var seat_count := 4
var humans := 1
## The house each seat plays, in seat order: [0] Emerald, [1] Ruby, ...
var seats: Array[int] = [0, 1, 2, 3]
## True where a human holds that seat; the rest are the court's own players.
var human_seats: Array[bool] = [true, false, false, false]
var _muted := false
var _count_buttons: Array[Button] = []
var _seat_buttons: Array[Button] = []
var _role_buttons: Array[Button] = []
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

	var rowlabel := UiKit.label("H O U S E S   I N   P L A Y", UiKit.spaced(UiKit.sans_bold(), 2.6), 10,
		Color(UiKit.GOLD, 0.82))
	_content.add_child(rowlabel)
	_content.add_child(UiKit.spacer(9))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_content.add_child(row)
	for n in [2, 3, 4]:
		var b := Button.new()
		b.text = str(n)
		b.custom_minimum_size = Vector2(52, 44)
		b.focus_mode = Control.FOCUS_NONE
		b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		b.add_theme_font_override("font", UiKit.sans_bold())
		b.pressed.connect(_on_count.bind(n))
		row.add_child(b)
		_count_buttons.append(b)
	_helper = UiKit.label("", UiKit.sans(), 13, UiKit.MUTED)
	_content.add_child(UiKit.spacer(8))
	_content.add_child(_helper)
	_content.add_child(UiKit.spacer(18))

	var seat_label := UiKit.label("S E A T S", UiKit.spaced(UiKit.sans_bold(), 2.6), 10,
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
		b.custom_minimum_size = Vector2(150, 42)
		b.pressed.connect(_on_seat.bind(i))
		seats_row.add_child(b)
		_seat_buttons.append(b)
	# under each throne, who holds it: a person at the table or the court itself
	_content.add_child(UiKit.spacer(6))
	var roles_row := HBoxContainer.new()
	roles_row.add_theme_constant_override("separation", 8)
	roles_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_content.add_child(roles_row)
	for i in 4:
		var b := Button.new()
		b.focus_mode = Control.FOCUS_NONE
		b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		b.add_theme_font_override("font", UiKit.sans_bold())
		b.custom_minimum_size = Vector2(150, 28)
		b.pressed.connect(_on_role.bind(i))
		roles_row.add_child(b)
		_role_buttons.append(b)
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
	_select_count(4)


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


func _on_count(n: int) -> void:
	_select_count(n)
	Sound.play("ui", 1.0, -12.0)


## Set how many thrones are played. A seat that comes back into play takes the
## first house nobody else holds, so no two thrones are ever the same colour.
func _select_count(n: int) -> void:
	seat_count = n
	var used := {}
	for i in seat_count:
		used[seats[i]] = true
	for i in range(seat_count, 4):
		for h in 4:
			if not used.has(h):
				seats[i] = h
				used[h] = true
				break
	if not _any_human():
		human_seats[0] = true
	_refresh()


func _human_count() -> int:
	var n := 0
	for i in seat_count:
		if human_seats[i]:
			n += 1
	return n


func _any_human() -> bool:
	return _human_count() > 0


## One line under the thrones: who is at the table and who answers from the court.
func _describe() -> String:
	const WORDS := ["no", "one", "two", "three", "four"]
	var h := _human_count()
	var r := seat_count - h
	var rivals := "%s rival%s" % [WORDS[r], "" if r == 1 else "s"]
	if r == 0:
		return "Pass the device — %s thrones, no rivals." % WORDS[seat_count]
	if h == 1:
		return "Solo — %s will answer." % rivals
	if h == 2:
		return "Two houses against %s." % rivals
	return "%s houses against %s." % [WORDS[h].capitalize(), rivals]


func _refresh() -> void:
	humans = _human_count()
	for i in 3:
		_paint(_count_buttons[i], i + 2 == seat_count, 19)
	for i in 4:
		var on_seat := i < seat_count
		_seat_buttons[i].visible = on_seat
		_role_buttons[i].visible = on_seat
		if not on_seat:
			continue
		var house: Dictionary = LudoLayout.HOUSES[seats[i]]
		var chip := _seat_buttons[i]
		chip.text = "%d   %s" % [i + 1, house["name"].to_upper()]
		chip.add_theme_icon_override("icon", _gem_icon(Color(house["color"])))
		_paint(chip, true, 13)
		var mine := human_seats[i]
		var role := _role_buttons[i]
		role.text = "Y O U" if mine else "R I V A L"
		_paint(role, mine, 9, not mine)
	_helper.text = _describe()


func _paint(b: Button, on: bool, size: int, dim := false) -> void:
	b.add_theme_stylebox_override("normal", _pill(on))
	b.add_theme_stylebox_override("hover", _pill(on, true))
	b.add_theme_stylebox_override("pressed", _pill(true))
	b.add_theme_font_size_override("font_size", size)
	b.add_theme_color_override("font_color",
		UiKit.INK if on else (UiKit.MUTED if dim else UiKit.TEXT))
	b.add_theme_color_override("font_hover_color", UiKit.INK if on else UiKit.GOLD_HI)


## A small cut gem, so a chip reads as a house rather than a colour swatch.
func _gem_icon(color: Color) -> Texture2D:
	var img := Image.create(12, 12, false, Image.FORMAT_RGBA8)
	for y in 12:
		for x in 12:
			if absf(x - 5.5) + absf(y - 5.5) <= 6.0:
				var shade := color.lightened(0.25) if y < 5 else color.darkened(0.18)
				img.set_pixel(x, y, shade)
	return ImageTexture.create_from_image(img)


## Tapping a throne cycles its house, swapping with whoever held it.
func _on_seat(i: int) -> void:
	var want: int = (seats[i] + 1) % 4
	for j in 4:
		if j != i and seats[j] == want:
			# whoever held that house takes this seat's old one, even a throne
			# that is not currently set
			seats[j] = seats[i]
			break
	seats[i] = want
	_refresh()
	Sound.play("ui", 1.0, -12.0)


## Tapping the role hands the throne to a person or to the court. The last human
## seat stays human: a match nobody can roll is not a match.
func _on_role(i: int) -> void:
	if human_seats[i] and _human_count() <= 1:
		Sound.play("invalid", 1.0, -12.0)
		return
	human_seats[i] = not human_seats[i]
	_refresh()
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
	var mine: Array[int] = []
	var rivals: Array[int] = []
	for i in seat_count:
		if human_seats[i]:
			mine.append(seats[i])
		else:
			rivals.append(seats[i])
	start_requested.emit(mine.size(), mine, rivals)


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
