"""Tests for how a wash's blooms are sized and which lots seat them."""

import math
from dataclasses import replace

import numpy as np
import pytest

from pyntpot.ink.bloom import Blooms, bloom, bloom_radius, highest
from pyntpot.ink.keyed import uniform_at
from pyntpot.ink.sheet import Sheet

#: Lots with ties at the cut and above it: the cases a bare partition gets wrong.
TIED = np.array([0.5, -1.0, 0.5, 2.0, 0.5, -3.0, 2.0, 0.5])


#: Pinned blooms on `plate()`: the settings, then the density's sum and min after.
PINNED = {
    "four": (
        Blooms(seed=5, count=4, radius_frac=0.17, lift=0.45, warp=0.45),
        9712.473272539675,
        0.05103231221437454,
    ),
    "lift-past-one": (
        Blooms(seed=5, count=3, radius_frac=0.17, lift=1.5, warp=0.45),
        9245.935428768938,
        0.0,
    ),
    "radius-floor": (
        Blooms(seed=5, count=2, radius_frac=0.01, lift=0.45, warp=0.45),
        10580.063149034977,
        0.13616839051246643,
    ),
    "radius-ceiling": (
        Blooms(seed=5, count=2, radius_frac=2.0, lift=0.45, warp=0.45),
        10046.169436208904,
        0.04963906109333038,
    ),
    "one": (
        Blooms(seed=5, count=1, radius_frac=0.17, lift=0.45, warp=0.45),
        10310.253994897008,
        0.08259120583534241,
    ),
}


def plate(h: int = 120, w: int = 160) -> tuple[np.ndarray, np.ndarray]:
    """A wash's alpha and density: a block with bands at exactly 0.6 and 0.5, over waves."""
    a = np.zeros((h, w), np.float32)
    a[10:110, 10:150] = 1.0
    a[10:110, 60:66] = 0.6
    a[10:110, 90:96] = 0.5
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dens = (0.55 + 0.4 * np.sin(xx / 9.0) * np.cos(yy / 13.0)).astype(np.float32)
    return a, dens


class TestBloomLaid:
    """What `bloom` lays, pinned, and when it lays nothing."""

    @pytest.mark.parametrize("name", PINNED, ids=PINNED.keys())
    def test_the_blooms_lay_the_pinned_density(self, name: str):
        """Seats, sizes, boxes, warps, fronts and the clip all show in the pinned sums."""
        blooms, total, low = PINNED[name]
        a, dens = plate()
        bloom(dens, a, Sheet(w=160, h=120, gran_px=6.0, seed=2), blooms)
        assert float(dens.sum(dtype=np.float64)) == pytest.approx(total, rel=1e-7)
        assert float(dens.min()) == pytest.approx(low, abs=1e-6)
        assert float(dens.max()) == 1.0

    @pytest.mark.parametrize(
        ("blooms", "rows"),
        [
            (Blooms(seed=5, count=0, radius_frac=0.17, lift=0.45, warp=0.45), 100),
            (Blooms(seed=5, count=3, radius_frac=0.17, lift=0.45, warp=0.45), 7),
        ],
        ids=["no-count", "under-64-pixels"],
    )
    def test_no_count_or_too_little_wash_lays_nothing(self, blooms: Blooms, rows: int):
        """A count of 0, or under 64 thick pixels, leaves the density as it was."""
        a = np.zeros((120, 160), np.float32)
        a[20 : 20 + rows, 20:29] = 1.0
        dens = np.full((120, 160), 0.5, np.float32)
        bloom(dens, a, Sheet(w=160, h=120, gran_px=6.0, seed=2), blooms)
        assert np.array_equal(dens, np.full((120, 160), 0.5, np.float32))

    def test_sixty_four_thick_pixels_are_enough(self):
        """A wash of exactly 64 thick pixels carries its bloom."""
        a = np.zeros((60, 60), np.float32)
        a[20:28, 20:28] = 1.0
        dens = np.full((60, 60), 0.5, np.float32)
        bloom(
            dens,
            a,
            Sheet(w=60, h=60, gran_px=6.0, seed=2),
            Blooms(seed=5, count=1, radius_frac=0.17, lift=0.45, warp=0.45),
        )
        assert not np.array_equal(dens, np.full((60, 60), 0.5, np.float32))

    @pytest.mark.parametrize(
        ("h", "w", "laid"),
        [(4, 200, False), (5, 200, True), (200, 4, False), (200, 5, True)],
        ids=["4-rows", "5-rows", "4-columns", "5-columns"],
    )
    def test_a_box_under_five_pixels_is_skipped(self, h: int, w: int, laid: bool):
        """A strip four pixels across has no room for a bloom's box; five has."""
        a = np.ones((h, w), np.float32)
        dens = np.full((h, w), 0.5, np.float32)
        bloom(
            dens,
            a,
            Sheet(w=w, h=h, gran_px=6.0, seed=2),
            Blooms(seed=5, count=2, radius_frac=0.17, lift=0.45, warp=0.45),
        )
        assert (not np.array_equal(dens, np.full((h, w), 0.5, np.float32))) is laid

    def test_alpha_at_exactly_the_thick_line_is_not_thick(self):
        """Wash at exactly 0.6 alpha seats no bloom; only wash above it is thick."""
        a = np.zeros((60, 60), np.float64)
        a[20:28, 20:28] = 0.6
        dens = np.full((60, 60), 0.5, np.float32)
        bloom(
            dens,
            a,
            Sheet(w=60, h=60, gran_px=6.0, seed=2),
            Blooms(seed=5, count=1, radius_frac=0.17, lift=0.45, warp=0.45),
        )
        assert np.array_equal(dens, np.full((60, 60), 0.5, np.float32))

    def test_a_bloom_whose_core_holds_no_wash_lays_no_ridge(self):
        """A centre warped out of its own core gives up nothing, so no ridge rises anywhere."""
        # Sixty-four thick pixels 32 px apart, holding no pigment, in wash at
        # exactly 0.5 alpha, which no core counts. A warp of 4 pushes some
        # centres out of their own cores, and those cores hold nothing.
        a = np.full((256, 256), 0.5, np.float32)
        dens = np.full((256, 256), 0.5, np.float32)
        a[16::32, 16::32] = 1.0
        dens[16::32, 16::32] = 0.0
        bloom(
            dens,
            a,
            Sheet(w=8, h=8, gran_px=6.0, seed=2),
            Blooms(seed=5, count=64, radius_frac=0.01, lift=0.45, warp=4.0),
        )
        assert float(dens.max()) == 0.5
        assert float(dens.min()) < 0.5


