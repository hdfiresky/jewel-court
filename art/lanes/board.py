"""Board surface: 15x15 inlay painted at 32 px per cell (512 px), upscaled 4x.

Density: 32 px cells instead of the 16 px world default, because this is a
detail-class texture inset into a beveled 3D board.
"""

from __future__ import annotations

import math

from PIL import Image, ImageDraw

from artkit import Art, mix
from palette import (
    GOLD, IVORY, LACQUER, HOUSES, MAT_GEM, MAT_GOLD, MAT_IVORY,
    MAT_LACQUER, MAT_SOCKET, GROUT,
)

SIZE = 512
MARGIN = 16
CELL = 32
X0 = MARGIN
Y0 = MARGIN

TRACK = [
    (0, 6), (1, 6), (2, 6), (3, 6), (4, 6), (5, 6),
    (6, 5), (6, 4), (6, 3), (6, 2), (6, 1), (6, 0),
    (7, 0),
    (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5),
    (9, 6), (10, 6), (11, 6), (12, 6), (13, 6), (14, 6),
    (14, 7),
    (14, 8), (13, 8), (12, 8), (11, 8), (10, 8), (9, 8),
    (8, 9), (8, 10), (8, 11), (8, 12), (8, 13), (8, 14),
    (7, 14),
    (6, 14), (6, 13), (6, 12), (6, 11), (6, 10), (6, 9),
    (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
    (0, 7),
]
STARTS = [1, 14, 27, 40]
STARS = [i + 8 for i in STARTS]
HOME = [
    [(1, 7), (2, 7), (3, 7), (4, 7), (5, 7)],
    [(7, 1), (7, 2), (7, 3), (7, 4), (7, 5)],
    [(13, 7), (12, 7), (11, 7), (10, 7), (9, 7)],
    [(7, 13), (7, 12), (7, 11), (7, 10), (7, 9)],
]
BASES = [(0, 0), (9, 0), (9, 9), (0, 9)]
START_DIR = [(1, 0), (0, 1), (-1, 0), (0, -1)]


def px(x: int, y: int) -> tuple[int, int]:
    return X0 + x * CELL, Y0 + y * CELL


def star_points(cx: float, cy: float, outer: float, inner: float, n=5, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        r = outer if i % 2 == 0 else inner
        a = rot + i * math.pi / n
        pts.append((round(cx + math.cos(a) * r), round(cy + math.sin(a) * r)))
    return pts


class BoardCanvas:
    def __init__(self) -> None:
        self.art = Art(SIZE, SIZE, layers=("lacquer", "field", "cells", "detail", "gold"))
        self.mask = Image.new("RGB", (SIZE, SIZE), (0, 0, 0))
        self.m = ImageDraw.Draw(self.mask)
        self._cell_cache: dict[tuple[int, int], tuple[int, int]] = {}

    def at(self, x, y):
        if (x, y) not in self._cell_cache:
            self._cell_cache[(x, y)] = px(x, y)
        return self._cell_cache[(x, y)]

    # --- primitives -------------------------------------------------
    def rect(self, layer, color, mat, x, y, w, h):
        self.art[layer].rect(x, y, w, h, color)
        self.m.rectangle([x, y, x + w - 1, y + h - 1], fill=(mat, 0, 0))

    def rrect(self, layer, color, mat, x, y, w, h, r):
        self.art[layer].rrect(x, y, w, h, r, color)
        self.m.rounded_rectangle([x, y, x + w - 1, y + h - 1], radius=r, fill=(mat, 0, 0))

    def poly(self, layer, color, mat, points):
        self.art[layer].poly(points, color)
        self.m.polygon(points, fill=(mat, 0, 0))

    def ellipse(self, layer, color, mat, x, y, w, h):
        self.art[layer].ellipse(x, y, w, h, color)
        self.m.ellipse([x, y, x + w - 1, y + h - 1], fill=(mat, 0, 0))

    def circle(self, layer, color, mat, cx, cy, r):
        self.ellipse(layer, color, mat, cx - r, cy - r, r * 2, r * 2)

    def line(self, layer, color, mat, x0, y0, x1, y1, width=1):
        self.art[layer].line(x0, y0, x1, y1, color, width)
        self.m.line([x0, y0, x1, y1], fill=(mat, 0, 0), width=width)

    def frame(self, layer, color, mat, x0, y0, x1, y1, width=1):
        self.line(layer, color, mat, x0, y0, x1, y0, width)
        self.line(layer, color, mat, x0, y1, x1, y1, width)
        self.line(layer, color, mat, x0, y0, x0, y1, width)
        self.line(layer, color, mat, x1, y0, x1, y1, width)

    # --- pieces -----------------------------------------------------
    def field(self) -> None:
        self.rect("lacquer", LACQUER, MAT_LACQUER, 0, 0, SIZE, SIZE)
        # gold pinline inside the outer rim
        for inset in (9, 12):
            self.frame("gold", GOLD[2], MAT_GOLD, inset, inset, SIZE - 1 - inset, SIZE - 1 - inset)
        # corner diamonds on the rim
        for cx, cy in ((12, 12), (SIZE - 13, 12), (12, SIZE - 13), (SIZE - 13, SIZE - 13)):
            self.poly("gold", GOLD[4], MAT_GOLD, [
                (cx, cy - 3), (cx + 3, cy), (cx, cy + 3), (cx - 3, cy),
            ])
        # centre studs on each rim side
        for cx, cy in ((SIZE // 2, 11), (SIZE // 2, SIZE - 12), (11, SIZE // 2), (SIZE - 12, SIZE // 2)):
            self.poly("gold", GOLD[3], MAT_GOLD, [
                (cx, cy - 2), (cx + 2, cy), (cx, cy + 2), (cx - 2, cy),
            ])

    def base(self, house: int) -> None:
        r = HOUSES[house]["ramp"]
        bx, by = BASES[house]
        x, y = self.at(bx, by)
        # field
        self.rect("field", r[2], MAT_GEM + house, x, y, CELL * 6, CELL * 6)
        # outer gold frame
        self.frame("gold", GOLD[3], MAT_GOLD, x + 2, y + 2, x + CELL * 6 - 3, y + CELL * 6 - 3)
        # recessed plate
        self.rrect("field", r[1], MAT_GEM + house, x + 9, y + 9, CELL * 6 - 18, CELL * 6 - 18, 13)
        self.frame("gold", GOLD[2], MAT_GOLD, x + 14, y + 14, x + CELL * 6 - 15, y + CELL * 6 - 15)
        self.rrect("field", r[1], MAT_GEM + house, x + 16, y + 16, CELL * 6 - 32, CELL * 6 - 32, 9)
        # engraved watermark: a faceted gem medallion behind the sockets
        wm = mix(r[1], r[5], 0.13)
        cx, cy = x + CELL * 3, y + CELL * 3
        self.poly("field", wm, MAT_GEM + house, star_points(cx, cy, 54, 21, 8, -math.pi / 2))
        self.poly("detail", mix(r[1], r[4], 0.35), MAT_GEM + house, star_points(cx, cy, 22, 9, 4, -math.pi / 2))
        self.art["detail"].circle(cx, cy, 5, mix(r[1], r[5], 0.5))
        # corner brackets
        for ox, oy, sx, sy in ((18, 18, 1, 1), (CELL * 6 - 19, 18, -1, 1),
                               (18, CELL * 6 - 19, 1, -1), (CELL * 6 - 19, CELL * 6 - 19, -1, -1)):
            self.line("gold", GOLD[3], MAT_GOLD, x + ox, y + oy, x + ox + 14 * sx, y + oy, 2)
            self.line("gold", GOLD[3], MAT_GOLD, x + ox, y + oy, x + ox, y + oy + 14 * sy, 2)
        # four sockets
        for cxx, cyy in ((1.5, 1.5), (4.5, 1.5), (1.5, 4.5), (4.5, 4.5)):
            sx, sy = self.at(bx + cxx - 0.5, by + cyy - 0.5)
            sx += 16
            sy += 16
            self.circle("detail", GOLD[1], MAT_GOLD, sx, sy, 25)
            self.circle("detail", GOLD[3], MAT_GOLD, sx, sy, 23)
            self.circle("lacquer", "#05080a", MAT_SOCKET, sx, sy, 20)
            self.circle("lacquer", "#040607", MAT_SOCKET, sx, sy, 17)
            # rim light on the upper-left of the well
            for step in range(7):
                a = math.radians(196 + step * 10)
                self.art["detail"].pixel(
                    round(sx + math.cos(a) * 20), round(sy + math.sin(a) * 20), GOLD[4])

    def home_cell(self, house: int, x: int, y: int) -> None:
        r = HOUSES[house]["ramp"]
        cx, cy = self.at(x, y)
        self.rect("cells", r[2], MAT_GEM + house, cx + 1, cy + 1, CELL - 2, CELL - 2)
        # bevel
        self.rect("cells", r[4], MAT_GEM + house, cx + 1, cy + 1, CELL - 2, 1)
        self.rect("cells", r[3], MAT_GEM + house, cx + 1, cy + 2, 1, CELL - 4)
        self.rect("cells", r[1], MAT_GEM + house, cx + 1, cy + CELL - 2, CELL - 2, 1)
        self.rect("cells", r[1], MAT_GEM + house, cx + CELL - 2, cy + 2, 1, CELL - 4)
        # inset keyline and a quiet centre dot
        self.frame("gold", GOLD[1], MAT_GOLD, cx + 5, cy + 5, cx + CELL - 6, cy + CELL - 6)
        self.poly("detail", r[4], MAT_GEM + house, star_points(cx + 16, cy + 16, 3, 1, 4, -math.pi / 2))

    def cell(self, x: int, y: int, kind: str = "path", house: int = 0, direction=(1, 0)) -> None:
        cx, cy = self.at(x, y)
        if kind == "start":
            r = HOUSES[house]["ramp"]
            fill, hi, lo = r[3], r[5], r[1]
        else:
            fill, hi, lo = (IVORY[3], IVORY[4], IVORY[1]) if (x + y) % 2 == 0 else (mix(IVORY[3], IVORY[2], 0.16), IVORY[4], IVORY[1])
        # tile body with one pixel of grout around it
        self.rect("cells", fill, MAT_IVORY if kind != "start" else MAT_GEM + house,
                  cx + 1, cy + 1, CELL - 2, CELL - 2)
        self.rect("cells", hi, MAT_IVORY if kind != "start" else MAT_GEM + house,
                  cx + 1, cy + 1, CELL - 2, 1)
        self.rect("cells", hi, MAT_IVORY if kind != "start" else MAT_GEM + house,
                  cx + 1, cy + 2, 1, CELL - 4)
        self.rect("cells", lo, MAT_IVORY if kind != "start" else MAT_GEM + house,
                  cx + 1, cy + CELL - 2, CELL - 2, 1)
        self.rect("cells", lo, MAT_IVORY if kind != "start" else MAT_GEM + house,
                  cx + CELL - 2, cy + 2, 1, CELL - 4)
        if kind == "start":
            self.arrow(cx + 16, cy + 16, direction, IVORY[4], IVORY[2], MAT_IVORY)
            self.frame("gold", GOLD[2], MAT_GOLD, cx + 3, cy + 3, cx + CELL - 4, cy + CELL - 4)
        elif kind == "safe":
            self.star(cx + 16, cy + 16, 11)
            self.frame("gold", (GOLD[1][0], GOLD[1][1], GOLD[1][2], 90), MAT_GOLD,
                       cx + 3, cy + 3, cx + CELL - 4, cy + CELL - 4)
        else:
            # quiet carved diamond in the middle of plain path tiles
            self.art["detail"].pixel(cx + 16, cy + 16, IVORY[2])
            self.art["detail"].pixel(cx + 15, cy + 15, IVORY[4])

    def arrow(self, cx, cy, d, color, edge, mat) -> None:
        dx, dy = d
        if dx:
            pts = [(cx - dx * 7, cy - 8), (cx + dx * 8, cy), (cx - dx * 7, cy + 8), (cx - dx * 3, cy)]
        else:
            pts = [(cx - 8, cy - dy * 7), (cx, cy + dy * 8), (cx + 8, cy - dy * 7), (cx, cy - dy * 3)]
        self.poly("detail", edge, mat, pts)
        inner = []
        for i, (x, y) in enumerate(pts):
            inner.append((round(cx + (x - cx) * 0.78), round(cy + (y - cy) * 0.78)))
        self.poly("detail", color, mat, inner)

    def star(self, cx, cy, r) -> None:
        self.poly("detail", GOLD[1], MAT_GOLD, star_points(cx, cy, r + 2.0, (r + 2.0) * 0.46))
        self.poly("detail", GOLD[4], MAT_GOLD, star_points(cx, cy, r, r * 0.44))
        self.poly("detail", GOLD[2], MAT_GOLD, star_points(cx, cy, r * 0.46, r * 0.18))
        self.art["detail"].pixel(cx, cy, GOLD[5])

    def center(self) -> None:
        x, y = self.at(6, 6)
        s = CELL * 3
        self.rect("field", "#0a0e12", MAT_LACQUER, x, y, s, s)
        c = (x + s // 2, y + s // 2)
        corners = [(x, y), (x + s, y), (x + s, y + s), (x, y + s)]
        # west, north, east, south sectors for houses 0..3
        for house, (a, b) in enumerate(((0, 3), (0, 1), (1, 2), (2, 3))):
            r = HOUSES[house]["ramp"]
            self.poly("field", r[3], MAT_GEM + house, [c, corners[a], corners[b]])
        for pt in corners:
            self.line("gold", GOLD[3], MAT_GOLD, c[0], c[1], pt[0], pt[1], 2)
        self.circle("gold", GOLD[1], MAT_GOLD, c[0], c[1], 27)
        self.circle("gold", GOLD[3], MAT_GOLD, c[0], c[1], 24)
        self.poly("gold", GOLD[5], MAT_GOLD, star_points(c[0], c[1], 17, 6, 8, 0))

    def build(self) -> Image.Image:
        self.field()
        for house in range(4):
            self.base(house)
        for house in range(4):
            for x, y in HOME[house]:
                self.home_cell(house, x, y)
        roles = {}
        for i, idx in enumerate(STARTS):
            roles[idx] = ("start", i)
        for idx in STARS:
            roles[idx] = ("safe", 0)
        for idx, (x, y) in enumerate(TRACK):
            kind, house = roles.get(idx, ("path", 0))
            direction = START_DIR[house] if kind == "start" else (1, 0)
            self.cell(x, y, kind, house, direction)
        self.center()
        return self.art.compose().convert("RGB")


def build():
    canvas = BoardCanvas()
    image = canvas.build()
    return image, canvas.mask
