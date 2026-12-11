import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy

bpy.ops.wm.open_mainfile(filepath=str(HERE / "out/red_sword/red_sword.blend"))
mesh = bpy.data.objects["Character"]
print("objects", [(o.name, o.type) for o in bpy.data.objects])
print("verts", len(mesh.data.vertices), "groups", [g.name for g in mesh.vertex_groups])
group = mesh.vertex_groups["WEAPON"]
count = 0
for v in mesh.data.vertices:
    for g in v.groups:
        if g.group == group.index and g.weight > 0.5:
            count += 1
print("weapon verts", count)
print("selected before", sum(1 for v in mesh.data.vertices if v.select))
print("materials", len(mesh.data.materials), [m.name for m in mesh.data.materials])
