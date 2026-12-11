"""Strip every character back to skin and render it from three angles.

    blender -b --factory-startup -P tools/skyrim/probe_body_sheet.py

Opens each shipped .blend, deletes every face whose material is not skin, hands, feet or
head, and renders front/side/back. Proves the body under the armour is whole - the bug
that hid the upper arms and thighs showed up exactly here.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import bpy
import bmesh

from skyrim_toolkit import scene as scenemod

OUT = HERE / "out" / "bodyproof"
OUT.mkdir(parents=True, exist_ok=True)

SKIN = ("femaleunderwearbody", "handfemale", "footfemale", "femalehead",
        "eyesfemale", "femalebrows", "mouthhumanf")


def is_skin(name: str) -> bool:
    low = name.lower()
    return any(low.startswith(k) for k in SKIN)


for blend in sorted((HERE / "out").glob("*/[a-z]*.blend")):
    name = blend.stem
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    mesh = bpy.data.objects.get("Character")
    if mesh is None:
        print("SKIP", name, "no Character")
        continue
    bm = bmesh.new()
    bm.from_mesh(mesh.data)
    keep = [i for i, slot in enumerate(mesh.material_slots)
            if slot.material and is_skin(slot.material.name)]
    if not keep:
        print("SKIP", name, "no skin materials in",
              [s.material.name for s in mesh.material_slots if s.material])
        bm.free()
        continue
    doomed = [f for f in bm.faces if f.material_index not in keep]
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    bm.to_mesh(mesh.data)
    bm.free()
    mesh.data.update()
    mats = [mesh.material_slots[i].material.name for i in keep]
    print("BODY", name, "faces", len(mesh.data.polygons), "mats", mats)
    for view, label in ((90, "front"), (0, "side"), (270, "back")):
        scenemod.setup([mesh], res=(240, 380), view=view, elevation=0.12, aim=0.02,
                       ortho=200)
        path = OUT / f"{name}_{label}.png"
        scenemod.render_still(str(path))
    print("DONE", name)
