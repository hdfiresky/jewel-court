"""Blender: build a scene from a JSON spec, end to end.

A spec describes either one character (`parts` + `animation`, the original form) or a
scene of several actors (`actors`, one entry per body, each with its own parts and
clip). Both go through the same assembly, camera, render and report code, so a pair
scene needs no special tooling - only two entries in the spec.

Everything before this module is library code you can call piecemeal; this is the
orchestrator the CLI uses. It runs *inside* Blender (`blender --background --python
.../blender_entry.py -- spec.json`) because importing NIF/HKX needs `bpy`.

Single character:

    {
      "workspace": {"root": ".", "assets": "../poc/assets", "out": "out"},
      "rig": "meshes/actors/character/character assets/skeleton.nif",
      "parts": [{"name": "body", "nif": "..."}],
      "animation": {"hkx": "anim/idlewave.hkx", "skeleton": "anim/skeleton.hkx",
                    "frames": 96, "fps": 24, "cycles": 2, "name": "Wave"},
      "render": {"frames": true, "res": [540, 900], "poster_frame": 30},
      "output": {"blend": "skyrim_rig.blend", "glb": "skyrim_rig.glb",
                 "mp4": "wave.mp4"}
    }

Scene of several actors (each clip is the actor's own half of the animation):

    "actors": [
      {"name": "giver",    "parts": [...], "animation": {"hkx": "anim/pat_a.hkx", ...}},
      {"name": "receiver", "parts": [...], "animation": {"hkx": "anim/pat_b.hkx", ...}}
    ]
"""
import json
import re
import traceback
from pathlib import Path

import bpy

from . import anim, health, rig as rigmod, scene as scenemod
from .config import workspace_from_spec


def _resolve_textures(workspace, nif_paths, verbose=True):
    """Make every referenced DDS available. Needs bethesda_structs, so best-effort."""
    try:
        from .bsa import ArchiveSet
        from .textures import TextureResolver
    except Exception as exc:
        print("textures: skipped (", exc, ")")
        return []
    archives = ArchiveSet(verbose=False)
    resolver = TextureResolver(archives, workspace.assets, verbose=verbose)
    missing_all = []
    for path in nif_paths:
        _, missing = resolver.ensure_for_nif(path)
        missing_all.extend(missing)
    return missing_all


# ------------------------------------------------------------------ assembly
def _import_parts(workspace, master, parts, label=""):
    """Import each part's NIF, drop its armature, bind its meshes to `master`."""
    report, meshes = [], []
    for part in parts:
        path = workspace.asset(part["nif"])
        if not path.exists():
            print("SKIP missing", path)
            continue
        found, leftovers = rigmod.import_meshes(path)
        if not found:
            print("NO MESH", part["name"], path)
            continue
        rigmod.drop(leftovers)
        tag = f"{label}/{part['name']}" if label else part["name"]
        report.extend(rigmod.bind(found, master, tag))
        meshes.extend(found)
        print(f"PART {tag}: {len(found)} mesh(es), "
              f"{sum(len(m.data.vertices) for m in found)} verts")
    return meshes, report


def _clone_meshes(meshes, master, suffix):
    """Copy meshes onto another armature (used when the importer skips a repeat)."""
    clones = []
    for mesh in meshes:
        new = mesh.copy()
        new.data = mesh.data.copy()
        new.name = f"{mesh.name.split('.')[0]}.{suffix}"
        bpy.context.scene.collection.objects.link(new)
        for mod in [m for m in new.modifiers if m.type == "ARMATURE"]:
            mod.object = master
        if not any(m.type == "ARMATURE" for m in new.modifiers):
            new.modifiers.new("Armature", "ARMATURE").object = master
        clones.append(new)
    return clones


