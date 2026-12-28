"""Amounts as dots: how many there are, where they fall, how thick they are, and what is refused."""

import logging
from dataclasses import replace

import numpy as np
import pytest

from pyntpot import atlas
from pyntpot.atlas import AmountKey, Dots, MapPanel, Surface
from pyntpot.charts import COPPER_ENGRAVING
from pyntpot.ink import Sheet

from support.table_columns import TableColumn

BOX = (20.0, 20.0, 620.0, 620.0)
PLAIN = replace(COPPER_ENGRAVING, plate_mark=False)
AFRICA = MapPanel.of(BOX, "Africa")
SHEET = Sheet(w=640, h=640, gran_px=3, scale=1.0)


def _nearest(points: np.ndarray) -> np.ndarray:
    """How far each point is from the nearest other."""
    away = np.hypot(*(points[:, None] - points[None]).transpose(2, 0, 1))
    np.fill_diagonal(away, np.inf)
    return away.min(axis=1)


class TestCounts:
    """How many dots a country has."""

    def test_a_country_has_a_dot_for_each_to_the_nearest(self) -> None:
        """Of 100 each, 1,240 is 12 dots and 1,260 is 13."""
        dots = Dots(AFRICA, ("SDN", "TCD"), [1240, 1260], each=100)
        assert dots.counts.tolist() == [12, 13]
        assert [len(each) for each in dots.points] == [12, 13]

    def test_a_small_country_has_every_dot_that_it_is_due(self) -> None:
        """Hong Kong has 8 of 7.5 million at a million each, and Malta 1 of half a million and more, though their coasts are a few points."""
        asia, europe = (MapPanel.of(BOX, name) for name in ("Asia", "Europe"))
        for panel, code, people, due in ((asia, "HKG", 7.5e6, 8), (europe, "MLT", 0.56e6, 1)):
            dots = Dots(panel, (code,), [people], each=1e6, size_px=0.4)
            assert (dots.counts.tolist(), len(dots.points[0])) == ([due], due)

    def test_every_country_of_the_world_has_its_five(self) -> None:
        """At five dots each no country of a map of the world has fewer, nor on a map of the half about 20 east that has it whole."""
        world = MapPanel.world(BOX, 11)
        codes = [region.code for region in world.countries]
        assert set(Dots(world, codes, [5] * len(codes), each=1, size_px=1).counts) == {5}
        half = MapPanel.about(BOX, (20.0, 10.0), 90)
        counts = Dots(half, ("MLT", "SGP", "COD", "RUS"), [7, 7, 7, 100], each=1, size_px=1).counts
        assert counts[:3].tolist() == [7] * 3
        assert 50 < counts[3] < 100

    def test_dots_across_the_edge_are_told_of(self, caplog) -> None:
        """Of three dots about Lesotho, at the edge of the map, those that are half over it are not painted, and the log has how many."""
        (column, _) = AFRICA.at(29.6, -29.6)[0]
        part = replace(AFRICA, box=(BOX[0], BOX[1], float(column), BOX[3]))
        part = replace(
            part,
            middle=(AFRICA.middle[0] - (BOX[2] - column) / 2 / AFRICA.px_each, AFRICA.middle[1]),
        )
        dots = Dots(part, ("LSO", "GAB"), [3, 4], each=1, size_px=12)
        with caplog.at_level(logging.WARNING):
            painted = [len(each) for each in dots.points]
        assert painted == [2, 4]
        assert "not painted: 1 of Lesotho" in caplog.text

    def test_names_and_amounts_may_be_in_a_dataframes_columns(self) -> None:
        """A table whose columns make arrays has the dots of the same table in lists."""
        dots = Dots(AFRICA, TableColumn(["SDN", "TCD"]), TableColumn([1240, 1260]), each=100)
        assert dots.counts.tolist() == [12, 13]

    def test_an_amount_that_comes_to_no_dot_is_told_of(self, caplog) -> None:
        """Chad with 40 of 100 has no dot, and the log says so and how much of the whole that is."""
        with caplog.at_level(logging.WARNING):
            dots = Dots(AFRICA, ("SDN", "TCD", "NER"), [960, 40, 0], each=100)
        assert dots.under_half == ("Chad",)
        assert "4 per cent of the whole: Chad" in caplog.text

    def test_a_country_cut_by_the_box_is_as_thick_with_dots(self) -> None:
        """A map of a part of Sudan has the dots of that part and not all of them crowded into it."""
        whole = MapPanel.of(BOX, "SDN")
        left, top, right, foot = BOX
        part = replace(whole, box=(left + 150, top + 150, right - 150, foot - 150))
        every, some = (
            Dots(panel, ("SDN",), [400], each=1, size_px=4).points[0] for panel in (whole, part)
        )
        assert len(every) == 400
        inside = (np.abs(every - 320) <= 148).all(axis=1)
        assert some == pytest.approx(every[inside])

    def test_a_country_cut_by_a_round_maps_edge_has_its_share(self) -> None:
        """Half of Brazil is on a map of what lies about a place that far off, and half its dots."""
        panel = MapPanel.about(BOX, (-90.0, -10.0), 37)
        assert Dots(panel, ("BRA",), [100], each=1, size_px=2).counts[0] == pytest.approx(
            50, abs=20
        )


