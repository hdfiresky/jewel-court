"""Measure what NIF/HKX interchange did to a character. Diagnostics, not repairs.

The faults here are silent: the build succeeds, the mesh is bound, and the render looks
wrong. `scan()` turns the look into numbers, and `explain()` turns the numbers into
likely causes plus what to check next. Deciding the repair is the caller's job - what
works depends on the asset (parent the orphans? hide the inner shell? re-weight the
cloth? bake the chain?), and an automatic fix that guesses wrong is worse than a
diagnosis that is right.

Kinds of issue:

* `no_armature`      - the mesh has no armature modifier; it will not move at all.
* `lost_groups`      - vertex groups with no matching bone. Their weight is silently
  ignored, so that region stops following the body (the 3BA vagina mesh hangs on five
  such bones).
* `orphan_bones`     - bones that carry weight but have no parent. They never follow the
  pelvis, so the region stays in world space and tears when the body leans.
* `unweighted_verts` - vertices bound to nothing; they stay at the origin unless the
  armature happens to leave them alone.
* `stretch`          - edges far beyond their bind length in the pose: the visible result
  of the two above, and of cloth weighted to the wrong limb.
* `coincident_shell` - two meshes on one rig occupying the same surface (a body plus its
  underlay, typically). Not wrong by itself, but when both are drawn the nearer one wins
  per pixel and you see a dapple/stipple over the skin.

`transfer_weights()` is a primitive, not a policy: it copies weights from one mesh to
another, for the cases where that is genuinely the right answer.
"""
import bpy

from .diagnosis import CAUSES, cause_of   # noqa: F401  (re-exported for callers)

SKIN_GROUPS = ("SBP_",)          # BodySlide partitions: markers, never bones
ROOT_BONES = ("NPC", "Scene Root", "Root")
STRETCH_FLAG = 1.5
STRETCH_BAD = 2.2
# A ratio on an edge that is 2 mm long is noise: the armpit and the anus both have
# micro-edges that "grow" 2-6x while the surface is visually intact. Measure only edges
# long enough for the number to mean something (1 game unit ~ 1.3 cm).
MIN_EDGE = 0.5


def _rig_of(mesh):
    for mod in mesh.modifiers:
        if mod.type == "ARMATURE" and mod.object:
            return mod.object
    return None


def _weighted_bones(mesh):
    """Bone-name -> number of vertices it moves, ignoring partition markers."""
    names = [g.name for g in mesh.vertex_groups]
    counts = {}
    for v in mesh.data.vertices:
        for g in v.groups:
            if g.weight <= 0.01:
                continue
            counts[names[g.group]] = counts.get(names[g.group], 0) + 1
    return counts


def _edge_stretch(mesh, depsgraph, min_edge=MIN_EDGE):
    """Worst posed/bind edge ratio over *every* edge longer than `min_edge`.

    Sampling missed the worst edge (3.43x sampled vs 6.46x measured), so this reads the
    whole edge list with numpy - exact, and fast enough for ~20k vertices per mesh.
    """
    edges = mesh.data.edges
    if not len(edges):
        return None
    import numpy as np

    count = len(mesh.data.vertices)
    rest = np.empty(count * 3, dtype=np.float64)
    mesh.data.vertices.foreach_get("co", rest)
    rest = rest.reshape(count, 3)

    ev = mesh.evaluated_get(depsgraph)
    posed = ev.to_mesh()
    if len(posed.vertices) != count:
        ev.to_mesh_clear()
        return None
    now = np.empty(count * 3, dtype=np.float64)
    posed.vertices.foreach_get("co", now)
    now = now.reshape(count, 3)
    ev.to_mesh_clear()

    idx = np.empty(len(edges) * 2, dtype=np.int32)
    edges.foreach_get("vertices", idx)
    idx = idx.reshape(-1, 2)

    bind = np.linalg.norm(rest[idx[:, 0]] - rest[idx[:, 1]], axis=1)
    keep = bind >= min_edge
    if not keep.any():
        return None
    grown = np.linalg.norm(now[idx[keep, 0]] - now[idx[keep, 1]], axis=1)
    return round(float((grown / bind[keep]).max()), 2)