def _face_fix(spec, suffix=""):
    """Rebuild every actor's head shader as plain skin.

    A second actor's datablocks are named `FemaleHead.001.Mat` - the numeric suffix goes
    *before* `.Mat`, not after it. Looking only for `<material><suffix>` therefore missed
    it silently, and that actor's face stayed on Skyrim's raw face shader, which renders
    almost black without the runtime tint and sub-surface maps. Match the material name
    with the number in either position so each actor's head is fixed.
    """
    for entry in spec.get("face_fix", [["FemaleHead.Mat", "femalehead.dds",
                                        "femalebody_1.dds"]]):
        material, head, body = entry[:3]
        gain = float(entry[3]) if len(entry) > 3 else 1.7
        if material.endswith(".Mat"):
            stem = material[:-4]
            pattern = re.compile(rf"^{re.escape(stem)}(\.\d+)?\.Mat(\.\d+)?$")
        else:
            pattern = re.compile(rf"^{re.escape(material)}(\.\d+)?$")
        names = [m.name for m in bpy.data.materials if pattern.match(m.name)]
        for name in names or [material + suffix]:
            try:
                rigmod.fix_face_material(name, head, body, gain=gain)
            except Exception as exc:
                print("FACE fix skipped:", name, exc)
        print("FACE fixed", names or [material + suffix])


def _animate(spec, workspace, master):
    animation = spec.get("animation")
    if not animation:
        return None
    return anim.animate(
        master,
        workspace.asset(animation["hkx"]),
        workspace.asset(animation["skeleton"]),
        frames=(int(animation["frames"]) if animation.get("frames") else None),
        fps=int(animation.get("fps", 24)),
        cycles=int(animation.get("cycles", 2)),
        name=animation.get("name", "Wave"),
        speed=float(animation.get("speed", 1.0)),
        src_range=animation.get("source_frames"))


def _scan(actors, report):
    """Measure the assembled scene; never let diagnostics break a build."""
    meshes = [m for a in actors for m in a["meshes"]]
    frame = bpy.context.scene.frame_current
    try:
        issues = health.scan(meshes, frame=frame)
    except Exception as exc:
        print("HEALTH skipped:", exc)
        issues = []
    finally:
        bpy.context.scene.frame_set(frame)
    report["issues"] = issues
    return issues


# ------------------------------------------------------------------ verification
def _verify(actors, glb, rendered):
    meshes = [m for a in actors for m in a["meshes"]]
    out = {"meshes": len(meshes)}
    out["unbound"] = [m.name for m in meshes
                      if not any(mod.type == 'ARMATURE' and mod.object is a["rig"]
                                 for a in actors for mod in m.modifiers)]
    if len(actors) == 1:
        master, action = actors[0]["rig"], actors[0]["action"]
        if action is not None:
            out["action"] = {"name": action.name,
                             "range": [round(v, 1) for v in action.frame_range],
                             "fps": bpy.context.scene.render.fps}
            try:
                out["loop_error_deg"] = round(anim.loop_error(master, action), 3)
            except Exception as exc:
                out["loop_error_deg"] = str(exc)
    else:
        out["actors"] = []
        for actor in actors:
            entry = {"name": actor["name"], "meshes": len(actor["meshes"])}
            if actor["action"] is not None:
                entry["action"] = actor["action"].name
                entry["range"] = [round(v, 1) for v in actor["action"].frame_range]
            out["actors"].append(entry)
    if glb:
        out["glb"] = scenemod.glb_summary(glb)
    out["frames"] = len(rendered)
    return out


