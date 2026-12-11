"""Compare candidate ground-pickup clips on the shipped rig.

    blender -b --factory-startup -P tools/skyrim/probe_take.py

For each clip: print frame count, where the head and pelvis go, and render four
frames from the front into out/probe_take/<clip>/.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy

from skyrim_toolkit import anim as animmod
from skyrim_toolkit import rig as rigmod
from skyrim_toolkit import scene as scenemod

ASSETS = HERE / "assets"
OUT = HERE / "out"
SKELETON_HKX = ASSETS / "meshes/actors/character/character assets/skeleton.hkx"
ANIMS = ASSETS / "meshes/actors/character/animations"

CLIPS = ["idlepickup_ground", "mt_activatepickup", "mt_activatepickuplow", "idletake"]


def main():
    bpy.ops.wm.open_mainfile(filepath=str(OUT / "red_sword" / "red_sword.blend"))
    rigmod.enable_pynifly(ASSETS)
    rig = bpy.data.objects["RIG"]
    mesh = bpy.data.objects["Character"]

    for clip in CLIPS:
        action = animmod.animate(rig, ANIMS / f"{clip}.hkx", SKELETON_HKX,
                                 name=clip, cycles=1)
        lo, hi = action.frame_range
        print(f"[clip] {clip} frames {lo}-{hi} = {round((hi - lo) / 24.0, 2)}s", flush=True)
        for f in (int(lo), int((lo + hi) * 0.5), int(hi)):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            head = rig.matrix_world @ rig.pose.bones["NPC Head"].head
            hand = None
            for b in rig.pose.bones:
                if b.name.lower().startswith("handr"):
                    hand = rig.matrix_world @ b.head
            print("   f", f, "head", tuple(round(v, 1) for v in head),
                  "hand", None if hand is None else tuple(round(v, 1) for v in hand),
                  flush=True)

        scenemod.setup([mesh], res=(360, 420), view=305, elevation=0.10, aim=0.05,
                       light="soft")
        # the rig faces -Y in Blender? aim the camera at its front for the shot
        folder = OUT / "probe_take" / clip
        folder.mkdir(parents=True, exist_ok=True)
        scenemod.clear_frames(folder)
        for i, f in enumerate((int(lo), int(lo + (hi - lo) * 0.45),
                               int(lo + (hi - lo) * 0.75), int(hi))):
            bpy.context.scene.frame_set(f)
            scenemod.render_still(folder / f"f_{i:04d}.png")


main()
