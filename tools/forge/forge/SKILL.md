---
name: forge-v7
description: Create, inspect and revise editable Blender assets, semantic regions, UVs, rigs and animation with direct Python access.
---

# Forge V7

Start with [GUIDE.md](GUIDE.md) for facial fields, guide-based hair, collision inspection, focused overlays, previews and video. The original modeling, rigging, UV, tag and inspection APIs are covered below.

Copy this entire folder as `forge/` beside a project's Python files. Work on that copy. No service, registration, installer or required sequence. The empty initializer keeps imports independent. All functions return or accept ordinary Blender objects. Extend them or call bpy and bmesh directly.

Tested on Blender 4.3.2 with Cycles CPU, Python 3.13, Pillow 11 and NumPy 2.2. Blender must see Pillow for previews, image generation and sheets. Use the matching Python interpreter if installing Pillow. Animation helpers use the 4.3 action API. Start scripts in a spare process. Scene clearing, importing a blend, and cataloguing replace the current scene.

```sh
blender -b --python-exit-code 1 -P build.py
blender -b --python-exit-code 1 -P forge/catalog.py -- . --render --parts --animations --limit 8
```

## Minimal build.py

```python
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
from forge import geom, paint, view, io3d
from forge.tags import Registry, bind
geom.clear()
obj = geom.box("Case", (0,0,0), (2,1,.6), paint.material("Blue","3775AA"), .07)
r = Registry().bulk([("housing", "Outer case", [bind(obj)]),
                     ("corner", "First vertex", [bind(obj,"vertices",[0])])])
r.group("assembly", ["housing","corner"]).save(root/"tags.json")
view.studio()
view.panel(root/"A01.png", (0,0,0), 2.8, 36, 22, (640,480))
io3d.save(root/"case.blend")
io3d.export(root/"case.glb", export_animations=False)
```

## Inspect, correct, compare

Run these examples from the archive root. Replace the sample paths in another project.

```sh
blender -b -P forge/inspect_asset.py -- Lian/Iris/Lian.blend found.json --search nose
blender -b -P forge/inspect_asset.py -- Lian/Iris/Lian.blend hit.json --ref Lian/Iris/portrait.png --pick 320 346
blender -b -P forge/inspect_asset.py -- Lian/Iris/Lian.blend close.png --ref Lian/Iris/portrait.png --rect 305 297 120 90 --scale 3
blender -b -P forge/inspect_asset.py -- Lian/Ink/Lian.blend local --action Guard --tag Arm.L --isolate --view .24 -.14 1.24 1.12 55 --size 260 290 --frames 12 23 2
blender -b -P forge/inspect_asset.py -- Aster/GT/Aster.blend lights.png --tag Nose --mode highlight
blender -b -P forge/inspect_asset.py -- Aster/GT/Aster.blend masks --tag Bonnet --uv
```

A sheet label identifies its original panel stem. Read that PNG's adjacent JSON. Coordinates are panel pixels from the upper left. Use the individual panel dimensions, since a sheet can downsample them. Reopen the matching source revision and restore the frame and action before picking. `view.detail` renders the selected focal-plane rectangle afresh. Perspective recentering can change parallax. `view.pick` returns the first geometric hit including transparent surfaces. Confirm indices on the evaluated mesh before editing a base mesh with topology modifiers. `view.triangulate` accepts two camera dictionaries and corresponding pixel pairs. The returned gap estimates disagreement.

Use `view.panel` with textured, highlight, solid, wire, topology, normals, rig, weight or vertices. Pass a bone name as weight. Vertices writes coordinates and indices, with a limited number of labels. Topology and normal overlays include through-surface detail. The wire shader shows render triangles. Azimuth 0 faces +Y, 90 looks from +X. Span is vertical world extent. Set persp to a focal length in millimetres. `view.studio(scale,angle)` changes the lights. `view.sheet` accepts labelled paths for arbitrary comparisons. `view.sequence` takes an ordered iterable of frames, giving timestamped panels, sheet and GIF. Inspect neighbors before correcting a pose. CLI frame stop is exclusive. Inspect scripts change scene and render settings in memory.

## Source map

- **geom.py** builds meshes, UV grids, rings, sampled surfaces, curves, transported locks and cards. Use edit for a BMesh callback, sculpt for a local falloff, extrude or bevel_edges for regions, proportions or mirror for shape, fit for shrinkwrap, and repair or topology for checks. mod accepts native modifier settings including SMOOTH, SUBSURF and SOLIDIFY. Applying modifiers, remeshing and repair can change indices.
- **tags.py** stores scene JSON and exports snapshots. Use one live Registry, search(), tags, groups, refs(), objects(), select(), rename(), remove(), validate() and save(path). bulk upserts while keeping tag IDs. group replaces a named member list. Bind objects, material/image/action data directly, bones with bind(rig,'bone',bone=name), and vertices, edges, faces or uv loop IDs with bind(obj,kind,ids). Refresh the sidecar after edits. Signatures reject changed connectivity and duplicated IDs. Explicitly review and rebind edited regions. Coordinate edits keep index identity. Avoid reusing copied custom IDs. Use the blend for authoring. GLB import changes some IDs and triangulates faces.
- **motion.py** creates arbitrary head/tail/parent trees, aligns joints, poses limbs with spread, keys armature-axis rotations, auto-skins or applies a world-position weight rule. weights replaces the full mix for selected vertices. transfer copies nearest-surface groups. deformation reports the worst edge stretch and index. trajectory records world TRS. retarget copies rest-relative FK rotations for explicitly mapped compatible rigs. Use pivot and constrain for mechanisms.
- **paint.py** unwraps seams or smart projects, packs, transforms islands, measures single-tile pixel overlap and edge stretch, renders tag masks and layouts, generates images, patches masked areas, projects a camera plate, bakes between objects and builds Principled materials. locate maps world to UV and back using loop triangles. UV coordinates start bottom left. UV mirrors can return multiple hits. project_image uses per-triangle affine interpolation and centre visibility. Use dense geometry near silhouettes. aseprite invokes an optional external executable.
- **io3d.py** imports supported scene formats, packs blends and exports GLB with structural checks. **catalog.py** hashes model bytes, lists loose images and indexes scene statistics in catalogue/. Search loaded JSON via catalog.search(data, term). Remove a cached record when external dependencies change. Preview switches are optional. Per-part limit defaults to 12. Automatic clip sampling targets a single armature or the active scene. Use explicit actions for complex NLA or multiple rigs.
