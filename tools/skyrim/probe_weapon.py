import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "skyrim"))
import bpy
from mathutils import Vector

bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
char = bpy.data.objects["Character"]
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
ev = char.evaluated_get(deps)
mesh = ev.to_mesh()
groups = {g.index: g.name for g in char.vertex_groups}
boxes = {}
for v in mesh.vertices:
    for ge in v.groups:
        name = groups.get(ge.group, "?")
        if ge.weight < 0.5:
            continue
        p = v.co
        if name not in boxes:
            boxes[name] = [p.copy(), p.copy()]
        else:
            lo, hi = boxes[name]
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
for name in ("WEAPON", "SHIELD", "NPC Hand.R", "NPC Hand.L", "NPC Pelvis", "NPC Head"):
    if name in boxes:
        lo, hi = boxes[name]
        print("BOX", name, tuple(round(v, 1) for v in lo), tuple(round(v, 1) for v in hi))
print("MATS")
for i, mat in enumerate(char.data.materials):
    verts = [v for p in char.data.polygons if p.material_index == i for v in p.vertices]
    if not verts:
        continue
    pts = [mesh.vertices[j].co for j in set(verts)]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    print("  ", mat.name, tuple(round(v, 1) for v in lo), tuple(round(v, 1) for v in hi))
ev.to_mesh_clear()
