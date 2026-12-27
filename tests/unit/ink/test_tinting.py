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


@pytest.mark.parametrize("ground", [0.08, 0.0], ids=["in-a-pale-tone", "on-bare-paper"])
def test_one_dark_pixel_makes_no_large_dot(ground: float) -> None:
    """Whichever pixel is dark, it adds a dot of under 14 pixels of ink, where a pale tone's have 8."""
    sheet = Sheet(w=40, h=40, gran_px=4.0, seed=3)
    pale = np.full((40, 40), ground, np.float32)
    plain = tint(pale, sheet, kind="stipple", grain_px=2.6)
    most = 0.0
    for y in range(14, 26):
        for x in range(14, 26):
            specked = pale.copy()
            specked[y, x] = 0.9
            laid = tint(specked, sheet, kind="stipple", grain_px=2.6)
            most = max(most, float((laid - plain).sum()))
    assert most < 14


def test_a_speckled_tone_is_stippled_as_dark_as_its_mean(sheet: Sheet) -> None:
    """A dot that takes its size from the one speck under it lays a third too much ink."""
    noise = np.random.default_rng(1).uniform(-0.45, 0.45, (S, S)).astype(np.float32)
    laid = tint(np.where(block(1) > 0, 0.5 + noise, 0), sheet, kind="stipple")
    assert laid[40:160, 40:160].mean() == pytest.approx(0.5, abs=0.06)


def test_a_stipple_is_as_dark_at_its_edge_as_in_its_middle(sheet: Sheet) -> None:
    """The bare paper past a shape is not read, so the last pixels inside it do not pale."""
    laid = tint(block(0.7), sheet, kind="stipple")
    rows = (
        laid[30:34, 40:160],
        laid[166:170, 40:160],
        laid[40:160, 30:34].T,
        laid[40:160, 166:170].T,
    )
    assert np.mean(rows) > 0.93 * laid[60:140, 60:140].mean()


def test_a_proofs_stipple_keeps_the_tones_detail() -> None:
    """Stripes of 9 pixels are told apart on a proof a third the size, whose pixels are as large as a dot."""
    apart = []
    for scale, half in ((1.0, 9), (1 / 3, 3)):
        side = round(300 * scale)
        dark = np.arange(side) // half % 2 == 1
        tone = np.tile(np.where(dark, 0.8, 0.2).astype(np.float32), (side, 1))
        paper = Sheet(w=side, h=side, gran_px=4.0, seed=3, scale=scale)
        laid = tint(tone, paper, kind="stipple").mean(0)
        apart.append(laid[dark].mean() - laid[~dark].mean())
    assert apart[1] > 0.6 * apart[0]


def test_a_rule_thins_away_at_both_ends(sheet: Sheet) -> None:
    """In the last pixels of a tone the rules are under half as wide as in its middle."""
    laid = tint(block(0.8), sheet, kind="ruled", angle=0.0).mean(0)
    middle = laid[80:120].mean()
    assert laid[30:33].mean() < 0.5 * middle
    assert laid[166:170].mean() < 0.5 * middle


@pytest.mark.parametrize("angle", [0.0, 0.5, -0.8], ids=["level", "slanting", "steep"])
@pytest.mark.parametrize("tone", [0.3, 0.6, 0.9])
def test_a_ruled_shape_of_any_size_is_as_dark_as_a_large_one(
    sheet: Sheet, tone: float, angle: float
) -> None:
    """A bar 3 pixels wide lies either way, and a swatch, and a field: each has 0.75 to 1 of the tone asked for."""
    for wide, tall in ((150, 150), (60, 40), (16, 12), (120, 10), (3, 150), (150, 3), (4, 150)):
        laid = []
        for seed in range(4):
            plate = np.zeros((S, S), np.float32)
            plate[20 + seed : 20 + seed + tall, 20 + 2 * seed : 20 + 2 * seed + wide] = tone
            laid.append(tint(plate, sheet, kind="ruled", angle=angle, seed=seed).sum())
        assert 0.75 < np.mean(laid) / (wide * tall * tone) < 1, (wide, tall)


@pytest.mark.parametrize("wide", [2, 3, 6, 10], ids=lambda wide: f"{wide}-px")
def test_no_seed_leaves_a_bar_along_the_rules_bare(sheet: Sheet, wide: int) -> None:
    """A level bar under level rules is within a quarter of its mean tone at each of twelve places."""
    laid = []
    for top in range(40, 52):
        plate = np.zeros((S, S), np.float32)
        plate[top : top + wide, 20:180] = 0.6
        laid.append(float(tint(plate, sheet, kind="ruled", angle=0.0).sum()))
    assert min(laid) > 0.75 * np.mean(laid)
    assert max(laid) < 1.25 * np.mean(laid)


def test_a_rule_that_cuts_a_corner_is_no_dot(sheet: Sheet) -> None:
    """Wherever a dark square falls under the rules, its corners have little ink over a pixel and a half out."""
    for x in range(8):
        plate = np.zeros((S, S), np.float32)
        plate[40:70, 40 + x : 70 + x] = 0.9
        laid = tint(plate, sheet, kind="ruled")
        row, column = np.indices(plate.shape)
        down = np.maximum(np.maximum(40 - row, row - 69), 0)
        across = np.maximum(np.maximum(40 + x - column, column - 69 - x), 0)
        assert laid[(down > 0) & (across > 0) & (np.hypot(down, across) > 1.5)].sum() < 0.2


def test_rules_run_along_the_angle_at_their_spacing(sheet: Sheet) -> None:
    """Level rules 8 pixels apart leave 17 or 18 dark rows in 140, each as wide as the tone asks."""
    laid = tint(block(0.5), sheet, kind="ruled", grain_px=8.0, angle=0.0)
    dark = laid[30:170, 60:140].mean(1) > 0.4
    assert 16 <= np.count_nonzero(np.diff(dark.astype(int)) == 1) <= 18
    assert laid[30:170, 60:140].mean() == pytest.approx(0.5, abs=0.1)


@pytest.mark.parametrize("kind", ["crayon", "mezzotint"])
def test_a_proofs_grain_stays_inside_a_curved_edge(kind: TintKind) -> None:
    """On a proof of a disc no pixel that has no tone has any ink."""
    row, column = np.indices((60, 60))
    disc = (np.hypot(row - 29.5, column - 29.5) < 21) * np.float32(0.8)
    laid = tint(disc, Sheet(w=60, h=60, gran_px=4.0, seed=3, scale=0.25), kind=kind)
    assert laid[disc > 0].mean() > 0.5
    assert not laid[disc == 0].any()


def test_a_kind_there_is_not_is_refused(sheet: Sheet) -> None:
    """The message names the four there are."""
    with pytest.raises(ValueError, match="crayon, stipple, ruled, mezzotint"):
        tint(block(0.5), sheet, kind="hatched")  # ty: ignore[invalid-argument-type]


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
