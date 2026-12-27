"""Tests for water moving over paper and drying, on the solver's own grid."""

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from pyntpot.ink import pigment
from pyntpot.ink.noise import ranked
from pyntpot.ink.paper_kinds import PAPER_KINDS, relief
from pyntpot.ink.pigment_behaviour import behaviour
from pyntpot.ink.wet_boxes import wet_boxes
from pyntpot.ink.wet_burst import burst
from pyntpot.ink.wet_film import Film, Ground, Load
from pyntpot.ink.wet_flow import STEPS, flow

F32 = np.float32
LEVEL = (0.0, 0.0)


def _film(kind: str = "cold", *, side: int = 40, seed: int = 1) -> Film:
    """A dry film `side` cells square."""
    height = ranked(relief(kind, (side * 3, side * 3), seed)).astype(F32)
    return Film(Ground(height, PAPER_KINDS[kind], seed))


def _load(film: Film, name: str) -> Load:
    """A pigment's load on a film."""
    return film.load(pigment(name), behaviour(name))


def _total(film: Film) -> float:
    """All the pigment there is, afloat and put down."""
    return sum(float(f.sum(dtype=np.float64)) for load in film.loads.values() for f in load.fields)


@settings(max_examples=12, deadline=None)
@given(
    kind=st.sampled_from(["cold", "washi", "xuan"]),
    seed=st.integers(0, 1000),
    fall=st.tuples(st.floats(-0.5, 0.5), st.floats(-0.5, 0.5)),
)
def test_no_pigment_is_made_or_lost(kind, seed, fall):
    """Whatever lies on whatever paper at whatever tilt, the total holds and nothing goes under 0."""
    film = _film(kind, side=24, seed=seed)
    rng = np.random.default_rng(seed)
    film.water[:] = np.clip(rng.normal(0.6, 1.0, (24, 24)), 0, 6)
    for name in ("ultramarine", "paynes_grey"):
        _load(film, name).afloat[:] = rng.random((24, 24)) * (film.water > 0)
    before = _total(film)
    flow(film, STEPS, fall)
    assert _total(film) == pytest.approx(before, rel=1e-3)
    fields = [film.water, film.damp, *(f for load in film.loads.values() for f in load.fields)]
    for field in fields:
        assert np.isfinite(field).all()
        assert field.min() >= -1e-6


def test_water_only_leaves():
    """No step adds water, and in time there is none."""
    film = _film()
    film.water[10:30, 10:30] = 1
    amounts = []
    while film.water.any():
        flow(film, 20, LEVEL)
        amounts.append(float(film.water.sum()))
    assert amounts == sorted(amounts, reverse=True)
    assert STEPS * 0.5 < 20 * len(amounts) < STEPS * 2


@pytest.mark.parametrize("kind", sorted(PAPER_KINDS))
def test_a_level_film_lies_still(kind):
    """Water on any paper stays smooth from cell to cell as it runs: no step overshoots."""
    film = _film(kind)
    film.water[4:36, 4:36] = 1.2
    for _ in range(4):
        flow(film, 5, LEVEL)
        inner = film.water[8:32, 8:32]
        beside = (inner[:-2, 1:-1] + inner[2:, 1:-1] + inner[1:-1, :-2] + inner[1:-1, 2:]) / 4
        assert np.abs(inner[1:-1, 1:-1] - beside).mean() < 0.01