class TestEdgeClear:
    """Blooms seated clear of the wash's edge."""

    @staticmethod
    def _shore(h: int = 200, w: int = 260) -> tuple[np.ndarray, np.ndarray]:
        """A wash over the left 180 columns, flat at 0.5, and dry paper to the right."""
        a = np.zeros((h, w), np.float32)
        a[:, :180] = 1.0
        return a, np.full((h, w), 0.5, np.float32)

    def test_a_clearance_keeps_every_lifted_centre_off_the_edge(self):
        """With a clearance no bloom lifts pigment at the edge; without one, some do."""
        sheet = Sheet(w=260, h=200, gran_px=6.0, seed=2)
        base = Blooms(seed=5, count=12, radius_frac=0.1, lift=0.45, warp=0.45)
        a, anywhere = self._shore()
        bloom(anywhere, a, sheet, base)
        _, clear = self._shore()
        bloom(clear, a, sheet, replace(base, edge_clear=1.6))
        edge = (slice(None), slice(176, 180))
        assert float(anywhere[edge].min()) < 0.4
        assert float(clear[edge].min()) >= 0.5
        assert float(clear.min()) < 0.4

    def test_the_clearance_is_measured_in_base_radii(self):
        """A strip's middle column, one base radius from both edges, is the one seat at 1.0."""
        sheet = Sheet(w=80, h=316, gran_px=6.0, seed=2)
        blank = np.full((316, 80), 0.5, np.float32)
        a = np.zeros((316, 80), np.float32)
        a[:, 20:51] = 1.0
        assert bloom_radius(0.17, 316 * 31) == 16.0
        # A lift of 1 empties the core, and no warp leaves it a disc about its centre.
        base = Blooms(seed=5, count=1, radius_frac=0.17, lift=1.0, warp=0.0)
        anywhere, at_one, past_one = blank.copy(), blank.copy(), blank.copy()
        bloom(anywhere, a, sheet, base)
        bloom(at_one, a, sheet, replace(base, edge_clear=1.0))
        bloom(past_one, a, sheet, replace(base, edge_clear=1.01))
        # The disc's topmost emptied row is a chord about the centre's column, 35.
        top = np.flatnonzero((at_one < 0.05).any(axis=1)).min()
        chord = np.flatnonzero(at_one[top] < 0.05)
        assert chord.min() + chord.max() == 70
        assert not np.array_equal(anywhere, at_one)
        assert np.array_equal(past_one, blank)

    def test_a_wash_with_no_room_for_the_clearance_carries_no_bloom(self):
        """Where no thick pixel is clear of the edge, the density is left as it was."""
        a, dens = self._shore()
        bloom(
            dens,
            a,
            Sheet(w=260, h=200, gran_px=6.0, seed=2),
            Blooms(seed=5, count=3, radius_frac=0.17, lift=0.45, warp=0.45, edge_clear=6.0),
        )
        assert np.array_equal(dens, self._shore()[1])

    def test_a_clearance_of_zero_seats_the_blooms_where_none_does(self):
        """The default clearance changes nothing: the same seats, sizes and density."""
        sheet = Sheet(w=160, h=120, gran_px=6.0, seed=2)
        blooms = Blooms(seed=5, count=4, radius_frac=0.17, lift=0.45, warp=0.45)
        a, plain = plate()
        bloom(plain, a, sheet, blooms)
        _, zero = plate()
        bloom(zero, a, sheet, replace(blooms, edge_clear=0.0))
        assert blooms.edge_clear == 0.0
        assert np.array_equal(plain, zero)


