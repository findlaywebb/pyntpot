"""Tests for the kinds of paper, and a sheet of one."""

from dataclasses import replace

import numpy as np
import pytest

from pyntpot.ink import (
    BrushStroke,
    Canvas,
    Dip,
    PaperStyle,
    Sheet,
    Tuft,
    brush_mark,
    paper_plate,
    resized,
)
from pyntpot.ink.paper_kinds import PAPER_KINDS, relief

KINDS = pytest.mark.parametrize("kind", sorted(PAPER_KINDS))
FIELDS = ("coarse", "fine", "wet", "gran")


def _sheet(kind: str | None, scale: float = 1.0) -> Sheet:
    """A sheet 450 by 300 at full size."""
    w, h = round(450 * scale), round(300 * scale)
    return Sheet(w=w, h=h, gran_px=4, seed=5, kind=kind, scale=scale)


@KINDS
@pytest.mark.parametrize("scale", [1.0, 1 / 3, 0.2], ids=["print", "third", "fifth"])
def test_a_brush_touches_the_share_it_is_pressed_at(kind, scale):
    """A height is evenly spread, on a proof too: a pressure of 0.3 touches three tenths."""
    height = _sheet(kind, scale).height
    for press in (0.1, 0.3, 0.8):
        assert (height > 1 - press).mean() == pytest.approx(press, abs=0.02)


@KINDS
def test_the_paper_is_the_height(kind):
    """What a pen rides over is the relief water runs over, at the spread a plain sheet has."""
    sheet = _sheet(kind)
    assert np.corrcoef(sheet.paper.ravel(), sheet.height.ravel())[0, 1] > 0.95
    assert sheet.paper.std() == pytest.approx(0.115, abs=0.01)
    assert sheet.paper.mean() == pytest.approx(0.5, abs=0.01)


def test_a_kind_moves_no_other_field():
    """The four other fields are a plain sheet's, to the bit, and so is one drawn after them."""
    plain, cold = _sheet(None), _sheet("cold")
    for name in FIELDS:
        assert np.array_equal(getattr(plain, name), getattr(cold, name)), name
    assert np.array_equal(plain.noise(30.0), cold.noise(30.0))


def test_a_proofs_height_is_the_prints():
    """A proof's paper stands up where the print's does."""
    down = resized(_sheet("rough").height, w=150, h=100)
    assert np.corrcoef(down.ravel(), _sheet("rough", 1 / 3).height.ravel())[0, 1] > 0.97


@pytest.mark.parametrize(("smooth", "coarse"), [("hot", "cold"), ("cold", "rough")])
def test_the_pressed_papers_go_from_smooth_to_coarse(smooth, coarse):
    """A coarser paper's height changes less from one pixel to the next: its bumps are wider."""
    steep = {k: np.abs(np.diff(_sheet(k).height, axis=1)).mean() for k in (smooth, coarse)}
    assert steep[coarse] < steep[smooth]


def test_silk_is_woven():
    """Silk's height repeats about 3 pixels apart, over what is finer and coarser; a felt's does not."""

    def stands_over(kind: str, least: float, most: float) -> float:
        rows = _sheet(kind).height - 0.5
        power = (np.abs(np.fft.rfft(rows, axis=1)) ** 2).mean(0)[1:]
        apart = 450 / np.arange(1, len(power) + 1)
        beside = power[(apart > least) & (apart < most)].mean()
        return float(power[(apart > 2.6) & (apart < 3.3)].mean() / beside)

    assert min(stands_over("silk", 2.0, 2.5), stands_over("silk", 3.8, 6)) > 3
    assert min(stands_over("cold", 2.0, 2.5), stands_over("cold", 3.8, 6)) < 0.5


def test_silk_threads_are_of_unequal_weight():
    """Some threads stand up along their whole length and others lie low, so silk is no screen."""
    along = np.convolve(_sheet("silk").height.mean(0), np.ones(6) / 6, "valid")
    assert along.std() > 0.028


def test_the_seed_makes_the_relief():
    """The same seed gives the same paper, another seed another."""
    first = relief("washi", (80, 90), 4)
    assert np.array_equal(first, relief("washi", (80, 90), 4))
    assert abs(np.corrcoef(first.ravel(), relief("washi", (80, 90), 5).ravel())[0, 1]) < 0.2


def test_a_soft_brush_breaks_on_the_kinds_own_hills():
    """A dry stroke of a soft brush leaves ink where a sheet of a kind stands up, not elsewhere."""
    sheet = _sheet("rough")
    way = np.array([[40.0, 150.0], [410.0, 150.0]])
    dry = BrushStroke(points=way, tuft=Tuft(width_px=60, grain=1), dip=Dip(wet=0.1), speed=1)
    mark = brush_mark(dry, sheet)
    x0, y0, x1, y1 = mark.box
    height = sheet.height[y0:y1, x0:x1]
    given = brush_mark(dry, sheet, height=sheet.height)
    assert np.array_equal(mark.ink, given.ink)
    assert height[mark.ink > 0.1].mean() > 0.55


def test_a_sheet_with_no_kind_has_no_height():
    """Asking a plain sheet its height is refused, with what to do about it."""
    with pytest.raises(ValueError, match="kind='cold'"):
        _ = _sheet(None).height


def test_an_unknown_kind_is_refused():
    """A kind that is not one of the six is refused, and the six are named."""
    with pytest.raises(ValueError, match=r"cold.*xuan.*got 'vellum'"):
        _sheet("vellum")


def test_a_window_keeps_its_part_of_the_height():
    """A part of a sheet of a kind has that part of its height."""
    sheet = _sheet("cold")
    part = sheet._window(slice(20, 80), slice(30, 130))
    assert np.array_equal(part.height, sheet.height[20:80, 30:130])
    assert np.array_equal(part.paper, sheet.paper[20:80, 30:130])


def test_the_plate_is_lit_from_one_side():
    """A relief is brighter on its upper left than its lower right, and no darker on the whole."""
    style = PaperStyle(paper_worn=0, paper_vignette=0, paper_foxing=0)
    sheet = _sheet("rough")
    plate = paper_plate(sheet, Canvas.pixels(w=450, h=300), style)[..., 1]
    smooth = replace(style, paper_tooth=0.0)
    flat = paper_plate(sheet, Canvas.pixels(w=450, h=300), smooth)[..., 1]
    assert plate.mean() == pytest.approx(flat.mean(), abs=1 / 255)
    down, across = np.gradient(sheet.paper)
    assert np.corrcoef((down + across).ravel(), plate.ravel())[0, 1] > 0.6
