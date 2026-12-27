"""Tests that short strokes worked many at a time leave what they leave one by one."""

import numpy as np
import pytest

from pyntpot.ink import BrushStroke, Dip, Sheet, Tuft, brush_mark, lay_strokes

W, H = 420, 160


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """A sheet for some dozens of short strokes."""
    return Sheet(w=W, h=H, gran_px=4, seed=3)


def _laid(sheet: Sheet, strokes: list[BrushStroke]) -> np.ndarray:
    """The strokes on bare paper."""
    return lay_strokes(np.zeros((H, W), np.float32), strokes, sheet)


def _needle(x: float) -> BrushStroke:
    """A thin stroke of 90 pixels to the right of a place."""
    return BrushStroke(points=((x, 40), (x + 90, 40)), tuft=Tuft(width_px=8), dip=Dip())


def _crowd(count: int) -> list[BrushStroke]:
    """Strokes of several widths, dips and shapes, some of them half off the sheet."""
    rng = np.random.default_rng(4)
    crowd = []
    for one in range(count):
        x, y = rng.uniform((-10, -10), (W + 10, H + 10))
        dx, dy = rng.uniform(-60, 60, 2)
        points = [(x, y), (x + dx, y + dy), (x + 1.6 * dx + 3, y + dy)][: 2 + one % 2]
        crowd.append(
            BrushStroke(
                points=points,
                tuft=Tuft(
                    width_px=float(rng.uniform(2, 14)),
                    split=float(rng.uniform(0, 0.8)),
                    grain=float(rng.uniform(0, 1)),
                ),
                dip=Dip(
                    ink=float(rng.uniform(0.3, 0.9)),
                    wet=float(rng.uniform(0.1, 1)),
                    ends=float(rng.choice((0, -0.4))),
                ),
                press=((0, 0.9), (1, 0.1)) if one % 3 else 0.7,
                lean=0.6 if one % 7 == 0 else 0.0,
                hidden=(one % 5 == 0, one % 4 == 0),
                seed=one,
            )
        )
    return crowd


def test_a_crowd_is_laid_as_one_by_one(sheet):
    """Eighty strokes in one call leave what they leave laid in eighty, to a rounding."""
    crowd = _crowd(80)
    singly = np.zeros((H, W), np.float32)
    for stroke in crowd:
        singly = lay_strokes(singly, [stroke], sheet)
    together = _laid(sheet, crowd)
    assert (together > 0.2).mean() > 0.2
    assert together == pytest.approx(singly, abs=2e-5)


def test_a_stroke_off_the_sheet_leaves_nothing(sheet):
    """Its mark is empty, and strokes laid with it are as they were."""
    away = _needle(-300)
    near = _needle(60)
    mark = brush_mark(away, sheet)
    assert mark.ink.size == mark.water.size == 0
    assert (_laid(sheet, [away, near]) == _laid(sheet, [near])).all()
