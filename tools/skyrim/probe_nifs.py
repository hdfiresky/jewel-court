import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "skyrim"))
import bpy
from skyrim_toolkit import rig as rigmod

ASSETS = ROOT / "tools" / "skyrim" / "assets"
bpy.ops.wm.read_factory_settings(use_empty=True)
rigmod.enable_pynifly(ASSETS)
for rel in ("meshes/armor/stormcloaks/shield.nif",
            "meshes/armor/stormcloaks/shield3rd.nif",
            "meshes/weapons/iron/ironbow.nif",
            "meshes/weapons/elven/elvenbowskinned.nif",
            "meshes/armor/elven/f/cuirasslight_1.nif"):
    try:
        found, leftovers = rigmod.import_meshes(ASSETS / rel)
        print("OK", rel, len(found), "meshes", [m.name for m in found])
    except Exception as exc:
        print("FAIL", rel, type(exc).__name__, exc)
