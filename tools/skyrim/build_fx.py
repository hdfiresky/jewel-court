"""Extract the game's own spell textures from the Skyrim archives.

Godot cannot load a Skyrim .nif shader setup, but the effect *textures* are what the
effects look like, so they are lifted straight out of the BSA and re-used as additive
billboards in `scripts/game/fx.gd`:

  fire_wave   FireWave01         a rising flame sheet, scrolled along V
  shock_bolt  ShockBoltTile01    a writhing bolt strip, scrolled along V
  ice_shards  IceShards01        a 4x4 sheet of ice shards
  wisps       MagicIceWisps      a 2x2 sheet of mist tufts (venom)
  drops       FluidDrops02       a 2x2 sheet of fluid drops (venom)
  flash       GlowSlightFlash    a soft round flash for impacts
  glow_spot   FXGlowSpotLinearAlpha  a hot core glow

Usage: python tools/skyrim/build_fx.py
Output: assets/fx/<name>.png
"""
import io
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from skyrim_toolkit import bsa  # noqa: E402

OUT = ROOT / "assets" / "fx"

# name, archive path, longest side to keep (the sheets are huge for what we draw)
SOURCES = [
    ("fire_wave", "textures\\effects\\FireWave01.dds", 1024),
    ("shock_bolt", "textures\\effects\\ShockBoltTile01.dds", 1024),
    ("ice_shards", "textures\\effects\\IceShards01.dds", 256),
    ("wisps", "textures\\effects\\MagicIceWisps.dds", 512),
    ("drops", "textures\\effects\\FluidDrops02.dds", 128),
    ("flash", "textures\\effects\\GlowSlightFlash.dds", 256),
    ("glow_spot", "textures\\effects\\FXGlowSpotLinearAlpha.dds", 256),
]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    archive = bsa.ArchiveSet(verbose=False)
    missing = 0
    for name, path, cap in SOURCES:
        raw = archive.read(path)
        if raw is None:
            print(f"missing  {path}")
            missing += 1
            continue
        image = Image.open(io.BytesIO(raw)).convert("RGBA")
        longest = max(image.size)
        if longest > cap:
            scale = cap / longest
            image = image.resize(
                (max(1, round(image.width * scale)), max(1, round(image.height * scale))),
                Image.LANCZOS,
            )
        dest = OUT / f"{name}.png"
        image.save(dest, optimize=True)
        print(f"wrote    {dest.relative_to(ROOT)}  {image.width}x{image.height}")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
