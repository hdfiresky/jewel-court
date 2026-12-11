"""Build one game-ready character from Skyrim parts, with several actions, in Blender.

Run inside Blender:

    blender -b --factory-startup -P tools/skyrim/build_actor.py -- tools/skyrim/cast/red_sword.json

The spec is a JSON object:

    {
      "name": "red_sword",
      "parts": [ {"nif": "meshes/..."} , ...],
      "weapons": [ {"nif": "...", "bone": "WEAPON"} ],
      "clips": [ {"name": "idle", "hkx": "meshes/.../mt_idle.hkx", "frames": 48, "loop": true} ],
      "skin_tint": [1.0, 0.9, 0.85],
      "render": {"res": [480, 640]}
    }

Outputs `tools/skyrim/out/<name>/<name>.glb` plus `poster.png` and `report.json`.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import bpy
from mathutils import Euler, Matrix, Vector

from skyrim_toolkit import anim as animmod
from skyrim_toolkit import rig as rigmod
from skyrim_toolkit import scene as scenemod

ASSETS = HERE / "assets"
OUT = HERE / "out"
SKELETON_NIF = "meshes/actors/character/character assets/skeleton.nif"
SKELETON_HKX = "meshes/actors/character/character assets/skeleton.hkx"

# body bones that must survive even without weights: the animation carries them and the
# game reads the pelvis height for ground contact
KEEP_ALWAYS = {"NPC Root [Root]", "NPC Root", "NPC Pelvis [Pelvis]", "NPC Pelvis",
               "NPC Spine [Spine]", "NPC Spine1 [Spine1]", "NPC Spine2 [Spine2]",
               "NPC Neck [Neck]", "NPC Head [Head]", "WEAPON", "SHIELD", "NPC COM [COM ]"}


def log(*args):
    print("[build]", *args, flush=True)


def load_spec(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def import_body(spec, master):
    meshes = []
    for part in spec["parts"]:
        path = ASSETS / part["nif"]
        if not path.exists():
            log("MISSING PART", path)
            continue
        found, leftovers = rigmod.import_meshes(path)
        rigmod.drop(leftovers)
        if not found:
            log("NO MESH", path)
            continue
        rigmod.bind(found, master, part.get("name") or path.stem)
        meshes.append((part.get("name") or path.stem, found))
        log("part", part.get("name") or path.stem, len(found), "mesh(es)")
    return meshes


def attach_weapon(entry, master):
    """Import a weapon NIF and weight it 100% to one bone.

    Bone parenting survives in Blender but its parent-inverse does not survive the glTF
    round trip, so the gear ends up parked at the bind pose in Godot. A single-bone skin
    is export-safe: the vertices sit in the bone's rest frame and follow the animation.
    """
    path = ASSETS / entry["nif"]
    if not path.exists():
        log("MISSING WEAPON", path)
        return []
    found, leftovers = rigmod.import_meshes(path)
    rigmod.drop(leftovers)
    bone = entry.get("bone", "WEAPON")
    if bone not in master.data.bones:
        candidates = [b.name for b in master.data.bones if bone.lower() in b.name.lower()]
        bone = candidates[0] if candidates else "WEAPON"
    for mesh in found:
        for mod in list(mesh.modifiers):
            mesh.modifiers.remove(mod)
        for group in list(mesh.vertex_groups):
            mesh.vertex_groups.remove(group)
    original = {mesh: mesh.matrix_world.copy() for mesh in found}
    # the bone's rest frame, in armature space: the NIF's attach node is authored for it
    rest = master.matrix_world @ master.data.bones[bone].matrix_local
    rot = entry.get("rotate_deg") or [0, 0, 0]
    adjust = Euler(tuple(math.radians(a) for a in rot), 'XYZ').to_matrix().to_4x4()
    if entry.get("offset"):
        adjust = Matrix.Translation(Vector(entry["offset"])) @ adjust
    for mesh in found:
        mesh.parent = None
        mesh.matrix_world = rest @ original[mesh] @ adjust
        bpy.context.view_layer.update()
        group = mesh.vertex_groups.new(name=bone)
        group.add(list(range(len(mesh.data.vertices))), 1.0, 'REPLACE')
        mesh.modifiers.new("Armature", "ARMATURE").object = master
        log("weapon", path.name, "->", bone, "verts", len(mesh.data.vertices),
            "world", tuple(round(v, 1) for v in mesh.matrix_world.translation))
    return found


def fix_orphans(master):
    """The five CME bones are parentless in the 3BA body; parent them to the pelvis."""
    fixed = []
    if not master.data.pose_position == 'POSE':
        master.data.pose_position = 'POSE'
    bpy.context.view_layer.objects.active = master
    bpy.ops.object.mode_set(mode='EDIT')
    pelvis = master.data.edit_bones.get("NPC Pelvis")
    if pelvis is not None:
        for bone in master.data.edit_bones:
            if bone.parent is None and bone.name != "NPC Root":
                bone.parent = pelvis
                fixed.append(bone.name)
    bpy.ops.object.mode_set(mode='OBJECT')
    log("parented orphan bones", fixed)


def hide_inner_shell(objects):
    """Hide helper meshes: the CBBE shell inside 3BA, scabbards and blood overlays.

    The body NIF names its meshes FemaleUnderwear (the worn underwear shell) and
    FemaleUnderwearBody (the actual body). Matching the word "underwear" alone hid
    both, deleting the whole body: sleeveless outfits then showed holes at the upper
    arms and thighs, while fully armoured fighters looked intact.
    """
    hidden = []
    for obj in objects:
        low = obj.name.lower()
        shell = "underwear" in low and "body" not in low
        if any(k in low for k in ("cbbe", "scabbard", "scb", "blood")) or shell:
            obj.hide_render = True
            obj.hide_viewport = True
            hidden.append(obj.name)
    log("hidden helpers", hidden)
    return hidden


def hide_mesh(objects):
    """Compatibility alias; the keyword filter lives in hide_inner_shell."""
    return hide_inner_shell(objects)


def face_fix(master):
    try:
        rigmod.fix_face_material("FemaleHead.Mat", "femalehead.dds", "femalebody_1.dds",
                                 gain=1.75)
    except Exception as exc:
        log("face fix skipped", exc)


def bake_clip(master, clip, skeleton):
    hkx = ASSETS / clip["hkx"]
    if not hkx.exists():
        log("MISSING CLIP", hkx)
        return None
    name = clip["name"]
    action = animmod.animate(
        master, hkx, ASSETS / SKELETON_HKX,
        frames=clip.get("frames"),
        fps=int(clip.get("fps", 24)),
        cycles=int(clip.get("cycles", 1)),
        name=name,
        speed=float(clip.get("speed", 1.0)),
        src_range=clip.get("source_frames"))
    if clip.get("in_place", True):
        for fc in animmod.action_fcurves(action):
            if ('pose.bones' in fc.data_path and fc.data_path.endswith('.location')
                    and ('"NPC Root"' in fc.data_path
                         or '"NPC Root [Root]"' in fc.data_path)):
                for kp in fc.keyframe_points:
                    kp.co[1] = 0.0
                    kp.handle_left[1] = 0.0
                    kp.handle_right[1] = 0.0
    loop = animmod.loop_error(master, action) if clip.get("loop") else None
    log("clip", name, "frames", tuple(round(v, 1) for v in action.frame_range),
        "loop_error", loop)
    return action


def used_bones(master, meshes, actions):
    keep = set()
    for mesh in meshes:
        keep.update(g.name for g in mesh.vertex_groups)
    for action in actions:
        if action is None:
            continue
        for fc in animmod.action_fcurves(action):
            if 'pose.bones' in fc.data_path:
                keep.add(fc.data_path.split('"')[1])
    keep |= {b.name for b in master.data.bones if b.name in KEEP_ALWAYS}
    # keep every ancestor of a kept bone
    changed = True
    while changed:
        changed = False
        for bone in master.data.bones:
            if bone.name in keep and bone.parent and bone.parent.name not in keep:
                keep.add(bone.parent.name)
                changed = True
    return keep


def strip_bones(master, keep):
    before = len(master.data.bones)
    bpy.context.view_layer.objects.active = master
    bpy.ops.object.mode_set(mode='EDIT')
    remove = [b for b in master.data.edit_bones if b.name not in keep]
    for bone in remove:
        master.data.edit_bones.remove(bone)
    bpy.ops.object.mode_set(mode='OBJECT')
    log("bones", before, "->", len(master.data.bones))


def fix_bad_images():
    """Blender cannot decode a few vanilla DDS headers (the mouth maps). Pillow can, so
    convert those to PNG once and reload; otherwise the face gets a white patch."""
    from PIL import Image
    fixed = []
    for img in bpy.data.images:
        if img.size[0] != 0 or not img.filepath:
            continue
        src = Path(bpy.path.abspath(img.filepath))
        if not src.exists() or src.suffix.lower() != ".dds":
            continue
        dst = src.with_suffix(".png")
        try:
            if not dst.exists():
                Image.open(src).convert("RGBA").save(dst)
            img.filepath = str(dst)
            img.reload()
            fixed.append(src.name)
        except Exception as exc:
            log("texture fix failed", src.name, exc)
    if fixed:
        log("converted textures", fixed)


def simplify_materials(spec):
    """Drop non-albedo maps and cap texture size: the pawns are ~40 px tall on screen."""
    tint = spec.get("skin_tint") or [1.0, 1.0, 1.0]
    skin_terms = ("femalebody", "femalehands", "femalehead", "malebody", "malehands")
    size = int(spec.get("texture_size", 256))
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        base_link = bsdf.inputs["Base Color"].links
        keep_images = set()
        if base_link:
            node = base_link[0].from_node
            while node is not None and node.type != "TEX_IMAGE":
                upstream = [l.from_node for inp in node.inputs for l in inp.links]
                node = upstream[0] if upstream else None
            if node is not None:
                keep_images.add(node.image.name if node.image else None)
        # detach every other image node (normal/spec maps cost MBs and cannot be seen)
        for node in list(mat.node_tree.nodes):
            if node.type == "TEX_IMAGE" and (node.image is None
                                             or node.image.name not in keep_images):
                mat.node_tree.nodes.remove(node)
        # normal/roughness maps often live inside the NIF shader group, where removing
        # the node does nothing; cut the links so the exporter stops packing them
        for socket in ("Normal", "Roughness", "Metallic", "Specular IOR Level"):
            inp = bsdf.inputs.get(socket)
            if inp:
                for link in list(inp.links):
                    mat.node_tree.links.remove(link)
        low = mat.name.lower()
        if any(t in low for t in skin_terms):
            bsdf.inputs["Base Color"].default_value = (tint[0], tint[1], tint[2], 1.0)
            if base_link:
                # multiply texture by the tint through a Mix node
                tex = mat.node_tree.nodes.new("ShaderNodeMix")
                tex.data_type = 'RGBA'
                tex.blend_type = 'MULTIPLY'
                tex.inputs["Factor"].default_value = 1.0
                tex.inputs[7].default_value = (*tint, 1.0)
                mat.node_tree.links.new(base_link[0].from_socket, tex.inputs[6])
                mat.node_tree.links.new(tex.outputs[2], bsdf.inputs["Base Color"])
        # hair and cloth are cut out, not blended, at this scale
        if "hair" in low:
            mat.surface_render_method = 'DITHERED'
    scaled = 0
    for img in bpy.data.images:
        if img.type != 'IMAGE' or img.size[0] == 0:
            continue
        if img.size[0] > size or img.size[1] > size:
            img.scale(min(size, img.size[0]), min(size, img.size[1]))
            scaled += 1
    log("textures capped at", size, "scaled", scaled)


def join_meshes(meshes):
    bpy.ops.object.select_all(action='DESELECT')
    for mesh in meshes:
        mesh.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    # body parts carry a +character-height object offset from the NIF; bake it into the
    # vertices so the joined object sits at the origin and the pose is in world space
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(meshes) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = "Character"
    log("joined", len(meshes), "meshes ->", len(joined.data.vertices), "verts",
        len(joined.data.materials), "materials")
    return joined


def export_glb(path, master):
    for obj in bpy.data.objects:
        obj.select_set(obj.type in {"ARMATURE", "MESH"} and not obj.hide_render)
    bpy.context.view_layer.objects.active = master
    kwargs = dict(filepath=str(path), export_format='GLB', use_selection=True,
                  export_animations=True, export_skins=True, export_yup=True,
                  export_apply=False)
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    for key, value in (("export_animation_mode", 'ACTIONS'),
                       ("export_anim_single_armature", True),
                       ("export_optimize_animation_size", True),
                       ("export_optimize_animation_keep_anim_armature", True),
                       ("export_bake_animation", False),
                       ("export_nla_strips", False),
                       ("export_image_format", 'WEBP'),
                       ("export_image_quality", 82)):
        if key in props:
            kwargs[key] = value
    bpy.ops.export_scene.gltf(**kwargs)
    log("GLB", path, round(path.stat().st_size / 1e6, 2), "MB")


def render_poster(name, meshes, spec):
    render = spec.get("render") or {}
    res = tuple(render.get("res", (480, 640)))
    scenemod.setup(meshes, res=res, view=render.get("view", 315), elevation=0.15,
                   aim=0.02, light="soft")
    path = OUT / name
    path.mkdir(parents=True, exist_ok=True)
    scenemod.render_still(path / "poster.png")
    log("poster", path / "poster.png")


def remove_fcurve(action, fc):
    """Blender 5 keeps curves in layer/strip/channelbags."""
    try:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    if fc in list(bag.fcurves):
                        bag.fcurves.remove(fc)
                        return True
    except Exception:
        pass
    try:
        action.fcurves.remove(fc)
        return True
    except Exception:
        return False


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        log("usage: build_actor.py -- cast/<name>.json")
        return 2
    spec_path = Path(args[0]).resolve()
    spec = load_spec(spec_path)
    name = spec["name"]
    out = OUT / name
    out.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    rigmod.enable_pynifly(ASSETS)
    bpy.context.scene.render.fps = 24

    master = rigmod.build_rig(ASSETS / SKELETON_NIF, name="RIG")
    # skeleton.nif ships the character-bumper collision shapes as mesh objects; they are
    # collision data, not art, and would export as bright white hulls around the feet
    for obj in [o for o in bpy.data.objects if o.type != "ARMATURE"]:
        bpy.data.objects.remove(obj, do_unlink=True)
    parts = import_body(spec, master)
    body_meshes = [m for _, group in parts for m in group]

    weapons = []
    for entry in spec.get("weapons", []):
        weapons.extend(attach_weapon(entry, master))

    hide_inner_shell(body_meshes + weapons)
    body_meshes = [m for m in body_meshes if not m.hide_render]
    weapons = [m for m in weapons if not m.hide_render]
    weapon_names = [w.name for w in weapons]

    face_fix(master)
    fix_orphans(master)

    skeleton = animmod.read_skeleton(ASSETS / SKELETON_HKX)
    actions = []
    for clip in spec["clips"]:
        bpy.context.scene.frame_start = 1
        actions.append(bake_clip(master, clip, skeleton))
    actions = [a for a in actions if a is not None]

    keep = used_bones(master, body_meshes, actions)
    strip_bones(master, keep)

    # drop fcurves of bones that no longer exist
    for action in actions:
        for fc in list(animmod.action_fcurves(action)):
            if 'pose.bones' in fc.data_path:
                bone = fc.data_path.split('"')[1]
                if bone not in master.data.bones:
                    remove_fcurve(action, fc)

    fix_bad_images()
    simplify_materials(spec)
    joined = join_meshes(body_meshes + weapons)

    # rest on the floor at the origin
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    lo, hi = rigmod.bounds([joined])
    log("bounds", tuple(round(v, 2) for v in lo), tuple(round(v, 2) for v in hi))

    glb = out / f"{name}.glb"
    # the NIF importer leaves collision hulls (bhk*) in the scene for every file it
    # touches; the export takes every visible mesh, so keep only the character
    keep = {joined}
    for obj in list(bpy.data.objects):
        if obj.type in {"MESH", "EMPTY", "CAMERA", "LIGHT"} and obj not in keep:
            bpy.data.objects.remove(obj, do_unlink=True)
    export_glb(glb, master)
    report = {"name": name, "glb": str(glb), "bytes": glb.stat().st_size,
              "meshes": 1, "verts": len(joined.data.vertices),
              "bones": len(master.data.bones),
              "materials": len(joined.data.materials),
              "weapons": weapon_names,
              "animations": [a.name for a in actions],
              "bounds": [[round(v, 2) for v in lo], [round(v, 2) for v in hi]]}
    try:
        report["glb_summary"] = scenemod.glb_summary(glb)
    except Exception as exc:
        report["glb_summary"] = str(exc)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / f"{name}.blend"))
    if spec.get("render", {}).get("poster", True):
        render_poster(name, [joined], spec)
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    log("REPORT", out / "report.json")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []))
