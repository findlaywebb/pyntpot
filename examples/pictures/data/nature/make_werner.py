"""Rebuild `werner.json`: Syme's 110 colours, their examples and their swatches.

The words are in `werner-transcription.txt`, read off the table plates of the 1821 edition. It
fetches nothing: give it a folder of those plates' page images, saved as `nPAGE.jpg`, at the
addresses `README.md` beside it gives, and it takes each swatch's colour from its scan.
"""

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

#: Each plate: page image, first and last colour on it, the swatch column, and the middles of
#: the first and last swatches. The last three are thousandths of `SPAN` from `ORIGIN`.
PLATES = (
    (39, 1, 8, 313, 243, 1287),
    (43, 9, 16, 305, 187, 1217),
    (47, 17, 23, 312, 185, 1058),
    (55, 24, 34, 308, 167, 1412),
    (59, 35, 45, 345, 167, 1430),
    (63, 46, 53, 329, 213, 1223),
    (65, 54, 61, 333, 210, 1245),
    (84, 62, 68, 236, 200, 1090),
    (78, 69, 75, 280, 205, 1067),
    (89, 76, 81, 318, 218, 920),
    (92, 82, 90, 255, 224, 1387),
    (94, 91, 99, 233, 235, 1381),
    (99, 100, 110, 330, 149, 1607),
)
#: The corner the places are measured from, as shares of the page, and their unit's share of
#: the page's width.
ORIGIN, SPAN = (0.08, 0.10), 0.86
#: Half the side of the square sampled in the middle of a swatch, in thousandths of `SPAN`.
HALF = 28


def swatches(folder: Path) -> dict[int, dict[str, list[int]]]:
    """Each colour's swatch and the bare paper of its plate, as the middle of their pixels."""
    out = {}
    for page, first, last, x, top, bottom in PLATES:
        image = np.asarray(Image.open(folder / f"n{page}.jpg").convert("RGB"))
        high, wide = image.shape[:2]
        unit = SPAN * wide / 1000
        paper = np.median(
            image[int(high * 0.86) : int(high * 0.93), wide // 4 : -wide // 4], (0, 1)
        )
        for i, y in enumerate(np.linspace(top, bottom, last - first + 1)):
            row, col = int(ORIGIN[1] * high + y * unit), int(ORIGIN[0] * wide + x * unit)
            half = int(HALF * unit)
            patch = image[row - half : row + half, col - half : col + half]
            out[first + i] = {
                "rgb": [int(v) for v in np.median(patch, (0, 1))],
                "paper": [int(v) for v in paper],
            }
    return out


def words(path: Path) -> list[dict[str, Any]]:
    """The transcription as one entry a colour."""
    head, *lines = path.read_text(encoding="utf-8").splitlines()
    out: list[dict[str, Any]] = [
        dict(zip(head.split("|"), ln.split("|"), strict=True)) for ln in lines
    ]
    for entry in out:
        entry["no"] = int(entry["no"])
    return out


def main() -> None:
    """Write `werner.json` from the folder of page images named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of page images")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    colour = swatches(given.sources)
    rows = [
        e | colour[e["no"]] for e in words(Path(__file__).with_name("werner-transcription.txt"))
    ]
    text = json.dumps(rows, indent=0, ensure_ascii=False)
    (given.out / "werner.json").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
