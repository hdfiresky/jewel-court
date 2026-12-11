# The Jewel Court trailer studio

A 90-second cinematic trailer for Jewel Court, made by filming the real game with a
scripted director. Nothing here changes how the game plays: the director loads
`main.tscn`, starts a match, freezes the turn loop and films it with its own camera.

The finished film is silent when it is recorded. The score and sound effects are
synthesised separately from the same storyboard, and ffmpeg muxes the two.

```
trailer/story.json     the running order: shot ids, durations, captions, cue sheet
trailer/director.gd    the film: staging, camera moves, captions, overlay
trailer/studio.tscn    one Node, so Movie Maker can run the director
trailer/render.ps1     renders 1920x1080 / 24 fps, then restores project.godot
trailer/score.py       synthesises score.wav from story.json (numpy only)
trailer/out/           generated reels, frames, the score (git-ignored)
```

## Render the reel

```pwsh
pwsh trailer/render.ps1                        # the whole film -> trailer/out/reel.avi
pwsh trailer/render.ps1 -Only kill             # one shot, for review
pwsh trailer/render.ps1 -Only fire -Out trailer/out/fire.avi
```

`render.ps1` temporarily widens the project viewport to 1920x1080 (Movie Maker
records at the viewport size and ignores `--resolution`) and restores
`project.godot` in a `finally` block, even if Godot fails. It also stops the run at
a frame cap, so a script error cannot fill the disk with an idle game, and it fails
loudly when the director does not compile.

The first frames of every reel are setup (the menu, the board arriving). The
director writes `trailer/out/setup_frames.txt`; the mux trims exactly that many.

## Make the score

```pwsh
python trailer/score.py                        # -> trailer/out/score.wav
python trailer/score.py --out trailer/out/alt.wav
```

90.0 s, 48 kHz stereo, D minor at 96 BPM, one cue per entry in `story.json`. The
arrangement is driven by shot ids, so the music changes section when the picture
does. Deterministic: two runs produce the same bytes.

## Mux

```pwsh
ffmpeg -y -i trailer/out/reel.avi -i trailer/out/score.wav `
  -filter_complex "[0:v]trim=start_frame=30,setpts=PTS-STARTPTS[v]" `
  -map "[v]" -map 1:a -c:v libx264 -crf 22 -preset slow -tune film `
  -pix_fmt yuv420p -c:a aac -b:a 192k -ar 48000 -shortest `
  -movflags +faststart build/trailer-jewel-court.mp4
```

Replace `30` with the number in `setup_frames.txt`.

## How the shots work

`_main()` freezes the game (no turn loop, no dice prompts, HUD hidden, game audio
muted), builds a free `Camera3D` with its own key and rim lights, and adds an
overlay with vignette, grain, letterbox bars (2.39:1 inside 16:9) and the caption
labels. Then it plays the shot list from `story.json`, and a film clock keeps every
shot to its exact length so the picture never drifts from the score.

Each shot stages a legal position with `_stage()`, plays a real move through
`rules.apply_move()` and `board.play_move()`, and moves the camera around it. The
helpers are `_cut`, `_glide`, `_track` and `_orbit`; `_outward()` and `_spot()` give
world positions from the board layout.

### Staging rules that took a while to learn

* **A capture is only legal off the stars and start squares.** `is_safe_index()`
  covers `START_INDEX` (1, 14, 27, 40) and `STAR_INDEX` (9, 22, 35, 48). Staging a
  "kill" on progress 26 puts the square on a star for every house, so the move is a
  legal step rather than a capture: the fighter walks onto the enemy and nobody dies.
  Progress 22 (house 0) is a plain square and does capture.
* **Keep the walk short.** The archer and the mage shoot from where they stand, wait
  for the fall, and only then walk to the square. A six-cell march outlasts a 3.2 s
  insert, and the next shot's `_clear_board()` cuts the fighter off mid-stride. Two
  cells finish inside the shot.
* **Aim at the victim's square, not at the attacker's destination.** A captured
  token is sent back to its yard immediately, so anything that follows
  `victim.position` after the move films the bench. Use `_spot(house, progress)`.
* **Character cards: stand off the axis of the attack.** With the camera on the
  fighter's facing line the swing comes straight at the lens and reads as nothing.
  `_cast()` offsets the camera by 46 degrees so the strike crosses the frame.
* **Orbits must stay outside the yard ring.** A low orbit at board radius passes
  through the seated fighters and fills the shot with a shoulder plate.
* **Fighters are 0.8 units tall.** The character lens is about 1.8 units out at 0.6
  units high, looking at 0.42: close, near level, board behind. Higher and closer
  cameras turn the court into a carpet.

## Adding a shot

1. Add an entry to `story.json` with a unique `id`, a `dur`, and its `cues`.
2. Add a function and a `match` arm in `director.gd`.
3. Render it alone (`-Only <id>`) and look at stills before rendering the reel.

Keep `total` and the sum of durations at 90.0 so the score stays aligned.
