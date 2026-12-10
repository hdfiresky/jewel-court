"""Where does the art actually put the yard sockets?

    python tools/probe_sockets.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "art"))
sys.path.insert(0, str(ROOT))

from art.palette import MAT_SOCKET  # noqa: E402
from lanes.board import build  # noqa: E402

CELL = 32.0
MARGIN = 16.0


def blobs(mask: np.ndarray) -> list[tuple[float, float, int]]:
    h, w = mask.shape
    seen = np.zeros_like(mask, bool)
    out = []
    for y in range(h):
        for x in range(w):
            if not mask[y, x] or seen[y, x]:
                continue
            stack = [(y, x)]
            seen[y, x] = True
            pts = []
            while stack:
                cy, cx = stack.pop()
                pts.append((cy, cx))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
            ys = [p[0] for p in pts]
            xs = [p[1] for p in pts]
            if len(pts) > 200:
                out.append((float(np.mean(xs)), float(np.mean(ys)), len(pts)))
    return out


def main() -> None:
    image, mask = build()
    ids = np.asarray(mask)[:, :, 0]
    print("art size", image.size, "cell px", CELL, "margin", MARGIN)
    found = blobs(ids == MAT_SOCKET)
    print(len(found), "sockets")
    for cx, cy, n in sorted(found, key=lambda b: (round(b[1] / 64), b[0])):
        col = (cx - MARGIN) / CELL
        row = (cy - MARGIN) / CELL
        print(f"  px ({cx:6.1f},{cy:6.1f})  cells ({col:5.2f},{row:5.2f})  area {n}")


if __name__ == "__main__":
    main()
