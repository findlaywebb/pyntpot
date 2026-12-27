"""Tests for the noise fields: the laid fibre has a direction."""

import numpy as np
import pytest

from pyntpot.ink.noise import fbm, fbm_aniso, ranked


def test_the_fibre_field_lies_along_one_axis():
    """Cold press has a direction: a fibre is about three times longer than wide."""
    rng = np.random.default_rng(1)
    iso = fbm(200, 300, 4.2, 3, np.random.default_rng(1))
    laid = fbm_aniso((200, 300), 4.2, 3, rng, 3.0, 0.42)

    def ratio(f: np.ndarray) -> float:
        return float(np.abs(np.diff(f, axis=0)).mean() / np.abs(np.diff(f, axis=1)).mean())

    assert ratio(iso) == pytest.approx(1.0, abs=0.06)
    assert ratio(laid) > 1.4


class TestRanked:
    """`ranked` evens a field out, so a threshold on it takes the share it names."""

    @pytest.mark.parametrize("power", [0.3, 1.0, 5.0], ids=["high", "even", "low"])
    def test_a_threshold_takes_its_own_share(self, power: float):
        """However a field's values are spread, a quarter of them rank under a quarter."""
        field = np.random.default_rng(2).random((120, 90)) ** power
        rank = ranked(field)
        for share in (0.1, 0.25, 0.8):
            assert (rank < share).mean() == pytest.approx(share, abs=0.004)

    def test_the_order_is_kept(self):
        """What lay higher ranks higher, from 0 at the lowest to 1 at the highest."""
        field = np.random.default_rng(3).normal(size=500)
        rank = ranked(field)[np.argsort(field)]
        assert (np.diff(rank) >= 0).all()
        assert rank[0] == 0
        assert rank[-1] == 1
