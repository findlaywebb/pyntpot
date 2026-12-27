"""The block means of a picture: what they are, what leaves them alone and what moves them."""

import io
import math

import numpy as np
import pytest
from PIL import Image

from support.block_means import FILE_BOUND, PAINT_BOUND, as_png, block_means, furthest_block


def _image(pixels: np.ndarray) -> Image.Image:
    """Return an array of levels as an image."""
    return Image.fromarray(np.clip(np.rint(pixels), 0, 255).astype(np.uint8))


def _painted(strength: float = 1.0) -> np.ndarray:
    """Return a small picture with a soft ground, a hard edge and grain, its ink this strong."""
    y, x = np.mgrid[0:200, 0:330].astype(np.float32)
    grain = np.random.default_rng(3).normal(0, 0.06, x.shape)
    ink = 0.35 + 0.8 * (np.hypot(x - 150, y - 90) < 60) + 0.15 * np.sin(x / 40) + grain
    paper = np.array([244, 234, 214])
    return paper * np.exp(-strength * ink[..., None] * np.array([0.9, 1.0, 1.2]))


class TestTheMeans:
    """The means themselves, on arrays small enough to work out."""

    def test_a_block_is_sixteen_pixels_square(self) -> None:
        """Half the rows of one block, 32 levels up in one channel, raise that block's mean by 16 and no other."""
        pixels = np.full((32, 48, 3), 100, np.uint8)
        pixels[16:24, 32:, 1] = 132
        means = block_means(Image.fromarray(pixels))
        assert means.shape == (2, 3, 3)
        assert means[1, 2].tolist() == [100, 116, 100]
        assert (means == 100).sum() == 17

    def test_a_strip_narrower_than_a_block_joins_the_one_before(self) -> None:
        """Forty pixels are two blocks, the second 24 wide, so its last four columns are a sixth of it."""
        pixels = np.zeros((40, 40, 3), np.uint8)
        pixels[:, 36:] = 48
        assert block_means(Image.fromarray(pixels))[..., 0].tolist() == [[0, 8], [0, 8]]

    def test_a_picture_smaller_than_a_block_is_one(self) -> None:
        """Ten pixels by five have one mean."""
        assert block_means(Image.new("RGB", (10, 5), (3, 2, 1))).tolist() == [[[3, 2, 1]]]


class TestTheFurthestBlock:
    """How far a picture is from the means that were kept of it."""

    def test_it_is_the_worst_channel_of_the_worst_block(self) -> None:
        """One block 9 levels down in blue is 9 away, whatever the others are."""
        kept = as_png(block_means(Image.new("RGB", (32, 32), (90, 90, 90))))
        moved = np.full((32, 32, 3), 91, np.uint8)
        moved[:16, 16:, 2] = 81
        assert furthest_block(Image.fromarray(moved), kept) == 9

    def test_another_shape_is_infinitely_far(self) -> None:
        """A picture a block taller is no match."""
        kept = as_png(block_means(Image.new("RGB", (32, 32))))
        assert furthest_block(Image.new("RGB", (32, 48)), kept) == math.inf

    def test_the_last_bit_of_the_paint_is_forgiven(self) -> None:
        """One pixel in a hundred a level away leaves every block within the bound of a paint."""
        paint = _painted()
        nudged = paint + (np.random.default_rng(5).random(paint.shape) < 0.01)
        assert furthest_block(_image(nudged), as_png(block_means(_image(paint)))) <= PAINT_BOUND

    @pytest.mark.parametrize(
        "moved",
        [_painted(1.02), np.roll(_painted(), 1, axis=1)],
        ids=["two-percent-stronger", "one-pixel-over"],
    )
    def test_a_real_change_is_past_the_bound(self, moved: np.ndarray) -> None:
        """Ink a fiftieth stronger, and a picture shifted by one pixel, each move a block past the bound."""
        kept = as_png(block_means(_image(_painted())))
        assert furthest_block(_image(moved), kept) > PAINT_BOUND

    def test_an_encoded_file_is_near_its_own_paint_and_not_anothers(self) -> None:
        """A WebP is within its bound of the paint it was made from, and past it for one with a corner painted out."""
        held = io.BytesIO()
        _image(_painted()).save(held, "WEBP", quality=74)
        covered = _painted()
        covered[:20, :20] = 120
        with Image.open(held) as file:
            assert furthest_block(file, as_png(block_means(_image(_painted())))) <= FILE_BOUND
            assert furthest_block(file, as_png(block_means(_image(covered)))) > FILE_BOUND
