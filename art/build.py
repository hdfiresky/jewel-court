"""Build the Jewel Court texture set.

    python art/build.py

Outputs:
    assets/textures/board_albedo.png    2048 (4x nearest from 512 art)
    assets/textures/board_roughness.png
    assets/textures/board_metalness.png
    art/out/board_preview.png           1x source for review
    assets/ui/*.png                     pixel icons
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "art"))
sys.path.insert(0, str(ROOT))

from art.palette import MAT_GEM, MAT_GOLD, MAT_IVORY, MAT_LACQUER, MAT_SOCKET  # noqa: E402

SCALE = 4
OUT = ROOT / "assets" / "textures"
PREVIEW = ROOT / "art" / "out"


def maps_for(mask: Image.Image):
    ids = np.asarray(mask)[:, :, 0]
    rough = np.full(ids.shape, 0.55, np.float32)
    metal = np.zeros(ids.shape, np.float32)
    rough[ids == MAT_LACQUER] = 0.44
    rough[ids == MAT_IVORY] = 0.62
    rough[ids == MAT_GOLD] = 0.36
    rough[ids == MAT_SOCKET] = 0.85
    metal[ids == MAT_GOLD] = 1.0
    gem = ids >= MAT_GEM
    rough[gem] = 0.34
    metal[gem] = 0.32
    return (
        Image.fromarray((rough * 255).astype(np.uint8), "L"),
        Image.fromarray((metal * 255).astype(np.uint8), "L"),
    )


def board() -> None:
    from lanes.board import build

    image, mask = build()
    OUT.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    big = image.resize((image.width * SCALE, image.height * SCALE), Image.NEAREST)
    big = big.filter(ImageFilter.GaussianBlur(0.8))
    big.save(OUT / "board_albedo.png")
    rough, metal = maps_for(mask)
    rough.resize((rough.width * SCALE, rough.height * SCALE), Image.NEAREST).save(
        OUT / "board_roughness.png")
    metal.resize((metal.width * SCALE, metal.height * SCALE), Image.NEAREST).save(
        OUT / "board_metalness.png")
    image.save(PREVIEW / "board_preview.png")
    print("board  albedo/rough/metal ->", OUT)


def ui() -> None:
    from lanes.ui import build_all
    build_all(ROOT / "assets" / "ui")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "board"):
        board()
    if which in ("all", "ui"):
        ui()
