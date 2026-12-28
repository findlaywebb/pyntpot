"""Names lettered over a map, along what they are the names of."""

import logging
from dataclasses import replace

import numpy as np
import pytest

from pyntpot.atlas import Cities, MapPanel, Names, parts_of
from pyntpot.atlas.lettering_room import roomiest, word_discs
from pyntpot.atlas.name_setting import along_line, inside_area
from pyntpot.atlas.page_cutting import on_page_shapes
from pyntpot.atlas.standing import holds_points
from pyntpot.charts import COPPER_ENGRAVING
from pyntpot.letters import Setting

BOX = (20.0, 20.0, 1420.0, 1520.0)
AFRICA = MapPanel.of(BOX, "Africa")
FACES = COPPER_ENGRAVING.faces


def _by_text(names: Names) -> dict[str, Setting]:
    """What is lettered, by what it says."""
    return {word.text: word for word in names.drawn(COPPER_ENGRAVING).words}


def _square(left: float, top: float, across: float) -> np.ndarray:
    """A square of the page."""
    corners = [(0, 0), (across, 0), (across, across), (0, across)]
    return np.add(corners, (left, top)).astype(np.float64)


def _where(word: Setting) -> np.ndarray:
    """The middles of the letters of a word."""
    return word_discs(word, FACES.words)[:, :2]


class TestAlong:
    """Names along the middle of a sea, a range or a desert."""

    def test_the_sahara_is_lettered_over_the_sahara(self) -> None:
        """From left to right, in capitals, all of it between 16 and 28 degrees north."""
        word = _by_text(Names(AFRICA, "deserts"))["SAHARA"]
        lngs, lats = AFRICA.read(_where(word))
        assert (np.diff(lngs) > 0).all()
        assert lats.min() > 16
        assert lats.max() < 28
        assert np.ptp(lngs) > 15

    def test_water_is_in_the_italic_and_land_in_the_roman(self) -> None:
        """A sea has the manner's face for words, and a desert that for figures."""
        words = _by_text(Names(AFRICA, ("seas", "deserts")))
        assert words["RED SEA"].face == FACES.words
        assert words["SAHARA"].face == FACES.figures

    def test_the_name_of_a_sea_keeps_off_the_land(self) -> None:
        """Of all the seas round Britain and round Africa each has more than half of its name at sea."""
        for panel in (AFRICA, MapPanel.of(BOX, ["GBR", "IRL"])):
            outlines, _ = on_page_shapes(panel.countries.rings(), panel)
            for word in Names(panel, ("seas", "oceans")).drawn(COPPER_ENGRAVING).words:
                on_land = np.zeros(len(_where(word)), bool)
                for ring in outlines:
                    on_land |= holds_points(ring, _where(word))
                assert on_land.mean() < 0.5, word.text

    def test_a_name_goes_aside_for_an_island(self) -> None:
        """No letter of the Baltic Sea is on Gotland, Öland or any other land, though one there would be a small part of the name."""
        panel = MapPanel.between((90, 90, 1710, 1750), lngs=(-10.5, 40), lats=(35.5, 70.5))
        manner = replace(COPPER_ENGRAVING, type_px=17.0)
        (word,) = Names(panel, "Baltic Sea").drawn(manner).words
        outlines, _ = on_page_shapes(panel.countries.rings(), panel)
        assert not any(holds_points(ring, _where(word)).any() for ring in outlines)

    def test_no_two_names_touch(self) -> None:
        """Whatever kinds are asked for, the letters of one are clear of those of every other."""
        kinds = ("seas", "mountains", "deserts", "plateaus", "countries", "oceans")
        discs = [
            word_discs(word, FACES.words)
            for word in Names(AFRICA, kinds).drawn(COPPER_ENGRAVING).words
        ]
        assert len(discs) > 15
        for n, one in enumerate(discs):
            for other in discs[n + 1 :]:
                apart = np.hypot(*(one[:, None, :2] - other[None, :, :2]).transpose(2, 0, 1))
                assert (apart > one[:, None, 2] + other[None, :, 2]).all()

    def test_a_kind_is_one_word_or_the_other(self) -> None:
        """`"desert"` and `"deserts"` are the same, and a rank leaves out what is less important."""
        assert _by_text(Names(AFRICA, "desert")).keys() == _by_text(Names(AFRICA, "deserts")).keys()
        assert _by_text(Names(AFRICA, "deserts", rank=1)).keys() == {"SAHARA"}

    def test_a_name_follows_a_line_that_winds(self) -> None:
        """Along a line with three bends each letter is within its own height of it, and has one bend, wherever the word stands."""
        x = np.linspace(0, 900, 60)
        line = np.stack([x, 300 + 60 * np.sin(x / 130)], axis=1)
        for _, word in along_line("Andes", line, 3, COPPER_ENGRAVING, water=False):
            on_line = np.interp(_where(word)[:, 0], line[:, 0], line[:, 1])
            aside = np.abs(_where(word)[:, 1] - on_line)
            assert aside.max() < 3.5 * word.size

    def test_the_andes_are_lettered_on_the_andes(self) -> None:
        """Every letter of the name is on high ground: between the shore of the Pacific and eight degrees inland."""
        south = MapPanel.of(BOX, "South America")
        lngs, lats = south.read(_where(_by_text(Names(south, "Andes"))["ANDES"]))
        shore = np.interp(-lats, [5, 14, 18, 30, 40], [-81.0, -76.3, -70.4, -71.5, -73.8])
        assert (lngs > shore).all()
        assert (lngs < shore + 8).all()


