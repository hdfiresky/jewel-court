# skyrim_toolkit

Take **any Skyrim body, any texture and any animation** into Blender, reproducibly.

This is a **toolbox, not a pipeline**: every function is meant to be called from your own
short script, in whatever order the problem needs. The spec + CLI below is one worked
example of putting the tools in a row.

> **Start with [GUIDE.md](GUIDE.md)** - it maps every file and function to the question it
> answers (find, extract, import, animate, frame, diagnose, export), with the
> playbooks and the symptom → probe table.

The toolkit is the generalisation of the `poc/` experiment: the same steps, but
addressable by name, driven by a JSON spec, with the asset-specific hacks replaced by
rules.

```
skyrim_toolkit/
  config.py    Data folder, cache, workspace (assets/ + out/)
  bsa.py       .bsa archive index, lookup, extraction (DDS / NIF / HKX)
  assets.py    find meshes; skin-ability; loose-first catalog
  textures.py  resolve a NIF's textures, extracting BSA-only ones
  rig.py       (Blender) import NIF parts, bind to one armature, face shader fix
  anim.py      (Blender) import Skyrim HKX animation, re-time, bake, loop check
  scene.py     (Blender) camera/lights/floor, frames, mp4/sheet, GLB, GLB summary
  health.py    (Blender) measure damage: orphans, torn weights, coincident shells
  physics.py   (Blender) bone-chain secondary motion you can bake
  pipeline.py  (Blender) spec -> assembled character + animation + outputs
  diagnosis.py every issue kind -> likely cause + what to check (no Blender)
  cli.py       host front end (anims / meshes / extract / prepare / build / check / inspect)
  blender_entry.py   what `blender --background --python` calls
  GUIDE.md     the map: tool, question it answers, playbooks, gotchas
```

## Requirements

* Windows with Skyrim Special Edition data (`Data\*.bsa`).
* Blender 5.x with the **PyNifly** add-on (`io_scene_nifly`). It reads NIF *and*
  hk_2010 HKX animation natively - no hkxcmd.
* System Python for the host half: `pip install bethesda_structs lz4`
  (`bethesda_structs` parses the BSA index; `lz4` inflates the entries).
* `ffmpeg` for mp4/contact sheets (found on PATH, `FFMPEG`, or chocolatey).

Environment overrides: `SKYRIM_DATA`, `SKYRIM_CACHE`, `SKYRIM_WORKSPACE`, `BLENDER`,
`FFMPEG`.

## Quickstart

```powershell
cd "C:\Users\hdhyd\opencode\3d test"

# what animations exist?
python -m skyrim_toolkit.cli anims --match "wave|greet|salute"

# what meshes exist (workspace copies first, then archives)?
python -m skyrim_toolkit.cli meshes --match "wench|body" --limit 20

# copy files out of the archives into the workspace
python -m skyrim_toolkit.cli extract "meshes\clothes\wench\wenchoutfitf_1.nif"

# resolve every texture a spec needs (fills assets\ with BSA-only DDS)
python -m skyrim_toolkit.cli prepare skyrim_toolkit\examples\character.json

# assemble + animate + render + export
python -m skyrim_toolkit.cli build skyrim_toolkit\examples\character.json

# what did the build measure as wrong, and what does each fault usually mean?
python -m skyrim_toolkit.cli check skyrim_toolkit\examples\character.json

# re-measure the saved blend in Blender (same numbers, plus causes, no changes)
python -m skyrim_toolkit.cli inspect skyrim_toolkit\examples\character.json
```

Three worked examples ship with the toolkit, each a different outfit, hairstyle and
animation, all on the same rig:

| Spec | Look | Animation |
|---|---|---|
| `examples/char_wench.json` | wench outfit, `Acid` hair | `IdleWave` |
| `examples/char_bandit.json` | bandit leather, `Acerola` hair | `IdleSalute` |
| `examples/char_knights.json` | Knights of the Nine plate, `911` hair | `NPC_Applaud2` |
| `examples/pair_headpat.json` | two actors, wench outfit | OStim `StandingHeadPatting` |

