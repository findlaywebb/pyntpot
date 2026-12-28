"""What is drawn at random is drawn alike at every scale, and whatever is drawn beside it.

A proof's shapes are the print's times its scale, and are worked at full size again before anything is
drawn at random. Going there and back moves a coordinate in its last bits, and on a half pixel that was
enough to round it the other way, and so to draw another line.
"""

import numpy as np
from hypothesis import example, given, settings
from hypothesis import strategies as st

from pyntpot.ink import Colour, Looseness, Shape, Variation, redraw, redraw_line, vary
from pyntpot.ink.keyed import line_key, steady_key
from pyntpot.ink.pen_path import pen_path

#: Half pixels, where a rounding is a toss of a coin.
places = st.tuples(st.integers(0, 1800), st.integers(0, 1800)).map(
    lambda at: (at[0] / 2, at[1] / 2)
)
lines = st.lists(places, min_size=2, max_size=6, unique=True).map(np.array)
#: From a twelfth of the size to twice.
scales = st.builds(lambda over, under: over / under, st.integers(1, 24), st.just(12)) | st.builds(
    lambda over, under: over / under, st.integers(1, 20), st.integers(1, 20)
)
HALVES = np.array([[10.5, 20.5], [41.5, 33.5], [70.5, 21.5]])
LOOSE = Looseness(sway_px=2.0, tremor_px=0.5, shift_px=1.0, ends_px=2.0, pull_px=40.0, again=0.5)
quick = settings(max_examples=60, deadline=None)
LEAF = Colour("#4f7d36")


def there_and_back(line: np.ndarray, scale: float) -> np.ndarray:
    """A line as a proof hands it over, at full size again."""
    return line * scale / scale


@quick
@given(line=lines, scale=scales)
@example(line=HALVES, scale=0.2)
def test_a_line_keeps_its_name(line: np.ndarray, scale: float) -> None:
    """Its key is the print's, which is `line_key`'s own; and so is that of a pen's stroke."""
    back = there_and_back(line, scale)
    assert steady_key(back, 1.0) == line_key(line, 1.0)
    assert pen_path([back], 1.0).key == pen_path([line], 1.0).key


@quick
@given(drawn=st.lists(lines, min_size=2, max_size=8), scale=scales)
@example(drawn=[HALVES, HALVES[::-1] + 7, HALVES + 3], scale=0.4)
def test_a_pens_stroke_is_named_by_itself(drawn: list[np.ndarray], scale: float) -> None:
    """Its key is the one it has when it is drawn alone, however long the lines before it are."""
    own = [pen_path([line], 1.0).key[0] for line in drawn]
    first = [k for k, key in enumerate(own) if key not in own[:k]]
    together = pen_path([there_and_back(line, scale) for line in drawn], 1.0).key
    assert [together[k] for k in first] == [own[k] for k in first]


@quick
@given(line=lines, scale=scales, seed=st.integers(0, 9))
@example(line=HALVES, scale=0.2, seed=0)
def test_a_line_is_redrawn_alike(line: np.ndarray, scale: float, seed: int) -> None:
    """The strokes a loose hand makes of it are the print's."""
    back = there_and_back(line, scale)
    for proof, whole in zip(
        redraw_line(back, LOOSE, seed=seed), redraw_line(line, LOOSE, seed=seed), strict=True
    ):
        assert np.allclose(proof, whole, atol=1e-6)


@quick
@given(line=lines, scale=scales, seed=st.integers(0, 9))
@example(line=HALVES, scale=0.2, seed=0)
@example(line=np.array([[40.5, 10.5], [40.5, 90.5]]), scale=0.3, seed=0)
@example(line=np.array([[10.3, 10.7], [90.3, 10.7], [90.3, 90.7], [10.3, 90.7]]), scale=0.7, seed=0)
def test_a_thing_is_varied_alike(line: np.ndarray, scale: float, seed: int) -> None:
    """An outline and a vein as long as it turn, stretch, bend and change form as the print's do.

    An upright line lies either way up, and a square has no long side, but for the last bits.
    """
    how = Variation(turn_deg=15, stretch=0.2, bend_deg=20, form=0.03)
    ways = [np.concatenate([line, line[:1]]), np.concatenate([line[::-1], line[-1:]])]
    whole = vary(ways, how, seed=seed)
    proof = vary([there_and_back(way, scale) for way in ways], how, seed=seed)
    assert all(np.allclose(a, b, atol=1e-4) for a, b in zip(proof, whole, strict=True))


@quick
@given(line=lines, scale=scales, seed=st.integers(0, 9))
@example(line=HALVES, scale=0.2, seed=0)
@example(line=np.array([[0.0, 564.5], [77.0, 101.5]]), scale=11 / 12, seed=0)
def test_a_fill_is_redrawn_alike(line: np.ndarray, scale: float, seed: int) -> None:
    """The edge of its colour strays, and is set down off its place, as the print's is."""
    drawn = []
    for points in (there_and_back(line, scale), line):
        leaf = Shape.from_points([points], closed=True, fill=LEAF)
        drawn += redraw([leaf], colour=Looseness(sway_px=3.0, shift_px=2.0), seed=seed)
    proof, whole = drawn
    assert np.allclose(proof.lines, whole.lines, atol=1e-6)
