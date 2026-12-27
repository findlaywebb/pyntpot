"""Things varied one from the next, and everything warped together."""

import dataclasses

import numpy as np
import pytest

from pyntpot.ink.colour import Colour
from pyntpot.ink.placing import placed
from pyntpot.ink.shape_moving import Variation, vary, warp
from pyntpot.ink.shapes import Shape, line_arrays

GREEN = Colour("#557744")
ALONG = np.linspace(0.0, 1.0, 41)
HALF = 14 * np.sin(np.pi * ALONG) ** 0.8
BLADE = np.concatenate([np.stack([90 * ALONG, HALF], 1), np.stack([90 * ALONG, -HALF], 1)[-2:0:-1]])
LEAF = [
    Shape.from_points([BLADE], closed=True, fill=GREEN),
    Shape.from_points([[[0, 0], [82, 0]]], stroke=GREEN, stroke_width=1.0),
]


def spread(field: str, amount: float, measure: str) -> np.ndarray:
    """What one setting does to a level leaf over many seeds, on one measure."""
    out = []
    for seed in range(150):
        base, tip, middle, high, low = vary(
            [np.array([[0.0, 0.0], [90.0, 0.0], [45.0, 0.0], [45.0, 14.0], [45.0, -14.0]])],
            Variation(**{field: amount}),
            seed=seed,
        )[0]
        way, back = tip - middle, middle - base
        out.append(
            {
                "turn": np.degrees(np.arctan2(way[1], way[0])),
                "long": np.hypot(*(tip - base)) / 90,
                "broad": np.hypot(*(high - low)) / 28,
                "bend": 2 * np.degrees(np.arctan2(np.cross([*back, 0], [*way, 0])[2], way @ back)),
                "place": middle[0] - 45,
            }[measure]
        )
    return np.array(out)


class TestVariation:
    """What each amount does, by itself."""

    @pytest.mark.parametrize(
        ("field", "amount", "measure", "middle", "deviation"),
        [
            ("turn_deg", 8.0, "turn", 0.0, 8.0),
            ("scale", 0.1, "long", 1.0, 0.1),
            ("scale", 0.1, "broad", 1.0, 0.1),
            ("stretch", 0.1, "long", 1.0, 0.1),
            ("shift_px", 5.0, "place", 0.0, 5.0),
            ("bend_deg", 20.0, "bend", 0.0, 20.0),
        ],
        ids=["turn", "scale-long", "scale-broad", "stretch", "shift", "bend"],
    )
    def test_an_amount_is_a_standard_deviation(
        self, field: str, amount: float, measure: str, middle: float, deviation: float
    ) -> None:
        """Over many seeds a leaf's place, turn, size and bend spread by what was asked for."""
        got = spread(field, amount, measure)
        assert got.mean() == pytest.approx(middle, abs=0.3 * deviation)
        assert got.std() == pytest.approx(deviation, rel=0.2)

    def test_stretching_keeps_the_area(self) -> None:
        """What a leaf gains in length it loses in breadth."""
        long, broad = spread("stretch", 0.2, "long"), spread("stretch", 0.2, "broad")
        assert long * broad == pytest.approx(1.0, abs=1e-3)
        assert long.std() > 0.1

    def test_stretching_is_along_the_longest_way_across(self) -> None:
        """A slanted slip of paper comes out a slip of paper, longer or shorter, with square corners."""
        turn = np.radians(33)
        way = np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]])
        slip = np.array([[0.0, 0.0], [80.0, 0.0], [80.0, 20.0], [0.0, 20.0], [0.0, 0.0]]) @ way
        lengths = []
        for seed in range(6):
            (out,) = vary([slip], Variation(stretch=0.2), seed=seed)
            long, broad = out[1] - out[0], out[2] - out[1]
            assert abs(long @ broad) < 0.02 * np.hypot(*long) * np.hypot(*broad)
            lengths.append(np.hypot(*long))
        assert min(lengths) < 76
        assert max(lengths) > 84

    def test_form_changes_the_outline_by_a_share_of_the_size(self) -> None:
        """At 0.03 a leaf 94 long has points about 3 pixels off, the leaf still in its place."""
        size = np.hypot(90, 28)
        off = []
        for seed in range(60):
            (blade,) = vary([BLADE], Variation(form=0.03), seed=seed)
            off.append(blade - BLADE)
        assert np.sqrt(np.mean(np.square(off))) == pytest.approx(0.03 * size, rel=0.15)

    def test_no_draw_is_far_out(self) -> None:
        """The furthest of 600 leaves is turned by 2.2 times the amount and no more."""
        turns = [np.abs(spread("turn_deg", amount, "turn")).max() for amount in (5.0, 10.0)]
        assert turns[0] <= 11.0 + 1e-9
        assert turns[1] <= 22.0 + 1e-9

    @pytest.mark.parametrize(
        ("how", "fault"),
        [
            ({"turn_deg": -1.0}, "turn_deg is a number of 0 or more"),
            ({"bend_deg": 61.0}, "bend_deg is at most 60, got 61"),
            ({"form": 0.06}, "form is at most 0.05, got 0.06"),
        ],
        ids=["negative", "bend", "form"],
    )
    def test_an_amount_it_cannot_do_is_refused(self, how: dict[str, float], fault: str) -> None:
        """A negative amount, and one that would fold a thing over itself, are named."""
        with pytest.raises(ValueError, match=fault):
            Variation(**how)


