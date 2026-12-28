"""What follows a shore: water-lines off it, and a band of colour along its inside."""

import numpy as np
import pytest

from pyntpot.atlas import Lakes, Land, MapPanel, Sea
from pyntpot.atlas.standing import holds_points
from pyntpot.charts import COPPER_ENGRAVING, Drawn, Tone
from pyntpot.charts.water_lines import distance_out

BOX = (20.0, 20.0, 820.0, 620.0)
ICELAND = MapPanel.of(BOX, "ISL")


def _rings(part: Sea | Lakes) -> list[list[np.ndarray]]:
    """The water-lines of a part, for each distance out."""
    return [list(each.lines) for each in part.drawn(COPPER_ENGRAVING).lines]


def _coast(panel: MapPanel, of: str) -> np.ndarray:
    """Points close together along the coast of some land."""
    lines = Land(panel, of=of, borders=None, lakes=False).drawn(COPPER_ENGRAVING).lines[0].lines
    fine = [
        np.stack([np.interp(np.arange(0, len(line), 0.02), range(len(line)), xy) for xy in line.T])
        for line in lines
    ]
    return np.concatenate([line.T for line in fine])


def _strength(drawn: Drawn, point: np.ndarray, colour: str = "") -> float:
    """How strong the band of a colour is at a point of the page, which is not at all where the colour's shapes are not."""
    paint = next(each for each in drawn.colours if colour in {"", each.colour})
    tone = paint.strength
    assert isinstance(tone, Tone)
    if not any(holds_points(ring, point[None])[0] for ring in paint.shapes):
        return 0.0
    rows, columns = tone.values.shape
    left, top, right, foot = tone.box
    row = int((point[1] - top) / (foot - top) * rows)
    return float(tone.values[row, int((point[0] - left) / (right - left) * columns)])


class TestWaterLines:
    """The lines that shade the sea."""

    def test_each_line_is_as_far_out_as_it_is_told_to_be(self) -> None:
        """Round Iceland the points of the first are 7 pixels off its coast and those of the third 25, but for a few where a fjord is smoothed."""
        coast = _coast(ICELAND, "ISL")
        rings = _rings(Sea(ICELAND, "", lined=3))
        assert len(rings) == 3
        for n, lines in enumerate(rings, start=1):
            points = np.concatenate(lines)[::5]
            off = np.hypot(*(points[:, None] - coast[None, ::3]).transpose(2, 0, 1)).min(axis=1)
            assert np.quantile(np.abs(off - distance_out(n)), 0.95) < 2.5

    def test_the_edge_of_a_map_is_no_shore(self) -> None:
        """A map of open ocean has no line, square or round, and no line of a globe is past its edge."""
        ocean = MapPanel.between(BOX, lngs=(-150, -130), lats=(-60, -45))
        assert not _rings(Sea(ocean, "", lined=6))
        assert not _rings(Sea(MapPanel.about(BOX, (-140, -52), 6), "", lined=6))
        globe = MapPanel.globe(BOX, over=(100, 5))
        middle = np.array([420.0, 320.0])
        for line in (line for some in _rings(Sea(globe, "", lined=4)) for line in some):
            assert np.hypot(*(line - middle).T).max() < 301

    def test_a_ring_has_another_inside_it_and_a_speck_has_none(self) -> None:
        """Of the Pacific's islands those too small have no ring, and each ring round land past the first has the one before it."""
        panel = MapPanel.between(BOX, lngs=(155, 190), lats=(-30, 0))
        land = np.array(
            [ring[0] for ring in Sea(panel, "#204080").drawn(COPPER_ENGRAVING).colours[0].holes]
        )
        rings = _rings(Sea(panel, "", lined=5))
        closed = [[line for line in at if np.abs(line[0] - line[-1]).max() < 1] for at in rings]
        round_land = [[line for line in at if holds_points(line, land).any()] for at in closed]
        assert len(round_land[0]) < len(land) / 2
        assert round_land[1]
        for before, after in zip(rings, round_land[1:], strict=False):
            for ring in after:
                assert any(holds_points(ring, line[:1])[0] for line in before)

    def test_no_colour_leaves_the_lines(self) -> None:
        """A sea or a lake of no colour has its lines alone, and one of no lines its colour alone."""
        africa = MapPanel.of(BOX, "Tanzania")
        for part in (Sea(africa, "", lined=2), Lakes(africa, "", lined=1, of="Lake Victoria")):
            drawn = part.drawn(COPPER_ENGRAVING)
            assert not drawn.colours
            assert drawn.lines
        assert not Sea(africa).drawn(COPPER_ENGRAVING).lines
        with pytest.raises(ValueError, match="lined is -1"):
            Sea(africa, lined=-1)
        with pytest.raises(ValueError, match="lined is -1"):
            Lakes(africa, lined=-1)


class TestEdging:
    """Colour in a band along the inside of land."""

    def test_the_colour_is_whole_at_the_shore_and_gone_past_the_band(self) -> None:
        """Along Iceland's coast the strength is the one asked for, and 30 pixels in, past a band of 20, there is none."""
        drawn = Land(ICELAND, "#c06030", strength=0.8, edged_px=20).drawn(COPPER_ENGRAVING)
        coast = _coast(ICELAND, "ISL")
        paint = [_strength(drawn, point) for point in coast[::97]]
        assert max(paint) == pytest.approx(0.8)
        assert np.median([each for each in paint if each]) > 0.75
        inland = ICELAND.at([-19.0, -18.0, -16.5], [65.0, 64.8, 65.0])
        for point in inland:
            assert np.hypot(*(coast - point).T).min() > 30
            assert _strength(drawn, point) == 0

    def test_countries_of_two_colours_have_a_band_each_at_their_border(self) -> None:
        """Beside the 49th parallel Canada's colour is whole on one side and that of the United States on the other; in one colour there is none."""
        panel = MapPanel.between(BOX, lngs=(-115, -95), lats=(42, 56))
        north, south = panel.at([-105.0, -105.0], [49.1, 48.9])
        colours = ("#c06030", "#3060c0")
        two = Land(panel, colours, of=["CAN", "USA"], edged_px=24).drawn(COPPER_ENGRAVING)
        found = {(_strength(two, north, c) > 0.9, _strength(two, south, c) > 0.9) for c in colours}
        assert (True, False) in found
        assert (False, True) in found
        one = Land(panel, colours[0], of=["CAN", "USA"], edged_px=24).drawn(COPPER_ENGRAVING)
        assert _strength(one, north) == _strength(one, south) == 0

    def test_the_horizon_has_no_band(self) -> None:
        """Where the Sahara goes over the edge of a globe there is none of the colour that its coast has."""
        globe = MapPanel.globe(BOX, over=(100, 5))
        drawn = Land(globe, "#c06030", edged_px=12).drawn(COPPER_ENGRAVING)
        desert, coast = globe.at([16.0, 79.9], [20.0, 13.3])
        assert np.hypot(*(desert - (420, 320))) > 295
        assert _strength(drawn, desert) == 0
        assert _strength(drawn, coast) > 0.9

    def test_a_band_of_less_than_no_width_is_refused(self) -> None:
        """The message has the width."""
        with pytest.raises(ValueError, match="edged_px is -4"):
            Land(ICELAND, edged_px=-4)
