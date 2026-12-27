"""Properties of `stamp_many`: strokes stamped together are the strokes stamped one after another, to the bit."""

from collections.abc import Sequence
from dataclasses import replace

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st

from pyntpot.ink.brush import Brush, brush_from_id, ink_aux
from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.stamping import stamp
from pyntpot.ink.stamping_batch import stamp_many

#: Brushes that between them take each branch the brush sheet has: a pen with a flat core and one without,
#: which run down and leave a blot, and brushes of 8, 22 and 26 bristles that dry out.
BRUSHES = ("MAJ6-e", "RIV1-a", "RIV5-a", "RIV7-a", "MAJ2-a")
SHAPE = (70, 90)

#: A stroke as Hypothesis draws it: x, y, length, direction, points and width profile.
type Drawn = tuple[float, float, float, float, int, tuple[float, ...] | None]

lengths = st.one_of(st.floats(0.0, 9.0), st.floats(9.0, 80.0))
strokes = st.lists(
    st.tuples(
        # Some begin off the paper, or on its edge, where a stroke is not set down.
        st.floats(-6.0, 96.0),
        st.floats(-6.0, 76.0),
        lengths,
        st.floats(0.0, 6.3),
        st.integers(2, 5),
        st.sampled_from([None, (1.0,), (0.4, 1.3), (1.0, 0.0, 1.0)]),
    ),
    min_size=1,
    max_size=14,
)


def _paths(drawn: Sequence[Drawn]) -> tuple[list[np.ndarray], list[np.ndarray | None]]:
    """Curved paths and their width profiles, from what Hypothesis drew."""
    paths, widths = [], []
    for x, y, length, way, points, profile in drawn:
        run = np.linspace(0, length, points)
        turn = way + run / 40
        paths.append(np.stack([x + run * np.cos(turn), y + run * np.sin(turn)], axis=1))
        widths.append(None if profile is None else np.array(profile))
    return paths, widths


def _bits(together: bool, brush: Brush, drawn: Sequence[Drawn]) -> list[bytes]:
    """Every accumulator after the strokes, as bytes."""
    paths, widths = _paths(drawn)
    acc, aux = np.zeros(SHAPE, np.float32), ink_aux(SHAPE, brush)
    each = [
        (path, keyed_rng(5, n), wide)
        for n, (path, wide) in enumerate(zip(paths, widths, strict=True))
    ]
    if together:
        stamp_many(acc, each, brush, aux)
    else:
        for path, rng, wide in each:
            stamp(acc, path, brush, rng, aux, wide)
    return [acc.tobytes(), *(field.tobytes() for field in (aux or {}).values())]


@settings(max_examples=60, deadline=None)
@given(name=st.sampled_from(BRUSHES), width=st.floats(0.6, 9.0), drawn=strokes)
def test_strokes_stamped_together_are_those_stamped_one_by_one(
    name: str, width: float, drawn: list[Drawn]
) -> None:
    """Every brush, length, place and width profile leaves the same bits in every accumulator."""
    brush, _ = brush_from_id(name, width)
    assert _bits(True, brush, drawn) == _bits(False, brush, drawn)


@settings(max_examples=25, deadline=None)
@given(
    drawn=strokes,
    changes=st.fixed_dictionaries(
        {},
        optional={
            "organic": st.just(False),
            "hold_ends": st.just(True),
            "smooth": st.just(0.0),
            "coherence": st.just(0.0),
            "contrast": st.just(1.6),
            "band_px": st.just(0.0),
            "dir_dry": st.just(False),
            "starve": st.just(False),
            "solid": st.just(0.75),
            "pool": st.sampled_from([0.0, 1.2]),
            "unit": st.just(2.0),
        },
    ),
)
def test_any_brush_that_can_be_built_is_the_same_too(
    drawn: list[Drawn], changes: dict[str, float | bool]
) -> None:
    """A brush with its parts turned off, or up, is stamped the same bits either way."""
    brush = replace(brush_from_id("MAJ6-e", 3.0)[0], **changes)
    assert _bits(True, brush, drawn) == _bits(False, brush, drawn)
