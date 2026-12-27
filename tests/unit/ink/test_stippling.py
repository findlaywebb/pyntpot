"""Stipple: tone as dots, none too near another."""

import numpy as np
import pytest

from pyntpot.ink.stippling import stipple


def flat(tone: float) -> np.ndarray:
    """An even tone over a small plate."""
    return np.full((120, 120), tone, np.float32)


def test_dots_keep_their_distance() -> None:
    """No dot of a tone of 1 lies within the nearest spacing of another, and gaps are no wider than about twice it."""
    dots = np.concatenate(stipple(flat(1.0), spacing_px=(4.0, 12.0)))
    apart = np.hypot(*(dots[:, None] - dots[None]).transpose(2, 0, 1))
    np.fill_diagonal(apart, np.inf)
    nearest = apart.min(1)
    assert nearest.min() >= 4.0
    assert nearest.max() < 8.0


def test_their_number_follows_the_tone() -> None:
    """Dots for a unit of tone are the same from a tenth to 1, within a tenth."""
    each = [len(stipple(flat(t), spacing_px=(2.5, 12.0))) / t for t in (0.1, 0.3, 0.6, 1.0)]
    assert max(each) < 1.1 * min(each)


def test_a_faint_tone_is_no_sparser_than_asked() -> None:
    """A tone near 0 has dots at the widest spacing, and a tone of 0 has none."""
    tone = flat(0.001)
    tone[:, :60] = 0
    dots = np.concatenate(stipple(tone, spacing_px=(2.0, 8.0)))
    assert dots[:, 0].min() >= 60
    assert (
        len(dots) == len(stipple(flat(1.0)[:, :60], spacing_px=(8.0, 8.0))) or 60 < len(dots) < 110
    )


def test_each_dot_is_a_line_of_one_point() -> None:
    """They come as `ink_lines` takes lines, on the plate, the same again for the same seed."""
    dots = stipple(flat(0.4), seed=5)
    assert {dot.shape for dot in dots} == {(1, 2)}
    assert np.array_equal(dots, stipple(flat(0.4), seed=5))
    assert not np.array_equal(dots[:50], stipple(flat(0.4), seed=6)[:50])
    places = np.concatenate(dots)
    assert places.min() >= 0
    assert places.max() < 120


@pytest.mark.parametrize(
    ("tone", "spacing", "says"),
    [
        (flat(1.2), (2.0, 8.0), "over 1"),
        (-flat(0.2), (2.0, 8.0), "tone"),
        (np.zeros(5), (2.0, 8.0), "shape"),
        (flat(0.5), (0.0, 8.0), "spacing_px"),
        (flat(0.5), (9.0, 8.0), "spacing_px"),
        (flat(0.5), (2.0, np.inf), "spacing_px"),
    ],
    ids=["over", "under", "flat", "none", "order", "endless"],
)
def test_what_makes_no_stipple_is_refused(
    tone: np.ndarray, spacing: tuple[float, float], says: str
) -> None:
    """The message says what is wrong."""
    with pytest.raises(ValueError, match=says):
        stipple(tone, spacing_px=spacing)