# ------------------------------------------------------------------ build
def build_character(spec_path):
    spec_path = Path(spec_path).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    workspace = workspace_from_spec(spec_path, spec)
    print("WORKSPACE", workspace)

    actors_spec = spec.get("actors") or [{"parts": spec.get("parts", []),
                                          "animation": spec.get("animation"),
                                          "name": None}]
    scene_mode = bool(spec.get("actors"))
    part_paths, rig_paths = [], []
    for actor in actors_spec:
        part_paths += [workspace.asset(p["nif"]) for p in actor.get("parts", [])]
        rig_paths.append(workspace.asset(actor.get("rig") or spec["rig"]))
    rig_paths = list(dict.fromkeys(rig_paths))

    if spec.get("resolve_textures", False):
        missing = _resolve_textures(workspace, rig_paths + part_paths)
        if missing:
            print(f"textures: {len(missing)} unresolved, first few: "
                  f"{[Path(m).name for m in missing[:5]]}")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    rigmod.enable_pynifly(workspace.assets)

    report = {"parts": [], "meshes": 0}
    actors = []
    rigs_by_path = {}
    for index, entry in enumerate(actors_spec):
        label = entry.get("name") or ""
        rig_name = f"RIG_{label}" if scene_mode else "RIG"
        rig_path = workspace.asset(entry.get("rig") or spec["rig"])
        # PyNifly refuses to import the same skeleton twice in one session, so later
        # actors that share a skeleton get a copy of the armature instead.
        if rig_path in rigs_by_path:
            master = rigs_by_path[rig_path].copy()
            master.name = rig_name
            bpy.context.scene.collection.objects.link(master)
        else:
            master = rigmod.build_rig(rig_path, name=rig_name)
            rigs_by_path[rig_path] = master
        meshes, part_report = _import_parts(workspace, master, entry.get("parts", []),
                                            label if scene_mode else "")
        if not meshes and actors:
            # the importer will not create the same NIF twice; reuse the first actor's
            meshes = _clone_meshes(actors[0]["meshes"], master, label or str(index))
            print(f"PART {label}: reused {len(meshes)} mesh(es) as copies")
        report["parts"].extend(part_report)
        if not meshes:
            print("NO MESHES for actor", label or index)
            continue
        if not scene_mode:
            rigmod.materials_without_images() and print(
                "WARNING materials without any image:",
                len(rigmod.materials_without_images()))
        _face_fix(spec, suffix=f".{index:03d}" if index else "")
        action = _animate(entry, workspace, master)
        actors.append({"name": label or f"actor{index}", "rig": master,
                       "meshes": meshes, "action": action})

    if not actors:
        raise RuntimeError("nothing was assembled")

    issues = _scan(actors, report)
    if issues:
        print(f"HEALTH {len(issues)} issue(s) - `cli check` prints causes, `cli inspect` "
              f"re-measures the blend")

    all_meshes = [m for a in actors for m in a["meshes"]]
    render = spec.get("render", {})
    view = render["view"] if "view" in render else (315 if scene_mode else "front")
    scenemod.setup(all_meshes, res=tuple(render.get("res", (540, 900))), view=view,
                    elevation=float(render.get("elevation", 0.12)),
                    aim=float(render.get("aim", 0.05)), ortho=render.get("ortho"),
                    light=render.get("light", "default"))
    # where each fault lands on screen, so `cli check` can draw it on the build image
    screen = _screen(all_meshes, issues)
    for issue in issues:
        if issue["mesh"] in screen:
            issue["screen"] = screen[issue["mesh"]]

    outputs = spec.get("output", {})
    blend_path = workspace.output(outputs.get("blend", "character.blend"))
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print("SAVED", blend_path)

    frame_dir = workspace.output("frames")
    rendered = _render(workspace, spec)

    glb = None
    if outputs.get("glb"):
        glb = workspace.output(outputs["glb"])
        glb.parent.mkdir(parents=True, exist_ok=True)
        scenemod.export_glb(glb, actors[0]["rig"])

    report.update(_verify(actors, glb, rendered))
    report_path = workspace.out / "report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("REPORT", report_path)
    keys = ("meshes", "unbound", "action", "loop_error_deg", "glb", "actors")
    print("VERIFY", json.dumps({k: report[k] for k in keys if k in report})[:800])
    return report


