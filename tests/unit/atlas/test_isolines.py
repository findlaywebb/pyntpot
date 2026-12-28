"""Lines of equal value: where they run, where they stop, how their figures are placed, and what is refused."""

import logging
from dataclasses import replace

import numpy as np
import pytest

from pyntpot.atlas import Isolines, MapPanel, Surface
from pyntpot.atlas.laid_surface import laid
from pyntpot.atlas.page_cutting import on_page_lines
from pyntpot.atlas.sphere import vectors
from pyntpot.charts import COPPER_ENGRAVING
from pyntpot.letters import measure_setting

BOX = (20.0, 20.0, 820.0, 620.0)
PLAIN = replace(COPPER_ENGRAVING, plate_mark=False)
MINUS = "\N{MINUS SIGN}"
WHOLE = (-180.0, -90.0, 180.0, 90.0)
#: A surface that is its own latitude, whose lines are the parallels.
LATITUDE = Surface.over(WHOLE, np.repeat(np.arange(89.5, -90, -1)[:, None], 360, axis=1))


def _off(points: np.ndarray, lines: list[np.ndarray]) -> np.ndarray:
    """How far each point is from the nearest of some lines, in pixels."""
    off = np.full(len(points), np.inf)
    for line in lines:
        start, way = line[:-1], np.diff(line, axis=0)
        out = points[:, None] - start
        along = np.clip((out * way).sum(axis=2) / np.maximum((way**2).sum(axis=1), 1e-12), 0, 1)
        away = np.hypot(*(out - along[..., None] * way).transpose(2, 0, 1))
        off = np.minimum(off, away.min(axis=1))
    return off


def _edge(panel: MapPanel, points: np.ndarray) -> np.ndarray:
    """How far each point is from the edge of a map, in pixels."""
    return _off(points, [np.concatenate([panel.rim, panel.rim[:1]])])


def _parallel(panel: MapPanel, lat: float) -> list[np.ndarray]:
    """What a map has of a parallel, in pixels."""
    round_it = np.stack([np.arange(-180, 181, 1.0), np.full(361, lat)], axis=1)
    return on_page_lines([vectors(round_it)], panel)


