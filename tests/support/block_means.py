"""A picture's block means: the small, lossless record a gallery picture is pinned by.

A lossy file cannot be compared pixel by pixel from one machine to another, because the encoder amplifies the last
bit of the paint under it (ADR 0033). A block's mean does not move for a last bit, and does for a wash
a fiftieth stronger. So the mean of every block is taken before the picture is encoded and
kept beside it: a PNG a sixteenth of its size each way, 5 to 17 kB (ADR 0115, which has the measurements
the bounds are set by).

`block_means` takes them, `as_png` keeps them, and `furthest_block` says how far a picture is from the ones that
were kept: a fresh paint within `PAINT_BOUND`, the encoded file within `FILE_BOUND`. It paints nothing and reads no file.
"""

import io

import numpy as np
from PIL import Image

#: The side of a block, in pixels.
BLOCK_PX = 16
#: The most a block of a fresh paint, not yet encoded, may be from the kept mean, in levels of 255.
#: Half a level of it is the rounding of the kept mean.
PAINT_BOUND = 1.0
#: The most a block of an encoded file may be. The encoder moves a mean by 2 to 5 levels at quality 82
#: and by up to 8 at 60, so this finds a file of another picture and no finer change.
FILE_BOUND = 10.0


def block_means(picture: Image.Image) -> np.ndarray:
    """Return the mean of each block of a picture, `(down, across, 3)`, in levels of 255.

    A strip narrower than a block at the right or the foot joins the block before it.
    """
    total = np.asarray(picture.convert("RGB"), np.float64)
    count = 1.0
    for axis in (0, 1):
        length = total.shape[axis]
        starts = np.arange(max(length // BLOCK_PX, 1)) * BLOCK_PX
        sizes = np.diff(np.append(starts, length)).astype(np.float64)
        total = np.add.reduceat(total, starts, axis=axis)
        count = count * sizes.reshape([-1 if a == axis else 1 for a in range(3)])
    return total / count


def as_png(means: np.ndarray) -> bytes:
    """Return block means as a PNG's bytes, each to the nearest level."""
    held = io.BytesIO()
    Image.fromarray(np.rint(means).astype(np.uint8)).save(
        held, "PNG", optimize=False, compress_level=9
    )
    return held.getvalue()


def furthest_block(picture: Image.Image, kept: bytes) -> float:
    """Return how far the worst channel of the worst block of a picture is from its kept mean.

    A picture of another shape than the kept one's is infinitely far.
    """
    means = block_means(picture)
    with Image.open(io.BytesIO(kept)) as opened:
        want = np.asarray(opened.convert("RGB"), np.float64)
    if means.shape != want.shape:
        return float("inf")
    return float(np.abs(means - want).max())
