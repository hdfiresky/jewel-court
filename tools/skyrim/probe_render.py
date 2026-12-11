import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "skyrim"))
import bpy
from skyrim_toolkit import scene as scenemod, rig as rigmod

args = sys.argv[sys.argv.index("--") + 1:]
blend = args[0]
out = args[1]
view = float(args[2]) if len(args) > 2 else 90
ortho = float(args[3]) if len(args) > 3 else 190
bpy.ops.wm.open_mainfile(filepath=blend)
meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
print("CHAR WORLD", tuple(round(v, 3) for v in rig.matrix_world.translation),
      "rot", tuple(round(v, 3) for v in rig.matrix_world.to_euler()))
for m in meshes:
    print("MESHWORLD", m.name, tuple(round(v, 3) for v in m.matrix_world.translation),
          "rot", tuple(round(v, 2) for v in m.matrix_world.to_euler()),
          "scale", tuple(round(v, 2) for v in m.matrix_world.to_scale()))
bpy.context.scene.frame_set(1)
scenemod.setup(meshes, res=(620, 820), view=view, elevation=0.12, aim=0.02,
               ortho=ortho, light="soft")
scenemod.render_still(out)
print("STILL", out)
