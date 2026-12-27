"""How far apart two lossy pictures are, measured where their encoder's own noise cancels.

A lossy encoder amplifies the last bit of the paint under it: another machine's rounding moves a fifth
of a WebP's pixels by more than 2 levels (ADR 0033). It keeps the mean of a block of pixels, so two
encodings of one picture agree block by block, and two pictures do not (ADR 0115, which has the
measurements the bounds are set by).

`same_picture` is the pin's question, of two files' bytes. `apart` measures; `Apart.near` holds the
measure to the bounds. It reads no file and paints nothing. Lossless files are compared pixel by pixel, by `support.golden`.
"""

import io
from typing import NamedTuple

import numpy as np
from PIL import Image

#: The side of a block, in pixels.
BLOCK_PX = 16
#: The most any block's mean may differ in a channel, in levels of 255.
MOST_IN_A_BLOCK = 5.0
#: The most the blocks may differ on average.
MOST_ON_AVERAGE = 0.8


class Apart(NamedTuple):
    """How far apart two pictures' blocks are, in levels of 255: the furthest, and the mean of them all.

    A block's own difference is that of its worst channel.
    """

    largest: float
    mean: float

    @property
    def near(self) -> bool:
        """Whether the two are one picture encoded twice."""
        return self.largest <= MOST_IN_A_BLOCK and self.mean <= MOST_ON_AVERAGE


def apart(got: np.ndarray, want: np.ndarray) -> Apart:
    """Measure two decoded pictures, each `(height, width, 3)`, block by block.

    A strip narrower than a block at the right or the foot joins the block before it. Two pictures of
    different shapes are infinitely far apart.
    """
    if got.shape != want.shape:
        return Apart(float("inf"), float("inf"))
    differ = np.abs(_block_means(got) - _block_means(want)).max(axis=-1)
    return Apart(float(differ.max()), float(differ.mean()))


def same_picture(got: bytes, want: bytes, *, exact: bool) -> bool:
    """Whether two encoded pictures are one: pixel for pixel, or else within the bounds of `Apart.near`."""
    ours, theirs = _decoded(got), _decoded(want)
    return np.array_equal(ours, theirs) if exact else apart(ours, theirs).near


def _decoded(picture: bytes) -> np.ndarray:
    """Return an encoded picture's pixels, `(height, width, 3)`."""
    with Image.open(io.BytesIO(picture)) as opened:
        return np.asarray(opened.convert("RGB"))


def _block_means(picture: np.ndarray) -> np.ndarray:
    """Return the mean of each block of a picture, channel by channel."""
    total = picture.astype(np.float64)
    count = 1.0
    for axis in (0, 1):
        length = picture.shape[axis]
        starts = np.arange(max(length // BLOCK_PX, 1)) * BLOCK_PX
        total = np.add.reduceat(total, starts, axis=axis)
        sizes = np.diff(np.append(starts, length)).astype(np.float64)
        count = count * sizes.reshape([-1 if a == axis else 1 for a in range(3)])
    return total / count
