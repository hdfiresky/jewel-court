"""Inspect one built character: where the weapon bones sit, which materials have maps."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "skyrim"))
import bpy

path = Path(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else None
if path is None:
    raise SystemExit("need -- <blend>")
bpy.ops.wm.open_mainfile(filepath=str(path))

rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
print("BONES", len(rig.data.bones))
for b in rig.data.bones:
    low = b.name.lower()
    if any(k in low for k in ("weapon", "shield", "hand", "pelvis", "root", "spine")):
        print("BONE", b.name, "parent", b.parent.name if b.parent else None,
              "head", tuple(round(v, 1) for v in b.head_local))
for mesh in [o for o in bpy.data.objects if o.type == "MESH"]:
    print("MESH", mesh.name, len(mesh.data.vertices), len(mesh.data.materials),
          "groups", len(mesh.vertex_groups), "hidden", mesh.hide_render)
for mat in bpy.data.materials:
    if not mat.use_nodes:
        continue
    imgs = [(n.image.name, tuple(n.image.size)) for n in mat.node_tree.nodes
            if n.type == "TEX_IMAGE" and n.image]
    print("MAT", mat.name, imgs)
print("IMAGES")
for img in bpy.data.images:
    if img.name != "Render Result":
        print("  ", img.name, tuple(img.size), img.packed_file is not None)
