"""A key's sample: as large as the thing it is a sample of, or refused."""

import math

import numpy as np
import pytest

from pyntpot.charts import LITHOGRAPH, Dial, FlowBand, Key, Linear, Panel, Tallies, Wedges

PANEL = Panel((0, 0, 1000, 500), across=Linear(0, 100), up=Linear(0, 50))


def _area(ring: np.ndarray) -> float:
    """The area inside a ring of points."""
    x, y = np.asarray(ring).T
    return abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2


@pytest.mark.parametrize("count", [1, 2, 3, 4, 12])
def test_a_sample_wedge_is_as_large_as_a_wedge_of_its_amount(count) -> None:
    """However few wedges share the dial, the sample has their angle, and it begins where it was put."""
    wedges = Wedges(Dial((200, 200), 100, most=100), [60] * count)
    ring = Key(wedges, 60, "60 deaths", at=(500, 100)).drawn(LITHOGRAPH).colours[0].shapes[0]
    assert _area(ring) == pytest.approx(math.pi * 100**2 * 0.6 / count, rel=1e-3)
    assert _area(ring) == pytest.approx(_area(wedges.wedge(0, 0)), rel=1e-3)
    assert ring[:, 0].min() == pytest.approx(500)


def test_a_dial_by_angle_has_no_key() -> None:
    """There a wedge's size is its share of the whole, so that no one size stands for an amount."""
    wedges = Wedges(Dial((200, 200), 100), [30, 70], by="angle")
    with pytest.raises(ValueError, match="by angle a wedge's size is its share"):
        Key(wedges, 30, "30 deaths", at=(500, 100))


@pytest.mark.parametrize("amount", [0, -3, math.nan, math.inf])
def test_a_sample_of_no_amount_is_refused(amount) -> None:
    """Nothing could be drawn for it, and the words would stand alone."""
    for part in (
        FlowBand(PANEL, [(10, 10), (50, 10)], [1000], 0.02),
        Tallies(PANEL, [(10, 10)], [3]),
        Wedges(Dial((200, 200), 100, most=100), [60] * 4),
    ):
        with pytest.raises(ValueError, match="Key: amount is"):
            Key(part, amount, "none", at=(500, 100))


def test_a_key_to_piles_that_are_each_moved_is_one_pile() -> None:
    """How far each place's pile is moved and stands off is not the sample's."""
    part = Tallies(PANEL, [(10, 10), (20, 20)], [3, 4], slide_px=[3, 4], off_px=[1, 2])
    assert len(Key(part, 2, "2 days", (100, 100)).drawn(LITHOGRAPH).lines[0].lines) == 2
