"""Tests for the hairs of a brush: which of them touch, and how a clump draws together."""

import numpy as np
import pytest

from pyntpot.ink import BrushStroke, Dip, Tuft
from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.tuft_ground import soaks
from pyntpot.ink.tuft_hairs import Hairs
from pyntpot.ink.tuft_path import hand_path

STEPS = 121


def _hairs(count: int = 40, *, seed: int = 1, tuft: Tuft | None = None, **stroke) -> Hairs:
    """The hairs of one level stroke of 120 pixels."""
    points = np.array([(0.0, 0.0), (120.0, 0.0)])
    made = BrushStroke(
        points=points, tuft=tuft or Tuft(width_px=30), dip=stroke.pop("dip", Dip()), **stroke
    )
    rngs = [keyed_rng(seed, "test")]
    return Hairs([made], hand_path([made], points[None], STEPS, rngs), count, rngs)


def test_no_hair_of_a_brush_held_off_the_paper_touches():
    """With no pressure every hair leaves before it lands."""
    lands, leaves = _hairs(press=0.0).touching()
    assert (leaves < lands).all()


def test_a_pressed_brush_lands_every_hair_within_the_stroke():
    """Each hair lands near the start, leaves near the end, and none lands or leaves outside the stroke."""
    lands, leaves = _hairs().touching()
    assert lands.min() >= 0
    assert leaves.max() <= STEPS - 1
    assert lands.max() < 10
    assert leaves.min() > STEPS - 10
    assert len(np.unique(lands)) > 1


@pytest.mark.parametrize("seed", range(4))
def test_a_clump_draws_together_about_its_own_middle(seed):
    """As a split brush lifts, its hairs move and their middle does not, a hair alone in its clump included."""
    tuft = Tuft(width_px=30, split=1.0)
    hairs = _hairs(12, seed=seed, tuft=tuft, dip=Dip(wet=0.0), press=0.3)
    across = hairs.rows(slice(0, 1)).across[0, 0]
    assert np.abs(across - hairs.place).max() > 0.01
    assert across.sum() == pytest.approx(0, abs=1e-5)


@pytest.mark.parametrize("seed", range(4))
def test_the_two_ends_of_a_stroke_are_not_ragged_alike(seed):
    """The hairs that land last are not the ones that leave first."""
    lands, leaves = _hairs(seed=seed, tuft=Tuft(width_px=60)).touching()
    assert np.corrcoef(lands[0], -leaves[0])[0, 1] < 0.8


def test_the_tone_runs_further_in_a_wetter_brush():
    """At one width a full brush needs a grid to itself to run together, and a nearly dry one does not."""
    full, dry = (
        BrushStroke(points=((0, 0), (90, 0)), tuft=Tuft(width_px=60), dip=Dip(wet=wet))
        for wet in (1.0, 0.1)
    )
    assert soaks(full, 2.0)
    assert not soaks(dry, 2.0)
