"""Shapes made from points, put elsewhere, and found again by name."""

import numpy as np
import pytest

from pyntpot.ink.colour import Colour
from pyntpot.ink.placing import placed
from pyntpot.ink.selecting import matches, select
from pyntpot.ink.shapes import Group, Shape

RED = Colour("#aa3322")
BLADE = Shape(lines=[[(0.0, 0.0), (8.0, 3.0), (8.0, -3.0), (0.0, 0.0)]], fill=RED, name="blade")
RIB = Shape(lines=[[(0.0, 0.0), (8.0, 0.0)]], stroke=RED, stroke_width=2.0, classes=("rib", "fine"))


class TestFromPoints:
    """Shapes a program makes."""

    def test_points_become_a_shape(self) -> None:
        """Any array of points is a line, closed when asked and not twice."""
        square = np.array([[0, 0], [9, 0], [9, 9], [0, 9]])
        shape = Shape.from_points([square, [[2, 2], [5, 2], [2, 5], [2, 2]]], closed=True, fill=RED)
        assert shape.lines[0] == [(0.0, 0.0), (9.0, 0.0), (9.0, 9.0), (0.0, 9.0), (0.0, 0.0)]
        assert len(shape.lines[1]) == 4
        assert shape.fill == RED
        assert Shape.from_points([square]).lines[0][-1] == (0.0, 9.0)

    @pytest.mark.parametrize(
        ("lines", "fault"),
        [
            ([], "one line or more"),
            ([[[1.0, 2.0]]], "two points or more"),
            ([[[1.0, 2.0, 3.0]]], r"\(n, 2\)"),
        ],
        ids=["none", "one-point", "three-numbers"],
    )
    def test_what_makes_no_shape_is_refused(
        self, lines: list[list[list[float]]], fault: str
    ) -> None:
        """No lines, a single point and points in space are each named."""
        with pytest.raises(ValueError, match=fault):
            Shape.from_points(lines)


class TestPlaced:
    """Where a copy goes and what it is."""

    def test_the_held_point_lands_where_it_is_sent(self) -> None:
        """A blade scaled by 2 and turned a quarter clockwise about its tip points up from there."""
        (blade,) = placed([BLADE], to=(100.0, 50.0), about=(8.0, 0.0), turn_deg=90.0, scale=2.0)
        assert np.allclose(blade.lines[0][0], (100.0, 34.0))
        assert np.allclose(blade.lines[0][1], (94.0, 50.0))
        assert (blade.fill, blade.name) == (RED, "blade")

    def test_with_no_place_it_turns_where_it_is(self) -> None:
        """A turn about a point leaves that point alone."""
        (rib,) = placed([RIB], about=(8.0, 0.0), turn_deg=180.0)
        assert np.allclose(rib.lines, [[(16.0, 0.0), (8.0, 0.0)]])

    def test_a_stroke_is_scaled_by_the_mean(self) -> None:
        """Twice as wide and half as tall leaves it, and a mirror image keeps its width."""
        widths = [
            placed([RIB], scale=scale)[0].stroke_width for scale in ((2.0, 0.5), 3.0, (-1.0, 1.0))
        ]
        assert widths == pytest.approx([2.0, 6.0, 2.0])

    @pytest.mark.parametrize(
        "scale", [0.0, (1.0, 0.0), float("inf")], ids=["0", "flat", "infinite"]
    )
    def test_a_scale_that_leaves_nothing_is_refused(
        self, scale: float | tuple[float, float]
    ) -> None:
        """A drawing flattened to a line or a point is not a drawing."""
        with pytest.raises(ValueError, match="the scale is not 0"):
            placed([RIB], scale=scale)

    def test_every_copy_is_a_thing_of_its_own(self) -> None:
        """Forty leaves placed as `leaf` are found as forty things, each a blade and its rib."""
        leaves = [
            shape
            for i in range(40)
            for shape in placed([BLADE, RIB], to=(10.0 * i, 0.0), group="leaf")
        ]
        things = select(leaves, ".leaf")
        assert len(things) == 40
        assert all([one.name for one in thing] == ["blade", ""] for thing in things)

    def test_groups_a_shape_had_are_told_apart_too(self) -> None:
        """A sprig of two leaves placed twice has four leaves and two sprigs, and again the same."""
        sprig = [
            *placed([BLADE, RIB], group="leaf"),
            *placed([BLADE, RIB], turn_deg=40.0, group="leaf"),
        ]
        two = [s for x in (0.0, 50.0) for s in placed(sprig, to=(x, 5.0), group="sprig")]
        assert (len(select(two, ".leaf")), len(select(two, ".sprig"))) == (4, 2)
        assert two[:4] == placed(sprig, to=(0.0, 5.0), group="sprig")


class TestSelect:
    """Finding shapes by what they are called."""

    INNER, OUTER = Group(classes=("leaf",), number=1), Group(name="tree", classes=("leaf",))

    def test_classes_ids_and_lists_of_them(self) -> None:
        """Each picks what it names, a list picks either, and a star every shape by itself."""
        drawing = [BLADE, RIB]
        assert select(drawing, ".rib") == [[RIB]]
        assert select(drawing, "#blade") == [[BLADE]]
        assert select(drawing, " #blade , .fine") == [[BLADE], [RIB]]
        assert select(drawing, "*") == [[BLADE], [RIB]]
        assert select(drawing, "#rib, .blade") == []
        assert select(drawing, lambda shape: shape.stroke_width > 1) == [[RIB]]

    def test_a_group_is_one_thing_and_the_outermost_that_matches(self) -> None:
        """A shape two groups down is found with the outer group's others where that matches too."""
        deep = Shape(lines=BLADE.lines, groups=(self.OUTER, self.INNER))
        beside = Shape(lines=RIB.lines, groups=(self.OUTER,))
        assert select([deep, RIB, beside], ".leaf") == [[deep, beside]]
        assert select([deep, beside], "*") == [[deep], [beside]]

    def test_a_shape_matches_by_its_own_name_or_a_groups(self) -> None:
        """One in a group called tree matches that id, a star and a test, and no other name."""
        shape = Shape(lines=RIB.lines, classes=("rib",), groups=(self.OUTER, self.INNER))
        picked = [matches(shape, one) for one in ("#tree", ".rib", "*", ".twig", "#leaf")]
        assert picked == [True, True, True, False, False]
        assert matches(shape, lambda one: len(one.groups) == 2)

    @pytest.mark.parametrize(
        ("selector", "fault"),
        [
            ("leaf", r"got 'leaf'; is it '\.leaf' or '#leaf'\?"),
            (".leaf .rib", "got '.leaf .rib'"),
            (".leaf,", "got ''"),
            (".", r"got '\.'"),
            ("g > path", "got 'g > path'"),
        ],
        ids=["bare", "descendant", "empty", "dot", "child"],
    )
    def test_a_selector_it_does_not_know_is_refused(self, selector: str, fault: str) -> None:
        """A bare name is told what it might be; a combinator is not taken for a name."""
        with pytest.raises(ValueError, match=fault):
            select([BLADE], selector)
        with pytest.raises(ValueError, match=fault):
            matches(BLADE, selector)
