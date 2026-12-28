"""The rivers and the water-lines of the engraved maps: which way water runs, how wide it is drawn, and what is ringed."""

from typing import Any

import numpy as np
import pytest

from pyntpot import atlas

from support.examples import load_script
from support.pictures import PICTURES_DIR

RELIEF = PICTURES_DIR / "data" / "atlas" / "relief-world.npz"


@pytest.fixture(scope="module")
def on() -> atlas.MapPanel:
    """Africa on a page, small."""
    return atlas.MapPanel.between((0, 0, 900, 1000), lngs=(-18, 52), lats=(-36, 38))


@pytest.fixture(scope="module")
def rivers(on) -> list[Any]:
    """The rivers of Africa, one pixel wide at a source and six at the most."""
    kit = load_script(PICTURES_DIR / "river_kit.py", "river_kit_read")
    with np.load(RELIEF) as held:
        relief = atlas.Surface.over(tuple(held["box"].tolist()), held["height"].astype(float))
    return kit["rivers_on"](on, (-18.0, -35.5, 51.5, 33.0), relief, least=1.0, most=6.0)


@pytest.fixture(scope="module")
def land() -> dict[str, Any]:
    """The helper for coasts and letters."""
    return load_script(PICTURES_DIR / "engraved_land_kit.py", "engraved_land_kit_read")


def _wide(on, rivers, lng: float, lat: float) -> float:
    """How wide the river nearest a place is there."""
    place = on.at(lng, lat)[0]
    river = min(rivers, key=lambda river: np.hypot(*(river.line - place).T).min())
    return float(river.wide[np.hypot(*(river.line - place).T).argmin()])


class TestRivers:
    """Width follows the length of water upstream, whichever way the outlines run."""

    def test_every_length_widens_down_the_stream(self, rivers):
        """No river is narrower at its foot than at its head."""
        assert all((np.diff(river.wide) >= 0).all() for river in rivers)

    def test_the_congo_is_wider_than_the_ubangi_that_joins_it(self, on, rivers):
        """The Congo at its northern bend is over the Ubangi at Bangui, though the outlines run up one and down the other."""
        assert _wide(on, rivers, 22.0, 2.1) > _wide(on, rivers, 18.6, 4.3)

    def test_the_nile_is_the_widest_at_cairo(self, on, rivers):
        """The longest river ends widest, and is wider there than below its lakes."""
        cairo = _wide(on, rivers, 31.2, 30.0)
        assert cairo > _wide(on, rivers, 31.65, 9.5)
        assert cairo > 0.95 * max(float(river.wide.max()) for river in rivers)


class TestWaterLines:
    """The lines off a shore stay in the frame, and ring only what is large."""

    def _sea(self) -> np.ndarray:
        """A page of sea with a broad island and a rock."""
        dry = np.zeros((300, 300), np.float32)
        dry[100:200, 60:140] = 1
        dry[60:63, 240:243] = 1
        return dry

    def test_a_rock_has_no_ring_far_out(self, land):
        """At 30 pixels out the broad island has a line and the rock has none."""
        (lines,) = land["coast_lines"](self._sea(), (0, 0, 600, 600), (30.0,))
        assert lines
        assert max(float(line[:, 0].max()) for line in lines) < 340

    def test_land_cut_by_the_frame_has_no_line_along_it(self, land):
        """Where the frame crosses the island no water-line follows the cut."""
        (lines,) = land["coast_lines"](self._sea(), (200, 0, 600, 600), (12.0,))
        assert all((line[:, 0] > 200).all() for line in lines)
        inland = [line[(line[:, 1] > 220) & (line[:, 1] < 380)] for line in lines]
        assert all((line[:, 0] > 280).all() for line in inland)

    def test_a_line_stops_at_what_is_taken(self, land):
        """A line across a masked square comes back as two, clear of it."""
        taken = np.zeros((100, 100), np.float32)
        taken[:, 40:60] = 1
        pieces = land["clear_of"]([np.array([(0.0, 100.0), (199.0, 100.0)])], taken)
        assert len(pieces) == 2
        assert pieces[0][:, 0].max() <= 80
        assert pieces[1][:, 0].min() >= 120
