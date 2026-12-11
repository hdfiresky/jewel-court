import sys
import math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "skyrim"))
import bpy
from mathutils import Euler, Matrix, Vector

bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
shield = next(o for o in bpy.data.objects if o.type == "MESH" and "shield" in o.name.lower())
print("SHIELD", shield.name, "parent", shield.parent.name if shield.parent else None,
      "type", shield.parent_type, shield.parent_bone)
print("  world loc", tuple(round(v, 1) for v in shield.matrix_world.translation))
print("  dims", tuple(round(v, 1) for v in shield.dimensions))
lo = Vector((min(v.co.x for v in shield.data.vertices),
             min(v.co.y for v in shield.data.vertices),
             min(v.co.z for v in shield.data.vertices)))
hi = Vector((max(v.co.x for v in shield.data.vertices),
             max(v.co.y for v in shield.data.vertices),
             max(v.co.z for v in shield.data.vertices)))
print("  local lo", tuple(round(v, 1) for v in lo), "hi", tuple(round(v, 1) for v in hi))
print("  local size", tuple(round(v, 1) for v in (hi - lo)))

mw = shield.matrix_world.copy()
for label, rot in (("x+90", (90, 0, 0)), ("x-90", (-90, 0, 0)),
                   ("y+90", (0, 90, 0)), ("y-90", (0, -90, 0)),
                   ("z+90", (0, 0, 90))):
    m = mw @ Euler(tuple(math.radians(a) for a in rot), 'XYZ').to_matrix().to_4x4()
    pts = [m @ shield.data.vertices[i].co for i in range(len(shield.data.vertices))]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    print("ROT", label, "dims", tuple(round(max(v) - min(v), 1) for v in (xs, ys, zs)),
          "lo", tuple(round(min(v), 1) for v in (xs, ys, zs)),
          "hi", tuple(round(max(v), 1) for v in (xs, ys, zs)))
