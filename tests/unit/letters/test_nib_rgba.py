"""Tests for `nib_rgba`: the nib's plate as arrays, and the file `nib_plate` writes from them."""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pyntpot.ink.brush_style import BrushStyle
from pyntpot.ink.io import save_rgba
from pyntpot.ink.plate_resize import rgba_image
from pyntpot.ink.sheet import Canvas
from pyntpot.ink.style import PaperStyle
from pyntpot.letters.nib import NibSurface, nib_plate, nib_rgba
from pyntpot.letters.setting import Mark
from pyntpot.letters.style import FaceStyle, HandStyle, NibGroups, NibStyle

GROUPS = NibGroups(NibStyle(), FaceStyle(), HandStyle(), BrushStyle(), PaperStyle())


def _surface() -> NibSurface:
    """A 64 by 48 surface at scale 1 over middling darkness."""
    return NibSurface(Canvas.pixels(w=64, h=48), 1.0, np.full((48, 64), 0.35, np.float32), 6.0)


def _marks() -> list[Mark]:
    """Two strokes near the left of the surface."""
    lines = [
        [(8.0, 12.0), (20.0, 14.0), (32.0, 12.0)],
        [(8.0, 22.0), (20.0, 24.0), (32.0, 22.0)],
    ]
    return [Mark(line, ink="label", size=14.0) for line in lines]


class TestNibRgba:
    """The arrays the nib composites, before any file."""

    def test_no_marks_give_none(self) -> None:
        """With nothing to draw there are no arrays."""
        assert nib_rgba([], _surface(), GROUPS) is None

    def test_marks_of_one_point_give_none(self) -> None:
        """Marks all under two points are skipped, so there is nothing to return."""
        assert nib_rgba([Mark([(4.0, 4.0)])], _surface(), GROUPS) is None

    def test_the_arrays_have_the_surface_shape_and_range(self) -> None:
        """Colour is `(h, w, 3)`, alpha `(h, w)`, both in 0 to 1, with some alpha drawn."""
        got = nib_rgba(_marks(), _surface(), GROUPS)
        assert got is not None
        rgb, alpha = got
        assert rgb.shape == (48, 64, 3)
        assert alpha.shape == (48, 64)
        assert 0.0 <= float(alpha.min()) <= float(alpha.max()) <= 1.0
        assert float(rgb.min()) >= 0.0
        assert float(rgb.max()) <= 1.0
        assert alpha.max() > 0

    def test_the_same_marks_give_the_same_arrays(self) -> None:
        """Two calls with the same marks, surface and groups agree exactly."""
        one = nib_rgba(_marks(), _surface(), GROUPS)
        two = nib_rgba(_marks(), _surface(), GROUPS)
        assert one is not None
        assert two is not None
        np.testing.assert_array_equal(one[0], two[0])
        np.testing.assert_array_equal(one[1], two[1])

    def test_the_default_lossless_file_decodes_to_the_arrays(self, tmp_path: Path) -> None:
        """The default lossless file reads as the 8-bit arrays: alpha everywhere, colour where drawn."""
        got = nib_rgba(_marks(), _surface(), GROUPS)
        assert got is not None
        written = nib_plate(_marks(), _surface(), GROUPS, tmp_path / "p.webp")
        assert written is not None
        with Image.open(written) as image:
            file = np.asarray(image.convert("RGBA"))
        memory = np.asarray(rgba_image(*got))
        np.testing.assert_array_equal(file[..., 3], memory[..., 3])
        drawn = memory[..., 3] > 0
        np.testing.assert_array_equal(file[drawn], memory[drawn])

    def test_a_lossy_plate_is_written_at_the_papers_quality(self, tmp_path: Path) -> None:
        """With `plate_lossless` off the file is the lossy encoding at `paper_quality`."""
        groups = NibGroups(
            NibStyle(),
            FaceStyle(),
            HandStyle(),
            BrushStyle(),
            PaperStyle(plate_lossless=False, paper_quality=30),
        )
        got = nib_rgba(_marks(), _surface(), groups)
        assert got is not None
        written = nib_plate(_marks(), _surface(), groups, tmp_path / "p.webp")
        assert written is not None
        save_rgba(*got, tmp_path / "want.webp", 30, lossless=False)
        assert written.read_bytes() == (tmp_path / "want.webp").read_bytes()


class TestWideNib:
    """A nib far wider than a map's."""

    @pytest.mark.parametrize("width", [20.0, 60.0, 90.0, 150.0])
    def test_the_middle_of_a_stroke_is_solid_at_any_width(self, width: float) -> None:
        """Along a straight stroke the ink on its centre line hides the paper, however wide the nib is."""
        nib = NibStyle(label_pen_width_px=width, label_pen_thin=1.0, label_backing_wash=False)
        groups = NibGroups(nib, FaceStyle(), HandStyle(), BrushStyle(), PaperStyle())
        surface = NibSurface(
            Canvas.pixels(w=700, h=240), 1.0, np.zeros((240, 700), np.float32), 6.0
        )
        drawn = nib_rgba([Mark([(150.0, 120.0), (550.0, 120.0)], size=20.0)], surface, groups)
        assert drawn is not None
        assert np.median(drawn[1][116:124, 250:450]) > 0.95
