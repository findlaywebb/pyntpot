"""Lettering over an image: marks stroked by the nib and laid on a painted array.

Key function: `letter_over`, which strokes a hand's marks onto a nib plate at a multiple of
the image's size, brings it down to the image's size and lays it on by its alpha.

It does not choose, place or write names (the caller's `Hand` writes the marks), and it
writes no file: the plate lives in memory and the image comes back as a new array.

Invariants: the marks are in the image's pixels; the result equals the plate written
lossless, reopened, shrunk with Lanczos and laid on, bit for bit, because the 8-bit step
of that round trip is kept on purpose; the image passed in is never written into; with no
marks the result is a copy of the image.
"""

from collections.abc import Sequence

import numpy as np

from pyntpot.ink.plate_resize import grown_bilinear, shrunk_rgba
from pyntpot.ink.sheet import Canvas
from pyntpot.letters.nib import NibSurface, nib_rgba
from pyntpot.letters.setting import Mark
from pyntpot.letters.style import NibGroups

_IMAGE_NDIM = 3  # an image is (h, w, 3)
_CHANNELS = 3


def letter_over(
    image: np.ndarray,
    marks: Sequence[Mark],
    groups: NibGroups | None = None,
    *,
    gran_px: float,
    scale: int = 2,
    dark: np.ndarray | None = None,
) -> np.ndarray:
    """Letter the marks over an image and return the result.

    The nib plate is stroked at `scale` times the image's size, brought down to it with
    Lanczos, and laid over the image by its alpha. The plate keeps its 8-bit conversion
    before the shrink, on purpose: it makes the result identical to writing the plate
    lossless, reopening it and shrinking it (ADR 0073 rule 8). The marks are in the image's
    pixels, as a `Hand` writes them. It does not choose, place or write names, and it writes
    no file.

    Args:
        image: The picture, `(h, w, 3)` float in 0 to 1; not written into.
        marks: What to draw, in the image's pixels.
        groups: The style groups the nib reads; None is `NibGroups()`.
        gran_px: The paper's granulation cell, in the image's pixels. The plate is stroked
            at `gran_px * scale`. There is no default: it is the grain of the paper the image
            was painted on.
        scale: How many times larger than the image the plate is stroked.
        dark: How dark the ground is under each pixel of the image, `(h, w)` in 0 to 1, as
            the nib's backing wash reads it, grown bilinearly to the plate; None is bare paper.

    Returns:
        A new `(h, w, 3)` array of the image's dtype promoted with float32 (float32 for a
        float32 image, as `paper_plate` returns): the image with the lettering laid on, or a
        copy of the image when the marks drew nothing.

    Raises:
        ValueError: When `image` is not `(h, w, 3)` or is empty, `scale` is below 1, or `dark` is not
            the image's `(h, w)`.
    """
    if image.ndim != _IMAGE_NDIM or image.shape[2] != _CHANNELS or min(image.shape[:2]) < 1:
        raise ValueError(f"image must be (h, w, 3), got shape {image.shape}")
    if scale < 1:
        raise ValueError(f"scale must be at least 1, got {scale}")
    h, w = image.shape[:2]
    if dark is not None and dark.shape != (h, w):
        raise ValueError(f"dark must match the image's {(h, w)}, got shape {dark.shape}")
    big = (w * scale, h * scale)
    darkness = np.zeros((big[1], big[0]), np.float32) if dark is None else grown_bilinear(dark, big)
    surface = NibSurface(Canvas.pixels(w=big[0], h=big[1]), float(scale), darkness, gran_px * scale)
    drawn = nib_rgba(marks, surface, NibGroups() if groups is None else groups)
    if drawn is None:
        return image.copy()
    rgba = np.asarray(shrunk_rgba(*drawn, (w, h)), np.float32) / 255
    alpha = rgba[..., 3:]
    return image * (1 - alpha) + rgba[..., :3] * alpha
