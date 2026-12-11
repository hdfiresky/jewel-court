"""Blender: framing, rendering, encoding and export.

Skyrim meshes are in game units (~134 units tall = ~1.9 m, so 1 unit is about
1.4 cm). That matters twice: an orthographic camera is framed from the character's
own bounding box, and lighting uses *sun* lamps, whose irradiance ignores the scene
scale the way a point light's inverse-square falloff does not.
"""
import bpy
import json
import math
import os
import shutil
import struct
import subprocess
from mathutils import Vector


def ffmpeg_exe():
    for candidate in (os.environ.get("FFMPEG"), shutil.which("ffmpeg"),
                      r"C:\ProgramData\chocolatey\bin\ffmpeg.exe"):
        if candidate and os.path.exists(candidate):
            return candidate
    raise RuntimeError("ffmpeg not found; set FFMPEG or put it on PATH")


def enable_eevee(scene):
    for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = engine
            return engine
        except TypeError:
            continue
    return scene.render.engine


def setup(meshes, res=(540, 900), margin=1.12, world=(0.045, 0.045, 0.055),
          view="front", elevation=0.12, aim=0.05, ortho=None, light="default"):
    """Camera, three sun lamps, a floor and a dark world, framed on the character.

    `view="front"` looks down the -Y axis at one character and is the historical
    framing, kept identical. Any other value is an azimuth in degrees: `0` looks down
    -X (two actors standing apart along Y stop overlapping), `90` is the same view as
    "front", `315` looks from the front-right. `elevation`/`aim` place the eye and the
    look-at point as fractions of the character's height, and `ortho` pins the framing
    in world units instead of deriving it from the bounds.
    """
    from .rig import bounds

    lo, hi = bounds(meshes)
    center = (lo + hi) / 2
    height = hi.z - lo.z
    scene = bpy.context.scene

    cam = bpy.data.objects.get("Cam")
    if cam is None:
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    # ortho_scale covers the *larger* render dimension, so the aspect ratio decides what
    # has to fit: a portrait frame must fit the height, a landscape frame the side view's
    # depth. Ignoring this crops feet and heads off pair renders.
    aspect = res[0] / max(res[1], 1)

    def fit(width, height_need):
        if aspect >= 1:
            return max(width, height_need * aspect) * margin
        return max(height_need, width / aspect) * margin

    if view == "front":
        span = fit(hi.x - lo.x, height)
        cam.location = (center.x, center.y + height * 2.0, center.z)
        cam.rotation_euler = (math.radians(90), 0, math.radians(180))
    else:
        angle = math.radians(0 if view == "side" else float(view))
        side = Vector((-math.sin(angle), math.cos(angle), 0.0))
        corners = [Vector((x, y, lo.z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y)]
        corners += [Vector((x, y, hi.z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y)]
        proj = [c.dot(side) for c in corners]
        depth = max(proj) - min(proj)
        dist = max(height, depth) * 2.0
        eye = Vector((center.x + dist * math.cos(angle),
                      center.y + dist * math.sin(angle),
                      center.z + height * elevation))
        look_at = Vector((center.x, center.y, center.z + height * aim))
        span = fit(depth, height)
        cam.location = eye
        cam.rotation_euler = (look_at - eye).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = ortho or span
    scene.camera = cam

    def sun(name, energy, rotation, color, angle=25):
        data = bpy.data.lights.get(name) or bpy.data.lights.new(name, 'SUN')
        data.energy = energy
        data.color = color
        data.angle = math.radians(angle)
        obj = bpy.data.objects.get(name)
        if obj is None:
            obj = bpy.data.objects.new(name, data)
            scene.collection.objects.link(obj)
        obj.data = data
        obj.rotation_euler = tuple(math.radians(a) for a in rotation)
        return obj

    sun("Key", 3.6, (58, 0, -38), (1.0, 0.96, 0.9), 20)
    sun("Fill", 1.0, (72, 0, 62), (0.82, 0.88, 1.0), 45)
    sun("Rim", 2.2, (64, 0, 196), (0.95, 0.97, 1.0), 12)
    if light == "soft":
        # two bodies facing each other: rotate the rig so the key comes from the camera
        # half, raise it until it clears the near body, and lift the fill - faces stay
        # readable instead of falling into brow shadow (`poc\light_variants.png`, C)
        for name in ("Key", "Fill", "Rim"):
            obj = bpy.data.objects[name]
            obj.rotation_euler.z -= math.radians(90)
        key = bpy.data.objects["Key"]
        key.rotation_euler.x = math.radians(40)
        key.data.energy = 3.0
        bpy.data.objects["Fill"].data.energy = 2.2

    floor = bpy.data.objects.get("Floor")
    if floor is None:
        bpy.ops.mesh.primitive_plane_add(size=max(height * 6, 400),
                                         location=(center.x, center.y, lo.z - 0.1))
        floor = bpy.context.active_object
        floor.name = "Floor"
    mat = bpy.data.materials.get("FloorMat") or bpy.data.materials.new("FloorMat")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.16, 0.155, 0.15, 1)
    bsdf.inputs["Roughness"].default_value = 0.75
    if not floor.data.materials:
        floor.data.materials.append(mat)

    enable_eevee(scene)
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.film_transparent = False
    world_data = bpy.data.worlds.get("W") or bpy.data.worlds.new("W")
    scene.world = world_data
    world_data.use_nodes = True
    bg = world_data.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*world, 1)
    bg.inputs[1].default_value = 1.0
    scene.view_settings.view_transform = "AgX"
    print(f"SCENE {res[0]}x{res[1]} ortho={cam.data.ortho_scale:.1f} "
          f"centre={tuple(round(v, 1) for v in center)}")
    return cam


