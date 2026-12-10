"""Contact sheet for the die throw.

    python tools/make_dice_sheet.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

CROP = (590, 90, 1090, 690)
FRAME_W, FRAME_H = 400, 480
COLS = 3
GUTTER = 14
CAPTION = 30
HEADER = 64
MARGIN = 22

FRAMES = [0, 2, 4, 6, 8, 10]
MARKS = ["0.00 s", "0.30 s", "0.60 s", "0.90 s", "1.20 s", "1.75 s"]
NOTES = [
    "thrown high, spinning",
    "falling fast toward the felt",
    "lands flat, starts to roll",
    "rolling over an edge",
    "second edge, slowing",
    "stops - 6 up",
]

BG = (14, 16, 20)
INK = (232, 220, 198)
MUTED = (150, 138, 120)
GOLD = (214, 172, 92)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "Barlow-SemiBold.ttf" if bold else "Barlow-Regular.ttf"
    return ImageFont.truetype(str(ROOT / "assets" / "fonts" / name), size)


def main() -> None:
    frames = []
    for i in FRAMES:
        img = Image.open(DOCS / f"dice_m{i}.png").convert("RGB")
        frames.append(img.crop(CROP).resize((FRAME_W, FRAME_H), Image.LANCZOS))

    rows = 2
    width = MARGIN * 2 + COLS * FRAME_W + (COLS - 1) * GUTTER
    height = HEADER + rows * (FRAME_H + CAPTION) + (rows - 1) * GUTTER + MARGIN + 34
    sheet = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(sheet)

    draw.text((MARGIN, 18), "THE DIE LANDS AND ROLLS", font=font(26, True), fill=INK)
    draw.text(
        (MARGIN, 44),
        "tossed with a whole-turn air spin, then one or two quarter-turn rolls across the felt; it stops on the rolled face",
        font=font(15),
        fill=MUTED,
    )

    for n, frame in enumerate(frames):
        col, row = n % COLS, n // COLS
        x = MARGIN + col * (FRAME_W + GUTTER)
        y = HEADER + row * (FRAME_H + CAPTION + GUTTER)
        sheet.paste(frame, (x, y))
        draw.rectangle([x, y, x + FRAME_W - 1, y + FRAME_H - 1], outline=(52, 46, 38))
        draw.text((x + 8, y + FRAME_H + 5), MARKS[n], font=font(15, True), fill=GOLD)
        draw.text((x + 68, y + FRAME_H + 6), NOTES[n], font=font(13), fill=MUTED)

    draw.text(
        (MARGIN, height - 28),
        "tests/shot_dice.gd - one forced roll of 6, camera focused on the tray",
        font=font(13),
        fill=MUTED,
    )
    out = DOCS / "dice_sheet.png"
    sheet.save(out)
    print("sheet", out, sheet.size)


if __name__ == "__main__":
    main()
