# Jewel Court

**A three-dimensional Ludo story.** Four houses - Emerald, Ruby, Amber and Lapis -
race across a walnut board inlaid with a hand-made pixel mosaic, under a floating
heartstone that is lit from within.

On this branch the gem pawns are sixteen fighters taken from *The Elder Scrolls V:
Skyrim*: an Orc warband, an Imperial cohort, a Thalmor retinue and a band of
Stormcloaks, four classes apiece - sword, bow, spell and shield. They idle in their
yards, run the circuit, strike when they capture, fall where they stand and salute a
won court, while the camera drops in for every kill.

Built in **Godot 4.7** (Forward+). The board inlay and UI icons come from an artkit
pixel-art pipeline, the board, die, tray and heartstone from a Blender `forge`
toolkit, and the soundtrack and sound effects from a NumPy synthesiser.

![Title screen](docs/shot_menu.png)

![In play](docs/shot_game.png)

The four houses, four classes each:

![Emerald - Orc warband](docs/cast_house_0.png)
![Ruby - Imperial cohort](docs/cast_house_1.png)
![Amber - Thalmor retinue](docs/cast_house_2.png)
![Lapis - Stormcloaks](docs/cast_house_3.png)

![Choosing a fighter](docs/shot_select.png)

![A fighter picked up for a portrait](docs/layout_inspect.png)

![The heartstone, close up](docs/close_heart.png)

![A capture, frame by frame](docs/capture_sheet.png)

![Victory](docs/shot_win.png)

---

## Play

```bash
godot --path .            # or open the folder in Godot 4.7 and press F5
```

Choose **2-4 thrones** and, under **Seats**, who holds each one: tap a seat's chip to
give it another house (two players can sit on any two houses, not just the first two),
and tap its **You / Rival** toggle to hand that house to a person or to the court. So
two humans, two humans plus a rival, or one human against a rival all play by the same
rules - the houses nobody sets simply never take a turn. Press **Take the Court**.

![A two-house court: Emerald against Amber, the other two thrones left empty](docs/seats_one_human.png)

| Input | Action |
| --- | --- |
| `Roll` button / `Space` | cast the die |
| Left click a fighter | run that fighter (when more than one is legal) |
| Left click a fighter you cannot move | pick it up for a portrait: head to toe, front on |
| Left drag | orbit the camera, or walk the court once you are zoomed in |
| Mouse wheel / two-finger pinch | zoom the board (kept between turns) |
| Camera button / `C` | cinematic camera: follows the runner, pushes in on kills |
| `Esc` | pause, or close the current panel |
| Speaker button | mute / unmute (remembered between sessions) |
| `?` button | rules and controls |

On a phone the cinematic camera starts on, so every move is followed close up; the
camera button turns it off. The resting shot frames the board to the shape of the
screen. Pinch in and a fighter fills the frame - pinch and drag to walk the court, or
tap any fighter for a portrait with nothing in the way; tap the cloth to go back.

## The rules

* Roll **6** to bring a fighter out of its yard.
* A **6**, a **capture**, or reaching the heartstone grants another roll.
* Three sixes in a row forfeit the turn.
* Landing on an occupied cell sends **every rival fighter** there home - unless the
  cell is **safe**: one of the four house starts, or one of the four gold star cells.
  Fighters of the same house may always share a cell, and any number of houses may
  share a safe one.
* Fighters travel the 52-cell circuit, then turn into their own five-cell lane and
  need the **exact** roll to reach the heartstone.
* The first house to bring all four fighters to the heartstone wins.

The die is not a plain d6. It keeps a short memory per house: a house with every
fighter still in its yard - where only a six helps - sees the six surface sooner the
longer that wait runs, and a run of dead rolls moves a little weight to the high half.
The lean is capped, it clears the moment it pays off, and every house gets the same
treatment, so it smooths runs of bad luck instead of handing anyone an edge. Every
face stays possible on every roll, and the engine still replays exactly from a seed.

The board is a classic 15x15 cross: a 52-cell circuit with four diagonal corner cuts and
gold stars on the safe cells. A fighter that reaches the heartstone lifts off the track
and joins the arc of house sigils hovering around it.