class TestLines:
    """Where a line runs."""

    @pytest.mark.parametrize(
        ("panel", "within"),
        [
            (MapPanel.world(BOX), 0.6),
            (MapPanel.world(BOX, 180), 0.6),
            (MapPanel.globe(BOX, over=(10, 20)), 2.5),
            (MapPanel.about(BOX, (0, -90), 80), 0.2),
            (MapPanel.of(BOX, "Africa"), 0.2),
        ],
        ids=["world", "world-from-the-other-side", "globe", "pole", "box"],
    )
    def test_a_line_is_where_the_surface_has_its_level(self, panel, within: float) -> None:
        """The lines of a surface that is its own latitude are the parallels, each from the edge of the map to its edge or round and closed."""
        levels = [-20.0, 15.0]
        for level, some in zip(levels, Isolines(panel, LATITUDE, levels).lines, strict=True):
            for line in some:
                assert _off(line, _parallel(panel, level)).max() < within
                if (line[0] != line[-1]).any():
                    assert _edge(panel, line[[0, -1]]).max() < 0.1

    def test_a_surface_has_no_ditch_inside_the_edge(self) -> None:
        """Along the parallels up to 60 degrees a slope of 5 a degree is level to 0.3 as far as the edge of the map; a mean of a thousandth less is not."""
        surface = replace(LATITUDE, values=5 * np.asarray(LATITUDE.values))
        got = laid(MapPanel.world(BOX), surface, 2.0, 5.0)
        across = np.abs(np.diff(got.values, axis=1))
        across[~(got.there[:, 1:] & got.there[:, :-1])] = 0
        middle = got.values[:, got.values.shape[1] // 2]
        assert across[np.abs(np.nan_to_num(middle, nan=999)) < 300].max() < 0.3

    def test_a_line_is_whole_across_180_degrees(self) -> None:
        """On a map with the Pacific in its middle a parallel is one line, and not two that meet at the date line."""
        (some,) = Isolines(MapPanel.world(BOX, 180), LATITUDE, [15.0]).lines
        assert len(some) == 1

    def test_a_line_stops_at_a_gap_and_not_along_it(self) -> None:
        """Where the surface has no numbers from 0 to 40 east, a parallel is broken there and nothing is drawn round the hole."""
        values = np.array(LATITUDE.values)
        values[60:90, 180:220] = np.nan
        panel = MapPanel.world(BOX)
        (some,) = Isolines(panel, replace(LATITUDE, values=values), [15.0]).lines
        assert len(some) == 2
        drawn = np.concatenate(some)
        assert _off(drawn, _parallel(panel, 15)).max() < 0.6
        lng, _ = panel.read(drawn)
        assert not ((lng > 1) & (lng < 39)).any()

    def test_a_short_ring_is_left_out(self) -> None:
        """A hill ten degrees across is a speck on a map of the world, and has a ring when that is asked for."""
        values = np.zeros((180, 360))
        values[85:95, 175:185] = 10
        panel, peak = MapPanel.world(BOX), Surface.over(WHOLE, values)
        assert Isolines(panel, peak, [5.0], least_px=120).left_out == (5.0,)
        (some,) = Isolines(panel, peak, [5.0], least_px=5).lines
        assert (some[0][0] == some[0][-1]).all()

    def test_a_fine_surface_is_read_by_its_mean(self) -> None:
        """A surface of cells far smaller than a pixel, 0 and 2 by turns, is 1 on the page and not whichever was hit."""
        values = 2.0 * (np.indices((900, 1800)).sum(axis=0) % 2)
        small = MapPanel.world((0.0, 0.0, 200.0, 100.0))
        got = laid(small, Surface.over(WHOLE, values), 2.0, 2.0)
        read = got.values[got.there]
        assert read.mean() == pytest.approx(1, abs=0.01)
        assert read.std() < 0.1


class TestLook:
    """How the lines are drawn."""

    def test_figures_are_on_their_line_and_off_the_edge(self) -> None:
        """Each figure stands level enough to read, on the line of its own level, inside the map, and the lines stop round it."""
        panel = MapPanel.globe((20.0, 20.0, 1520.0, 1520.0), over=(10, 20))
        lines = Isolines(panel, LATITUDE, range(-40, 61, 20))
        drawn = lines.drawn(PLAIN)
        assert {word.text for word in drawn.words} == {
            f"{MINUS}40",
            f"{MINUS}20",
            "0",
            "20",
            "40",
            "60",
        }
        assert len(drawn.clear) == len(drawn.words)
        for word in drawn.words:
            path = np.asarray(word.path)
            middle = path.mean(axis=0)
            size = PLAIN.type_size()
            level = float(word.text.replace(MINUS, "-"))
            assert _off(middle[None], _parallel(panel, level))[0] == pytest.approx(size / 3, abs=3)
            assert path[-1, 0] > path[0, 0]
            assert _edge(panel, path).min() > size / 2

    def test_a_minus_has_paper_before_it(self) -> None:
        """The paper kept bare round a figure begins before its first stroke, so that the line is not read as a minus."""
        lines = Isolines(MapPanel.world(BOX), LATITUDE, [-20.0]).drawn(PLAIN)
        word, bare = lines.words[0], np.asarray(lines.clear[0])
        assert word.text == f"{MINUS}20"
        assert np.ptp(bare[:, 0]) > measure_setting(word)[0] + 0.8 * word.size

    def test_a_figure_stands_where_it_is_told_to(self) -> None:
        """On a map of the world the figures of 20 are at 60 west and 100 east, and 40 has its own where there is room."""
        panel = MapPanel.world(BOX)
        lines = Isolines(panel, LATITUDE, [20, 40], figures_at={20: (-60, 100)})
        words = lines.drawn(replace(PLAIN, type_px=12)).words
        lngs = {
            text: [
                float(panel.read(np.asarray(word.path).mean(axis=0)[None])[0][0])
                for word in words
                if word.text == text
            ]
            for text in ("20", "40")
        }
        assert lngs["20"] == pytest.approx([-60, 100], abs=2)
        assert lngs["40"]

    def test_a_figure_is_as_near_as_there_is_room(self, caplog) -> None:
        """One told to stand at the map's edge stands a little inside it, and the second of two at one place is told of and not drawn."""
        panel = MapPanel.world(BOX)
        with caplog.at_level(logging.WARNING):
            lines = Isolines(panel, LATITUDE, [20], figures_at={20: (-179,)}).drawn(PLAIN)
        (word,) = lines.words
        assert 5 < _edge(panel, np.asarray(word.path)).min() < 100
        assert not caplog.records
        short = Isolines(panel, LATITUDE, [80], figures_at={80: (0,)})
        with caplog.at_level(logging.WARNING):
            assert not short.drawn(replace(PLAIN, type_px=60)).words
        assert "no room for a figure" in caplog.text

    def test_a_level_can_be_heavier_and_have_a_colour_and_words_of_its_own(self) -> None:
        """Each level has its colour, freezing the outline pen, and what is said for it."""
        lines = Isolines(
            MapPanel.world(BOX),
            LATITUDE,
            [0.0, 20.0],
            heavy=[0],
            colours=["#204080", "#a03020"],
            figures=lambda level: f"{level:g} C",
        ).drawn(PLAIN)
        assert [(each.pen, each.colour) for each in lines.lines] == [
            ("outline", "#204080"),
            ("fine", "#a03020"),
        ]
        assert {word.text for word in lines.words} == {"0 C", "20 C"}
        assert not Isolines(MapPanel.world(BOX), LATITUDE, [0], figures=False).drawn(PLAIN).words


class TestRefusals:
    """What is refused, and what is told."""

    @pytest.mark.parametrize(
        ("told", "message"),
        [
            ({"levels": []}, "levels rise"),
            ({"levels": [1, 1]}, "levels rise"),
            ({"levels": [1, np.nan]}, "levels rise"),
            ({"levels": [1, 2], "heavy": [3]}, "heavy has 3, which is not one"),
            ({"levels": [1, 2], "colours": ["#204080"]}, "2 levels and colours for 1"),
            ({"levels": [1, 2], "figures_at": {3: (0,)}}, "figures_at has 3, which is not one"),
            (
                {"levels": [1, 95], "figures_at": {95: (10,)}},
                "95 at longitude 10, where no line of it",
            ),
        ],
        ids=["none", "twice", "gap", "heavy", "colours", "figures", "nowhere"],
    )
    def test_levels_that_no_line_stands_for_are_refused(self, told, message: str) -> None:
        """The message says what is wrong with them."""
        with pytest.raises(ValueError, match=message):
            Isolines(MapPanel.world(BOX), LATITUDE, **told)

    def test_a_surface_that_is_not_on_the_map_is_refused(self) -> None:
        """Heights of a part of Africa have no line on a map of Iceland."""
        surface = Surface.over((10, 0, 20, 10), np.zeros((5, 5)))
        with pytest.raises(ValueError, match="no part of the surface is on this map"):
            Isolines(MapPanel.of(BOX, "ISL"), surface, [1.0])

    def test_a_level_with_no_line_is_told_of(self, caplog) -> None:
        """A level that the surface does not come to on this map is in the log, with what it does come to."""
        with caplog.at_level(logging.WARNING):
            lines = Isolines(MapPanel.of(BOX, "ISL"), LATITUDE, [0, 65])
        assert lines.left_out == (0.0,)
        assert "no line on this map is at 0" in caplog.text
