"""Amounts as discs: how large each is, where it stands, what covers what, and the discs moved apart."""

import json
import logging
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from pyntpot.atlas import AmountKey, Discs, Land, MapPanel, Regions, countries
from pyntpot.atlas.pushing import pushed_apart
from pyntpot.atlas.standing import standing_places
from pyntpot.charts import COPPER_ENGRAVING, Chart
from pyntpot.ink import Sheet, filled

from support.table_columns import TableColumn

BOX = (20.0, 20.0, 620.0, 620.0)
PLAIN = replace(COPPER_ENGRAVING, plate_mark=False)
AFRICA = MapPanel.of(BOX, "Africa")
SHEET = Sheet(w=640, h=640, gran_px=3, scale=1.0)
SAHEL = ("SDN", "TCD", "NER", "MLI")
#: Anywhere along a box 400 pixels wide, and as often at one end of it.
ACROSS = st.integers(0, 400) | st.sampled_from((0, 1, 399, 400))


def _stand_apart(homes: np.ndarray, radii: np.ndarray) -> None:
    """Push discs apart in a box 400 pixels wide, and look that each is clear of the others and in it."""
    points = pushed_apart(homes, radii, (0.0, 0.0, 400.0, 400.0), 2.0)
    away = np.hypot(*(points[:, None] - points[None]).transpose(2, 0, 1))
    np.fill_diagonal(away, np.inf)
    assert (away - radii[:, None] - radii).min() > 1.9
    assert (points >= radii[:, None]).all()
    assert (points <= 400 - radii[:, None]).all()


def _square_about(lng: float, lat: float, half: float) -> list[tuple[float, float]]:
    """A closed ring round a place, so many degrees from it each way."""
    corners = ((-half, -half), (half, -half), (half, half), (-half, half), (-half, -half))
    return [(lng + east, lat + north) for east, north in corners]


def _areas(folder: Path, **rings: list[list[tuple[float, float]]]) -> Regions:
    """Regions read from a file that has an area for each name, of an outline and its holes."""
    features = [
        {
            "type": "Feature",
            "properties": {"name": name},
            "geometry": {"type": "Polygon", "coordinates": each},
        }
        for name, each in rings.items()
    ]
    path = folder / "areas.geojson"
    path.write_text(json.dumps({"type": "FeatureCollection", "features": features}))
    return Regions.read(path, name="name")


def _pixels(discs: Discs, colour: str) -> float:
    """How many pixels the shapes of a colour cover."""
    shapes = [each.shapes for each in discs.drawn(PLAIN).colours if each.colour == colour]
    return float(filled([ring for each in shapes for ring in each], w=640, h=640).sum())


class TestAmounts:
    """What a disc's area and its wedges stand for."""

    def test_a_disc_is_as_large_as_its_amount(self) -> None:
        """Four times the amount is four times the area, and the one that is `most` has the radius it was given."""
        discs = Discs(
            AFRICA, ("SDN", "TCD"), [10, 40], most=40, radius_px=30, colours=("#aa3322", "#2233aa")
        )
        assert discs.radii.tolist() == [15, 30]
        assert _pixels(discs, "#2233aa") == pytest.approx(np.pi * 30**2, rel=0.01)
        assert _pixels(discs, "#aa3322") == pytest.approx(np.pi * 15**2, rel=0.02)

    def test_a_wedge_is_its_share_of_the_disc(self) -> None:
        """Of 30 and 10, the first has three quarters of the disc, from its top and clockwise."""
        discs = Discs(
            AFRICA, ("SDN",), [[30], [10]], most=40, radius_px=60, colours=("#aa3322", "#2233aa")
        )
        assert _pixels(discs, "#aa3322") == pytest.approx(0.75 * np.pi * 60**2, rel=0.01)
        (_, last) = discs.drawn(PLAIN).colours
        assert (last.shapes[0].mean(axis=0) < discs.centres[0]).all()

    def test_a_cause_of_nothing_has_no_wedge(self) -> None:
        """A disc all of one cause is one shape with no line to its middle."""
        drawn = Discs(AFRICA, ("SDN",), [[30], [0]], most=40, radius_px=60).drawn(PLAIN)
        assert len(drawn.colours) == 1
        assert len(drawn.lines[0].lines) == 1

    def test_an_amount_of_nothing_has_no_disc_and_no_name(self) -> None:
        """Chad with 0 is no dot, which would say that there is something."""
        discs = Discs(AFRICA, ("SDN", "TCD"), [1, 0], most=1, radius_px=30, names=("Sudan", "Chad"))
        drawn = discs.drawn(PLAIN)
        assert len(drawn.colours) == 1
        assert [word.text for word in drawn.words] == ["Sudan"]


