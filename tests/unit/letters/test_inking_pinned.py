"""What each inking lays, pinned to literals: a title on a rising line and a caption under it, and letters 130 high.

The other tests say what each part of an inking does. These hold how much it does, so that a changed
dip, edge or grain shows.
"""

from dataclasses import replace

import numpy as np
import pytest

from pyntpot.ink.sheet import Sheet
from pyntpot.letters import (
    CRAYONED,
    ENGRAVED,
    PENCILLED,
    PENNED,
    InkingStyle,
    Setting,
    lettering_density,
)

SETTINGS = [
    Setting("Rydal Water", 60.0, path=((12.0, 78.0), (390.0, 48.0)), face="engraver-roman"),
    Setting(
        "the lake below Loughrigg, in the evening", 18.0, anchor=(20, 108), face="notebook-cursive"
    ),
]
#: Letters 130 high, on a path that bends twice and stops short of the last of them.
LARGE = [
    Setting(
        "Rydal",
        130.0,
        path=((10.0, 120.0), (90.0, 135.0), (140.0, 130.0), (230.0, 150.0)),
        face="engraver-roman",
    )
]
#: The mean of the ink in each of eight parts across the title, then across the caption, and its spread in each.
LAID: dict[str, tuple[InkingStyle, list[float], list[float]]] = {
    "engraved": (
        ENGRAVED,
        [
            0.13435,
            0.10138,
            0.12488,
            0.07939,
            0.13185,
            0.11437,
            0.06829,
            0.0,
            0.13959,
            0.17902,
            0.17574,
            0.13646,
            0.21756,
            0.15709,
            0.17565,
            0.13986,
        ],
        [
            0.30807,
            0.26612,
            0.28439,
            0.23038,
            0.29424,
            0.28558,
            0.22142,
            0.0,
            0.30113,
            0.3297,
            0.3271,
            0.28928,
            0.34562,
            0.31721,
            0.32864,
            0.29593,
        ],
    ),
    "penned": (
        PENNED,
        [
            0.14372,
            0.10094,
            0.12101,
            0.08453,
            0.1218,
            0.1046,
            0.06143,
            0.0,
            0.12747,
            0.14581,
            0.11291,
            0.14183,
            0.2347,
            0.1575,
            0.1451,
            0.09025,
        ],
        [
            0.32021,
            0.26351,
            0.27616,
            0.23292,
            0.26854,
            0.25755,
            0.19994,
            0.0,
            0.26185,
            0.25096,
            0.19953,
            0.28574,
            0.34968,
            0.29936,
            0.25465,
            0.18276,
        ],
    ),
    "pencilled": (
        PENCILLED,
        [
            0.09036,
            0.06952,
            0.08742,
            0.06683,
            0.09177,
            0.08002,
            0.04439,
            0.0,
            0.10584,
            0.13714,
            0.13056,
            0.10009,
            0.1586,
            0.11292,
            0.13687,
            0.0866,
        ],
        [
            0.22864,
            0.2036,
            0.22405,
            0.20137,
            0.2272,
            0.2211,
            0.16425,
            0.0,
            0.24789,
            0.27255,
            0.26502,
            0.23073,
            0.27893,
            0.25051,
            0.27594,
            0.20372,
        ],
    ),
    "crayoned": (
        CRAYONED,
        [
            0.18356,
            0.16704,
            0.18256,
            0.10321,
            0.1868,
            0.16998,
            0.10353,
            0.0,
            0.17197,
            0.22684,
            0.21748,
            0.17776,
            0.27177,
            0.20361,
            0.2194,
            0.17325,
        ],
        [
            0.331,
            0.32175,
            0.31654,
            0.24788,
            0.32094,
            0.32295,
            0.25705,
            0.0,
            0.33244,
            0.3644,
            0.35942,
            0.32631,
            0.3725,
            0.35652,
            0.36019,
            0.32581,
        ],
    ),
}


def _parts(ink: np.ndarray) -> list[np.ndarray]:
    """The title's eight parts and the caption's eight."""
    return [part for band in (ink[:88], ink[88:]) for part in np.split(band, 8, axis=1)]


@pytest.mark.parametrize("name", LAID, ids=LAID)
def test_an_inking_lays_what_it_laid(name: str) -> None:
    """Every part of the two lines has as much ink as when it was pinned, and as uneven."""
    inking, means, spreads = LAID[name]
    ink = lettering_density(SETTINGS, Sheet(w=400, h=120, gran_px=3, seed=4), inking, seed=2)
    assert [float(part.mean()) for part in _parts(ink)] == pytest.approx(means, abs=2e-4)
    assert [float(part.std()) for part in _parts(ink)] == pytest.approx(spreads, abs=2e-4)


#: The two lines on a proof or a print, and letters 130 high on a path that bends and is too short for them, on
#: either: the mean of the ink in each of four parts across the sheet, then its spread in each.
AT_SCALE: dict[str, tuple[InkingStyle, float, list[Setting], list[float]]] = {
    "pencilled-proof": (
        PENCILLED,
        0.5,
        SETTINGS,
        [0.05456, 0.05254, 0.06053, 0.02799, 0.17, 0.16723, 0.17497, 0.12125],
    ),
    "pencilled-print": (
        PENCILLED,
        2.0,
        SETTINGS,
        [0.05742, 0.05482, 0.06365, 0.03, 0.1917, 0.18558, 0.19916, 0.1397],
    ),
    "penned-print": (
        PENNED,
        2.0,
        SETTINGS,
        [0.07601, 0.06581, 0.08418, 0.03319, 0.23362, 0.20796, 0.2404, 0.14223],
    ),
    "engraved-large": (
        ENGRAVED,
        1.0,
        LARGE,
        [0.11966, 0.08812, 0.10596, 0.04305, 0.28745, 0.2579, 0.26777, 0.18471],
    ),
    "pencilled-large": (
        PENCILLED,
        0.5,
        LARGE,
        [0.07461, 0.05513, 0.07511, 0.03, 0.19747, 0.1711, 0.20043, 0.13825],
    ),
    "penned-large": (
        PENNED,
        1.0,
        LARGE,
        [0.11295, 0.08698, 0.1124, 0.0416, 0.2766, 0.25309, 0.27942, 0.18308],
    ),
}


def _scaled(setting: Setting, scale: float) -> Setting:
    """A setting in the pixels of a sheet at a scale."""
    if setting.path is not None:
        return replace(setting, size=setting.size * scale, path=np.array(setting.path) * scale)
    x, y = setting.anchor or (0, 0)
    return replace(setting, size=setting.size * scale, anchor=(x * scale, y * scale))


def _summed(inking: InkingStyle, scale: float, settings: list[Setting]) -> list[float]:
    """The mean and then the spread of the ink in each of four parts of a sheet 400 by 200 at full size."""
    sheet = Sheet(w=round(400 * scale), h=round(200 * scale), gran_px=3, seed=4, scale=scale)
    ink = lettering_density([_scaled(one, scale) for one in settings], sheet, inking, seed=2)
    parts = np.split(ink, 4, axis=1)
    return [float(part.mean()) for part in parts] + [float(part.std()) for part in parts]


@pytest.mark.parametrize("name", AT_SCALE, ids=AT_SCALE)
def test_an_inking_lays_what_it_laid_at_a_scale(name: str) -> None:
    """Small type and very large, on a proof and a print, have the ink they had when they were pinned."""
    inking, scale, settings, summed = AT_SCALE[name]
    assert _summed(inking, scale, settings) == pytest.approx(summed, abs=2e-4)
