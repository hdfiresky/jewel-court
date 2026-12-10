"""Zoomed crops of the top-down audit still.

    python tools/crops.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "audit_overlay.png"

REGIONS = {
    "crop_left": (500, 400, 780, 540),
    "crop_right": (820, 400, 1100, 540),
    "crop_centre": (700, 350, 940, 540),
    "crop_yard": (490, 130, 760, 380),
}


def main() -> None:
    img = Image.open(SRC).convert("RGB")
    for name, box in REGIONS.items():
        part = img.crop(box)
        part = part.resize((part.width * 3, part.height * 3), Image.LANCZOS)
        out = ROOT / "docs" / f"{name}.png"
        part.save(out)
        print(out.name, part.size)


if __name__ == "__main__":
    main()