class TestPlaces:
    """Where discs stand and which lies over which."""

    @pytest.mark.parametrize("code", ["NOR", "HRV", "VNM", "SOM", "CHL", "IDN"])
    def test_a_disc_stands_inside_its_country(self, code: str) -> None:
        """Norway's place is in Norway and not in Sweden, and so for others whose middle is over a border or at sea."""
        panel = MapPanel.of(BOX, code)
        stood = standing_places("Discs", panel, (code,))
        mask = panel.mask(code, SHEET)
        column, row = stood.points[0].astype(int)
        assert mask[row - 3 : row + 4, column - 3 : column + 4].min() == 1

    def test_a_region_round_another_stands_on_its_own_ground(self, tmp_path: Path) -> None:
        """A shire's disc is not in the city that fills the hole in its middle, and the city's is."""
        shire, city = (_square_about(1, 51, half) for half in (0.5, 0.2))
        areas = _areas(tmp_path, Shire=[shire, city], City=[city])
        panel = MapPanel.of(BOX, areas)
        stood = standing_places("Discs", panel, ("Shire", "City"), areas)
        assert stood.places[1] == pytest.approx([1, 51], abs=0.01)
        away = np.abs(stood.places[0] - (1, 51)).max()
        assert 0.25 < away < 0.45

    def test_a_smaller_disc_lies_over_a_larger(self) -> None:
        """The larger is laid first whatever the order of the table, and its edge stops at the smaller's."""
        at = [(20.0, 5.0), (22.0, 5.0)]
        for amounts in ([4, 40], [40, 4]):
            discs = Discs(AFRICA, at, amounts, most=40, radius_px=40)
            large, small = (
                float(np.ptp(each.shapes[0][:, 0])) for each in discs.drawn(PLAIN).colours
            )
            assert large > small
            row = int(np.argmin(discs.radii))
            edges = np.concatenate(discs.drawn(PLAIN).lines[0].lines)
            away = np.hypot(*(edges - discs.centres[row]).T)
            assert away.min() == pytest.approx(discs.radii[row], abs=0.1)

    def test_a_disc_that_is_moved_has_a_line_to_its_place(self) -> None:
        """Moved 60 pixels, its line runs from the place to its edge; moved within itself it has none."""
        moved = Discs(AFRICA, ("SDN",), [1], most=1, radius_px=20, off_px=[(60, 0)])
        (line,) = moved.drawn(PLAIN).lines[1].lines
        assert np.hypot(*(line[1] - line[0])) == pytest.approx(40)
        near = Discs(AFRICA, ("SDN",), [1], most=1, radius_px=20, off_px=[(10, 0)])
        assert not near.drawn(PLAIN).lines[1].lines

    def test_a_name_is_in_its_disc_or_beside_it(self) -> None:
        """A long name in a small disc stands to the right of it, clear of its edge."""
        discs = Discs(
            AFRICA, ("SDN", "TCD"), [100, 1], most=100, radius_px=60, names=("Sudan", "Chad")
        )
        inside, beside = discs.drawn(PLAIN).words
        assert inside.anchor is not None
        assert beside.anchor is not None
        assert (inside.align, inside.anchor[0]) == ("middle", pytest.approx(discs.centres[0, 0]))
        assert beside.anchor[0] > discs.centres[1, 0] + discs.radii[1]


