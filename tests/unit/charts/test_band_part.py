"""A band as wide as its number, and a key drawn at the same scale."""

import math

import numpy as np
import pytest

from pyntpot.charts import LITHOGRAPH, Dial, FlowBand, Key, Linear, Panel, Tallies, Wedges

PANEL = Panel((0, 0, 1000, 500), across=Linear(0, 100), up=Linear(0, 50))


def _across(edges: tuple[np.ndarray, np.ndarray]) -> float:
    """How wide a straight stretch is, square to its way."""
    left, right = edges
    way, off = left[-1] - left[0], right[0] - left[0]
    return abs(float(way[0] * off[1] - way[1] * off[0])) / math.hypot(*way)


def test_a_band_is_as_wide_as_its_amount() -> None:
    """Whatever way a stretch runs and however it is cut at its ends, its width is its number."""
    band = FlowBand(PANEL, [(10, 10), (50, 10), (80, 40), (80, 5)], [4000, 2500, 1000], 0.01)
    assert [_across(edges) for edges in band.edges()] == pytest.approx([40, 25, 10])


def test_an_amount_under_one_is_drawn() -> None:
    """Amounts may be shares of a whole; only nought leaves the way bare."""
    way = [(10, 10), (50, 10), (90, 10)]
    share = FlowBand(PANEL, way[:2], [0.5], 40).drawn(LITHOGRAPH)
    none = FlowBand(PANEL, way, [0.5, 0], 40, outlined=True).drawn(LITHOGRAPH)
    assert len(share.colours) == 1
    assert [edge[-1, 0] for each in none.lines for edge in each.lines] == [500, 500]


def test_two_stretches_meet_without_a_gap() -> None:
    """At a bend with one amount the second begins where the first ends, on both sides."""
    first, second = FlowBand(PANEL, [(10, 10), (50, 10), (80, 40)], [3000, 3000], 0.01).edges()
    assert [edge[-1] for edge in first] == [pytest.approx(edge[0]) for edge in second]


@pytest.mark.parametrize(
    ("side", "aside", "ends"),
    [
        ("middle", 0, (390, 410)),
        ("left", 0, (380, 400)),
        ("right", 0, (400, 420)),
        ("middle", 30, (420, 440)),
    ],
    ids=["middle", "left", "right", "moved"],
)
def test_a_band_lies_on_its_way_or_beside_it(side, aside, ends) -> None:
    """Going to the right a band's left is up the page, and it is moved to the right of its way, which is down."""
    ((left, right),) = FlowBand(
        PANEL, [(10, 10), (50, 10)], [1000], 0.02, side=side, aside_px=aside
    ).edges()
    assert (left[0, 1], right[0, 1]) == ends


def test_a_swept_band_goes_through_its_points_and_keeps_its_width() -> None:
    """The way bends between the points it was given, each stretch ends at one, and it is as wide all along."""
    path = [(10, 10), (40, 30), (80, 10)]
    first, last = FlowBand(PANEL, path, [2000, 1000], 0.01, curved=True).edges()
    middle = [(left + right) / 2 for left, right in (first, last)]
    assert middle[0][-1] == pytest.approx((400, 200))
    assert middle[1][-1] == pytest.approx((800, 400))
    assert len(middle[0]) > 10
    assert np.hypot(*(first[1] - first[0]).T) == pytest.approx(20, rel=0.02)


def test_amounts_at_the_points_leave_the_last_unread() -> None:
    """A table of survivors at each place gives the stretch after it."""
    path = [(10, 10), (50, 10), (90, 10)]
    by_stretch, by_point = (
        FlowBand(PANEL, path, each, 0.01).edges() for each in ([4, 3], [4, 3, 7])
    )
    assert np.array_equal(np.array(by_stretch), np.array(by_point))


def test_a_thin_band_is_true_and_has_a_line_down_it() -> None:
    """Six tenths of a pixel is painted six tenths wide, and only the thin stretch has a hair line."""
    drawn = FlowBand(PANEL, [(10, 10), (50, 10), (90, 10)], [10000, 60], 0.01).drawn(LITHOGRAPH)
    ring = drawn.colours[0].shapes[0]
    assert np.ptp(ring[ring[:, 0] == 900][:, 1]) == pytest.approx(0.6)
    (hair,) = drawn.lines
    assert hair.pen == "hair"
    assert [line.tolist() for line in hair.lines] == [[[500, 400], [900, 400]]]


def test_one_amount_goes_the_whole_way() -> None:
    """A single number is every stretch's, and it is lettered once."""
    path = [(10, 10), (50, 10), (80, 40)]
    band = FlowBand(PANEL, path, 3000, 0.01, figures=True)
    assert [_across(edges) for edges in band.edges()] == pytest.approx([30, 30])
    assert len(band.drawn(LITHOGRAPH).words) == 1


def test_a_figure_may_be_in_another_unit_and_size() -> None:
    """Gigawatt hours are lettered as terawatt hours, half as large again."""
    path = [(10, 10), (50, 10)]
    band = FlowBand(
        PANEL, path, 10654, 0.01, figures=lambda gwh: f"{gwh / 1000:.1f}", figure_size=1.5
    )
    (word,) = band.drawn(LITHOGRAPH).words
    assert (word.text, word.size) == ("10.7", LITHOGRAPH.type_size(1.5))


