"""Land, sea and graticule: what is filled, which lines are drawn and how, and a small map painted."""

from collections.abc import Sequence
from dataclasses import replace

import numpy as np
import pytest

from pyntpot import atlas
from pyntpot.atlas import Discs, Graticule, Land, MapPanel, Sea
from pyntpot.atlas.lakes_on_page import lakes_on
from pyntpot.atlas.land_part import apart
from pyntpot.atlas.standing import holds_points
from pyntpot.charts import COPPER_ENGRAVING, Chart, Coloured, Inked, Note, paint_chart
from pyntpot.ink import filled

BOX = (20.0, 20.0, 620.0, 620.0)
PLAIN = replace(COPPER_ENGRAVING, plate_mark=False)
AFRICA = MapPanel.of(BOX, "Africa")
UKRAINE = MapPanel.of(BOX, "UKR")
WORLD = MapPanel.world(BOX, 11)


def _covered(colours: Sequence[Coloured]) -> np.ndarray:
    """How much of each pixel some shapes fill."""
    out = np.zeros((640, 640), np.float32)
    for each in colours:
        out = np.maximum(out, filled(each.shapes, w=640, h=640, holes=each.holes))
    return out


def _at(panel: MapPanel, lng: float, lat: float) -> tuple[int, int]:
    """The row and the column of the pixel that a place is in."""
    x, y = panel.at(lng, lat)[0]
    return int(y), int(x)


def _broken(part: Land) -> tuple[list[Inked], list[Inked]]:
    """A land's borders: those drawn whole, and those drawn broken."""
    lines = [each for each in part.drawn(PLAIN).lines if each.pen == part.borders]
    return [each for each in lines if not each.dash_px], [each for each in lines if each.dash_px]


def test_a_continent_is_filled_with_no_hole_where_an_enclave_is() -> None:
    """Africa in one colour is as solid at Lesotho as at the Congo, and has a hole there with South Africa alone."""
    whole = _covered(Land(AFRICA, "#c9a24b", of="Africa").drawn(PLAIN).colours)
    alone = _covered(Land(AFRICA, "#c9a24b", of="ZAF").drawn(PLAIN).colours)
    lesotho, kimberley = _at(AFRICA, 28.2, -29.6), _at(AFRICA, 24.8, -28.7)
    assert (whole[lesotho], whole[kimberley]) == (1, 1)
    assert (alone[lesotho], alone[kimberley]) == (0, 1)


def test_land_with_no_colour_is_its_lines() -> None:
    """Land asked for without a colour has coasts and borders, and takes no pot from the parts after it."""
    discs = Discs(AFRICA, ("SDN",), [40], most=40, radius_px=30)
    land, after = Chart((640, 640), [Land(AFRICA), discs], manner=PLAIN).drawn()
    assert not land.colours
    assert land.lines
    assert after.colours[0].colour == "#b3243c"


def test_a_sea_with_no_colour_is_blue_and_takes_no_pot() -> None:
    """Sea asked for without a colour is cerulean and not the manner's crimson, which is left for the discs after it."""
    discs = Discs(AFRICA, ("SDN",), [40], most=40, radius_px=30)
    sea, after = Chart((640, 640), [Sea(AFRICA), discs], manner=PLAIN).drawn()
    assert {each.colour for each in sea.colours} == {"cerulean"}
    assert [each.colour for each in after.colours] == ["#b3243c"]


def test_land_and_sea_fill_the_map_between_them() -> None:
    """Every pixel of the map is land or sea and none is both, but for those that a coast is in."""
    land = _covered(Land(WORLD, "#c9a24b").drawn(PLAIN).colours)
    sea = _covered(Sea(WORLD, "#88aabb").drawn(PLAIN).colours)
    rim = filled([WORLD.rim], w=640, h=640) > 0.99
    assert np.abs((land + sea)[rim] - 1).max() < 0.35
    assert np.abs((land + sea)[rim] - 1).mean() < 0.01


def test_an_inland_sea_is_sea() -> None:
    """The Caspian is coloured with the oceans, though no ocean reaches it."""
    panel = MapPanel.between(BOX, lngs=(40, 60), lats=(34, 50))
    assert _covered(Sea(panel, "#88aabb").drawn(PLAIN).colours)[_at(panel, 51, 40)] == 1


def test_an_island_in_an_inland_sea_is_land() -> None:
    """Ogurja Ada in the Caspian is land and not sea, as an island in an ocean is."""
    panel = MapPanel.between(BOX, lngs=(52, 54.5), lats=(38, 40))
    sea = _covered(Sea(panel, "#88aabb").drawn(PLAIN).colours)
    island = _covered(Land(panel, "#c9a24b").drawn(PLAIN).colours)[_at(panel, 53.05, 38.95)]
    assert (sea[_at(panel, 53.05, 38.95)], island) == (0, 1)


