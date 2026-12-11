import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "skyrim"))
import bpy
from skyrim_toolkit import rig as rigmod

ASSETS = ROOT / "tools" / "skyrim" / "assets"
bpy.ops.wm.read_factory_settings(use_empty=True)
rigmod.enable_pynifly(ASSETS)
for rel in ("meshes/armor/imperial/imperialshield.nif",
            "meshes/weapons/steel/steelbow.nif",
            "meshes/weapons/steel/steelwarhammer.nif"):
    rigmod.import_nif(ASSETS / rel)
print("== OBJECTS", len(bpy.data.objects))
for o in bpy.data.objects:
    if o.type in ("MESH", "EMPTY"):
        print("OBJ", o.type, "|", o.name, "| parent:", o.parent.name if o.parent else "-",
              "| loc:", tuple(round(v, 1) for v in o.location),
              "| rot:", tuple(round(v, 2) for v in o.rotation_euler),
              "| dim:", tuple(round(v, 1) for v in o.dimensions),
              "| verts:", len(o.data.vertices) if o.type == "MESH" else 0)
