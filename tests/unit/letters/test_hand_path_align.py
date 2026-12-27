"""Where along its path a name is set: from the start, in the middle or up to the end."""

import numpy as np
import pytest

from pyntpot.letters.hand import Hand
from pyntpot.letters.setting import Align, Mark, Setting
from pyntpot.letters.style import FaceStyle, HandStyle

SIZE = 14.0
#: A straight line 232 pixels long, and an arc of a circle of radius 100 round (150, 150).
LINE = tuple((10.0 + 8.0 * i, 60.0) for i in range(30))
ARC = tuple(
    (150 + 100 * float(np.cos(a)), 150 + 100 * float(np.sin(a)))
    for a in np.linspace(-np.pi, 0.0, 60)
)
#: The marks of the name along the line from its start: how many, the first point and the last,
#: taken before a path took any other alignment.
N_MARKS = 14
FIRST = (15.847030077742112, 59.64072951837783)
LAST = (54.41562278320022, 56.41422821867472)


@pytest.fixture(scope="module")
def hand() -> Hand:
    """The default hand, opened once: its face is loaded and never changes."""
    return Hand(FaceStyle(), HandStyle())


def written(hand: Hand, path: tuple[tuple[float, float], ...], align: Align) -> np.ndarray:
    """Every point of a name set along a path."""
    marks: list[Mark] = hand.write(
        Setting("Grasmere", SIZE, path=path, align=align), hand.generator(1)
    )
    return np.concatenate([mark.pts for mark in marks])


def test_a_name_in_the_middle_is_centred_on_the_line(hand: Hand) -> None:
    """The name's middle is the line's middle, within a tenth of the type size."""
    x = written(hand, LINE, "middle")[:, 0]
    assert (x.min() + x.max()) / 2 == pytest.approx(10.0 + 232.0 / 2, abs=SIZE / 10)


def test_a_name_at_the_end_stops_where_the_line_does(hand: Hand) -> None:
    """The name's last ink is at the line's last point, within a tenth of the type size."""
    assert written(hand, LINE, "end")[:, 0].max() == pytest.approx(242.0, abs=SIZE / 10)


def test_a_name_in_the_middle_of_an_arc_sits_at_its_top(hand: Hand) -> None:
    """On half a circle the letters are spread evenly about the highest point."""
    x = written(hand, ARC, "middle")[:, 0]
    assert (x.min() + x.max()) / 2 == pytest.approx(150.0, abs=SIZE / 5)


def test_a_name_from_the_start_is_written_as_it_was(hand: Hand) -> None:
    """The default writes the marks it wrote before a path took any other alignment."""
    marks = hand.write(Setting("Grasmere", SIZE, path=LINE), hand.generator(1))
    assert len(marks) == N_MARKS
    assert marks[0].pts[0] == pytest.approx(FIRST)
    assert marks[-1].pts[-1] == pytest.approx(LAST)


@pytest.mark.parametrize("align", ["middle", "end"])
def test_a_name_too_long_for_its_path_starts_at_its_start(hand: Hand, align: Align) -> None:
    """With no room to spare every alignment sets the name from the path's first point."""
    short = LINE[:4]
    assert np.array_equal(written(hand, short, align), written(hand, short, "start"))
