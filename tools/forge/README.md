# Forge V7 • agent quick start

Copy the entire forge directory beside a project script. Use Blender 4.3.2, NumPy and Pillow in Blender Python. FFmpeg and ffprobe on PATH are needed for movie output. All tools operate directly on bpy objects. Run in a working copy. Loading replaces the scene, and studio setup changes preview settings, lights and camera in memory. The command-line tools never save changes to their input.

## Inspect with one command

Run from the folder containing forge. The positional outputs below are directories. Use a fresh output folder for each sequence.

```sh
blender -b --python-exit-code 1 -P forge/preview.py -- Lian/Iris/Lian.blend out/info --list
blender -b --python-exit-code 1 -P forge/preview.py -- Lian/Iris/Lian.glb out/stills --angles 0 45 90 180 --preset preview
blender -b --python-exit-code 1 -P forge/preview.py -- Aster/GT/Aster.glb out/orbit --turn 48 --fps 24 --size 960 640 --formats mp4 gif
blender -b --python-exit-code 1 -P forge/preview.py -- validation/iris/Iris.glb out/idle --action Idle --fps 30 --preset preview --formats mp4 gif --resume rev1
blender -b --python-exit-code 1 -P forge/preview.py -- Aster/GT/Aster.glb out/steer --action Scene --range 1 49 --size 1280 720 --formats mp4
blender -b --python-exit-code 1 -P forge/check_contact.py -- validation/contact/fixture.blend out/check Slide Track --frames 1 9 17
blender -b --python-exit-code 1 -P forge/check_contact.py -- validation/contact/fixture.blend out/self Fold --only-hits
```

The standalone toolkit has no sample assets. Substitute your own paths and names. List inventory first. Imported glTF can create an NLA track with several actions. Select the clip name to activate all its tracks, or specify an individual action with --owner or --key-owner. Clip selection assumes a disposable imported scene and mutes unrelated tracks. Source frames are half-open [start,end), so matching endpoints loop once. Include the last distinct pose by adding one to end. --seconds retimes playback. --turn specifies the number of frames for a static asset. With a selected action its range sets the length. Use --formats png for frames alone.

Presets are diagnostic (512 square, 4 samples), preview (800 × 960, 14) and showcase (1536 × 1920, 64). Override --size W H, --samples, --aa integer supersampling, --lens mm, --background transparent or a CSS color, --denoise none/median/guided/cycles, --crf, --gif-side and --gif-fps. Cycles denoising needs a supporting Blender build. The guided filter uses local luminance variance. Transparent PNGs retain alpha. Choose an opaque background for video. GIF uses a single palette and ordered dithering. Re-encode clean PNGs with studio.encode(folder,30) without rendering again. Resume checks images, settings and revision. Change the revision and folder after edits, custom camera logic or changes to external files. Running without a revision replaces master_*.png files in that sequence directory.

## Inspect, propose and verify

```python
from pathlib import Path
import sys, bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from forge import contact as C, diagnose as X, studio as S
S.load('validation/contact/fixture.blend')
a,b=[bpy.data.objects[k] for k in ('Fabric','Form')]
cfg=S.setup()
checks=lambda:[C.inspect(a,b,gap=.025),C.inspect(a,proximity=False)]
r=checks()[0]
cam=X.focus(r,az=25,el=18)
X.panel('before.png',cam,cfg,report=r,xray=True,wire=True)
ids={x['vertex'] for x in r['samples'][0]['issues']}
delta=C.fit(a,b,ids,.035)
proposal=C.trial(a,delta,ids,.15,checks)
if proposal['removed'] and not proposal['introduced']:
    result=C.trial(a,delta,ids,.15,checks,commit=True)
    X.panel('after.png',cam,cfg,report=checks()[0],xray=True,wire=True)
```

