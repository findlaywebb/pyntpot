"""Properties of `contour_distance` against the plain search: every bit agrees, on any mask.

The library searches from the pixels beside the contour where they are few and round each pixel
near the line where they are many; the reference in `support.contour_reference` always moves
the whole array. A mask of a few marks takes the first way, and a mask of noise or of thick
marks with open ground between them the second, so the strategies below hold both to the
reference.
"""

import numpy as np
from hypothesis import example, given
from hypothesis import strategies as st
from hypothesis.extra import numpy as hnp

from pyntpot.ink.effect_distance import contour_distance

from support.contour_reference import reference_contour_distance
from support.properties import UNTIMED

UNIT32 = st.floats(0, 1, width=32)
THRESHOLD = st.floats(0.01, 1)

#: Radii from none to wider than the arrays here, whole and fractional.
RADIUS = st.floats(0, 14, allow_nan=False, allow_infinity=False)

#: Mask values that put a crossing on a pixel centre or a whole pixel away, where a distance
#: can come out as a zero of either sign, with the plain fractions between.
STEPPED = st.sampled_from([0.0, 0.25, 0.5, 0.75, 1.0])


def _bits(a: np.ndarray) -> np.ndarray:
    """The float32 array as its raw 32-bit words."""
    return a.view(np.uint32)


@st.composite
def marks(draw: st.DrawFn) -> np.ndarray:
    """An empty float32 mask with up to eight marked pixels: few pixels beside a contour."""
    h, w = draw(st.integers(1, 48)), draw(st.integers(1, 48))
    mask = np.zeros((h, w), np.float32)
    count = draw(st.integers(0, 8))
    for _ in range(count):
        y, x = draw(st.integers(0, h - 1)), draw(st.integers(0, w - 1))
        mask[y, x] = draw(STEPPED | UNIT32)
    return mask


@st.composite
def patches(draw: st.DrawFn) -> np.ndarray:
    """A float32 mask of up to three noisy patches: many pixels beside a contour, many far from one."""
    h, w = draw(st.integers(8, 32)), draw(st.integers(8, 32))
    mask = np.zeros((h, w), np.float32)
    for _ in range(draw(st.integers(1, 3))):
        noise = draw(hnp.arrays(np.float32, (8, 8), elements=STEPPED | UNIT32))
        y, x = draw(st.integers(0, h - 8)), draw(st.integers(0, w - 8))
        mask[y : y + 8, x : x + 8] = noise
    return mask


def _corner_marks() -> np.ndarray:
    """A 30 by 30 mask with a mark in two opposite corners and one off centre."""
    mask = np.zeros((30, 30), np.float32)
    mask[0, 0] = mask[29, 29] = 1.0
    mask[12, 17] = 0.75
    return mask


def _tall_bar() -> np.ndarray:
    """A 150 by 12 mask with a one-pixel bar down it, a quarter of its pixels beside the contour."""
    mask = np.zeros((150, 12), np.float32)
    mask[:, 3] = 1.0
    return mask


class TestAgainstThePlainSearch:
    """The distance is the plain search's, to the last bit and the sign of a zero."""

    @UNTIMED
    @given(mask=marks(), tau=THRESHOLD | STEPPED.filter(lambda v: v > 0), radius=RADIUS)
    @example(mask=_corner_marks(), tau=0.5, radius=12.5)
    @example(mask=_corner_marks(), tau=0.75, radius=40.0)
    def test_a_mask_of_a_few_marks_agrees_bit_for_bit(
        self, mask: np.ndarray, tau: float, radius: float
    ) -> None:
        """A sparse mask's distance equals the plain search's in every bit, at any threshold and radius."""
        d = contour_distance(mask, threshold=tau, radius=radius)
        expected = reference_contour_distance(mask, threshold=tau, radius=radius)
        assert d.dtype == np.float32
        assert np.array_equal(_bits(d), _bits(expected))

    @UNTIMED
    @given(
        mask=hnp.arrays(
            np.float32,
            st.tuples(st.integers(1, 24), st.integers(1, 24)),
            elements=UNIT32 | STEPPED,
        ),
        tau=THRESHOLD | STEPPED.filter(lambda v: v > 0),
        radius=RADIUS,
    )
    def test_a_mask_of_noise_agrees_bit_for_bit(
        self, mask: np.ndarray, tau: float, radius: float
    ) -> None:
        """A dense mask's distance equals the plain search's in every bit, at any threshold and radius."""
        d = contour_distance(mask, threshold=tau, radius=radius)
        expected = reference_contour_distance(mask, threshold=tau, radius=radius)
        assert d.dtype == np.float32
        assert np.array_equal(_bits(d), _bits(expected))

    @UNTIMED
    @given(mask=patches(), tau=THRESHOLD | STEPPED.filter(lambda v: v > 0), radius=RADIUS)
    @example(mask=_tall_bar(), tau=0.3, radius=6.0)
    def test_patches_on_open_ground_agree_bit_for_bit(
        self, mask: np.ndarray, tau: float, radius: float
    ) -> None:
        """Pixels far from a dense patch have the plain search's distance in every bit."""
        d = contour_distance(mask, threshold=tau, radius=radius)
        expected = reference_contour_distance(mask, threshold=tau, radius=radius)
        assert np.array_equal(_bits(d), _bits(expected))
