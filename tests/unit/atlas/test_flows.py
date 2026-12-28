"""What goes from place to place: how wide each band is, the way it takes, which side it is on, and what is refused."""

from dataclasses import replace

import numpy as np
import pytest

from pyntpot.atlas import AmountKey, Flows, MapPanel
from pyntpot.charts import COPPER_ENGRAVING, Chart

from support.table_columns import TableColumn

BOX = (20.0, 20.0, 620.0, 620.0)
PLAIN = replace(COPPER_ENGRAVING, plate_mark=False)
AFRICA = MapPanel.of(BOX, "Africa")
PACIFIC = MapPanel.about(BOX, (180.0, 0.0), 80)
WORLD = MapPanel.world(BOX, 11)


def _line(flows: Flows, band: int) -> np.ndarray:
    """The line down the middle of a band's own width, its points a pixel apart at the most."""
    left, right = (np.concatenate(edge) for edge in zip(*flows.bands[band].edges(), strict=True))
    line = (left + right) / 2
    gone = np.append(0, np.cumsum(np.hypot(*np.diff(line, axis=0).T)))
    steps = np.linspace(0, gone[-1], 2 * int(gone[-1]))
    return np.stack([np.interp(steps, gone, line[:, k]) for k in (0, 1)], axis=1)


def _between(one: np.ndarray, other: np.ndarray) -> float:
    """How far the middle of one line is from another."""
    return float(np.hypot(*(other - one[len(one) // 2]).T).min())


class TestWays:
    """The way a band takes and how wide it is."""

    def test_a_band_is_as_wide_as_its_amount_the_widest_first(self) -> None:
        """Thirty is painted before ten, and each is as wide as it says at every point of its way."""
        flows = Flows(AFRICA, ("SDN", "SDN"), ("EGY", "TCD"), [10, 30], px_each=0.5)
        widths = [
            [np.hypot(*(left - right).T) for left, right in band.edges()] for band in flows.bands
        ]
        assert np.concatenate(widths[0]) == pytest.approx(15, abs=0.1)
        assert np.concatenate(widths[1]) == pytest.approx(5, abs=0.1)

    def test_a_band_begins_and_ends_well_inside_its_countries(self) -> None:
        """The ends of a band from Sudan to Egypt read back as places inside Sudan and Egypt."""
        (band,) = Flows(AFRICA, ("SDN",), ("EGY",), [1], px_each=1).bands
        way = np.asarray(band.path)
        (west, east), (south, north) = AFRICA.read(way[[0, -1]])
        assert (24 < west < 36, 10 < south < 21) == (True, True)
        assert (26 < east < 33, 23 < north < 31) == (True, True)

    def test_a_flight_follows_the_shortest_way(self) -> None:
        """From New Zealand to Alaska over the Pacific, halfway along is where the great circle is."""
        flows = Flows(PACIFIC, [(175.0, -40.0)], [(-165.0, 60.0)], [1], px_each=1)
        (band,) = flows.bands
        way = np.asarray(band.path)
        assert np.hypot(*(way - PACIFIC.lines([(175, -40), (-165, 60)])[0]).T).max() < 0.01

    def test_a_flight_over_the_edge_of_the_map_is_in_two(self) -> None:
        """Japan to California on a map cut down the Bering Strait has two bands, one at each side of the map."""
        flows = Flows(WORLD, ("JPN",), [(-120.0, 37.0)], [4], px_each=1, figures=True)
        first, second = (np.asarray(band.path)[:, 0] for band in flows.bands)
        assert first.min() > 400
        assert second.max() < 250
        assert len(flows.drawn(PLAIN).words) == 1


class TestSides:
    """Which side of its way a band is on."""

    def test_what_comes_back_is_on_the_other_side(self) -> None:
        """Sudan to Chad and Chad to Sudan touch and do not overlap."""
        flows = Flows(AFRICA, ("SDN", "TCD"), ("TCD", "SDN"), [10, 10], px_each=1)
        assert _between(_line(flows, 0), _line(flows, 1)) == pytest.approx(10, abs=0.2)

    def test_two_that_go_one_way_lie_side_by_side_about_it(self) -> None:
        """Bands of 12 and 8 between two places have their middles 10 apart, and together lie evenly on the way."""
        flows = Flows(AFRICA, ("SDN", "SDN"), ("TCD", "TCD"), [12, 8], px_each=1)
        alone = Flows(AFRICA, ("SDN",), ("TCD",), [20], px_each=1)
        wide, narrow, way = _line(flows, 0), _line(flows, 1), _line(alone, 0)
        assert _between(wide, narrow) == pytest.approx(10, abs=0.2)
        assert _between(wide, way) == pytest.approx(4, abs=0.2)
        assert _between(narrow, way) == pytest.approx(6, abs=0.2)


class TestRefusals:
    """What a table of flows is refused for, by its row."""

    @pytest.mark.parametrize(
        ("starts", "ends", "amounts", "message"),
        [
            (("SDN", "Sudaan"), ("EGY", "EGY"), [1, 1], "row 1: no region is called 'Sudaan'"),
            (("SDN", "FRA"), ("EGY", "PER"), [1, 1], "row 1, France to Peru, is not on this map"),
            (("SDN",), ("SDN",), [1], "row 0, Sudan to Sudan, begins and ends in one place"),
            (("SDN",), ("EGY",), [None], "row 0, Sudan to Egypt, has no amount"),
            (("SDN",), ("EGY",), [-2], "row 0, Sudan to Egypt, has -2"),
            (("SDN",), ("EGY", "TCD"), [1], "starts has 1, ends has 2"),
        ],
        ids=["misspelt", "off-the-map", "nowhere", "gap", "under-0", "short"],
    )
    def test_a_row_is_refused(self, starts, ends, amounts, message: str) -> None:
        """Each thing wrong with a table is refused, and the message has its row and both its ends."""
        with pytest.raises(ValueError, match=message):
            Flows(AFRICA, starts, ends, amounts, px_each=1)

    def test_opposite_places_are_refused(self) -> None:
        """Between a place and the one straight through the Earth no way is the shortest."""
        with pytest.raises(ValueError, match=r"row 0, .* on opposite sides of the Earth"):
            Flows(WORLD, [(-3.0, 40.0)], [(177.0, -40.0)], [1], px_each=1)

    def test_what_is_off_the_map_may_be_left_out(self) -> None:
        """A row to Peru is left out of a map of Africa when the caller says so, and is told of."""
        pair = ("SDN", "SDN"), ("PER", "EGY")
        flows = Flows(AFRICA, *pair, [5, 3], px_each=1, may_leave_out=True)
        assert flows.left_out == ("Sudan to Peru",)
        assert len(flows.bands) == 1

    def test_nothing_has_no_band(self) -> None:
        """A row of 0 is no band, and no hair line that would say that something goes."""
        flows = Flows(AFRICA, ("SDN", "SDN"), ("TCD", "EGY"), [0, 3], px_each=1)
        assert len(flows.bands) == 1


def test_a_thin_bands_line_is_in_its_colour() -> None:
    """A band too narrow to see has a line down it in its own colour, and the manner's first pot when it has none."""
    for colours, inked in (("#8c3b2a", "#8c3b2a"), (None, PLAIN.pots[0])):
        flows = Flows(AFRICA, ("SDN",), ("EGY",), [1], px_each=1, colours=colours)
        assert [each.colour for each in flows.drawn(PLAIN).lines] == [inked]


def test_a_key_is_at_the_bands_scale() -> None:
    """The sample of 24 in the key to bands of half a pixel each is 12 pixels deep, and is laid as strong as a band."""
    flows = Flows(AFRICA, ("SDN",), ("EGY",), [10], px_each=0.5, colours="#8c3b2a")
    (sample,) = AmountKey(flows, 24, "24 people", (60, 500)).drawn(PLAIN).colours
    assert np.ptp(np.concatenate(sample.shapes)[:, 1]) == pytest.approx(12, abs=0.1)
    (band,) = flows.drawn(PLAIN).colours
    assert (sample.colour, sample.strength) == (band.colour, band.strength)


def test_a_key_to_bands_of_many_colours_is_an_edge() -> None:
    """No one colour stands for them all, so the sample has none unless it is told one."""
    flows = Flows(
        AFRICA, ("SDN",) * 2, ("EGY", "TCD"), [1, 2], px_each=9, colours=("#8c3b2a", "#4f86a0")
    )
    assert not AmountKey(flows, 2, "2", (60, 500)).drawn(PLAIN).colours
    assert AmountKey(flows, 2, "2", (60, 500), colour="#cbbf9f").drawn(PLAIN).colours


def test_a_key_has_the_pot_its_bands_took() -> None:
    """Bands that took the second pot have a sample of the second, and what comes after the key has the third."""
    first, second, last = (
        Flows(AFRICA, ("SDN",), (end,), [10], px_each=1) for end in ("EGY", "TCD", "LBY")
    )
    parts = [first, second, AmountKey(second, 10, "10", (60, 500)), last]
    drawn = Chart((640, 640), parts, manner=PLAIN).drawn()
    assert [each.colours[0].colour for each in drawn] == [
        "#b3243c",
        "#e0a838",
        "#e0a838",
        "#4f86a0",
    ]


@pytest.mark.parametrize("column", [np.array, TableColumn], ids=["an array", "a dataframe's"])
def test_the_ends_are_read_from_any_column(column) -> None:
    """Bands between countries named in arrays, or in what makes one, are those of a list."""
    starts, ends = ["SDN", "SDN"], ["TCD", "EGY"]
    listed, held = (
        Flows(AFRICA, kept(starts), kept(ends), [1, 2], px_each=1) for kept in (list, column)
    )
    for one, other in zip(listed.bands, held.bands, strict=True):
        assert np.asarray(one.path) == pytest.approx(np.asarray(other.path))


@pytest.mark.parametrize("px_each", [np.inf, np.nan, 0.0], ids=["endless", "none", "nothing"])
def test_a_width_that_is_no_length_is_refused(px_each: float) -> None:
    """A band has a width that is over 0 and comes to an end."""
    with pytest.raises(ValueError, match="px_each is over 0 and finite"):
        Flows(AFRICA, ("KEN",), ("TCD",), [1], px_each=px_each)
