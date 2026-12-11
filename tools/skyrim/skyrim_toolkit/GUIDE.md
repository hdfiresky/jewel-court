# Toolkit map - read this before you touch anything

This package is a **box of tools**, not a machine. Every function stands on its own and
can be called from a throwaway probe script; the JSON spec and the CLI are one convenient
*example* of putting the tools in a row, not the only allowed route. Use the piece that
answers your question, change your copy of it, and ignore the rest.

The rule that keeps it useful: **when something is wrong, write a probe, not a patch.**
Nearly every fault documented in `README.md` was found by a 20-line script that printed
numbers or rendered one control image, then fixed once in the module that owned it.

---

## 1. Two environments

| | Host side (plain Python) | Blender side (`bpy` required) |
|---|---|---|
| modules | `bsa`, `textures`, `assets`, `config`, `cli` | `rig`, `anim`, `scene`, `health`, `physics`, `pipeline`, `blender_entry` |
| runs in | your shell / any Python | `blender --background --factory-startup --python your_probe.py` |
| can do | index `.bsa`, read any file inside, copy a DDS out, list meshes, write specs | import NIF/HKX, bind, weight, bake, light, render |

They share nothing but files on disk, so a host script can prepare assets and a Blender
script can consume them - that split is deliberate: Blender startup costs seconds, and
archive work does not need it.

Host call:

```python
from skyrim_toolkit.bsa import ArchiveSet
from skyrim_toolkit.textures import TextureResolver

archives = ArchiveSet()                      # indexes every .bsa once, caches
print(archives.names(match="idlewave", suffix=".hkx"))
```

Blender call (the whole pattern for any probe):

```python
import sys
sys.path.insert(0, r"C:\Users\hdhyd\opencode\3d test")
import bpy
from skyrim_toolkit import scene as scenemod

bpy.ops.wm.open_mainfile(filepath=r"...\pair.blend")
scenemod.setup([o for o in bpy.data.objects if o.type == "MESH"],
               res=(900, 760), view=0, elevation=0.15, ortho=190, light="soft")
```

`blender_entry.py` exists only so the CLI can run `pipeline.py` inside Blender; you never
need it directly.

---

## 2. File map - what each file is for and when to open it

| file | side | it is the tool for | open it when |
|---|---|---|---|
| `bsa.py` | host | reading `.bsa` archives without extracting them all: `ArchiveSet.names / lookup / has / read / extract / resolve`; `texture_refs_in(path)` pulls the DDS paths out of any NIF | a file exists in game but not on disk; you need a list of candidates; you must copy one asset out |
| `textures.py` | host | making a NIF's textures findable by Blender: `TextureResolver.ensure_for_nif / ensure_many / ensure / exists / override` | materials render untextured, or you change a texture and want it re-resolved |
| `assets.py` | host | discovery: `scan_loose_meshes(root)`, `scan_archive_meshes(archives, match)`, `catalog(...)`, `is_skinned(path)` | choosing which NIFs to build from; checking a mesh can be skinned before importing |
| `config.py` | host | paths: `data_dir()`, `cache_dir()`, `Workspace.asset/output`, `workspace_from_spec` | writing a spec, or a probe that should output next to a build |
| `cli.py` | host | the scripted route (`anims`, `meshes`, `extract`, `prepare`, `build`, `report`, `check`, `inspect`, `render`, `--blender`) | you want the whole flow, or a reference for how the tools compose |
| `rig.py` | Blender | bodies: `enable_pynifly`, `import_nif`, `build_rig`, `import_meshes`, `bind(meshes, rig)`, `bounds`, `materials_without_images`, `fix_face_material` | any time a NIF becomes Blender geometry |
| `anim.py` | Blender | clips: `read_skeleton`, `configure_hkx`, `import_hkx`, `bake(frames, fps, cycles, speed, src_range)`, `animate(...)`, `action_fcurves`, `loop_error` | putting Skyrim motion on a rig, retiming it, or checking a loop seam |
| `scene.py` | Blender | pictures: `setup(res, view, elevation, aim, ortho, light)`, `render_frames`, `render_still`, `encode_mp4`, `contact_sheet`, `export_glb`, `glb_summary`, `enable_eevee` | framing a shot, rendering a comparison, shipping a file |
| `health.py` | Blender | damage: `scan(meshes)` → issues, `coincident_shells(meshes)`, `explain(issues)`, `transfer_weights(target, source)` | after any import, before you believe a render |
| `diagnosis.py` | host | the cause table: `CAUSES`, `cause_of(issue)`, `describe(issues)` - what each measured fault usually means and what to check next | you have issues and need a hypothesis that is testable |
| `physics.py` | Blender | secondary motion: `create_chains_from_mesh`, `weight_chain_region`, `weight_to_chains`, `follow_chain`, `bake_jiggle` | skirt/hair hangs stiff; you want the bakeable part of HDT-SMP |
| `pipeline.py` | Blender | the scripted composition of all of the above from a JSON spec (`build_character`, `inspect_existing`, `render_existing`) | you want the repeatable route; read it as an example |
| `blender_entry.py` | Blender | CLI glue only | never, except to see how the CLI starts Blender |

