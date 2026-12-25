"""Properties of the tip's running sums: the same bits as the plain sums, and ends that hold."""

import numpy as np
import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from pyntpot.ink.tip import _ROW_SUM_MIN_SAMPLES, smooth_path, tip_band

from support.properties import UNTIMED
from support.tip_reference import reference_smooth_path, reference_tip_band

SEEDS = st.integers(0, 2**32 - 1)
#: Samples along a stroke, either side of the length from which the sums go down the rows.
LENGTHS = st.integers(1, 2 * _ROW_SUM_MIN_SAMPLES)
SIGMAS = st.floats(0.0, 40.0, allow_nan=False)
#: The magnitude of the values: a float32 sum rounds differently at each.
SCALES = st.sampled_from((1e-6, 1.0, 1e4))


def _bits(a: np.ndarray) -> np.ndarray:
    """The array's float32 bit patterns, so that 0 and -0 differ."""
    assert a.dtype == np.float32
    return np.ascontiguousarray(a).view(np.int32)


def _weights(shape: tuple[int, int], scale: float, seed: int) -> np.ndarray:
    """Signed weights of `shape`, about a third of them 0 or -0, as dropped bristles are."""
    rng = np.random.default_rng(seed)
    w = rng.normal(size=shape) * scale
    w[rng.random(shape) < 0.2] = 0.0
    w[rng.random(shape) < 0.15] = -0.0
    return w.astype(np.float32)


class TestTipBand:
    """The weights smoothed across the tip."""

    @UNTIMED
    @given(n=LENGTHS, m=st.integers(1, 90), sigma=SIGMAS, scale=SCALES, seed=SEEDS)
    @example(n=_ROW_SUM_MIN_SAMPLES - 1, m=30, sigma=2.0, scale=1.0, seed=0)
    @example(n=_ROW_SUM_MIN_SAMPLES, m=30, sigma=2.0, scale=1.0, seed=0)
    @example(n=10, m=3, sigma=2.0, scale=1.0, seed=0)
    def test_it_agrees_with_the_plain_sums_bit_for_bit(
        self, n: int, m: int, sigma: float, scale: float, seed: int
    ) -> None:
        """At any length, tip and smoothing the weights equal the plain sums' in every bit."""
        w = _weights((n, m), scale, seed)
        before = w.copy()
        out = tip_band(w, sigma)
        assert np.array_equal(_bits(out), _bits(reference_tip_band(before, sigma)))
        assert np.array_equal(_bits(w), _bits(before))

    @pytest.mark.parametrize(
        "n", [_ROW_SUM_MIN_SAMPLES - 1, _ROW_SUM_MIN_SAMPLES], ids=["short", "long"]
    )
    def test_negative_zeros_keep_their_sign(self, n: int) -> None:
        """A tip of nothing but -0 smooths to the plain sums' own zeros, sign included."""
        w = np.full((n, 9), -0.0, np.float32)
        assert np.array_equal(_bits(tip_band(w, 2.0)), _bits(reference_tip_band(w, 2.0)))

    @pytest.mark.parametrize(
        "n", [_ROW_SUM_MIN_SAMPLES - 1, _ROW_SUM_MIN_SAMPLES], ids=["short", "long"]
    )
    def test_the_weights_stay_in_row_order(self, n: int) -> None:
        """The result is C-contiguous, so a mean or a spread taken of it later adds in the same order."""
        out = tip_band(_weights((n, 30), 1.0, 4), 2.0)
        assert out.flags.c_contiguous


class TestSmoothPath:
    """The path rounded to the brush's width."""

    @UNTIMED
    @given(
        n=st.integers(3, 600),
        radius=st.floats(0.0, 60.0, allow_nan=False),
        step=st.floats(0.05, 2.0, allow_nan=False),
        seed=SEEDS,
    )
    def test_it_agrees_with_the_plain_sums_bit_for_bit(
        self, n: int, radius: float, step: float, seed: int
    ) -> None:
        """At any length, radius and spacing the path equals the plain sums' in every bit."""
        walk = np.cumsum(np.random.default_rng(seed).normal(size=(2, n)), axis=1) + 300.0
        x, y = walk.astype(np.float32)
        want = reference_smooth_path(x.copy(), y.copy(), radius, step)
        got = smooth_path(x, y, radius, step)
        assert np.array_equal(_bits(got[0]), _bits(want[0]))
        assert np.array_equal(_bits(got[1]), _bits(want[1]))

    @UNTIMED
    @given(
        n=st.integers(3, 600),
        radius=st.floats(0.0, 60.0, allow_nan=False),
        step=st.floats(0.05, 2.0, allow_nan=False),
        seed=SEEDS,
    )
    def test_held_ends_are_the_path_s_own(
        self, n: int, radius: float, step: float, seed: int
    ) -> None:
        """At any length, radius and spacing a held path keeps its first and last point in every bit."""
        walk = np.cumsum(np.random.default_rng(seed).normal(size=(2, n)), axis=1) + 300.0
        path = walk.astype(np.float32)
        x, y = smooth_path(*path.copy(), radius, step, hold_ends=True)
        assert np.array_equal(_bits(np.array([x[[0, -1]], y[[0, -1]]])), _bits(path[:, [0, -1]]))
        assert not np.array_equal(np.array([x, y]), path)
