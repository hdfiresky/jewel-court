import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "skyrim"))
import bpy
from mathutils import Vector

bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
char = bpy.data.objects["Character"]
mw = char.matrix_world
print("CHAR XF", tuple(round(v, 2) for v in mw.translation), "scale", tuple(round(v, 3) for v in mw.to_scale()))
for i, mat in enumerate(char.data.materials):
    pts = [mw @ char.data.vertices[j].co for p in char.data.polygons
           if p.material_index == i for j in p.vertices]
    if not pts:
        continue
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    imgs = []
    if mat and mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                imgs.append(n.image.name)
    print("MAT", i, mat.name if mat else None,
          "lo", tuple(round(v, 1) for v in lo), "hi", tuple(round(v, 1) for v in hi),
          "maps", imgs)
