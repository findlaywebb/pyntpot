"""A mask's outline: where its rings run, which way round, and what fills back from them."""

import math

import numpy as np
import pytest

from pyntpot.ink import Colour, Shape
from pyntpot.ink.mask_tracing import traced


def area(ring: np.ndarray) -> float:
    """A ring's area, over 0 when it runs clockwise with y down."""
    x, y = ring.T
    return float((x[:-1] * y[1:] - x[1:] * y[:-1]).sum() / 2)


def star(radius: float) -> list[tuple[float, float]]:
    """A ring with five lobes about (150, 130)."""
    around = np.linspace(0, 2 * math.pi, 200)
    out = radius * (1 + 0.2 * np.sin(5 * around))
    return list(zip(150 + out * np.cos(around), 130 + out * np.sin(around), strict=True))


def distance(point: np.ndarray, line: np.ndarray) -> float:
    """How far a point is from a line."""
    start, step = line[:-1], np.diff(line, axis=0)
    share = np.clip(((point - start) * step).sum(axis=1) / (step**2).sum(axis=1), 0, 1)
    return float(np.hypot(*(start + share[:, None] * step - point).T).min())


class TestRings:
    """Closed lines along the edges of what is covered."""

    def test_a_block_is_ringed_on_its_edges(self) -> None:
        """Whole pixels are ringed where they end, save for a sliver cut off each corner."""
        mask = np.zeros((20, 30), np.float32)
        mask[5:12, 8:21] = 1.0
        (ring,) = traced(mask, 0.0)
        assert np.array_equal(ring[0], ring[-1])
        assert ring.min(axis=0).tolist() == [8, 5]
        assert ring.max(axis=0).tolist() == [21, 12]
        assert area(ring) == pytest.approx(7 * 13 - 4 / 8)

    @pytest.mark.parametrize(("cover", "edge"), [(0.75, 10 + 5 / 6), (0.25, 10 + 1 / 6)])
    def test_an_edge_between_pixels_is_read_from_their_cover(
        self, cover: float, edge: float
    ) -> None:
        """A column that is mostly covered has the edge past its middle, and another short of it."""
        mask = np.zeros((9, 20), np.float32)
        mask[:, 4:10] = 1.0
        mask[:, 10] = cover
        (ring,) = traced(mask, 0.0)
        assert ring[:, 0].max() == pytest.approx(edge)

    def test_a_hole_runs_the_other_way(self) -> None:
        """So that either fill rule leaves it bare."""
        mask = np.zeros((30, 30), np.float32)
        mask[4:26, 4:26] = 1.0
        mask[10:20, 10:20] = 0.0
        rings = traced(mask, 0.1)
        assert sorted(area(ring) for ring in rings) == pytest.approx([-100, 484], abs=1.0)
        shape = Shape.from_points(rings, fill=Colour("#336699"))
        assert not shape.evenodd
        assert shape.mask(w=30, h=30)[15, 15] == 0.0

    def test_what_reaches_the_edge_is_closed_along_it(self) -> None:
        """A mask that covers everything is one ring round the plate."""
        (ring,) = traced(np.ones((6, 9), np.float32), 0.0)
        assert ring.min(axis=0).tolist() == [0, 0]
        assert ring.max(axis=0).tolist() == [9, 6]

    @pytest.mark.parametrize("pixels", [((2, 2), (3, 3)), ((2, 3), (3, 2))], ids=["down", "up"])
    def test_two_pixels_that_touch_at_a_corner_are_two_rings(
        self, pixels: tuple[tuple[int, int], ...]
    ) -> None:
        """No crossing of the outline there is lost or used twice, whichever way they lie."""
        mask = np.zeros((6, 6), np.float32)
        for row, column in pixels:
            mask[row, column] = 1.0
        assert [area(ring) for ring in traced(mask, 0.0)] == pytest.approx([0.5, 0.5])

    def test_the_lower_of_two_rings_comes_first(self) -> None:
        """The order is fixed, since a hand that redraws a shape's lines by a seed draws them in turn."""
        mask = np.zeros((20, 20), np.float32)
        mask[2:6, 3:7] = mask[12:16, 3:7] = 1.0
        assert [ring[:, 1].min() for ring in traced(mask, 0.0)] == [12, 2]

    def test_a_triangle_is_a_ring(self) -> None:
        """Three corners and the first of them again are the fewest points that enclose anything."""
        mask = Shape(lines=[[(5, 5), (35, 8), (10, 35), (5, 5)]]).mask(w=40, h=40)
        (ring,) = traced(mask, 1.0)
        assert len(ring) == 4
        # A corner a pixel off, which the tolerance allows, is worth up to half the outline's length.
        assert area(ring) == pytest.approx(442.5, abs=52)

    def test_a_looser_tolerance_keeps_fewer_points(self) -> None:
        """And none it leaves out stands further off than that."""
        mask = Shape(lines=[star(90)]).mask(w=300, h=260)
        near, loose = traced(mask, 0.0)[0], traced(mask, 1.0)[0]
        assert 10 < len(loose) < len(near) / 3
        assert max(distance(point, loose) for point in near) <= 1.0 + 1e-9

    @pytest.mark.parametrize(
        ("mask", "tolerance", "found"),
        [
            (np.ones(5), 0.1, "a mask is"),
            (np.full((4, 4), np.nan), 0.1, "^mask .*not finite"),
            (np.ones((4, 4)), -1.0, "the tolerance is"),
            (np.ones((4, 4)), math.inf, "the tolerance is"),
        ],
        ids=["flat", "not finite", "under 0", "endless"],
    )
    def test_what_is_not_a_mask_is_refused(
        self, mask: np.ndarray, tolerance: float, found: str
    ) -> None:
        """A shape is not made of nonsense."""
        with pytest.raises(ValueError, match=found):
            traced(mask, tolerance)


class TestShapeFromMask:
    """`Shape.from_mask` and `Shape.mask` undo each other."""

    def test_the_mask_comes_back(self) -> None:
        """Holes and all: exact off the edges, and within 8 levels of 255 on average along them."""
        mask = Shape(lines=[star(90), star(35)], evenodd=True).mask(w=300, h=260)
        shape = Shape.from_mask(mask, fill=Colour("#336699"), classes=("tarn",))
        assert (len(shape.lines), shape.fill, shape.classes) == (2, "#336699", ("tarn",))
        back = shape.mask(w=300, h=260)
        edge = (mask > 0) & (mask < 1)
        assert np.abs(back - mask)[edge].mean() < 8 / 255
        off_by = np.abs(back - mask)[~edge]
        assert (off_by > 0).mean() < 1e-3

    def test_a_mask_that_covers_nothing_is_refused(self) -> None:
        """No pixel of it is half covered, so there is no shape."""
        with pytest.raises(ValueError, match="the mask covers nothing"):
            Shape.from_mask(np.full((9, 9), 0.4))
