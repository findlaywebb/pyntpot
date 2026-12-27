"""The colour of the storm chart: the land, the shallows and the gloom about the storm's middle.

`land` is the land as a mask, and `tinted` the plate with every wash on it: ochre inside the coast, sea green
outside it, and six thin washes of blue grey, each to its own isobar.

It is a helper, not a picture.
"""

import numpy as np
from data_by_hand_kit import Plate, noise
from storm_weather import CHART, Weather

from pyntpot.ink import edge_distance, filled, ramp

LAND, SEA, GLOOM = "#c9a55c", "#6f9c98", "#3f5878"


def land(plate: Plate, shores: list[np.ndarray]) -> np.ndarray:
    """The land as a mask: the islands, and the mainland closed round the chart's corners."""
    k, (h, w) = plate.sheet.scale, plate.shape
    rings = []
    for shore in (each for each in shores if len(each) > 2):  # noqa: PLR2004 - a ring needs three
        ring = shore
        if np.hypot(*(shore[0] - shore[-1])) > 1:
            north = shore[:, 1].mean() > 55  # noqa: PLR2004 - Norway, and not France
            corners = [(12.5, 63.0)] if north else [(12.5, 54.0), (12.5, 45.5), (-1.0, 45.5)]
            ring = np.concatenate([shore, corners])
        rings.append(CHART.at(ring) * k)
    inside = np.zeros((h, w), np.float32)
    left, top, right, foot = (round(v * k) for v in CHART.frame)
    whole = filled(rings, w=w, h=h)
    inside[top:foot, left:right] = whole[top:foot, left:right]
    return inside


def tinted(plate: Plate, shores: list[np.ndarray], weather: Weather) -> Plate:
    """The colour: ochre along the inside of the coast, sea green along the outside, and the storm's own wash."""
    k, shape = plate.sheet.scale, plate.shape
    inland = edge_distance(land(plate, shores)) / k
    left, top, right, foot = (round(v * k) for v in CHART.frame)
    sheet_of = np.zeros(shape, np.float32)
    sheet_of[top:foot, left:right] = 1
    uneven = 0.65 + 0.7 * noise(shape, (120 * k, 160 * k), 3)
    stray = 7 * (noise(shape, (60 * k, 60 * k), 4) - 0.5) + 3 * (
        noise(shape, (9 * k, 9 * k), 5) - 0.5
    )
    tooth = 1 - 0.45 * plate.sheet.paper + 0.35 * (plate.sheet.gran - 0.5)
    narrow = np.where(inland > 0, _narrow(inland, k), _narrow(-inland, k))
    stray *= 1 - narrow
    d = inland + stray + 0.4 * narrow
    ochre = ramp(d, -1.2, 0.8) * (
        0.16 + 0.30 * np.exp(-np.maximum(d, 0) / 26) + 0.14 * np.exp(-np.abs(d - 1.5) / 2.0)
    )
    out = -inland + stray - 0.8 + 2.2 * narrow
    reach = (
        21
        + 26 * (noise(shape, (70 * k, 70 * k), 6) - 0.5)
        + 5 * (noise(shape, (8 * k, 8 * k), 7) - 0.5)
    )
    dried = 1 + 0.55 * np.exp(-np.abs(out - reach + 1.5) / 1.8) * ramp(
        noise(shape, (90 * k, 90 * k), 8), 0.35, 0.7
    )
    green = ramp(out, -0.8, 0.8) * (1 - ramp(out - reach, -1.2, 1.2)) * dried
    green *= 0.20 + 0.16 * np.exp(-np.maximum(out, 0) / 14)
    return plate.paint(
        [
            (ochre * uneven * tooth * sheet_of, LAND, 0.2),
            (green * uneven * tooth * sheet_of, SEA, 0.1),
            (_gloom(plate, weather) * tooth * sheet_of, GLOOM, 0.1),
        ]
    )


def _narrow(within: np.ndarray, k: float) -> np.ndarray:
    """Where a shape, given how far within it each place is, is under a dozen pixels wide: the brush runs straight through."""
    core = (within > 6).astype(np.float32)  # noqa: PLR2004 - half of a dozen
    return 1 - ramp(edge_distance(core) / k, -9.0, -6.5)


def _gloom(plate: Plate, weather: Weather) -> np.ndarray:
    """One thin wash over another, each to its own isobar, so that the storm's middle is the darkest."""
    k, (h, w) = plate.sheet.scale, plate.shape
    wide, step = weather.smooth()
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / k
    lon, lat = CHART.places(x[0], y[:, 0])
    column = (lon - weather.lon[0] + 1.5) / step - 0.5
    row = (lat - weather.lat[0] + 1.5) / step - 0.5
    field = _read(wide, row, column)
    slope = np.hypot(*np.gradient(field)) * k + 1e-4
    out = np.zeros((h, w), np.float32)
    for n, level in enumerate((1006, 1002, 998, 994, 991, 989)):
        stray = 13 * (noise((h, w), (80 * k, 80 * k), 30 + n) - 0.5)
        stray += 3.5 * (noise((h, w), (7 * k, 7 * k), 50 + n) - 0.5)
        d = (level - field) / slope + stray
        wet = 0.55 + 0.9 * noise((h, w), (220 * k, 300 * k), 40 + n)
        rim = 0.55 * np.exp(-np.abs(d - 2) / 2.4) + 0.22 * np.exp(-np.abs(d) / 14)
        out += ramp(d, -1.0, 1.0) * wet * (0.050 + 0.010 * n) * (1 + rim)
    return out


def _read(field: np.ndarray, row: np.ndarray, column: np.ndarray) -> np.ndarray:
    """A field read at every crossing of some rows and some columns, between its points."""
    r, c = (np.clip(v, 0, n - 1.001) for v, n in zip((row, column), field.shape, strict=True))
    r0, c0 = r.astype(int), c.astype(int)
    fr, fc = (r - r0)[:, None].astype(np.float32), (c - c0)[None].astype(np.float32)
    top = field[np.ix_(r0, c0)] * (1 - fc) + field[np.ix_(r0, c0 + 1)] * fc
    low = field[np.ix_(r0 + 1, c0)] * (1 - fc) + field[np.ix_(r0 + 1, c0 + 1)] * fc
    return top * (1 - fr) + low * fr
