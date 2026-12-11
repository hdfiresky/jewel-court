"""Blender: bone-chain secondary motion, the part of HDT-SMP that can be baked.

HDT-SMP is a runtime SKSE plugin: it simulates bone chains with constraints every
frame inside the game. Blender cannot run it, and a baked GLB cannot either. What can
be reproduced is *what it moves*: the chain bones, driven by damped springs, baked
into keyframes. The result exports like any other animation.

Two halves are needed, because HDT does not only simulate - the content must be rigged
for it first:

* `create_chains_from_mesh()` adds chain bones under a parent (hair that is rigidly
  weighted to the head has no chains at all until this runs)
* `weight_chain_region()` splits the vertices near those bones off the rigid parent
* `bake_jiggle()` plays the action, integrates a spring per chain bone from the
  parent's angular velocity, and keys the result

For a garment that already has skirt bones (`SkirtFBone01`, ...) only the bake step is
needed; for a skirt that is weighted to the legs, the weights have to be re-cut first,
which is the same problem as hair.
"""
import math

import bpy
from mathutils import Quaternion, Vector


DEFAULTS = dict(stiffness=55.0, damping=9.0, inertia=0.9, limit_deg=14.0,
                tip_scale=1.35)


def _armature_points(rig, mesh):
    inverse = rig.matrix_world.inverted()
    return [inverse @ (mesh.matrix_world @ v.co) for v in mesh.data.vertices]


def _quantiles(values, count):
    values = sorted(values)
    return [values[min(len(values) - 1, int(len(values) * (i + 1) / count))]
            for i in range(count)]


def create_chains_from_mesh(rig, mesh, parent_bone, count=3, segments=2,
                            prefix="HairPhys", top_offset=2.0, bottom_pad=1.0):
    """Grow `count` hanging chains through a mesh region, under `parent_bone`.

    Channels are split by the mesh's own X spread, so a bob gets one chain per lock
    rather than one stiff paddle. Bones are created in edit mode and named
    `<prefix><chain><segment>`; returns the chains as ordered lists of bone names.
    """
    points = _armature_points(rig, mesh)
    parent_z = rig.data.bones[parent_bone].head_local.z
    hanging = [p for p in points if p.z < parent_z + top_offset]
    if len(hanging) < count * 8:
        raise RuntimeError(f"{mesh.name}: not enough vertices below {parent_bone}")

    cuts = _quantiles([p.x for p in hanging], count)
    bands = [[] for _ in range(count)]
    for p in hanging:
        index = next((i for i, cut in enumerate(cuts) if p.x <= cut), count - 1)
        bands[index].append(p)

    chains = []
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        for index, band in enumerate(bands):
            if not band:
                continue
            top = max(p.z for p in band)
            head_pts = [p for p in band if p.z >= top - 3.0]
            root = Vector((sum(p.x for p in head_pts) / len(head_pts),
                           sum(p.y for p in head_pts) / len(head_pts), top))
            bottom = min(p.z for p in band) - bottom_pad
            length = max((root.z - bottom) / segments, 0.5)
            names = []
            parent = parent_bone
            for seg in range(segments):
                name = f"{prefix}{index}{seg}"
                bone = rig.data.edit_bones.new(name)
                bone.head = root - Vector((0, 0, seg * length))
                bone.tail = root - Vector((0, 0, (seg + 1) * length))
                bone.parent = rig.data.edit_bones[parent]
                bone.use_connect = False
                bone.use_deform = True
                parent = name
                names.append(name)
            chains.append(names)
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')

    for chain in chains:
        print(f"CHAIN {chain[0]} -> {chain[-1]}")
    return chains


def weight_chain_region(rig, mesh, chains, parent_group, top_offset=2.0,
                        segment_length=None):
    """Blend the mesh onto the chains, stealing weight from the rigid parent group."""
    parent_z = rig.data.bones[chains[0][0]].head_local.z + top_offset
    points = _armature_points(rig, mesh)

    groups = {}
    for name in [b for chain in chains for b in chain] + [parent_group]:
        groups[name] = mesh.vertex_groups.get(name) or mesh.vertex_groups.new(name=name)

    parent_vg = groups[parent_group]
    parent_index = parent_vg.index

    for index, point in enumerate(points):
        if point.z >= parent_z:
            continue
        chain = min(chains, key=lambda names: abs(point.x - rig.data.bones[names[0]].head_local.x))
        root_z = rig.data.bones[chain[0]].head_local.z
        span = segment_length or max(
            (root_z - rig.data.bones[chain[-1]].tail_local.z) / len(chain), 0.5)
        t = max(0.0, (root_z - point.z) / span)
        segment = min(int(t), len(chain) - 1)
        frac = t - segment
        weights = {}
        if segment + 1 < len(chain) and frac > 0.0:
            weights[chain[segment]] = 1.0 - frac
            weights[chain[segment + 1]] = frac
        else:
            weights[chain[segment]] = 1.0
        total = sum(weights.values())
        for name, weight in weights.items():
            groups[name].add([index], weight, 'REPLACE')
        parent_vg.add([index], max(0.0, 1.0 - total), 'REPLACE')
    return len(points)