class TestPlaces:
    """Where dots fall."""

    def test_they_are_in_their_country_and_off_one_another(self) -> None:
        """Every dot of Tanzania is in it, none is in a lake, and no two touch."""
        panel = MapPanel.of(BOX, ("TZA", "UGA"))
        dots = Dots(panel, ("TZA",), [300], each=1, size_px=5).points[0]
        column, row = dots.astype(int).T
        assert panel.mask("TZA", SHEET)[row, column].min() > 0.99
        shore = atlas.Land(panel, "#d9c8a0", of="TZA").drawn(PLAIN).colours[0]
        water = atlas.Land(panel, "#d9c8a0", of="TZA", lakes=False).drawn(PLAIN).colours[0]
        assert len(shore.holes) > len(water.holes)
        lng, lat = panel.read(dots)
        assert not ((lng > 32) & (lng < 33.5) & (lat > -2) & (lat < -1.2)).any()
        assert _nearest(dots).min() > 5

    def test_they_are_as_thick_as_a_surface_says(self) -> None:
        """With three times the people in the north of Sudan as in the south there are three times the dots."""
        surface = Surface(
            [[1.0, 1.0], [1.0, 1.0], [3.0, 3.0], [3.0, 3.0]], [0, 60], [0, 14.9, 15.1, 40]
        )
        dots = Dots(AFRICA, ("SDN",), [200], each=1, size_px=2, where=surface).points[0]
        even = Dots(AFRICA, ("SDN",), [200], each=1, size_px=2).points[0]
        north, evenly = ((AFRICA.read(each)[1] > 15).sum() for each in (dots, even))
        south = 200 - north
        assert north / south == pytest.approx(3 * evenly / (200 - evenly), rel=0.35)

    def test_a_surface_that_says_nothing_of_a_country_is_not_asked(self) -> None:
        """Where a surface has no people at all in a country, its dots are spread evenly and are not lost."""
        surface = Surface(np.zeros((2, 2)), [0, 60], [0, 40])
        assert len(Dots(AFRICA, ("SDN",), [30], each=1, where=surface).points[0]) == 30

    def test_one_countrys_dots_do_not_move_anothers(self) -> None:
        """Sudan's dots are where they were when Chad has more."""
        few, many = (Dots(AFRICA, ("SDN", "TCD"), [20, n], each=1).points[0] for n in (5, 50))
        assert (few == many).all()

    def test_a_few_stand_about_a_place_that_is_too_small_for_them(self) -> None:
        """Three dots of Lesotho larger than it can hold touch one another about it."""
        dots = Dots(AFRICA, ("LSO",), [3], each=1, size_px=12).points[0]
        assert _nearest(dots) == pytest.approx([12, 12, 12])
        assert dots.mean(axis=0) == pytest.approx(AFRICA.at(28.2, -29.6)[0], abs=5)


class TestRefusals:
    """What a table of dots is refused for."""

    @pytest.mark.parametrize(
        ("which", "amounts", "message"),
        [
            (("SDN", "Chadd"), [1, 1], "row 1: no region is called 'Chadd'"),
            (("SDN", "PER"), [1, 1], "row 1, Peru, is not on this map"),
            (("SDN", "TCD"), [1, None], "row 1, Chad, has no amount"),
            (("SDN", "TCD"), [1, -4], "row 1, Chad, has -4"),
            (("SDN", "LSO"), [1, 900], "row 1, Lesotho, has 900 dots and room for .*: make each"),
        ],
        ids=["misspelt", "off", "gap", "under-0", "crowded"],
    )
    def test_a_row_is_refused(self, which, amounts, message: str) -> None:
        """Each thing wrong with a table is refused, and the message has its row."""
        with pytest.raises(ValueError, match=message):
            Dots(AFRICA, which, amounts, each=1)

    def test_what_a_crowded_row_says_would_do_does(self) -> None:
        """Dots as small as the message says they would have to be are let through."""
        with pytest.raises(ValueError, match=r"make each 38 or more, or size_px 0\.48 or less"):
            Dots(AFRICA, ("LSO",), [300], each=1)
        assert Dots(AFRICA, ("LSO",), [300], each=1, size_px=0.48).counts.tolist() == [300]
        assert Dots(AFRICA, ("LSO",), [300], each=38).counts.tolist() == [8]

    def test_a_place_too_small_for_its_dots_has_what_it_has_room_for(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Hong Kong is due 8 dots of the world's 3,000 and has 7, the log says that one is missing, and the others have theirs."""
        world = MapPanel.world((0.0, 0.0, 1000.0, 500.0))
        which, amounts = ("CHN", "IND", "HKG", "USA"), [1412, 1408, 7.6, 332]
        with caplog.at_level(logging.WARNING, logger="pyntpot.atlas"):
            dots = Dots(world, which, amounts, each=0.95, size_px=1)
        assert dots.counts.tolist() == [1486, 1482, 7, 349]
        assert [len(points) for points in dots.points] == dots.counts.tolist()
        assert dots.crowded == ("Hong Kong",)
        assert "Hong Kong lacks 1 of 8" in caplog.text

    def test_a_map_of_unequal_areas_is_refused_with_no_way_round(self) -> None:
        """Dots on Mercator's map would look thinner to the north, so there is no keyword that lets them."""
        panel = MapPanel.of(BOX, "Europe", projection=atlas.Mercator())
        with pytest.raises(ValueError, match=r"one that keeps areas is chosen$"):
            Dots(panel, ("NOR", "GRC"), [5, 5], each=1)


def test_a_key_is_as_many_dots_as_its_amount() -> None:
    """Three times what a dot stands for is three in a row in the dots' colour, and a part of one is refused."""
    dots = Dots(AFRICA, ("SDN",), [30], each=10, colours="#8c3b2a", size_px=5)
    (row,) = AmountKey(dots, 30, "30", (60, 500)).drawn(PLAIN).lines
    assert (len(row.lines), row.colour) == (3, "#8c3b2a")
    with pytest.raises(ValueError, match=r"25 is 2.5 dots"):
        AmountKey(dots, 25, "25", (60, 500))