### Function index, by the question you are asking

- *What is in the game?* → `bsa.ArchiveSet.names/lookup`, `assets.catalog`,
  `assets.scan_archive_meshes`, `assets.scan_loose_meshes`
- *Give me this asset on disk.* → `ArchiveSet.read/extract/resolve`,
  `textures.TextureResolver.ensure_for_nif`, `bsa.texture_refs_in`
- *Is this mesh usable?* → `assets.is_skinned`, `rig.import_meshes` +
  `rig.materials_without_images`
- *Put a body on a rig.* → `rig.build_rig`, `rig.bind` (returns the unsupported groups)
- *Put a clip on it.* → `anim.read_skeleton` → `anim.configure_hkx` → `anim.import_hkx`
  → `anim.bake`, or `anim.animate` for all four
- *Did the loop close?* → `anim.loop_error`
- *Is the pose destroyed?* → `health.scan`, then `health.explain`
- *What would cause that?* → `diagnosis.cause_of(issue)`
- *Change the geometry or the weights.* → the primitives: `health.transfer_weights`
  (cloth from body), bone parenting (see `poc/113_pair_parented.py`),
  `physics.weight_to_chains`, `rig.fix_face_material`
- *Show me.* → `scene.setup`, `scene.render_still`, `scene.render_frames`,
  `scene.encode_mp4`, `scene.contact_sheet`
- *Ship it.* → `scene.export_glb`, `scene.glb_summary`

---

## 3. Playbooks

Each one is a route through the tools, not a rule. Skip steps you do not need.

### 3.1 Find and extract (host side, no Blender)

```python
from skyrim_toolkit.bsa import ArchiveSet, texture_refs_in
from skyrim_toolkit import assets

archives = ArchiveSet()
names = archives.names(match="wench", suffix=".nif")       # case-insensitive
nif = archives.resolve(names[0], "poc/assets")              # writes it out, returns path
for ref in texture_refs_in(nif):                            # drive extraction from the NIF
    archives.resolve(ref, "poc/assets")
```

`catalog()` merges loose and archive-only meshes so you can pick by name; `is_skinned`
tells you if the NIF has skinning data before you spend an import on it.

### 3.2 One character, from files to a shot

```python
rig   = rigmod.build_rig(skeleton_nif)             # armature only
parts = rigmod.import_meshes(body_nif)             # + hands/head/clothes...
rigmod.bind(parts, rig)                            # prints unsupported vertex groups
anim.animate(rig, clip_hkx, skeleton_hkx, fps=30, name="Wave")
scenemod.setup(parts, res=(540, 900), view="front")
scenemod.render_frames(".../frames")
scenemod.encode_mp4(".../frames", ".../wave.mp4", 30)
```

`bind` is where NIF interchange breaks things; always follow it with `health.scan`.

### 3.3 Diagnose before you render

`health.scan(meshes)` returns plain dicts - print them, do not trust a picture. Six kinds:

