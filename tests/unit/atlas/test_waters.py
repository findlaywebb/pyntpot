"""The rivers and lakes of the carried set, and how a map draws them."""

import numpy as np
import pytest

from pyntpot.atlas import Lakes, MapPanel, RiverCourse, Rivers, lakes, rivers
from pyntpot.atlas.lakes_on_page import lakes_on
from pyntpot.atlas.standing import holds_points
from pyntpot.charts import COPPER_ENGRAVING

BOX = (20.0, 20.0, 1020.0, 1220.0)


def _mouth(river: RiverCourse) -> np.ndarray:
    """Where the line of a river ends that has the most river above it."""
    last = max(range(len(river.lines)), key=lambda n: river.above_km[n][-1])
    return river.lines[last][-1]


def _above(name: str) -> float:
    """How many kilometres of river there are above the mouth of one."""
    (river,) = rivers(name)
    return max(float(above[-1]) for above in river.above_km)


class TestRivers:
    """A river by its name, as lines down its stream."""

    @pytest.mark.parametrize(
        ("name", "mouth"),
        [
            ("Nile", (31.2, 30.1)),
            ("Congo", (13.2, -5.9)),
            ("Ubangi", (17.7, -0.5)),
            ("Blue Nile", (32.5, 15.6)),
            ("Danube", (28.7, 45.2)),
            ("Dniester", (30.5, 46.1)),
            ("Rhine", (6.0, 51.9)),
            ("Elbe", (9.8, 53.6)),
            ("Severn", (-2.4, 51.8)),
            ("Thames", (0.4, 51.5)),
            ("Mississippi", (-89.4, 28.9)),
            ("Paraná", (-58.4, -34.0)),
            ("Murray", (139.4, -35.4)),
            ("Orange River", (16.5, -28.6)),
            ("Ouémé", (2.5, 6.4)),
        ],
    )
    def test_a_river_ends_at_its_mouth(self, name: str, mouth: tuple[float, float]) -> None:
        """Its line with the most river above it ends where an atlas has its mouth, or the foot of its delta."""
        (river,) = rivers(name)
        assert _mouth(river) == pytest.approx(mouth, abs=1.0)

    def test_there_is_more_river_the_further_down(self) -> None:
        """No line has less above its end than above its beginning, by its own length, and a river has all of its two heads'."""
        for river in rivers():
            for line, above in zip(river.lines, river.above_km, strict=True):
                assert len(line) == len(above)
                assert (np.diff(above) >= 0).all()
        assert _above("Nile") > _above("Blue Nile") + _above("White Nile")
        (volga,) = rivers("Volga")
        assert volga.above_km[-1][-1] == pytest.approx(max(a[-1] for a in volga.above_km))
        assert _above("Congo") > 3 * _above("Ubangi")
        assert _above("Don") < 2500, "a canal takes no river's water to another"

    @pytest.mark.parametrize(
        ("name", "into"),
        [
            ("Ubangi", "Congo"),
            ("Purus", "Amazon"),
            ("Nizhnyaya Tunguska", "Yenisey"),
            ("Angara", "Yenisey"),
            ("Selenga", "Angara"),
            ("Tennessee", "Ohio"),
        ],
    )
    def test_a_river_reaches_the_one_it_joins(self, name: str, into: str) -> None:
        """Its mouth is on the other's line, and all of its water is above the other's mouth."""
        (other,) = rivers(into)
        off = np.abs(np.concatenate(other.lines) - _mouth(*rivers(name))).max(axis=1)
        assert off.min() < 0.05
        assert _above(into) > _above(name)

    def test_a_river_is_found_in_its_own_country_and_without_its_river(self) -> None:
        """The Danube is the Donau, the Yellow River is Huang He, and case, accents and "River" do not matter."""
        assert rivers("Donau") == rivers("danube") == rivers("The River Danube")
        assert rivers("Huang He") == rivers("yellow") == rivers("Yellow River")
        assert [river.name for river in rivers("Yangtze", "Thames", "Chang Jiang")] == [
            "Yangtze",
            "Thames",
        ]

    def test_a_name_that_several_rivers_have_is_refused(self) -> None:
        """The message has what to ask for, and that finds each."""
        with pytest.raises(ValueError, match=r"2 rivers are called 'Colorado': ask for"):
            rivers("Colorado")
        arizona, argentina = rivers("Colorado, United States", "Colorado, Argentina")
        assert _mouth(arizona) == pytest.approx((-115, 32), abs=0.5)
        assert _mouth(argentina) == pytest.approx((-62.3, -39.8), abs=0.5)

    def test_two_rivers_in_one_country_are_told_apart(self) -> None:
        """Each of the Fitzroys of Australia is found by its state."""
        assert _mouth(*rivers("Fitzroy, Queensland"))[0] > 150
        assert _mouth(*rivers("Fitzroy, Western Australia"))[0] < 124

    @pytest.mark.parametrize(
        ("find", "name", "told"),
        [
            (rivers, "Danub", "'Danub'; is it 'Danube'?"),
            (rivers, "Tweed", "no river of the set, which has the larger ones only, is called"),
            (lakes, "Aral Sea", "is it 'South Aral Sea' or 'North Aral Sea'"),
            (lakes, "Windermere", "no lake of the set, which has the larger ones only, is called"),
        ],
        ids=["misspelt", "small", "two halves", "small lake"],
    )
    def test_a_name_that_finds_nothing_is_refused(self, find, name: str, told: str) -> None:
        """The message has the nearest there is, or says that the set has the larger ones."""
        with pytest.raises(ValueError) as refused:
            find(name)
        assert told in str(refused.value)