def test_dry_sized_paper_holds_a_film_back():
    """A shallow pool stays in the cells it was laid on; a deep one runs over its edge."""
    shallow, deep = _film(), _film()
    shallow.water[12:28, 12:28], deep.water[12:28, 12:28] = 0.25, 5
    for film in (shallow, deep):
        flow(film, STEPS // 4, LEVEL)
    outside = np.ones((40, 40), bool)
    outside[12:28, 12:28] = False
    assert not shallow.wetted[outside].max() > 0.02
    assert deep.wetted[outside].max() > 0.2


def test_raw_paper_drinks():
    """On raw paper the same shallow pool runs out into the sheet."""
    film = _film("xuan")
    film.water[12:28, 12:28] = 0.8
    flow(film, STEPS // 2, LEVEL)
    assert (film.wetted > 0.02).sum() > 1.5 * 16 * 16


def test_water_runs_down_a_tilted_board():
    """Tilted down and to the right, the middle of the water moves down and to the right."""
    film = _film()
    film.water[14:26, 14:26] = 1.5
    flow(film, STEPS // 3, (0.3, 0.3))
    rows, columns = np.indices(film.water.shape)
    for places in (rows, columns):
        assert (places * film.water).sum() / film.water.sum() > 20.0


def test_paper_dries_after_the_water_has_gone():
    """Damp falls over the whole sheet, wet or not, so a later wash meets dry paper."""
    film = _film()
    film.water[10:30, 10:30] = 0.6
    flow(film, STEPS, LEVEL)
    left = film.damp.max()
    flow(film, STEPS * 2, LEVEL)
    assert left > 0.2
    assert film.damp.max() == 0


def test_a_film_all_but_dry_is_shut_to_a_shallow_pool():
    """A shallow pool runs into a film that stands beside it, and not into one that has all but gone."""

    def carried_into(depth: float) -> float:
        film = _film()
        film.water[10:30, 10:20], film.water[10:30, 20:30] = 0.3, depth
        load = _load(film, "indigo")
        load.afloat[10:30, 10:20] = 0.1
        flow(film, 4, LEVEL)
        return sum(float(part[10:30, 20:30].sum()) for part in load.fields)

    assert carried_into(0.04) < 0.2 * carried_into(0.2)


def test_two_far_pools_do_not_feel_each_other():
    """A pool dries to the same thing, to the bit, with another across the sheet and without it."""
    alone, both = _film(side=80), _film(side=80)
    for film in (alone, both):
        film.water[8:24, 8:24] = 1
        _load(film, "indigo").afloat[8:24, 8:24] = 0.4
    both.water[50:70, 52:72] = 2
    _load(both, "indigo").afloat[50:70, 52:72] = 0.4
    for film in (alone, both):
        flow(film, STEPS * 2, LEVEL)
    one, two = (_load(film, "indigo") for film in (alone, both))
    assert np.array_equal(one.stranded[:36, :36], two.stranded[:36, :36])
    assert np.array_equal(one.settled[:36, :36], two.settled[:36, :36])


def test_waits_add_up():
    """Eight steps at once are two lots of four."""
    once, twice = _film(), _film()
    for film in (once, twice):
        film.water[10:30, 10:30] = 1
    flow(once, 8, LEVEL)
    flow(twice, 4, LEVEL)
    flow(twice, 4, LEVEL)
    assert np.array_equal(once.water, twice.water)


def test_a_box_holds_each_wet_part():
    """Two far parts have a box each, and every wet cell is in one of them alone."""
    wet = np.zeros((90, 120), bool)
    wet[5:20, 10:30] = wet[60:80, 12:40] = wet[62:70, 90:110] = True
    held = np.zeros(wet.shape, int)
    boxes = list(wet_boxes(wet))
    for box in boxes:
        held[box] += 1
    assert len(boxes) == 3
    assert held.max() == 1
    assert held[wet].min() == 1


def test_a_burst_moves_only_where_it_is_wet():
    """New colour is drawn out through the wet half and stays put in the dry one, none of it lost."""
    ground = _film(side=60).ground
    laid = np.zeros((60, 60), F32)
    laid[20:40, 10:50] = 0.5
    wet = np.zeros((60, 60), F32)
    wet[:, 30:] = 1
    held = burst(laid, wet, ground.stir, 0.5)
    assert held.sum() == pytest.approx(laid.sum(), rel=1e-4)
    assert held.min() >= 0
    assert (held[:, 34:][laid[:, 34:] == 0] > 0.1).sum() > 40
    outside = laid[:, :26] == 0
    assert held[:, :26][outside].max() < 1e-6


def test_a_pigment_that_spreads_readily_is_drawn_out_further():
    """The rating for diffusion is how far a drop's colour is carried."""
    ground = _film(side=60).ground
    laid = np.zeros((60, 60), F32)
    laid[24:36, 24:36] = 0.5
    wet = np.ones((60, 60), F32)
    reached = [
        float((burst(laid, wet, ground.stir, rating)[laid == 0]).sum())
        for rating in (0.0, 0.5, 1.0)
    ]
    assert reached == sorted(reached)
    assert reached[2] > 1.5 * reached[0]
