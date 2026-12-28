"""The frame of a map with its degrees."""

import logging
import re

import numpy as np
import pytest

from pyntpot.atlas import DegreeFrame, MapPanel, Mercator
from pyntpot.charts import COPPER_ENGRAVING
from pyntpot.letters import Setting

BOX = (100.0, 100.0, 1100.0, 900.0)
SEA = MapPanel.between(BOX, lngs=(-6, 37), lats=(30, 46), projection=Mercator())


def _figures(words: list[Setting], axis: int, near: float) -> dict[str, float]:
    """The figures on one side of the frame, each with how far along the side it is."""
    placed = [(word, word.anchor) for word in words if word.anchor is not None]
    return {word.text: at[1 - axis] for word, at in placed if abs(at[axis] - near) < 60}


class TestFigures:
    """A figure at each meridian and each parallel."""

    def test_they_stand_where_the_lines_leave_the_map(self) -> None:
        """Along the top of a map of Mercator's each is over its meridian, and along the left each is level with its parallel."""
        words = [*DegreeFrame(SEA, every=5).drawn(COPPER_ENGRAVING).words]
        top = _figures(words, 1, 70)
        assert {"5° W", "0°", "5° E", "35° E"} <= top.keys()
        assert top["0°"] == pytest.approx(SEA.at(0, 40)[0][0], abs=0.5)
        assert top["35° E"] == pytest.approx(SEA.at(35, 40)[0][0], abs=0.5)
        left = _figures(words, 0, 80)
        assert {"30° N", "45° N"} <= left.keys()
        # The figure's middle is level with the line, and its foot is lower by half its height.
        assert 3 < left["40° N"] - SEA.at(10, 40)[0][1] < 12

    def test_on_a_map_that_leans_the_top_is_not_the_foot(self) -> None:
        """On a map of South America 40 degrees west leaves the top in one place and the foot in another, each where the map has it."""
        panel = MapPanel.of(BOX, "South America")
        words = [*DegreeFrame(panel, every=20).drawn(COPPER_ENGRAVING).words]
        for near, edge in ((70, BOX[1]), (935, BOX[3])):
            along = _figures(words, 1, near)["40° W"]
            assert panel.read([[along, edge]])[0][0] == pytest.approx(-40, abs=0.2)
        assert abs(_figures(words, 1, 70)["40° W"] - _figures(words, 1, 935)["40° W"]) > 20

    def test_across_the_line_opposite_greenwich(self) -> None:
        """170 east is followed by 180, which is neither, and by 170 west."""
        pacific = MapPanel.between(BOX, lngs=(165, 195), lats=(-20, 4))
        words = [*DegreeFrame(pacific).drawn(COPPER_ENGRAVING).words]
        top = _figures(words, 1, 70)
        assert top["170° E"] < top["180°"] < top["170° W"]
        assert {"0°", "10° S"} <= _figures(words, 0, 80).keys()

    def test_figures_that_would_touch_are_left_out_and_told_of(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """With one for each degree there is no room for all, and the log says how many are left out."""
        with caplog.at_level(logging.WARNING, "pyntpot.atlas"):
            words = [*DegreeFrame(SEA, every=1).drawn(COPPER_ENGRAVING).words]
        assert "a larger every has room for all" in caplog.text
        top = sorted(_figures(words, 1, 70).values())
        assert min(np.diff(top)) > 40


class TestBars:
    """The dark bars between the two lines."""

    def test_they_are_dark_by_turns(self) -> None:
        """From 0 to 5 degrees east it is dark, from 5 to 10 it is bare, and so on along the top and the foot alike."""
        bars = DegreeFrame(SEA, every=5, wide_px=10).drawn(COPPER_ENGRAVING).lines[2].lines
        for level in (95.0, 905.0):
            along = sorted(bar[:, 0].tolist() for bar in bars if (bar[:, 1] == level).all())
            starts = [round(float(SEA.read([[bar[0], 500]])[0][0]), 1) for bar in along]
            ends = [round(float(SEA.read([[bar[1], 500]])[0][0]), 1) for bar in along]
            assert starts[1:] == [0, 10, 20, 30]
            assert ends[:4] == [-5, 5, 15, 25]

    def test_a_mark_at_the_corner_leaves_no_sliver(self) -> None:
        """Where the map ends on a marked degree the last bar ends at the corner."""
        square = MapPanel.between(BOX, lngs=(0, 25), lats=(-10, 9.9), projection=Mercator())
        bars = DegreeFrame(square, every=5).drawn(COPPER_ENGRAVING).lines[2].lines
        assert min(np.hypot(*(bar[1] - bar[0])) for bar in bars) > 5


class TestRefusals:
    """What has no degrees to mark."""

    @pytest.mark.parametrize(
        "panel",
        [
            MapPanel.world(BOX),
            MapPanel.globe(BOX, over=(15, 20)),
            MapPanel.about(BOX, (0, -90), 32),
        ],
        ids=["the world", "a globe", "a pole"],
    )
    def test_a_round_map_is_refused(self, panel: MapPanel) -> None:
        """It does not fill its box, and the message says what does its edge."""
        with pytest.raises(ValueError, match="Graticule draws its lines and its edge"):
            DegreeFrame(panel)

    def test_a_spacing_or_a_width_of_nothing_is_refused(self) -> None:
        """Each message has the number."""
        with pytest.raises(ValueError, match="got 0"):
            DegreeFrame(SEA, every=0)
        with pytest.raises(ValueError, match="wide_px is over 0, got -2"):
            DegreeFrame(SEA, wide_px=-2)

    def test_figures_with_no_room_beside_the_map_are_told_of(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A map that begins 40 pixels in has its latitudes cut, the log says where it should begin, and there nothing is said."""

        def sea(left: float) -> DegreeFrame:
            """The same sea, its map so far in from the left of the sheet."""
            box = (left, 60.0, 900.0, 700.0)
            return DegreeFrame(MapPanel.between(box, lngs=(-6, 37), lats=(30, 46)))

        with caplog.at_level(logging.WARNING, "pyntpot.atlas"):
            sea(40.0).drawn(COPPER_ENGRAVING)
            found = re.search(r"begins at \(40, 60\), and \((\d+), 60\) leaves", caplog.text)
            assert found is not None
            caplog.clear()
            sea(float(found[1])).drawn(COPPER_ENGRAVING)
        assert not caplog.messages

    def test_how_far_out_it_goes(self) -> None:
        """Every figure is inside the reach that a caller leaves round the box."""
        frame = DegreeFrame(SEA, every=5)
        reach = frame.reach_px(COPPER_ENGRAVING)
        for word in frame.drawn(COPPER_ENGRAVING).words:
            assert word.anchor is not None
            assert BOX[0] - reach < word.anchor[0] < BOX[2] + reach
            assert BOX[1] - reach < word.anchor[1] < BOX[3] + reach
