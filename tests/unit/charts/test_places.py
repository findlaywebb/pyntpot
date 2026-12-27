"""A panel and a dial: the pixel a value falls at, the value at a pixel, and an area that is its number."""

import math

import numpy as np
import pytest

from pyntpot.charts import Categories, Dial, Linear, Panel

PANEL = Panel((100, 50, 500, 250), across=Linear(1700, 1800), up=Linear(0, 20))
#: Twelve wedges from nine o'clock, as Nightingale's.
DIAL = Dial((300, 200), radius=90, most=900, start_deg=180)


def _area(ring: np.ndarray) -> float:
    """The area inside a ring of points."""
    x, y = ring.T
    return abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2


def test_a_value_falls_at_its_pixel() -> None:
    """A quarter across and three quarters up, with y down."""
    assert PANEL.at(1725, 15).tolist() == [[200, 100]]


def test_one_value_goes_with_each_of_the_others() -> None:
    """A level line is many values across and one up."""
    assert PANEL.at([1700, 1800], 0).tolist() == [[100, 250], [500, 250]]


def test_a_point_is_read_back() -> None:
    """The values at a point are the ones that fall there."""
    years, amounts = PANEL.read(PANEL.at([1712, 1799], [3, 18.5]))
    assert years == pytest.approx([1712, 1799])
    assert amounts == pytest.approx([3, 18.5])


def test_a_panel_may_measure_names_up_its_side() -> None:
    """The first name is at the foot."""
    named = Panel((0, 0, 100, 40), across=Linear(0, 1), up=Categories(["low", "high"]))
    assert named.at(0.5, ["low", "high"]).tolist() == [[50, 30], [50, 10]]


def test_a_box_with_no_room_is_refused() -> None:
    """Left and right the wrong way about are an error and not a mirror."""
    with pytest.raises(ValueError, match="left, top, right, bottom"):
        Panel((500, 50, 100, 250), across=Linear(0, 1))


def test_a_panel_inside_a_picture_leaves_room_round_it() -> None:
    """There is the most room over it, for the title, and as much at each side."""
    left, top, right, bottom = Panel.inside((1000, 500), across=Linear(0, 1)).box
    assert (left, top, right, bottom) == pytest.approx((110, 100, 890, 410))


def test_a_map_is_narrower_for_its_latitude() -> None:
    """At 60 degrees north a degree east is half as long as a degree north, and the panel is in the box's middle."""
    panel = Panel.of_map((0, 0, 1000, 400), lngs=(-10, 10), lats=(50, 70))
    assert panel.box == pytest.approx((400, 0, 600, 400))


def test_an_amount_of_the_most_reaches_the_radius() -> None:
    """At a turn of 0 it is straight to the left, where nine o'clock is."""
    assert DIAL.at(0, 900)[0] == pytest.approx((210, 200))


def test_a_quarter_of_the_amount_reaches_half_the_radius() -> None:
    """An area goes as its radius squared."""
    assert DIAL.radius_of(225) == pytest.approx(45)


def test_twice_the_amount_is_twice_the_area() -> None:
    """The area of a whole circle is in proportion to the amount it stands for."""
    small, large = (_area(DIAL.arc(0, 1, amount)) for amount in (200, 400))
    assert large / small == pytest.approx(2)
    assert small == pytest.approx(math.pi * 90**2 * 200 / 900, rel=1e-3)


def test_a_turn_and_an_amount_are_read_back() -> None:
    """The way round and the amount at a point are the ones that fall there."""
    turns, amounts = DIAL.read(DIAL.at([0.1, 0.9], [100, 640]))
    assert turns == pytest.approx([0.1, 0.9])
    assert amounts == pytest.approx([100, 640])


def test_no_amount_is_under_nought() -> None:
    """A dial refuses what no area can be."""
    with pytest.raises(ValueError, match="an amount here is -1"):
        DIAL.radius_of([3, -1])


def test_a_panel_to_scale_is_as_large_as_fits() -> None:
    """Twenty across and ten up in a square box is as wide as the box and half as tall, in its middle."""
    panel = Panel.to_scale((0, 0, 400, 400), across=(300, 320), up=(490, 500))
    assert panel.box == (0, 100, 400, 300)
    assert panel.at(310, 495).tolist() == [[200, 200]]
