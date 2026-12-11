# Skyrim cast — what is in hand, what is missing

Working notes for the `skyrim-ludo` branch. Everything below is measured from this
install, not assumed.

## Copy of the toolkit

`tools/skyrim/skyrim_toolkit/` is a copy of `../3d test/skyrim_toolkit`, used like
`tools/forge`. Two local changes:

* `bsa.ArchiveSet(max_bytes=...)` can now index the 1.15 GB `Skyrim - Meshes0.bsa`
  (default 512 MB hid most armour NIFs). With 1.5 GB the index holds **80 345 files**;
  `Skyrim - Textures0..8` still cannot be parsed by `bethesda_structs` (LZ4 frame
  error) and are scanned by name instead.
* `ArchiveSet._read_indexed` keeps one parsed archive per path, so repeated reads of
  one BSA do not re-read gigabytes.

Tools added (all host-side, run with the system Python):

| file | job |
|---|---|
| `prepare_cast.py` | the manifest of NIFs, HKX and textures the cast needs |
| `extract_set.py` | batch extraction: one parse per archive, not per file |
| `scan_missing.py` | second-chance extract for `Textures0..8` (indexer cannot parse them) |
| `make_cast.py` | writes the 16 specs in `cast/` (4 houses x sword/archer/mage/heavy) |
| `build_actor.py` | Blender: rig + parts + weapons + 6 actions -> one lean GLB + poster |
| `list_*.py`, `probe_*.py` | discovery / one-question probes, kept per house rule |

## Got (measured)

* **Bodies**: 3BA `femalebody_1`, hands, feet, head, plus OCR eyes/brows/mouth; four
  KS hairs (`911`, `Acid`, `Acerola`, `AbracadabraBraid`).
* **Imperial** (red): heavy/medium/light cuirass, heavy/light boots + gauntlets,
  open and full-face helmets, sword, two shields.
* **Stormcloak** (blue): `cuirassf/sleeves/sleeved`, gloves, helmet, shield, boots —
  **only `bootsm` exists**, so the female Stormcloaks wear the male boot mesh.
* **Thalmor** (yellow): robes, hood, boots, gloves, gloves+hood are also available;
  Elven cuirass/boots/gauntlets/helmet/shield for the armoured classes.
* **Orcish** (green): full female set (cuirass, boots, gauntlets, helmet) + shield.
* **Weapons**: imperial/steel/orcish/elven sword, battleaxe, warhammer, bow; iron
  bow; arrows.
* **Robes**: mage journeyman, necromancer, warlock (used for the two mage variants).
* **41 HKX** in `assets/meshes/actors/character/animations` (see below), including
  `mt_*` from `animations/female/`.
* **Body naming trap**: the body NIF ships two meshes, FemaleUnderwear (the worn
  underwear shell) and FemaleUnderwearBody (the body itself). The helper filter used
  to match "underwear" anywhere in the name and so hid both, deleting the body; only
  sleeveless outfits showed it, as holes at the upper arms and thighs. Keep anything
  with "body" in the name.
* **Ground pickup**: idlepickup_ground.hkx (third person, 85 frames at 30 fps) is the
  vanilla stoop-and-take. Every armed spec now carries it as the seventh clip 	ake;
  the mages keep six. It is played on spawn, while the prop weapon rides to the hand.
* 	ools/skyrim/build_props.py splits the WEAPON vertex group out of each shipped
  .blend, lays it flat by PCA, thins the textures and exports a static
  ssets/props/<name>_prop.glb (~100-200 KB). The skinned copy in the character is
  hidden at runtime by scaling the WEAPON bone to 0.0012.
* Animation inventory relevant to the cast:
  * locomotion `1hm_walkforward/runforward`, `2hm_walk…`, `bow_walk…`,
    `mag_walk…`, plus `mt_*` female idle/walk/run/sprint.
  * attacks `1hm_attackright`, `2hm_attackright`, `2hm_attackpowerforward`,
    `bow_release` (+ `bow_drawlight`), `mrh_precharge/chargeloop/release`.
  * `deathanimationa` (the only humanoid death clip), `spectatorcheer`,
    `idlesalute`, `idlemagic_01`, `idlelaugh`.
* **Paired killmoves do exist** (`paired_1hmkillmove*`, `paired_2hmkillmove*`, ~35
  attacker halves) but **only the attacker's HKX ships**; the victim half and the
  pairing offset are game-side. A real paired killmove cannot be replayed from these
  files alone. Plan: attacker plays its class attack, victim plays
  `deathanimationa`, camera pushes in — a staged killing blow, no fake pairing.

## Status

All sixteen are built and in `assets/cast`: one skinned mesh each, six actions
(`idle/walk/run/attack/death/cheer`), 98 bones, 256 px diffuse only, 1.5-3.7 MB per GLB
(WebP, quality 82; the same cast was 3-5.5 MB as PNG).

