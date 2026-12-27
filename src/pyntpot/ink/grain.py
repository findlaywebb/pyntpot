"""Grain: fine noise with no lattice in it, and the tooth a pen or a crayon catches.

Key functions: `grain`, noise of one size that looks the same whichever way it is turned;
`rank`, the share of such a field that lies lower, which is what a tone is held against;
`tooth`, a sheet's own fine height, sharpened with grain so that it has detail at a pixel;
`full_size` and `resized`, for grain on a proof, which is the full-size grain averaged.

It paints nothing. `pyntpot.ink.noise.value_noise` makes fields on a square lattice, which is
invisible at 20 pixels and shows as blocks at 2: this is for sizes where it would.

Invariants: a grain's mean is about 0 and its spread is 1; every field is `float32`; a sheet's tooth is a
pure function of its seed, its size and its scale.
"""

import math

import numpy as np
from PIL import Image

from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import F32, blur
from pyntpot.ink.sheet import Sheet

#: The Gaussian's sigma, as a share of the grain's size, and the least it may be in pixels.
_SIGMA, _LEAST_SIGMA = 0.42, 0.35
#: How many grain sizes wide the blur is that takes the clouds out of the noise, and its least.
_CLOUDS, _LEAST_CLOUDS_PX = 1.6, 1.0
#: A field flatter than this has no spread to be scaled by.
_FLAT = 1e-6
#: The slope of the logistic curve that stands in for a normal distribution's.
_LOGISTIC = 1.7
#: The size of the grain in a tooth, and its weight beside the sheet's own height.
_TOOTH_PX, _TOOTH_GRAIN, _TOOTH_PAPER = 1.7, 0.9, 0.45
#: The blur that leaves the sheet's own height its fine part, and the spread of that part on a
#: plain sheet at full size: a proof's is less, because its grain is averaged away.
_TOOTH_BLUR_PX, _PAPER_SPREAD = 7.0, 0.073


def grain(shape: tuple[int, int], size_px: float, rng: np.random.Generator) -> np.ndarray:
    """Noise whose features are about `size_px` across, the same in every direction.

    Args:
        shape: The field's rows and columns.
        size_px: How far across a grain is, in pixels.
        rng: The generator the noise is drawn from.

    Returns:
        The field, `float32`, with a mean of about 0 and a spread of 1.
    """
    sigma = max(size_px * _SIGMA, _LEAST_SIGMA)
    field = _smoothed(rng.standard_normal(shape, F32), sigma)
    return _unit(field - blur(field, max(size_px * _CLOUDS, _LEAST_CLOUDS_PX)))


def rank(field: np.ndarray) -> np.ndarray:
    """The share of a field of unit spread that lies lower than each pixel, 0 to 1."""
    return 1.0 / (1.0 + np.exp(-F32(_LOGISTIC) * field))


def tooth(sheet: Sheet) -> np.ndarray:
    """The fine part of a sheet's height, with grain down to a pixel, high where the paper is.

    It is worked out once for a sheet and kept on it, so it is not to be written to.
    """
    paper, seed, held = sheet._tooth
    if held is None or paper is not sheet.paper or seed != sheet.seed:
        held = _worked_tooth(sheet)
        held.flags.writeable = False
        sheet._tooth = sheet.paper, sheet.seed, held
    return held


def _worked_tooth(sheet: Sheet) -> np.ndarray:
    """`tooth`, from the paper."""
    own = (sheet.paper - blur(sheet.paper, _TOOTH_BLUR_PX * sheet.scale)) / _PAPER_SPREAD
    shape, rng = (sheet.h, sheet.w), keyed_rng(sheet.seed, "tooth")
    if sheet.scale < 1:
        fine = resized(grain(full_size(shape, sheet.scale), _TOOTH_PX, rng), shape)
    else:
        fine = grain(shape, _TOOTH_PX * sheet.scale, rng)
    return (F32(_TOOTH_PAPER) * own + F32(_TOOTH_GRAIN) * fine).astype(F32)


def full_size(shape: tuple[int, int], scale: float) -> tuple[int, int]:
    """The rows and columns that a plate at a scale has at full size."""
    return max(round(shape[0] / scale), 1), max(round(shape[1] / scale), 1)


def resized(field: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """A field at another size: the mean of what each pixel covers, or drawn out between them."""
    larger = shape[0] > field.shape[0]
    how = Image.Resampling.BILINEAR if larger else Image.Resampling.BOX
    return np.asarray(Image.fromarray(field.astype(F32), "F").resize(shape[::-1], how), F32)


def _unit(field: np.ndarray) -> np.ndarray:
    """A field over its own spread; a flat one as it is."""
    return (field / F32(max(float(field.std()), _FLAT))).astype(F32)


def _smoothed(field: np.ndarray, sigma: float) -> np.ndarray:
    """A field through a true Gaussian of a pixel or so, wrapped at its edges."""
    reach = math.ceil(3 * sigma)
    weights = np.exp(-0.5 * (np.arange(-reach, reach + 1) / sigma) ** 2)
    weights /= weights.sum()
    for axis in (0, 1):
        total = np.zeros_like(field)
        for shift, weight in enumerate(weights):
            total += F32(weight) * np.roll(field, shift - reach, axis)
        field = total
    return field
