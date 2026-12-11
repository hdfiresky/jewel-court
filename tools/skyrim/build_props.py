"""Turn the weapon out of each shipped cast .blend into a small static prop.

    blender -b --factory-startup -P tools/skyrim/build_props.py

The cast is one skinned mesh per fighter, with the hand weapon weighted 100 % to the
WEAPON bone. For the "weapon waits at the feet" staging the game needs that weapon as
a free-standing object: this separates the WEAPON vertex group, drops the armature,
lays the piece flat (longest axis to X, thinnest to Z, resting on z=0) and exports
out/<name>/<name>_prop.glb. The character's own copy is hidden at runtime by scaling
the WEAPON bone down.

Mage specs carry no weapon and are skipped.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy
import numpy as np
from mathutils import Matrix, Vector

OUT = HERE / "out"


def log(*args):
    print("[prop]", *args, flush=True)


def separate_weapon(mesh):
    """Split the WEAPON-weighted vertices into their own object."""
    import bmesh

    index = mesh.vertex_groups["WEAPON"].index
    bpy.context.view_layer.objects.active = mesh
    bpy.ops.object.select_all(action="DESELECT")
    mesh.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(mesh.data)
    layer = bm.verts.layers.deform.active
    for face in bm.faces:
        face.select = False
    for vert in bm.verts:
        vert.select = False
    bm.select_flush(False)
    picked = 0
    for vert in bm.verts:
        weights = vert[layer] if layer is not None else {}
        if index in weights and weights[index] > 0.5:
            vert.select = True
            picked += 1
    bm.select_flush(True)
    bmesh.update_edit_mesh(mesh.data)
    log("weapon verts", picked, "of", len(bm.verts))
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    prop = None
    for obj in bpy.context.selected_objects:
        if obj is not mesh and obj.type == "MESH":
            prop = obj
    return prop


def slim(prop, size=256):
    """Keep one albedo map per used material, capped small: a weapon is a few cm on
    screen, and the .blend's linked DDS images come back at full size when reopened."""
    used = sorted({face.material_index for face in prop.data.polygons})
    bad = set()
    for slot in used:
        mat = prop.data.materials[slot] if slot < len(prop.data.materials) else None
        if mat is None or not mat.use_nodes:
            bad.add(slot)
            continue
        images = [n.image.name.lower() for n in mat.node_tree.nodes
                  if n.type == "TEX_IMAGE" and n.image]
        if any("blood" in name for name in images):
            bad.add(slot)
    if bad:
        bpy.context.view_layer.objects.active = prop
        bpy.ops.object.mode_set(mode="EDIT")
        import bmesh
        bm = bmesh.from_edit_mesh(prop.data)
        bm.faces.ensure_lookup_table()
        doomed = [f for f in bm.faces if f.material_index in bad]
        bmesh.ops.delete(bm, geom=doomed, context="FACES")
        bmesh.update_edit_mesh(prop.data)
        bpy.ops.object.mode_set(mode="OBJECT")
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
        if img.type != "IMAGE" or max(img.size) <= size:
            continue
        scale = size / float(max(img.size))
        img.scale(max(1, int(img.size[0] * scale)), max(1, int(img.size[1] * scale)))
        try:
            img.pack()
        except Exception as exc:
            log("pack failed", img.name, exc)


def normalise(prop):
    """Lay the piece flat: principal axis to X, thickness to Z, resting on z=0."""
    for mod in list(prop.modifiers):
        prop.modifiers.remove(mod)
    prop.parent = None
    bpy.context.view_layer.objects.active = prop
    prop.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    slim(prop)

    co = np.array([[v.co.x, v.co.y, v.co.z] for v in prop.data.vertices])
    mean = co.mean(axis=0)
    values, vectors = np.linalg.eigh(np.cov((co - mean).T))
    axes = vectors[:, np.argsort(values)[::-1]]
    if np.linalg.det(axes) < 0:
        axes[:, 2] *= -1
    co = (co - mean) @ axes
    lo = co.min(axis=0)
    hi = co.max(axis=0)
    co -= np.array([(lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5, lo[2]])
    for vert, point in zip(prop.data.vertices, co):
        vert.co = Vector((float(point[0]), float(point[1]), float(point[2])))
    prop.data.update()

    # thin end to +X: the blade tip (or the haft's foot) is what stands in the stone
    span = float(co[:, 0].max() - co[:, 0].min())
    cut = span * 0.12
    low = co[co[:, 0] < co[:, 0].min() + cut]
    high = co[co[:, 0] > co[:, 0].max() - cut]
    def radius(block):
        return float(np.mean(np.hypot(block[:, 1], block[:, 2])))
    if radius(low) < radius(high):
        for vert in prop.data.vertices:
            vert.co = Vector((-vert.co.x, vert.co.y, -vert.co.z))
        prop.data.update()
        log("flipped: thin end now +X")
    log("size", tuple(round(v, 1) for v in (co.max(axis=0) - co.min(axis=0))))
    return prop


def export(prop, path):
    bpy.ops.object.select_all(action="DESELECT")
    prop.select_set(True)
    bpy.context.view_layer.objects.active = prop
    kwargs = {"filepath": str(path), "export_format": "GLB", "use_selection": True,
              "export_apply": True, "export_yup": True}
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    for key, value in (("export_image_format", "WEBP"),
                       ("export_image_quality", 82)):
        if key in props:
            kwargs[key] = value
    bpy.ops.export_scene.gltf(**kwargs)
    log("GLB", path, round(path.stat().st_size / 1024), "KB")


def main():
    blends = sorted(OUT.glob("*/[a-z]*.blend"))
    log("blends", len(blends))
    for blend in blends:
        name = blend.stem
        bpy.ops.wm.open_mainfile(filepath=str(blend))
        mesh = bpy.data.objects.get("Character")
        if mesh is None or "WEAPON" not in mesh.vertex_groups:
            log("skip", name, "(no weapon)")
            continue
        prop = separate_weapon(mesh)
        if prop is None:
            log("FAILED to separate", name)
            continue
        prop.name = name + "_prop"
        normalise(prop)
        export(prop, OUT / name / f"{name}_prop.glb")


main()