def test_a_map_all_in_an_inland_sea_is_sea() -> None:
    """A box of the Caspian with no shore in it is sea to its edge."""
    panel = MapPanel.between(BOX, lngs=(50.2, 51.2), lats=(41, 42))
    sea = _covered(Sea(panel, "#88aabb").drawn(PLAIN).colours)
    assert sea[_at(panel, 50.7, 41.5)] == 1


def test_a_disputed_border_is_broken_and_no_other_is() -> None:
    """The line across the isthmus of Crimea is broken, and Ukraine's with Poland is whole."""
    settled, disputed = _broken(Land(UKRAINE, of="UKR"))
    isthmus = np.array(_at(UKRAINE, 33.7, 46.1))[::-1]
    poland = np.array(_at(UKRAINE, 24.0, 50.4))[::-1]

    def nearest(lines: list[Inked], place: np.ndarray) -> float:
        """How near some lines come to a place, in pixels."""
        return min(
            np.linalg.norm(line - place, axis=1).min() for each in lines for line in each.lines
        )

    assert nearest(disputed, isthmus) < 12
    assert nearest(settled, isthmus) > 40
    assert nearest(settled, poland) < 25
    assert nearest(disputed, poland) > 40


@pytest.mark.parametrize(
    ("disputed", "drawn"), [("restored", False), ("held", True)], ids=["Ukraine", "Russia"]
)
def test_disputed_lines_drawn_whole_are_borders_or_nothing(disputed, drawn: bool) -> None:
    """With broken=False the isthmus has a whole line when Crimea is another country's, and none when it is Ukraine's."""
    panel = MapPanel.of(BOX, "UKR", disputed=disputed)
    settled, broken = _broken(Land(panel, broken=False))
    assert not broken
    isthmus = np.array(_at(panel, 33.7, 46.1))[::-1]
    near = min(np.linalg.norm(line - isthmus, axis=1).min() for line in settled[0].lines)
    assert (near < 12) == drawn


def test_a_border_is_drawn_once() -> None:
    """No two pieces of the borders of Africa run between the same two points."""
    settled, _ = _broken(Land(AFRICA, of="Africa"))
    ends = [
        (frozenset(tuple(np.round(end, 1)) for end in line[[0, -1]]), len(line))
        for line in settled[0].lines
    ]
    assert len(ends) == len(set(ends))


@pytest.mark.parametrize("disputed", ["restored", "held"])
def test_neighbours_have_colours_that_differ(disputed: atlas.Disputed) -> None:
    """With four colours no two countries that share a border are alike, all over the Earth."""
    every = atlas.countries(disputed=disputed)
    groups = apart(every, 4)
    group_of = {part: n for n, group in enumerate(groups) for part in group.parts}
    owner = {part: n for n, region in enumerate(every) for part in region.parts}
    alike = [
        (left, right)
        for left, right in every.lines.sides.tolist()
        if left in owner
        and right in owner
        and owner[left] != owner[right]
        and group_of[left] == group_of[right]
    ]
    assert not alike
    assert sum(map(len, groups)) == len(every)


def test_two_shores_of_a_strait_have_colours_that_differ() -> None:
    """Countries that share no border and face each other over a narrow sea are not alike either."""
    groups = apart(atlas.countries(), 4)
    for one, other in (
        ("FRA", "GBR"),
        ("DNK", "SWE"),
        ("IRL", "GBR"),
        ("ITA", "TUN"),
        ("JPN", "KOR"),
    ):
        assert [one in group for group in groups] != [other in group for group in groups]


def test_nothing_is_drawn_along_a_cut() -> None:
    """Chukotka and Antarctica are cut where the world is, and no coast runs along the edge of the map."""
    panel = MapPanel.world(BOX, 0)
    drawn = [line for each in Land(panel).drawn(PLAIN).lines for line in each.lines]
    reach = []
    for line in drawn:
        lng, lat = panel.read(line)
        on_it = np.isfinite(lat)  # A dot at the edge may be half over it.
        lng, lat = lng[on_it], lat[on_it]
        at_cut = np.abs(np.abs(lng) - 180) < 0.05
        reach.append(np.abs(np.diff(lat))[at_cut[1:] & at_cut[:-1]].sum())
        assert lat.min(initial=0) > -89
    assert len(drawn) > 200
    assert max(reach) < 0.2


def test_a_coast_can_be_in_dots_and_its_borders_whole() -> None:
    """The dash that is asked for is the coast's alone."""
    lines = Land(UKRAINE, of="UKR", broken=False, coast_dash_px=(1, 5)).drawn(PLAIN).lines
    assert [(each.pen, tuple(each.dash_px)) for each in lines] == [("hair", ()), ("fine", (1, 5))]


