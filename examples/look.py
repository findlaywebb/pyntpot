"""Look at a picture the way it is judged: whole and small, then close, pixel for pixel.

A picture that reads well small can be smooth, flat and mechanical at its own size. This paints a script's
picture, or takes one already painted, and writes two files beside it:

- `<name>-whole.png`: the whole picture, small.
- `<name>-crops.png`: seven crops at 1:1, from the four corners, the centre, the busiest part and the
  emptiest, and a key that shows where each was cut. The sheet is under 1,500 pixels wide, so a viewer
  that shrinks a large image leaves it alone.

With `--beside` a second picture, such as a scan of an old print, is shown in the same two ways next to the first:
its whole to the right, and its seven crops underneath. One wider than the picture is brought down to its
width first, so that a crop of each covers the same share of its page.

Run it with a script or an image, and an output directory:
`uv run python examples/look.py examples/pictures/koi.py out/ --beside scan.jpg`. `--size` is passed to the script.
It imports nothing of pyntpot, and it judges nothing: it shows.
"""

import argparse
import logging
import runpy
import sys
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)

#: The side of a crop, the gap between crops and the height of the line over each, in pixels.
SIDE, GAP, LINE = 370, 4, 20
#: How many crops stand in a row of the sheet.
ACROSS = 4
#: How much of the busiest or the emptiest crop another may cover.
HALF = 0.5
#: The most the whole view is, wide and high.
WHOLE = (740, 900)
GROUND, INK, MARK = "#ffffff", "#222222", "#d0021b"

type Spot = tuple[str, int, int]