def clear_frames(folder):
    folder = str(folder)
    os.makedirs(folder, exist_ok=True)
    for name in os.listdir(folder):
        if name.lower().endswith(".png"):
            os.remove(os.path.join(folder, name))


def render_frames(folder, start=None, end=None, prefix="f_"):
    """Write `prefix0001.png` ... one render per scene frame."""
    scene = bpy.context.scene
    start = int(scene.frame_start if start is None else start)
    end = int(scene.frame_end if end is None else end)
    os.makedirs(folder, exist_ok=True)
    scene.render.image_settings.file_format = 'PNG'
    paths = []
    for frame in range(start, end + 1):
        scene.frame_set(frame)
        path = os.path.join(folder, f"{prefix}{frame:04d}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        paths.append(path)
    return paths


def render_still(path, frame=None):
    scene = bpy.context.scene
    if frame is not None:
        scene.frame_set(frame)
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return path


def encode_mp4(frames_folder, out_mp4, fps, pattern="f_%04d.png", crf=18):
    cmd = [ffmpeg_exe(), "-y", "-loglevel", "error",
           "-framerate", str(fps), "-i", os.path.join(str(frames_folder), pattern),
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf),
           "-movflags", "+faststart", str(out_mp4)]
    subprocess.run(cmd, check=True)
    return out_mp4


def contact_sheet(frames_folder, out_png, step=12, tile="4x2", scale=270,
                  pattern="f_%04d.png"):
    """A grid of evenly spaced frames, for a quick visual review."""
    cmd = [ffmpeg_exe(), "-y", "-loglevel", "error",
           "-i", os.path.join(str(frames_folder), pattern),
           "-vf", f"select='not(mod(n\\,{step}))',scale={scale}:-1,tile={tile}",
           "-frames:v", "1", str(out_png)]
    subprocess.run(cmd, check=True)
    return out_png


def export_glb(path, rig, floor_name="Floor"):
    for obj in bpy.data.objects:
        obj.select_set(obj.type in {"ARMATURE", "MESH"} and obj.name != floor_name)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB',
                              use_selection=True, export_animations=True,
                              export_skins=True, export_yup=True)
    print(f"GLB {path} {os.path.getsize(path) // 1024} KB")
    return path


def glb_summary(path):
    """Meshes / skins / animations straight out of the GLB's JSON chunk."""
    raw = open(path, "rb").read()
    magic, version, _ = struct.unpack("<4sII", raw[:12])
    if magic != b"glTF":
        raise ValueError("not a GLB")
    offset, doc = 12, None
    while offset < len(raw):
        length, kind = struct.unpack("<II", raw[offset:offset + 8])
        chunk = raw[offset + 8:offset + 8 + length]
        if kind == 0x4E4F534A:
            doc = json.loads(chunk)
            break
        offset += 8 + length
    if doc is None:
        raise ValueError("no JSON chunk")
    return {"glb_version": version,
            "meshes": len(doc.get("meshes", [])),
            "skins": len(doc.get("skins", [])),
            "nodes": len(doc.get("nodes", [])),
            "animations": [a.get("name") for a in doc.get("animations", [])]}
