"""A coil: a ribbon whose lengths are its numbers."""

import numpy as np
import pytest

from pyntpot.charts import LITHOGRAPH, Coil


def _long(line: np.ndarray) -> float:
    """How long a line is."""
    return float(np.hypot(*np.diff(line, axis=0).T).sum())


def test_an_amount_is_a_length_along_the_middle() -> None:
    """Measured round the turns between its two edges, each stretch is its amount and not what its place makes it."""
    coil = Coil((500, 500), 300, [1000, 250, 2000], 2, thick_px=30, gap_px=10)
    for piece, amount in zip(coil.pieces(), [1000, 250, 2000], strict=True):
        half = len(piece) // 2
        middle = (piece[:half] + piece[half:][::-1]) / 2
        assert _long(middle) == pytest.approx(2 * amount, rel=1e-3)


def test_the_ribbon_is_as_wide_all_along() -> None:
    """From edge to edge, square to its way, it is its thickness."""
    piece = Coil((500, 500), 300, [1500], 2, thick_px=30).pieces()[0]
    half = len(piece) // 2
    assert np.hypot(*(piece[:half] - piece[half:][::-1]).T) == pytest.approx(30)


def test_a_turn_is_a_gap_inside_the_last() -> None:
    """A whole turn further on, the ribbon is its thickness and a gap nearer the centre."""
    coil = Coil((0, 0), 300, [4000], 1, thick_px=30, gap_px=10)
    places, _ = coil.at(np.linspace(0, 4000, 40001))
    top = places[(np.abs(places[:, 0]) < 0.06) & (places[:, 1] < 0)]
    assert top[0, 1] == pytest.approx(-300)
    assert top[-1, 1] == pytest.approx(-300 + 40 * round((300 + top[-1, 1]) / 40), abs=0.1)
    assert abs(top[-1, 1]) < 261


def test_the_lead_comes_in_level_to_the_top() -> None:
    """The first of the ribbon is straight, from the left, at the height of the coil's top."""
    places, off = Coil((500, 500), 300, [1000], 1, lead_px=200).at([0, 100, 200])
    assert places == pytest.approx(np.array([[300, 200], [400, 200], [500, 200]]), abs=0.2)
    assert off[0] == pytest.approx((0, -1))


def test_the_brush_goes_along_the_ribbon() -> None:
    """The way its streaks follow is the ribbon's own middle, a thickness and a gap nearer the centre each turn."""
    (colour,) = Coil((500, 500), 300, [1000], 1, thick_px=30, gap_px=10).drawn(LITHOGRAPH).colours
    assert isinstance(colour.brushed, np.ndarray)
    reach = np.hypot(*(colour.brushed - 500).T)
    assert (reach[0], reach.min() > 270) == (pytest.approx(300), True)


def test_nothing_is_no_length() -> None:
    """An amount of nought takes no colour and no line, and its neighbours meet."""
    drawn = Coil((500, 500), 300, [100, 0, 100], 1, colours=["#111111", "#222222", "#333333"])
    assert [each.colour for each in drawn.drawn(LITHOGRAPH).colours] == ["#111111", "#333333"]


@pytest.mark.parametrize(
    ("given", "message"),
    [
        ({"amounts": [1, -1]}, "amount 1 is -1.0"),
        ({"amounts": [1, None]}, "amount 1 is nan"),
        ({"amounts": [1, 2], "colours": ["#111111"]}, "amounts has 2, colours has 1"),
        ({"amounts": [1], "thick_px": 0}, "thick_px are over 0"),
        ({"amounts": [1], "px_each": float("nan")}, "px_each and thick_px are over 0"),
        ({"amounts": [1], "gap_px": float("nan")}, "gap_px and lead_px 0 or more"),
        ({"amounts": [1000000]}, "px_each may be up to 0.0"),
        ({"amounts": [1, float("inf")]}, "amount 1 is inf"),
        ({"amounts": []}, "Coil: amounts is empty"),
    ],
    ids=[
        "under-nought",
        "missing",
        "colours",
        "no-width",
        "no-length-known",
        "no-gap-known",
        "too-long",
        "without-end",
        "no-rows",
    ],
)
def test_a_table_that_is_no_coil_is_refused(given, message) -> None:
    """The message says which amount, or how long the ribbon may be."""
    with pytest.raises(ValueError, match=message):
        Coil(**({"centre": (500, 500), "radius": 300, "px_each": 1} | given))


class TestSideBySide:
    """A ribbon for each amount, from one line."""

    def test_each_ribbon_is_as_long_as_its_amount(self) -> None:
        """Along its own middle, however many turns it makes inside the last."""
        coil = Coil((500, 500), 400, [100, 2000, 1500], 1, thick_px=20, side_by_side=True)
        for piece, amount in zip(coil.pieces(), [100, 2000, 1500], strict=True):
            half = len(piece) // 2
            assert _long((piece[:half] + piece[half:][::-1]) / 2) == pytest.approx(amount, rel=1e-3)

    def test_they_begin_at_one_line_and_touch(self) -> None:
        """At the top each starts a thickness nearer the centre than the last."""
        coil = Coil((500, 500), 400, [100, 100, 100], 1, thick_px=20, side_by_side=True)
        assert [coil.at([0], n)[0][0].tolist() for n in range(3)] == [
            pytest.approx([500, y]) for y in (100, 120, 140)
        ]

    def test_a_name_ends_before_its_own_ribbon(self) -> None:
        """Each is level with its ribbon's start and to the left of the line they begin at."""
        coil = Coil((500, 500), 400, [100, 100], 1, side_by_side=True, names=["1890", "1899"])
        first, second = coil.drawn(LITHOGRAPH).words
        assert np.asarray(first.path)[-1, 0] < 500
        assert (first.align, second.align) == ("end", "end")
        assert np.asarray(second.path)[-1, 1] - np.asarray(first.path)[-1, 1] == pytest.approx(
            26, abs=0.1
        )

    def test_names_are_refused_along_one_ribbon(self) -> None:
        """There is one start and no place for the others."""
        with pytest.raises(ValueError, match="side by side"):
            Coil((500, 500), 300, [100, 100], 1, names=["a", "b"])
