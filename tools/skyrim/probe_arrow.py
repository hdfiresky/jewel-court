import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy
from mathutils import Vector
from skyrim_toolkit import rig as rigmod
ASSETS = HERE / "assets"
bpy.ops.wm.read_factory_settings(use_empty=True)
rigmod.enable_pynifly(ASSETS)
found, leftovers = rigmod.import_meshes(ASSETS / "meshes/weapons/steel/steelarrow.nif")
rigmod.drop(leftovers)
for m in found:
    pts = [m.matrix_world @ Vector(c) for c in m.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    print("MESH", m.name, "verts", len(m.data.vertices), "size", tuple(round(v, 2) for v in (hi-lo)), "min", tuple(round(v,2) for v in lo))
