"""Tests for `nib_rgba`'s composite: pinned pixels of one scene with every branch in it."""

import numpy as np
import pytest

from pyntpot.ink.brush_style import BrushStyle
from pyntpot.ink.sheet import Canvas
from pyntpot.ink.style import PaperStyle
from pyntpot.letters.nib import NibSurface, nib_rgba
from pyntpot.letters.setting import Mark
from pyntpot.letters.style import FaceStyle, HandStyle, NibGroups, NibStyle

GROUPS = NibGroups(NibStyle(), FaceStyle(), HandStyle(), BrushStyle(), PaperStyle())

# (row, column, r, g, b, alpha), pinned from the scene below.
PINNED = [
    (10, 6, 0.1364, 0.1061, 0.0758, 0.3733),
    (10, 32, 0.4522, 0.4187, 0.3687, 0.3810),
    (10, 55, 0.1919, 0.1574, 0.1210, 0.8682),
    (11, 20, 0.1514, 0.1199, 0.0878, 0.9084),
    (20, 6, 0.1364, 0.1061, 0.0758, 0.5568),
    (20, 32, 0.3865, 0.3532, 0.3070, 0.3791),
    (20, 55, 0.1551, 0.1206, 0.0862, 1.0000),
    (31, 6, 0.9662, 0.9662, 0.9662, 0.1409),
    (31, 20, 0.8489, 0.4421, 0.5613, 0.8832),
    (31, 45, 0.8605, 0.3483, 0.4992, 0.9723),
    (31, 55, 0.9819, 0.9681, 0.9382, 0.4600),
    (38, 6, 0.0, 0.0, 0.0, 0.0),
    (38, 32, 0.9523, 0.9144, 0.8372, 0.1561),
]


def _scene(kind: type[np.floating] = np.float32) -> tuple[np.ndarray, np.ndarray]:
    """Four strokes over ground that darkens left to right: washed, unwashed, white, route."""
    dark = np.tile(np.linspace(0.1, 0.95, 64, dtype=kind), (48, 1))
    surface = NibSurface(Canvas.pixels(w=64, h=48), 1.0, dark, 6.0)

    def line(y: float, x0: float = 6.0, x1: float = 58.0) -> list[tuple[float, float]]:
        return [(x0, y), ((x0 + x1) / 2, y + 2.0), (x1, y)]

    marks = [
        Mark(line(10.0), ink="label", size=12.0, backing_wash=True),
        Mark(line(20.0), ink="label", size=12.0, backing_wash=False),
        Mark(line(30.0), ink="#ffffff", size=12.0, backing_wash=True),
        Mark(line(31.0, 20.0, 50.0), ink="route", size=12.0, backing_wash=True),
    ]
    drawn = nib_rgba(marks, surface, GROUPS)
    assert drawn is not None
    return drawn


class TestPinnedScene:
    """The composite's pixels are pinned, so a changed constant or operator moves one."""

    @pytest.mark.parametrize("pixel", PINNED, ids=[f"{p[0]}-{p[1]}" for p in PINNED])
    def test_a_pixel_reads_its_pinned_colour_and_alpha(
        self, pixel: tuple[int, int, float, float, float, float]
    ) -> None:
        """Each sampled pixel's colour and alpha equal the pinned values to 1e-4."""
        row, col, *want = pixel
        rgb, alpha = _scene()
        got = [*rgb[row, col].tolist(), float(alpha[row, col])]
        assert got == pytest.approx(want, abs=1e-4)

    def test_the_arrays_are_float32(self) -> None:
        """Colour and alpha come back as float32, not widened by a float64 buffer."""
        rgb, alpha = _scene()
        assert rgb.dtype == np.float32
        assert alpha.dtype == np.float32

    def test_a_float64_darkness_gives_float64_colour(self) -> None:
        """A darkness given in float64 is not narrowed on its way into the colour."""
        assert _scene(np.float64)[0].dtype == np.float64
