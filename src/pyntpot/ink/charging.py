"""Charging: pigment dropped into a wet wash, and how far it runs.

Key function: `charge`, which spreads drops of pigment through a wet area and returns what they
come to as one density.

The drops spread by the porous medium equation, a diffusion that slows as the pigment thins, so
the front stays a front instead of fading out for ever. It is worked on a grid coarser than the
plate, and only where a drop can reach.

It does not lay the wet wash the drops fall into, and it moves no other pigment: the caller
paints that wash, in whatever it likes, and lays this density with it.

Invariants: no pigment leaves the wet area; before the paper's grain nothing is denser than the
densest drop; the drops given are not changed.
"""

import math

import numpy as np
from PIL import Image

from pyntpot.ink.checks import checked
from pyntpot.ink.noise import F32, fbm
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.washing import WashOptions, settle

#: How many cells of the working grid a full reach is, on a plate large enough.
_REACH_CELLS = 14
#: A reach under this many pixels spreads nothing.
_MIN_REACH = 1.0
#: How far round the drops is worked, as a share of the reach.
_ROOM = 1.5
#: Steps for each square cell of reach.
_STEPS = 2.6
#: The share of the steps for which the brush still touches, and holds the drops at their strength.
_TOUCHING = 0.35
#: The most of the difference between two cells that one step moves. Under a quarter, a cell
#: that both its neighbours feed cannot pass either of them.
_RATE = 0.24
#: How fast the flow comes to its full rate with the pigment between two cells.
_THICKNESS = 1.2


def charge(
    drops: np.ndarray,
    sheet: Sheet,
    *,
    reach_px: float,
    wet: np.ndarray | None = None,
    seed: int = 0,
    feather: float = 1.0,
) -> np.ndarray:
    """Drops of pigment let run through a wet wash.

    A painter charges a wash by touching a second colour into it while it is
    wet: the colour runs out from the brush, quickly and then slowly, and stops
    in fingers where the paper takes it best.

    Source: `porous-medium` in docs/explanation/references.md.

    Args:
        drops: What the brush leaves, `(h, w)`: a density of 0 where it does not touch.
        sheet: The paper's noise fields.
        reach_px: About the furthest a drop runs, in render pixels. A front
            slows as it thins, so a small drop goes less far: one of 25 pixels
            goes some six tenths of a reach of 60. How dense a drop is does not
            change how far it runs.
        wet: Where the paper is wet, `(h, w)` in 0 to 1; all of it when not given.
        seed: The seed the paper's take-up is drawn from.
        feather: How uneven the front is; 0 is an even one.

    Returns:
        The pigment's density in 0 to 1, settled into the paper as a wash is.

    Raises:
        ValueError: When `drops` or `wet` has another shape than the sheet, or
            when any argument has a value that is not finite or is under 0.
    """
    shape = (sheet.h, sheet.w)
    drops = checked("drops", drops, shape)
    damp = np.ones(shape, F32) if wet is None else np.clip(checked("wet", wet, shape), 0.0, 1.0)
    checked("reach_px", reach_px)
    checked("feather", feather)
    peak = float(drops.max())
    dens = np.zeros(shape, F32)
    if peak <= 0:
        return dens
    box = _reachable(drops, reach_px)
    if reach_px < _MIN_REACH:
        dens[box] = drops[box]
    else:
        dens[box] = _spread(drops / peak, damp, box, (reach_px, feather, seed)) * F32(peak)
    dens *= damp
    settle(dens, sheet, WashOptions())
    return np.clip(dens, 0.0, 1.0, out=dens)


def _reachable(drops: np.ndarray, reach_px: float) -> tuple[slice, slice]:
    """The box round the drops that they can reach."""
    room = math.ceil(_ROOM * reach_px)
    spans = []
    for axis in (1, 0):
        held = np.flatnonzero(drops.any(axis=axis))
        spans.append(slice(max(int(held[0]) - room, 0), int(held[-1]) + room + 1))
    return spans[0], spans[1]


def _spread(
    drops: np.ndarray, damp: np.ndarray, box: tuple[slice, slice], how: tuple[float, float, int]
) -> np.ndarray:
    """The drops run on the coarse grid and brought back to the box's own pixels."""
    reach_px, feather, seed = how
    q = max(math.ceil(reach_px / _REACH_CELLS), 1)
    # The box is widened to whole cells of the plate's grid, so the take-up a drop meets does
    # not depend on what else was dropped.
    rows, cols = (
        slice(s.start // q, -(-min(s.stop, n) // q)) for s, n in zip(box, drops.shape, strict=True)
    )
    take = _take_up((-(-drops.shape[0] // q), -(-drops.shape[1] // q)), feather, seed)[rows, cols]
    take = take * _cells(damp, q).mean(axis=(1, 3))[rows, cols]
    # The strongest pixel of a cell, not the mean: a drop smaller than a cell would be thinned
    # by the bare paper round it, and a longer reach would carry it less far.
    c = _run(_cells(drops, q).max(axis=(1, 3))[rows, cols], take, round(reach_px / q, 6))
    size = (c.shape[1] * q, c.shape[0] * q)
    full = np.asarray(Image.fromarray(c, "F").resize(size, Image.Resampling.BILINEAR), F32)
    top, left = box[0].start - rows.start * q, box[1].start - cols.start * q
    high = min(box[0].stop, drops.shape[0]) - box[0].start
    wide = min(box[1].stop, drops.shape[1]) - box[1].start
    return full[top : top + high, left : left + wide]


def _cells(a: np.ndarray, q: int) -> np.ndarray:
    """A plane cut into `q` by `q` cells, padded by its own edge: axes 1 and 3 are within a cell."""
    h, w = a.shape
    padded = np.pad(a, ((0, -h % q), (0, -w % q)), mode="edge")
    return padded.reshape(padded.shape[0] // q, q, padded.shape[1] // q, q)


def _take_up(shape: tuple[int, int], feather: float, seed: int) -> np.ndarray:
    """How readily each cell of the paper takes the pigment on, in 0 to 1."""
    rng = np.random.default_rng(seed)
    broad, fine = fbm(*shape, 9.0, 3, rng), fbm(*shape, 3.2, 2, rng)
    uneven = (0.6 * broad + 0.4 * fine - 0.5) * 3.2 * feather
    return np.clip(uneven + 0.5, 0.03, 1.0).astype(F32) ** F32(1.5)


def _run(drops: np.ndarray, take: np.ndarray, reach: float) -> np.ndarray:
    """The drops after they have run, by explicit steps along one axis and then the other."""
    c = drops.astype(F32, copy=True)
    steps = math.ceil(_STEPS * reach**2)
    ways = [np.sqrt(t[1:] * t[:-1]) * F32(_RATE) for t in (take, take.T)]
    for step in range(steps):
        for plane, way in zip((c, c.T), ways, strict=True):
            mid = (plane[1:] + plane[:-1]) * F32(0.5 * _THICKNESS)
            flow = np.diff(plane, axis=0) * way * np.minimum(mid, F32(1.0))
            plane[:-1] += flow
            plane[1:] -= flow
        if step < steps * _TOUCHING:
            np.maximum(c, drops, out=c)
    return c
