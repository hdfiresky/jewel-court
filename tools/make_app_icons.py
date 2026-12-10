"""Derive launcher icons from the 512 px master written by tools/make_icons.gd.

    python tools/make_app_icons.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ICONS = ROOT / "assets" / "icons"


def main() -> None:
    master = Image.open(ICONS / "icon_512.png").convert("RGBA")

    master.resize((192, 192), Image.LANCZOS).save(ICONS / "android_192.png")

    # adaptive foreground: art inside the 66% safe circle, transparent elsewhere
    fg = Image.new("RGBA", (432, 432), (0, 0, 0, 0))
    art = master.resize((286, 286), Image.LANCZOS)
    fg.alpha_composite(art, ((432 - 286) // 2, (432 - 286) // 2))
    fg.save(ICONS / "android_fg_432.png")

    bg = Image.new("RGBA", (432, 432), (13, 21, 25, 255))
    bg.save(ICONS / "android_bg_432.png")

    master.save(
        ICONS / "jewel_court.ico",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print("icons written to", ICONS)


if __name__ == "__main__":
    main()
