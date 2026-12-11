"""Blender: put a Skyrim HKX animation on a rig, at the length and frame rate you want.

Two facts about Skyrim animation files drive this module:

1. They are **positional**. `idlewave.hkx` has 99 tracks and an empty bone-name list;
   track *i* is bone *i* of `character assets\\skeleton.hkx`. The importer needs that
   order, so it is stored on the armature as `PYN_HKX_BONES` (with the SE pointer size)
   before importing.
2. They are **30 fps**, while a game clip usually is not. Keyframes arrive at 30 fps
   and are re-sampled onto the requested rate, so the result is honest seconds, not a
   25 % slow clip.

Skyrim animation HKX is hk_2010 and PyNifly decodes it natively (no hkxcmd).
"""
import bpy
import math


def action_fcurves(action):
    """Blender 5.x keeps F-curves in action layer/strip channelbags, not `action.fcurves`."""
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    out = []
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def clear_actions(prefixes=("wave", "idlewave")):
    removed = []
    for action in list(bpy.data.actions):
        if action.name.lower().startswith(tuple(p.lower() for p in prefixes)):
            removed.append(action.name)
            bpy.data.actions.remove(action)
    return removed


def configure_hkx(rig, skeleton_bones):
    """Tell the importer which skeleton the positional tracks belong to."""
    rig["PYN_HKX_BONES"] = ";".join(skeleton_bones)
    rig["PYN_HKX_PTR_SIZE"] = 8           # Skyrim SE
    rig["PYN_HKX_GAME"] = 'SKYRIM'


def read_skeleton(skeleton_hkx):
    from io_scene_nifly.hkx import anim_skyrim
    return anim_skyrim.load_skyrim_skeleton(str(skeleton_hkx))


def import_hkx(rig, hkx_path, skeleton_bones):
    """Import an HKX animation onto `rig`; returns the created action."""
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    configure_hkx(rig, skeleton_bones)
    bpy.ops.import_scene.pynifly_hkx(filepath=str(hkx_path), rename_bones=True,
                                    rotate_bones_pretty=False)
    action = rig.animation_data.action if rig.animation_data else None
    if action is None:
        raise RuntimeError(f"no action imported from {hkx_path}")
    print(f"HKX {hkx_path.name}: {action.name} "
          f"{tuple(round(v, 1) for v in action.frame_range)} "
          f"@ {bpy.context.scene.render.fps} fps")
    return action


def bake(rig, source, frames=None, fps=24, cycles=None, start=1, name="Wave",
         speed=1.0, src_range=None):
    """Resample `source` onto `frames` integer frames at `fps`.

    Playback is *natural speed* by default: one output second plays one source
    second, so a 7.4 s applause is not squeezed into 2 s. `speed` overrides that
    (1.0 = as authored, 0.5 = half speed). `cycles` repeats the clip inside the
    output; when `frames` is not given, the length follows from source duration.

    `src_range` trims the source, e.g. `(1, 120)` for four seconds of a long loop.
    """
    scene = bpy.context.scene
    src_fps = scene.render.fps                      # PyNifly matched the clip's rate
    src_start, src_end = source.frame_range
    if src_range:
        src_start, src_end = float(src_range[0]), float(src_range[1])
    natural = (src_end - src_start) / max(src_fps, 1)
    per_cycle = max(2, round(natural / max(speed, 1e-6) * fps))
    if frames is None:
        frames = per_cycle * max(1, cycles or 1)
    elif cycles is None:
        cycles = max(1, round(frames / per_cycle))
    implied = natural / (per_cycle / fps)
    if abs(implied - speed) > 0.1:
        print(f"WARNING retime: {natural:.2f}s of source over "
              f"{per_cycle / fps:.2f}s of output = {implied:.2f}x speed")

    driven = sorted({fc.data_path.split('"')[1] for fc in action_fcurves(source)
                     if 'pose.bones' in fc.data_path})
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'

    samples = []
    for f in range(start, start + frames):
        k = (f - start) % per_cycle
        src = src_start + (k / per_cycle) * (src_end - src_start)
        scene.frame_set(int(src), subframe=src - int(src))
        bpy.context.view_layer.update()
        frame = {}
        for bone in driven:
            pb = rig.pose.bones.get(bone)
            if pb:
                loc, rot, scl = pb.matrix_basis.decompose()
                frame[bone] = (loc.copy(), rot.copy(), scl.copy())
        samples.append(frame)

    rig.animation_data.action = None
    action = bpy.data.actions.new(name)
    rig.animation_data.action = action
    for f, frame in zip(range(start, start + frames), samples):
        for bone, (loc, rot, scl) in frame.items():
            pb = rig.pose.bones.get(bone)
            if not pb:
                continue
            pb.location = loc
            pb.rotation_quaternion = rot
            pb.scale = scl
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.keyframe_insert("scale", frame=f)

    for fc in action_fcurves(action):
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'

    bpy.data.actions.remove(source)
    scene.render.fps = fps
    scene.frame_start, scene.frame_end = start, start + frames - 1
    print(f"ACTION {name}: {frames} frames @ {fps} fps, {cycles} cycle(s), "
          f"{len(driven)} bones, {len(action_fcurves(action))} curves")
    return action


def animate(rig, hkx_path, skeleton_hkx, frames=None, fps=24, cycles=2, name="Wave",
            clear=True, speed=1.0, src_range=None):
    """Convenience: import a clip and bake it in one go."""
    skeleton = read_skeleton(skeleton_hkx)
    if clear:
        clear_actions(("wave",))
    source = import_hkx(rig, hkx_path, skeleton.bones)
    return bake(rig, source, frames=frames, fps=fps, cycles=cycles, name=name,
                speed=speed, src_range=src_range)


def loop_error(rig, action, bones=None, frame_a=None, frame_b=None):
    """Max angular difference (degrees) between the first and last frame of a loop."""
    scene = bpy.context.scene
    frame_a = frame_a or int(scene.frame_start)
    frame_b = frame_b or int(scene.frame_end)
    bones = bones or [pb.name for pb in rig.pose.bones][:64]
    quats = {}
    for frame in (frame_a, frame_b):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        quats[frame] = {b: rig.pose.bones[b].rotation_quaternion.copy()
                        for b in bones if b in rig.pose.bones}
    worst = 0.0
    for bone, qa in quats[frame_a].items():
        qb = quats[frame_b].get(bone)
        if qb is None:
            continue
        dot = max(-1.0, min(1.0, abs(qa.dot(qb))))
        worst = max(worst, math.degrees(2 * math.acos(dot)))
    return worst