# ------------------------------------------------------------------ repair
def _screen(meshes, issues):
    """Where each offending mesh lands in the camera frame, in 0..1 coordinates."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    scene = bpy.context.scene
    cam = scene.camera
    if cam is None:
        return {}
    points = {}
    for issue in issues:
        name = issue["pair"][0] if issue.get("pair") else issue["mesh"]
        obj = bpy.data.objects.get(name)
        if obj is None or obj.type != "MESH" or not obj.data.vertices:
            continue
        total = Vector((0.0, 0.0, 0.0))
        for v in obj.data.vertices:
            total += obj.matrix_world @ v.co
        centre = total / len(obj.data.vertices)
        ndc = world_to_camera_view(scene, cam, centre)
        points[issue["mesh"]] = [round(ndc.x, 4), round(ndc.y, 4)]
    return points


def inspect_existing(spec_path):
    """Measure the saved blend, explain the causes, and render the evidence image.

    Nothing is changed. The still plus the issue list is what a human reads to decide the
    repair: numbers on their own do not show *where* a fault is.
    """
    spec_path = Path(spec_path).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    workspace = workspace_from_spec(spec_path, spec)
    blend = workspace.output(spec.get("output", {}).get("blend", "character.blend"))
    if not blend.exists():
        print("NO BLEND", blend, "- build first")
        return 1
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    render = spec.get("render", {})
    meshes = [o for o in bpy.data.objects
              if o.type == "MESH" and o.name != "Floor"]
    view = render["view"] if "view" in render else (315 if spec.get("actors") else "front")
    scenemod.setup(meshes, res=tuple(render.get("res", (540, 900))), view=view,
                   elevation=float(render.get("elevation", 0.12)),
                   aim=float(render.get("aim", 0.05)), ortho=render.get("ortho"),
                   light=render.get("light", "default"))
    frame = int(render.get("poster_frame", bpy.context.scene.frame_start))
    bpy.context.scene.frame_set(frame)
    print(f"SCAN {len(meshes)} mesh(es) in {blend.name} at frame {frame}")
    issues = health.scan(meshes)
    health.explain(issues)
    screen = _screen(meshes, issues)
    for issue in issues:
        if issue["mesh"] in screen:
            issue["screen"] = screen[issue["mesh"]]
    still = workspace.output(render.get("diagnosis_still", "diagnosis_still.png"))
    scenemod.render_still(still)
    print("DIAGNOSIS_STILL", still)
    report_path = workspace.out / "report.json"
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        report["diagnosis"] = {"frame": frame, "issues": issues, "still": still.name}
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0


def _render(workspace, spec, out_dir=None):
    """Render frames, mp4, poster and contact sheet for the open scene.

    A still is always produced, even when the frame sequence is skipped: an image is the
    cheapest way to see what a build actually assembled, and `--no-render` should still
    tell you whether the scene is worth rendering (`render.still: false` opts out).
    """
    render = spec.get("render", {})
    outputs = spec.get("output", {})
    frame_dir = workspace.output("frames")
    poster = workspace.output(outputs.get("poster", "poster.png"))
    rendered = []
    if render.get("frames", True):
        scenemod.clear_frames(frame_dir)
        rendered = scenemod.render_frames(frame_dir)
        mp4 = workspace.output(outputs.get("mp4", "clip.mp4"))
        scenemod.encode_mp4(frame_dir, mp4, int(bpy.context.scene.render.fps))
        print("MP4", mp4)
        poster_frame = int(render.get("poster_frame",
                                      bpy.context.scene.frame_start
                                      + int(len(rendered) * 0.3)))
        bpy.context.scene.frame_set(poster_frame)
        scenemod.render_still(poster)
        if render.get("contact_sheet", True):
            scenemod.contact_sheet(frame_dir, workspace.output("contact_sheet.png"))
        print("POSTER", poster, "frames", len(rendered))
    elif frame_dir.exists():
        # --no-render keeps the previous frames; report them rather than zero
        rendered = sorted(str(p) for p in frame_dir.glob("*.png"))
    if not render.get("frames", True) and render.get("still", True):
        bpy.context.scene.frame_set(int(render.get("poster_frame",
                                                   bpy.context.scene.frame_start)))
        scenemod.render_still(poster)
        print("POSTER", poster, "(assembly still, frames skipped)")
    return rendered


def render_existing(spec_path):
    """Re-render a saved blend (after `fix`, or with a different resolution)."""
    spec_path = Path(spec_path).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    workspace = workspace_from_spec(spec_path, spec)
    blend = workspace.output(spec.get("output", {}).get("blend", "character.blend"))
    if not blend.exists():
        print("NO BLEND", blend, "- build first")
        return 1
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    render = spec.get("render", {})
    meshes = [o for o in bpy.data.objects
              if o.type == "MESH" and o.name != "Floor"]
    view = render["view"] if "view" in render else (315 if spec.get("actors") else "front")
    scenemod.setup(meshes, res=tuple(render.get("res", (540, 900))), view=view,
                    elevation=float(render.get("elevation", 0.12)),
                    aim=float(render.get("aim", 0.05)), ortho=render.get("ortho"),
                    light=render.get("light", "default"))
    rendered = _render(workspace, spec)
    report_path = workspace.out / "report.json"
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        report["frames"] = len(rendered)
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("RENDERED", len(rendered), "frame(s)")
    return 0


def main(argv):
    if not argv:
        print("usage: blender_entry.py -- <spec.json> [--inspect|--render]")
        return 2
    spec = next((a for a in argv if not a.startswith("--")), None)
    if spec is None:
        print("usage: blender_entry.py -- <spec.json> [--inspect|--render]")
        return 2
    try:
        if "--inspect" in argv:
            return inspect_existing(spec)
        if "--render" in argv:
            return render_existing(spec)
        build_character(spec)
        return 0
    except Exception:
        traceback.print_exc()
        return 1
