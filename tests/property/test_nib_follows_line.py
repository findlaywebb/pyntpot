"""Property: with the nib following the line, a name along a straight line is the flat name turned.

The reference is the name written along a horizontal path, which is the flat name: the
page's horizontal is its line and its tangent angle is 0. The same name, from the same
generator state, along a straight path at any other angle is the same strokes turned about
the path's start, so with `label_pen_follows_line` on each stroke must have the same width
profile as its flat counterpart, thick and thin at the same places along it.

Turning a stroke and the nib together by one angle changes no angle between them, so the
profile is the same up to rounding: the profile is float32, and the turned points are
float64 with a relative error near 1e-13, which `pen_profile` reads as an angle error of
that order times `thin`. Over 73 evenly spaced angles the largest difference measured was 0 at
float32's resolution. The tolerance is `1e-4`, an allowance for a sample falling on a tie
that rounding tips either way, and far under the 0.51 difference the same strokes show
without the switch (a test shows it), so the tolerance cannot hide the effect.
"""

import dataclasses
import math

import numpy as np
from hypothesis import given
from hypothesis import strategies as st

from pyntpot.letters.hand import Hand
from pyntpot.letters.nib import _items
from pyntpot.letters.setting import Mark, Setting
from pyntpot.letters.style import FaceStyle, HandStyle, NibGroups, NibStyle

from support.properties import UNTIMED

#: How far a turned stroke's width may stray from its flat counterpart's, in the width
#: multiplier's own units (see the module docstring).
TOLERANCE = 1e-4

#: Render pixels per display pixel, as a card painted at its default supersampling.
SCALE = 2.0

ANGLES = st.floats(-math.pi, math.pi, allow_nan=False, allow_infinity=False)

HAND = Hand(FaceStyle(), HandStyle())
ON = NibGroups(nib=NibStyle(label_pen_follows_line=True))
OFF = NibGroups()


def _along(angle: float) -> list[Mark]:
    """The name Lyn, from one generator state, written along a straight path at `angle` from (200, 200)."""
    path = tuple(
        (200.0 + 6.0 * i * math.cos(angle), 200.0 + 6.0 * i * math.sin(angle)) for i in range(30)
    )
    return HAND.write(Setting("Lyn", 40.0, path=path), HAND.generator(3))


def _profiles(marks: list[Mark], groups: NibGroups) -> list[np.ndarray]:
    """The width profile each glyph stroke is drawn with, in the order written."""
    items = [item for found in _items(marks, groups, SCALE).values() for item in found]
    return [prof for _pen, _pts, prof, _wash in items if prof is not None]


def _worst(turned: list[np.ndarray], flat: list[np.ndarray]) -> float:
    """The largest difference between two lists of profiles, or infinity if their shapes differ."""
    if [len(p) for p in turned] != [len(p) for p in flat]:
        return math.inf
    return max(float(np.abs(a - b).max()) for a, b in zip(turned, flat, strict=True))


@given(angle=ANGLES)
@UNTIMED
def test_a_name_along_a_straight_line_has_the_flat_names_widths(angle: float) -> None:
    """With the switch on, every stroke's profile at any angle is its flat counterpart's."""
    assert _worst(_profiles(_along(angle), ON), _profiles(_along(0.0), ON)) < TOLERANCE


def test_without_the_switch_a_steep_line_moves_the_widths() -> None:
    """The same name down a vertical line, switch off, has widths far from the flat name's."""
    flat = _profiles(_along(0.0), OFF)
    steep = _profiles(_along(math.pi / 2), OFF)
    assert _worst(steep, flat) > 0.1


def test_the_switch_does_not_touch_a_flat_name() -> None:
    """A flat block's profiles are the same bit for bit with the switch on and off."""
    flat = HAND.write(Setting("Lyn", 40.0, anchor=(50.0, 90.0)), HAND.generator(3))
    assert all(mark.line_angle == 0.0 for mark in flat)
    for on, off in zip(_profiles(flat, ON), _profiles(flat, OFF), strict=True):
        assert np.array_equal(on, off)


def test_off_is_the_ported_nib_whatever_the_line() -> None:
    """With the switch off the profile ignores `line_angle`, so a mark's angle moves nothing."""
    marks = _along(1.0)
    bare = [dataclasses.replace(mark, line_angle=0.0) for mark in marks]
    for a, b in zip(_profiles(marks, OFF), _profiles(bare, OFF), strict=True):
        assert np.array_equal(a, b)