class TestBloomRadius:
    """A wash's base bloom radius, held on quarter-octave steps."""

    def test_the_radius_is_the_pinned_step(self):
        """The root of the area times the share, taken to the nearest quarter octave."""
        assert bloom_radius(0.17, 10000) == 16.0
        assert bloom_radius(0.17, 95871) == 2.0**5.75
        assert bloom_radius(0.17, 2**20) == 181.01933598375618
        assert bloom_radius(0.17, 1) == 0.1767766952966369

    def test_no_area_or_no_share_is_no_radius(self):
        """An empty wash, or a share of zero, gives a radius of zero rather than an error."""
        assert bloom_radius(0.17, 0) == 0.0
        assert bloom_radius(0.0, 10000) == 0.0
        assert bloom_radius(0.17, -5) == 0.0

    def test_every_radius_is_a_quarter_octave_within_an_eighth_of_one(self):
        """Each radius is a power of two in quarters, and the nearest one to the raw radius."""
        for area in (64, 777, 10_001, 93_210, 1_500_000):
            raw = 0.17 * math.sqrt(area)
            steps = 4 * math.log2(bloom_radius(0.17, area))
            assert math.isclose(steps, round(steps), abs_tol=1e-9)
            assert abs(steps - 4 * math.log2(raw)) <= 0.5

    def test_a_one_pixel_edge_move_rarely_resizes(self):
        """Over a spread of washes, a one-pixel move of one side resizes under 1 in 50."""
        rng = np.random.default_rng(4)
        sides = rng.uniform(100.0, 1200.0, 2000)
        moved = [
            bloom_radius(0.17, int(s * s)) != bloom_radius(0.17, int(s * s - s)) for s in sides
        ]
        rounded = [round(0.17 * s) != round(0.17 * math.sqrt(s * s - s)) for s in sides]
        assert float(np.mean(moved)) < 0.02
        assert float(np.mean(moved)) * 4 < float(np.mean(rounded))


class TestHighest:
    """The top lots, as a stable descending sort's head gives them."""

    @pytest.mark.parametrize("k", [1, 2, 3, 4, 5, 7, 8, 12], ids=lambda k: f"k{k}")
    def test_ties_break_to_the_lower_index(self, k: int):
        """With ties at and above the cut, the pick matches a stable sort's first `k`."""
        assert highest(TIED, k).tolist() == np.argsort(-TIED, kind="stable")[:k].tolist()

    def test_a_ten_thousand_lot_field_matches_the_full_sort(self):
        """Over a field of real lots, partly tied, the head is the full sort's head."""
        lots = np.log(uniform_at(3, np.arange(10_000))) / np.linspace(0.2, 1.0, 10_000)
        lots[::7] = lots[3]
        for k in (1, 6, 50):
            assert np.array_equal(highest(lots, k), np.argsort(-lots, kind="stable")[:k])

    def test_nothing_asked_or_nothing_held_is_empty(self):
        """No lots, or a count of zero or less, gives no indices."""
        assert highest(np.zeros(0), 3).size == 0
        assert highest(TIED, 0).size == 0
        assert highest(TIED, -2).size == 0

    def test_the_indices_are_integers(self):
        """The pick indexes an array, so it comes back as `int64` even when it holds all."""
        assert highest(TIED, 3).dtype == np.int64
        assert highest(TIED, 99).dtype == np.int64
        assert highest(TIED, 0).dtype == np.int64
