"""Bridges: the water stops short of a road mapped as a bridge, off by default."""

import dataclasses
import shutil
from typing import Any

import numpy as np
import pytest

from pyntpot.maps.basemap import Bridge, Line, River, Road
from pyntpot.maps.cache import Cache
from pyntpot.maps.layers import BasemapInputs, build_basemap
from pyntpot.maps.painter.bridges import decks, lay_bridges, parapets
from pyntpot.maps.painter.job import PaintJob, PlateStack
from pyntpot.maps.painter.pen import pen_groups
from pyntpot.maps.painter.plates import _wash_plate
from pyntpot.maps.style import Style
from pyntpot.maps.track import Track

from .jobs import tiny_job
from support.paths import FIXTURES, OXFORD_KEY, Y_FENNI_KEY

SCALE = 2.0
#: A road straight across a plate 200 by 100, and a river 20 px wide down its middle.
ROAD = np.array([[0.0, 50.0], [199.0, 50.0]])
#: The mapped bridge: shorter than the painted river, as a real one is.
PIECE = np.array([[96.0, 50.0], [104.0, 50.0]])

#: The river and the road of the tiny card, which cross at 160, 120 metres.
RIVER: Line = tuple((160.0, float(y)) for y in range(10, 231, 20))
CROSSING: Line = tuple((float(x), 120.0) for x in range(20, 301, 20))


def _wet(*columns: tuple[int, int]) -> np.ndarray:
    """A plate wet between each pair of columns."""
    wet = np.zeros((100, 200), bool)
    for a, b in columns:
        wet[:, a:b] = True
    return wet


class TestDecks:
    """Which stretch of which road a mapped bridge carries."""

    def test_a_deck_spans_the_painted_river_and_not_the_mapped_length(self) -> None:
        """An 8 px bridge over a river painted 20 px wide gives a deck from bank to bank."""
        (deck,) = decks([ROAD], [PIECE], _wet((90, 110)), SCALE)
        assert (deck[0, 0], deck[-1, 0]) == pytest.approx((86.0, 113.0), abs=1.0)
        assert (deck[:, 1] == 50.0).all()

    def test_a_bridge_over_two_channels_has_a_deck_on_each(self) -> None:
        """One mapped piece across two channels and the island between breaks both."""
        piece = np.array([[60.0, 50.0], [140.0, 50.0]])
        found = decks([ROAD], [piece], _wet((70, 85), (115, 130)), SCALE)
        assert [round(float(deck[:, 0].mean())) for deck in found] == [77, 122]

    def test_a_dry_bridge_has_no_deck(self) -> None:
        """A bridge over a railway crosses no painted water."""
        assert decks([ROAD], [PIECE], _wet(), SCALE) == []

    def test_a_deck_does_not_follow_a_river_beside_the_road(self) -> None:
        """Where road and river share a valley, the deck stops a short way past the bridge."""
        (deck,) = decks([ROAD], [PIECE], np.ones((100, 200), bool), SCALE)
        assert len(deck) <= 8 + 2 * (10 + 2) * SCALE + 2

    def test_a_bridge_with_no_drawn_road_by_it_has_no_deck(self) -> None:
        """A bridge whose own road was left off the map does not break the water at another."""
        away = PIECE + np.array([0.0, 30.0])
        assert decks([ROAD], [away], _wet((90, 110)), SCALE) == []
        assert decks([], [PIECE], _wet((90, 110)), SCALE) == []

    def test_the_road_along_the_bridge_is_taken_and_not_the_one_it_meets(self) -> None:
        """At a junction on the bank the deck lies on the road the bridge runs along."""
        side = np.array([[96.0, 50.0], [96.0, 0.0]])
        (deck,) = decks([side, ROAD], [PIECE], _wet((90, 110)), SCALE)
        assert np.ptp(deck[:, 0]) > np.ptp(deck[:, 1])

    def test_a_bridge_too_small_for_the_scale_is_left_out(self) -> None:
        """A culvert under one display pixel long is not marked on a map of a whole island."""
        speck = np.array([[99.5, 50.0], [100.5, 50.0]])
        assert decks([ROAD], [speck], _wet((90, 110)), SCALE) == []

    def test_two_pieces_of_one_bridge_share_a_deck(self) -> None:
        """A bridge mapped in two pieces is one deck, with one pair of parapets."""
        pieces = [np.array([[92.0, 50.0], [100.0, 50.0]]), np.array([[100.0, 50.0], [108.0, 50.0]])]
        assert len(decks([ROAD], pieces, _wet((90, 110)), SCALE)) == 1


