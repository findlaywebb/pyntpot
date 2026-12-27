"""The ink painter's strokes in `ink_strokes_kit.py` and `ink_plants_kit.py` go where they are told, and no two are twins."""

import math

import numpy as np
import pytest

from pyntpot.ink import BrushStroke, Sheet, lay_strokes

from support.examples import load_script
from support.pictures import PICTURES_DIR

KIT = load_script(PICTURES_DIR / "ink_strokes_kit.py", "kit") | load_script(
    PICTURES_DIR / "ink_plants_kit.py", "kit"
)

#: How each is called for a thing that begins at a place, by its name.
CALLS = {
    "bamboo_stem": lambda x, y, **k: (
        [(x, y), (x + 4, y - 160), (x, y - 330)],
        {"width_px": 40, **k},
    ),
    "bamboo_node": lambda x, y, **k: ((x, y), (x, y - 100), {"width_px": 60, **k}),
    "bamboo_leaf": lambda x, y, **k: (
        (x, y),
        (x + 90, y + 60),
        {"width_px": 20, "bend": 0.05, **k},
    ),
    "bamboo_branch": lambda x, y, **k: (
        [(x, y), (x + 50, y - 30), (x + 80, y - 80)],
        {"width_px": 8, **k},
    ),
    "orchid_leaf": lambda x, y, **k: (
        [(x, y), (x + 40, y - 90), (x + 150, y - 110)],
        {"width_px": 16, **k},
    ),
    "plum_branch": lambda x, y, **k: (
        [(x, y), (x + 60, y - 70), (x + 150, y - 80)],
        {"width_px": 30, **k},
    ),
    "plum_petal": lambda x, y, **k: ((x, y), (x + 5, y - 50), {"width_px": 4, **k}),
    "pine_needles": lambda x, y, **k: ((x, y), (x, y - 80), {"count": 15, "width_px": 4, **k}),
    "axe_cut": lambda x, y, **k: ((x, y), (x + 70, y + 70), {"width_px": 40, **k}),
    "hemp_fibre": lambda x, y, **k: (
        [(x, y), (x + 10, y + 70), (x, y + 150)],
        {"width_px": 8, **k},
    ),
    "raindrops": lambda x, y, **k: ([(x, y), (x + 40, y + 5)], (-0.3, 1.0), {"size_px": 24, **k}),
    "moss_dots": lambda x, y, **k: ([(x, y), (x + 40, y + 5)], {"size_px": 20, **k}),
    "water_line": lambda x, y, **k: (
        [(x, y), (x + 300, y)],
        {"rise_px": 14, "length_px": 60, "width_px": 4, **k},
    ),
}


def strokes_of(
    name: str, x: float, y: float, *, tone: float = 0.8, seed: int = 0
) -> list[BrushStroke]:
    """The strokes of one thing that begins at a place."""
    *places, named = CALLS[name](x, y, tone=tone, seed=seed)
    strokes = KIT[name](*places, **named)
    return [stroke for stroke in strokes if isinstance(stroke, BrushStroke)]


def shapes(strokes: list[BrushStroke], x: float, y: float) -> list[np.ndarray]:
    """Where each stroke goes and how it is pressed, measured from the place it began."""
    return [
        np.concatenate([(np.asarray(s.points) - (x, y)).ravel(), np.ravel(s.press)])
        for s in strokes
    ]


def alike(some: list[np.ndarray], others: list[np.ndarray]) -> bool:
    """Whether two things are made of the same strokes."""
    return len(some) == len(others) and all(
        a.shape == b.shape and np.allclose(a, b) for a, b in zip(some, others, strict=True)
    )


@pytest.mark.parametrize("name", CALLS, ids=CALLS)
class TestEveryStroke:
    """What holds for each of the thirteen."""

    def test_it_is_drawn_again_as_it_was(self, name):
        """The same call twice gives the same strokes, seeds and all."""
        once, again = strokes_of(name, 200, 400), strokes_of(name, 200, 400)
        assert alike(shapes(once, 0, 0), shapes(again, 0, 0))
        assert [s.seed for s in once] == [s.seed for s in again]
        assert [s.dip for s in once] == [s.dip for s in again]

    def test_no_two_are_twins(self, name):
        """The same thing in another place, or from another seed, has strokes of its own."""
        here = shapes(strokes_of(name, 200, 400), 200, 400)
        assert not alike(here, shapes(strokes_of(name, 700, 400), 700, 400))
        there = strokes_of(name, 700, 400)
        assert {s.seed for s in strokes_of(name, 200, 400)}.isdisjoint(s.seed for s in there)
        other = strokes_of(name, 200, 400, seed=1)
        assert {s.seed for s in strokes_of(name, 200, 400)}.isdisjoint(s.seed for s in other)

    def test_it_is_where_it_was_told(self, name):
        """Its first stroke passes within a brush's width or so of the first place, a node's by its middle."""
        first = strokes_of(name, 200, 400)[0]
        away = np.hypot(*(np.asarray(first.points) - (200, 400)).T)
        assert away.min() < 0.5 * max(first.tuft.width_px, 12)

    def test_it_is_as_dark_as_its_tone(self, name):
        """Its ink is within a third of the tone it was given, and never more than full strength."""
        for tone in (0.3, 1.0):
            inks = np.array([s.dip.ink for s in strokes_of(name, 200, 400, tone=tone)])
            assert (np.abs(inks - tone) <= tone / 3).all()

    def test_it_leaves_a_mark(self, name):
        """Laid on a sheet at half the size, it leaves ink."""
        sheet = Sheet(w=280, h=280, gran_px=3, seed=2, scale=0.5)
        strokes = KIT["to_scale"](strokes_of(name, 160, 400, tone=0.5), sheet)
        laid = lay_strokes(np.zeros((280, 280), np.float32), strokes, sheet)
        assert laid.sum() > 20


