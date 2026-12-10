class_name UiKit
extends RefCounted
## Visual language: dark glass, brushed gold, warm ivory type.

const GOLD := Color("#d9b268")
const GOLD_HI := Color("#f6e3b4")
const GOLD_DIM := Color("#8d7242")
const GOLD_FAINT := Color(0.85, 0.7, 0.41, 0.22)
const TEXT := Color("#f1e8d6")
const MUTED := Color("#98a3aa")
const BG := Color("#070d11")
const PANEL := Color(0.043, 0.058, 0.068, 0.90)
const PANEL_SOFT := Color(0.05, 0.068, 0.078, 0.72)
const INK := Color("#060a0c")


static func serif() -> Font:
	return load("res://assets/fonts/Marcellus-Regular.ttf")


static func sans() -> Font:
	return load("res://assets/fonts/Barlow-Regular.ttf")


static func sans_bold() -> Font:
	return load("res://assets/fonts/Barlow-SemiBold.ttf")


static func spaced(font: Font, px: float) -> FontVariation:
	var v := FontVariation.new()
	v.base_font = font
	v.spacing_glyph = int(px)
	return v


static func panel(bg := PANEL, radius := 16, border := GOLD_FAINT) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.corner_radius_top_left = radius
	s.corner_radius_top_right = radius
	s.corner_radius_bottom_left = radius
	s.corner_radius_bottom_right = radius
	s.border_width_left = 1
	s.border_width_right = 1
	s.border_width_top = 1
	s.border_width_bottom = 1
	s.border_color = border
	s.shadow_color = Color(0, 0, 0, 0.45)
	s.shadow_size = 14
	s.shadow_offset = Vector2(0, 6)
	s.anti_aliasing = true
	s.content_margin_left = 22
	s.content_margin_right = 22
	s.content_margin_top = 16
	s.content_margin_bottom = 16
	return s


static func flat(bg: Color, radius := 10, border := Color.TRANSPARENT, border_w := 1) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.corner_radius_top_left = radius
	s.corner_radius_top_right = radius
	s.corner_radius_bottom_left = radius
	s.corner_radius_bottom_right = radius
	s.border_width_left = border_w
	s.border_width_right = border_w
	s.border_width_top = border_w
	s.border_width_bottom = border_w
	s.border_color = border
	s.anti_aliasing = true
	return s


static func button_primary(text: String, min_w := 300.0, min_h := 62.0) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(min_w, min_h)
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_font_override("font", spaced(sans_bold(), 2.4))
	b.add_theme_font_size_override("font_size", 18)
	b.add_theme_color_override("font_color", INK)
	b.add_theme_color_override("font_hover_color", INK)
	b.add_theme_color_override("font_pressed_color", INK)
	b.add_theme_color_override("font_disabled_color", Color(0.06, 0.08, 0.09, 0.55))
	var normal := flat(Color("#cfa657"), 8, Color(0, 0, 0, 0), 0)
	normal.content_margin_top = 12
	normal.content_margin_bottom = 12
	var hover := normal.duplicate()
	hover.bg_color = Color("#ecd190")
	var press := normal.duplicate()
	press.bg_color = Color("#a8853f")
	var dis := normal.duplicate()
	dis.bg_color = Color(0.28, 0.26, 0.21, 0.6)
	b.add_theme_stylebox_override("normal", normal)
	b.add_theme_stylebox_override("hover", hover)
	b.add_theme_stylebox_override("pressed", press)
	b.add_theme_stylebox_override("disabled", dis)
	return b


static func button_ghost(text: String, min_w := 220.0, min_h := 50.0) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(min_w, min_h)
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_font_override("font", spaced(sans(), 1.8))
	b.add_theme_font_size_override("font_size", 16)
	b.add_theme_color_override("font_color", TEXT)
	b.add_theme_color_override("font_hover_color", GOLD_HI)
	b.add_theme_color_override("font_pressed_color", GOLD)
	b.add_theme_color_override("font_disabled_color", Color(TEXT, 0.4))
	var normal := flat(Color(0.09, 0.115, 0.13, 0.55), 8, Color(0.85, 0.7, 0.41, 0.22), 1)
	var hover := normal.duplicate()
	hover.bg_color = Color(0.14, 0.17, 0.19, 0.8)
	hover.border_color = Color(0.85, 0.7, 0.41, 0.55)
	var press := normal.duplicate()
	press.bg_color = Color(0.07, 0.09, 0.1, 0.9)
	b.add_theme_stylebox_override("normal", normal)
	b.add_theme_stylebox_override("hover", hover)
	b.add_theme_stylebox_override("pressed", press)
	b.add_theme_stylebox_override("disabled", normal)
	return b


static func label(text: String, font: Font, size: int, color := TEXT) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", font)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


static func icon(name: String) -> Texture2D:
	return load("res://assets/ui/%s.png" % name)


static func icon_button(name: String, px := 44.0) -> Button:
	var b := Button.new()
	b.custom_minimum_size = Vector2(px, px)
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	var normal := flat(Color(0.06, 0.08, 0.09, 0.66), int(px / 2), Color(0.85, 0.7, 0.41, 0.18), 1)
	var hover := normal.duplicate()
	hover.bg_color = Color(0.12, 0.14, 0.16, 0.9)
	hover.border_color = Color(0.85, 0.7, 0.41, 0.5)
	b.add_theme_stylebox_override("normal", normal)
	b.add_theme_stylebox_override("hover", hover)
	b.add_theme_stylebox_override("pressed", normal)
	var tex := TextureRect.new()
	tex.texture = icon(name)
	tex.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tex.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
	tex.set_anchors_preset(Control.PRESET_FULL_RECT)
	tex.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tex.modulate = Color(0.94, 0.88, 0.74)
	b.add_child(tex)
	return b


static func spacer(px: float) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(px, px)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c


static func gold_rule(width := 220.0) -> Control:
	var r := GoldRule.new()
	r.custom_minimum_size = Vector2(width, 10)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r