- Geometry is in world units. Inspection uses evaluated triangle, polygon and vertex IDs. Edit the base mesh in rest pose only after confirming correspondence. Modifiers, remeshing and exports can change indices. C.change applies world deltas to a single-user mesh and all relative keys. It does not invert skinning. Limit and allowed IDs bound changes. C.smooth returns a Laplacian proposal. C.open_caps is an explicit topology edit requiring confirmation and rebinding of affected tags.
- C.inspect(a) checks self intersections. C.scan(objects,self_test=True) reuses BVHs for a scene. C.timeline([(a,b)],frames) reuses them within each sampled frame. Use regions={'Shell':{'vertices':C.islands(shell)[0]}} for a connected component, or use faces and omit. Exclude whole pairs with exclude=[('Shell','Mount')]. The CLI --config accepts JSON with regions and exclude. The ignore callback filters triangle pairs only. Mask proximity separately with regions.
- Strict crossings have two straddling triangles. Edge contacts, coincident area and clearance shortfalls require separate review. The trace length sums crossing segments, not volume. Proximity samples source vertices against target triangles. Use reverse=True for both directions. Auto signs use ray parity only on closed meshes. For open sheets use side='normal' with consistent outward normals, or unsigned distance. Disable proximity and the supplemental coplanar pass for cheap crossing reviews. Self checks skip adjacent triangles sharing a vertex. Tiny, tangent and nonmanifold cases need review. This is a floating-point diagnostic, not a solid boolean kernel or continuous collision solver.
- A trial rolls back unless explicitly committed and rejects newly affected pairs by default. Include self and surrounding components in checks. Review reductions and severity before committing. Object relationships and artistic intent come from the caller.

## Faces and hair

```python
from forge import face as F, hair as H
s=bpy.context.scene
head=s.objects['Visage']
lm=F.landmarks(head)
nose=lm['nose']
weights=F.field(head,nose['world'],nose['radii'],power=1.4)
F.morph(head,'Tip',F.deform(head,weights,offset=(0,-.001,0)))
F.animate(head,{'Tip':[(1,0),(8,1),(16,0)]})
scalp=H.scalp(head,.23)
line=H.hairline(head,scalp)
guide=H.project(head,[(.01,-.09,1.71),(.06,-.08,1.68)],.008)
lock=H.lock('Accent',guide+[(.08,-.08,1.55)],[.002,.009,.0001],
            s.objects['Crown'].data.materials[0],section='bangs')
H.bind(lock,s.objects['Lian'],['Head'])
H.revise(lock,twist=.18,taper=.12)
```

F.landmarks expects a head or selected IDs, in upright Z with front toward negative Y. Pass a basis for another orientation. Surface estimates are starting points. Override via explicit={'nose':vertex_id,'ear.L':world_point} or supply a normalized template. Use F.compare for marked pixel ratios, F.symmetry for mirrored correspondence and proposed deltas, F.socket for spherical eye fits and F.lids for seam closure. Masks, offsets, scaling, callbacks and F.patch work on arbitrary feature regions. F.retouch privately replaces a material slot. Use paint.layout and paint.patch for UV masks.

H.lock stores control points and half widths in the object's guide JSON. Use volume, flow, twist in radians, depth, curvature, taper, custom profile or card=True. H.revise rebuilds coordinates on the existing topology. Reapply any sculpt or H.clear_scalp proposal afterward. H.bind supports a single joint or smooth weights along a chain. H.sway pins the root. H.switch alternates sections via viewport and render visibility. H.coverage returns outward ray hits and gap candidates for the requested scalp mask. Open hairlines and attachments need interpretation.

## View contracts

Pass the same camera dictionary to both comparisons. S.frame(region={'Mesh':ids},frames=[1,9],size=(800,600)) auto-frames evaluated vertices. Set az, el, persp or pass position to S.still. S.sequence accepts a motion callback. X.panel accepts heat, landmarks, vertices, normals, wire, regions, only_hits, xray, mirror and section=(axis,position,sign). X-ray and cutaway layers are projected diagnostic drawings with no depth sorting. Colors show normalized scalar values from cyan to red, yellow traces mark contacts. For a material render, X.pick(path,x,y) uses the loaded scene and camera to recover the nearest evaluated triangle at a top-left pixel. Restore the same animation and visibility. It does not resolve layered or clipped drawings. See SKILL.md for the original registry, UV, rig, baking and camera APIs.