1. **Textures** — every referenced diffuse map is present; the gap was closed by
   scanning `Textures0..8` per leaf name.
2. **Weapon grip** — weapons and shields are skinned to `WEAPON`/`SHIELD`, so they
   follow the animation instead of parking at the bind pose.
3. **GLB budget** — 1.5-3.7 MB per character (12 materials, 8k verts) after switching
   the exporter to WebP; normal maps are unlinked so only albedo ships.
4. **Clips** — Godot sees all six by name; loop flags are set at play time.
5. **Godot side** — `TokenView` loads the GLB, fits it to 0.80, faces travel, walks
   or runs between cells, attacks and dies on a capture, salutes on a win; the camera
   follows a move in cinematic mode (C / camera button) and pushes in on a capture.
6. **Rules** — unchanged; the suite is run on the settled build.

## House mapping

`LudoLayout.HOUSES` order is emerald, ruby, amber, lapis -> green Orc, red Imperial,
yellow Thalmor, blue Stormcloak. Token index 0..3 within a base = sword, archer,
mage, heavy.

## Rebuild the cast

The source NIF/HKX/DDS are read from the game's `Data` folder by `skyrim_toolkit`
(`bsa.py`), so nothing under `assets/` is committed:

```
python tools/skyrim/prepare_cast.py       # 1. manifest of needed files
python tools/skyrim/extract_set.py        # 2. pull NIF/HKX from indexed archives
python tools/skyrim/scan_missing.py       # 3. pull diffuse DDS from Textures0..8
python tools/skyrim/make_cast.py           # 4. write cast/*.json (16 specs)
pwsh -File tools/skyrim/build_all.ps1      # 5. Blender, 4 at a time -> out/*/*.glb
blender -b --factory-startup -P tools/skyrim/build_props.py   # 6. weapon props
```

Copy `tools/skyrim/out/*/*.glb` to `assets/cast/`, then let Godot import. Each spec
is a faction kit (armour NIFs, weapon NIFs, clip list, skin tint); `build_actor.py`
adds the shared female body, hair and the six actions.

Fixes found while shipping the first sixteen:

* The NIF importer leaves `bhk*` collision hulls in the scene; they are deleted
  before export or they render as white planks around the feet.
* Weapons must be **skinned 100 % to one bone**, not bone-parented: Blender's
  parent-inverse does not survive the glTF round trip, so bone-parented gear parks
  at the bind pose in Godot. Skinning places them at the rest frame and they follow
  the clip.
* Shields are authored long-axis +Y; rotate `[0, 0, -90]` in the spec so the board
  hangs vertically on the forearm.
* Two vanilla DDS headers (the mouth maps) cannot be decoded by Blender; Pillow
  converts them to PNG once.
* `Godot` scene-side: the cast keeps its own palette (vanilla armour is dark), gets a
  camera-following fill light on layer 2, and a house-colour albedo tint per gear
  material so the four sides stay readable at board distance.

## Spell effects

The game's projectiles are `.nif` files under `meshes/magic/` (`fireboltprojectile`,
`lightningbolt01..04`, `iceprojectile01/02`, `poisonsprayprojectile01`) with their
impacts beside them. They rely on `BSEffectShaderProperty` and animated UVs, which do
not survive the trip to Godot, so the project takes the *textures* instead and drives
them itself:

```
python tools/skyrim/build_fx.py   # -> assets/fx/*.png
```

| file | source | used for |
| --- | --- | --- |
| `fire_wave.png` | `effects/FireWave01` | fire bolt and fire impact, V-scrolled upward |
| `shock_bolt.png` | `effects/ShockBoltTile01` | lightning strip laid along flight, V-scrolled |
| `ice_shards.png` | `effects/IceShards01` | 4x4 shard sheet, orbiting and thrown on impact |
| `wisps.png` | `effects/MagicIceWisps` | 2x2 mist sheet, tinted green for venom |
| `drops.png` | `effects/FluidDrops02` | 2x2 drop sheet, shed and splashed by venom |
| `flash.png` | `effects/GlowSlightFlash` | impact flash |
| `glow_spot.png` | `effects/FXGlowSpotLinearAlpha` | hot core and venom pool |

The textures are imported lossless with `detect_3d/compress_to=0`: VRAM compression
on an alpha-glow sheet bands badly at the sizes these quads use. `fx.gd` builds an
additive `StandardMaterial3D` per quad (billboard for the flame and mist, fixed for
the lightning strip and the ground pool), animates `uv1_offset` to scroll the sheet,
and tints the result per house. A small `OmniLight3D` plus a few soft-dot particles
finish each bolt; the `.nif` shader path is not used.