def scan(meshes, frame=None, verbose=True, shells=True):
    """Measure the meshes; returns a list of issue dicts (empty when nothing is wrong)."""
    if frame is not None:
        bpy.context.scene.frame_set(int(frame))
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    issues = []

    for mesh in meshes:
        if getattr(mesh, "hide_render", False):
            continue                      # not drawn: its faults cannot be seen
        rig = _rig_of(mesh)
        if rig is None:
            issues.append({"kind": "no_armature", "mesh": mesh.name,
                           "detail": "no armature modifier: the mesh will not move"})
            continue
        bones = {b.name for b in rig.data.bones}
        groups = [g.name for g in mesh.vertex_groups]
        lost = [g for g in groups if g not in bones
                and not any(g.startswith(p) for p in SKIN_GROUPS)]
        if lost:
            issues.append({"kind": "lost_groups", "mesh": mesh.name, "rig": rig.name,
                           "detail": f"{len(lost)} group(s) have no bone",
                           "groups": lost[:8]})
        weighted = _weighted_bones(mesh)
        orphans = [n for n in weighted
                   if n in bones and n not in ROOT_BONES
                   and rig.data.bones[n].parent is None]
        if orphans:
            issues.append({"kind": "orphan_bones", "mesh": mesh.name, "rig": rig.name,
                           "detail": f"{len(orphans)} weighted bone(s) have no parent, "
                                     f"so they never follow the body",
                           "bones": orphans})
        unweighted = sum(1 for v in mesh.data.vertices
                         if sum(g.weight for g in v.groups) < 0.01)
        if unweighted:
            issues.append({"kind": "unweighted_verts", "mesh": mesh.name,
                           "detail": f"{unweighted} vertices carry no weight"})
        ratio = _edge_stretch(mesh, depsgraph)
        if ratio and ratio > STRETCH_FLAG:
            issues.append({"kind": "stretch", "mesh": mesh.name,
                           "detail": f"an edge grows to {ratio}x its bind length "
                                     f"(flag at {STRETCH_FLAG})", "ratio": ratio})

    if shells:
        issues.extend(coincident_shells(meshes))

    if verbose:
        if not issues:
            print("HEALTH ok")
        for issue in issues:
            extra = issue.get("groups") or issue.get("bones") or ""
            print(f"HEALTH {issue['kind']:16s} {issue['mesh']:14s} "
                  f"{issue['detail']} {extra}")
    return issues


def _bbox(mesh):
    """World-space (lo, hi) of a mesh in its current pose."""
    mw = mesh.matrix_world
    co = [mw @ v.co for v in mesh.data.vertices]
    lo = [min(c[i] for c in co) for i in range(3)]
    hi = [max(c[i] for c in co) for i in range(3)]
    return lo, hi


def _same_surface(one, other, tolerance=0.05):
    """True when two boxes describe the same volume to within `tolerance`."""
    a_lo, a_hi = one
    b_lo, b_hi = other
    for i in range(3):
        size = max(a_hi[i] - a_lo[i], b_hi[i] - b_lo[i], 1.0)
        if abs((a_lo[i] + a_hi[i]) - (b_lo[i] + b_hi[i])) > 2 * tolerance * size:
            return False
        if abs((a_hi[i] - a_lo[i]) - (b_hi[i] - b_lo[i])) > tolerance * size:
            return False
    return True


def coincident_shells(meshes, tolerance=0.05):
    """Pairs of meshes on one rig occupying the same volume (body + underlay)."""
    found = []
    by_rig = {}
    for mesh in meshes:
        rig = _rig_of(mesh)
        if rig is not None and not getattr(mesh, "hide_render", False):
            by_rig.setdefault(rig.name, []).append(mesh)
    for rig_name, group in by_rig.items():
        boxes = {m.name: _bbox(m) for m in group}
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                if not _same_surface(boxes[a.name], boxes[b.name], tolerance):
                    continue
                inner, outer = (a, b) if len(a.data.vertices) < len(b.data.vertices) else (b, a)
                found.append({
                    "kind": "coincident_shell",
                    "mesh": f"{inner.name} in {outer.name}",
                    "rig": rig_name,
                    "pair": [inner.name, outer.name],
                    "detail": (f"{len(inner.data.vertices)} verts share the surface of "
                               f"{len(outer.data.vertices)}; dapple risk where both are "
                               f"drawn"),
                })
    return found


def explain(issues, verbose=True):
    """Print the likely cause of each issue and the next thing to check."""
    lines = []
    for issue in issues:
        cause, check = cause_of(issue)
        lines.append(f"{issue['kind']:16s} {issue['mesh']:24s} cause: {cause}")
        lines.append(f"{'':16s} {'':24s} check: {check}")
    if verbose:
        for line in lines:
            print("EXPLAIN", line)
        if not issues:
            print("EXPLAIN nothing measured - the fault is elsewhere (materials, "
                  "lighting, camera, or the clip)")
    return lines


def transfer_weights(target, source, limit=4):
    """Copy skin weights from `source` by nearest vertex (rest pose, same space)."""
    from mathutils import kdtree

    rig = _rig_of(source)
    bones = {b.name for b in rig.data.bones}
    kd = kdtree.KDTree(len(source.data.vertices))
    for i, v in enumerate(source.data.vertices):
        kd.insert(v.co, i)
    kd.balance()
    for group in list(target.vertex_groups):
        target.vertex_groups.remove(group)
    src_names = [g.name for g in source.vertex_groups]
    dst = {n: target.vertex_groups.new(name=n)
           for n in src_names if n in bones}
    for v in target.data.vertices:
        _, index, _ = kd.find(v.co)
        src = source.data.vertices[index]
        picked = sorted((g for g in src.groups if g.weight > 0.001),
                        key=lambda g: g.weight, reverse=True)[:limit]
        total = sum(g.weight for g in picked) or 1.0
        for g in picked:
            name = src_names[g.group]
            if name in dst:
                dst[name].add([v.index], g.weight / total, 'REPLACE')
    return target
