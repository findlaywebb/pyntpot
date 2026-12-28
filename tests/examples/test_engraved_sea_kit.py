"""The sea of the engraved chart: its soundings, the lines of its compass, its heavy coast and the names that run inland."""

from typing import Any

import numpy as np
import pytest

from pyntpot import atlas
from pyntpot.letters import Setting

from support.examples import load_script
from support.pictures import PICTURES_DIR

DEPTHS = PICTURES_DIR / "data" / "atlas" / "depths-mediterranean.npz"


@pytest.fixture(scope="module")
def kit() -> dict[str, Any]:
    """The helper."""
    return load_script(PICTURES_DIR / "engraved_sea_kit.py", "engraved_sea_kit_read")


@pytest.fixture(scope="module")
def on() -> atlas.MapPanel:
    """The sea between Sicily and Greece, small."""
    return atlas.MapPanel.between(
        (0, 0, 600, 500), lngs=(14, 23), lats=(34, 40), projection=atlas.Mercator()
    )


class TestSoundings:
    """A figure stands where it was read, clear of the rest."""

    def test_the_calypso_deep_is_where_it_should_be(self, kit):
        """South-west of Greece the grid is over 5,000 metres deep, and Rome is on land."""
        deep, dry = kit["Depths"].read(DEPTHS).at(np.array([21.083, 12.5]), np.array([36.55, 41.9]))
        assert deep == 5090
        assert dry == 0

    def test_each_figure_is_the_depth_of_its_own_place(self, kit, on):
        """What is written is what the grid has under the middle of the figure."""
        depths = kit["Depths"].read(DEPTHS)
        found = kit["sounded"](on, depths, np.zeros((250, 300)), apart=(40, 60), size=19, seed=1)
        places = np.array([at for at, _ in found])
        assert len(found) > 20
        assert depths.at(*on.read(places)).tolist() == [metres for _, metres in found]

    def test_no_figure_stands_on_what_is_taken(self, kit, on):
        """With the west half taken every figure is in the east, whole."""
        taken = np.zeros((250, 300))
        taken[:, :150] = 1
        depths = kit["Depths"].read(DEPTHS)
        found = kit["sounded"](on, depths, taken, apart=(40, 60), size=19, seed=1)
        assert min(at[0] - 0.29 * 19 * len(str(metres)) for at, metres in found) > 300


class TestRhumbs:
    """A line of the compass runs to the first coast."""

    def _reach(self, kit, dry: np.ndarray, point: int) -> np.ndarray:
        """Where the line toward one of the 32 points ends."""
        (line,) = kit["rhumbs"](np.array([100.0, 100.0]), dry, [point])
        return line[-1]

    def test_the_points_run_clockwise_from_north(self, kit):
        """Point 0 goes up the sheet and point 8 to the right."""
        sea = np.zeros((100, 100), np.float32)
        north, east = self._reach(kit, sea, 0), self._reach(kit, sea, 8)
        assert north[1] < 5
        assert north[0] == pytest.approx(100, abs=0.01)
        assert east[0] > 195
        assert east[1] == pytest.approx(100, abs=0.01)

    def test_a_line_stops_at_a_coast_and_not_at_an_islet(self, kit):
        """Land 60 pixels across ends a line, and land 10 across does not."""
        coast, islet = np.zeros((2, 100, 100), np.float32)
        coast[:, 65:95] = 1
        islet[:, 65:70] = 1
        assert self._reach(kit, coast, 8)[0] == pytest.approx(130, abs=3)
        assert self._reach(kit, islet, 8)[0] > 195


class TestTheLand:
    """A coast is made heavy on its land side, and a port's name leaves the sea to the figures."""

    def test_the_strokes_of_a_coast_go_into_the_land(self, kit):
        """Below a level shore with land under it every stroke ends lower than it began."""
        dry = np.zeros((100, 200), np.float32)
        dry[50:] = 1
        strokes = kit["shore_strokes"]([np.array([(20.0, 100.0), (380.0, 100.0)])], dry)
        assert len(strokes) > 80
        assert all(tip[1] > root[1] + 3 for root, tip in strokes)

    @pytest.mark.parametrize(
        ("way", "end", "right"),
        [(0, "start", True), (180, "end", False), (215, "end", False), (60, "start", True)],
        ids=["east", "west", "south-west", "north-east"],
    )
    def test_a_name_reads_from_left_to_right_whichever_way_is_inland(self, kit, way, end, right):
        """The name is set on the side that is inland, and its line always runs to the right."""
        word = kit["inland"](
            Setting("Bari", 20, anchor=(0, 0)), np.array([500.0, 500.0]), way, off=20
        )
        first, last = word.path
        assert word.align == end
        assert last[0] > first[0]
        assert (first[0] > 500) == right
