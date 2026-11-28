"""Tests for `letter_over`: marks lettered onto an image, equal to the examples' recipe."""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pyntpot.ink.brush_style import BrushStyle
from pyntpot.ink.colour import Colour
from pyntpot.ink.paper import paper_plate
from pyntpot.ink.sheet import Canvas, Sheet
from pyntpot.ink.style import PaperStyle
from pyntpot.letters.hand import Hand
from pyntpot.letters.image_lettering import letter_over
from pyntpot.letters.nib import NibSurface, nib_plate
from pyntpot.letters.setting import Mark, Setting
from pyntpot.letters.style import FaceStyle, HandStyle, NibGroups, NibStyle

W, H = 160, 80
GRAN_PX = 5.0


@pytest.fixture(scope="module")
def image() -> np.ndarray:
    """A painted paper, read-only by convention: tests that write copy it."""
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=7)
    img = paper_plate(sheet, Canvas.pixels(w=W, h=H), PaperStyle(), W)
    img.flags.writeable = False
    return img


@pytest.fixture(scope="module")
def marks() -> list[Mark]:
    """The marks a hand writes for "Keswick" at seed 11."""
    hand = Hand(FaceStyle(), HandStyle())
    return hand.write(Setting("Keswick", 22.0, anchor=(8.0, 52.0)), hand.generator(11))


def _recipe(image: np.ndarray, marks: list[Mark], dark2: np.ndarray, tmp_path: Path) -> np.ndarray:
    """The examples' recipe: a plate file at twice the size, reopened and shrunk with Lanczos."""
    surface = NibSurface(Canvas.pixels(w=W * 2, h=H * 2), 2, dark2, GRAN_PX * 2)
    groups = NibGroups(NibStyle(), FaceStyle(), HandStyle(), BrushStyle(), PaperStyle())
    written = nib_plate(marks, surface, groups, tmp_path / "plate.webp")
    assert written is not None
    with Image.open(written) as plate:
        small = plate.convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)
    rgba = np.asarray(small, np.float32) / 255
    alpha = rgba[..., 3:]
    return image * (1 - alpha) + rgba[..., :3] * alpha


class TestParity:
    """`letter_over` equals the examples' plate round trip, bit for bit."""

    def test_zero_darkness_equals_the_recipe(
        self, image: np.ndarray, marks: list[Mark], tmp_path: Path
    ) -> None:
        """With no `dark` the result equals the recipe over a zero plate darkness."""
        want = _recipe(image, marks, np.zeros((H * 2, W * 2), np.float32), tmp_path)
        got = letter_over(image, marks, gran_px=GRAN_PX)
        np.testing.assert_array_equal(got, want)
        assert not np.array_equal(got, image)

    def test_a_ramp_of_darkness_equals_the_recipe(
        self, image: np.ndarray, marks: list[Mark], tmp_path: Path
    ) -> None:
        """A left-to-right darkness ramp, grown bilinearly, equals the recipe's own growth."""
        ramp = np.tile(np.linspace(0, 1, W, dtype=np.float32), (H, 1))
        dark2 = np.asarray(Image.fromarray(ramp).resize((W * 2, H * 2), Image.Resampling.BILINEAR))
        want = _recipe(image, marks, dark2, tmp_path)
        got = letter_over(image, marks, gran_px=GRAN_PX, dark=ramp)
        np.testing.assert_array_equal(got, want)


class TestBehaviour:
    """The defaults, the copy, the far pixel and the errors."""

    def test_no_groups_equals_the_default_groups(
        self, image: np.ndarray, marks: list[Mark]
    ) -> None:
        """`groups=None` letters as `NibGroups()` does."""
        np.testing.assert_array_equal(
            letter_over(image, marks, None, gran_px=GRAN_PX),
            letter_over(image, marks, NibGroups(), gran_px=GRAN_PX),
        )

    def test_given_groups_are_the_ones_the_nib_reads(
        self, image: np.ndarray, marks: list[Mark]
    ) -> None:
        """Groups with another label ink letter differently from the defaults."""
        red = NibGroups(
            NibStyle(label_ink=Colour("#c00000")),
            FaceStyle(),
            HandStyle(),
            BrushStyle(),
            PaperStyle(),
        )
        plain = letter_over(image, marks, gran_px=GRAN_PX)
        assert not np.array_equal(letter_over(image, marks, red, gran_px=GRAN_PX), plain)

    def test_a_float32_image_gives_a_float32_result(
        self, image: np.ndarray, marks: list[Mark]
    ) -> None:
        """A float32 image comes back float32, as `paper_plate` returns it."""
        assert image.dtype == np.float32
        assert letter_over(image, marks, gran_px=GRAN_PX).dtype == np.float32

    def test_no_marks_give_a_copy(self, image: np.ndarray) -> None:
        """With nothing to draw the result equals the image and is a new array."""
        got = letter_over(image, [], gran_px=GRAN_PX)
        np.testing.assert_array_equal(got, image)
        assert got is not image

    def test_the_input_is_unchanged(self, image: np.ndarray, marks: list[Mark]) -> None:
        """The image the caller passed is not written into."""
        before = image.copy()
        letter_over(image, marks, gran_px=GRAN_PX)
        np.testing.assert_array_equal(image, before)

    def test_a_pixel_far_from_the_name_is_the_images(
        self, image: np.ndarray, marks: list[Mark]
    ) -> None:
        """The top right corner, far from the name, is exactly the image's."""
        got = letter_over(image, marks, gran_px=GRAN_PX)
        np.testing.assert_array_equal(got[0, 159], image[0, 159])

    def test_scale_one_runs_and_leaves_the_far_pixel(
        self, image: np.ndarray, marks: list[Mark]
    ) -> None:
        """At scale 1 the shrink is to the plate's own size, and the far pixel is the image's."""
        got = letter_over(image, marks, gran_px=GRAN_PX, scale=1)
        assert got.shape == image.shape
        np.testing.assert_array_equal(got[0, 159], image[0, 159])
        assert not np.array_equal(got, image)

    @pytest.mark.parametrize(
        ("image_shape", "dark_shape", "scale", "message"),
        [
            ((H, W), None, 2, r"image must be \(h, w, 3\)"),
            ((H, W, 4), None, 2, r"image must be \(h, w, 3\)"),
            ((0, W, 3), None, 2, r"image must be \(h, w, 3\)"),
            ((H, W, 3), (H, W + 1), 2, r"dark must match"),
            ((H, W, 3), None, 0, r"scale must be at least 1"),
        ],
        ids=["2-D image", "4 channels", "zero height", "dark of the wrong shape", "scale 0"],
    )
    def test_a_bad_argument_raises(
        self,
        marks: list[Mark],
        image_shape: tuple[int, ...],
        dark_shape: tuple[int, ...] | None,
        scale: int,
        message: str,
    ) -> None:
        """Each refused argument raises `ValueError`."""
        dark = None if dark_shape is None else np.zeros(dark_shape, np.float32)
        with pytest.raises(ValueError, match=message):
            letter_over(
                np.zeros(image_shape, np.float32), marks, gran_px=GRAN_PX, scale=scale, dark=dark
            )
