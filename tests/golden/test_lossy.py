"""The measure of two lossy pictures: what an encoder does passes it, and what a painter does fails it."""

import io
import math

import numpy as np
import pytest
from PIL import Image

from support.lossy import Apart, apart, same_picture


def _painted() -> np.ndarray:
    """Return a small picture with a soft ground, a hard edge and grain, as a wash has."""
    y, x = np.mgrid[0:200, 0:330].astype(np.float32)
    grain = np.random.default_rng(3).normal(0, 6, x.shape)
    tone = 225 - 70 * (np.hypot(x - 150, y - 90) < 60) - 20 * np.sin(x / 40) + grain
    return np.clip(np.stack([tone, tone * 0.93, tone * 0.8], axis=-1), 0, 255)


def _webp(pixels: np.ndarray) -> bytes:
    """Encode pixels as the gallery does."""
    held = io.BytesIO()
    Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8)).save(held, "WEBP", quality=82)
    return held.getvalue()


class TestApart:
    """The measure itself, on arrays."""

    def test_it_is_the_worst_channel_of_a_blocks_mean(self) -> None:
        """One block of six, 32 levels up in half its rows of one channel, is 16 apart, and 16 / 6 on average."""
        flat = np.full((32, 48, 3), 100, np.uint8)
        raised = flat.copy()
        raised[16:24, 32:, 1] = 132
        measured = apart(raised, flat)
        assert measured.largest == 16
        assert measured.mean == pytest.approx(16 / 6)

    def test_a_strip_narrower_than_a_block_is_measured(self) -> None:
        """A change in the last columns and rows, past the last whole block, counts in the block before them."""
        flat = np.zeros((40, 40, 3), np.uint8)
        edge = flat.copy()
        edge[:, 36:] = 48
        assert apart(edge, flat) == Apart(8.0, 4.0)

    def test_a_picture_smaller_than_a_block_is_one_block(self) -> None:
        """Ten pixels by five are one block, its mean 3 levels apart."""
        flat = np.zeros((5, 10, 3), np.uint8)
        assert apart(flat + np.uint8(3), flat) == Apart(3.0, 3.0)

    def test_two_shapes_are_never_near(self) -> None:
        """A picture a row taller is infinitely far away."""
        measured = apart(np.zeros((17, 16, 3), np.uint8), np.zeros((16, 16, 3), np.uint8))
        assert measured.largest == math.inf
        assert not measured.near

    @pytest.mark.parametrize(
        ("measured", "near"),
        [
            (Apart(5.0, 0.8), True),
            (Apart(5.1, 0.1), False),
            (Apart(1.0, 0.81), False),
        ],
        ids=["on-both-bounds", "one-block-past", "the-mean-past"],
    )
    def test_both_bounds_hold(self, measured: Apart, near: bool) -> None:
        """A picture is near when no block and no mean is past its bound."""
        assert measured.near is near


class TestSamePicture:
    """The pin's question, on files."""

    def test_the_last_bit_of_the_paint_is_forgiven_unless_it_must_be_exact(self) -> None:
        """A paint with one pixel in a hundred a level away is the same picture, and not the same file."""
        paint = _painted()
        nudged = paint + (np.random.default_rng(5).random(paint.shape) < 0.01)
        assert same_picture(_webp(nudged), _webp(paint), exact=False)
        assert not same_picture(_webp(nudged), _webp(paint), exact=True)
        assert same_picture(_webp(paint), _webp(paint), exact=True)

    @pytest.mark.parametrize(
        "change",
        [
            lambda paint: 255 - (255 - paint) * 1.03,
            lambda paint: np.roll(paint, 2, axis=1),
            lambda paint: np.where(np.indices(paint.shape)[:2].max(axis=0) < 24, 120, paint),
        ],
        ids=["three-percent-stronger", "two-pixels-over", "a-corner-painted"],
    )
    def test_a_real_change_is_another_picture(self, change) -> None:
        """A stronger wash, a shifted picture and a patch of new paint each fail the tolerance."""
        paint = _painted()
        assert not same_picture(_webp(change(paint)), _webp(paint), exact=False)
