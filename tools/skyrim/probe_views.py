import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "skyrim"))
import bpy
from skyrim_toolkit import scene as scenemod

args = sys.argv[sys.argv.index("--") + 1:]
blend = args[0]
out = Path(args[1])
bpy.ops.wm.open_mainfile(filepath=blend)
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render
          and not o.name.startswith(("bhk", "Floor", "Cam"))]
for view, name in ((90, "front"), (0, "side"), (270, "back")):
    scenemod.setup(meshes, res=(360, 520), view=view, elevation=0.12, aim=0.02,
                   ortho=200)
    path = out.with_name(f"{out.stem}_{name}.png")
    scenemod.render_still(str(path))
    print("STILL", path)
