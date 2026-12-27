"""A drawing drawn again: outline and colour apart, borders kept in common, all of it seeded."""

import dataclasses
from collections.abc import Sequence

import numpy as np
import pytest

from pyntpot.ink.colour import Colour
from pyntpot.ink.line_redrawing import Looseness, redraw_line
from pyntpot.ink.shape_redrawing import redraw
from pyntpot.ink.shapes import Group, Shape, line_arrays

RED, BLUE = Colour("#aa3322"), Colour("#224466")
SIZE = 260
TURN = np.linspace(0.0, 2 * np.pi, 49)


def ring(x: float, y: float, radius: float) -> np.ndarray:
    """A closed circle."""
    line = np.array([x, y]) + radius * np.stack([np.cos(TURN), np.sin(TURN)], axis=1)
    line[-1] = line[0]
    return line


def ringed(shape: Shape) -> Shape:
    """A shape whose inner lines are holes whichever way they are wound."""
    return dataclasses.replace(shape, evenodd=True)


def mosaic() -> list[Shape]:
    """A field of 16 cells cut from one grid with crooked joints, and an island in one of them."""
    side = np.linspace(30.0, 230.0, 5)
    joints = np.stack(np.meshgrid(side, side), axis=-1)
    joints[1:-1, 1:-1] += np.random.default_rng(4).normal(0.0, 7.0, (3, 3, 2))
    cells = [
        [joints[i, j], joints[i, j + 1], joints[i + 1, j + 1], joints[i + 1, j]]
        for i in range(4)
        for j in range(4)
    ]
    island = ring(*np.mean(cells[5], axis=0), 12.0)
    hole = np.concatenate([island[19:-1], island[:20]])[::-1]
    lines = [[np.array(cell)] for cell in cells]
    lines[5].append(hole)
    fills = [ringed(Shape.from_points(one, closed=True, fill=RED)) for one in lines]
    return [*fills, Shape.from_points([island], fill=BLUE)]


def covered(shapes: Sequence[Shape]) -> np.ndarray:
    """How many shapes cover each pixel of the mosaic, away from its outer edge."""
    masks = [shape.mask(w=SIZE, h=SIZE) for shape in shapes]
    return np.sum(masks, axis=0)[50:210, 50:210]


class TestParts:
    """What each part of a shape is redrawn by."""

    def test_a_filled_outline_comes_back_as_its_colour_and_then_its_line(self) -> None:
        """The two parts keep the name, the classes and the groups, and go their own ways."""
        groups = (Group(name="bush", number=3),)
        leaf = Shape(
            lines=[[(20.0, 20.0), (90.0, 20.0), (90.0, 90.0), (20.0, 20.0)]],
            fill=RED,
            stroke=BLUE,
            stroke_width=2.0,
            name="one",
            classes=("leaf",),
            groups=groups,
        )
        loose = Looseness(sway_px=2.0)
        colour, line = redraw([leaf], line=loose, colour=loose)
        assert (colour.fill, colour.stroke, colour.stroke_width) == (RED, None, 0.0)
        assert (line.fill, line.stroke, line.stroke_width) == (None, BLUE, 2.0)
        for part in (colour, line):
            assert (part.name, part.classes, part.groups) == ("one", ("leaf",), groups)
        assert colour.lines != line.lines

    def test_a_part_with_no_looseness_stays_as_it_was(self) -> None:
        """Loosening the line leaves the colour's points alone, and the other way about."""
        both = Shape.from_points([ring(60, 60, 30)], fill=RED, stroke=BLUE, stroke_width=1.0)
        colour, line = redraw([both], line=Looseness(sway_px=2.0))
        assert colour.lines == both.lines != line.lines
        colour, line = redraw([both], colour=Looseness(sway_px=2.0))
        assert colour.lines != both.lines == line.lines

    def test_with_nothing_asked_the_drawing_comes_back(self) -> None:
        """No looseness gives the same shapes, and one with nothing set the same points."""
        drawing = mosaic()
        assert redraw(drawing) == drawing
        assert redraw(drawing, line=Looseness(), colour=Looseness()) == drawing

    def test_a_shape_with_no_colour_of_its_own_is_redrawn_all_the_same(self) -> None:
        """It goes by `colour`, closed as a fill's edge is, where given, and otherwise by `line`."""
        bare = Shape.from_points([[[10, 10], [80, 10], [80, 80]]])
        (filled,) = redraw([bare], colour=Looseness(sway_px=2.0), line=Looseness(sway_px=2.0))
        assert filled.lines[0][0] == filled.lines[0][-1]
        (drawn,) = redraw([bare], line=Looseness(sway_px=2.0))
        assert (drawn.lines[0][0], drawn.lines[0][-1]) == ((10.0, 10.0), (80.0, 80.0))

    @pytest.mark.parametrize("setting", ["ends_px", "pull_px", "again"])
    def test_an_edge_of_colour_cannot_be_broken(self, setting: str) -> None:
        """What would leave a gap in a fill's edge is refused."""
        with pytest.raises(ValueError, match="edge of a fill takes no"):
            redraw(mosaic(), colour=Looseness(**{setting: 1.0}))

    def test_a_stroke_goes_as_the_line_alone_would(self) -> None:
        """`redraw` gives a stroke the pulls `redraw_line` gives its line, whatever else is drawn."""
        how = Looseness(sway_px=2.0, pull_px=60.0, ends_px=3.0)
        line = ring(120, 120, 60)
        stroke = Shape.from_points([line], stroke=BLUE, stroke_width=1.0)
        *_, drawn = redraw([*mosaic(), stroke], line=how, seed=6)
        alone = redraw_line(line, how, seed=6)
        assert len(alone) > 2
        for got, want in zip(line_arrays(drawn), alone, strict=True):
            assert np.array_equal(got, want)

    def test_strokes_can_be_redrawn_by_any_function(self) -> None:
        """It is handed a shape's lines and the seed, and what it returns is what is drawn."""
        seen = []

        def crossed(lines: Sequence[np.ndarray], seed: int) -> list[np.ndarray]:
            seen.append((len(lines), seed))
            return [lines[0][::-1], lines[0] + 5]

        cross = Shape.from_points([[[0, 0], [9, 9]], [[0, 9], [9, 0]]], stroke=RED)
        (drawn,) = redraw([cross], line=crossed, seed=11)
        assert seen == [(2, 11)]
        assert drawn.lines == [[(9.0, 9.0), (0.0, 0.0)], [(5.0, 5.0), (14.0, 14.0)]]


