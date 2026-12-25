"""Tests for a smoothed stroke's ends: drawn in along the way, or held on the way's own."""

from dataclasses import replace

import numpy as np
import pytest

from pyntpot.ink.brush import brush_from_id
from pyntpot.ink.brush_style import BrushStyle
from pyntpot.ink.stamping import stamp
from pyntpot.ink.tip import smooth_path

from support.flags_off import flags_off


def _straight(n: int = 50, step: float = 0.4) -> tuple[np.ndarray, np.ndarray]:
    """A level line of `n` samples, `step` render pixels apart, from x 0."""
    return (np.arange(n) * step).astype(np.float32), np.zeros(n, np.float32)


@pytest.mark.parametrize(
    ("hold", "ends"), [(False, (1.41, 18.19)), (True, (0.0, 19.6))], ids=["drawn-in", "held"]
)
def test_the_ends_of_a_straight_stroke(hold: bool, ends: tuple[float, float]) -> None:
    """Under a 3.36 px radius a 19.6 px line keeps both ends when they are held, and loses 1.41 px at each when not."""
    x, _ = smooth_path(*_straight(), 3.36, 0.4, hold_ends=hold)
    assert (float(x[0]), float(x[-1])) == pytest.approx(ends, abs=0.005)


def test_a_straight_stroke_with_its_ends_held_is_not_moved() -> None:
    """Every sample of a straight line stays where it was, so the spacing has no bunch at an end."""
    x, y = _straight()
    held, level = smooth_path(x.copy(), y.copy(), 3.36, 0.4, hold_ends=True)
    np.testing.assert_allclose(held, x, atol=1e-4)
    assert not level.any()


def test_a_corner_away_from_the_ends_is_rounded_the_same_either_way() -> None:
    """Holding the ends leaves the rounding of a corner twice the radius inside them alone."""
    x = np.concatenate([np.arange(60.0), np.full(60, 60.0)]).astype(np.float32)
    y = np.concatenate([np.zeros(60), np.arange(60.0)]).astype(np.float32)
    held = np.array(smooth_path(x.copy(), y.copy(), 8.0, 1.0, hold_ends=True))
    drawn = np.array(smooth_path(x.copy(), y.copy(), 8.0, 1.0))
    np.testing.assert_allclose(held[:, 16:-16], drawn[:, 16:-16], atol=1e-3)
    assert held[1, 60] > 1.0


def test_the_style_s_switch_reaches_the_brush() -> None:
    """`stroke_hold_ends` sets the brush's `hold_ends`, and a plain brush draws its ends in."""
    on, _ = brush_from_id("MAJ6-e", 3.0, style=BrushStyle(stroke_hold_ends=True))
    off, _ = brush_from_id("MAJ6-e", 3.0, style=BrushStyle(stroke_hold_ends=False))
    assert on.hold_ends and not off.hold_ends
    assert on == replace(off, hold_ends=True)


def test_a_held_stroke_s_ink_reaches_the_way_s_own_ends() -> None:
    """A pen line with its ends held inks from its start to its end, and drawn in it stops short of both."""
    reach = []
    for hold in (True, False):
        style = flags_off(BrushStyle, stroke_smooth=True, stroke_hold_ends=hold)
        pen, _ = brush_from_id("MAJ6-e", 6.0, scale=2.0, style=style)
        acc = np.zeros((40, 160), np.float32)
        stamp(acc, np.array([(30.0, 20.0), (130.0, 20.0)]), pen, np.random.default_rng(3))
        inked = np.flatnonzero(acc.sum(axis=0) > 0.5)
        reach.append((int(inked[0]), int(inked[-1])))
    held, drawn = reach
    assert held[0] <= 31 and held[1] >= 129
    assert drawn[0] >= held[0] + 2 and drawn[1] <= held[1] - 2


def test_a_closed_curve_with_its_ends_held_closes() -> None:
    """A circle's two ends stay on the one point when they are held, and part when they are not."""
    angle = np.linspace(0.0, 2 * np.pi, 400)
    circle = (40.0 + 30.0 * np.stack([np.cos(angle), np.sin(angle)])).astype(np.float32)
    gaps = []
    for hold in (True, False):
        x, y = smooth_path(*circle.copy(), 6.0, 0.47, hold_ends=hold)
        gaps.append(float(np.hypot(x[0] - x[-1], y[0] - y[-1])))
    assert gaps[0] < 1e-4
    assert gaps[1] > 4.0