## The cast

Each class is one GLB with six clips, built from the game's own meshes, textures and
animations (`tools/skyrim/`):

| Class | Clip set | Gear |
| --- | --- | --- |
| sword | `idle`, `walk`, `run`, `attack`, `death`, `cheer` | sword and shield |
| archer | same six | bow, quiver |
| mage | same six | robes, staff |
| heavy | same six | war axe or greatsword, heavy shield |

A capture is a duel: the attacker plays its class attack, the victim plays a death
animation and falls, the camera pushes in, the body fades out and the fighter reforms
in its yard. The board itself never changes - same rules, same circuit, same AI.

Archers and mages fight at range. When the victim is more than one square away they
shoot first: the attacker holds its ground, looses an arrow or a spell across the
court, and every rival on the landing square falls where it stood before the attacker
walks up. The arrow is the game's steel arrow; the spells are the schools the houses
favour - the Emerald court binds with venom, the Ruby mage burns, the Thalmor call
lightning and the Stormcloak mage casts frost. Each is drawn from the game's own
effect textures (`tools/skyrim/build_fx.py`): a rising flame sheet, a writhing bolt
strip, ice shards, and green mist with falling drops.

![A fighter's weapon waits at its feet](docs/yard_weapon.png)
![Stooping to take it](docs/yard_pickup.png)

The models are dark by default and the court is lit for mood, so each figure carries a
mild house-colour tint on its gear and a camera-following fill light on its own
render layer; that keeps the miniatures readable from any angle without flattening the
textures.

## Sound

One court theme plays throughout, synthesised for this project and looping under the
pooled one-shot effects; no game audio is shipped. See `tools/gen_audio.py`.

## How the AI plays

Each rival is scored on the same legal moves a human sees, with a weighting that suits
its house: racing progress, the value of leaving the yard, captures, safety, and the
threat of being caught on the next roll. It is deterministic per seed, so the logic
tests can replay whole matches.

## Structure

```
main.tscn                  single Node3D root, everything else is built in code
scripts/app.gd             match flow, turn state machine, environment, input
scripts/core/layout.gd     board geometry: cells, circuit, yards, home lanes
scripts/core/rules.gd      pure rules engine (no nodes, fully testable)
scripts/core/dice.gd       the balanced die: a d6 with a short memory per house
scripts/core/ai.gd         move scoring and selection
scripts/game/board_view.gd board, tray, heartstone, fighters, picking, move and duel
scripts/game/token_view.gd one fighter: model cache, tint, walk/run, attack, death, weapon
scripts/game/dice_view.gd  die physics-ish tumble and face alignment
scripts/game/camera_rig.gd orbit, zoom, follow, duel push-in, cinematic framing
scripts/game/fx.gd         particles, and the arrows and spells of a ranged kill
scripts/ui/*               HUD, menu, help, and the small hand-drawn controls
scripts/audio/sound.gd     music loop and pooled one-shots (autoload "Sound")
assets/cast/               sixteen character GLBs (see credits)
assets/props/              the twelve hand weapons as loose props
assets/fx/                 spell textures lifted from the Skyrim archives
assets/audio/              court theme and one-shot effects
art/                       artkit pixel-art lane for the board and icons
tools/                     Blender model build, the audio synthesiser and the
                           Skyrim cast pipeline (tools/skyrim/)
tests/                     headless logic tests and screenshot harnesses
docs/                      stills written by those harnesses
```

## Rebuilding the assets

```bash
python art/build.py board     # board mosaic -> assets/textures/*.png (2048px)
python art/build.py ui        # 12 UI icons -> assets/ui/*.png
blender -b --python-exit-code 1 -P tools/build_models.py
python tools/gen_audio.py     # court theme + 11 effects -> assets/audio/
python tools/skyrim/build_fx.py  # spell textures -> assets/fx/ (needs Skyrim)
```

The board mosaic is injected into `board.glb` as an embedded texture, so run the art
lane before the model build. `tools/forge/` holds the vendored Blender toolkit.

The cast has its own pipeline, and it needs a local Skyrim install (it reads the
archive files with `tools/skyrim/skyrim_toolkit`):

```bash
python tools/skyrim/scan_missing.py   # extract the diffuse textures the cast needs
pwsh tools/skyrim/build_all.ps1       # 16 x blender -> tools/skyrim/out/*/*.glb
copy tools\skyrim\out\*\*.glb assets\cast\
godot --headless --path . --import
```

`tools/skyrim/NOTES.md` lists the meshes, textures and clip choices, the fixes that
made the gear follow the hands, and the rebuild flags.

## Exporting

```bash
godot --headless --path . --export-release "Windows Desktop" build/JewelCourt.exe
godot --headless --path . --export-release "Android" build/jewel-court-arm64.apk
```

The Windows preset embeds the PCK into one exe. The Android preset builds
arm64-v8a only and signs with a debug keystore, so the result is meant for
sideloading rather than the Play Store.

The signing key is not part of the repository: the Android preset reads
`keystore/debug.keystore` (gitignored), so supply your own before exporting.

## Tests

```bash
godot --headless --path . --script res://tests/run_tests.gd
```

Covers the circuit topology, legal-move generation, capture and safe-cell rules -
including twelve rivals crowded on one square and sixteen fighters sharing a star -
exact-roll home entry, three-sixes forfeit, win detection, and thousands of
simulated AI turns.

Visual harnesses (need a GPU, not `--headless`):

```bash
godot --path . --script res://tests/shot.gd         # title + board stills
godot --path . --script res://tests/shot_cast.gd    # one still per house
godot --path . --script res://tests/shot_states.gd  # selection + victory stills
godot --path . --script res://tests/shot_close.gd   # the altar, close up
godot --path . --script res://tests/shot_ui.gd      # help and pause panels
godot --path . --script res://tests/shot_motion.gd  # frames mid-move
godot --path . --script res://tests/shot_walk.gd    # the cinematic follow shot
godot --path . --resolution 1568x720 --script res://tests/shot_layout.gd  # the resting shot, phone shaped
godot --path . --resolution 1568x720 --script res://tests/probe_pinch.gd   # two fingers zoom and pan, never orbit
godot --path . --resolution 1568x720 --script res://tests/probe_inspect.gd # tap a fighter, portrait framing, house picker
godot --path . --script res://tests/auto_play.gd    # a whole AI match at 40x speed
godot --path . --script res://tests/probe_pick.gd   # screen-space picking
godot --path . --script res://tests/probe_cast.gd   # a character's clips and skeleton
godot --path . --resolution 1568x720 --script res://tests/probe_cast_close.gd -- 3  # each class of a house, head to toe
godot --path . --resolution 1568x720 --script res://tests/probe_yard_weapon.gd      # weapon laid down, stooped for, taken
godot --path . --script res://tests/play_crowd.gd --resolution 1600x900 -- safe   # crowded star, real clicks
godot --path . --script res://tests/play_crowd.gd --resolution 1600x900 -- attack # crowded open cell, real clicks
godot --path . --script res://tests/shot_capture.gd # eight frames of a capture, for the sheet
godot --path . --script res://tests/probe_ranged.gd -- 2 0  # a ranged kill: class 1 or 2, house 0-3
godot --path . --script res://tests/probe_spells.gd        # every projectile on a dark stage
godot --path . --script res://tests/shot_dice.gd    # frames across one die roll, for the sheet
```

`python tools/make_capture_sheet.py` and `python tools/make_dice_sheet.py` turn those
frames into `docs/capture_sheet.png` and `docs/dice_sheet.png`.

The stills in `docs/` are written by those harnesses.

## Credits

Typefaces: **Marcellus** and **Barlow** (SIL Open Font License), bundled in
`assets/fonts/`.

The board, heartstone, die, tray, UI icons and all audio were generated for this
project. The sixteen fighters are derived from *The Elder Scrolls V: Skyrim* meshes,
textures and animations - © Bethesda Softworks - using a locally installed copy of the
game; they are included here for a local build and are not covered by any licence this
project can offer. This is a fan project and is not affiliated with Bethesda.