`build` runs Blender headless, prints its log, and writes `out\report.json`:

```json
{ "meshes": 13, "unbound": [], "action": {"name": "Wave", "range": [1, 96], "fps": 24},
  "loop_error_deg": 0.04,
  "glb": {"meshes": 13, "skins": 1, "animations": ["Wave"], "nodes": 561} }
```

## Handing a render to the user

The user reads the chat, not the filesystem: a bare `C:\...\out\knights\applaud.mp4`
is a dead end, while a link they can click opens the clip. So publish renders the
same way every time - copy the mp4 into one flat folder (`exports\` next to the
toolkit) and list it as a `file:///` link, one line each:

```
C:\Users\hdhyd\opencode\3d test\exports\applause.mp4
```

- [wave.mp4](file:///C:/Users/hdhyd/opencode/3d%20test/exports/wave.mp4) — wench, 98 f, 4.08 s, 0.29 MB
- [salute.mp4](file:///C:/Users/hdhyd/opencode/3d%20test/exports/salute.mp4) — bandit, 96 f, 4.00 s, 0.37 MB
- [applause.mp4](file:///C:/Users/hdhyd/opencode/3d%20test/exports/applause.mp4) — knights, 95 f, 3.96 s, 0.55 MB

The shape is `[<file>.mp4](file:///<absolute path with %20 for spaces>) — <character>,
<N> f, <T> s, <S> MB`. Spaces in the path must be `%20` or the link breaks. Take the
numbers from the file, not from the render log - a stale mp4 left beside a new one is
how a wrong duration gets reported:

```
ffprobe -v error -select_streams v:0 -count_frames \
  -show_entries stream=nb_read_frames,duration -of csv=p=0 "<file>.mp4"
```

No HTTP server is needed (and starting one is not wanted); `file:///` links work
directly. Keep each character's own mp4 in its `out\<name>\` folder as well - that is
the build output, `exports\` is just the flat copy for reading.

## Two actors (OStim pairs)

OStim 2P scenes are not one clip that drives two bodies. Every stage ships one HKX
per actor - `OStim2PStandingHeadPattingMF_S1_0.hkx` (giver) and `..._S1_1.hkx`
(receiver) - and the pairing is baked *into the pelvis*, not placed by the game:

| | `NPC Root` | `NPC Pelvis` (frame 45) |
|---|---|---|
| actor 0 | 0, 0, 0 | 0, 21.5, 69.9 |
| actor 1 | 0, 0, 0 | 0, 62.6, 67.1 |

Both roots sit at the origin with identity rotation, so two rigs built at the same
origin each playing their own clip land in the right relationship (41 units apart,
face to face) with no manual offset. That is why the pair can be rendered in
Blender at all.

```python
anim.import_hkx(rig_a, clip_dir / "OStim2PStandingHeadPattingMF_S1_0.hkx", bones)
anim.import_hkx(rig_b, clip_dir / "OStim2PStandingHeadPattingMF_S1_1.hkx", bones)
```

Practical notes:

* match the stage suffix (`_S1_` with `_S1_`) and the actor suffix (`_0` with `_1`);
  mixing stages puts the hands in the wrong place;
* only some stages ship both actors - S2-S4 of that scene have no `_1` file, so the
  partner holds its previous clip;
* both rigs need the same `PYN_HKX_BONES`; the clips are 30 fps positional tracks
  like any Skyrim HKX;
* outfits are authored against the idle pose, not against OStim's poses. The wench
  dress - weighted to the pelvis and legs - stretches into a flat panel when a clip
  crosses the arms in front of the body (`poc\receiver_solo.png` shows it on an
  un-duplicated character, so it is the clipping, not the pairing); armour and
  close-fitting clothes survive pair clips far better;
* `poc\92_two_actor.py` / `93_two_actor_clip.py` demonstrate it by duplicating one
  character. A real pair wants two different characters (male from HIMBO + female),
  which the pipeline does not build yet - it assumes a single `RIG`.

## Why the pelvis tears (3BA body)

The 3BA body NIF is not one mesh. It ships `3BA`, `3BA_Vagina` and `3BA_Anus`, and
the vagina mesh (1 905 verts) is weighted onto five bones that are **parentless in
both `femalebody_1.nif` and `skeleton.nif`**:

```
VaginaB1  VaginaDeep1  Clitoral1  NPC L Pussy02  NPC R Pussy02     parent = None
```

In game those are driven by HDT-SMP / CBPC, not by animation. An OStim clip keys 94
bones and **none of the five**, so on our rig they never leave their rest transform:
the mesh stays in world space while the pelvis leans, and its edges stretch into the
flat sheet seen at hip height (measured: the mesh reaches y = 36.8 while the body stops
at 44.3). The anus mesh is unaffected because `NPC L/RB/T Anus2` *are* parented into
the pelvis chain.

```python
# one-time fix, applies to every clip afterwards
bpy.ops.object.mode_set(mode='EDIT')
for name in ("VaginaB1", "VaginaDeep1", "Clitoral1", "NPC L Pussy02", "NPC R Pussy02"):
    bone = rig.data.edit_bones[name]
    if bone.parent is None:
        bone.parent = rig.data.edit_bones["NPC Pelvis"]
bpy.ops.object.mode_set(mode='OBJECT')
```

Equivalently, transfer weights from `3BA` onto the mesh (what `poc\102_pair_fixed.py`
does); parentless bones then carry no weight at all. `poc\113_pair_parented.py` shows
the parenting route and the fixed render.

The dress has a separate, authored problem: `WenchTorso` weights part of its bodice and
armbands to `NPC Forearm*` / `ForearmTwist*`, which is correct for a bracelet and wrong
for cloth spanning the chest - bring the hands together and the cloth bridges into a
panel. Nearest-vertex weight transfer from the body fixes that too.

## Skin tone

Skin is just texture: the body, hands and head read their colour from four diffuse
maps that `prepare` copied into `assets` (`femalebody_1`, `femalebody_etc_v2_1`,
`femalehands_1`, `femalehead`). Skyrim's own tints are applied by the game at
runtime, so an imported character keeps whatever the archive's base diffuse holds -
here a tanned tone.

`poc\81_tint_skin.py` pales them. It blends each diffuse toward a pale peach rather
than raising a gamma curve (a curve that lifts the midtone band also clips every
highlight to flat white) and keeps the originals beside them:

```
python poc\81_tint_skin.py                    # whiten 0.5 toward (255,216,204)
python poc\81_tint_skin.py --whiten 0.35      # subtler
python poc\81_tint_skin.py --restore          # put the archive textures back
```

Re-running is safe: the tint always re-derives from `*.dds.orig`, so changing the
number does not compound. Two caveats:

* the change is **global** - every character shares one body texture, so they all
  pale at once. Per-character tone would need a copy of the diffuse per spec;
* only diffuse maps are touched; `_n`, `_s` and `_msn` stay as authored, which keeps
  the skin's detail and sheen;
* writing DDS from Pillow is uncompressed (~12 MB per 2048 map instead of 5 MB), and
  the head/body balance still comes from `face_fix` - raise or lower its `gain` if
  the face ends up brighter than the neck after a tint.

## Scenes with several actors

A spec either describes one character (`parts` + `animation`) or a scene (`actors`, one
entry per body). Nothing else changes: same assembly, same camera code, same report.

```json
{
  "rig": "meshes/actors/character/character assets/skeleton.nif",
  "actors": [
    {"name": "giver",    "parts": [ ... ], "animation": {"hkx": "anim/ospat_giver.hkx",
                                                         "name": "HeadPat", "fps": 30}},
    {"name": "receiver", "parts": [ ... ], "animation": {"hkx": "anim/ospat_receiver.hkx",
                                                         "name": "HeadPatReceived", "fps": 30}}
  ],
  "render": {"view": 0, "elevation": 0.15, "aim": 0.045, "ortho": 190,
             "res": [900, 760]},
  "output": {"blend": "pair.blend", "glb": "pair.glb", "mp4": "headpat.mp4"}
}
```

* each actor gets its own armature (`RIG_<name>`) and its own clip, so two actors can
  play two different HKX at once;
* `render.view` is `front` for one character and an azimuth in degrees for a scene:
  `0` looks down -X (actors standing apart along Y stop overlapping), `90` equals
  `front`, `315` looks from the front-right. `elevation` and `aim` place the eye and the
  look-at point as fractions of character height, and `ortho` pins the framing in world
  units when a fixed shot matters (`poc\angle_sheet.png` compares eight azimuths with the
  lights fixed). Camera height is what decides whether faces are lit: at eye level the
  key light hides under the brow, slightly above it reaches them;
* an actor may override `rig` (HIMBO male + CBBE female, for instance);
* `examples/pair_headpat.json` is the worked pair: two OStim halves of
  `StandingHeadPatting`, one side camera, one mp4.

## Diagnosing damage

Every build measures the assembled meshes and records what is wrong in `report.json`
under `issues`. The faults are the ones that used to be found by staring at a render:

| kind | meaning | usually because |
|---|---|---|
| `orphan_bones` | weighted bones with no parent never follow the pelvis | HDT-SMP/CBPC drives them at runtime |
| `lost_groups` | vertex groups with no matching bone: that weight is ignored | NIF from another body mod/race |
| `stretch` | an edge grows far past its bind length in the pose (the visible tear) | orphans, cloth weighted to the wrong limb, extreme pose |
| `unweighted_verts` | vertices with no weight at all | import/group loss |
| `no_armature` | mesh with no armature modifier | bind failed |
| `coincident_shell` | two meshes share one surface (3BA over CBBE) | both drawn: per-pixel dapple on the skin |

```
python -m skyrim_toolkit.cli check   examples/pair_headpat.json   # issues + causes, no Blender
python -m skyrim_toolkit.cli inspect examples/pair_headpat.json   # same, measured on the blend
python -m skyrim_toolkit.cli render  examples/pair_headpat.json   # redraw from the saved blend
```

**There is deliberately no automatic repair.** The right fix depends on the asset -
parent the orphan bones, hide the inner shell, re-weight the cloth, bake the chain - and a
guess that is wrong turns one fault into two. This toolkit's value is the measurement and
the cause table (`health.CAUSES` / `diagnosis.CAUSES`), so the repair can be invented and
checked one scene at a time. `health.transfer_weights(target, source)` and the bone
parenting shown in `poc/113_pair_parented.py` are the primitives, not a policy.

A worked example of why that matters: the same measurement that flagged the pair's
orphans also flags `coincident_shell CBBE in 3BA`. Re-weighting the inner CBBE shell onto
3BA (what an "automatic repair" did) makes the two coincide exactly, and the receiver's
thigh turns from skin into a grey dapple - the shell fight, not a colour change.
`poc/152_pair_scratch_repair.py` is the same scene repaired from the diagnosis and
nothing else: parent the five CME bones to `NPC Pelvis`, hide the inner shell. It takes
`orphan_bones` 4 -> 0 and `stretch` 9 -> 5. It deliberately does **not** re-weight the
dress: that was right for the applause pose and wrong here, where it pulls the skirt
panel onto the thigh and the leg reads as dark cloth.

## The spec

Paths are relative to the spec file; `assets` points at a folder that mirrors the
game's `Data` (so textures resolve without rewriting material paths).

```json
{
  "workspace": { "root": ".", "assets": "../../poc/assets", "out": "out" },
  "rig": "meshes/actors/character/character assets/skeleton.nif",
  "parts": [
    { "name": "body",  "nif": "meshes/actors/character/character assets/femalebody_1.nif" },
    { "name": "dress", "nif": "meshes/clothes/wench/wenchoutfitf_1.nif" }
  ],
  "face_fix": [["FemaleHead.Mat", "femalehead.dds", "femalebody_1.dds"]],
  "animation": { "hkx": "anim/idlewave.hkx", "skeleton": "anim/skeleton.hkx",
                 "frames": 96, "fps": 24, "cycles": 2, "name": "Wave" },
  "render": { "frames": true, "res": [540, 900], "poster_frame": 30 },
  "output": { "blend": "skyrim_rig.blend", "glb": "skyrim_rig.glb", "mp4": "wave.mp4" }
}
```

* `parts` - any number; each NIF's armature is discarded and its meshes rebound to
  `rig` by bone name. Unsupported vertex groups (`SBP_*` BodySlide markers, a few
  3BA-only bones) are reported in the report and left rigid.
* `animation` - playback is at **natural speed**: one output second plays one source
  second, so a 7.4 s applause is not squeezed into 2 s. `fps` is the output rate,
  `cycles` repeats the clip, and `frames` is optional - leave it out and the length
  follows the source. `speed` overrides the rate (0.5 = half speed) and
  `source_frames: [1, 120]` trims a long clip to the part you want. `name` is the
  action name. A trimmed clip need not loop perfectly; `report.json` measures the
  first/last pose difference (`loop_error_deg`) so the seam is visible rather than
  assumed.
* `face_fix` - optional; scales the head diffuse to the body texture's mean
  brightness, because Skyrim's face shader relies on plugin-supplied tint masks. It is
  applied to **every** actor's head, matching the numeric duplicate suffix (`FemaleHead.Mat`
  and `FemaleHead.001.Mat`) - missing one leaves that face nearly black.
* `render.frames: false` (or `--no-render`) assembles and exports without rendering.

## Library use

Host side (plain Python):

```python
from skyrim_toolkit.bsa import ArchiveSet
from skyrim_toolkit.textures import TextureResolver

archives = ArchiveSet()                       # indexes every .bsa once, caches the index
print(archives.names(match="idlewave", suffix=".hkx"))
dds = archives.resolve(r"textures\clothes\wench\WenchOutfit.dds", "work/assets")
resolver = TextureResolver(archives, "work/assets")
resolver.ensure_for_nif("work/assets/meshes/clothes/wench/wenchoutfitf_1.nif")
resolver.override(r"textures\clothes\wench\WenchOutfit.dds", "my_texture.dds")  # any texture
```

Blender side (inside a script run with `blender --background --python`):

```python
from skyrim_toolkit import anim, rig, scene

rig.enable_pynifly("work/assets")
master = rig.build_rig("work/assets/meshes/actors/character/character assets/skeleton.nif")
meshes, leftovers = rig.import_meshes("work/assets/meshes/clothes/wench/wenchoutfitf_1.nif")
rig.drop(leftovers)
rig.bind(meshes, master, "dress")

anim.animate(master, "work/assets/anim/idlewave.hkx",
             "work/assets/anim/skeleton.hkx", frames=96, fps=24, cycles=2)
scene.setup(meshes)
scene.render_frames("work/out/frames")
```

## Physics (skirt / hair chains)

HDT-SMP is an SKSE plugin: it runs inside the game, and a baked GLB cannot run it.
What *can* be reproduced is what it moves - the chain bones - simulated as damped
springs in Blender and baked into the action. `skyrim_toolkit/physics.py` does that,
in the three steps HDT also needs:

```python
from skyrim_toolkit import physics

# a hairstyle that is rigidly weighted to the head has no chains at all
chains = physics.create_chains_from_mesh(rig, hair_mesh, "NPC Head", count=3, segments=2)
physics.weight_chain_region(rig, hair_mesh, chains, "NPC Head")

# a skirt whose chains the skeleton already has only needs the weights re-cut
chains = [physics.follow_chain(rig, n) for n in
          ("SkirtFBone01", "SkirtBBone01", "SkirtBone01.L", "SkirtBone01.R")]
physics.weight_to_chains(rig, dress_mesh, chains, top_z=72.0, fade=9.0)

physics.bake_jiggle(rig, action, chains, "NPC Pelvis", fps=24,
                    stiffness=30, damping=6, inertia=0.8, limit_deg=10)
```

Try it on a built scene (drives the chains with a test action, because the wave itself
barely moves the head or hips):

```powershell
blender --background --factory-startup --python skyrim_toolkit\examples\physics_demo.py `
  -- hair  skyrim_toolkit\examples\out\skyrim_rig.blend
```

Modes: `hair` (create chains), `skirt` (re-cut weights onto the four skirt chains),
`body` (spring 3BA's own `L/R Breast00..04` chains; garments hidden so the deformation
is visible).

Measured results on this content:

* **hair** - works cleanly. 3 chains x 2 bones through the bob, ~2-5 deg of lag, no
  tearing; the GLB carries the extra bones and their keyframes.
* **3BA body** - works without touching weights: the mesh is already weighted to
  `L/R Breast01..03`, so springing the five-bone chains straight from the chest
  deforms the bust correctly. Amplitude follows the driver: a 3 deg torso bob gives
  a few degrees per bone, which accumulates down the chain.
* **skirt** - the motion works (hem follows the four chains), but there is **no
  collision** in a baked solve, so legs show through the slit and the panel can tear
  where weights change fast. HDT solves that with capsules and an XML per outfit; here
  it needs either authored weights that understand the slit, or a Blender cloth bake.
  Treat the skirt case as a starting point, not a finished garment.

Also worth knowing: this install has FSMP installed but its `hdtSkinnedMeshConfigs`
folder holds only engine settings, no per-outfit XML - so these clothes are not
HP-simulated in game either. The chains the skeleton carries (`SkirtF/BBone*`,
`SkirtBone*.L/R`) are 3 segments each, which is what the bake uses.

## Where the content comes from (this install)

Four locations explain everything that can be built here:

| What | Path |
|---|---|
| game data (read-only) | `C:\Games\The Elder Scrolls - Skyrim - Special Edition\Data` |
| load order + plugins | `%APPDATA%\Vortex\skyrimse\profiles\HJ96nNaUZg\{loadorder.txt, plugins.txt}` |
| deployed mods, one folder each | `%APPDATA%\Vortex\skyrimse\mods\<Name>-<id>-<version>-<timestamp>` |
| our workspace (Data-shaped) | `poc\assets`, built output in `skyrim_toolkit\examples\out\<name>` |

`Data` shows the *winner* of every file conflict; a mod folder shows the candidates the
load order rejected. Reading both is how a "missing" texture gets explained. OStim clips
live inside their mods, e.g. `OStim Standalone-98163-…\meshes\actors\character\animations\OStim\`.

`loadorder.txt` / `plugins.txt` say what is actually installed, and that decides which
bodies/outfits can be built at all:

* **Body**: `CBBE.esp`, `3BBB.esp`, `RaceMenuMorphsCBBE.esp`, `XPMSE.esp` - one 3BA
  body (`skeleton.nif` + `femalebody_1.nif`, 547 bones), so every character shares the rig.
* **Hair**: `KS Hairdo's.esp` - hairstyles are loose NIFs under
  `meshes\KS Hairdo's\`, each usable as a part.
* **Character assets**: `OStimCommunityResource.esp` - the head, eyes, brows, mouth and
  hair scalps under `OCR_npcasset\` that every build uses. OStim itself ships no clothes.
* **Skin**: five complexion sources are installed (`Bijin Skin`, `Diamond Textures` on
  the Fair Skin Complexion base, CBBE's own, `Botox`, OStim's 3BA set) but only the
  deployed one is visible in `Data` - **Bijin Skin wins** (mean rgb 107, 89, 82). Botox
  additionally ships per-race folders, but only `femalehead_msn.dds` normal maps.
* **CC content**: `ccmtysse001-knightsofthenine.esl` - the plate outfit used in the
  third example comes from the Creation Club archive, which is why its textures
  resolve without any mod-installed textures folder.
* **No armour/clothing mod**: every female outfit is vanilla/CC geometry fitted to
  CBBE by those body mods, including the wench outfit (`meshes\clothes\wench\`).
* **Animations**: vanilla HKX in the archives, plus the OStim ecosystem in mod folders -
  ~7 600 clips of which only ~40 are solo.

Consequences worth knowing:

* outfit names come from the archives, not a mod folder, so `meshes --match` is the
  reliable way to find them;
* a mesh whose texture is only in `Botox SE.bsa` (over the index size limit) is still
  usable because `read()` scans that archive by name - case-insensitively, since the
  stored name may not match the case the NIF uses;
* nothing in this load order supplies HDT-SMP configs, so skirts/hair get their motion
  from `physics.py` rather than from a plugin XML that does not exist here.

## Field notes: what was easy, what was hard, what to do when

### Easy - worked on the first attempt

* **Archives.** Indexing 80 BSAs (56 507 names, cached) and pulling NIF/DDS/HKX out by
  name is a solved problem; `prepare` then makes every texture a NIF names available on
  disk, so a build either finds it or reports it.
* **Binding.** PyNifly imports a NIF, we drop its armature and rebind the meshes to the
  shared rig by bone name: 13-16 meshes per character, `unbound: []` every time.
* **Animations.** PyNifly decodes Skyrim SE HKX natively, so the hand motion was in the
  file - no converter, no retargeting.
* **Making another character.** Different outfit, hair and clip is a spec edit, not code.
* **Verification.** Every build states its own result: mesh count, unbound list, action
  range, `loop_error_deg`, GLB JSON summary, rendered frame count.

### Hard - and the step that actually solved it

| Problem | Symptom | What found it | What fixed it |
|---|---|---|---|
| textures sit inside BSAs | outfit renders white | `prepare` listing unresolved names | BSA index + extract |
| 1.9 GB archive cannot be indexed | `BanditF.dds` "missing" while present | mmap scan by file name | name scan; made case-insensitive when the stored case differed |
| head much darker than neck | brown face, pale neck | side-by-side render | `face_fix`: scale head diffuse to the body's mean |
| animation plays too fast | applause 3.7x speed | `ffprobe` length vs the source clip's 221 frames | natural-speed bake + `speed` / `source_frames` |
| HDT-SMP cannot run in Blender | skirt and hair frozen | reading what the plugin is (SKSE, runtime) | spring bake on the chain bones, opt-in |
| flat sheet at the pelvis | membrane across the hips | per-mesh bbox in the pose: `3BA_Vagina` reached y=36.8 while the body stopped at 44.3 | 5 parentless CME bones parented to `NPC Pelvis` |
| dress bridges the arms | flat panel between the hands | control render of the same clip on the un-duplicated character | weights transferred from the body |
| cloth stipple over the legs | dithered skin | alpha histogram of the diffuse (mean 238 = 93 % opaque) | binary alpha on the dress texture |
| two actors clip through each other | bodies interpenetrating | root-motion probe: root at origin, pelvis offset 21.5 vs 62.6 | pairing is baked into the clip; both rigs at the origin |
| pair render crops head and boots | framing tighter than the character | `ortho_scale` covers the *larger* render dimension, so a 900x760 frame fit the width and lost 134 units of height | aspect-aware framing, plus `elevation`/`aim`/`ortho` knobs in the spec |
| one actor's face reads dark on pair shots | usually *not* lighting: the second actor's head kept Skyrim's raw face shader (see "second actor's face almost black" below) | material probe: `FemaleHead.Mat` had 1 image node, `FemaleHead.001.Mat` had 4 | fix the material lookup first; only then tune lights (`poc\angle_sheet.png`, `poc\light_variants.png`) |
| Blender 5.3 API drift | engine id, F-curve access, no FFMPEG | the error messages themselves | `BLENDER_EEVEE`, action layers, ffmpeg subprocess, `DITHERED`/`BLENDED` |

### Steps that helped, in the order they earn their keep

1. **One decisive probe per question.** A tiny Blender script that prints numbers -
   bone parents, group-to-bone mapping, per-mesh bbox in the pose, root/pelvis translation
   per frame - beats ten screenshots. Most of the table above was answered in one run.
2. **A control render.** When the duplicate actor looked ghostly, the same clip on a
   single un-duplicated character settled "duplication vs assets" in one image.
3. **Never trust the log.** `ffprobe` for frames/duration, the GLB JSON chunk for
   skins/animations, `loop_error_deg` from the action - summaries are claims, artifacts
   are evidence.
4. **Keep the originals.** Tints and alpha edits keep `*.dds.orig` and re-derive from it;
   `poc\` scripts are the record of how each bug was found.
5. **Isolate one variable.** Hiding a single mesh identified the pelvis membrane by
   bbox instead of by eye.
6. **Turn every finding into code.** `health.scan` now measures orphan bones, lost
   groups and edge stretch, so the next character is diagnosed in the build log instead
   of in a render.

### Beneficial at which point

| Step | Do it when | Why it pays |
|---|---|---|
| read `loadorder.txt` / `plugins.txt` | before choosing outfit, hair or clip | says what exists and which texture mod wins |
| `anims` / `meshes` | discovery | names live in archives, not folders |
| `extract` | before adding a new part | workspace copies are preferred over the archives |
| `prepare` | before the first build | fills BSA-only DDS; `0 unresolved` means no white parts |
| `build` | every iteration | assembles, animates, renders, exports, measures |
| `check` | after a new part or clip | catches orphan bones and tearing before you watch frames |
| `inspect` | after `check` reports something | re-measures the blend in Blender and prints the cause of each fault |
| `render` | after a manual repair, or at a new size | redraws frames/mp4/poster from the saved blend |
| skin tint | once, at asset level | global to every character, reversible |
| physics bake | only for clips that move those bones | no collision, so it costs realism |
| `actors` + side camera | any multi-actor scene | a front camera stacks actors standing along Y |


## Rules this toolkit encodes (learned the hard way)

| Symptom | Cause | What the toolkit does |
|---|---|---|
| Textures vanish silently | PyNifly resolves `textures\...` only against `sky_texture_path_1`; BSA-only DDS never exist | `prepare` extracts every referenced DDS into the workspace; materials without images are reported |
| Material dies on `//textures/gray.dds/` | trailing slash in the NIF path raises inside path handling | extractor strips slashes; watch for "materials without any image" in the log |
| Animation plays at the wrong speed | Skyrim HKX is 30 fps, and a fixed output length re-times the clip | the bake converts source seconds to output frames at speed 1.0; `speed` and `source_frames` are explicit knobs |
| Animation moves the wrong bones | Skyrim tracks are positional; the file has no bone names | `PYN_HKX_BONES` is set from `skeleton.hkx` before import |
| HKX import refuses | file is hk_2014 (FO4) or a skeleton, not hk_2010 | check the log line "neither a Skyrim (hk_2010) nor a Fallout 4" |
| Head far darker than the neck | Skyrim face shader expects runtime tint/masks | plain Principled + diffuse scaled to the body texture |
| Second actor's face almost black, first actor's fine | PyNifly names the duplicate `FemaleHead.001.Mat`, so a `<material><suffix>` lookup misses it and that head keeps the raw face shader | `_face_fix` matches the numeric suffix on either side of `.Mat` and fixes every actor's head |
| Character looks tiny in the viewport | meshes are in game units (~1.3 cm/unit) | camera framed from bounds; sun lamps instead of point lights |
| `action.fcurves` missing | Blender 5 keeps curves in layer/strip channelbags | `anim.action_fcurves()` |
| `BLENDER_EEVEE_NEXT` invalid | renamed to `BLENDER_EEVEE` in 5.3 | `scene.enable_eevee()` tries both |
| Archive index fails on some BSAs | `bethesda_structs` LZ4 frame-info bug | the archive is marked unindexed and `read()` falls back to an mmap scan by name |
| A texture exists but "cannot be found" | archives keep the original case, the NIF may use another | the fallback scan matches case-insensitively |

## Limits

* Archive indexing skips `.bsa` files over 512 MB by default (they are scanned by name
  on demand instead of being read into memory).
* HDT-SMP itself cannot run in Blender or a GLB; `physics.py` bakes a spring solve onto
  chain bones instead (see the Physics section), without collision.
* Only Skyrim's own hk_2010 animation format is supported (no FO4 hk_2014 retargeting,
  no behavior-graph work).
* The skeleton and the meshes must share bone names; there is no retargeting between
  different rigs.
