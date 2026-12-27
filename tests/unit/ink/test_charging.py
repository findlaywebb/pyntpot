"""Colour dropped into a wet wash: where it goes, how far, and what it never does."""

import math

import numpy as np
import pytest

from pyntpot.ink.charging import charge
from pyntpot.ink.sheet import Sheet

S = 220
#: The most a drop can be darkened by the paper it settles on: slow variation, grain and tooth.
MOST_SETTLED = 1.22 * 1.26 * 1.17


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """One sheet for every drop here."""
    return Sheet(w=S, h=S, gran_px=5.0, seed=3)


def drop(radius: float, strength: float = 0.8, at: tuple[int, int] = (110, 110)) -> np.ndarray:
    """A round drop of pigment of one strength."""
    yy, xx = np.mgrid[0:S, 0:S]
    return np.where(np.hypot(xx - at[0], yy - at[1]) <= radius, strength, 0.0).astype(np.float32)


def reached(dens: np.ndarray, strength: float = 0.8) -> int:
    """How many pixels hold more than a tenth of what was dropped."""
    return int((dens > strength / 10).sum())


class TestReach:
    """How far a drop goes."""

    @pytest.mark.parametrize("radius", [2.0, 8.0], ids=["small-drop", "drop"])
    def test_a_longer_reach_goes_further(self, sheet: Sheet, radius: float) -> None:
        """The area a drop covers grows with the reach, for a drop smaller than the working grid too."""
        dropped = drop(radius)
        areas = [
            reached(charge(dropped, sheet, reach_px=r, feather=0.0)) for r in (0.0, 8.0, 20.0, 60.0)
        ]
        assert areas == sorted(areas)
        assert areas[1] > 1.5 * areas[0]
        assert areas[3] > 1.5 * areas[2]

    def test_a_weak_drop_goes_as_far_as_a_strong_one(self, sheet: Sheet) -> None:
        """The reach does not depend on how dense the drop is."""
        weak = charge(drop(8.0, 0.2), sheet, reach_px=20.0, seed=2)
        strong = charge(drop(8.0, 0.6), sheet, reach_px=20.0, seed=2)
        assert np.allclose(weak * 3, strong, atol=1e-5)

    def test_a_weak_drop_goes_as_far_beside_a_strong_one(self, sheet: Sheet) -> None:
        """A drop runs the same with a drop five times as dense laid in the same call."""
        weak, strong = drop(8.0, 0.2, at=(50, 110)), drop(8.0, 1.0, at=(165, 110))
        alone = charge(weak, sheet, reach_px=30.0)
        both = charge(np.maximum(weak, strong), sheet, reach_px=30.0)
        assert np.allclose(alone[:, :100], both[:, :100], atol=1e-6)

    def test_a_longer_reach_covers_more_whatever_the_front(self, sheet: Sheet) -> None:
        """Over eight seeds an uneven front covers more with each reach, past every change of grid."""
        dropped = drop(5.0)
        areas = [
            sum(reached(charge(dropped, sheet, reach_px=r, seed=k)) for k in range(8))
            for r in (10.0, 14.0, 17.0, 28.0, 34.0)
        ]
        assert areas == sorted(areas)

    def test_no_reach_leaves_the_drop_where_it_fell(self, sheet: Sheet) -> None:
        """A reach under a pixel settles the drop on the paper and spreads nothing."""
        dropped = drop(8.0)
        assert np.array_equal(charge(dropped, sheet, reach_px=0.5) > 0, dropped > 0)

    def test_a_drop_far_from_the_rest_of_the_plate_is_the_same_drop(self, sheet: Sheet) -> None:
        """Only the ground a drop can reach is worked, and a second drop far off does not change the first."""
        near, far = drop(6.0, at=(40, 40)), drop(6.0, at=(185, 185))
        alone = charge(near, sheet, reach_px=20.0)
        both = charge(np.maximum(near, far), sheet, reach_px=20.0)
        assert np.allclose(alone[:100, :100], both[:100, :100], atol=1e-6)
        assert both[185, 185] > 0.2


