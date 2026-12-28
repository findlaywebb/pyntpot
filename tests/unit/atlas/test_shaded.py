"""Countries shaded in steps: which step each is in, what is refused by its row, and the key to them."""

from dataclasses import replace

import numpy as np
import pytest

from pyntpot import atlas
from pyntpot.atlas import Discs, Graticule, MapPanel, Sea, Shaded, StepsKey
from pyntpot.atlas.step_colours import step_colours
from pyntpot.charts import (
    COPPER_ENGRAVING,
    GOUACHE,
    LITHOGRAPH,
    Chart,
    Coloured,
    Drawn,
    Manner,
    chart_layers,
    paint_chart,
)
from pyntpot.ink import filled, rgb

from support.table_columns import TableColumn

BOX = (20.0, 20.0, 620.0, 620.0)
PLAIN = replace(COPPER_ENGRAVING, plate_mark=False)
AFRICA = MapPanel.of(BOX, "Africa")
EUROPE = MapPanel.of(BOX, "Europe")
WORLD = MapPanel.world(BOX, 11)
SOUTH = ("South Africa", "Lesotho", "Botswana", "Namibia")


def _covered(part: Coloured) -> np.ndarray:
    """How much of each pixel a colour fills."""
    return filled(part.shapes, w=640, h=640, holes=part.holes)


def _at(panel: MapPanel, lng: float, lat: float) -> tuple[int, int]:
    """The row and the column of the pixel that a place is in."""
    x, y = panel.at(lng, lat)[0]
    return int(y), int(x)


def _names(regions: atlas.Regions) -> list[str]:
    """What some regions are called."""
    return [region.name for region in regions]


def _box(left: float, top: float, wide: float, tall: float) -> np.ndarray:
    """The corners of an upright box."""
    right, foot = left + wide, top + tall
    return np.array([(left, top), (right, top), (right, foot), (left, foot)])


class TestSteps:
    """Which step a country is in."""

    def test_a_number_on_a_step_is_in_the_upper(self) -> None:
        """Ten is in the step that begins at ten, and just under it is in the one before."""
        shaded = Shaded(AFRICA, SOUTH, [9.9, 10, 49, 50], steps=(10, 50), among="Africa")
        assert [sorted(_names(group)) for group in shaded.groups] == [
            ["South Africa"],
            ["Botswana", "Lesotho"],
            ["Namibia"],
        ]

    def test_an_enclave_in_the_same_step_is_not_cut_out(self) -> None:
        """Lesotho and South Africa in one step are one shape, and in two each is its own colour."""
        lesotho = _at(AFRICA, 28.2, -29.6)
        one = Shaded(AFRICA, SOUTH, [1, 2, 3, 4], steps=(10,), among="Africa").drawn(PLAIN)
        two = Shaded(AFRICA, SOUTH, [1, 20, 3, 4], steps=(10,), among="Africa").drawn(PLAIN)
        assert [_covered(each)[lesotho] for each in one.colours] == [1]
        assert [_covered(each)[lesotho] for each in two.colours] == [0, 1]

    def test_a_country_counts_what_the_map_says_it_does(self) -> None:
        """Crimea is shaded as Ukraine is, or as Russia is on a map of what is held."""
        for disputed, shaded_as in (("restored", [1, 0]), ("held", [0, 1])):
            panel = MapPanel.of(BOX, "Europe", disputed=disputed)
            shaded = Shaded(panel, ("UKR", "RUS"), [1, 9], steps=(5,), among="Europe")
            crimea = _at(panel, 34.2, 45.3)
            assert [_covered(each)[crimea] for each in shaded.drawn(PLAIN).colours[:2]] == shaded_as

    def test_a_row_for_a_part_shades_that_part(self) -> None:
        """French Guiana, by its code, has a step of its own, and France is shaded without it."""
        world = Shaded(WORLD, ("FRA", "GUF"), [1, 9], steps=(5,))
        cayenne, tours = _at(WORLD, -53, 4), _at(WORLD, 1, 47)
        low, high = (_covered(each) for each in world.drawn(PLAIN).colours[:2])
        assert (low[tours], low[cayenne], high[cayenne]) == (1, 0, 1)

    def test_antarctica_is_missing_only_when_the_table_has_it(self) -> None:
        """No table of countries is short of Antarctica, unless it has a row for it and no number."""
        without = Shaded(WORLD, ("FRA",), [1], steps=(5,))
        with_it = Shaded(WORLD, ("FRA", "ATA"), [1, None], steps=(5,))
        assert "Antarctica" not in _names(without.missing)
        assert "Antarctica" in _names(with_it.missing)

    @pytest.mark.parametrize("column", [np.array, TableColumn], ids=["an array", "a dataframe's"])
    def test_a_masked_number_is_none(self, column) -> None:
        """A country whose number is masked is hatched and in no step, and names and numbers may be in any column."""
        values = np.ma.array([1.0, 2.0, -9999.0, 4.0], mask=[0, 0, 1, 0])
        kept = values if column is np.array else column(values)
        shaded = Shaded(AFRICA, column(SOUTH), kept, steps=(3,), among=SOUTH)
        assert [[region.name for region in group] for group in shaded.groups] == [
            ["South Africa", "Lesotho"],
            ["Namibia"],
        ]
        assert [region.name for region in shaded.missing] == ["Botswana"]

    def test_what_has_no_number_is_hatched(self) -> None:
        """A gap and a country with no row are both missing, and lines are ruled over them and nowhere else."""
        shaded = Shaded(AFRICA, SOUTH, [1, 2, None, 4], steps=(10,), among=(*SOUTH, "Zambia"))
        assert sorted(_names(shaded.missing)) == ["Botswana", "Zambia"]
        (hatch,) = shaded.drawn(PLAIN).lines
        middles = np.array([line.mean(axis=0) for line in hatch.lines])
        lng, lat = AFRICA.read(middles)
        assert len(middles) > 10
        assert ((lng > 19.5) & (lng < 34) & (lat > -27) & (lat < -8)).all()