class TestCountries:
    """Names in a country, where it is roomiest."""

    def test_a_name_with_no_room_to_be_level_is_aslant(self) -> None:
        """On a map of the west of Europe Portugal's name runs up it and Norway's along it, and Spain's is level."""
        europe = MapPanel.between(BOX, lngs=(-10, 25), lats=(36, 70))
        words = _by_text(Names(europe, "countries"))
        assert words["SPAIN"].anchor is not None
        assert words["SPAIN"].path is None
        for name in ("PORTUGAL", "NORWAY"):
            across, down = np.ptp(_where(words[name]), axis=0)
            assert down > across, name

    def test_a_name_keeps_off_what_is_cut_out_of_a_country(self) -> None:
        """South Africa's name is clear of Lesotho."""
        lesotho, _ = on_page_shapes(AFRICA.found("Lesotho").rings(), AFRICA)
        at = _where(_by_text(Names(AFRICA, "South Africa"))["SOUTH AFRICA"])
        assert not holds_points(lesotho[0], at).any()

    def test_a_name_keeps_off_lakes_unless_it_would_be_far_smaller(self) -> None:
        """In a square with a lake across its middle a name is above or below it; with lakes all over, it goes over them."""
        area = _square(0, 0, 300)
        (_, word), *_ = inside_area(
            "Finland", [area], [], [_square(120, 120, 60)], COPPER_ENGRAVING
        )
        assert not holds_points(_square(120, 120, 60), _where(word)).any()
        many = [_square(x, y, 8) for x in range(16, 290, 26) for y in range(16, 290, 26)]
        (_, word), *_ = inside_area("Finland", [area], [], many, COPPER_ENGRAVING)
        assert any(holds_points(lake, _where(word)).any() for lake in many)

    def test_a_name_is_tried_smaller_in_the_same_place(self) -> None:
        """For a neighbour's in its way: each is smaller than the last with its middle where it was, down to a readable size."""
        for area in (_square(0, 0, 200), _square(0, 0, 420) * (0.12, 1)):
            words = [word for _, word in inside_area("Serbia", [area], [], [], COPPER_ENGRAVING)]
            sizes = [word.size for word in words]
            assert len(words) > 1
            assert sizes == sorted(sizes, reverse=True)
            assert sizes[-1] >= 0.85 * COPPER_ENGRAVING.type_size()
            middles = np.array([_where(word).mean(axis=0) for word in words])
            assert np.abs(middles - middles[0]).max() < 1

    def test_a_country_has_its_name_inside_it(self) -> None:
        """Every letter of each country's name on a map of Africa is on that country's ground."""
        words = _by_text(Names(AFRICA, "countries", within="Africa"))
        assert {"ALGERIA", "ETHIOPIA", "SOUTH AFRICA"} <= words.keys()
        for region in AFRICA.found("Africa"):
            if region.name.upper() not in words:
                continue
            outlines, _ = on_page_shapes(region.rings, AFRICA)
            inside = np.zeros(len(_where(words[region.name.upper()])), bool)
            for ring in outlines:
                inside |= holds_points(ring, _where(words[region.name.upper()]))
            assert inside.all(), region.name

    def test_a_number_goes_in_a_country_by_its_code(self) -> None:
        """`called` finds a country by code or by name, and letters what it is given in place of the name."""
        numbers = {"DZA": "44", "Egypt": "105"}
        words = _by_text(Names(AFRICA, ("Algeria", "EGY"), called=numbers))
        assert words.keys() == {"44", "105"}
        outlines, _ = on_page_shapes(AFRICA.found("DZA").rings(), AFRICA)
        assert holds_points(max(outlines, key=len), _where(words["44"])).all()

    def test_the_nations_of_a_country(self) -> None:
        """The parts of the United Kingdom are named as countries are when they are what the names are kept to."""
        britain = MapPanel.of(BOX, "GBR")
        words = _by_text(Names(britain, "countries", within=parts_of("GBR")))
        assert {"SCOTLAND", "WALES", "ENGLAND"} <= words.keys()

    def test_the_roomiest_place_for_a_box(self) -> None:
        """In a hall with a wide wing the wide box goes in the wing and the tall one in the hall, each as large as fits."""
        corners = [(0, 0), (40, 0), (40, 160), (240, 160), (240, 200), (0, 200)]
        hall = np.array(corners, np.float64)
        wide, times = roomiest([hall], 20, 4)
        assert times == pytest.approx(10, rel=0.08)
        assert wide[1] == pytest.approx(180, abs=3)
        tall, times = roomiest([hall], 4, 20)
        assert times == pytest.approx(10, rel=0.08)
        assert tall[0] == pytest.approx(20, abs=3)


