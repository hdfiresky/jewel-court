import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "skyrim"))
import bpy

bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
shield = next(o for o in bpy.data.objects if o.type == "MESH" and "shield" in o.name.lower())
for bone_name in ("SHIELD", "NPC Hand.L", "NPC Forearm.L"):
    pb = rig.pose.bones.get(bone_name)
    if not pb:
        continue
    m = rig.matrix_world @ pb.matrix
    print("BONE", bone_name,
          "X", tuple(round(v, 2) for v in m.col[0].xyz),
          "Y", tuple(round(v, 2) for v in m.col[1].xyz),
          "Z", tuple(round(v, 2) for v in m.col[2].xyz),
          "head", tuple(round(v, 1) for v in m.translation))
m = shield.matrix_world
print("SHIELD", shield.name,
      "X", tuple(round(v, 2) for v in m.col[0].xyz),
      "Y", tuple(round(v, 2) for v in m.col[1].xyz),
      "Z", tuple(round(v, 2) for v in m.col[2].xyz),
      "loc", tuple(round(v, 1) for v in m.translation))
print("PARENT INV", tuple(round(v, 1) for v in shield.matrix_parent_inverse.translation) if shield.matrix_parent_inverse else None)