| kind | means | usually |
|---|---|---|
| `no_armature` | mesh has no armature modifier | it will not move at all |
| `lost_groups` | vertex groups with no matching bone | weight silently dropped |
| `orphan_bones` | bones carry weight but have no parent | the part never follows the body |
| `unweighted_verts` | vertices belonging to no bone | spikes, holes in the pose |
| `stretch` | posed edge length vs bind length (`ratio`) | 1.5 flags, 2.2 is bad |
| `coincident_shell` | two meshes share one surface | per-pixel dapple: hide the inner one |

Two thresholds matter: `1.5` flags, `2.2` is bad. A single 3x edge in an extreme pose can
be honest deformation; the same edge at 12x is a weighting fault. Compare against a
control render of the same clip on the un-duplicated character before blaming the rig.

### 3.4 Diagnose, then decide - there is no `repair()`

`health.explain(issues)` (or `diagnosis.describe`) pairs each issue with a cause and the
next thing to check. Then you choose the fix, because they are not interchangeable:

| measurement | plausible answers | how to tell them apart |
|---|---|---|
| `orphan_bones` | parent them to `NPC Pelvis`; or leave them for a physics bake | does any clip key them? if no, parenting is safe |
| `stretch` >= 3x | orphans; cloth on the wrong limb; a genuinely extreme pose | parent first, re-measure: if it drops, it was orphans |
| `lost_groups` | wrong skeleton/body pairing; a partition that is not a bone | diff group names against `rig.data.bones` |
| `coincident_shell` | hide the inner shell; offset it inward; or remove it | hide one and render: if the dapple goes, it was the fight |

If a change makes the number go up, the diagnosis was wrong - revert and probe again. The
primitives are `health.transfer_weights(target, source)`, bone parenting, and the physics
helpers; using them is a decision you document, not a button.

A worked case, `poc/152_pair_scratch_repair.py` (the canonical one, read it as a template):

1. parent the five CME genital bones to `NPC Pelvis` - nothing in a clip keys them, so it
   costs nothing and the membrane at the hips goes;
2. hide the inner `CBBE` shell rather than re-weight it - hiding is safe because the 3BA
   body covers it, while re-weighting makes the two surfaces coincide and the skin dapples.

And deliberately **not** done: re-weighting the dress. It was needed for the applause pose
where the hands meet; applied to the head-pat pose it pulls the skirt panel onto the
thigh and the leg reads as dark cloth. A repair that was right for one clip is a fault in
another - which is exactly why it is not a command.

Before → after on the pair: `orphan_bones 4 → 0`, `stretch 9 → 5`, shells still reported
because they exist; the render then shows skin instead of the dapple.

### 3.5 More than one actor

Two arms (one per actor), each its own clip, both at the origin: Skyrim's pair clips bake
the pairing into the pelvis, so you do not offset anything. `pipeline` does this from
`"actors": [...]`; by hand it is `build_rig` twice, `bind` each actor's parts to its own
armature, `animate` each with its own HKX.

### 3.6 Framing and light, as knobs

`scene.setup(meshes, res, view, elevation, aim, ortho, light)`:

- `view="front"` = the historical one-character shot; otherwise an **azimuth in degrees**
  (`0` camera at +X, `90` = front, `315` front-right)
- `elevation` / `aim` = eye and look-at height as fractions of character height
- `ortho` = pin the framing in world units (otherwise derived from bounds and aspect)
- `light="default"` or `"soft"` (rig turned, key raised, fill lifted)

When faces read wrong, the fix is usually **not** light: check the material first
(`poc/130_face_material_probe.py`).

### 3.7 Physics that can actually be baked

`physics.create_chains_from_mesh` grows chains through a skirt/hair region,
`weight_chain_region` or `weight_to_chains` binds the cloth to them, `bake_jiggle` springs
each chain against the parent's motion. HDT-SMP itself cannot run here - only this bake.

### 3.8 Visual A/B, cheaply

One still per variant, stitched into a sheet, then choose:

```python
for angle in (0, 45, 90, 135, 180, 225, 270, 315):
    scenemod.setup(meshes, res=(600, 760), view=angle)
    scenemod.render_still(f".../cam_{angle:03d}.png")
```

`poc/119_angles.py` → `poc/120_angle_sheet.py`, `poc/123_light_variants.py` →
`poc/124_light_sheet.py` are the working versions. Compare two images numerically before
claiming "nothing changed": `poc/133_frame_diff.py`.

