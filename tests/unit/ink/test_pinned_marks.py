"""What each mark paints, pinned to literals: the means of nine parts of a small sheet, and its grain.

The other tests say what a mark must do. These hold the drawing itself, on a sheet that is not
square and with nothing in its middle, so that a changed constant or a swapped axis shows.
"""

from collections.abc import Callable

import numpy as np
import pytest

from pyntpot.ink import (
    BrushStroke,
    Dip,
    Impression,
    Light,
    Pen,
    Sheet,
    Tuft,
    WashOptions,
    bokashi,
    brush_from_id,
    charge,
    cut_block,
    hatch,
    hatch_rows,
    ink_lines,
    lay_strokes,
    print_block,
    resist,
    salt,
    spatter,
    wash,
    wash_cells,
    wood_grain,
)

H, W = 90, 150


def _parts(field: np.ndarray) -> list[float]:
    """The mean of each of nine parts of a field, then the mean step from a pixel to the next."""
    means = [part.mean() for row in np.split(field, 3) for part in np.split(row, 3, axis=1)]
    return [float(value) for value in (*means, np.abs(np.diff(field, axis=1)).mean())]


def _ramp() -> np.ndarray:
    """A density that rises across the sheet and, less, down it."""
    across, down = np.arange(W) / W, np.arange(H)[:, None] / H
    return (0.15 + 0.6 * across + 0.2 * down).astype(np.float32)


def _disc(x: float, y: float, r: float) -> np.ndarray:
    """A hard round mask."""
    away = np.hypot(np.arange(W) - x, np.arange(H)[:, None] - y)
    return (away < r).astype(np.float32)


def _salt(sheet: Sheet) -> np.ndarray:
    """Eleven crystals on a graded wash, some against its edges."""
    return salt(_ramp(), sheet, count=11, size_px=13.0, seed=5, lift=0.8)


def _spatter(sheet: Sheet) -> np.ndarray:
    """Thirty drops, likelier to the right."""
    return spatter(w=sheet.w, h=sheet.h, count=30, size_px=(1.5, 11.0), seed=2, at=_ramp())


def _resist(sheet: Sheet) -> np.ndarray:
    """A candle rubbed over a disc of a graded wash."""
    return resist(_ramp(), 0.9 * _disc(60, 40, 38), sheet, grip=0.45)


def _charge(sheet: Sheet) -> np.ndarray:
    """Two drops of unlike size and strength in a wet disc, by a corner."""
    drops = np.maximum(0.9 * _disc(98, 30, 6), 0.5 * _disc(125, 55, 9))
    return charge(drops, sheet, reach_px=30.0, wet=1.4 * _disc(110, 40, 44), seed=3)


def _charge_coarse(sheet: Sheet) -> np.ndarray:
    """A drop with a reach so long that it is run on a coarser grid, and an even front."""
    return charge(_disc(40, 62, 7), sheet, reach_px=90.0, seed=1, feather=0.4)


def _charge_near(sheet: Sheet) -> np.ndarray:
    """A small reach, so that the drop is run on the finest grid there is."""
    return charge(_disc(112, 70, 5), sheet, reach_px=6.0, seed=2)


def _cells(sheet: Sheet) -> np.ndarray:
    """Four cells and a bare corner, in one pigment, with a gap between them."""
    labels = 1 + (np.arange(W) > 55).astype(int) + 2 * (np.arange(H)[:, None] > 38)
    labels = np.where(_disc(0, 0, 30) > 0, 0, labels)
    body = np.array([0.2, 0.5, 0.8, 0.35])
    options = WashOptions(wobble=3.0, dry=2.0, rim_px=6.0)
    return wash_cells(labels, sheet, body=body, pool_share=0.6, gap_px=2.4, options=options)[0]


def _rows(sheet: Sheet) -> np.ndarray:
    """Two hills and a hollow in hachures, one cut off flat, with a square left bare."""
    down, across = np.mgrid[0:H, 0:W] + 0.5
    field = np.zeros((H, W))
    for high, x, y, wide in ((50, 40, 35, 22), (35, 105, 60, 18), (-15, 120, 15, 14)):
        field += high * np.exp(-((across - x) ** 2 + (down - y) ** 2) / (2 * wide**2))
    bare = (np.abs(across - 60) < 9) & (np.abs(down - 50) < 7)
    light = Light(azimuth_deg=300.0, lit=0.3, shaded=0.85)
    rows = hatch_rows(np.minimum(field, 41), row=7, spacing_px=3.2, light=light, bare=bare, seed=5)
    return ink_lines(rows.lines, Pen(width_px=1.0), sheet, widths=rows.widths)


