"""Many strokes laid with one brush: one density, each stroke its own."""

from dataclasses import replace

import numpy as np
import pytest

from pyntpot.ink.brush import Brush, brush_from_id, ink_aux, scaled_brush
from pyntpot.ink.keyed import keyed_rng, line_key
from pyntpot.ink.line_inking import ink_lines
from pyntpot.ink.pad import ink_density
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.stamping import stamp

H, W = 90, 160
LINE = np.array([[10.0, 20.0], [70.0, 26.0], [140.0, 18.0]])
LOW = np.array([[12.0, 70.0], [150.0, 74.0]])


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """One sheet for every stroke here."""
    return Sheet(w=W, h=H, gran_px=5.0, seed=3)


@pytest.fixture(scope="module")
def pen() -> Brush:
    """A pen of the brush sheet."""
    return brush_from_id("MAJ6-a", 2.0)[0]


def test_one_line_is_the_stroke_a_loop_would_lay(sheet: Sheet, pen: Brush) -> None:
    """A single line comes out as `stamp` and `ink_density` lay it, from the line's own generator."""
    acc = np.zeros((H, W), np.float32)
    aux = ink_aux((H, W), pen)
    stamp(acc, LINE, pen, keyed_rng(7, *line_key(LINE, 1.0), 0), aux)
    assert np.array_equal(ink_lines([LINE], pen, sheet, seed=7), ink_density(acc, pen, sheet, aux))


def test_a_stroke_does_not_depend_on_the_others(sheet: Sheet, pen: Brush) -> None:
    """Without a directional break, taking one stroke out leaves the other as it was, to rounding."""
    plain = replace(pen, dir_dry=False)
    both = ink_lines([LOW, LINE], plain, sheet, seed=7)
    alone = ink_lines([LINE], plain, sheet, seed=7)
    assert np.allclose(both[:45], alone[:45], atol=1e-5)
    assert both[60:].any()


def test_a_break_measured_over_all_the_ink_shifts_it_a_little(sheet: Sheet, pen: Brush) -> None:
    """With one, the other's bristles stay where they were and its density moves by hundredths."""
    both = ink_lines([LOW, LINE], pen, sheet, seed=7)[:45]
    alone = ink_lines([LINE], pen, sheet, seed=7)[:45]
    assert 0.0 < np.abs(both - alone).max() < 0.05
    assert np.array_equal(both > 0.05, alone > 0.05)


def test_a_line_drawn_again_is_another_stroke(sheet: Sheet, pen: Brush) -> None:
    """A repeated line is told apart by its count: its second and third strokes have bristles of their own."""
    lay = {}
    for counts in ((0, 1), (0, 0)):
        acc, aux = np.zeros((H, W), np.float32), ink_aux((H, W), pen)
        for count in counts:
            stamp(acc, LINE, pen, keyed_rng(7, *line_key(LINE, 1.0), count), aux)
        lay[counts] = ink_density(acc, pen, sheet, aux)
    twice = ink_lines([LINE, LINE], pen, sheet, seed=7)
    assert np.array_equal(twice, lay[0, 1])
    assert not np.array_equal(twice, lay[0, 0])
    thrice = ink_lines([LINE] * 3, pen, sheet, seed=7)
    acc, aux = np.zeros((H, W), np.float32), ink_aux((H, W), pen)
    for count in range(3):
        stamp(acc, LINE, pen, keyed_rng(7, *line_key(LINE, 1.0), count), aux)
    assert np.array_equal(thrice, ink_density(acc, pen, sheet, aux))


def test_a_proofs_stroke_is_named_as_the_prints(pen: Brush) -> None:
    """At a fifth of the size a line between half pixels has the generator it has at full size."""
    whole = np.array([[10.5, 22.5], [71.5, 28.5], [140.5, 21.5]])
    small = Sheet(w=W // 5, h=H // 5, gran_px=5.0, seed=3, scale=0.2)
    acc, fine = np.zeros((H // 5, W // 5), np.float32), scaled_brush(pen, 0.2)
    aux = ink_aux(acc.shape, fine)
    stamp(acc, whole * 0.2, fine, keyed_rng(7, *line_key(whole, 1.0), 0), aux)
    laid = ink_lines([whole * 0.2], pen, small, seed=7)
    assert np.array_equal(laid, ink_density(acc, fine, small, aux))


def test_a_seed_is_another_hand(sheet: Sheet, pen: Brush) -> None:
    """The same lines and seed repeat, and another seed draws them otherwise."""
    first = ink_lines([LINE, LOW], pen, sheet, seed=1)
    assert np.array_equal(first, ink_lines([LINE, LOW], pen, sheet, seed=1))
    assert not np.array_equal(first, ink_lines([LINE, LOW], pen, sheet, seed=2))


def test_a_profile_sets_each_strokes_width(sheet: Sheet, pen: Brush) -> None:
    """A stroke given a taper is thinner at its end, and one given none is as it was."""
    taper = np.array([1.5, 0.2])
    pen = replace(pen, dir_dry=False)
    got = ink_lines([LINE, LOW], pen, sheet, seed=7, widths=[taper, None])
    plain = ink_lines([LINE, LOW], pen, sheet, seed=7)
    assert got[:45, 15:50].sum() > plain[:45, 15:50].sum()
    assert got[:45, 100:135].sum() < plain[:45, 100:135].sum()
    assert np.allclose(got[60:], plain[60:], atol=1e-5)


def test_points_may_be_pairs(sheet: Sheet, pen: Brush) -> None:
    """A line given as a list of pairs is the same stroke as one given as an array."""
    pairs = [(10.0, 20.0), (70.0, 26.0), (140.0, 18.0)]
    assert np.array_equal(ink_lines([pairs], pen, sheet), ink_lines([LINE], pen, sheet))


def test_no_lines_is_bare_paper(sheet: Sheet, pen: Brush) -> None:
    """Nothing to draw gives a density of 0 all over the sheet."""
    got = ink_lines([], pen, sheet)
    assert got.shape == (H, W)
    assert not got.any()


def test_a_profile_missing_is_refused(sheet: Sheet, pen: Brush) -> None:
    """Profiles are one a line, and any other count raises with both counts."""
    with pytest.raises(ValueError, match=r"^widths holds 1 profiles, and there are 2 lines$"):
        ink_lines([LINE, LOW], pen, sheet, widths=[None])