class TestVary:
    """One thing changed as a whole."""

    HOW = Variation(turn_deg=9.0, scale=0.1, stretch=0.07, bend_deg=26.0, form=0.028, shift_px=2.0)

    def test_copies_differ_and_each_midrib_stays_in_its_blade(self) -> None:
        """Thirty leaves are thirty outlines, and the rib runs up the middle of every one."""
        outlines = set()
        for i in range(30):
            leaf = placed(LEAF, to=(60 + 100 * (i % 6), 60 + 60 * (i // 6)))
            blade, rib = vary(leaf, self.HOW, seed=5)
            outlines.add(tuple(np.round(np.array(blade.lines[0]) - leaf[0].lines[0][0], 3).ravel()))
            inside = blade.mask(w=700, h=400)
            along = line_arrays(rib)[0][4:-2]
            at = np.rint(along - 0.5).astype(int)
            assert inside[at[:, 1], at[:, 0]].min() == 1.0
        assert len(outlines) == 30

    def test_a_straight_rib_bends_with_its_blade(self) -> None:
        """A midrib given as two points is given more, and bows as the leaf does."""
        _, rib = vary(LEAF, Variation(bend_deg=30.0), seed=1)
        (line,) = line_arrays(rib)
        assert len(line) > 20
        way = line[-1] - line[0]
        bow = np.abs(np.cross(np.c_[line - line[0], np.zeros(len(line))], [*way, 0])[:, 2])
        assert bow.max() / np.hypot(*way) > 2.0

    def test_points_move_as_the_shapes_beside_them_do(self) -> None:
        """A label's place at the leaf's tip goes where the tip goes, still one point."""
        blade, tip = vary([LEAF[0], np.array([[90.0, 0.0]])], self.HOW, seed=3)
        assert isinstance(blade, Shape)
        assert isinstance(tip, np.ndarray)
        assert tip.shape == (1, 2)
        assert np.hypot(*(line_arrays(blade)[0] - tip).T).min() < 1e-9
        assert np.hypot(*(tip[0] - (90, 0))) > 1.0

    def test_nothing_asked_changes_nothing(self) -> None:
        """No variation gives equal shapes, and points of the caller's own that are a copy."""
        assert vary(LEAF, Variation(), seed=4) == LEAF
        points = np.array([[1.0, 2.0]])
        (same,) = vary([points], Variation())
        assert np.array_equal(same, points)
        assert same is not points


class TestWarp:
    """Everything moved by one field."""

    def test_the_amount_is_the_root_mean_square(self) -> None:
        """Points all over a sheet move by the pixels asked for, along and across."""
        points = np.random.default_rng(3).uniform(0.0, 9000.0, (4000, 2))
        (moved,) = warp([points], by_px=5.0, cell_px=120.0, seed=2)
        assert np.sqrt(((moved - points) ** 2).mean(axis=0)) == pytest.approx([5.0, 5.0], rel=0.1)

    def test_shapes_and_points_in_one_place_move_together(self) -> None:
        """Two shapes with a corner in common, and a label's place there, still meet."""
        one = Shape.from_points([[[10, 10], [90, 60]]])
        two = dataclasses.replace(one, lines=[[(90.0, 60.0), (200.0, 40.0)]])
        a, b = warp([one, two], by_px=6.0, cell_px=100.0, seed=1)
        (label,) = warp([np.array([[90.0, 60.0]])], by_px=6.0, cell_px=100.0, seed=1)
        assert a.lines[0][-1] == b.lines[0][0] == tuple(label[0])
        assert np.hypot(*(label[0] - (90, 60))) > 1.0
        assert len(b.lines[0]) > 30

    @pytest.mark.parametrize(
        ("by", "cell", "fault"),
        [
            (7.0, 100.0, "by_px is 0 to a fifteenth of cell_px, here 6.66667, got 7.0"),
            (-1.0, 100.0, "by_px is 0 to a fifteenth"),
            (0.0, 0.0, "cell_px is a length over 0"),
        ],
        ids=["folds", "negative", "no-cell"],
    )
    def test_a_warp_that_could_fold_is_refused(self, by: float, cell: float, fault: str) -> None:
        """Past a fifteenth of a cell it says what the most is."""
        with pytest.raises(ValueError, match=fault):
            warp(LEAF, by_px=by, cell_px=cell)

    def test_none_is_none(self) -> None:
        """A warp by 0 gives the same points."""
        assert warp(LEAF, by_px=0.0, cell_px=90.0) == LEAF
