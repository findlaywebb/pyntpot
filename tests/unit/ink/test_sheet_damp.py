"""Tests for `Sheet.damp`: how wet the sheet is, apart from how strong a wash is."""

import numpy as np
import pytest

from pyntpot.ink import Sheet, WashOptions, wash
from pyntpot.ink.washing import soften

#: A wash with a plain edge, so that all its softness is the sheet's.
_PLAIN = WashOptions(wobble=0.0, dry=0.0)


def _sheet(damp: float) -> Sheet:
    """A sheet as wet as asked."""
    return Sheet(w=300, h=200, gran_px=4, seed=6, damp=damp)


def _slab(damp: float) -> np.ndarray:
    """A wash over the right two thirds of the sheet."""
    cover = np.zeros((200, 300), np.float32)
    cover[:, 100:] = 1.0
    return wash(cover, _sheet(damp), body=0.5, pool=0.0, options=_PLAIN)


def _steepest(dens: np.ndarray) -> float:
    """How much of the wash comes on in one pixel, at its edge, on the mean row."""
    return float(np.diff(dens[:, 85:115], axis=1).max(axis=1).mean())


def test_a_dry_sheet_softens_nothing():
    """At 0 a density comes back as it was laid, to the bit."""
    dens = np.random.default_rng(1).random((200, 300)).astype(np.float32)
    assert np.array_equal(soften(dens, _sheet(0.0)), dens)


def test_a_dry_sheet_still_holds_a_density_to_one():
    """At 0 a density over 1 is cut to 1, as it is on a wet sheet."""
    assert soften(np.full((200, 300), 1.4, np.float32), _sheet(0.0)).max() == 1.0


def test_an_edge_is_softer_on_a_wetter_sheet():
    """From dry through the sheet as it comes to a soaked one, the edge comes on more slowly."""
    dry, usual, soaked = (_steepest(_slab(damp)) for damp in (0.0, 1.0, 3.0))
    assert dry > 1.2 * usual
    assert usual > 1.2 * soaked


def test_the_strength_of_a_wash_does_not_change():
    """The mean of a flat wash is the same on a dry, a usual and a soaked sheet."""
    cover = np.ones((200, 300), np.float32)
    means = [
        float(wash(cover, _sheet(damp), body=0.5, pool=0.0).mean()) for damp in (0.0, 1.0, 3.0)
    ]
    assert means == pytest.approx([means[1]] * 3, rel=1e-3)


def test_the_fields_do_not_change():
    """`damp` leaves the paper and its `wet` field as they were drawn."""
    dry, usual = _sheet(0.0), _sheet(1.0)
    assert np.array_equal(dry.wet, usual.wet)
    assert np.array_equal(dry.paper, usual.paper)


@pytest.mark.parametrize("damp", [-0.1, np.nan, np.inf], ids=["negative", "nan", "infinite"])
def test_a_damp_that_means_nothing_is_refused(damp):
    """A wetness under 0 or not finite is refused by name."""
    with pytest.raises(ValueError, match="damp is 0 or more"):
        _sheet(damp)
