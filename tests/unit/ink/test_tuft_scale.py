"""Tests for a brush stroke on a proof: the same stroke with the same hairs, seen smaller."""

import numpy as np
import pytest

from pyntpot.ink import BrushStroke, Dip, Sheet, Tuft, lay_strokes
from pyntpot.ink.tuft_marking import _grid

W, H = 600, 360

#: One of each kind of mark, at full size.
STROKES = {
    "leaf": BrushStroke(
        points=((60, 300), (260, 210), (540, 60)),
        tuft=Tuft(width_px=70),
        dip=Dip(),
        press=((0, 0.15), (0.4, 1), (1, 0.03)),
    ),
    "stem": BrushStroke(
        points=((90, 180), (510, 190)),
        tuft=Tuft(width_px=120, length=0.25),
        dip=Dip(ink=0.4, belly=0.5, edge=0.3, wet=0.8, ends=-0.5),
    ),
    "dry branch": BrushStroke(
        points=((60, 260), (240, 160), (360, 200), (540, 90)),
        tuft=Tuft(width_px=60, split=0.6),
        dip=Dip(ink=0.8, wet=0.5, carry=14),
        lean=0.3,
    ),
    "node": BrushStroke(
        points=((150, 150), (180, 185), (300, 190), (420, 180), (450, 140)),
        tuft=Tuft(width_px=36),
        dip=Dip(),
        press=(0.2, 1.0, 0.4, 0.9, 0.5),
    ),
    "dot": BrushStroke(
        points=((300, 180), (312, 188)),
        tuft=Tuft(width_px=34),
        dip=Dip(),
        hidden=(True, True),
    ),
    "water line": BrushStroke(
        points=tuple((60 + 40 * i, 180 + 14 * (-1) ** i) for i in range(13)),
        tuft=Tuft(width_px=7, split=0.1),
        dip=Dip(ink=0.7),
        press=(0.5, 1.0, 0.5, 1.0, 0.5),
    ),
}


#: A wide dry brush that turns steadily, 800 pixels from the middle of its curve.
_TURN = np.radians(np.linspace(-118, -62, 9))
SWEEP = BrushStroke(
    points=np.stack([500 + 800 * np.cos(_TURN), 1060 + 800 * np.sin(_TURN)], axis=1),
    tuft=Tuft(width_px=300, length=1.3, split=0.6),
    dip=Dip(wet=0.6, carry=5),
    speed=0.7,
)


def _laid(stroke: BrushStroke, scale: float, size: tuple[int, int] = (W, H)) -> np.ndarray:
    """A full-size stroke on a sheet at a scale."""
    w, h = (round(side * scale) for side in size)
    sheet = Sheet(w=w, h=h, gran_px=4, seed=5, scale=scale)
    return lay_strokes(np.zeros((sheet.h, sheet.w), np.float32), [stroke.scaled(scale)], sheet)


@pytest.mark.parametrize("across", [3, 2], ids=["third", "half"])
@pytest.mark.parametrize("kind", STROKES)
def test_a_proof_is_the_print_made_small(kind, across):
    """A mark on a proof matches the full-size mark averaged down, and lays as much ink."""
    full = _laid(STROKES[kind], 1.0)
    want = full.reshape(H // across, across, W // across, across).mean(axis=(1, 3))
    got = _laid(STROKES[kind], 1 / across)
    assert np.corrcoef(got.ravel(), want.ravel())[0, 1] > 0.95
    assert got.sum() == pytest.approx(want.sum(), rel=0.05)


def test_flying_white_stays_open_on_a_small_proof():
    """A wide brush on a steady curve is not filled in on a proof at a fifth, where its steps are longer."""
    size, across = (1000, 600), 5
    full = _laid(SWEEP, 1.0, size)
    want = full.reshape(size[1] // across, across, size[0] // across, across).mean(axis=(1, 3))
    got = _laid(SWEEP, 1 / across, size)
    assert np.corrcoef(got.ravel(), want.ravel())[0, 1] > 0.97
    assert got.sum() == pytest.approx(want.sum(), rel=0.09)


@pytest.mark.parametrize("scale", [1.0, 0.5, 0.25])
def test_the_outside_of_a_square_turn_is_closed(scale):
    """A brush swung round on the spot sweeps the paper it passes over, on the print and on a proof."""
    turn = BrushStroke(
        points=((60, 110), (240, 110), (243, 113), (243, 320)),
        tuft=Tuft(width_px=90, length=1.4, split=0.3),
        dip=Dip(),
        speed=0.3,
    )
    laid = _laid(turn, scale, (360, 360))
    outside = laid[round(72 * scale) : round(96 * scale), round(224 * scale) : round(244 * scale)]
    assert outside.mean() > 0.8


@pytest.mark.parametrize(
    ("scale", "cells"), [(1.0, 2), (0.8, 2), (0.79, 3), (0.4, 3), (0.39, 4), (0.1, 4)]
)
def test_a_smaller_proof_is_worked_finer(scale, cells):
    """A render pixel has two cells of the grid down to a scale of 0.8, three down to 0.4, and then four."""
    assert _grid(Sheet(w=8, h=8, gran_px=4, seed=1, scale=scale)) == cells
