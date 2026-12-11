"""Build Jewel Court 3D props with Forge (Blender 5.3).

    blender -b --python-exit-code 1 -P tools/build_models.py

Writes assets/models/{board,crown,pawn,die,tray}.glb and preview PNGs.
"""

import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Forge V7 lives in the shared toolkit folder, not in this repository.
FORGE = Path(os.environ.get("FORGE_HOME", r"C:\Programming\GoDot\tools\forge"))
if not (FORGE / "forge" / "__init__.py").exists():
    raise SystemExit(f"Forge V7 not found at {FORGE} - set FORGE_HOME to its folder")
sys.path.insert(0, str(FORGE))

import bpy
from forge import geom, io3d, paint, view

OUT = ROOT / "assets" / "models"
PREV = ROOT / "art" / "out" / "models"
TEX = ROOT / "assets" / "textures"
C = 0.44          # cell size
CELLS = 7.0       # half board in cells


def mat_gold():
    return paint.material("Gold", "D9AB58", metal=1.0, rough=0.26)


def mat_walnut():
    return paint.material("Walnut", "3B2418", rough=0.38, coat=0.35)


def mat_obsidian():
    return paint.material("Obsidian", "14181d", metal=0.2, rough=0.34, coat=0.3)


def cyl(name, r, depth, loc, mat, verts=48, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    return o


def torus(name, major, minor, loc, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc, rotation=rot,
                                     major_segments=48, minor_segments=16)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    return o


def cone(name, r, depth, loc, mat, verts=4, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=0, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    return o


def flat(o):
    for p in o.data.polygons:
        p.use_smooth = False
    return o


def octa(name, loc, size, mat, squash=1.0):
    v = [
        (size, 0, 0), (-size, 0, 0), (0, size, 0), (0, -size, 0),
        (0, 0, size * squash), (0, 0, -size * squash),
    ]
    f = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]
    o = geom.mesh(name, [(x + loc[0], y + loc[1], z + loc[2]) for x, y, z in v], f, mat)
    return flat(o)


def gem_material(name, color, emission=0.25):
    return paint.material(name, color, metal=0.1, rough=0.10, emission=emission)


HOUSE_GEMS = ["3ECFA0", "E06077", "F0B44C", "5E88E8"]


def build_board():
    geom.clear()
    gold = mat_gold()
    walnut = mat_walnut()
    obsidian = mat_obsidian()

    geom.box("BoardSlab", (0, 0, -0.15), (7.9, 7.9, 0.30), walnut, .075)
    geom.box("BoardPlinth", (0, 0, -0.335), (7.3, 7.3, 0.09), paint.material("WalnutDeep", "24150D", rough=.42), .025)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(f"Foot{sx}{sy}", 0.23, 0.075, (3.1 * sx, 3.1 * sy, -0.415), gold, 32)
            torus(f"FootRing{sx}{sy}", 0.23, 0.016, (3.1 * sx, 3.1 * sy, -0.39), gold)

    # texture inlay: 15 cells + half-cell margins = 7.04
    half = 8 * C
    top = paint.material("BoardTop", "FFFFFF", rough=.5,
                         maps={"Base Color": str(TEX / "board_albedo.png")})
    v = [(-half, -half, 0.008), (half, -half, 0.008), (half, half, 0.008), (-half, half, 0.008)]
    uv = [((x + half) / (2 * half), (y + half) / (2 * half)) for x, y, _ in v]
    geom.mesh("BoardTop", v, [[0, 1, 2, 3]], top, [uv])

    # gold rail around the playfield
    inner, outer = 3.38, 3.60
    mid = (inner + outer) / 2
    for (x, y, w, h) in ((0, mid, 2 * outer, outer - inner), (0, -mid, 2 * outer, outer - inner),
                         (mid, 0, outer - inner, 2 * inner), (-mid, 0, outer - inner, 2 * inner)):
        geom.box("Rail", (x, y, 0.028), (w, h, 0.056), gold, .018)
    for sx in (-1, 1):
        for sy in (-1, 1):
            geom.box("RailCorner", (mid * sx, mid * sy, 0.028), (outer - inner, outer - inner, 0.056), gold, .02)

    # corner house gems on the wooden border
    order = [(3.66, 3.66, 0), (-3.66, 3.66, 1), (3.66, -3.66, 2), (-3.66, -3.66, 3)]
    for x, y, house in order:
        cyl(f"Medallion{house}", 0.135, 0.026, (x, y, 0.013), gold, 32)
        octa(f"HouseGem{house}", (x, y, 0.135), 0.105, gem_material(f"House{house}", HOUSE_GEMS[house], 0.55), 1.15)

    # central altar (r 0.63 keeps the home lanes clear)
    cyl("Altar", 0.63, 0.10, (0, 0, 0.05), obsidian, 64)
    torus("AltarRing", 0.63, 0.022, (0, 0, 0.10), gold)
    dark = ["155c46", "5c1626", "5e3e0d", "1a2f63"]
    for house, (a0, a1) in enumerate(((180, 270), (90, 180), (270, 360), (0, 90))):
        pts = []
        for r in (0.34, 0.56):
            for k in range(5):
                a = math.radians(a0 + (a1 - a0) * k / 4)
                pts.append((math.cos(a) * r, math.sin(a) * r, 0.101))
        faces = [[0, 1, 6, 5], [1, 2, 7, 6], [2, 3, 8, 7], [3, 4, 9, 8]]
        o = geom.mesh(f"AltarInlay{house}", pts, faces, gem_material(f"House{house}", dark[house], 0.04))
        flat(o)
    return "board"


def build_heart():
    geom.clear()
    gold = mat_gold()
    gem = gem_material("HeartGem", "4FE3B4", 1.6)
    # a faceted heartstone: octahedron with a girth, plus a gold halo and four satellites
    octa("Heartstone", (0, 0, 0), 0.23, gem, 1.55)
    torus("Halo", 0.36, 0.012, (0, 0, 0), gold, rot=(math.radians(18), 0, 0))
    torus("Halo2", 0.30, 0.008, (0, 0, 0.02), gold, rot=(math.radians(-64), math.radians(22), 0))
    for i in range(4):
        a = math.tau * i / 4 + math.pi / 4
        octa(f"Satellite{i}", (math.cos(a) * 0.44, math.sin(a) * 0.44, math.sin(a * 2) * 0.06),
             0.045, gem_material(f"House{i}", HOUSE_GEMS[i], 0.9))
    return "heart"


def build_pawn():
    geom.clear()
    gold = mat_gold()
    gem = gem_material("Gem", "FFFFFF", 0.18)
    cyl("PawnFoot", 0.115, 0.035, (0, 0, 0.0175), gold, 24)
    torus("PawnFootRing", 0.112, 0.012, (0, 0, 0.036), gold)
    profile = [
        (0.040, 0, 0, 0.080, 0.080),
        (0.10, 0, 0, 0.095, 0.095),
        (0.20, 0, 0, 0.052, 0.052),
        (0.262, 0, 0, 0.038, 0.038),
        (0.300, 0, 0, 0.056, 0.056),
        (0.342, 0, 0, 0.044, 0.044),
        (0.356, 0, 0, 0.018, 0.018),
    ]
    body = geom.rings("PawnBody", profile, gem, n=8)
    flat(body)
    torus("PawnCollar", 0.046, 0.013, (0, 0, 0.360), gold)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.066, location=(0, 0, 0.424))
    head = bpy.context.object
    head.name = "PawnHead"
    head.data.materials.append(gem)
    for p in head.data.polygons:
        p.use_smooth = True
    return "pawn"


