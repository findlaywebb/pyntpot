"""Properties of hachures in rows, over hills with pits, plateaus and holes in them, whatever the light and the seed."""

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st

from pyntpot.ink import HatchedRows, Light, blurred, hatch_rows

H, W = 150, 190
#: The height of a row, and how steep ground has to be for one to be drawn on it: a row 34 spacings wide.
ROW = 6.0
SPACING = 4.0


def _ground(seed: int, holed: bool) -> np.ndarray:
    """Smooth hills and pits about 60 high from foot to top, cut off flat at a height, and with a hole where asked."""
    rng = np.random.default_rng(seed)
    field = blurred(rng.normal(size=(H, W)).astype(np.float32), 14.0)
    field = 60 * (field - field.min()) / np.ptp(field)
    field = np.minimum(field, 48)
    if holed:
        top, left = rng.integers(0, H - 30), rng.integers(0, W - 40)
        field[top : top + 25, left : left + 35] = np.nan
    return field


def _read(field: np.ndarray, at: np.ndarray) -> np.ndarray:
    """A field read between the middles of its pixels."""
    x = np.clip(at[:, 0] - 0.5, 0, W - 1.001)
    y = np.clip(at[:, 1] - 0.5, 0, H - 1.001)
    c, r = x.astype(int), y.astype(int)
    u, v = x - c, y - r
    upper = field[r, c] * (1 - u) + field[r, c + 1] * u
    return upper * (1 - v) + (field[r + 1, c] * (1 - u) + field[r + 1, c + 1] * u) * v


def _legs(rows: HatchedRows) -> tuple[np.ndarray, np.ndarray]:
    """The middle of each leg of every stroke, and the way it goes, one long."""
    middles = np.concatenate([(line[1:] + line[:-1]) / 2 for line in rows.lines])
    ways = np.concatenate([np.diff(line, axis=0) for line in rows.lines])
    return middles, ways / np.hypot(*ways.T)[:, None]


@settings(max_examples=25, deadline=None)
@given(seed=st.integers(0, 2**31), holed=st.booleans(), azimuth=st.floats(-720, 720))
def test_strokes_run_down_the_fall_inside_their_rows(
    seed: int, holed: bool, azimuth: float
) -> None:
    """Of the legs 99 in 100 are within five degrees of the fall and all within 20, and no stroke leaves its row."""
    field = _ground(seed, holed)
    rows = hatch_rows(
        field, row=ROW, spacing_px=SPACING, light=Light(azimuth_deg=azimuth), seed=seed
    )
    at, way = _legs(rows)
    down, right = np.gradient(field)
    fall = -np.stack([_read(right, at), _read(down, at)], 1)
    turn = (way * fall).sum(1) / np.hypot(*fall.T)
    turn = turn[np.isfinite(turn)]
    # The worst are at the lip of a plateau, where the fall turns from one pixel to the next.
    assert turn.min() > np.cos(np.radians(20))
    assert np.quantile(turn, 0.01) > np.cos(np.radians(5))
    for line in rows.lines:
        high = _read(field, line)
        high = high[np.isfinite(high)] / ROW
        row = np.floor(high[len(high) // 2])
        assert row - 1e-3 <= high.min() <= high.max() <= row + 1 + 1e-3


@settings(max_examples=25, deadline=None)
@given(seed=st.integers(0, 2**31), holed=st.booleans())
def test_no_stroke_is_on_level_unknown_or_forbidden_ground(seed: int, holed: bool) -> None:
    """Every point is a number, on the plate, on known ground that slopes, and clear of the mask."""
    field = _ground(seed, holed)
    rng = np.random.default_rng(seed + 1)
    bare = blurred(rng.normal(size=(H, W)).astype(np.float32), 8.0) > 0.02
    rows = hatch_rows(field, row=ROW, spacing_px=SPACING, bare=bare, seed=seed)
    points = np.concatenate(rows.lines or [np.empty((0, 2))])
    assert np.isfinite(points).all()
    assert (points >= 0).all()
    assert (points < (W, H)).all()
    column, row = points.astype(int).T
    assert not bare[row, column].any()
    assert np.isfinite(field[row, column]).all()
    down, right = np.gradient(field)
    slope = np.hypot(_read(right, points), _read(down, points))
    slope = slope[np.isfinite(slope)]
    assert slope.min(initial=1.0) > 0.4 * ROW / (34 * SPACING) * 0.9
    assert all(np.isfinite(width).all() and (width > 0).all() for width in rows.widths)
    free = hatch_rows(field, row=ROW, spacing_px=SPACING, seed=seed)
    kept = {line.tobytes() for line in rows.lines}
    for line in free.lines:
        column, row = line.astype(int).T
        if not bare[row, column].any():
            assert line.tobytes() in kept


@settings(max_examples=25, deadline=None)
@given(
    field=st.integers(2, 9).flatmap(
        lambda n: st.lists(
            st.lists(
                st.one_of(st.floats(-20, 20), st.just(np.nan), st.just(np.inf), st.just(-np.inf)),
                min_size=n,
                max_size=n,
            ),
            min_size=2,
            max_size=9,
        )
    ),
    spacing=st.floats(0.05, 3),
    seed=st.integers(0, 2**31),
)
def test_nothing_breaks_on_a_field_of_anything(
    field: list[list[float]], spacing: float, seed: int
) -> None:
    """Whatever the heights are, what comes back is finite strokes on the plate with a width for each."""
    heights = np.array(field)
    rows = hatch_rows(heights, row=1.5, spacing_px=spacing, seed=seed)
    assert len(rows.lines) == len(rows.widths)
    h, w = heights.shape
    for line in rows.lines:
        assert np.isfinite(line).all()
        assert ((line >= 0) & (line < (w, h))).all()
