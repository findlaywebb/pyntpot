"""Properties of pen shading: how near two strokes come, whatever the tone and the angle."""

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st

from pyntpot.ink.hatching import hatch


@settings(max_examples=25, deadline=None)
@given(
    seed=st.integers(0, 2**31),
    near=st.floats(2.0, 6.0),
    spread=st.floats(1.0, 4.0),
    swirl=st.floats(-3.0, 3.0),
)
def test_two_strokes_never_come_nearer_than_the_share(
    seed: int, near: float, spread: float, swirl: float
) -> None:
    """Points of two strokes are never within 0.55 of the nearest spacing of each other."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:60, 0:72]
    tone = np.clip(xx / 72 + 0.2 * rng.random((60, 72)), 0.0, 1.0)
    angle = swirl * yy / 60 + rng.uniform(0, np.pi)
    lines = hatch(tone, angle=angle, spacing_px=(near, near * spread), seed=seed)
    for k, line in enumerate(lines[:-1]):
        rest = np.concatenate(lines[k + 1 :])
        assert np.hypot(*(line[:, None] - rest[None]).T).min() >= 0.55 * near - 1e-9