---

## 4. Symptom → first tool

| symptom | probe first | then |
|---|---|---|
| texture missing / magenta | `rig.materials_without_images()` | `textures.TextureResolver.ensure_for_nif` |
| head much darker than neck | `poc/130_face_material_probe.py` (image node count and paths) | `rig.fix_face_material` on **every** duplicate material |
| one actor dark, other fine | material inventory per actor (`poc/138`) | the duplicate's name differs: `X.001.Mat`, not `X.Mat.001` |
| limb stretches / membrane | `health.scan` ratios + `health.explain` | decide: parent orphans, re-weight cloth, or accept pose deformation |
| skin shows a dapple / stipple, same texture both sides | `health.scan` → `coincident_shell` (3BA over CBBE) | hide the inner shell's render, or offset it inward - never re-weight it onto the outer |
| cloth bridged between limbs | weights of the cloth mesh | `health.transfer_weights(dress, body)` |
| cloth stipple over skin | alpha histogram of the diffuse | binary alpha at the image level, not the shader |
| animation too fast / slow | `ffprobe` length vs source frames | `anim.bake(speed=..., src_range=...)` |
| pose wrong bone | `anim.read_skeleton` + bone names in the HKX | `anim.configure_hkx` before import |
| cropped head / feet | bounds vs `ortho_scale` and aspect | `scene.setup(ortho=..., view=...)` |
| faces dark in a pair shot | material, then light sheet | `fix_face_material`, then `light="soft"` |

---

## 5. Gotchas that cost the most time

- **Blender 5.3**: engine id `BLENDER_EEVEE`; F-curves live in action layer/strip
  channelbags (`anim.action_fcurves`); no `FFMPEG` image format (mp4 goes through the
  `ffmpeg` binary); material transparency is `surface_render_method`.
- **PyNifly** will not import the same NIF or skeleton twice in one session - copy the
  armature and clone meshes instead (`pipeline._clone_meshes`).
- **Duplicate datablocks**: the second copy of `FemaleHead.Mat` is `FemaleHead.001.Mat`.
  Any by-name lookup must accept the number on either side of `.Mat`.
- **Sun lamps** point along local -Z; an azimuth change is only visible after a depsgraph
  update, so read `matrix_world` after the render, not before.
- **`ortho_scale`** covers the *larger* render dimension: a landscape frame needs the
  height fitted, a portrait frame the width.
- **AgX view transform** makes unlit areas read much darker than expected - a "black face"
  is often an unlit face, but check the material before blaming the light.

---

## 6. Where the evidence lives

`poc/` is the lab notebook: every probe is kept, numbered, and still runnable. Groups:

| question | scripts |
|---|---|
| first import, axes, one still | `01`, `02`, `03`, `04`, `09`, `16` |
| archives and extraction | `17`, `39`, `41`, `43`-`52` |
| HKX format, skeleton, retime | `42`, `53`-`57`, `79` |
| physics probes and bakes | `58`-`67` |
| outfits, textures, missing detail | `68`-`74`, `80` |
| skin tone | `81`, `83`, `85`-`88` |
| two actors, pairing, skirt weights | `89`-`99`, `102`-`114` |
| health probes (bbox, weights, bone motion) | `101`, `109`, `112`, `116` |
| camera, angle, light sheets | `117`-`129` |
| materials, face fix, layer diffs | `130`-`140` |

When you add a probe, number it, make it print `KEY value` lines, and keep it - the next
person's ten minutes are worth more than the tidiness of the folder.

---

## 7. Extending your copy

- A new spec key should default to today's behaviour, so old specs keep working
  (`render.light`, `render.elevation`, `render.ortho` all do).
- Put the measurement in `health.py`, the cause table in `diagnosis.py`, the orchestrating
  decision in `pipeline.py`; never teach a renderer to change geometry.
- Keep Blender-only imports at the top of Blender-only modules - a host script that imports
  `health` will fail without `bpy`.
- If a tool needs a specific file layout, take the root as an argument; do not read the
  environment unless you are `config.py`.
