"""The ink painter's strokes in the three `ink_*_kit.py` go where they are told, and no two are twins."""

import itertools
import math

import numpy as np
import pytest

from pyntpot.ink import BrushStroke, Sheet, lay_strokes

from support.examples import load_script
from support.pictures import PICTURES_DIR

KIT = (
    load_script(PICTURES_DIR / "ink_strokes_kit.py", "kit")
    | load_script(PICTURES_DIR / "ink_plants_kit.py", "kit")
    | load_script(PICTURES_DIR / "ink_plum_kit.py", "kit")
)
VIEWS = ("front", "side", "back", "bud")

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
    "plum_flower": lambda x, y, **k: ((x, y), (x + 5, y - 50), {"size_px": 90, **k}),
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
    "water_lines": lambda x, y, **k: (
        (x, y, x + 300, y + 120),
        {"rise_px": 10, "width_px": 4, "gap_px": 20, **k},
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
    """What holds for each of the fourteen."""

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


@pytest.mark.parametrize(
    "name",
    # A flower is set about its place and water is spread over a box: each has a test of its own.
    [name for name in CALLS if name not in ("plum_flower", "water_lines")],
)
def test_a_stroke_is_where_it_was_told(name):
    """Its first stroke passes within a brush's width or so of the first place, a node's by its middle."""
    first = strokes_of(name, 200, 400)[0]
    away = np.hypot(*(np.asarray(first.points) - (200, 400)).T)
    assert away.min() < 0.5 * max(first.tuft.width_px, 12)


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


class TestWater:
    """A line of ripples, and lines gathered into swells."""

    def test_a_line_crests_above_the_way_it_runs(self):
        """Drawn from left to right, each stroke is pressed hardest at its crests and is highest there."""
        for stroke in strokes_of("water_line", 200, 400):
            heights = 400 - np.asarray(stroke.points)[:, 1]
            press = np.asarray(stroke.press)[:, 1]
            assert heights[1::2].min() > heights[::2].max()
            assert press[1::2].min() > press[::2].max()
            assert np.ptp(heights) <= 14 * 1.3 * 1.1

    def test_a_line_lifts_and_doubles_back_and_stays_within_its_ends(self):
        """Over fifty lines, some strokes begin past where the last left and some behind it."""
        steps = []
        for seed in range(50):
            across = [
                np.asarray(s.points)[:, 0] for s in strokes_of("water_line", 200, 400, seed=seed)
            ]
            assert min(x.min() for x in across) >= 200 - 1e-6
            assert max(x.max() for x in across) <= 500 + 1e-6
            steps += [after[0] - before[-1] for before, after in itertools.pairwise(across)]
        assert sum(step > 0 for step in steps) > 0.3 * len(steps)
        assert sum(step < 0 for step in steps) > 0.1 * len(steps)

    def test_a_line_shorter_than_a_ripple_is_still_drawn(self):
        """Ten pixels of water take one stroke of one crest."""
        line = KIT["water_line"]([(0, 0), (10, 0)], rise_px=5, length_px=60, width_px=3, tone=0.8)
        assert [np.asarray(s.points).shape for s in line] == [(3, 2)]

    def test_lines_fill_the_box_they_are_given(self):
        """Over ten boxes none runs past either side, and they start at the top and reach the foot."""
        for seed in range(10):
            water = KIT["water_lines"](
                (100, 50, 500, 650), rise_px=8, width_px=4, gap_px=20, tone=0.8, seed=seed
            )
            points = np.concatenate([np.asarray(s.points) for s in water])
            assert points[:, 0].min() >= 100 - 1e-6
            assert points[:, 0].max() <= 500 + 1e-6
            assert abs(points[:, 1].min() - 50) < 60
            assert abs(points[:, 1].max() - 650) < 150

    def test_lines_are_gathered_with_bare_paper_between(self):
        """Down a tall box the widest gaps between lines are over twice the middling one."""
        water = KIT["water_lines"](
            (0, 0, 400, 900), rise_px=8, width_px=4, gap_px=20, tone=0.8, seed=2
        )
        rows = np.unique(np.round([np.asarray(s.points)[:, 1].mean() / 8 for s in water])) * 8
        gaps = np.diff(rows)
        assert np.max(gaps) > 2 * np.median(gaps)


class TestPlumFlower:
    """A flower open, from the side, from behind, and in bud."""

    @staticmethod
    def _flower(view: str, x: float = 0.0, seed: int = 0) -> list[BrushStroke]:
        """A flower a hundred across that opens upwards."""
        flower = KIT["plum_flower"]((x, 0), (x, -50), size_px=100, tone=0.7, view=view, seed=seed)
        return [stroke for stroke in flower if isinstance(stroke, BrushStroke)]

    @staticmethod
    def _reach(strokes: list[BrushStroke]) -> np.ndarray:
        """How far the strokes go to the left, up, to the right and down of the flower's place."""
        points = np.concatenate([np.asarray(s.points) for s in strokes])
        return np.array(
            [-points[:, 0].min(), -points[:, 1].min(), points[:, 0].max(), points[:, 1].max()]
        )

    @pytest.mark.parametrize("view", VIEWS, ids=VIEWS)
    def test_no_two_are_alike(self, view):
        """Twelve flowers seen the same way are twelve sets of strokes."""
        flowers = [shapes(self._flower(view, seed=seed), 0, 0) for seed in range(12)]
        assert not any(alike(a, b) for a, b in itertools.combinations(flowers, 2))

    def test_a_flower_is_as_wide_as_asked_and_a_bud_a_third_of_it(self):
        """The middling width of twenty, from left to right, is near the size and near a third of it."""
        wide = {
            view: np.median(
                [self._reach(self._flower(view, seed=seed))[[0, 2]].sum() for seed in range(20)]
            )
            for view in ("front", "bud")
        }
        assert 85 < wide["front"] < 125
        assert 25 < wide["bud"] < 45

    def test_a_flower_from_the_side_is_all_ahead_of_its_stalk(self):
        """It rises from where the stalk ends, and hardly anything of it lies behind."""
        for seed in range(20):
            _, up, _, down = self._reach(self._flower("side", seed=seed))
            assert up > 2.5 * down

    @pytest.mark.parametrize("view", VIEWS, ids=VIEWS)
    def test_it_is_set_where_its_stalk_ends(self, view):
        """Some stroke of each of twenty passes within a tenth of its size of the place it was given."""
        for seed in range(20):
            flower = self._flower(view, x=300, seed=seed)
            points = np.concatenate([np.asarray(s.points) for s in flower])
            assert np.hypot(*(points - (300, 0)).T).min() < 10

    def test_a_flower_from_behind_hides_its_stamens(self):
        """Its dark marks are the calyx's five alone."""
        darkest = max(s.dip.ink for s in self._flower("front"))
        behind = [s for s in self._flower("back") if s.dip.ink > 0.99 * darkest]
        assert len(behind) == 5

    def test_a_petal_stops_where_a_nearer_one_covers_it(self):
        """No place on a line drawn first lies well inside a square set before it."""
        square = np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], float)
        places = np.array([[0, 0, 0], [0.9, -0.9, 0], [1.2, 0, 0], [0, -3, 0]], float)
        assert KIT["_covered"](places, [square]).tolist() == [True, True, False, False]
        assert not KIT["_covered"](places, []).any()
