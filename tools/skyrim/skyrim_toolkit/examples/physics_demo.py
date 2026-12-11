"""Secondary motion demo: grow/weights chains, bake a damped-spring solve, render a strip.

    blender --background --factory-startup --python physics_demo.py -- hair  out/skyrim_rig.blend
    blender --background --factory-startup --python physics_demo.py -- skirt out/skyrim_rig.blend

This is the baked replacement for what HDT-SMP does at runtime. It deliberately drives
the chains with a *test* action (head shake for hair, hip sway for the skirt) because
the wave clip itself barely moves the head or hips; the solve is identical for any
action.

What each mode does:

* hair  - the KS hairstyle has no hair bones at all, so chains are grown through the
          mesh under `NPC Head`, the vertices near them are taken off the rigid head
          weight, then the chains are sprung against the head's angular velocity
* skirt - the wench dress *is* weighted to the legs even though the skeleton has four
          skirt chains (front / back / left / right); this re-cuts the hem onto those
          chains and springs them against the pelvis
"""
import argparse
import math
import sys

import bpy
from mathutils import Quaternion

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from skyrim_toolkit import physics  # noqa: E402


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["hair", "skirt", "body"])
    parser.add_argument("blend")
    parser.add_argument("--out", default=None)
    return parser.parse_args(argv)


def head_shake(rig):
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 48
    for frame in range(1, 49):
        t = 2 * math.pi * (frame - 1) / 24.0
        head = rig.pose.bones["NPC Head"]
        head.rotation_quaternion = (Quaternion((0, 0, 1), math.radians(14) * math.sin(t))
                                    @ Quaternion((1, 0, 0), math.radians(5) * math.sin(t * 0.5)))
        head.keyframe_insert("rotation_quaternion", frame=frame)


def hip_sway(rig):
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 48
    for frame in range(1, 49):
        t = 2 * math.pi * (frame - 1) / 24.0
        rig.pose.bones["NPC Pelvis"].rotation_quaternion = Quaternion(
            (0, 0, 1), math.radians(9) * math.sin(t))
        for side, sign in (("L", 1), ("R", -1)):
            rig.pose.bones[f"NPC Thigh.{side}"].rotation_quaternion = Quaternion(
                (1, 0, 0), sign * math.radians(3) * math.sin(t))
        for name in ("NPC Pelvis", "NPC Thigh.L", "NPC Thigh.R"):
            rig.pose.bones[name].keyframe_insert("rotation_quaternion", frame=frame)


def torso_bob(rig):
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 48
    for frame in range(1, 49):
        t = 2 * math.pi * (frame - 1) / 24.0
        rig.pose.bones["NPC Spine2"].rotation_quaternion = Quaternion(
            (1, 0, 0), math.radians(3.0) * math.sin(t * 2))
        rig.pose.bones["NPC Pelvis"].rotation_quaternion = Quaternion(
            (0, 0, 1), math.radians(6.0) * math.sin(t))
        for name in ("NPC Spine2", "NPC Pelvis"):
            rig.pose.bones[name].keyframe_insert("rotation_quaternion", frame=frame)


def main():
    args = parse()
    bpy.ops.wm.open_mainfile(filepath=args.blend)
    scene = bpy.context.scene
    rig = bpy.data.objects["RIG"]

    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    rig.animation_data_create()
    rig.animation_data.action = None
    action = bpy.data.actions.new(f"PhysicsDemo_{args.mode}")
    rig.animation_data.action = action
    scene.render.fps = 24

    if args.mode == "hair":
        mesh = bpy.data.objects["Hair"]
        chains = physics.create_chains_from_mesh(rig, mesh, "NPC Head",
                                                 count=3, segments=2)
        physics.weight_chain_region(rig, mesh, chains, "NPC Head")
        head_shake(rig)
        physics.bake_jiggle(rig, action, chains, "NPC Head", fps=24,
                            stiffness=45, damping=7, inertia=1.1, limit_deg=18)
        centre, scale = 126.0, 42.0
    elif args.mode == "body":
        # 3BA's own physics bones: L/R Breast00..04 already carry the mesh weights
        chains = [physics.follow_chain(rig, "L Breast00"),
                  physics.follow_chain(rig, "R Breast00")]
        for name in ("CBBE", "WenchTorso", "Shoes", "Hair"):
            obj = bpy.data.objects.get(name)
            if obj:
                obj.hide_render = True
        torso_bob(rig)
        physics.bake_jiggle(rig, action, chains, "NPC Spine2", fps=24,
                            stiffness=35, damping=6, inertia=1.4, limit_deg=10)
        centre, scale = 97.0, 58.0
    else:
        mesh = bpy.data.objects["CBBE"]
        chains = [physics.follow_chain(rig, n) for n in
                  ("SkirtFBone01", "SkirtBBone01", "SkirtBone01.L", "SkirtBone01.R")]
        physics.weight_to_chains(rig, mesh, chains, top_z=72.0, fade=9.0)
        hip_sway(rig)
        physics.bake_jiggle(rig, action, chains, "NPC Pelvis", fps=24,
                            stiffness=30, damping=6, inertia=0.8, limit_deg=10)
        centre, scale = 52.0, 95.0

    cam = bpy.data.objects["Cam"]
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = scale
    cam.location = (0, 260, centre)
    cam.rotation_euler = (math.radians(90), 0, math.radians(180))
    scene.render.image_settings.file_format = 'PNG'
    scene.render.resolution_x, scene.render.resolution_y = 460, 460

    out = args.out or str(__import__("pathlib").Path(args.blend).parent)
    for frame in (1, 7, 13, 19, 25, 31):
        scene.frame_set(frame)
        scene.render.filepath = f"{out}\\physics_{args.mode}_{frame:02d}.png"
        bpy.ops.render.render(write_still=True)
    print("PHYSICS DEMO DONE", args.mode, out)


main()