def build_die():
    geom.clear()
    ivory = paint.material("Ivory", "EFE2C8", rough=0.34, coat=0.25)
    gold = mat_gold()
    die = geom.box("DieBody", (0, 0, 0), (0.5, 0.5, 0.5), ivory, 0.055)
    faces = {
        1: ("+Z", None), 6: ("-Z", None), 2: ("+X", None), 5: ("-X", None),
        3: ("+Y", None), 4: ("-Y", None),
    }
    layouts = {
        1: [(0, 0)],
        2: [(-1, -1), (1, 1)],
        3: [(-1, -1), (0, 0), (1, 1)],
        4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
        5: [(-1, -1), (1, -1), (-1, 1), (1, 1), (0, 0)],
        6: [(-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1)],
    }
    pips = []
    for face, (axis, _) in faces.items():
        for (u, v) in layouts[face]:
            u *= 0.072
            v *= 0.072
            if axis == "+Z":
                loc, rot = (u, v, 0.252), (0, 0, 0)
            elif axis == "-Z":
                loc, rot = (u, -v, -0.252), (0, 0, 0)
            elif axis == "+X":
                loc, rot = (0.252, u, v), (0, math.pi / 2, 0)
            elif axis == "-X":
                loc, rot = (-0.252, u, v), (0, math.pi / 2, 0)
            elif axis == "+Y":
                loc, rot = (u, 0.252, v), (math.pi / 2, 0, 0)
            else:
                loc, rot = (u, -0.252, v), (math.pi / 2, 0, 0)
            pip = geom.oval("Pip", loc, (0.031, 0.031, 0.010), gold, 16, rot)
            pips.append(pip)
    geom.join([die] + pips, "Die")
    return "die"


def build_tray():
    geom.clear()
    gold = mat_gold()
    leather = paint.material("Leather", "261A12", rough=0.5, coat=0.2)
    felt = paint.material("Felt", "123028", rough=0.92)
    cyl("TrayBody", 1.10, 0.055, (0, 0, 0.0275), leather, 64)
    cyl("TrayFelt", 0.99, 0.012, (0, 0, 0.060), felt, 64)
    torus("TrayRim", 1.075, 0.048, (0, 0, 0.062), gold)
    for i in range(4):
        a = math.tau * i / 4 + math.pi / 4
        cyl(f"TrayFoot{i}", 0.10, 0.05, (math.cos(a) * 0.82, math.sin(a) * 0.82, -0.012), leather, 24)
    return "tray"


def preview(name, center, span, size=(700, 700), az=35, el=26):
    view.studio()
    PREV.mkdir(parents=True, exist_ok=True)
    view.panel(PREV / f"{name}.png", center, span, az, el, size)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    built = {}
    for fn in (build_board, build_heart, build_pawn, build_die, build_tray):
        name = fn()
        path = OUT / f"{name}.glb"
        info = io3d.export(path, export_animations=False)
        print("EXPORT", name, info)
        built[name] = info
    # board needs a slightly wider frame
    geom.clear()
    build_board()
    preview("board", (0, 0, -0.1), 9.4, (800, 800), 34, 26)
    geom.clear()
    build_pawn()
    preview("pawn", (0, 0, 0.24), 0.58, (420, 520), 30, 12)
    geom.clear()
    build_die()
    preview("die", (0, 0, 0), 0.62, (460, 460), 40, 30)
    geom.clear()
    build_heart()
    preview("heart", (0, 0, 0), 1.5, (460, 460), 32, 18)
    geom.clear()
    build_tray()
    preview("tray", (0, 0, 0.03), 2.5, (600, 600), 32, 24)


main()
