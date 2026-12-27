"""Tests for what each mark does with `Sheet.scale`: its lengths are full-size pixels."""

from dataclasses import replace

import numpy as np
import pytest

from pyntpot.ink import (
    Blooms,
    Flow,
    Sheet,
    WashOptions,
    charge,
    salt,
    wash,
    wash_cells,
)

N = 1200
SCALES = pytest.mark.parametrize("scale", [0.5, 0.25, 0.2], ids=["half", "quarter", "fifth"])
#: A wash on paper with no grain and no wobble, whose edge can be measured.
_QUIET = WashOptions(wobble=0.0, dry=0.0, gran=0.0, uneven=0.0, tooth=0.0)


def _sheet(scale: float, n: int = N) -> Sheet:
    """A sheet `n` full-size pixels wide and a third as high, seen at a scale."""
    return Sheet(w=round(n * scale), h=round(n * scale) // 3, gran_px=4, seed=7, scale=scale)


def _slab(sheet: Sheet) -> np.ndarray:
    """A mask of the sheet's middle two thirds, across."""
    cover = np.zeros((sheet.h, sheet.w), np.float32)
    cover[:, sheet.w // 6 : -(sheet.w // 6)] = 1.0
    return cover


def _edge(scale: float, options: WashOptions) -> tuple[float, float, float]:
    """A wash's left edge in full-size pixels: its place, its softness and its rim's width."""
    sheet = _sheet(scale)
    dens = wash(_slab(sheet), sheet, body=0.5, pool=0.35, options=options).mean(axis=0)
    middle = dens[sheet.w * 4 // 10 : sheet.w * 6 // 10].mean()
    left = dens[: sheet.w // 2]
    climb = np.maximum.accumulate(left)
    low, high = np.interp([0.1 * middle, 0.9 * middle], climb, np.arange(len(left)))
    rim = np.count_nonzero(left > 1.1 * middle)
    return float(low + high) / 2 / scale, float(high - low) / scale, rim / scale


@SCALES
@pytest.mark.parametrize(
    "options",
    [
        replace(_QUIET, rim_px=16.0),
        replace(_QUIET, rim_px=40.0, flow=Flow(exp=0.3, ref_frac=0.1, frac=0.4)),
    ],
    ids=["rim", "flow"],
)
def test_a_proofed_wash_has_the_prints_edge(scale, options):
    """The edge lies within a pixel of the print's and is as soft, and its rim is as wide within two."""
    place, soft, rim = _edge(1.0, options)
    got = _edge(scale, options)
    assert got[0] == pytest.approx(place, abs=1 / scale)
    assert got[1] == pytest.approx(soft, abs=1 / scale)
    assert got[2] == pytest.approx(rim, abs=2 / scale)
    assert got[2] > 0


@SCALES
def test_a_bleed_carries_as_far_on_a_proof(scale):
    """In a wet area the pigment runs past the mask by the same share of the picture."""

    def beyond(scale: float) -> float:
        sheet = _sheet(scale)
        options = replace(
            _QUIET, wet=np.ones((sheet.h, sheet.w), np.float32), bleed_px=30.0, bleed_mix=1.0
        )
        dens = wash(_slab(sheet), sheet, body=0.5, pool=0.0, options=options)
        return float(dens[:, : sheet.w // 6].sum() / dens.sum())

    assert beyond(scale) == pytest.approx(beyond(1.0), rel=0.15)


@SCALES
def test_the_gap_between_cells_keeps_its_width(scale):
    """The dry paper between two cells is as wide a share of the picture on a proof."""

    def bare(scale: float) -> float:
        sheet = _sheet(scale)
        labels = np.ones((sheet.h, sheet.w), int)
        labels[:, sheet.w // 2 :] = 2
        options = replace(
            _QUIET,
        )
        dens = wash_cells(
            labels, sheet, body=np.full(2, 0.5), pool_share=0.0, gap_px=40.0, options=options
        )[0]
        return float((1.0 - np.minimum(dens / 0.5, 1.0)).sum() / dens.size * N)

    assert bare(1.0) == pytest.approx(40.0, abs=3)
    assert bare(scale) == pytest.approx(bare(1.0), abs=1 / scale)


@SCALES
def test_a_star_of_salt_keeps_its_size(scale):
    """The paper one crystal clears is the same share of the picture on a proof."""

    def cleared(scale: float) -> float:
        sheet = _sheet(scale)
        flat = np.full((sheet.h, sheet.w), 0.6, np.float32)
        stars = [salt(flat, sheet, count=1, size_px=60, seed=seed) for seed in range(8)]
        return float(np.mean([(star < 0.4).mean() for star in stars]))

    assert cleared(scale) == pytest.approx(cleared(1.0), rel=0.15)


@pytest.mark.parametrize("reach", [30, 90], ids=["short", "long"])
def test_a_drop_covers_between_half_and_all_of_the_prints_on_a_proof(reach):
    """`charge` promises no more than this: at a fifth, over half of what it covers in the print."""

    def covered(scale: float) -> float:
        n = round(600 * scale)
        sheet = Sheet(w=n, h=n, gran_px=4, seed=4, scale=scale)
        y, x = np.mgrid[:n, :n] + 0.5
        drop = np.clip(25 * scale - np.hypot(x - n / 2, y - n / 2) + 0.5, 0, 1) * 0.6
        laid = [charge(drop, sheet, reach_px=reach, seed=seed) > 0.06 for seed in (1, 2, 3)]
        return float(np.mean(laid))

    assert 0.5 < covered(0.2) / covered(1.0) < 1.1


def test_the_least_bloom_follows_the_scale():
    """A bloom held at its least size is half as wide in pixels at half the scale."""

    def lifted(scale: float) -> int:
        n = round(120 * scale)
        sheet = Sheet(w=n, h=n, gran_px=4, seed=4, scale=scale, damp=0.0)
        flat = np.ones((n, n), np.float32)
        plain = replace(
            _QUIET,
        )
        blooms = Blooms(count=1, seed=2, radius_frac=0.001, lift=0.9, warp=0.0, edge_clear=2.0)
        bloomed = replace(_QUIET, blooms=blooms)
        with_one, without = (
            wash(flat, sheet, body=0.5, pool=0.0, options=o) for o in (bloomed, plain)
        )
        return int((with_one < 0.5 * without).sum())

    assert 0 < 2.5 * lifted(1.0) < lifted(2.0)
