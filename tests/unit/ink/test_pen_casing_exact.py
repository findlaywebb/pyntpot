"""`pen_casing` blends in float32: pinned pixels whose float64 blend would round differently."""

import numpy as np
import pytest

from pyntpot.ink.effect_pen_casing import pen_casing
from pyntpot.ink.effect_types import PenCasing
from pyntpot.ink.noise import F32


@pytest.mark.parametrize(
    ("level", "expected"),
    [(0.3, 0.6150000095367432), (0.7, 0.8350000381469727)],
    ids=["dark", "light"],
)
def test_a_partly_reserved_pixel_is_blended_in_float32(level: float, expected: float) -> None:
    """The pixel at the reserve's edge is the float32 blend of paper and wash, bit for bit."""
    mask = np.zeros((1, 6), F32)
    mask[0, 0] = 1.0
    rgb = np.full((1, 6, 3), level, F32)
    out, _ = pen_casing(rgb, mask, PenCasing(width_px=2.25, edge_px=1.0))
    assert float(out[0, 3, 0]) == expected


def test_a_wide_reserves_edge_is_placed_by_one_rounding_of_its_offset() -> None:
    """A 15.89 px reserve covers 0.0887699 of the pixel at its edge, not the 0.088768 of a width rounded before its half is added."""
    mask = np.zeros((1, 20), F32)
    mask[0, 0] = 1.0
    out, band = pen_casing(
        np.zeros((1, 20, 3), F32), mask, PenCasing(width_px=15.888768447698421, edge_px=1.0)
    )
    assert float(out[0, 17, 0]) == 0.08876991271972656
    assert float(band[0, 17]) == 0.9112300872802734


def test_a_pixel_exactly_at_the_threshold_is_the_line() -> None:
    """A pixel whose mask equals the threshold is reserved whole and carries no edge, under a reserve narrower than half a pixel."""
    mask = np.zeros((1, 5), F32)
    mask[0, 2] = 0.5
    rgb = np.full((1, 5, 3), 0.25, F32)
    out, band = pen_casing(rgb, mask, PenCasing(width_px=0.25, edge_px=1.0), threshold=0.5)
    assert float(out[0, 2, 0]) == 1.0
    assert float(band[0, 2]) == 0.0
