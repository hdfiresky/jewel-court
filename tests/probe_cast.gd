extends SceneTree
## godot --headless --path . --script res://tests/probe_cast.gd

func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var path := "res://assets/cast/red_sword.glb"
	print("exists ", ResourceLoader.exists(path))
	var packed: PackedScene = load(path)
	print("packed ", packed)
	var node: Node3D = packed.instantiate()
	root.add_child(node)
	await process_frame
	await process_frame
	var ap: AnimationPlayer = node.find_child("AnimationPlayer", true, false)
	print("anim player ", ap)
	if ap:
		for name in ap.get_animation_list():
			var anim := ap.get_animation(name)
			print("anim ", name, " len ", snappedf(anim.length, 0.001),
				" loop ", anim.loop_mode)
	var skel: Skeleton3D = node.find_child("Skeleton3D", true, false)
	print("skeleton ", skel, " bones ", skel.get_bone_count() if skel else -1)
	_dump(node, Transform3D.IDENTITY)
	quit()


func _dump(n: Node, xf: Transform3D) -> void:
	var here := xf
	if n is Node3D:
		here = xf * (n as Node3D).transform
	if n is MeshInstance3D and (n as MeshInstance3D).mesh:
		var mi := n as MeshInstance3D
		var box := here * mi.get_aabb()
		print("mesh ", mi.name, " aabb ", box.position, " size ", box.size,
			" skin ", mi.skin != null)
	for c in n.get_children():
		_dump(c, here)
