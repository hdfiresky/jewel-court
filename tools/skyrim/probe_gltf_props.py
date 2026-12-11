import bpy

props = bpy.ops.export_scene.gltf.get_rna_type().properties
for key in ("export_image_format", "export_image_quality", "export_image_webp_fallback",
            "export_keep_originals", "export_image_add_webp"):
    p = props.get(key)
    if p is None:
        print("MISSING", key)
        continue
    items = [i.identifier for i in p.enum_items] if p.type == 'ENUM' else None
    print(key, p.type, getattr(p, "default", None), items)
