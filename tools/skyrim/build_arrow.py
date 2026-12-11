"""Build the flying arrow from the game's own steel arrow mesh.

    blender -b --factory-startup -P tools/skyrim/build_arrow.py

The projectile model is normalised so its shaft runs along -Z (tip forward, tail back),
one unit long and centred on the origin: Godot's `look_at` then aims it down the flight
path and the shot code scales it to a fighter's proportions. Textures are cut to the
albedo and capped at 128 px, since an arrow is a few pixels wide on screen.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy
import numpy as np
from mathutils import Vector

from skyrim_toolkit import rig as rigmod

ASSETS = HERE / "assets"
OUT = HERE / "out" / "projectiles"
OUT.mkdir(parents=True, exist_ok=True)
SOURCE = "meshes/weapons/steel/steelarrow.nif"


def log(*args):
    print("[arrow]", *args, flush=True)


def slim(prop, size=128):
    for mat in prop.data.materials:
        if mat is None or not mat.use_nodes:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            base = bsdf.inputs["Base Color"].links
            source = base[0].from_node if base else None
            for node in list(mat.node_tree.nodes):
                if node.type == "TEX_IMAGE" and node is not source:
                    mat.node_tree.nodes.remove(node)
    for img in bpy.data.images:
        if img.type != "IMAGE" or max(img.size) <= size or max(img.size) == 0:
            continue
        scale = size / float(max(img.size))
        img.scale(max(1, int(img.size[0] * scale)), max(1, int(img.size[1] * scale)))


def normalise(prop):
    for mod in list(prop.modifiers):
        prop.modifiers.remove(mod)
    prop.parent = None
    bpy.context.view_layer.objects.active = prop
    prop.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    slim(prop)

    co = np.array([[v.co.x, v.co.y, v.co.z] for v in prop.data.vertices])
    lo, hi = co.min(axis=0), co.max(axis=0)
    long_axis = int(np.argmax(hi - lo))
    # the glTF exporter turns Blender +Y into Godot -Z (the axis look_at aims), so the
    # shaft must run along Y with its point at +Y
    if long_axis != 1:
        co = co[:, [0, 1, 2]]
        co[:, [1, long_axis]] = co[:, [long_axis, 1]]
    lo, hi = co.min(axis=0), co.max(axis=0)
    span = float(hi[1] - lo[1])
    cut = span * 0.15
    low = co[co[:, 1] < lo[1] + cut]
    high = co[co[:, 1] > hi[1] - cut]
    def radius(block):
        return float(np.mean(np.hypot(block[:, 0], block[:, 2])))
    if radius(low) < radius(high):
        co[:, 1] *= -1.0
        lo, hi = co.min(axis=0), co.max(axis=0)
        log("flipped: point now +Y (Godot -Z)")
    co[:, 0] -= (lo[0] + hi[0]) * 0.5
    co[:, 1] -= (lo[1] + hi[1]) * 0.5
    co[:, 2] -= (lo[2] + hi[2]) * 0.5
    co /= max(span, 1e-6)
    for vert, point in zip(prop.data.vertices, co):
        vert.co = Vector((float(point[0]), float(point[1]), float(point[2])))
    prop.data.update()
    log("length 1.0, size", tuple(round(float(v), 3) for v in (co.max(axis=0) - co.min(axis=0))))
    return prop


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rigmod.enable_pynifly(ASSETS)
    found, leftovers = rigmod.import_meshes(ASSETS / SOURCE)
    rigmod.drop(leftovers)
    if not found:
        raise RuntimeError("no meshes in " + SOURCE)
    log("parts", [m.name for m in found])
    # the NIF is a full quiver: five spare shafts, one nocked arrow and the quiver
    # itself. Keep only the single full-length arrow.
    arrows = [m for m in found if "quiver" not in m.name.lower()]
    arrows.sort(key=lambda m: max(m.dimensions), reverse=True)
    prop = arrows[0] if arrows else found[0]
    bpy.ops.object.select_all(action="DESELECT")
    prop.select_set(True)
    bpy.context.view_layer.objects.active = prop
    log("kept", prop.name)
    prop.name = "SteelArrow"
    normalise(prop)

    path = OUT / "steel_arrow.glb"
    bpy.ops.object.select_all(action="DESELECT")
    prop.select_set(True)
    kwargs = {"filepath": str(path), "export_format": "GLB", "use_selection": True,
              "export_apply": True, "export_yup": True}
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    for key, value in (("export_image_format", "WEBP"), ("export_image_quality", 82)):
        if key in props:
            kwargs[key] = value
    bpy.ops.export_scene.gltf(**kwargs)
    log("GLB", path, round(path.stat().st_size / 1024), "KB")


main()