class TestRefusals:
    """What a table of discs is refused for, by its row."""

    @pytest.mark.parametrize(
        ("which", "amounts", "message"),
        [
            (("SDN", "Chadd"), [1, 1], "row 1: no region is called 'Chadd'"),
            (("SDN", "Sudan"), [1, 1], "rows 0 and 1, 'SDN' and 'Sudan', are both Sudan"),
            (("SDN", "PER"), [1, 1], "row 1, Peru, is not on this map"),
            (("SDN", "TCD"), [1, None], "row 1, Chad, has no amount:"),
            (("SDN", "TCD"), [[1, 1], [1, np.nan]], "row 1, Chad, has no amount for cause 1"),
            (("SDN", "TCD"), [1, 9], "row 1, Chad, has 9, which is over most, 5"),
            (("SDN", "TCD"), [1, -9], "row 1, Chad, has -9"),
            (("SDN", "TCD"), [1], "which has 2, amounts has 1"),
            ([1.0, 2.0], [1, 2], "a longitude and a latitude for each"),
        ],
        ids=[
            "misspelt",
            "twice",
            "off",
            "gap",
            "gap-in-a-cause",
            "over",
            "under-0",
            "short",
            "flat",
        ],
    )
    def test_a_row_is_refused(self, which, amounts, message: str) -> None:
        """Each thing wrong with a table is refused, and the message has its row."""
        with pytest.raises(ValueError, match=message):
            Discs(AFRICA, which, amounts, most=5, radius_px=20)

    def test_what_is_off_the_map_may_be_left_out(self) -> None:
        """Peru is left out of a map of Africa when the caller says so, and is told of."""
        discs = Discs(AFRICA, ("PER", "SDN"), [1, 1], most=5, radius_px=20, may_leave_out=True)
        assert discs.left_out == ("Peru",)
        assert len(discs.drawn(PLAIN).colours) == 1

    @pytest.mark.parametrize(
        ("amounts", "colours", "message"),
        [
            ([1, 2], ("#aa3322",), "a colour for each disc, 2, got 1"),
            ([[1, 2], [1, 2]], "#aa3322", "2 causes have a colour each"),
        ],
        ids=["one-a-disc", "one-a-cause"],
    )
    def test_colours_are_as_many_as_what_they_are_for(self, amounts, colours, message) -> None:
        """One too few is refused, and so is one for several causes, which could not be told apart."""
        with pytest.raises(ValueError, match=message):
            Discs(AFRICA, ("SDN", "TCD"), amounts, most=5, radius_px=20, colours=colours)


class TestApart:
    """Discs moved until none overlaps."""

    def test_the_worlds_discs_do_not_overlap_and_keep_their_size(self) -> None:
        """A disc for every country of Africa and Asia is clear of the others and inside the map, as large as before."""
        panel = MapPanel.of(BOX, ("Africa", "Asia"))
        which = [each.code for each in countries("Africa", "Asia") if each.code]
        amounts = 1 + np.arange(len(which)) % 17
        loose, apart = (
            Discs(panel, which, amounts, most=17, radius_px=26, apart=each, may_leave_out=True)
            for each in (False, True)
        )
        assert (loose.radii == apart.radii).all()
        there = np.isfinite(apart.centres).all(axis=1)
        points, radii = apart.centres[there], apart.radii[there]
        away = np.hypot(*(points[:, None] - points[None]).transpose(2, 0, 1))
        np.fill_diagonal(away, np.inf)
        assert (away >= radii[:, None] + radii[None, :]).all()
        assert (points - radii[:, None] >= 19.9).all()
        assert (points + radii[:, None] <= 620.1).all()

    @pytest.mark.parametrize("radius", [200, 160], ids=["more than the map", "in no arrangement"])
    def test_too_many_for_the_map_are_refused(self, radius: float) -> None:
        """Four discs have no room if they are larger than the map together, or only too wide, and the message says what would do."""
        with pytest.raises(ValueError, match=r"no room for 4 discs .* make radius_px smaller"):
            Discs(AFRICA, SAHEL, [1] * 4, most=1, radius_px=radius, apart=True)

    def test_a_name_with_no_room_is_left_out_with_a_word(self, caplog) -> None:
        """In a cartogram a name cannot stand beside its disc, so the log says which is left out."""
        discs = Discs(
            AFRICA,
            ("SDN", "TCD"),
            [100, 1],
            most=100,
            radius_px=60,
            names=("Sudan", "Chad"),
            apart=True,
        )
        with caplog.at_level(logging.WARNING):
            words = discs.drawn(PLAIN).words
        assert [word.text for word in words] == ["Sudan"]
        assert "Chad" in caplog.text

    @pytest.mark.parametrize(
        ("homes", "radii"),
        [
            ([(0, 0), (0, 0), (1, 0)], [1, 1, 1]),
            ([(400, 400), (399, 400), (400, 400), (398, 400)], [30] * 4),
            ([(x, 0) for x in range(0, 400, 25)], [25] * 16),
            ([(1, 0), (1, 1), (0, 0), (1, 1), (0, 0), (0, 1)], [30, 1, 1, 30, 28, 2]),
            (
                [(0, 1), (0, 1), (0, 0), (1, 1), (1, 0), (0, 1), (0, 0)],
                [3, 28, 1, 10, 30, 1, 30],
            ),
        ],
        ids=[
            "one corner",
            "the other corner",
            "an edge too short",
            "small ones shut in",
            "small ones that only leave when a large one gives way",
        ],
    )
    def test_the_edge_of_the_map_does_not_hold_discs_together(
        self, homes: list[tuple[int, int]], radii: list[int]
    ) -> None:
        """Those that it stops at one point or in one line, or that a large one shuts in there, find the room there is."""
        _stand_apart(np.array(homes, float), np.array(radii, float))

    @settings(max_examples=25, deadline=None)
    @given(
        st.lists(
            st.tuples(ACROSS, ACROSS, st.integers(1, 30)),
            min_size=1,
            max_size=20,
        )
    )
    def test_whatever_is_pushed_apart_is_apart(self, rows: list[tuple[int, int, int]]) -> None:
        """Discs anywhere, on one another or in a corner, end clear of each other and in the box."""
        table = np.array(rows, float)
        _stand_apart(table[:, :2], table[:, 2])


