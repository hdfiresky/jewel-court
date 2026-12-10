"""Contact sheet for the die throw.

    python tools/make_dice_sheet.py

Reads docs/dice_s0.png .. dice_s5.png and docs/dice_times.txt, both written by
tests/shot_dice.gd at the phase boundaries of that roll.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

CROP = (560, 10, 1090, 690)
FRAME_W, FRAME_H = 400, 513
COLS = 3
GUTTER = 14
CAPTION = 30
HEADER = 64
MARGIN = 22

NOTES = [
    "thrown high",
    "tumbling at a fixed rate",
    "drops to the felt",
    "rolls over an edge",
    "rolling to a stop",
    "rests - 6 up",
]

BG = (14, 16, 20)
INK = (232, 220, 198)
MUTED = (150, 138, 120)
GOLD = (214, 172, 92)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "Barlow-SemiBold.ttf" if bold else "Barlow-Regular.ttf"
    return ImageFont.truetype(str(ROOT / "assets" / "fonts" / name), size)


def main() -> None:
    times = (DOCS / "dice_times.txt").read_text(encoding="utf-8").split()
    frames = []
    for i in range(len(times)):
        img = Image.open(DOCS / f"dice_s{i}.png").convert("RGB")
        frames.append(img.crop(CROP).resize((FRAME_W, FRAME_H), Image.LANCZOS))

    rows = 2
    width = MARGIN * 2 + COLS * FRAME_W + (COLS - 1) * GUTTER
    height = HEADER + rows * (FRAME_H + CAPTION) + (rows - 1) * GUTTER + MARGIN + 34
    sheet = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(sheet)

    draw.text((MARGIN, 18), "SAME SPEED, LONGER THROW", font=font(26, True), fill=INK)
    draw.text(
        (MARGIN, 44),
        "air time = whole turns x 0.18 s and 0.55 s of rolling: more turns take longer, the tumble keeps its rate",
        font=font(15),
        fill=MUTED,
    )

    for n, frame in enumerate(frames):
        col, row = n % COLS, n // COLS
        x = MARGIN + col * (FRAME_W + GUTTER)
        y = HEADER + row * (FRAME_H + CAPTION + GUTTER)
        sheet.paste(frame, (x, y))
        draw.rectangle([x, y, x + FRAME_W - 1, y + FRAME_H - 1], outline=(52, 46, 38))
        draw.text((x + 8, y + FRAME_H + 5), f"{float(times[n]):.2f} s", font=font(15, True), fill=GOLD)
        draw.text((x + 76, y + FRAME_H + 6), NOTES[n], font=font(13), fill=MUTED)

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