class TestAskedFor:
    """What is asked for by name, and what is not there."""

    def test_a_feature_or_a_country_by_name(self) -> None:
        """A list may mix them, and a range of another continent is not on the map and not lettered."""
        words = _by_text(Names(AFRICA, ("Sahara", "Mozambique Channel", "Nigeria", "Andes")))
        assert words.keys() == {"SAHARA", "Mozambique Channel", "NIGERIA"}

    def test_what_is_asked_for_twice_is_lettered_once(self) -> None:
        """The Sahara is a desert too, and Egypt a country."""
        asked = ("Sahara", "deserts", "Egypt", "countries", "EGY")
        texts = [word.text for word in Names(AFRICA, asked).drawn(COPPER_ENGRAVING).words]
        assert texts.count("SAHARA") == 1
        assert texts.count("EGYPT") == 1

    def test_a_country_that_is_an_island_too(self) -> None:
        """A number asked for by the name of Iceland or of Ireland is level inside the country, as one asked for by its code is."""
        europe = MapPanel.between(BOX, lngs=(-10.5, 40), lats=(35.5, 70.5))
        numbers = {"ISL": "28", "IRL": "271"}
        by_code = _by_text(Names(europe, [*numbers], called=numbers))
        names = {"Iceland": "28", "Ireland": "271"}
        by_name = _by_text(Names(europe, [*names], called=names))
        assert by_name.keys() == {"28", "271"}
        for number, word in by_name.items():
            assert word.anchor is not None
            assert word.anchor == by_code[number].anchor

    def test_a_country_of_small_islands_has_its_name_beside_them(self) -> None:
        """Seychelles has no room on its ground, and is lettered along the line of the group, once, whichever way it is asked for."""
        ocean = MapPanel.between(BOX, lngs=(40, 65), lats=(-15, 2))
        for asked in (["Seychelles"], ["islands", "countries"], ["countries", "islands"]):
            words = [word.text for word in Names(ocean, asked).drawn(COPPER_ENGRAVING).words]
            assert words.count("Seychelles") == 1
            assert "SEYCHELLES" not in words

    def test_a_number_is_never_on_another_country(self) -> None:
        """Cyprus is small on a map of Europe: its number is on it or in the sea beside it, and none of it is on Turkey."""
        europe = MapPanel.between((40, 130, 1160, 1230), lngs=(-10.5, 40), lats=(35.5, 70.5))
        numbers = {"Turkey": "471", "Cyprus": "513"}
        manner = replace(COPPER_ENGRAVING, type_px=17.0)
        words = Names(europe, [*numbers], called=numbers).drawn(manner).words
        (cyprus,) = [word for word in words if word.text == "513"]
        turkey, _ = on_page_shapes(europe.found("Turkey").rings(), europe)
        assert not any(holds_points(ring, _where(cyprus)).any() for ring in turkey)

    def test_an_island_that_a_country_is_also_called_by(self) -> None:
        """Great Britain is the island and not the United Kingdom."""
        isles = MapPanel.between(BOX, lngs=(-11, 3), lats=(49, 61))
        words = Names(isles, "Great Britain").drawn(COPPER_ENGRAVING).words
        assert [word.text.casefold() for word in words] == ["great britain"]

    def test_the_figures_of_a_number_are_not_spread(self) -> None:
        """A number that is lettered along a sea is as close as in a line of text."""
        words = _by_text(Names(AFRICA, "Red Sea", called={"Red Sea": "1,200"}))
        assert words["1,200"].tracking == 0

    def test_the_names_of_another_language(self) -> None:
        """What `called` gives a sea is lettered along the same line."""
        (text,) = _by_text(Names(AFRICA, "Red Sea", called={"Red Sea": "Mer Rouge"}))
        assert text == "MER ROUGE"

    def test_within_a_place(self) -> None:
        """Kept to South Africa there are its own ranges and no one else's."""
        words = _by_text(Names(AFRICA, "mountains", within="South Africa"))
        assert words.keys() == {"Drakensberg"}

    def test_what_finds_nothing_is_refused(self) -> None:
        """The message has the nearest name and the kinds; and `called` may not have a name that was not asked for."""
        with pytest.raises(
            ValueError, match=r"'Saharra'; is it 'Sahara'\?; the kinds are continents"
        ):
            Names(AFRICA, "Saharra")
        with pytest.raises(ValueError, match="called has 'Alps'"):
            Names(AFRICA, "deserts", called={"Alps": "Alpen"})

    def test_names_that_another_part_keeps_off_are_told_of_once(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The cities ask where the seas' names are, and the log has one line about the seas."""
        seas = Names(AFRICA, "seas")
        with caplog.at_level(logging.INFO, "pyntpot.atlas"):
            Cities(AFRICA, "Cairo", clear_of=[seas]).drawn(COPPER_ENGRAVING)
            seas.drawn(COPPER_ENGRAVING)
        assert [record.getMessage()[:5] for record in caplog.records] == ["Names"]

    @pytest.mark.parametrize(
        ("which", "level"),
        [("countries", logging.INFO), (["Rwanda"], logging.WARNING)],
        ids=["of a kind", "by name"],
    )
    def test_what_has_no_room_is_told_of(
        self, which: str | list[str], level: int, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Rwanda is too small for its name: one that was asked for by name is a warning, and one of a kind is not."""
        with caplog.at_level(logging.INFO, "pyntpot.atlas"):
            assert "RWANDA" not in _by_text(Names(AFRICA, which))
        (record,) = caplog.records
        assert record.levelno == level
        assert "have no room on this map" in record.getMessage()

    def test_a_number_that_has_no_room_is_told_of_with_its_country(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A number of the caller's is missed as a name asked for is, and the log says whose it was."""
        with caplog.at_level(logging.WARNING, "pyntpot.atlas"):
            Names(AFRICA, "countries", called={"RWA": "14 million"}).drawn(COPPER_ENGRAVING)
        (record,) = caplog.records
        assert record.getMessage().endswith("left out: Rwanda (14 million)")