class TestLakes:
    """A lake by its name, as a region."""

    def test_a_lake_has_its_size_without_its_islands(self) -> None:
        """Lough Neagh is some 385 square kilometres, and Lake Victoria's Ukerewe is no part of it."""
        both = lakes("Lough Neagh", "Victoria")
        neagh, victoria = both["Lough Neagh"], both["Lake Victoria"]
        assert neagh.square_km == pytest.approx(385, rel=0.05)
        assert len(victoria.rings) > 1
        panel = MapPanel.of(BOX, victoria)
        paint = Lakes(panel, of="Lake Victoria").drawn(COPPER_ENGRAVING).colours[0]
        ukerewe, open_water = panel.at([33.0, 33.0], [-2.05, -1.0])
        assert any(holds_points(hole, ukerewe[None])[0] for hole in paint.holes)
        assert not any(holds_points(hole, open_water[None])[0] for hole in paint.holes)

    def test_waters_that_open_into_one_another_have_no_line_between(self) -> None:
        """Lake Michigan and Lake Huron have an outline each, and together one that is shorter than the two."""
        both = lakes("Lake Michigan", "Lake Huron")
        apart = [max(len(ring) for ring in region.rings) for region in both]
        assert max(len(ring) for ring in both.rings()) > max(apart)
        assert sum(map(len, both.rings())) < sum(len(r) for region in both for r in region.rings)

    def test_every_lake_is_there_once(self) -> None:
        """Georgian Bay is found by its name, and is not among all the lakes beside the Lake Huron that it is in."""
        assert [region.name for region in lakes("Georgian Bay")] == ["Georgian Bay"]
        every = [region.name for region in lakes()]
        assert "Lake Huron" in every
        assert "Georgian Bay" not in every
        assert lakes("Titicaca")[0].name == "Lake Titicaca"


