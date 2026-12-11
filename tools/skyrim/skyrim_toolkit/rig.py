"""Blender: import NIF parts and put them on a single armature.

Every Skyrim body/outfit/head NIF arrives with its own armature rebuilt from its own
bone list. They are all skinned to the same bone names in game, so the honest thing to
do is import each part, throw its armature away, and add an Armature modifier that
points at one master rig (normally the full XP32 `skeleton.nif`). Vertex groups then
line up by name.

Vertex groups that do not exist on the rig are reported, not deleted: those are
BodySlide slider markers (`SBP_*`) and a few 3BA-only bones, and their vertices simply
stay rigid.
"""
import bpy
from mathutils import Vector


def enable_pynifly(texture_root=None):
    try:
        bpy.ops.preferences.addon_enable(module="io_scene_nifly")
    except Exception:
        pass
    if texture_root:
        prefs = bpy.context.preferences.addons["io_scene_nifly"].preferences
        prefs.sky_texture_path_1 = str(texture_root) + ("" if str(texture_root).endswith("\\") else "\\")
    return "io_scene_nifly" in bpy.context.preferences.addons


def import_nif(path):
    """Import a NIF and return the objects it created."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.pynifly(filepath=str(path))
    return [o for o in bpy.data.objects if o not in before]


def drop(objects):
    for obj in objects:
        try:
            bpy.data.objects.remove(obj, do_unlink=True)
        except Exception:
            pass


def build_rig(nif_path, name="RIG"):
    """Import a skeleton NIF and keep only its armature."""
    new = import_nif(nif_path)
    rig = next((o for o in new if o.type == "ARMATURE"), None)
    if rig is None:
        raise RuntimeError(f"no armature in {nif_path}")
    rig.name = name
    drop([o for o in new if o is not rig])
    print(f"RIG {name}: {len(rig.data.bones)} bones")
    return rig


def import_meshes(nif_path):
    """Import a NIF's mesh objects (skinning helpers/BHK bodies excluded)."""
    new = import_nif(nif_path)
    meshes = [o for o in new if o.type == "MESH"
              and not o.name.lower().startswith(("bhk", "bsbound", "bsx"))
              and len(o.data.vertices) >= 1]
    others = [o for o in new if o.type in {"ARMATURE", "EMPTY"}]
    return meshes, others


def bind(meshes, rig, label=""):
    """Replace each part's armature with the shared rig; report unsupported groups."""
    rig_bones = {b.name for b in rig.data.bones}
    report = []
    for mesh in meshes:
        missing = [g.name for g in mesh.vertex_groups if g.name not in rig_bones]
        for mod in [m for m in mesh.modifiers if m.type == "ARMATURE"]:
            mesh.modifiers.remove(mod)
        world = mesh.matrix_world.copy()
        mesh.parent = None
        mesh.matrix_world = world
        mesh.modifiers.new("Armature", "ARMATURE").object = rig
        report.append({"part": label, "mesh": mesh.name,
                       "verts": len(mesh.data.vertices),
                       "unsupported_groups": missing})
        if missing:
            print(f"  [{label}] {mesh.name}: {len(missing)} groups not on the rig "
                  f"e.g. {missing[:4]}")
    return report


def bounds(objects):
    pts = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def materials_without_images():
    """Materials that ended up with no image texture (the classic silent import failure)."""
    bad = []
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        images = [n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
        if not images:
            bad.append(mat.name)
    return bad


def fix_face_material(head_material="FemaleHead.Mat", head_image="femalehead.dds",
                      body_image="femalebody_1.dds", gain=1.7, suffix=""):
    """Rebuild the head shader as plain skin.

    Skyrim's face shader expects the face tint and subsurface masks the plugin supplies
    at runtime, so imported on its own the head renders much darker and redder than the
    neck. Match the head diffuse to the body texture's mean brightness instead.

    `suffix` selects the duplicate datablocks a second actor in the same scene gets
    (`femalehead.dds.001`), so each actor's head is matched to its own body.
    """
    mat = bpy.data.materials.get(head_material)

    def image(name):
        return bpy.data.images.get(name + suffix) or bpy.data.images.get(name)

    head, body = image(head_image), image(body_image)
    if not (mat and head and body):
        print("FACE: skipped, missing", [n for n, v in
                                         ((head_material, mat), (head_image, head),
                                          (body_image, body)) if not v])
        return None

    def mean(img):
        px = img.pixels[:]
        total = [0.0, 0.0, 0.0]
        count = 0
        for i in range(0, len(px) // 4, 37):
            o = i * 4
            if px[o + 3] < 0.5:
                continue
            total[0] += px[o]
            total[1] += px[o + 1]
            total[2] += px[o + 2]
            count += 1
        count = max(count, 1)
        return [max(c / count, 1e-3) for c in total]

    hm, bm = mean(head), mean(body)
    scale = [min(max(b / h * gain, 0.5), 3.2) for b, h in zip(bm, hm)]
    node_tree = mat.node_tree
    node_tree.nodes.clear()
    out = node_tree.nodes.new("ShaderNodeOutputMaterial")
    bsdf = node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    tex = node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = head
    uvn = node_tree.nodes.new("ShaderNodeTexCoord")
    mul = node_tree.nodes.new("ShaderNodeMix")
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs["Factor"].default_value = 1.0
    mul.inputs[7].default_value = (*scale, 1.0)
    node_tree.links.new(uvn.outputs["UV"], tex.inputs["Vector"])
    node_tree.links.new(tex.outputs["Color"], mul.inputs[6])
    node_tree.links.new(mul.outputs[2], bsdf.inputs["Base Color"])
    node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Roughness"].default_value = 0.6
    bsdf.inputs["Subsurface Weight"].default_value = 0.04
    bsdf.inputs["Subsurface Radius"].default_value = (0.9, 0.4, 0.25)
    for name, value in (("Specular IOR Level", 0.3), ("IOR", 1.42)):
        if name in bsdf.inputs:
            bsdf.inputs[name].default_value = value
    print("FACE gain", [round(s, 2) for s in scale])
    return scale
