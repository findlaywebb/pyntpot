"""Tests for the plate resize: the 8-bit plate, the premultiplied shrink and the grown field."""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pyntpot.ink.io import save_rgba
from pyntpot.ink.plate_resize import grown_bilinear, rgba_image, shrunk_rgba


def _plate(
    h: int, w: int, colour: tuple[int, int, int], alpha: float
) -> tuple[np.ndarray, np.ndarray]:
    """A flat plate of one 8-bit colour at one alpha."""
    rgb = np.empty((h, w, 3), np.float32)
    rgb[...] = np.array(colour, np.float32) / 255.0
    return rgb, np.full((h, w), alpha, np.float32)


class TestRgbaImage:
    """The 8-bit RGBA image a plate is stored as."""

    @pytest.mark.parametrize(
        ("value", "expected"),
        [(0.0, 0), (0.5 / 255, 1), (0.499 / 255, 0), (1.0, 255), (1.2, 255), (-0.1, 0)],
        ids=["zero", "half-step", "under-half", "one", "over", "under"],
    )
    def test_rounds_colour_and_alpha_to_nearest(self, value: float, expected: int) -> None:
        """Colour and alpha both round to nearest and clip to 0..255."""
        rgb = np.full((1, 1, 3), value, np.float32)
        alpha = np.full((1, 1), value, np.float32)
        px = np.asarray(rgba_image(rgb, alpha))[0, 0]
        assert px.tolist() == [expected] * 4

    def test_save_rgba_calls_through_it(self, tmp_path: Path) -> None:
        """The lossless file decodes to `rgba_image`'s pixels wherever alpha is above 0."""
        rng = np.random.default_rng(5)
        rgb = rng.random((12, 16, 3), dtype=np.float32)
        alpha = rng.random((12, 16), dtype=np.float32)
        alpha[:4] = 0.0
        path = tmp_path / "plate.webp"
        save_rgba(rgb, alpha, path)
        got = np.asarray(Image.open(path).convert("RGBA"))
        want = np.asarray(rgba_image(rgb, alpha))
        seen = want[..., 3] > 0
        assert np.array_equal(got[seen], want[seen])
        assert np.array_equal(got[..., 3], want[..., 3])


class TestShrunkRgba:
    """The Lanczos shrink of a plate, premultiplied on purpose."""

    def test_returns_the_size_asked(self) -> None:
        """The image comes out at the size given, width by height."""
        rgb, alpha = _plate(8, 12, (10, 20, 30), 1.0)
        assert shrunk_rgba(rgb, alpha, (6, 4)).size == (6, 4)

    def test_a_transparent_half_bleeds_no_colour(self) -> None:
        """A red half at alpha 0 beside a blue half at alpha 1 leaves no red after the shrink."""
        rgb = np.zeros((4, 4, 3), np.float32)
        rgb[:, :2, 0] = 1.0
        rgb[:, 2:, 2] = 1.0
        alpha = np.zeros((4, 4), np.float32)
        alpha[:, 2:] = 1.0
        out = np.asarray(shrunk_rgba(rgb, alpha, (2, 2)))
        assert out[..., 0].max() == 0

    def test_the_same_size_still_premultiplies(self) -> None:
        """A faint plate shrunk to its own size reads the lossy RGBa round trip."""
        rgb, alpha = _plate(4, 4, (200, 100, 50), 3 / 255)
        out = np.asarray(shrunk_rgba(rgb, alpha, (4, 4)))
        assert out[0, 0].tolist() == [170, 85, 85, 3]

    def test_a_two_times_shrink_is_pillows_own(self) -> None:
        """At a changed size the result equals a plain Lanczos resize of the 8-bit RGBA."""
        rng = np.random.default_rng(2)
        rgb = rng.random((8, 8, 3), dtype=np.float32)
        alpha = rng.random((8, 8), dtype=np.float32)
        want = Image.fromarray(np.asarray(rgba_image(rgb, alpha)), "RGBA").resize(
            (4, 4), Image.Resampling.LANCZOS
        )
        assert np.array_equal(np.asarray(shrunk_rgba(rgb, alpha, (4, 4))), np.asarray(want))


class TestGrownBilinear:
    """A float field brought to a larger size."""

    def test_is_float32_at_the_size_given(self) -> None:
        """The field comes out `(h, w)` and float32, for a float64 input too."""
        out = grown_bilinear(np.zeros((3, 5), np.float64), (10, 6))
        assert out.shape == (6, 10)
        assert out.dtype == np.float32

    def test_a_constant_field_stays_constant(self) -> None:
        """Bilinear growth of a constant is that constant."""
        out = grown_bilinear(np.full((3, 5), 0.25, np.float32), (10, 6))
        assert np.allclose(out, 0.25)

    def test_zeros_stay_exactly_zero(self) -> None:
        """A zero field has no residue."""
        assert not grown_bilinear(np.zeros((3, 5), np.float32), (10, 6)).any()

    def test_a_ramp_grows_linearly_not_cubically(self) -> None:
        """Growing a 1 by 2 ramp by 4 reads bilinear's pinned values, which bicubic would not."""
        out = grown_bilinear(np.array([[0.0, 1.0]], np.float32), (8, 1))
        want = [0.0, 0.0, 0.125, 0.375, 0.625, 0.875, 1.0, 1.0]
        np.testing.assert_allclose(out[0], want, atol=1e-6)