def _defaults(sheet: Sheet) -> np.ndarray:
    """Every seed and length left as it comes, one mark over another."""
    line = np.array([[8.0, 80.0], [140.0, 10.0]])
    laid = [
        salt(_ramp(), sheet, count=6, size_px=12.0),
        spatter(w=sheet.w, h=sheet.h, count=9, size_px=(2.0, 6.0)),
        charge(_disc(70, 40, 6), sheet, reach_px=20.0),
        ink_lines([line], brush_from_id("MAJ6-e", 9.0)[0], sheet),
        ink_lines(hatch(_ramp() * 0.8, angle=0.4), brush_from_id("MAJ6-e", 1.0)[0], sheet),
    ]
    return np.mean(laid, axis=0, dtype=np.float32)


def _close_cells(sheet: Sheet) -> np.ndarray:
    """Three upright cells with a gap of under a pixel, over two that touch."""
    labels = np.broadcast_to(1 + np.arange(W) // 50, (H, W))
    body = np.array([0.7, 0.3, 0.6])
    gapped = wash_cells(labels, sheet, body=body, pool_share=0.4, gap_px=0.8)[0]
    touching = wash_cells(labels, sheet, body=body, pool_share=0.4)[0]
    return np.vstack([gapped[:45], touching[45:]])


def _tangle(sheet: Sheet) -> np.ndarray:
    """A plate whose angle jumps every few pixels, so that strokes turn back and stop."""
    turn = np.random.default_rng(1).uniform(0, 6.3, (H // 6, W // 6)).repeat(6, 0).repeat(6, 1)
    strokes = hatch(np.full((H, W), 0.7), angle=turn, spacing_px=(3.0, 6.0), length_px=40)
    return ink_lines(strokes, brush_from_id("MAJ6-e", 1.0)[0], sheet)


def _thrice(sheet: Sheet) -> np.ndarray:
    """One stroke drawn three times, each with bristles of its own."""
    line = np.array([[12.0, 14.0], [80.0, 50.0], [140.0, 76.0]])
    return ink_lines([line, line, line], brush_from_id("MAJ6-e", 14.0)[0], sheet)


def _hatching(sheet: Sheet) -> np.ndarray:
    """A graded plate hatched along a turning angle, and inked."""
    angle = np.broadcast_to(np.arange(W) / W * 2.0, (H, W))
    strokes = hatch(
        np.clip(_ramp(), 0, 1), angle=angle, spacing_px=(2.5, 9.0), length_px=30, seed=4
    )
    return ink_lines(strokes, brush_from_id("MAJ6-e", 1.2)[0], sheet, seed=6)


def _graded(sheet: Sheet) -> np.ndarray:
    """A disc of wash graded by two arrays."""
    return wash(_disc(85, 45, 36), sheet, body=_ramp(), pool=0.4 * _ramp())


#: A leaf, a dry stroke on the side of the brush, a stem with pale ends and a tucked dot.
_SOFT = (
    BrushStroke(
        points=((8, 80), (40, 40), (90, 10)),
        tuft=Tuft(width_px=22),
        dip=Dip(),
        press=(0.1, 1, 0.05),
    ),
    BrushStroke(
        points=((60, 70), (100, 62), (140, 40)),
        tuft=Tuft(width_px=26, length=1.3, split=0.7, grain=0.7),
        dip=Dip(ink=0.8, belly=0.3, wet=0.5, carry=5),
        press=((0, 0.9), (0.6, 0.8), (1, 0.2)),
        lean=(0.7, 0.9),
        speed=(0.2, 1.0),
        seed=3,
    ),
    BrushStroke(
        points=((120, 6), (124, 40)),
        tuft=Tuft(width_px=30, length=0.3),
        dip=Dip(ink=0.4, edge=0.4, wet=0.8, ends=-0.5),
    ),
    BrushStroke(
        points=((20, 20), (26, 24)), tuft=Tuft(width_px=18), dip=Dip(ink=0.6), hidden=(True, True)
    ),
)


def _soft_brush(sheet: Sheet) -> np.ndarray:
    """Four strokes of a soft brush, each dry before the next."""
    return lay_strokes(np.zeros((H, W), np.float32), _SOFT, sheet)


def _soft_brush_wet(sheet: Sheet) -> np.ndarray:
    """The same four strokes run together, over a graded wash."""
    return lay_strokes(0.3 * _ramp(), _SOFT, sheet, run_px=5.0)


def _block_print(sheet: Sheet) -> np.ndarray:
    """A block cut from the four strokes and a bar, printed with its grain, out of register."""
    drawn = lay_strokes(np.zeros((H, W), np.float32), _SOFT, sheet)
    drawn[H // 2 :, W // 3 :] = 1
    how = Impression(grain=wood_grain(sheet), shift_px=(1.5, -0.5), fleck=0.6)
    grade = bokashi(sheet, (0, 0), (W, H), low=0.3)
    return print_block(cut_block(drawn, sheet), sheet, tone=grade, impression=how, seed=4)


PINS: dict[str, tuple[Callable[[Sheet], np.ndarray], list[float]]] = {
    "salt": (
        _salt,
        [0.27008, 0.3909, 0.69684, 0.35399, 0.47153, 0.70776, 0.41115, 0.59178, 0.83922, 0.02202],
    ),
    "spatter": (
        _spatter,
        [0.00599, 0.00729, 0.03313, 0.19691, 0.03904, 0.09174, 0.16775, 0.07314, 0.12174, 0.02211],
    ),
    "resist": (
        _resist,
        [0.1971, 0.22086, 0.68022, 0.28403, 0.35393, 0.74689, 0.40453, 0.57891, 0.81356, 0.02625],
    ),
    "charge": (
        _charge,
        [0.0, 0.11179, 0.10697, 0.0, 0.1261, 0.28183, 0.0, 0.00176, 0.13279, 0.00621],
    ),
    "charge-coarse": (
        _charge_coarse,
        [0.11944, 0.08532, 1e-05, 0.24913, 0.19808, 0.00116, 0.33424, 0.2904, 0.00858, 0.00751],
    ),
    "charge-near": (_charge_near, [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.07532, 0.00198]),
    "cells": (
        _cells,
        [0.08209, 0.38433, 0.45923, 0.51099, 0.32265, 0.36778, 0.69177, 0.38178, 0.43573, 0.01573],
    ),
    "close-cells": (
        _close_cells,
        [0.60145, 0.25907, 0.54682, 0.59434, 0.28644, 0.63914, 0.60489, 0.33335, 0.74166, 0.01704],
    ),
    "tangle": (
        _tangle,
        [0.60042, 0.66294, 0.6476, 0.66527, 0.68842, 0.61585, 0.7507, 0.65287, 0.64323, 0.11897],
    ),
    "thrice": (
        _thrice,
        [0.30737, 0.01286, 0.0, 0.12524, 0.53669, 0.0732, 0.0, 0.04945, 0.35726, 0.01036],
    ),
    "hatching": (
        _hatching,
        [0.43523, 0.50066, 0.57856, 0.40537, 0.59491, 0.68723, 0.56612, 0.58877, 0.72319, 0.1326],
    ),
    "rows": (
        _rows,
        [0.22547, 0.45592, 0.3368, 0.26428, 0.29919, 0.40809, 0.36941, 0.41214, 0.57495, 0.29363],
    ),
    "graded": (
        _graded,
        [2e-05, 0.26, 0.08753, 0.00175, 0.51944, 0.32234, 3e-05, 0.3806, 0.13819, 0.01054],
    ),
    "soft-brush": (
        _soft_brush,
        [0.18617, 0.29832, 0.1812, 0.4917, 0.32789, 0.13879, 0.17902, 0.05746, 0.0, 0.02295],
    ),
    "soft-brush-wet": (
        _soft_brush_wet,
        [0.26151, 0.4039, 0.35105, 0.55063, 0.4511, 0.3352, 0.28804, 0.24404, 0.24407, 0.01734],
    ),
    "block-print": (
        _block_print,
        [0.19594, 0.20353, 0.07018, 0.37372, 0.42051, 0.29316, 0.11531, 0.50425, 0.34479, 0.03413],
    ),
    "defaults": (
        _defaults,
        [0.11757, 0.17953, 0.26885, 0.14032, 0.28584, 0.24581, 0.20989, 0.18861, 0.28244, 0.01796],
    ),
}


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """The small sheet every mark here is laid on."""
    return Sheet(w=W, h=H, gran_px=4.0, seed=8)


@pytest.mark.parametrize("name", PINS, ids=PINS)
def test_a_mark_is_drawn_as_it_was(name: str, sheet: Sheet) -> None:
    """Each part of the sheet holds the pigment it did when the mark was pinned, as float32."""
    mark, parts = PINS[name]
    painted = mark(sheet)
    assert painted.dtype == np.float32
    assert _parts(painted) == pytest.approx(parts, abs=1e-5)
