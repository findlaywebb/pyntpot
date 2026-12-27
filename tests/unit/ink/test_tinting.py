"""Tints: a tone as crayon grain, stipple, rules or mezzotint."""

import math
from itertools import pairwise
from typing import get_args

import numpy as np
import pytest

from pyntpot.ink.sheet import Sheet
from pyntpot.ink.tinting import TintKind, tint

S = 200
every_kind = pytest.mark.parametrize("kind", get_args(TintKind))


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """One sheet for every tint here."""
    return Sheet(w=S, h=S, gran_px=4.0, seed=3)


def block(tone: float) -> np.ndarray:
    """An even tone inside a bare margin."""
    plate = np.zeros((S, S), np.float32)
    plate[30:170, 30:170] = tone
    return plate


@every_kind
def test_a_darker_tone_is_a_darker_tint(sheet: Sheet, kind: TintKind) -> None:
    """The mean density is in proportion to the tone, from a twentieth to nine tenths, whatever the kind."""
    tones = (0.05, 0.2, 0.4, 0.6, 0.9)
    laid = [float(tint(block(t), sheet, kind=kind)[40:160, 40:160].mean()) for t in tones]
    assert laid == sorted(laid)
    shares = [got / tone for got, tone in zip(laid, tones, strict=True)]
    assert min(shares) > 0.65
    assert max(shares) < 1.3
    assert max(shares) < 1.35 * min(shares)


@every_kind
def test_it_keeps_to_its_tone(sheet: Sheet, kind: TintKind) -> None:
    """A few pixels outside the tone there is nothing, and with no tone at all nothing anywhere."""
    laid = tint(block(0.8), sheet, kind=kind)
    laid[25:175, 25:175] = 0
    assert not laid.any()
    assert not tint(block(0.0), sheet, kind=kind).any()


@every_kind
def test_it_is_grain_and_no_flat_grey(sheet: Sheet, kind: TintKind) -> None:
    """Inside a tone the density goes from nearly paper to nearly full, and a seed repeats it."""
    laid = tint(block(0.5), sheet, kind=kind)
    inside = laid[40:160, 40:160]
    assert inside.std() > 0.15
    assert np.array_equal(laid, tint(block(0.5), sheet, kind=kind))
    assert not np.array_equal(laid, tint(block(0.5), sheet, kind=kind, seed=1))


@every_kind
def test_its_grain_follows_the_sheets_scale(sheet: Sheet, kind: TintKind) -> None:
    """At twice the scale the density changes about half as much from a pixel to the next."""
    large = Sheet(w=2 * S, h=2 * S, gran_px=4.0, seed=3, scale=2.0)
    steps = [
        float(np.abs(np.diff(laid, axis=0)).mean())
        for laid in (
            tint(block(0.5), sheet, kind=kind, angle=0)[40:160, 40:160],
            tint(block(0.5).repeat(2, 0).repeat(2, 1), large, kind=kind, angle=0)[80:320, 80:320],
        )
    ]
    assert 0.35 < steps[1] / steps[0] < 0.75


@every_kind
def test_a_proof_is_as_dark_as_the_print(sheet: Sheet, kind: TintKind) -> None:
    """At a quarter of the size a tint has the print's mean, and little grain left if it is grain."""
    proof = Sheet(w=S // 4, h=S // 4, gran_px=4.0, seed=3, scale=0.25)
    for tone in (0.15, 0.5):
        full = tint(block(tone), sheet, kind=kind)[40:160, 40:160]
        small = tint(np.full((50, 50), tone, np.float32), proof, kind=kind)[8:42, 8:42]
        assert small.mean() == pytest.approx(full.mean(), abs=0.09)
        assert small.std() < 0.6 * full.std()


def test_a_crayon_tires_along_its_angle(sheet: Sheet) -> None:
    """The side it starts from is darker than the side it ends on, whichever way it is worked."""
    for angle in (0.0, math.pi / 2, math.pi):
        laid = tint(block(0.5), sheet, angle=angle)[30:170, 30:170]
        turned = np.rot90(laid, round(angle / (math.pi / 2)))
        assert turned[:, :35].mean() > 1.15 * turned[:, -35:].mean()


def test_a_crayon_matches_the_grain_of_a_lithograph(sheet: Sheet) -> None:
    """Its spread at a pixel and at 1 to 3 pixels is a scanned lithograph's, over its darkness."""
    laid = tint(block(0.55), sheet)[60:140, 60:140]
    soft = [laid]
    for size in (1, 3):
        kernel = np.exp(-0.5 * (np.arange(-9, 10) / size) ** 2)
        kernel /= kernel.sum()
        rows = np.apply_along_axis(np.convolve, 0, laid, kernel, "same")
        soft.append(np.apply_along_axis(np.convolve, 1, rows, kernel, "same"))
    spreads = [float((a - b)[10:-10, 10:-10].std() / laid.mean()) for a, b in pairwise(soft)]
    assert 0.35 < spreads[0] < 0.6
    assert 0.03 < spreads[1] < 0.15


def test_a_stipples_dots_merge_at_the_darkest(sheet: Sheet) -> None:
    """At a tone of 1 they close over nearly all the paper, and at a half they are apart."""
    full, half = (tint(block(t), sheet, kind="stipple")[40:160, 40:160] for t in (1.0, 0.5))
    assert (full > 0.5).mean() > 0.95
    assert (half < 0.1).mean() > 0.25


def test_a_rule_thins_away_at_both_ends(sheet: Sheet) -> None:
    """In the last pixels of a tone the rules are under half as wide as in its middle."""
    laid = tint(block(0.8), sheet, kind="ruled", angle=0.0).mean(0)
    middle = laid[80:120].mean()
    assert laid[30:33].mean() < 0.5 * middle
    assert laid[166:170].mean() < 0.5 * middle


def test_rules_run_along_the_angle_at_their_spacing(sheet: Sheet) -> None:
    """Level rules 8 pixels apart leave 17 or 18 dark rows in 140, each as wide as the tone asks."""
    laid = tint(block(0.5), sheet, kind="ruled", grain_px=8.0, angle=0.0)
    dark = laid[30:170, 60:140].mean(1) > 0.4
    assert 16 <= np.count_nonzero(np.diff(dark.astype(int)) == 1) <= 18
    assert laid[30:170, 60:140].mean() == pytest.approx(0.5, abs=0.1)


@pytest.mark.parametrize(
    ("tone", "grain", "says"),
    [
        (np.full((S, S), 1.5), None, "0 to 1"),
        (np.zeros((9, 9)), None, "tone"),
        (np.full((S, S), 0.5), 0.0, "grain_px"),
        (np.full((S, S), 0.5), math.inf, "grain_px"),
    ],
    ids=["over", "shape", "none", "endless"],
)
def test_what_makes_no_tint_is_refused(
    sheet: Sheet, tone: np.ndarray, grain: float | None, says: str
) -> None:
    """The message says what is wrong."""
    with pytest.raises(ValueError, match=says):
        tint(tone, sheet, grain_px=grain)