class TestBounds:
    """What spreading never does."""

    def test_it_stays_in_the_wet(self, sheet: Sheet) -> None:
        """No pigment crosses out of the wet area, and none lies on dry paper where it was dropped."""
        wet = np.zeros((S, S), np.float32)
        wet[:, :112] = 1.0
        got = charge(drop(10.0), sheet, reach_px=40.0, wet=wet)
        assert got[:, :112].any()
        assert not got[:, 112:].any()

    @pytest.mark.parametrize("reach", [12.0, 30.0, 60.0], ids=["12", "30", "60"])
    def test_a_dry_line_a_seventh_of_the_reach_wide_holds(self, sheet: Sheet, reach: float) -> None:
        """Pigment stops at a line of dry paper that wide, though the paper beyond it is wet."""
        wet = np.ones((S, S), np.float32)
        wet[:, 130 : 130 + math.ceil(reach / 7)] = 0.0
        got = charge(drop(8.0, 0.8), sheet, reach_px=reach, wet=wet, feather=0.0)
        assert got[:, 125:130].max() > 0.1
        assert not got[:, 130:].any()

    def test_it_is_never_denser_than_what_was_dropped(self, sheet: Sheet) -> None:
        """Spreading thins: nothing is darker than the drop, but for the paper's own grain."""
        assert charge(drop(12.0, 0.5), sheet, reach_px=30.0).max() <= 0.5 * MOST_SETTLED

    def test_nothing_dropped_is_bare(self, sheet: Sheet) -> None:
        """No drops give a density of 0 everywhere."""
        got = charge(np.zeros((S, S), np.float32), sheet, reach_px=30.0)
        assert got.shape == (S, S)
        assert not got.any()

    def test_the_drops_are_left_as_they_were(self, sheet: Sheet) -> None:
        """The caller's array is read and never written."""
        dropped = drop(8.0)
        before = dropped.copy()
        charge(dropped, sheet, reach_px=10.0)
        assert np.array_equal(dropped, before)


class TestFront:
    """The shape of the front, and what it repeats for."""

    @staticmethod
    def unevenness(dens: np.ndarray) -> float:
        """How much the front's distance from the drop varies round it, as a share of its mean."""
        yy, xx = np.mgrid[0:S, 0:S]
        turn = (
            np.floor((np.arctan2(yy - 110, xx - 110) + np.pi) / (2 * np.pi) * 36).astype(int) % 36
        )
        far = np.where(dens > 0.08, np.hypot(xx - 110, yy - 110), 0.0)
        front = np.array([far[turn == k].max() for k in range(36)])
        return float(front.std() / front.mean())

    def test_a_feather_of_0_spreads_a_round_drop_round(self, sheet: Sheet) -> None:
        """With no feathering the front keeps the drop's own shape; with it the front runs in fingers."""
        dropped = drop(10.0)
        even = self.unevenness(charge(dropped, sheet, reach_px=40.0, feather=0.0))
        fingered = self.unevenness(charge(dropped, sheet, reach_px=40.0, feather=1.0))
        assert even < 0.08
        assert fingered > 2 * even

    def test_a_drop_one_pixel_wide_runs(self, sheet: Sheet) -> None:
        """The least a brush can touch still spreads."""
        dropped = np.zeros((S, S), np.float32)
        dropped[90, 130] = 1.0
        assert (charge(dropped, sheet, reach_px=30.0) > 0.01).sum() > 1

    def test_a_drop_denser_than_paint_can_be_is_brought_to_1(self, sheet: Sheet) -> None:
        """However much is put down, the density stays in 0 to 1."""
        got = charge(3.0 * drop(20.0), sheet, reach_px=12.0)
        assert got.max() == 1.0

    def test_the_front_repeats_for_a_seed(self, sheet: Sheet) -> None:
        """One seed gives one front, and another seed another."""
        dropped = drop(10.0)
        first = charge(dropped, sheet, reach_px=30.0, seed=4)
        assert np.array_equal(first, charge(dropped, sheet, reach_px=30.0, seed=4))
        assert not np.array_equal(first, charge(dropped, sheet, reach_px=30.0, seed=5))


class TestRefusals:
    """Arguments that mean nothing are refused by name."""

    @pytest.mark.parametrize(
        ("given", "message"),
        [
            (
                {"drops": np.zeros((S, S - 1))},
                r"drops has shape \(220, 219\), and the sheet is \(220, 220\)",
            ),
            ({"drops": np.full((S, S), np.nan)}, "drops has a value that is not finite"),
            ({"drops": np.full((S, S), -1.0)}, "drops has a value under 0"),
            (
                {"wet": np.ones((S - 1, S))},
                r"wet has shape \(219, 220\), and the sheet is \(220, 220\)",
            ),
            ({"reach_px": -1.0}, "reach_px has a value under 0"),
            ({"reach_px": float("nan")}, "reach_px has a value that is not finite"),
            ({"feather": -0.5}, "feather has a value under 0"),
        ],
        ids=["shape", "not-finite", "negative", "wet-shape", "reach", "reach-nan", "feather"],
    )
    def test_a_wrong_argument_is_refused(
        self, sheet: Sheet, given: dict[str, object], message: str
    ) -> None:
        """A wrong shape, a value that is not finite and one under 0 each raise, naming the argument."""
        settings: dict[str, object] = {"drops": drop(5.0), "reach_px": 10.0} | given
        with pytest.raises(ValueError, match=f"^{message}$"):
            charge(settings.pop("drops"), sheet, **settings)  # ty: ignore[invalid-argument-type]
