"""Probe: build one Imperial in Blender, report bones/weapons/bounds.

    blender -b --factory-startup -P tools/skyrim/probe_bones.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "skyrim"))

import bpy
from skyrim_toolkit import rig as rigmod

ASSETS = ROOT / "tools" / "skyrim" / "assets"
RIG_NIF = ASSETS / "meshes/actors/character/character assets/skeleton.nif"

bpy.ops.wm.read_factory_settings(use_empty=True)
rigmod.enable_pynifly(ASSETS)
master = rigmod.build_rig(RIG_NIF)
print("BONES", len(master.data.bones))
for name in master.data.bones.keys():
    low = name.lower()
    if any(k in low for k in ("weapon", "shield", "hand", "palm", "finger1", "root", "pelvis")):
        print("BONE", name)

meshes, leftovers = rigmod.import_meshes(
    ASSETS / "meshes/actors/character/character assets/femalebody_1.nif")
print("BODY MESHES", [(m.name, len(m.data.vertices)) for m in meshes])
print("LEFTOVERS", [(o.name, o.type) for o in leftovers])
rigmod.bind(meshes, master, "body")

for part in ("meshes/armor/imperial/f/cuirassheavy_1.nif",
             "meshes/armor/imperial/f/bootsheavy_1.nif",
             "meshes/armor/imperial/f/gauntletsheavy_1.nif",
             "meshes/armor/imperial/f/helmet.nif",
             "meshes/weapons/imperial/imperialsword.nif",
             "meshes/armor/imperial/imperialshield.nif"):
    path = ASSETS / part
    found, leftovers = rigmod.import_meshes(path)
    print("PART", part, [(m.name, len(m.data.vertices), len(m.vertex_groups)) for m in found],
          "others", [(o.name, o.type) for o in leftovers])
    if found:
        for m in found:
            world = m.matrix_world.copy()
            print("   world loc", tuple(round(v, 3) for v in world.translation),
                  "rot", tuple(round(v, 2) for v in world.to_euler()))
            print("   groups", [g.name for g in m.vertex_groups][:8])
        rigmod.bind(found, master, Path(part).stem)