def test_the_parapets_lie_either_side_and_turn_out_at_the_ends() -> None:
    """Each parapet keeps its offset along the deck and lies further out at each end."""
    deck = np.column_stack([np.arange(41.0), np.full(41, 10.0)])
    for line, side in zip(parapets(deck, 5.0, 2.0), (1.0, -1.0), strict=True):
        off = (line[:, 1] - 10.0) * side
        assert off[20] == pytest.approx(5.0)
        assert off[[0, -1]] == pytest.approx([7.0, 7.0])


def _job(tmp_path, *, gap: float = 3.0, bridged: bool = True, **layers: Any) -> PaintJob:
    """The tiny card with a river, a major road across it, and the road's bridge."""
    base = Style.default()
    style = base.model_copy(
        update={"basemap": dataclasses.replace(base.basemap, bridge_gap_px=gap)}
    )
    held: dict[str, Any] = {
        "rivers": (River(line=RIVER, cls="major", name="Lyn", width_px=5.0, name_width_px=5.0),),
        "roads": (
            Road(line=CROSSING, cls="major", band="major", highway="primary", name="", ref=""),
        ),
        "bridges": (Bridge(line=((150.0, 120.0), (170.0, 120.0)), band="major"),)
        if bridged
        else (),
    }
    return tiny_job(tmp_path, style, **{**held, **layers})


def _plate(job: PaintJob) -> np.ndarray:
    """The wash plate of `job`, painted over a blank stack."""
    return _wash_plate(job, PlateStack.blank(job.shape))


class TestLayBridges:
    """What a bridge does to the wash plate."""

    def test_the_water_is_lifted_beside_the_road_and_nowhere_far(self, tmp_path) -> None:
        """The river is paper just off the road, and unchanged beyond the bridge."""
        before, after = _plate(_job(tmp_path, bridged=False)), _plate(_job(tmp_path))
        # The road runs along row 60 and the river down column 80, painted over columns 69 to 92.
        assert after[64:66, 79:82].mean() > before[64:66, 79:82].mean() + 0.2
        rows, columns = np.nonzero((before != after).any(axis=2))
        assert rows.min() >= 40 and rows.max() <= 80
        assert columns.min() >= 58 and columns.max() <= 104

    def test_the_road_keeps_its_own_ink_on_the_bridge(self, tmp_path) -> None:
        """The road's middle is as light on the bridge as on dry ground, not darkened by water."""
        after = _plate(_job(tmp_path))
        assert after[60, 78:83].mean() == pytest.approx(after[60, 40:50].mean(), abs=0.12)

    @pytest.mark.parametrize(
        "change",
        [{"gap": 0.0}, {"bridged": False}, {"rivers": ()}, {"roads": ()}],
        ids=["gap-off", "no-bridge", "no-water", "no-road"],
    )
    def test_nothing_to_break_gives_the_wash_back_itself(self, tmp_path, change) -> None:
        """With the option off, no bridge, no water or no road, the same array comes back."""
        job = _job(tmp_path, **change)
        rgb = np.full((*job.shape, 3), 0.5, np.float32)
        assert lay_bridges(job, rgb, PlateStack.blank(job.shape), pen_groups(job)) is rgb

    def test_a_road_over_a_lake_is_a_bridge_too(self, tmp_path) -> None:
        """A causeway over a filled lake lifts the lake's wash as it does a river's ink."""
        job = _job(tmp_path, rivers=())
        stack = PlateStack.blank(job.shape)
        stack.water[:, 70:91] = True
        rgb = np.full((*job.shape, 3), 0.5, np.float32)
        out = lay_bridges(job, rgb, stack, pen_groups(job))
        assert out[64, 80].min() > 0.95
        assert (out[20] == rgb[20]).all()


class TestTheRecordedPayloads:
    """The committed payloads already carry the tag, so no fixture is recorded again."""

    @pytest.mark.parametrize(
        ("place", "key"),
        [("oxford", OXFORD_KEY), ("y-fenni", Y_FENNI_KEY)],
        ids=["oxford", "y-fenni"],
    )
    def test_a_basemap_holds_bridges_only_for_a_style_that_draws_them(
        self, tmp_path, place: str, key: str
    ) -> None:
        """The default style's basemap has none, and a gap brings the mapped ones in."""
        work = tmp_path / place
        shutil.copytree(FIXTURES / place, work)
        inputs = BasemapInputs(key, Track.from_gpx(work / "track.gpx"), Cache(work), [])
        base = Style.default()
        drawn = base.model_copy(
            update={"basemap": dataclasses.replace(base.basemap, bridge_gap_px=3.0)}
        )
        off, on = build_basemap(inputs, base), build_basemap(inputs, drawn)
        assert off is not None and on is not None
        assert off.layers.bridges == ()
        assert "major" in {bridge.band for bridge in on.layers.bridges}
        assert dataclasses.replace(on.layers, bridges=()) == off.layers