class TestOnAMap:
    """What `Rivers` and `Lakes` draw."""

    def test_a_river_thickens_to_its_mouth(self) -> None:
        """The Nile is at its widest at the sea and never narrows, and beside the Congo it is as much finer as there is less above it."""
        panel = MapPanel.of(BOX, "Africa")
        (nile,) = Rivers(panel, "Nile", widest_px=6).drawn(COPPER_ENGRAVING).lines
        assert max(wide.max() for wide in nile.widths or ()) == pytest.approx(6)
        for wide in nile.widths or ():
            assert (np.diff(wide) >= -1e-9).all()
        (both,) = (
            Rivers(panel, ["Nile", "Congo"], widest_px=6, finest_px=1).drawn(COPPER_ENGRAVING).lines
        )
        ends = {
            round(float(wide[-1]), 1)
            for line, wide in zip(both.lines, both.widths or (), strict=True)
            if np.hypot(*(line[-1] - panel.at(31.2, 30.1)[0])) < 5
        }
        assert ends == {round(1 + 5 * (_above("Nile") / _above("Congo")) ** 0.8, 1)}

    def test_a_river_is_not_drawn_over_a_lake(self) -> None:
        """No point of a river of Africa is in a lake that the map leaves bare, though the Nile's line runs over Lake Victoria."""
        panel = MapPanel.of(BOX, "Africa")
        points = np.concatenate([line for line, _ in Rivers(panel).reaches])
        bare = lakes_on(panel)
        wet = np.any([holds_points(ring, points) for ring in bare.water], axis=0)
        dry = np.any([holds_points(ring, points) for ring in bare.islands], axis=0)
        assert not (wet & ~dry).any()

    @pytest.mark.parametrize(
        "over", [(15, 20), (-40, 0), (-120, 50)], ids=["Africa", "Brazil", "Oregon"]
    )
    def test_a_river_goes_over_the_edge_of_a_globe(self, over: tuple[float, float]) -> None:
        """One that is half behind the globe is drawn to its edge, no wider there than further down."""
        globe = MapPanel.globe((0, 0, 1000, 1000), over=over)
        reaches = Rivers(globe).reaches
        out = np.concatenate([np.hypot(*(line - 500).T) for line, _ in reaches])
        assert out.max() == pytest.approx(500, abs=1)
        assert all((np.diff(above) >= 0).all() for _, above in reaches)

    def test_a_river_stops_at_the_border_of_the_land_it_is_asked_for(self) -> None:
        """Within Egypt the Nile begins at the 22nd parallel."""
        panel = MapPanel.of(BOX, "Africa")
        lines = [line for line, _ in Rivers(panel, "Nile", within="Egypt").reaches]
        lats = panel.read(np.concatenate(lines))[1]
        assert lats.min() == pytest.approx(22, abs=0.4)
        assert lats.max() > 30

    def test_the_river_on_the_map_is_meant(self) -> None:
        """On a map of Argentina "Colorado" is Argentina's, and on one of both Americas it is refused."""
        lines = Rivers(MapPanel.of(BOX, "Argentina"), "Colorado").reaches
        assert max(above[-1] for _, above in lines) == pytest.approx(
            _above("Colorado, Argentina"), rel=0.01
        )
        with pytest.raises(ValueError, match="2 rivers are called 'Colorado'"):
            Rivers(MapPanel.of(BOX, ["North America", "South America"]), "Colorado")

    def test_a_short_river_is_drawn_when_it_is_asked_for(self) -> None:
        """A map of the world has the Amazon and not the Thames, unless that is named."""
        panel = MapPanel.world((0.0, 0.0, 1000.0, 500.0))
        thames = panel.at(-1.0, 51.6)

        def near(part: Rivers) -> bool:
            """Whether a river passes there."""
            return any(np.hypot(*(line - thames[0]).T).min() < 1 for line, _ in part.reaches)

        assert not near(Rivers(panel))
        assert near(Rivers(panel, ["Thames"]))

    @pytest.mark.parametrize(
        ("make", "told"),
        [
            (lambda panel: Rivers(panel, "Mississippi"), "the Mississippi is not on this map"),
            (lambda panel: Rivers(panel, finest_px=0), "finest_px is over 0"),
            (lambda panel: Rivers(panel, finest_px=6), "finest_px is over 0"),
            (lambda panel: Lakes(panel, of="Lake Baikal"), "Lake Baikal is not on this map"),
        ],
        ids=["river", "no width", "too wide", "lake"],
    )
    def test_what_is_not_on_the_map_is_refused(self, make, told: str) -> None:
        """A river or a lake that is asked for and is somewhere else is refused by its name, and so are widths that are none."""
        with pytest.raises(ValueError, match=told):
            make(MapPanel.of(BOX, "Africa"))

    def test_every_lake_that_the_land_leaves_bare_is_filled(self) -> None:
        """Unasked, `Lakes` colours the holes that `Land` has, in the colour that the sea has."""
        panel = MapPanel.of(BOX, "Africa")
        (paint,) = Lakes(panel).drawn(COPPER_ENGRAVING).colours
        assert paint.colour == COPPER_ENGRAVING.pots[0]
        assert len(paint.shapes) == len(lakes_on(panel).water) > 5
        assert not Lakes(MapPanel.of(BOX, "Lesotho")).drawn(COPPER_ENGRAVING).colours