def weight_to_chains(rig, mesh, chains, top_z, fade=8.0):
    """Re-cut a garment onto *existing* chain bones (a skirt whose chains the skeleton
    already has). Weight ramps in over `fade` units below `top_z`, so the waist stays
    where the body put it and the hem follows the chains.

    Existing weights are scaled by the leftover instead of being deleted; that keeps
    the garment attached to the pelvis/legs where it overlaps them.
    """
    points = _armature_points(rig, mesh)
    bones = {name: rig.data.bones[name] for chain in chains for name in chain}
    groups = {}
    for name in bones:
        groups[name] = mesh.vertex_groups.get(name) or mesh.vertex_groups.new(name=name)
    group_by_index = {g.index: g for g in mesh.vertex_groups}

    moved = 0
    for vertex, point in zip(mesh.data.vertices, points):
        if point.z >= top_z:
            continue
        best = None
        for chain in chains:
            for seg, name in enumerate(chain):
                bone = bones[name]
                head = bone.head_local
                tail = bone.tail_local
                ab = tail - head
                t = 0.0 if ab.length_squared == 0 else max(
                    0.0, min(1.0, (point - head).dot(ab) / ab.length_squared))
                distance = (point - (head + ab * t)).length
                if best is None or distance < best[0]:
                    best = (distance, chain, seg, t)
        if best is None:
            continue
        _, chain, seg, t = best
        blend = 1.0 if fade <= 0 else max(0.0, min(1.0, (top_z - point.z) / fade))
        weights = {chain[seg]: blend * (1.0 - t)}
        if seg + 1 < len(chain):
            weights[chain[seg + 1]] = blend * t
        else:
            weights[chain[seg]] = blend

        for membership in vertex.groups:
            group = group_by_index.get(membership.group)
            if group is not None and group.name not in weights:
                group.add([vertex.index], membership.weight * (1.0 - blend), 'REPLACE')
        for name, weight in weights.items():
            if weight > 0.0:
                groups[name].add([vertex.index], weight, 'REPLACE')
        moved += 1
    print(f"WEIGHTS {mesh.name}: {moved} verts onto {sum(len(c) for c in chains)} chain bones")
    return moved


def follow_chain(rig, first):
    """Bone names from `first` down its single-child chain (skirt/hair chains)."""
    names = [first]
    bone = rig.data.bones[first]
    while bone.children:
        bone = bone.children[0]
        names.append(bone.name)
    return names


def bake_jiggle(rig, action, chains, source_bone, fps=24, stiffness=None,
                damping=None, inertia=None, limit_deg=None, tip_scale=None):
    """Spring each chain bone against the parent's angular velocity; key every frame.

    The heads' rotation is the driver (that is what a hairstyle follows). Each bone
    integrates two damped springs, one per bend axis, so a turn of the head makes the
    locks swing and settle instead of snapping with the skull.
    """
    stiffness = DEFAULTS["stiffness"] if stiffness is None else stiffness
    damping = DEFAULTS["damping"] if damping is None else damping
    inertia = DEFAULTS["inertia"] if inertia is None else inertia
    limit = math.radians(DEFAULTS["limit_deg"] if limit_deg is None else limit_deg)
    tip_scale = DEFAULTS["tip_scale"] if tip_scale is None else tip_scale

    scene = bpy.context.scene
    dt = 1.0 / max(fps, 1)
    bones = [name for chain in chains for name in chain]
    for name in bones:
        rig.pose.bones[name].rotation_mode = 'QUATERNION'

    state = {name: [0.0, 0.0, 0.0, 0.0] for name in bones}   # ax, az, vx, vz
    previous = None

    for frame in range(int(scene.frame_start), int(scene.frame_end) + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        current = rig.pose.bones[source_bone].matrix.to_quaternion()
        if previous is None:
            omega = Vector((0.0, 0.0, 0.0))
        else:
            delta = current @ previous.inverted()
            axis, angle = delta.to_axis_angle()
            if angle > math.pi:
                angle -= 2 * math.pi
            omega = axis * (angle / dt) if axis.length > 1e-6 else Vector((0, 0, 0))
        previous = current

        for chain in chains:
            for depth, name in enumerate(chain):
                pb = rig.pose.bones[name]
                local = pb.bone.matrix_local.to_quaternion().inverted() @ omega
                scale = tip_scale ** depth
                spring = stiffness / scale
                st = state[name]
                fx = -spring * st[0] - damping * st[2] - inertia * local.x * 10.0
                fz = -spring * st[1] - damping * st[3] - inertia * local.z * 10.0
                st[2] += fx * dt
                st[3] += fz * dt
                st[0] = max(-limit, min(limit, st[0] + st[2] * dt))
                st[1] = max(-limit, min(limit, st[1] + st[3] * dt))
                pb.rotation_quaternion = (Quaternion((1, 0, 0), st[0])
                                          @ Quaternion((0, 0, 1), st[1]))
        bpy.context.view_layer.update()
        for name in bones:
            pb = rig.pose.bones[name]
            pb.keyframe_insert("rotation_quaternion", frame=frame)

    if rig.animation_data and rig.animation_data.action:
        for fc in _fcurves(rig.animation_data.action):
            if any(f'"{name}"' in fc.data_path for name in bones):
                for kp in fc.keyframe_points:
                    kp.interpolation = 'BEZIER'
                    kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
    print(f"JIGGLE {len(bones)} bones over frames "
          f"{int(scene.frame_start)}-{int(scene.frame_end)}")


def _fcurves(action):
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    out = []
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out