def test_an_island_too_small_for_a_coast_is_a_dot() -> None:
    """On a map of the world Nauru is ink a pixel across where it is, and not a speck of colour with none."""
    panel = MapPanel.world(BOX, 180)
    (coast,) = Land(panel, of="NRU").drawn(PLAIN).lines
    (dot,) = coast.lines
    assert np.ptp(dot, axis=0) == pytest.approx([1.2, 1.2])
    assert dot.mean(axis=0) == pytest.approx(panel.at(166.9, -0.5)[0], abs=0.5)


@pytest.mark.parametrize("every", [0, 91, (10, 0)], ids=["none", "over a quarter", "no parallels"])
def test_a_spacing_that_is_no_part_of_the_way_round_is_refused(every) -> None:
    """A graticule of no degrees, or of more than ninety, is refused."""
    with pytest.raises(ValueError, match="over 0 and up to 90 degrees"):
        Graticule(WORLD, every=every)


def test_a_parallel_keeps_its_latitude() -> None:
    """Every point of a graticule over a globe is on a meridian or a parallel of ten degrees."""
    globe = MapPanel.globe(BOX, over=(20, 40))
    lines = Graticule(globe, every=10).drawn(PLAIN).lines[0].lines
    points = np.concatenate([line[1:-1] for line in lines])
    lng, lat = globe.read(points)
    on = np.minimum(np.abs(lng - np.round(lng / 10) * 10), np.abs(lat - np.round(lat / 10) * 10))
    assert np.median(on) < 1e-6
    assert np.quantile(on, 0.95) < 0.1


def test_the_edge_of_a_box_is_ruled_and_a_globes_is_not() -> None:
    """The neat line of a map in a box has a ruler's edge, and the circle of a globe is drawn free."""
    globe = MapPanel.globe(BOX, over=(20, 40))
    hands = [Graticule(panel).drawn(PLAIN).lines[-1].hand for panel in (AFRICA, globe)]
    assert hands == ["ruled", "free"]


def test_a_note_stands_on_a_map() -> None:
    """A note's longitude and latitude are its place, and one on the far side of a globe is refused."""
    globe = MapPanel.globe(BOX, over=(0, 20))
    words = Note(globe, "Timbuktu", (-3, 16.8)).drawn(PLAIN).words
    assert words[0].anchor is not None
    assert np.linalg.norm(words[0].anchor - globe.at(-3, 16.8)[0]) < 60
    with pytest.raises(ValueError, match="not on this map"):
        Note(globe, "Suva", (178.4, -18.1)).drawn(PLAIN)


def test_a_map_is_painted_with_its_land_and_its_sea_where_they_are() -> None:
    """On a small painted globe the Sahara has the land's colour, the Atlantic the sea's, and the corner is bare paper."""
    globe = MapPanel.globe((20, 20, 380, 380), over=(0, 20))
    parts = [Sea(globe, "#3f7fa8"), Land(globe, "#d8a03c"), Graticule(globe, every=30)]
    picture = paint_chart(Chart((400, 400), parts, manner=PLAIN))

    def around(lng: float, lat: float) -> np.ndarray:
        """The colour about a place, the paper's grain evened out."""
        x, y = globe.at(lng, lat)[0].astype(int)
        return picture[y - 5 : y + 6, x - 5 : x + 6].mean(axis=(0, 1))

    sahara, atlantic, bare = around(7, 23), around(-37, 23), picture[4:16, 4:16].mean(axis=(0, 1))
    assert sahara[0] > sahara[2] + 0.1
    assert atlantic[2] > atlantic[0]
    assert bare.min() > sahara.min() + 0.1


def test_a_lake_has_one_shore_and_no_line_across_its_bay() -> None:
    """No line is drawn where Georgian Bay opens from Lake Huron, though the survey has them as two waters."""
    panel = MapPanel.between(BOX, lngs=(-85, -79), lats=(42.5, 47))
    huron = max(lakes_on(panel).water, key=len)
    for lng, lat in ((-82.5, 44.5), (-80.5, 45.0)):
        assert holds_points(huron, panel.at(lng, lat))[0]


def test_a_land_of_the_callers_choosing_has_the_shores_that_are_in_it() -> None:
    """Of Lake Victoria's shore a map of Kenya's land has the end in Kenya, and with no lakes none."""
    panel = MapPanel.of(BOX, ("KEN", "UGA", "TZA"))
    lines = [
        np.concatenate(
            [
                line
                for each in Land(panel, of="KEN", lakes=lakes).drawn(PLAIN).lines
                for line in each.lines
            ]
        )
        for lakes in (True, False)
    ]
    kisumu, mwanza = panel.at([34.3, 32.9], [-0.35, -2.5])
    near = [
        [float(np.hypot(*(each - place).T).min()) for place in (kisumu, mwanza)] for each in lines
    ]
    assert near[0][0] < 12 < near[1][0]
    assert near[0][1] > 40
