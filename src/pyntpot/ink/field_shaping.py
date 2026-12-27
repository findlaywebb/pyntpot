"""The fields a mark is given: masks from outlines, and one field from another.

Key functions: `filled`, closed outlines as a coverage mask; `blurred`, a field smoothed; `ramp`,
a field eased from 0 to 1 between two of its values; `resized`, a field at another size.

They paint nothing and know no sheet: every length is in the plate's own pixels. To proof a picture,
work the points out at full size and multiply them by the sheet's scale. How far a pixel is
from an edge or a line is `field_distances`.

Invariants: a pixel spans from its index to the next, so the first one's middle is at (0.5, 0.5)
and y runs down; every field comes back as a new `float32` array; the input is not changed.
"""

from collections.abc import Sequence

import numpy as np
from PIL import Image, ImageDraw

from pyntpot.ink.noise import F32

#: How many times its size a mask is filled at before it is averaged down, for a smooth edge.
_SMOOTH = 3
#: Below this radius a running mean takes in no neighbour.
_LEAST_RADIUS = 0.5
#: The fewest points that enclose anything.
_CORNERS = 3


def filled(
    shapes: Sequence[np.ndarray], *, w: int, h: int, holes: Sequence[np.ndarray] = ()
) -> np.ndarray:
    """A coverage mask of closed outlines, smooth at the edge.

    The shapes are laid over one another whichever way round they are drawn: two
    that overlap are both whole, and neither cuts the other.

    Args:
        shapes: One `(n, 2)` array of x and y an outline, in pixels. The last point
            joins the first. A part off the plate is cut off.
        w: The plate's width in pixels.
        h: The plate's height in pixels.
        holes: Outlines cut out of all the shapes, after they are laid.

    Returns:
        An `(h, w)` mask in 0 to 1: how much of each pixel is covered, to a ninth.

    Raises:
        ValueError: When an outline is not `(n, 2)`, has under three points or has
            a point that is not finite.
    """
    big = Image.new("L", (w * _SMOOTH, h * _SMOOTH))
    draw = ImageDraw.Draw(big)
    for name, outlines, level in (("shape", shapes, 255), ("hole", holes, 0)):
        for i, outline in enumerate(outlines):
            points = _outline(f"{name} {i}", outline) * _SMOOTH
            draw.polygon([(float(x), float(y)) for x, y in points], fill=level)
    return np.asarray(big.resize((w, h), Image.Resampling.BOX), F32) / 255


def _outline(name: str, points: np.ndarray) -> np.ndarray:
    """An outline that encloses something, or a refusal that names it."""
    outline = np.asarray(points)
    if outline.shape[1:] != (2,) or len(outline) < _CORNERS:
        raise ValueError(f"{name} needs three points of x and y or more, got {outline.shape}")
    if not np.isfinite(outline).all():
        raise ValueError(f"{name} has a point that is not finite")
    return outline


def blurred(field: np.ndarray, radius_px: float) -> np.ndarray:
    """A field smoothed by about a Gaussian, as three running means each way.

    Args:
        field: An `(h, w)` array.
        radius_px: How far each running mean reaches to either side, in pixels, to
            the nearest whole one. The three together spread a point about as a
            Gaussian of this standard deviation does. Under 0.5 nothing is smoothed.

    Returns:
        The smoothed field. Past the plate's edge it takes the edge's own value.
    """
    if radius_px < _LEAST_RADIUS:
        return np.array(field, F32)
    n = max(round(radius_px), 1)
    out = np.asarray(field, np.float64)
    for axis in (0, 1) * 3:
        ends = [(n + 1, n) if a == axis else (0, 0) for a in (0, 1)]
        total = np.moveaxis(np.cumsum(np.pad(out, ends, mode="edge"), axis=axis), axis, 0)
        out = np.moveaxis((total[2 * n + 1 :] - total[: -2 * n - 1]) / (2 * n + 1), 0, axis)
    return out.astype(F32)


def ramp(field: np.ndarray, low: float, high: float) -> np.ndarray:
    """A field eased from 0 at one of its values to 1 at another, level at both ends.

    Args:
        field: The field, of any kind of number.
        low: The value that becomes 0, and so does everything beyond it.
        high: The value that becomes 1, and so does everything beyond it. Under `low`,
            the ramp runs the other way: near an edge is 1 and far from it 0.

    Returns:
        The eased field, in 0 to 1.

    Raises:
        ValueError: When the two are the same, which is a step and not a ramp.
    """
    if low == high:
        raise ValueError(f"a ramp needs two values, got {low} twice")
    if not np.issubdtype(np.asarray(field).dtype, np.floating):
        # Taken from a byte, a larger number wraps round.
        field = np.asarray(field, np.float64)
    t = np.clip((field - low) / (high - low), 0, 1)
    return (t * t * (3 - 2 * t)).astype(F32)


def slopes(field: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """How fast a field rises from one pixel to the next, down and across; 0 along a side of one pixel.

    `np.gradient` refuses a side of one. It is for this package's own modules.
    """
    down, across = (
        np.gradient(field, axis=axis) if field.shape[axis] > 1 else np.zeros_like(field)
        for axis in (0, 1)
    )
    return down, across


def resized(field: np.ndarray, *, w: int, h: int) -> np.ndarray:
    """A field brought smoothly to another size.

    Args:
        field: An `(h, w)` array.
        w: The new width in pixels.
        h: The new height in pixels.

    Returns:
        The field at that size. Beside a sharp step it may pass a little over or
        under the values it had: clip it where that matters.
    """
    image = Image.fromarray(np.asarray(field, F32))
    return np.asarray(image.resize((w, h), Image.Resampling.BICUBIC), F32)
