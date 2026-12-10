extends SceneTree
## Rasterises the project icon so the exporters have PNG/ICO art.
##   godot --headless --path . --script res://tools/make_icons.gd

const OUT := "res://assets/icons"


func _init() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var tex: Texture2D = load("res://icon.svg")
	var img: Image = tex.get_image()
	img.convert(Image.FORMAT_RGBA8)
	img.resize(512, 512, Image.INTERPOLATE_LANCZOS)
	img.save_png(ProjectSettings.globalize_path(OUT + "/icon_512.png"))
	print("icon_512 ", img.get_size())
	quit()
