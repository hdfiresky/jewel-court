"""Compose the four yard stills into one contact sheet.

    python tools/make_sheet.py        # docs/base_0..3.png -> docs/base_slots_sheet.png
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
NAMES = ["EMERALD", "RUBY", "AMBER", "LAPIS"]
TINTS = [(47, 207, 157), (227, 85, 112), (240, 182, 79), (91, 140, 240)]

CELL_W, CELL_H = 760, 500
GUTTER, MARGIN, TITLE = 14, 26, 64


def font(size: int) -> ImageFont.FreeTypeFont:
    path = ROOT / "assets" / "fonts" / "Barlow-SemiBold.ttf"
    if path.exists():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def main() -> None:
    frames = [Image.open(DOCS / f"base_{i}.png").convert("RGB") for i in range(4)]
    width = MARGIN * 2 + CELL_W * 2 + GUTTER
    height = MARGIN * 2 + TITLE + (CELL_H + 30) * 2 + GUTTER
    sheet = Image.new("RGB", (width, height), (10, 15, 18))
    draw = ImageDraw.Draw(sheet)
    draw.text((MARGIN, MARGIN - 12), "BASE SLOTS  ·  FOUR HOUSES", font=font(26),
              fill=(214, 176, 106))

    for i, frame in enumerate(frames):
        # the still is 1600x900; take the central square-ish crop
        side = frame.height
        crop = frame.crop(((frame.width - side) // 2, 0, (frame.width + side) // 2, side))
        crop = crop.resize((CELL_W, CELL_H), Image.LANCZOS)
        col, row = i % 2, i // 2
        x = MARGIN + col * (CELL_W + GUTTER)
        y = MARGIN + TITLE + row * (CELL_H + 30 + GUTTER)
        sheet.paste(crop, (x, y))
        tint = TINTS[i]
        draw.rectangle([x - 1, y - 1, x + CELL_W, y + CELL_H], outline=tint)
        draw.text((x + 4, y + CELL_H + 6), NAMES[i], font=font(20), fill=tint)
        draw.text((x + CELL_W - 118, y + CELL_H + 8), f"slots 1-4", font=font(14),
                  fill=(120, 132, 138))

    out = DOCS / "base_slots_sheet.png"
    sheet.save(out)
    print("sheet", out, sheet.size)


if __name__ == "__main__":
    main()
