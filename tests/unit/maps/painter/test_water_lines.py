"""Water-lining: fading lines that follow a shore out into the water, off by default."""

import dataclasses
from typing import Any

import numpy as np
import pytest

from pyntpot.ink.noise import chamfer_distance
from pyntpot.maps.painter.job import PlateStack
from pyntpot.maps.painter.water import paint_lakes, paint_water
from pyntpot.maps.painter.water_lines import line_distances, shore_lines, water_lining
from pyntpot.maps.style import Style
from pyntpot.maps.style_groups import BasemapStyle

from .jobs import square, tiny_job

#: Render pixels per display pixel of the synthetic plates.
SCALE = 2.0


def _styled(**fields: Any) -> Style:
    """The default style with some basemap fields moved."""
    base = Style.default()
    return base.model_copy(update={"basemap": dataclasses.replace(base.basemap, **fields)})


def _open_sea() -> np.ndarray:
    """A plate wet to the left of a straight shore at column 200."""
    water = np.zeros((240, 320), bool)
    water[:, :200] = True
    return water


def _off_shore(water: np.ndarray, line: np.ndarray) -> np.ndarray:
    """How far each point of a line is from the shore, in render pixels."""
    at = np.rint(line).astype(int)
    return chamfer_distance(~water)[at[:, 1], at[:, 0]]


class TestLineDistances:
    """How far out each line lies."""

    def test_each_gap_is_the_last_times_the_growth(self) -> None:
        """Three lines 4 px out growing by 1.5 lie at 4, 10 and 19."""
        style = BasemapStyle(water_lines=3, water_line_gap_px=4.0, water_line_growth=1.5)
        assert line_distances(style) == [4.0, 10.0, 19.0]

    def test_the_default_style_has_none(self) -> None:
        """Water-lining is off by default."""
        assert line_distances(BasemapStyle()) == []


class TestShoreLines:
    """The lines traced off a water mask."""

    def test_a_straight_shore_is_followed_at_each_distance(self) -> None:
        """Each line keeps its own distance from the shore, within a pixel and a half."""
        water = _open_sea()
        lines = shore_lines(water, [5.0, 12.0], SCALE)
        assert [k for k, _ in lines] == [0, 1]
        for (_, line), want in zip(lines, (10.0, 24.0), strict=True):
            assert np.abs(_off_shore(water, line) - want).max() <= 1.5

    def test_a_line_runs_to_the_edge_of_the_card(self) -> None:
        """The card's edge is no shore: a line along a coast that leaves the card leaves with it."""
        ((_, line),) = shore_lines(_open_sea(), [5.0], SCALE)
        assert sorted((line[0, 1], line[-1, 1])) == [0.0, 239.0]

    def test_a_channel_too_narrow_for_a_line_has_none(self) -> None:
        """No line is squeezed into water with nothing open beyond it."""
        water = np.zeros((240, 320), bool)
        water[100:124, :] = True
        assert shore_lines(water, [5.0], SCALE) == []

    def test_a_line_stops_where_the_water_narrows_on_it(self) -> None:
        """A lake with an arm is lined in its body and not up the arm."""
        water = np.zeros((240, 320), bool)
        water[40:200, 20:180] = True
        water[108:132, 180:300] = True
        lines = shore_lines(water, [5.0], SCALE)
        assert lines
        assert max(float(line[:, 0].max()) for _, line in lines) < 200

    def test_two_lakes_are_lined_apart(self) -> None:
        """A line belongs to one lake and never crosses the land between two."""
        water = np.zeros((240, 320), bool)
        water[40:200, 20:150] = True
        water[40:200, 170:300] = True
        lines = shore_lines(water, [5.0], SCALE)
        assert len({float(line[:, 0].mean()) < 160 for _, line in lines}) == 2
        for _, line in lines:
            assert _off_shore(water, line).min() > 0

    def test_an_island_is_ringed(self) -> None:
        """A line round an island is one closed stroke, not cut where the trace began."""
        water = np.ones((300, 300), bool)
        water[130:170, 130:170] = False
        ((_, ring),) = shore_lines(water, [6.0], SCALE)
        assert np.hypot(*(ring[0] - ring[-1])) < 3.0

    @pytest.mark.parametrize("wet", [True, False], ids=["all-water", "no-water"])
    def test_a_plate_with_no_shore_has_no_line(self, wet: bool) -> None:
        """All water and no water both have no shore to follow."""
        assert shore_lines(np.full((60, 60), wet), [5.0], SCALE) == []


class TestWaterLining:
    """The lines laid as ink over the water's own wash."""

    def _painted(self, tmp_path, **fields: Any) -> tuple[PlateStack, Any]:
        """The stack of a tiny card that is mostly one lake, washed, and its job."""
        job = tiny_job(tmp_path, _styled(**fields), lakes=(square(20.0, 20.0, 300.0, 220.0),))
        stack = PlateStack.blank(job.shape)
        paint_water(job, stack)
        paint_lakes(job, stack)
        return stack, job

    def test_the_default_lays_nothing(self, tmp_path) -> None:
        """With no water-lines the lake is its wash alone."""
        stack, job = self._painted(tmp_path)
        assert len(stack.trimmed) == 1
        assert water_lining(job, stack, stack.lake_cov) is None

    def test_the_lines_fade_and_keep_to_the_water(self, tmp_path) -> None:
        """Two lines add one layer: the outer is the fainter, and no ink is on the land."""
        stack, _ = self._painted(
            tmp_path, water_lines=2, water_line_gap_px=4.0, water_line_growth=1.5
        )
        assert len(stack.trimmed) == 2
        density = stack.trimmed[1][0]
        assert density is not None
        far = chamfer_distance(~stack.water)
        first = density[(far > 6) & (far < 10)].max()
        second = density[(far > 18) & (far < 22)].max()
        assert first > 2 * second > 0.02
        assert not density[stack.lake_cov == 0].any()

    def test_water_that_is_not_there_has_no_lines(self, tmp_path) -> None:
        """A card with a lake and no sea has no layer for the sea."""
        stack, job = self._painted(tmp_path, water_lines=2)
        assert water_lining(job, stack, stack.sea_cov) is None