class TestRings:
    """What the rings of one fill keep between them."""

    def test_a_hole_keeps_its_place_in_its_outline(self) -> None:
        """A band 6 pixels wide, swayed and set down off its place by as much, stays 6 wide."""
        band = ringed(Shape.from_points([ring(130, 130, 80), ring(130, 130, 74)], fill=RED))
        for seed in range(6):
            (drawn,) = redraw([band], colour=Looseness(sway_px=4.0, shift_px=6.0), seed=seed)
            outer, inner = line_arrays(drawn)
            gaps = np.hypot(*(outer[:, None] - inner[None]).transpose(2, 0, 1)).min(axis=1)
            assert gaps.min() > 4.0
            assert gaps.max() < 8.0


class TestSharedEdges:
    """Shapes that meet, redrawn."""

    HOW = Looseness(sway_px=3.0, sway_cell_px=45.0, tremor_px=0.4, corner_px=5.0, simplify_px=0.5)

    @pytest.mark.parametrize("seed", range(4))
    def test_shapes_that_met_still_meet(self, seed: int) -> None:
        """Every pixel inside a mosaic is covered once in all, an island's rim among them."""
        assert covered(mosaic()) == pytest.approx(1.0, abs=0.02)
        drawn = redraw(mosaic(), colour=self.HOW, share_edges=True, seed=seed)
        assert covered(drawn) == pytest.approx(1.0, abs=0.02)
        assert drawn[5].lines != mosaic()[5].lines

    def test_without_sharing_they_do_not(self) -> None:
        """Each by itself, the same looseness leaves paper between some and lays others twice."""
        apart = covered(redraw(mosaic(), colour=self.HOW))
        assert apart.min() < 0.1
        assert apart.max() > 1.9

    def test_a_joint_moves_as_the_rest_does(self) -> None:
        """The corner where four cells meet strays too: it is not a pin the borders hang from."""
        (before,), (after,) = (
            mosaic()[0].lines,
            redraw(mosaic(), colour=Looseness(sway_px=3.0), share_edges=True)[0].lines,
        )
        nearest = min(np.hypot(x - before[2][0], y - before[2][1]) for x, y in after)
        assert nearest > 0.5

    def test_a_border_two_shapes_ink_is_inked_once(self) -> None:
        """Two squares side by side come to seven sides of ink, and the second lacks its left."""
        left, right = [[0, 0], [50, 0], [50, 50], [0, 50]], [[50, 0], [100, 0], [100, 50], [50, 50]]
        squares = [Shape.from_points([one], closed=True, stroke=BLUE) for one in (left, right)]

        def ink(shapes: Sequence[Shape]) -> float:
            steps = [np.diff(line, axis=0) for one in shapes for line in line_arrays(one)]
            return sum(float(np.hypot(*step.T).sum()) for step in steps)

        assert ink(redraw(squares, line=Looseness())) == pytest.approx(400.0)
        drawn = redraw(squares, line=Looseness(), share_edges=True)
        assert ink(drawn) == pytest.approx(350.0)
        assert ink(drawn[:1]) == pytest.approx(200.0)
        assert ink(redraw([*squares, squares[0]], line=Looseness(), share_edges=True)) == (
            pytest.approx(350.0)
        )
