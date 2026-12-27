"""The marbling the abstracts are made with keeps what a bath keeps: areas, order and the way back."""

from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from support.examples import load_script
from support.pictures import PICTURES_DIR

#: The side of the board the baths are read on, in pixels.
SIDE = 400


@pytest.fixture(scope="module")
def kit() -> Any:
    """The marbling helper, loaded once."""
    return SimpleNamespace(**load_script(PICTURES_DIR / "marbling_kit.py", "marbling_kit_read"))


def _read(kit: Any, x: list[float], radius: list[float], strokes: list[Any]) -> Any:
    """Return which drop each pixel of the board is from, and how far out in it."""
    across, down = np.meshgrid(*[(np.arange(SIDE, dtype=np.float32) + 0.5) / SIDE] * 2)
    drops = kit.Drops(np.array(x), np.full(len(x), 0.5), np.array(radius))
    return kit.taken(drops, strokes, across, down)


def test_a_drop_keeps_its_area_when_another_pushes_it(kit) -> None:
    """The first of two drops is bent round the second and still covers a circle of its own radius."""
    drop, _ = _read(kit, [0.45, 0.55], [0.15, 0.12], [])
    areas = [float((drop == nth).mean()) for nth in (0, 1)]
    assert areas == pytest.approx([0.0707, 0.0452], abs=0.0006)


def test_a_place_no_drop_reached_is_bare(kit) -> None:
    """A corner far from the only drop has no number, and the drop's own middle has one."""
    drop, out = _read(kit, [0.5], [0.1], [])
    assert drop[5, 5] == kit.BARE == -1
    assert drop[200, 200] == 0
    assert out[200, 200] < 0.02
    assert out[200, 239] > 0.9


def test_a_shift_carries_the_film_the_way_it_says(kit) -> None:
    """A film carried a tenth to the right stands a tenth further right."""
    right = np.full((9, 9), 0.1, np.float32)
    drop, _ = _read(kit, [0.3], [0.05], [kit.carried(right, np.zeros_like(right))])
    columns = np.nonzero(drop == 0)[1]
    assert columns.mean() / SIDE == pytest.approx(0.4, abs=0.004)


def test_a_curl_turns_its_middle_and_leaves_what_is_far(kit) -> None:
    """Half a turn puts a drop on the other side of the stylus, and one out of reach does not move."""
    turned, _ = _read(kit, [0.48, 0.9], [0.01, 0.01], [kit.curl(0.5, 0.5, reach=0.1, turns=0.5)])
    near, far = (np.nonzero(turned == nth)[1].mean() / SIDE for nth in (0, 1))
    assert near == pytest.approx(0.52, abs=0.004)
    assert far == pytest.approx(0.9, abs=0.004)
