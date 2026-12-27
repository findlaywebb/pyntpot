"""Tests for the records of a soft brush: what they refuse, and what scaling a stroke moves."""

import dataclasses

import numpy as np
import pytest

from pyntpot.ink import BrushStroke, Dip, Tuft

LINE = ((10.0, 20.0), (70.0, 40.0))


def _stroke(**changed) -> BrushStroke:
    """A plain stroke with some fields changed."""
    plain = BrushStroke(points=LINE, tuft=Tuft(width_px=12), dip=Dip())
    return dataclasses.replace(plain, **changed)


@pytest.mark.parametrize(
    ("make", "words"),
    [
        (lambda: Tuft(width_px=0), "width_px is over 0"),
        (lambda: Tuft(width_px=float("nan")), "width_px is over 0"),
        (lambda: Tuft(width_px=float("inf")), "width_px is over 0"),
        (lambda: Tuft(width_px=9, length=0), "length is over 0"),
        (lambda: Tuft(width_px=9, split=1.1), "split is in 0 to 1"),
        (lambda: Tuft(width_px=9, grain=-0.1), "grain is in 0 to 1"),
        (lambda: Dip(ink=1.01), "ink is in 0 to 1"),
        (lambda: Dip(belly=-0.1), "belly is in 0 to 1"),
        (lambda: Dip(edge=-1.1), "edge is in -1 to 1"),
        (lambda: Dip(wet=1.2), "wet is in 0 to 1"),
        (lambda: Dip(carry=0), "carry is over 0"),
        (lambda: Dip(ends=1.5), "ends is in -1 to 1"),
    ],
)
def test_a_brush_or_a_dip_that_cannot_be_is_refused(make, words):
    """A size of nothing and a share outside its range are refused by the field's name."""
    with pytest.raises(ValueError, match=words):
        make()


@pytest.mark.parametrize(
    ("changed", "words"),
    [
        ({"points": (LINE[0],)}, "points is two or more"),
        ({"points": np.zeros((4, 3))}, "points is two or more"),
        ({"points": (LINE[0], (float("nan"), 0.0))}, "points has a value that is not finite"),
        ({"points": (LINE[0], LINE[0])}, "points are all one place"),
        ({"press": 1.31}, "press is in 0 to 1.3"),
        ({"press": (0.2, -0.1)}, "press is in 0 to 1.3"),
        ({"press": (0.2, float("nan"))}, "press is in 0 to 1.3"),
        ({"press": (0.2,)}, "press is a number, a row"),
        ({"press": np.ones((2, 3))}, "press is a number, a row"),
        ({"lean": -1.1}, "lean is in -1 to 1"),
        ({"speed": 1.1}, "speed is in 0 to 1"),
        ({"speed": ((0, 0.1), (0.5, 0.2))}, "speed has places that do not rise from 0 to 1"),
        ({"lean": ((0.1, 0.1), (1, 0.2))}, "lean has places that do not rise from 0 to 1"),
        ({"press": ((0, 0), (0.5, 1), (0.5, 0), (1, 1))}, "press has places that do not rise"),
    ],
)
def test_a_stroke_that_cannot_be_made_is_refused(changed, words):
    """Points that go nowhere, a value out of range and places out of order are refused by name."""
    with pytest.raises(ValueError, match=words):
        _stroke(**changed)


def test_the_ends_of_each_range_are_allowed():
    """The most a brush can be pressed, leaned, split and dipped is allowed, and so is nothing."""
    tuft = Tuft(width_px=9, split=1.0, grain=0.0)
    dip = Dip(ink=1.0, belly=0.0, edge=1.0, wet=0.0, ends=-1.0)
    press = ((0, 0), (1, 1.3))
    stroke = _stroke(tuft=tuft, dip=dip, press=press, lean=(-1.0, 1.0), speed=(0.0, 1.0))
    assert stroke.press == press


def test_scaling_a_stroke_moves_its_points_and_no_length():
    """The points are multiplied; the brush, its load, its pressure and its seed are the same."""
    stroke = _stroke(press=(0.2, 1.0), seed=4, hidden=(True, False))
    small = stroke.scaled(0.25)
    assert np.asarray(small.points).tolist() == [[2.5, 5.0], [17.5, 10.0]]
    others = [f.name for f in dataclasses.fields(BrushStroke) if f.name != "points"]
    assert all(getattr(small, name) is getattr(stroke, name) for name in others)
