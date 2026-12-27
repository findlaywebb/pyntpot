"""Where the hand puts its letters, pinned to literals: written and filled, flat and along a path.

The other tests say how a name sits. These hold the hand itself, so that a changed bow, a changed
nudge or a lost tracking shows.
"""

import numpy as np
import pytest

from pyntpot.letters.hand import Hand
from pyntpot.letters.setting import Setting
from pyntpot.letters.style import FaceStyle, HandStyle

SETTINGS: dict[str, Setting] = {
    "flat": Setting(
        "Elter", 60.0, anchor=(100.0, 40.0), align="middle", tracking=0.10, lines=("El", "terw")
    ),
    "path": Setting(
        "Rydal",
        40.0,
        path=((10.0, 90.0), (90.0, 60.0), (190.0, 80.0)),
        align="end",
        tracking=0.08,
    ),
    # A pen wanders along a stroke only in type as large as these two.
    "large": Setting("Ry", 240.0, anchor=(-20.0, 110.0)),
    "large-path": Setting("Ry", 240.0, path=((0.0, 90.0), (210.0, 120.0))),
}
#: The first point, the middle point and the mean of all the points of each setting's marks.
WRITTEN: dict[str, list[float]] = {
    "flat": [97.76271, 35.45555, 47.25303, 78.65566, 95.14135, 60.33897],
    "path": [115.29901, 66.42645, 160.55586, 57.27366, 146.82784, 60.73172],
    "large": [67.39873, 101.9904, 39.25827, 19.36145, 74.88055, 38.08985],
    "large-path": [81.35135, 109.74392, 69.65189, 8.88805, 100.01735, 44.79242],
}
#: The mean cover of six parts of the mask, two rows of three.
FILLED: dict[str, list[float]] = {
    "flat": [0.0, 0.1519, 0.0, 0.06631, 0.16637, 0.04143],
    "path": [0.0, 0.04976, 0.03185, 0.0, 0.03036, 0.0753],
    "large": [0.41661, 0.27381, 0.30446, 0.26548, 0.11649, 0.29863],
    "large-path": [0.51071, 0.30655, 0.32363, 0.23399, 0.17869, 0.49464],
}


@pytest.fixture(scope="module")
def hand() -> Hand:
    """The default hand, opened once."""
    return Hand(FaceStyle(), HandStyle())


def _written(hand: Hand, setting: Setting) -> list[float]:
    """Six numbers that move when any stroke of a setting does."""
    points = np.concatenate([np.array(mark.pts) for mark in hand.write(setting, hand.generator(3))])
    picked = [points[0], points[len(points) // 2], points.mean(axis=0)]
    return [float(value) for pair in picked for value in pair]


def _filled(hand: Hand, setting: Setting) -> list[float]:
    """The mean cover of each of six parts of a setting's mask."""
    mask = hand.cover(setting, hand.generator(3), w=210, h=120)
    return [float(part.mean()) for row in np.split(mask, 2) for part in np.split(row, 3, axis=1)]


@pytest.mark.parametrize("name", SETTINGS, ids=SETTINGS)
def test_a_name_is_written_where_it_was(name: str, hand: Hand) -> None:
    """Every stroke of a tracked name goes where it went when it was pinned."""
    assert _written(hand, SETTINGS[name]) == pytest.approx(WRITTEN[name], abs=1e-3)


@pytest.mark.parametrize("name", SETTINGS, ids=SETTINGS)
def test_a_name_is_filled_where_it_was(name: str, hand: Hand) -> None:
    """Every part of a filled name covers what it covered when it was pinned."""
    assert _filled(hand, SETTINGS[name]) == pytest.approx(FILLED[name], abs=1e-3)
