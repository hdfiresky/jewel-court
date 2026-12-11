"""Render the naked body parts straight from the game archives and audit the arm/leg
weights. Answers one question: are the upper arms and thighs in the source NIFs, or are
they lost in the build?

    blender -b --factory-startup -P tools/skyrim/probe_body.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import bpy
from mathutils import Vector

from skyrim_toolkit import rig as rigmod
from skyrim_toolkit import scene as scenemod

ASSETS = HERE / "assets"
OUT = HERE / "out" / "probe_body"
OUT.mkdir(parents=True, exist_ok=True)

PARTS = [
    "meshes/actors/character/character assets/femalebody_0.nif",
    "meshes/actors/character/character assets/femalehands_1.nif",
    "meshes/actors/character/character assets/femalefeet_1.nif",
]

ARM = ("NPC L UpperArm", "NPC R UpperArm", "NPC L Forearm", "NPC R Forearm",
       "NPC L Thigh", "NPC R Thigh", "NPC L Calf", "NPC R Calf")

bpy.ops.wm.read_factory_settings(use_empty=True)
rigmod.enable_pynifly(ASSETS)

meshes = []
for rel in PARTS:
    found, leftovers = rigmod.import_meshes(ASSETS / rel)
    rigmod.drop(leftovers)
    print("PART", Path(rel).name, len(found), "meshes")
    for m in found:
        lo = min((m.matrix_world @ Vector(c)).z for c in m.bound_box)
        hi = max((m.matrix_world @ Vector(c)).z for c in m.bound_box)
        groups = [g.name for g in m.vertex_groups]
        hits = {b: sum(1 for v in m.data.vertices
                       if any(g.group == m.vertex_groups[b].index and g.weight > 0.05
                              for g in v.groups))
                for b in ARM if b in groups}
        print("  mesh", m.name, "verts", len(m.data.vertices),
              "z", round(lo, 1), round(hi, 1),
              "mats", [s.material.name if s.material else None
                       for s in m.material_slots])
        print("    arm/leg weights", hits)
        print("    groups", len(groups), groups[:12])
    meshes.extend(found)

for view, name in ((90, "front"), (0, "side"), (270, "back")):
    scenemod.setup(meshes, res=(360, 520), view=view, elevation=0.12, aim=0.02,
                   ortho=200)
    path = OUT / f"body_{name}.png"
    scenemod.render_still(str(path))
    print("STILL", path)
