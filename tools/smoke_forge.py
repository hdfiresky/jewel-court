import os
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
# Forge V7 lives in the shared toolkit folder, not in this repository.
FORGE = Path(os.environ.get("FORGE_HOME", r"C:\Programming\GoDot\tools\forge"))
if not (FORGE / "forge" / "__init__.py").exists():
    raise SystemExit(f"Forge V7 not found at {FORGE} - set FORGE_HOME to its folder")
sys.path.insert(0, str(FORGE))
import bpy
from forge import geom, paint, view, io3d

print("BLENDER", bpy.app.version_string)

geom.clear()
obj = geom.box("Case", (0, 0, 0), (2, 1, .6), paint.material("Blue", "3775AA"), .07)
print("OBJ", obj.name, len(obj.data.vertices))
out = root / "out"
out.mkdir(exist_ok=True)
view.studio()
view.panel(out / "smoke.png", (0, 0, 0), 2.8, 36, 22, (320, 240))
io3d.export(out / "smoke.glb", export_animations=False)
print("DONE")
