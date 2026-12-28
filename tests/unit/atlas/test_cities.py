"""The cities of the carried set, and how a map marks and names them."""

import json
import logging
import math
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from pyntpot.atlas import Cities, City, MapPanel, Names, Regions, cities, parts_of
from pyntpot.atlas.lettering_room import word_discs
from pyntpot.charts import COPPER_ENGRAVING, Drawn

BOX = (20.0, 20.0, 1420.0, 1020.0)
MEDITERRANEAN = MapPanel.between(BOX, lngs=(-6, 37), lats=(30, 46))
FACE = COPPER_ENGRAVING.faces.words


def _names(drawn: Drawn) -> list[str]:
    """What is lettered."""
    return [word.text for word in drawn.words]


class TestByName:
    """A city by its name."""

    @pytest.mark.parametrize(
        ("name", "at", "country"),
        [
            ("Cardiff", (-3.2, 51.5), "United Kingdom"),
            ("Copenhagen", (12.6, 55.7), "Denmark"),
            ("København", (12.6, 55.7), "Denmark"),
            ("st petersburg", (30.3, 59.9), "Russia"),
            ("Hyderabad, PAK", (68.4, 25.4), "Pakistan"),
            ("Hyderabad, India", (78.5, 17.4), "India"),
            ("Suzhou, Jiangsu", (120.6, 31.3), "China"),
            ("Maradi", (7.1, 13.5), "Niger"),
            ("Laredo", (-99.5, 27.5), "United States"),
        ],
    )
    def test_a_city_is_found_where_an_atlas_has_it(
        self, name: str, at: tuple[float, float], country: str
    ) -> None:
        """By its English name or its own, in any case, and with its country or its province where two have the name."""
        (city,) = cities(name)
        assert city.at == pytest.approx(at, abs=0.1)
        assert city.country == country

    @pytest.mark.parametrize(
        ("name", "told"),
        [
            ("Hyderabad", "'Hyderabad, India' or 'Hyderabad, Pakistan'"),
            ("Yulin", "'Yulin, Guangxi' or 'Yulin, Shaanxi'"),
            ("Hyderabad, France", "no Hyderabad of the set is in 'France'"),
            ("Mombassa", "is it 'Mombasa'"),
        ],
    )
    def test_a_name_that_is_not_enough_is_refused(self, name: str, told: str) -> None:
        """The message has what to ask for."""
        with pytest.raises(ValueError, match=told):
            cities(name)

    def test_a_city_goes_with_its_ground(self) -> None:
        """Sevastopol is in Ukraine, or in Russia where that is asked for, and Hargeisa goes with Somaliland."""
        assert cities("Sevastopol")[0].country == "Ukraine"
        assert cities("Sevastopol", disputed="held")[0].country == "Russia"
        moved = cities("Hargeisa", disputed={"Somaliland": "Somalia"})
        assert moved[0].country == "Somalia"

    def test_capitals_are_those_of_today(self) -> None:
        """Astana, Dodoma and Yamoussoukro are capitals, and Yangon and Johannesburg are not."""
        capitals = {city.name for city in cities() if city.capital}
        assert {"Astana", "Dodoma", "Yamoussoukro", "Kyiv", "London"} <= capitals
        assert not {"Yangon", "Abidjan", "Dar es Salaam", "Johannesburg"} & capitals

    def test_the_ranks_are_as_the_docs_say(self) -> None:
        """There are 27 cities of rank 0, 68 to rank 1, 186 to rank 2, 522 to rank 3 and 1,128 to rank 4."""
        ranks = np.array([city.rank for city in cities()])
        assert [(ranks <= n).sum() for n in range(5)] == [27, 68, 186, 522, 1128]