class TestBamboo:
    """A stem, its nodes and its leaves."""

    def test_a_stem_stops_short_of_its_joints(self):
        """There is one stroke a segment, and bare paper left at each joint for the node."""
        stem = strokes_of("bamboo_stem", 200, 400)
        assert len(stem) == 2
        gap = math.dist(np.asarray(stem[0].points)[-1], np.asarray(stem[1].points)[0])
        assert 20 < gap < 40

    def test_some_nodes_have_lost_a_tick_and_none_both(self):
        """Of two hundred, one in five or so has two strokes, and the rest have three."""
        counts = [len(strokes_of("bamboo_node", 10 * i, 400)) for i in range(200)]
        assert set(counts) == {2, 3}
        assert 20 <= counts.count(2) <= 60

    def test_a_leaf_ends_at_its_tip_and_bows_to_the_right(self):
        """It runs from base to tip, and `bend` puts its middle that share of its length aside."""
        leaf = KIT["bamboo_leaf"]((0, 0), (100, 0), width_px=20, tone=0.9, bend=0.1)[0]
        assert np.asarray(leaf.points)[[0, 2, 4]] == pytest.approx(
            np.array([[0, 0], [50, 10], [100, 0]]), abs=1e-9
        )


def test_a_bough_narrows_and_its_turns_are_angles():
    """Each stroke of a plum bough begins where the last ended, tucked in, and is finer."""
    way = [(0, 0), (80, -60), (170, -60), (230, -140)]
    bough = KIT["plum_branch"](way, width_px=30, tone=0.8)
    assert [np.asarray(s.points)[0].tolist() for s in bough] == [list(p) for p in way[:-1]]
    assert [s.hidden for s in bough] == [(False, True), (True, True), (True, False)]
    assert [s.tuft.width_px for s in bough] == pytest.approx([30, 20.1, 10.2])


def test_a_tuft_of_pine_has_the_needles_asked_for_about_its_middle():
    """Fifteen needles fan to both sides of the way they were pointed, none longer than it and a bit."""
    needles = strokes_of("pine_needles", 200, 400)
    ways = np.array([np.asarray(s.points)[-1] - np.asarray(s.points)[0] for s in needles])
    angles = np.arctan2(ways[:, 0], -ways[:, 1])
    assert len(needles) == 15
    assert abs(np.median(angles)) < 0.2
    assert np.ptp(angles) > 2
    assert np.hypot(*ways.T).max() < 80 * 1.06 + 1


def test_an_axe_cut_is_firm_on_the_left_of_its_way():
    """Cut downwards, the half of it to the left of travel holds more ink than the half to the right."""
    sheet = Sheet(w=160, h=200, gran_px=3, seed=2)
    laid = np.zeros((200, 160), np.float32)
    for seed in range(6):
        cut = KIT["axe_cut"]((80, 30), (80, 150), width_px=60, tone=0.6, seed=seed)
        laid += lay_strokes(np.zeros((200, 160), np.float32), cut, sheet)
    across = laid[60:110].sum(axis=0)
    spread = np.flatnonzero(across > 0)
    middle = (spread[0] + spread[-1]) // 2
    assert across[middle:].sum() > 1.15 * across[:middle].sum()


def test_a_water_line_crests_above_the_way_it_runs():
    """Drawn from left to right it never dips under its line, and is pressed hardest at its crests."""
    line = strokes_of("water_line", 200, 400)[0]
    heights = 400 - np.asarray(line.points)[:, 1]
    press = np.asarray(line.press)[:, 1]
    assert heights.min() == pytest.approx(0, abs=1e-9)
    assert 14 * 0.7 <= heights.max() <= 14 * 1.2
    assert (heights > 1).sum() == 5
    assert press[heights > 1].min() > press[heights < 1].max()