def spots(image: Image.Image, side: int) -> list[Spot]:
    """Where the seven crops are cut: the name of each, its left and its top.

    The busiest is where the tone changes most from pixel to pixel, and the emptiest where it changes least, of
    the places that lie at least half clear of the five crops before them.
    """
    right, foot = image.width - side, image.height - side
    fixed = [
        ("top left", 0, 0),
        ("top right", right, 0),
        ("centre", right // 2, foot // 2),
        ("bottom left", 0, foot),
        ("bottom right", right, foot),
    ]
    tone = np.asarray(image.convert("L"), np.float32)
    change = np.zeros_like(tone)
    change[:, 1:] += np.abs(np.diff(tone, axis=1))
    change[1:] += np.abs(np.diff(tone, axis=0))
    total = np.pad(change.astype(np.float64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    step = max(side // 4, 1)
    found = []
    for y in range(0, foot + 1, step):
        for x in range(0, right + 1, step):
            busy = total[y + side, x + side] - total[y, x + side] - total[y + side, x] + total[y, x]
            taken = max(_shared(x, y, at, side) for at in fixed)
            found.append((taken > HALF, float(busy), x, y))
    clear = [each for each in found if not each[0]] or found
    busiest = max(clear, key=lambda each: each[1])
    emptiest = min(clear, key=lambda each: each[1])
    return [*fixed, ("busiest", *busiest[2:]), ("emptiest", *emptiest[2:])]


def _shared(x: int, y: int, spot: Spot, side: int) -> float:
    """The share of a crop at `x`, `y` that another crop covers."""
    wide, high = side - abs(x - spot[1]), side - abs(y - spot[2])
    return max(wide, 0) * max(high, 0) / side**2


def crop_sheet(image: Image.Image, title: str) -> Image.Image:
    """The seven crops at 1:1 and the key, four in a row, each with its name over it."""
    side = min(SIDE, image.width, image.height)
    places = spots(image, side)
    key = image.copy()
    key.thumbnail((SIDE, SIDE), Image.Resampling.LANCZOS)
    scale = key.width / image.width
    pen, font = ImageDraw.Draw(key), ImageFont.load_default(13)
    for number, (_, x, y) in enumerate(places, start=1):
        box = [round(at * scale) for at in (x, y, x + side - 1, y + side - 1)]
        pen.rectangle(box, outline=MARK)
        pen.text((box[0] + 4, box[1] + 2), str(number), fill=MARK, font=font)
    cells = [
        (f"{number} {name}", image.crop((x, y, x + side, y + side)))
        for number, (name, x, y) in enumerate(places, start=1)
    ]
    cells.append((f"{title}, {image.width} x {image.height}", key))
    sheet = Image.new("RGB", (ACROSS * (SIDE + GAP) - GAP, 2 * (LINE + SIDE + GAP) - GAP), GROUND)
    label = ImageDraw.Draw(sheet)
    for index, (name, cell) in enumerate(cells):
        down, over = divmod(index, ACROSS)
        left, top = over * (SIDE + GAP), down * (LINE + SIDE + GAP)
        label.text((left + 2, top + 2), name, fill=INK, font=font)
        sheet.paste(cell, (left, top + LINE))
    return sheet


def _joined(images: Sequence[Image.Image], *, across: bool) -> Image.Image:
    """Put images side by side, or one over another."""
    wide, high = [image.width for image in images], [image.height for image in images]
    gaps = (len(images) - 1) * 3 * GAP
    size = (sum(wide) + gaps, max(high)) if across else (max(wide), sum(high) + gaps)
    out, at = Image.new("RGB", size, GROUND), 0
    for image in images:
        out.paste(image, (at, 0) if across else (0, at))
        at += (image.width if across else image.height) + 3 * GAP
    return out


def painted(script: Path, out_dir: Path, size: int | None) -> Path:
    """Run a script's `main`, at its own size unless one is given, and return the picture it wrote."""
    sys.path.insert(0, str(script.resolve().parent))
    try:
        main = runpy.run_path(str(script), run_name="looked_at")["main"]
        written = main(out_dir) if size is None else main(out_dir, size=size)
    finally:
        sys.path.pop(0)
    if not isinstance(written, Path):
        raise TypeError(f"{script.name}'s main returned {written!r}, not where its picture is")
    return written


def look(
    what: Path, out_dir: Path, size: int | None = None, beside: Path | None = None
) -> tuple[Path, Path]:
    """Write the whole view and the crops of a picture.

    Args:
        what: A script with a `main(out_dir, size=...)`, or an image.
        out_dir: The directory the picture and the two views are written into.
        size: The width a script paints at, in pixels; its own when `None`.
        beside: A picture to show with it.

    Returns:
        The paths of the whole view and of the crops.
    """
    path = painted(what, out_dir, size) if what.suffix == ".py" else what
    shown = [(path.stem, Image.open(path).convert("RGB"))]
    if beside is not None:
        other = Image.open(beside).convert("RGB")
        width = shown[0][1].width
        if other.width > width:
            high = max(round(other.height * width / other.width), 1)
            other = other.resize((width, high), Image.Resampling.LANCZOS)
        shown.append((beside.stem, other))
    small = []
    for _, image in shown:
        whole = image.copy()
        whole.thumbnail(WHOLE, Image.Resampling.LANCZOS)
        small.append(whole)
    out_dir.mkdir(parents=True, exist_ok=True)
    views = {
        "whole": _joined(small, across=True),
        "crops": _joined([crop_sheet(image, title) for title, image in shown], across=False),
    }
    written = []
    for view, image in views.items():
        written.append(out_dir / f"{path.stem}-{view}.png")
        image.save(written[-1])
        logger.info("wrote %s", written[-1])
    return written[0], written[1]


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ask.add_argument("what", type=Path, help="a script that paints a picture, or an image")
    ask.add_argument("out_dir", type=Path, help="the directory the views are written into")
    ask.add_argument("--size", type=int, help="the width a script paints at")
    ask.add_argument("--beside", type=Path, help="a picture to compare it with")
    given = ask.parse_args()
    logging.basicConfig(level=logging.INFO)
    look(given.what, given.out_dir, given.size, given.beside)
