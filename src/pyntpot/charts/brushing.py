"""How body colour lies when a flat brush has laid it: in strokes side by side, each with the hairs' lines in it.

Key function: `brushed`, how thick the colour is over a window. The strokes go out from a point, as up a wedge; along a
line, as round a ribbon; or along a shape's longest side.

Invariants: the mean thickness is about 1, whatever the size of the brush and the way it goes.
"""

import numpy as np

from pyntpot.charts.unevenness import Window
from pyntpot.ink import blurred, line_distances
from pyntpot.ink.keyed import keyed_rng

#: How wide the brush is for a shape so wide across its strokes, and the most, in full-size pixels.
_OF_THE_SHAPE, _WIDEST_PX, _NARROWEST_PX = 0.45, 60.0, 9.0
#: How far a stroke goes before the brush is loaded again, and a hair before it leaves off, in full-size pixels.
_GOES_PX, _HAIR_PX = 2600.0, 900.0
#: The width of the hairs' lines in full-size pixels, and how much each kind counts.
_HAIRS = ((1.6, 0.30), (4.0, 0.42), (11.0, 0.28))
#: How many strokes there are before the first comes round again, and hairs in the brush's table.
_LANES, _TABLE = 997, 2048


def brushed(
    ring: np.ndarray, way: np.ndarray | None, window: Window, seed: int
) -> tuple[np.ndarray, np.ndarray]:
    """How thick a brushed colour lies over a window, and how newly loaded the brush was.

    Args:
        ring: The shape, `(n, 2)` full-size pixels.
        way: Which way the strokes go: `(2,)` out from a point, `(n, 2)` along a line, or None along the shape's
            longest side.
        window: The part of the sheet.
        seed: The seed.

    Returns:
        The thickness, about 1, and the fullness of the brush from 1 at the start of the strokes down, both `(h, w)`.
    """
    across, along = _run(ring, way, window)
    held = across[_inside(ring, window)]
    wide = float(np.ptp(held)) if held.size else _WIDEST_PX
    brush = float(np.clip(_OF_THE_SHAPE * wide, _NARROWEST_PX, _WIDEST_PX))
    broad = _strokes(across, along, brush, seed)
    fine = _strokes(across, along, 0.3 * brush, seed + 1)
    # The strokes run into each other while they are wet, but each hair of the brush leaves its mark.
    scale = window.scale
    thick = 0.3 * blurred(broad, 6 * scale) + 0.7 * blurred(fine, 0.8 * scale)
    thick += 1 - float(thick.mean())
    return thick, np.exp(-np.maximum(along, 0) / 190).astype(np.float32)


def _inside(ring: np.ndarray, window: Window) -> tuple[np.ndarray, np.ndarray]:
    """The rows and columns of a shape's own corners, kept within the window."""
    place = np.asarray(ring) * window.scale - (window.left, window.top)
    column, row = np.floor(place).astype(int).T
    return np.clip(row, 0, window.h - 1), np.clip(column, 0, window.w - 1)


def _run(ring: np.ndarray, way: np.ndarray | None, window: Window) -> tuple[np.ndarray, np.ndarray]:
    """Each pixel's place across the strokes and along them, in full-size pixels."""
    down, right = window.places()
    if way is not None and way.ndim > 1:
        line = way * window.scale - (window.left, window.top)
        where = line_distances(line, w=window.w, h=window.h)
        return where.off / window.scale, where.along / window.scale
    if way is not None:
        x, y = right[None] - way[0], down[:, None] - way[1]
        far = np.hypot(x, y)
        reach = float(np.hypot(*(ring - way).T).max())
        middle = np.arctan2(*(ring.mean(axis=0) - way)[::-1])
        turned = (np.arctan2(y, x) - middle + np.pi) % (2 * np.pi) - np.pi
        return (turned * 0.6 * reach).astype(np.float32), far.astype(np.float32)
    sides = np.diff(np.concatenate([ring, ring[:1]]), axis=0)
    side = sides[np.argmax(np.hypot(*sides.T))]
    side = side / np.hypot(*side)
    along = right[None] * side[0] + down[:, None] * side[1]
    across = down[:, None] * side[0] - right[None] * side[1]
    return across, along - float((ring @ side).min())


def _strokes(across: np.ndarray, along: np.ndarray, wide: float, seed: int) -> np.ndarray:
    """Strokes side by side, each lying a little over the last, full at its start and with the hairs' lines in it."""
    rng = keyed_rng(seed, "brush")
    drift = np.interp(along, np.arange(0, 12_000, 90.0), rng.normal(0, 0.10 * wide, 134))
    place = (across + drift) / wide + _LANES
    lane = np.floor(place).astype(int) % _LANES
    inside = place - np.floor(place)
    load, start, shade = rng.random(_LANES), rng.random(_LANES), rng.normal(0, 1, _LANES)
    gone = (along / (_GOES_PX * (0.7 + 0.6 * load[lane])) + start[lane]) % 1
    seam = np.exp(-inside * wide / 2.2) + 0.5 * np.exp(-(1 - inside) * wide / 3.0)
    hairs = np.zeros(place.shape, np.float32)
    for cell, share in _HAIRS:
        table = rng.random((41, _TABLE)).astype(np.float32)
        hairs += share * _read(table, along / _HAIR_PX + 3, (across + 0.4 * drift) / cell + 9000)
    # The next stroke is begun over the end of the last, so the colour thins and fills again with no edge between.
    starved = 1 - np.abs(2 * gone - 1)
    uneven = 0.30 * seam + 0.9 * (hairs - 0.5) - 0.28 * (starved - 0.5) + 0.11 * shade[lane]
    return np.clip(1 + 0.9 * uneven, 0, None).astype(np.float32)


def _read(table: np.ndarray, v: np.ndarray, u: np.ndarray) -> np.ndarray:
    """A table of noise read between its cells, wrapping round at its edges."""
    rows, columns = table.shape
    v0, u0 = np.floor(v).astype(int), np.floor(u).astype(int)
    fv, fu = v - v0, u - u0
    fv, fu = fv * fv * (3 - 2 * fv), fu * fu * (3 - 2 * fu)
    rows_at, columns_at = (v0 % rows, (v0 + 1) % rows), (u0 % columns, (u0 + 1) % columns)
    top, low = (table[r, columns_at[0]] * (1 - fu) + table[r, columns_at[1]] * fu for r in rows_at)
    return (top * (1 - fv) + low * fv).astype(np.float32)