def test_a_key_is_at_the_discs_scale() -> None:
    """The sample of a quarter of `most` has half the radius, in the discs' colour and as strong; wedges have only its edge."""
    discs = Discs(AFRICA, ("SDN",), [40], most=40, radius_px=30, colours="#aa3322")
    (sample,) = AmountKey(discs, 10, "10", (60, 500)).drawn(PLAIN).colours
    assert np.ptp(sample.shapes[0], axis=0) == pytest.approx([30, 30], abs=0.1)
    assert sample.strength == discs.drawn(PLAIN).colours[0].strength
    cut = Discs(AFRICA, ("SDN",), [[30], [10]], most=40, radius_px=30)
    assert not AmountKey(cut, 10, "10", (60, 500)).drawn(PLAIN).colours


@pytest.mark.parametrize("order", [(0, 1, 2), (2, 0, 1)], ids=["key last", "key first"])
def test_a_key_has_the_pot_its_discs_took(order: tuple[int, ...]) -> None:
    """With no colour named the sample is the discs' own crimson, before them in the list or after."""
    discs = Discs(AFRICA, ("SDN",), [40], most=40, radius_px=30)
    parts = (Land(AFRICA), discs, AmountKey(discs, 10, "10", (60, 500)))
    drawn = Chart((640, 640), [parts[n] for n in order], manner=PLAIN).drawn()
    assert [[each.colour for each in drawn[order.index(n)].colours] for n in range(3)] == [
        [],
        ["#b3243c"],
        ["#b3243c"],
    ]


@pytest.mark.parametrize("column", [np.array, TableColumn], ids=["an array", "a dataframe's"])
def test_names_are_read_from_any_column(column) -> None:
    """Countries and what their discs are called may each be in an array, or in what makes one, and stand where a list's do."""
    names = ["Sudan", "Chad"]
    listed = Discs(AFRICA, names, [1, 2], most=2, radius_px=30, names=names)
    held = Discs(AFRICA, column(names), [1, 2], most=2, radius_px=30, names=column(names))
    assert held.centres == pytest.approx(listed.centres)
    assert [word.text for word in held.drawn(PLAIN).words] == ["Chad", "Sudan"]


@pytest.mark.parametrize(
    "names",
    [["SDN", None], np.array(["SDN", np.nan], object), np.ma.array(["SDN", "TCD"], mask=[0, 1])],
    ids=["none", "not a number", "masked"],
)
def test_a_row_with_no_name_is_refused(names) -> None:
    """A gap in a column of countries is refused by its row, and what a mask covers is a gap."""
    with pytest.raises(ValueError, match="row 1 has no name"):
        Discs(AFRICA, names, [1, 2], most=2, radius_px=30)


def test_a_masked_amount_is_refused_and_a_masked_place() -> None:
    """The number under a mask is not read: neither as an amount nor as a longitude."""
    with pytest.raises(ValueError, match="row 1, Chad, has no amount"):
        Discs(AFRICA, ("SDN", "TCD"), np.ma.array([1, 2], mask=[0, 1]), most=2, radius_px=30)
    at = np.ma.array([(20.0, 5.0), (22.0, 5.0)], mask=[(0, 0), (1, 0)])
    with pytest.raises(ValueError, match="place 1 has no longitude or no latitude"):
        Discs(AFRICA, at, [1, 2], most=2, radius_px=30)


@pytest.mark.parametrize("radius_px", [np.inf, np.nan, 0.0], ids=["endless", "none", "nothing"])
def test_a_radius_that_is_no_length_is_refused(radius_px: float) -> None:
    """A disc has a radius that is over 0 and comes to an end."""
    with pytest.raises(ValueError, match="most and radius_px are over 0 and finite"):
        Discs(AFRICA, ("KEN",), [1], most=1, radius_px=radius_px)
