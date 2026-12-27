"""Property: any drawing `write_svg` can write, `read_svg` reads back."""

import tempfile
from pathlib import Path

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st

from pyntpot.ink import Colour, Shape, read_svg, write_svg

_place = st.floats(0, 300).map(lambda value: round(value, 3))
_line = st.lists(st.tuples(_place, _place), min_size=2, max_size=9).filter(
    lambda line: np.ptp(np.array(line), axis=0).max() > 1
)
_colour = st.from_regex(r"#[0-9a-f]{6}", fullmatch=True).map(Colour)
_letters = st.characters(exclude_categories=["Cs", "Cc", "Z"], exclude_characters="\ufffe\uffff")
_word = st.text(_letters, min_size=1, max_size=6).filter(lambda word: word.split() == [word])
_shape = st.builds(
    Shape,
    lines=st.lists(_line, min_size=1, max_size=3),
    fill=_colour,
    fill_opacity=st.integers(1, 100).map(lambda share: share / 100),
    evenodd=st.booleans(),
    name=_word,
    classes=st.lists(_word, max_size=3).map(tuple),
)


@settings(deadline=None, max_examples=60)
@given(st.lists(_shape, min_size=1, max_size=4, unique_by=lambda shape: shape.name))
def test_a_drawing_comes_back(shapes: list[Shape]) -> None:
    """Names, classes and paint are the same, and no point is lost by more than 0.05 pixels."""
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "drawing.svg"
        write_svg(shapes, path, w=300, h=300, tolerance=0.0)
        back = read_svg(path, w=300, h=300)
    assert [(one.name, one.classes, one.fill, one.evenodd) for one in back] == [
        (one.name, one.classes, one.fill, one.evenodd) for one in shapes
    ]
    for one, was in zip(back, shapes, strict=True):
        assert abs(one.fill_opacity - was.fill_opacity) < 1e-6
        lines = [np.array(line) for line in one.lines]
        for line in was.lines:
            for point in line:
                assert min(_distance(np.array(point), drawn) for drawn in lines) < 0.05


def _distance(point: np.ndarray, line: np.ndarray) -> float:
    """How far a point is from a line, whose own points need not be where it was given them."""
    start, step = line[:-1], np.diff(line, axis=0)
    size = np.maximum((step**2).sum(axis=1), 1e-12)
    share = np.clip(((point - start) * step).sum(axis=1) / size, 0, 1)
    return float(np.hypot(*(start + share[:, None] * step - point).T).min())