def test_a_figure_is_across_a_wide_band_and_beside_a_narrow_one() -> None:
    """Both are written up the page across the way, and an amount that has not changed is written once."""
    path = [(10, 10), (40, 10), (60, 10), (90, 10)]
    words = (
        FlowBand(PANEL, path, [200000, 200000, 4000], 0.001, figures=True).drawn(LITHOGRAPH).words
    )
    assert [word.text for word in words] == ["200,000", "4000"]
    wide, narrow = (np.asarray(word.path) for word in words)
    assert wide[:, 1].mean() == pytest.approx(400)
    assert wide[0, 1] > wide[1, 1]
    assert narrow[:, 1].mean() < 398


def test_the_figures_of_two_bands_on_one_way_are_on_their_own_sides() -> None:
    """What is too wide for its band stands to the left of the left one and to the right of the right one."""
    path = [(10, 10), (50, 10)]
    left, right = (
        np.asarray(
            FlowBand(PANEL, path, [500], 0.01, side=side, figures=True)
            .drawn(LITHOGRAPH)
            .words[0]
            .path
        )
        for side in ("left", "right")
    )
    assert left[:, 1].mean() < 395
    assert right[:, 1].mean() > 405


@pytest.mark.parametrize("path", [[(10, 10), (30, 45)], [(30, 45), (10, 10)], [(10, 45), (30, 10)]])
def test_no_figure_is_upside_down(path) -> None:
    """Whichever way a steep stretch runs its figure reads from left to right."""
    (word,) = FlowBand(PANEL, path, [500], 0.01, figures=True).drawn(LITHOGRAPH).words
    line = np.asarray(word.path)
    assert line[1, 0] > line[0, 0]


@pytest.mark.parametrize(
    ("given", "message"),
    [
        ({"amounts": [1]}, "a path of 3 points takes 2 amounts, or 3, and has 1"),
        ({"amounts": [1, -2]}, "amount 1 is -2.0"),
        ({"amounts": [1, None]}, "amount 1 is nan"),
        ({"amounts": [1, 2], "px_each": 0}, "px_each is over 0"),
        (
            {"amounts": [1, 2], "path": [(1, 1), (1, 1), (2, 2)]},
            "points 0 and 1 of the path are the same",
        ),
    ],
    ids=["lengths", "under-nought", "missing", "no-width", "a-stop"],
)
def test_a_table_that_is_no_band_is_refused(given, message) -> None:
    """The message says which amount or point."""
    with pytest.raises(ValueError, match=message):
        FlowBand(**({"on": PANEL, "path": [(1, 1), (5, 5), (9, 1)], "px_each": 0.01} | given))


class TestKey:
    """One sample at a part's own scale."""

    def test_a_band_s_sample_is_as_wide_as_the_band(self) -> None:
        """It is the amount's own width, level at the key's place, and the band's own colour."""
        band = FlowBand(PANEL, [(10, 10), (50, 10)], [4000], 0.01, "#cf8a70", side="left")
        sample = Key(band, 3000, "3000 men", at=(700, 100)).drawn(LITHOGRAPH).colours[0]
        ring = sample.shapes[0]
        assert (ring[:, 1].min(), ring[:, 1].max()) == pytest.approx((85, 115))
        assert ring[:, 0].min() == pytest.approx(700)
        assert sample.colour == "#cf8a70"

    def test_a_wedge_s_sample_has_its_own_area(self) -> None:
        """A quarter of the dial's most in a wedge of thirty degrees reaches half as far as the dial."""
        wedges = Wedges(Dial((500, 250), 200, most=100), [50] * 12)
        ring = Key(wedges, 25, "25 deaths", at=(20, 100)).drawn(LITHOGRAPH).colours[0].shapes[0]
        assert ring[:, 0].max() == pytest.approx(120, abs=0.1)
        assert np.degrees(np.arctan2(*(ring[1] - ring[0])[::-1])) == pytest.approx(-15)

    def test_a_tally_s_sample_is_its_own_bars(self) -> None:
        """Three bars from the key's place, as long as the tallies' and evenly about its middle."""
        tallies = Tallies(PANEL, [(10, 10)], [9], long_px=30)
        bars = np.array(Key(tallies, 3, "3 deaths", at=(700, 100)).drawn(LITHOGRAPH).lines[0].lines)
        assert len(bars) == 3
        assert (bars[..., 0].min(), bars[..., 0].max()) == pytest.approx((700, 730))
        assert bars[..., 1].mean() == pytest.approx(100)

    def test_the_words_are_clear_of_the_sample(self) -> None:
        """They begin to the right of it and stand level with its middle."""
        tallies = Tallies(PANEL, [(10, 10)], [9], long_px=30)
        (word,) = Key(tallies, 1, "One death", at=(700, 100)).drawn(LITHOGRAPH).words
        assert word.anchor is not None
        assert word.anchor[0] > 735
        assert 100 < word.anchor[1] < 112


def test_an_edge_is_one_line_until_the_amount_changes() -> None:
    """Four stretches, the first three of one amount, have two lines down either side and no more."""
    path = [(10, 10), (30, 20), (50, 20), (70, 10), (90, 10)]
    band = FlowBand(PANEL, path, [2000, 2000, 2000, 500], 0.01, curved=True, outlined=True)
    edges = band.drawn(LITHOGRAPH).lines[-1].lines
    assert len(edges) == 4
    assert np.ptp(edges[0][:, 0]) > 500
