"""Measure the tone of a patch beside a patch of a scan: how strong its grain is at each size, and how even.

Give each picture as `path` or `path@left,top,side`, a square cut from it at its own size. Cut a patch of one passage of
paint with no line or edge in it, at the same print size in each, or the numbers say nothing.

`grain` is the standard deviation of the 8-bit tone left between one blur and the next, for features about that many
pixels wide. `even` is how much the grain's strength differs from one part of the patch to another, as a share: near 0 is
noise laid on by a machine, the same all over.
"""

import argparse
import logging
from pathlib import Path

import numpy as np
from PIL import Image

from pyntpot.ink import blurred

SIZES = (1, 2, 4, 8, 16)


def patch(where: str) -> np.ndarray:
    """The luminance of a picture, or of the square cut from it."""
    name, _, cut = where.partition("@")
    image = Image.open(Path(name)).convert("L")
    if cut:
        left, top, side = (int(each) for each in cut.split(","))
        image = image.crop((left, top, left + side, top + side))
    return np.asarray(image, np.float32)


def measured(tone: np.ndarray) -> dict[str, float]:
    """The numbers of one patch."""
    said, last = {"mean": float(tone.mean())}, tone
    for size in SIZES:
        smooth = blurred(tone, size)
        said[f"grain {size} px"] = float((last - smooth).std())
        last = smooth
    fine = tone - blurred(tone, 4)
    n = 16
    h, w = (length // n * n for length in fine.shape)
    blocks = fine[:h, :w].reshape(h // n, n, w // n, n).std(axis=(1, 3))
    said["even"] = float(blocks.std() / max(blocks.mean(), 1e-6))
    return said


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ask.add_argument("pictures", nargs="+", help="path, or path@left,top,side")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    each = [measured(patch(where)) for where in ask.parse_args().pictures]
    for key in each[0]:
        logging.info("%-12s%s", key, "".join(f"{one[key]:>10.2f}" for one in each))
