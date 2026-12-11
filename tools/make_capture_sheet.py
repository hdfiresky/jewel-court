"""Contact sheet for the capture duel.

    python tools/make_capture_sheet.py

Reads docs/cap_m0.png .. cap_m7.png (written by tests/shot_capture.gd) and lays
them out 4 x 2 with the elapsed time of each frame.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

CROP = (560, 170, 1040, 770)
FRAME_W, FRAME_H = 384, 480
COLS, ROWS = 4, 2
GUTTER = 14
CAPTION = 30
HEADER = 64
MARGIN = 22

MARKS = ["0.00 s", "0.35 s", "0.70 s", "1.05 s", "1.35 s", "1.70 s", "2.00 s", "2.35 s"]
NOTES = [
    "attacker steps onto the square",
    "the blow lands",
    "the rival falls",
    "the death plays out",
    "the body lies where it fell",
    "the body fades away",
    "the rival reforms in its yard",
    "an empty square, the attack spent",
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
    for i in range(8):
        img = Image.open(DOCS / f"cap_m{i}.png").convert("RGB")
        frames.append(img.crop(CROP).resize((FRAME_W, FRAME_H), Image.LANCZOS))

    width = MARGIN * 2 + COLS * FRAME_W + (COLS - 1) * GUTTER
    height = HEADER + ROWS * (FRAME_H + CAPTION) + (ROWS - 1) * GUTTER + MARGIN + 34
    sheet = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(sheet)

    draw.text((MARGIN, 18), "A CAPTURE IS A KILL", font=font(26, True), fill=INK)
    draw.text(
        (MARGIN, 44),
        "the attacker strikes, the camera pushes in, the rival falls and fades back to its yard",
        font=font(15),
        fill=MUTED,
    )

    for i, frame in enumerate(frames):
        col, row = i % COLS, i // COLS
        x = MARGIN + col * (FRAME_W + GUTTER)
        y = HEADER + row * (FRAME_H + CAPTION + GUTTER)
        sheet.paste(frame, (x, y))
        draw.rectangle([x, y, x + FRAME_W - 1, y + FRAME_H - 1], outline=(52, 46, 38))
        draw.text((x + 8, y + FRAME_H + 5), MARKS[i], font=font(15, True), fill=GOLD)
        draw.text((x + 66, y + FRAME_H + 6), NOTES[i], font=font(13), fill=MUTED)

    draw.text(
        (MARGIN, height - 28),
        "tests/shot_capture.gd - attacker at progress 29, rival at 17 on the same open cell (track 31)",
        font=font(13),
        fill=MUTED,
    )
    out = DOCS / "capture_sheet.png"
    sheet.save(out)
    print("sheet", out, sheet.size)


if __name__ == "__main__":
    main()
