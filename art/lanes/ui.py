"""UI glyphs, drawn at 32 px and shown at 1x/1.5x with nearest filtering.

These are inlay marks rather than retro sprites: two gold tones, no keyline,
so they sit quietly on dark glass panels.
"""

from __future__ import annotations

import math
from pathlib import Path

from artkit import Art, Asset
from palette import GOLD, IVORY

G1 = GOLD[1]
G2 = GOLD[2]
G3 = GOLD[3]
G4 = GOLD[4]
G5 = GOLD[5]
INK = "#0b0a0c"


def icon(name: str, draw, w: int = 32, h: int = 32) -> None:
    a = Art(w, h, layers=("ink", "hi"))
    draw(a)
    Asset(a, name).save(Path("assets/ui"))


def dot(a, x, y, r, color, layer="ink"):
    a[layer].circle(x, y, r, color)


def glyph(a, rows, x, y, color, layer="ink"):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == "#":
                a[layer].pixel(x + i, y + j, color)


def crown(a) -> None:
    b = a["ink"]
    b.poly([(6, 27), (26, 27), (25, 20), (21, 23), (16, 12), (11, 23), (7, 20)], G3)
    b.poly([(7, 26), (25, 26), (24, 21), (21, 23), (16, 13), (11, 23), (8, 21)], G4)
    b.poly([(7, 20), (5, 13), (10, 18)], G4)
    b.poly([(25, 20), (27, 13), (22, 18)], G4)
    a["hi"].poly([(16, 12), (13, 18), (19, 18)], G5)
    b.rect(6, 28, 20, 2, G2)
    dot(a, 16, 24, 2, G5)
    dot(a, 10, 25, 1, G5)
    dot(a, 22, 25, 1, G5)


def gem(a) -> None:
    a["ink"].poly([(16, 3), (27, 12), (16, 29), (5, 12)], "#e8e8e8")
    a["ink"].poly([(16, 3), (21, 12), (16, 29), (11, 12)], "#ffffff")
    a["hi"].poly([(16, 5), (19, 12), (16, 15), (13, 12)], "#ffffff")
    a["ink"].poly([(5, 12), (11, 12), (16, 29)], "#a6a6a6")
    a["ink"].poly([(27, 12), (21, 12), (16, 29)], "#cfcfcf")
    a["hi"].line(6, 12, 26, 12, "#ffffff")


def sound_on(a) -> None:
    b = a["ink"]
    b.poly([(4, 13), (9, 13), (15, 7), (15, 25), (9, 19), (4, 19)], G3)
    for i, r in enumerate((8, 6)):
        for k in range(9):
            ang = math.radians(-55 + k * 110 / 8)
            x = 17 + math.cos(ang) * (r + 1)
            y = 16 + math.sin(ang) * (r + 1)
            b.pixel(round(x), round(y), G4 if i == 0 else G3)
    a["hi"].rect(5, 14, 3, 4, G5)


def sound_off(a) -> None:
    b = a["ink"]
    b.poly([(4, 13), (9, 13), (15, 7), (15, 25), (9, 19), (4, 19)], G3)
    for k in range(7):
        b.pixel(18 + k, 11 + k, G2)
        b.pixel(18 + k, 21 - k, G2)
    b.pixel(21, 16, G2)


def help(a) -> None:
    b = a["ink"]
    glyph(a, [
        ".####.",
        "#....#",
        ".....#",
        "....#.",
        "...#..",
        "...#..",
        "......",
        "...#..",
    ], 9, 8, G3)
    # ring, two pixels thick, broken where the glyph sits
    for k in range(48):
        ang = k / 48 * math.tau
        if 5.9 < ang < 7.2:
            continue
        x = 16 + math.cos(ang) * 13
        y = 16 + math.sin(ang) * 13
        b.pixel(round(x), round(y), G2)


def home(a) -> None:
    b = a["ink"]
    b.poly([(16, 4), (28, 15), (25, 15), (25, 28), (7, 28), (7, 15), (4, 15)], G3)
    b.poly([(8, 16), (16, 8), (24, 16), (24, 26), (8, 26)], INK)
    b.rect(13, 19, 6, 7, G3)
    a["hi"].line(16, 5, 6, 14, G5)
    a["hi"].line(16, 5, 26, 14, G5)


def restart(a) -> None:
    b = a["ink"]
    for k in range(42):
        ang = math.radians(-40 + k * 300 / 41)
        x = 16 + math.cos(ang) * 11
        y = 16 + math.sin(ang) * 11
        b.pixel(round(x), round(y), G3)
        b.pixel(round(x + math.cos(ang)), round(y + math.sin(ang)), G3)
    b.poly([(3, 9), (12, 10), (7, 17)], G4)


def play(a) -> None:
    a["ink"].poly([(10, 7), (25, 16), (10, 25)], G4)
    a["hi"].poly([(12, 10), (21, 16), (12, 22)], G5)


def camera(a) -> None:
    b = a["ink"]
    b.rrect(3, 10, 26, 16, 3, G3)
    b.rrect(4, 11, 24, 14, 2, INK)
    b.rect(11, 6, 10, 5, G3)
    b.rect(12, 7, 8, 3, INK)
    for k in range(28):
        ang = k / 28 * math.tau
        x = 16 + math.cos(ang) * 6
        y = 17 + math.sin(ang) * 6
        b.pixel(round(x), round(y), G3)
    b.circle(16, 17, 3, G4)
    a["hi"].pixel(14, 15, G5)
    a["hi"].line(5, 11, 25, 11, G5)


def close(a) -> None:
    for k in range(8):
        a["ink"].pixel(12 + k, 12 + k, G3)
        a["ink"].pixel(20 - k, 12 + k, G3)
        a["ink"].pixel(12 + k, 13 + k, G2)
        a["ink"].pixel(20 - k, 13 + k, G2)


def star(a) -> None:
    pts = []
    for i in range(10):
        r = 13 if i % 2 == 0 else 5.5
        ang = -math.pi / 2 + i * math.pi / 5
        pts.append((round(16 + math.cos(ang) * r), round(16 + math.sin(ang) * r)))
    a["ink"].poly(pts, G4)
    a["hi"].pixel(16, 14, G5)


def dice(a) -> None:
    b = a["ink"]
    b.rrect(6, 6, 20, 20, 4, G2)
    b.rrect(7, 7, 18, 18, 3, INK)
    for x, y in ((12, 12), (20, 12), (16, 16), (12, 20), (20, 20)):
        dot(a, x, y, 2, G4)


def build_all(root) -> None:
    icon("icon_crown", crown)
    icon("icon_gem", gem)
    icon("icon_sound_on", sound_on)
    icon("icon_sound_off", sound_off)
    icon("icon_help", help)
    icon("icon_home", home)
    icon("icon_restart", restart)
    icon("icon_play", play)
    icon("icon_cam", camera)
    icon("icon_close", close)
    icon("icon_star", star)
    icon("icon_dice", dice)
    print("ui icons ->", root)