class TestLakes:
    """What is left bare in a shaded country."""

    def test_a_lake_is_bare_and_an_island_in_it_is_not(self) -> None:
        """Lake Victoria has no colour with Uganda, Kenya and Tanzania round it, and has when no lake is to be left out."""
        round_it = ("UGA", "KEN", "TZA")
        panel = MapPanel.of(BOX, round_it)
        lake, kampala, ukerewe = _at(panel, 33, -1), _at(panel, 32.6, 0.5), _at(panel, 33.0, -2.05)
        for lakes, bare in ((True, 0), (False, 1)):
            shaded = Shaded(panel, round_it, [1, 2, 3], steps=(5,), among=round_it, lakes=lakes)
            colour = np.max([_covered(each) for each in shaded.drawn(PLAIN).colours], axis=0)
            assert (colour[lake], colour[kampala], colour[ukerewe]) == (bare, 1, 1)

    def test_a_lake_is_not_hatched(self) -> None:
        """Tanzania with no number has no line over the part of Lake Victoria that is in it, and none in the rest of it."""
        round_it = ("UGA", "KEN", "TZA")
        panel = MapPanel.of(BOX, round_it)
        (hatch,) = (
            Shaded(panel, round_it, [1, 2, None], steps=(5,), among=round_it).drawn(PLAIN).lines
        )
        x, y = panel.at(33, -1.5)[0]
        for a, b in hatch.lines:
            nearest = a + np.clip((np.array([x, y]) - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1) * (
                b - a
            )
            assert np.hypot(*(nearest - (x, y))) > 10


class TestRefusals:
    """What a table or a map is refused for, and what the message says would do."""

    @pytest.mark.parametrize(
        ("which", "values", "steps", "message"),
        [
            (("Fraance",), [1], (5,), "row 0: no region is called 'Fraance'; is it 'France'"),
            (("FRA", "France"), [1, 2], (5,), "rows 0 and 1, 'FRA' and 'France', are both France"),
            (("FRA", "PER"), [1, 2], (5,), "row 1, Peru, is not on this map"),
            (("FRA", "DEU"), [1], (5,), "2"),
            (("FRA", "DEU"), [1, np.inf], (5,), "row 1 is inf"),
            (("FRA",), [None], (5,), "no row of the table that is on this map has a number"),
            (("FRA",), [1], (5, 5), "steps rise"),
            (("FRA",), [1], (), "one at least"),
            ("FRA", [1], (5,), "'FRA' is one name"),
        ],
        ids=[
            "misspelt",
            "twice",
            "off-the-map",
            "short",
            "endless",
            "all-gaps",
            "level-steps",
            "no-steps",
            "one-name",
        ],
    )
    def test_a_table_is_refused_by_its_row(self, which, values, steps, message: str) -> None:
        """Each thing wrong with a table is refused, and the message has the row or the name."""
        with pytest.raises(ValueError, match=message.replace("?", r"\?")):
            Shaded(EUROPE, which, values, steps=steps)

    def test_rows_off_the_map_may_be_left_out(self) -> None:
        """A table with Peru in it goes on a map of Europe when the caller says so, and Peru is in no step."""
        shaded = Shaded(EUROPE, ("FRA", "PER"), [1, 2], steps=(5,), may_leave_out=True)
        assert [_names(group) for group in shaded.groups] == [["France"], []]

    def test_a_colour_for_each_step(self) -> None:
        """Two steps part three colours, and two are refused."""
        with pytest.raises(ValueError, match="2 steps part 3 colours, and 2 are given"):
            Shaded(EUROPE, ("FRA",), [1], steps=(1, 2), colours=("#aa3322", "#2233aa"))

    @pytest.mark.parametrize(
        "projection", [atlas.Mercator(), atlas.Globe((10, 40))], ids=["mercator", "globe"]
    )
    def test_a_map_of_unequal_areas_is_refused(self, projection) -> None:
        """Norway beside Greece on Mercator's map or a globe is refused, and shaded when the caller accepts it."""
        panel = MapPanel.of(BOX, "Europe", projection=projection)
        with pytest.raises(ValueError, match=r"times as large .* accept_unequal_areas=True"):
            Shaded(panel, ("NOR", "GRC"), [1, 2], steps=(2,))
        assert Shaded(panel, ("NOR", "GRC"), [1, 2], steps=(2,), accept_unequal_areas=True).groups

    def test_unequal_is_over_a_tenth_among_what_has_a_number(self) -> None:
        """On Mercator's map Belgium, 1.09 times as large at one end as at the other, is let by with Norway empty; Austria, 1.11, is not."""
        panel = MapPanel.of(BOX, "Europe", projection=atlas.Mercator())
        assert Shaded(panel, ("BEL", "NOR"), [1, None], steps=(2,)).groups
        with pytest.raises(ValueError, match=r" 1\.1 times as large .* one that keeps areas"):
            Shaded(panel, ("AUT", "NOR"), [1, None], steps=(2,))

    def test_a_small_country_is_fair_on_mercators_map(self) -> None:
        """Mercator's map draws Belgium to within a tenth of one scale, so it may be shaded."""
        panel = MapPanel.of(BOX, "BEL", projection=atlas.Mercator())
        assert Shaded(panel, ("BEL",), [1], steps=(2,), among="BEL").groups


class TestKey:
    """The key to a shaded map."""

    def test_it_has_every_step_and_the_gap(self) -> None:
        """An empty step has its sample, and the hatched one is there when a country has no number."""
        some = Shaded(AFRICA, SOUTH, [1, 2, None, 4], steps=(10, 15000), among=SOUTH)
        every = Shaded(AFRICA, SOUTH, [1, 2, 3, 4], steps=(10, 15000), among=SOUTH)
        told = [
            [word.text for word in StepsKey(each, "Head", (30, 30)).drawn(PLAIN).words]
            for each in (some, every)
        ]
        assert told[0] == ["Head", "under 10", "10 to 15,000", "15,000 and over", "no figures"]
        assert told[1] == told[0][:-1]

    @pytest.mark.parametrize("order", [(0, 1, 2), (2, 0, 1)], ids=["key last", "key first"])
    @pytest.mark.parametrize("between", ["sea", "discs"])
    def test_it_has_the_pot_its_map_took(self, order: tuple[int, ...], between: str) -> None:
        """With no colour named each sample is the colour of its step, whatever stands between the map and the key."""
        shaded = Shaded(AFRICA, SOUTH, [1, 2, 3, 4], steps=(3,), among=SOUTH)
        other = (
            Sea(AFRICA)
            if between == "sea"
            else Discs(AFRICA, ("SDN",), [40], most=40, radius_px=30)
        )
        parts = (shaded, other, StepsKey(shaded, "", (30, 400)))
        drawn = Chart((640, 640), [parts[n] for n in order], manner=PLAIN).drawn()
        painted, samples = ([each.colour for each in drawn[order.index(n)].colours] for n in (0, 2))
        assert samples == list(dict.fromkeys(painted)) == [tone for tone, _ in shaded.tones(PLAIN)]

    def test_a_maps_lines_and_its_edge_stop_at_it(self) -> None:
        """The edge of the world is drawn round it and not through a key that stands on it, and the key's own lines are whole."""
        shaded = Shaded(WORLD, ("FRA", "DEU"), [1, None], steps=(5,), among=("FRA", "DEU"))
        at = WORLD.rim[np.argmin(np.abs(WORLD.rim[:, 1] - 250) + WORLD.rim[:, 0])]
        key = StepsKey(shaded, "Head", (float(at[0]) - 10, float(at[1]) - 10))
        with_it, without = (
            chart_layers(Chart((640, 640), parts, manner=PLAIN)).ink[0][0]
            for parts in ([Graticule(WORLD, every=90), key], [Graticule(WORLD, every=90)])
        )
        column, row = at.astype(int)
        near = (slice(row - 2, row + 3), slice(column - 2, column + 3))
        assert without[near].max() > 0.5
        assert with_it[near].max() < 0.1
        sample = key.drawn(PLAIN).lines[-2]
        assert not sample.gives_way

    def test_words_of_the_callers_own(self) -> None:
        """They stand in place of the numbers, and one too few is refused."""
        shaded = Shaded(AFRICA, SOUTH, [1, 2, 3, 4], steps=(3,), among=SOUTH)
        key = StepsKey(shaded, "", (30, 30), words=("few", "many"))
        assert [word.text for word in key.drawn(PLAIN).words] == ["few", "many"]
        assert [
            word.text for word in replace(key, words=np.array(["few", "many"])).drawn(PLAIN).words
        ] == ["few", "many"]
        with pytest.raises(ValueError, match="2 steps, and words for 1"):
            StepsKey(shaded, "", (30, 30), words=("few",))

    @pytest.mark.parametrize(
        "manner", [COPPER_ENGRAVING, LITHOGRAPH, GOUACHE], ids=["wash", "crayon", "gouache"]
    )
    def test_a_sample_is_nearest_the_step_it_stands_for(self, manner: Manner) -> None:
        """Painted, each of six samples is nearer in lightness to its own step laid over a large area than to any other."""
        tones = step_colours("#4f86a0", 6, manner.colouring)
        parts = [
            Coloured(
                [_box(left + 190 * n, top, wide, tall)],
                colour,
                strength=strength,
                even=True,
            )
            for left, top, wide, tall in ((40, 40, 160, 300), (90, 400, 62, 32))
            for n, (colour, strength) in enumerate(tones)
        ]
        plain = replace(manner, plate_mark=False)
        light = paint_chart(Chart((1200, 460), [Drawn(colours=parts)], manner=plain)).mean(axis=-1)
        large = [light[80:300, 70 + 190 * n : 170 + 190 * n].mean() for n in range(6)]
        small = [light[408:424, 98 + 190 * n : 144 + 190 * n].mean() for n in range(6)]
        assert [int(np.abs(np.subtract(large, each)).argmin()) for each in small] == [*range(6)]


def test_steps_of_a_colour_go_down_evenly() -> None:
    """Each step is darker than the last by the same amount, and one step alone is the colour itself."""
    light = [
        float(rgb(colour) @ np.array([0.30, 0.59, 0.11]))
        for colour, _ in step_colours("#8c3b2a", 6, PLAIN.colouring)
    ]
    assert np.ptp(np.diff(light)) < 0.01
    assert max(np.diff(light)) < -0.1
    assert step_colours("#8c3b2a", 1, PLAIN.colouring)[0][0] == "#8c3b2a"