class TestOnAMap:
    """The dots and the names."""

    def test_no_name_is_on_another_or_on_a_dot(self) -> None:
        """Of the Mediterranean's cities no two names come within a hair of one another, and each is on the map."""
        drawn = Cities(MEDITERRANEAN, rank=4).drawn(COPPER_ENGRAVING)
        discs = [word_discs(word, FACE) for word in drawn.words]
        assert len(discs) > 40
        for n, one in enumerate(discs):
            assert (one[:, :2] > BOX[:2]).all()
            assert (one[:, :2] < BOX[2:]).all()
            for other in discs[n + 1 :]:
                apart = np.hypot(*(one[:, None, :2] - other[None, :, :2]).transpose(2, 0, 1))
                assert (apart > one[:, None, 2] + other[None, :, 2]).all()
        dots = np.array([ring.mean(axis=0) for ring in drawn.lines[0].lines])
        for one in discs:
            assert (np.hypot(*(dots[:, None] - one[None, :, :2]).transpose(2, 0, 1)) > 6).all()

    def test_a_port_is_named_at_sea(self) -> None:
        """Barcelona's name is to the east of its dot, and Algiers' above."""
        drawn = Cities(MEDITERRANEAN, ["Barcelona", "Algiers"]).drawn(COPPER_ENGRAVING)
        barcelona, algiers = (
            next(word for word in drawn.words if word.text == name)
            for name in ("Barcelona", "Algiers")
        )
        assert barcelona.anchor is not None
        assert algiers.anchor is not None
        assert barcelona.align == "start"
        assert barcelona.anchor[0] > MEDITERRANEAN.at(2.2, 41.4)[0][0]
        assert algiers.anchor[1] < MEDITERRANEAN.at(3.0, 36.8)[0][1]

    def test_within_a_country_there_are_only_its_own(self, tmp_path: Path) -> None:
        """Of Italy's to rank 3 there are four, of Scotland's no English town, and a caller's own region has those on its ground."""
        assert {c.name for c in Cities(MEDITERRANEAN, within="Italy", rank=3).shown} == {
            *("Rome", "Milan", "Naples", "Palermo")
        }
        britain = MapPanel.of(BOX, "GBR")
        scots = Cities(britain, within=parts_of("GBR").only("Scotland"), rank=7).shown
        assert {"Edinburgh", "Glasgow", "Aberdeen"} <= {city.name for city in scots}
        assert not {"London", "Newcastle upon Tyne", "Belfast"} & {city.name for city in scots}
        square = [[9.0, 44.0], [9.0, 46.0], [12.0, 46.0], [12.0, 44.0], [9.0, 44.0]]
        shape = {"type": "Polygon", "coordinates": [square]}
        file = tmp_path / "po.geojson"
        po = {"type": "Feature", "properties": {"name": "The Po"}, "geometry": shape}
        file.write_text(json.dumps({"type": "FeatureCollection", "features": [po]}))
        own = Regions.read(file, name="name")
        assert [c.name for c in Cities(MEDITERRANEAN, within=own, rank=3).shown] == ["Milan"]

    def test_of_two_with_one_name_the_one_on_the_map_is_meant(self) -> None:
        """Valencia is Spain's here, and with both on the map the name is refused."""
        (city,) = Cities(MEDITERRANEAN, "Valencia").shown
        assert city.country == "Spain"
        both = MapPanel.world(BOX)
        with pytest.raises(ValueError, match="'Valencia, Venezuela' or 'Valencia, Spain'"):
            Cities(both, "Valencia")

    def test_a_city_that_is_not_on_the_map_is_refused(self) -> None:
        """The message has its name; and a rank under 0 is refused too."""
        with pytest.raises(ValueError, match="London is not on this map"):
            Cities(MEDITERRANEAN, ["Rome", "London"])
        with pytest.raises(ValueError, match="got -1"):
            Cities(MEDITERRANEAN, rank=-1)

    def test_a_town_of_the_callers_own(self) -> None:
        """A place that the set hasn't got is given as a city, and a map with none to show is blank."""
        ronda = City("Ronda", (-5.2, 36.7))
        assert _names(Cities(MEDITERRANEAN, [ronda]).drawn(COPPER_ENGRAVING)) == ["Ronda"]
        ocean = MapPanel.between(BOX, lngs=(-150, -130), lats=(-60, -45))
        assert not Cities(ocean, rank=8).drawn(COPPER_ENGRAVING).words

    def test_a_name_with_no_room_is_told_of(self, caplog: pytest.LogCaptureFixture) -> None:
        """Of 12 towns in one place some have none: they are in the log as a warning, and neither their dots nor their names are drawn."""
        crowd = [City(f"Little Town {n}", (10 + n / 10, 40.0)) for n in range(12)]
        with caplog.at_level(logging.INFO, "pyntpot.atlas"):
            drawn = Cities(MEDITERRANEAN, crowd).drawn(COPPER_ENGRAVING)
        (record,) = caplog.records
        assert record.levelno == logging.WARNING
        assert f"{12 - len(drawn.words)} have no room" in record.getMessage()
        dots = {tuple(ring[:-1].mean(axis=0).round(1)) for ring in drawn.lines[0].lines}
        assert len(dots) == len(drawn.words)

    def test_a_name_spares_the_dot_of_a_lesser_city(self) -> None:
        """Level with its dot Glasgow's name would be over Edinburgh's, and Birmingham's over Coventry's, so each goes elsewhere and all are there."""
        isles = MapPanel.between((90, 70, 1110, 1450), lngs=(-10.8, 2.2), lats=(49.8, 60.95))
        words = Cities(isles, rank=7).drawn(replace(COPPER_ENGRAVING, type_px=17.0)).words
        names = {"Glasgow", "Edinburgh", "Birmingham", "Coventry"}
        assert names <= {word.text for word in words}

    def test_a_name_keeps_off_the_shore_of_a_lake(self) -> None:
        """Belfast's is on the side of its dot away from Lough Neagh."""
        ulster = MapPanel.between((90, 70, 1110, 1450), lngs=(-10.8, 2.2), lats=(49.8, 60.95))
        (word,) = Cities(ulster, "Belfast").drawn(replace(COPPER_ENGRAVING, type_px=17.0)).words
        assert word.align == "start"

    def test_names_keep_off_the_words_of_other_parts(self) -> None:
        """Beside the names of the seas some cities' names move, and none is on a sea's."""
        seas = Names(MEDITERRANEAN, "seas")
        drawn = Cities(MEDITERRANEAN, rank=4, clear_of=[seas]).drawn(COPPER_ENGRAVING)
        taken = np.concatenate([word_discs(w, FACE) for w in seas.drawn(COPPER_ENGRAVING).words])
        for word in drawn.words:
            own = word_discs(word, FACE)
            off = np.hypot(*(own[:, None, :2] - taken[None, :, :2]).transpose(2, 0, 1))
            assert (off > own[:, None, 2] + taken[None, :, 2]).all()

    def test_a_capital_has_a_ring(self) -> None:
        """Rome's mark goes further out than Istanbul's, which is the larger city."""
        spans = []
        for name in ("Rome", "Istanbul"):
            rings = Cities(MEDITERRANEAN, name).drawn(COPPER_ENGRAVING).lines[0].lines
            spans.append(max(math.dist(ring[0], ring[16]) for ring in rings))
        assert spans[0] > 1.5 * spans[1]
