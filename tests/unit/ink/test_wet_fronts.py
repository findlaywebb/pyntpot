"""Tests for backruns: where water that ran back stopped, and the line it leaves."""

import numpy as np
import pytest

from pyntpot.ink import WetWash
from pyntpot.ink.wet_fronts import fronts
from pyntpot.ink.wet_touch import SEAM_PX

from support.wet_plates import SIDE, block, density, sheet, spot

pytestmark = pytest.mark.xdist_group("wet_fronts")
MIDDLE = SIDE / 2


def _times(inner: float, outer: float) -> tuple[np.ndarray, np.ndarray]:
    """When each cell of a disc of 12 cells in a square of 40 dried, and that all were wet."""
    rows, columns = np.indices((40, 40)) - 19.5
    return np.where(np.hypot(rows, columns) < 12, inner, outer).astype(np.float32), np.ones(
        (40, 40), bool
    )


def test_a_front_lies_where_the_time_of_drying_jumps():
    """The side that dried later is over 0 up to the jump and under 0 beyond it."""
    last, wetted = _times(1.6, 0.8)
    found = fronts(last, wetted)
    assert found is not None
    side, near = found
    assert np.array_equal(side[near] > 0, last[near] == np.float32(1.6))
    assert 0 < near.sum() < 500


@pytest.mark.parametrize("wetted", [True, False], ids=["even", "beside-dry-paper"])
def test_a_wash_that_dried_evenly_has_no_front(wetted):
    """Neither a small difference in time nor the edge of the wash itself is a front."""
    last, all_wet = _times(1.0, 0.9 if wetted else 0.0)
    assert fronts(last, all_wet if wetted else last > 0) is None


def test_a_short_jump_is_no_front():
    """A jump that is steep for a few cells only leaves no line; as steep along its length it does."""
    last, wetted = np.ones((80, 80), np.float32), np.ones((80, 80), bool)
    last[:, :40] = 1.2
    last[37:43, :40] = 1.42
    assert fronts(last, wetted) is None
    last[:, :40] = 1.42
    assert fronts(last, wetted) is not None


def _dropped(after: float) -> np.ndarray:
    """A wash with clean water let into its middle after some drying."""
    wash = WetWash(sheet())
    wash.fill(block(12), {"quinacridone_rose": 0.35})
    wash.wait(after)
    wash.fill(spot(22), {}, water=5)
    return density(wash)


@pytest.fixture(scope="module")
def late() -> np.ndarray:
    """A backrun in a wash nearly dry; no test changes it."""
    plate = _dropped(1.0)
    plate.flags.writeable = False
    return plate


def _rays(plate: np.ndarray) -> np.ndarray:
    """The density along 72 rays from the middle, a row each, a pixel a column."""
    turn, out = np.linspace(0, 2 * np.pi, 72, endpoint=False)[:, None], np.arange(110)[None]
    rows, columns = MIDDLE + out * np.sin(turn), MIDDLE + out * np.cos(turn)
    return plate[rows.astype(int), columns.astype(int)]


def test_a_late_front_is_hard_outside_and_soft_inside(late):
    """Going out, the density climbs to the line slowly and falls from it at once."""
    rays = _rays(late)
    steepest_down = np.sort(-np.diff(rays[:, 20:], axis=1).min(1))
    steepest_up = np.sort(np.diff(rays[:, 20:], axis=1).max(1))
    assert np.median(steepest_down) > 0.12
    assert np.median(steepest_down) > 1.2 * np.median(steepest_up)


def test_a_late_front_is_not_a_circle(late):
    """The line runs out further on some sides than on others, in lobes."""
    reach = _rays(late)[:, 20:].argmax(1) + 20
    assert reach.std() / reach.mean() > 0.08
    assert np.ptp(np.percentile(reach, [5, 95])) > 10


def test_an_early_drop_leaves_no_line():
    """Let into a glossy wash the same drop pales it and leaves nothing hard."""
    early = _rays(_dropped(0.2))
    assert early[:, :8].mean() < 0.8 * early[:, 90:].mean()
    assert np.median(-np.diff(early[:, 20:], axis=1).min(1)) < 0.08


def test_a_drop_runs_out_before_it_dries():
    """What stands over the wash is halved in a hundredth of a drying time, and none has gone."""
    wash = WetWash(sheet())
    wash.fill(block(12), {})
    film = wash._film
    level = float(np.median(film.water[film.water > 0]))
    wash.fill(spot(22), {}, water=5)
    heaped, amount = float(film.water.max()) - level, float(film.water.sum())
    wash.wait(0.01)
    assert film.water.max() - level < 0.5 * heaped
    assert film.water.sum() == pytest.approx(amount, rel=0.05)


@pytest.mark.parametrize(("kind", "kept"), [("cold", True), ("xuan", False)], ids=["sized", "raw"])
def test_only_sized_paper_keeps_an_edge_laid_over_dry_paint(kind, kept):
    """An edge laid across a dry wash stays where it was put; ink on raw paper creeps over it."""
    wash = WetWash(sheet(kind))
    wash.fill(block(60), {"indigo": 0.3})
    wash.wait(8)
    wash.fill(block(100), {"indigo": 0.3})
    assert bool((wash._touched.seam < SEAM_PX).any()) is kept
