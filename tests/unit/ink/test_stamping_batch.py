"""`stamp_many`: more strokes than are held at once, their order, and accumulators it cannot read flat."""

import numpy as np

from pyntpot.ink.brush import Brush, brush_from_id, ink_aux
from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.stamping import stamp
from pyntpot.ink.stamping_batch import _WINDOW, stamp_many

SHAPE = (120, 160)


def pen() -> Brush:
    """The pen that most short marks are drawn with."""
    return brush_from_id("MAJ6-e", 2.0)[0]


def marks(count: int, length: float = 6.0) -> list[np.ndarray]:
    """Short straight marks all over the sheet."""
    rng = np.random.default_rng(4)
    starts, ways = rng.uniform(5, 110, (count, 2)), rng.uniform(0, 6.28, count)
    return [
        np.array([p, p + length * np.array([np.cos(w), np.sin(w)])])
        for p, w in zip(starts, ways, strict=True)
    ]


def one_by_one(lines: list[np.ndarray], brush: Brush) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """The accumulators after a loop of `stamp`."""
    acc, aux = np.zeros(SHAPE, np.float32), ink_aux(SHAPE, brush) or {}
    for n, line in enumerate(lines):
        stamp(acc, line, brush, keyed_rng(1, n), aux)
    return acc, aux


def test_more_strokes_than_are_held_at_once_are_the_same() -> None:
    """Strokes that fill the window more than once, of two lengths in turn, end with a loop's bits."""
    brush = pen()
    lines = [line for pair in zip(marks(60, 90.0), marks(60), strict=True) for line in pair]
    lines *= 1 + _WINDOW // (60 * 1500)
    acc, aux = np.zeros(SHAPE, np.float32), ink_aux(SHAPE, brush) or {}
    stamp_many(acc, ((line, keyed_rng(1, n), None) for n, line in enumerate(lines)), brush, aux)
    looped, looped_aux = one_by_one(lines, brush)
    assert acc.tobytes() == looped.tobytes()
    assert all(aux[key].tobytes() == looped_aux[key].tobytes() for key in looped_aux)


def test_an_accumulator_that_is_part_of_a_larger_one_is_laid_in_place() -> None:
    """A window on a larger array has no flat view, and is laid the same without touching the rest."""
    brush, lines = pen(), marks(12)
    whole = np.zeros((SHAPE[0] + 10, SHAPE[1] + 10), np.float32)
    stamp_many(
        whole[5:-5, 5:-5],
        [(line, keyed_rng(1, n), None) for n, line in enumerate(lines)],
        brush,
        ink_aux(SHAPE, brush),
    )
    assert whole[5:-5, 5:-5].tobytes() == one_by_one(lines, brush)[0].tobytes()
    whole[5:-5, 5:-5] = 0
    assert not whole.any()


def test_no_strokes_and_specks_lay_nothing() -> None:
    """An empty list and strokes under 2.5 pixels leave the accumulator as it was."""
    brush, acc = pen(), np.zeros(SHAPE, np.float32)
    stamp_many(acc, [], brush)
    stamp_many(acc, [(line, keyed_rng(1), None) for line in marks(3, 2.0)], brush)
    assert not acc.any()


def test_the_order_strokes_are_given_in_is_kept() -> None:
    """Laid backwards, crossing strokes round differently in the last bit: the order is not lost."""
    brush, lines = pen(), marks(150, 30.0)
    laid = []
    for order in (range(150), range(149, -1, -1)):
        acc = np.zeros(SHAPE, np.float32)
        stamp_many(
            acc, [(lines[n], keyed_rng(1, n), None) for n in order], brush, ink_aux(SHAPE, brush)
        )
        laid.append(acc)
    assert laid[0].tobytes() != laid[1].tobytes()
    np.testing.assert_allclose(laid[0], laid[1], rtol=1e-4, atol=1e-6)
