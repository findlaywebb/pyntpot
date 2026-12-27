"""Tests for `Sheet.scale`: a proof is the print made smaller."""

import numpy as np
import pytest
from PIL import Image

from pyntpot.ink import Canvas, PaperStyle, Sheet, paper_plate

W, H = 1000, 600
SCALES = pytest.mark.parametrize("scale", [0.5, 0.25, 0.2], ids=["half", "quarter", "fifth"])
FIELDS = ("paper", "coarse", "fine", "wet", "gran")


def _sheet(scale: float, fibre: float = 0.3) -> Sheet:
    """The one sheet, seen at a scale."""
    w, h = round(W * scale), round(H * scale)
    return Sheet(w=w, h=h, gran_px=4, seed=3, fibre=fibre, scale=scale)


def _brought_down(field: np.ndarray, scale: float) -> np.ndarray:
    """A full-size field averaged down to a proof's size."""
    size = (round(W * scale), round(H * scale))
    return np.asarray(Image.fromarray(field).resize(size, Image.Resampling.BOX))


@pytest.fixture(scope="module")
def full() -> Sheet:
    """The sheet at full size, which no test changes."""
    return _sheet(1.0)


@SCALES
@pytest.mark.parametrize("name", FIELDS)
def test_a_proofs_fields_are_the_prints(full, scale, name):
    """Each field of a proof is the full-size one brought down: in the same places and as strong."""
    want, got = _brought_down(getattr(full, name), scale), getattr(_sheet(scale), name)
    assert np.corrcoef(want.ravel(), got.ravel())[0, 1] > 0.99
    assert got.std() == pytest.approx(want.std(), rel=0.2)
    assert got.mean() == pytest.approx(want.mean(), abs=0.03)


@SCALES
def test_a_later_field_is_the_prints_too(scale):
    """`noise` goes on from where the full-size sheet's generator is, its cell in full-size pixels."""
    want = _brought_down(_sheet(1.0).noise(60.0, 2), scale)
    assert np.corrcoef(want.ravel(), _sheet(scale).noise(60.0, 2).ravel())[0, 1] > 0.99


def test_a_magnified_sheet_is_the_same_sheet(full):
    """At a scale of 2 the fields are the full-size ones seen larger."""
    twice = _sheet(2.0)
    for name in FIELDS:
        small = np.asarray(
            Image.fromarray(getattr(twice, name)).resize((W, H), Image.Resampling.BOX)
        )
        assert np.corrcoef(small.ravel(), getattr(full, name).ravel())[0, 1] > 0.99, name


def test_fibre_changes_the_paper_field_alone_on_a_proof():
    """The fibre is drawn last at any scale, so the other four fields are as they were without it."""
    laid, plain = _sheet(0.25), _sheet(0.25, fibre=0.0)
    assert not np.array_equal(laid.paper, plain.paper)
    for name in FIELDS[1:]:
        assert np.array_equal(getattr(laid, name), getattr(plain, name)), name


def test_a_proofs_paper_is_the_prints(full):
    """The worn edge, the vignette and the mottle of a proof's paper lie where the print's do."""
    style = PaperStyle(paper_foxing=0.0)
    plate = paper_plate(_sheet(1.0), Canvas.pixels(w=W, h=H), style)
    proof = paper_plate(_sheet(0.25), Canvas.pixels(w=W // 4, h=H // 4), style)
    off = np.abs(_brought_down(plate[..., 2], 0.25) - proof[..., 2])
    assert off.mean() < 0.004
    assert off.max() < 0.03


@pytest.mark.parametrize("scale", [2.0, 0.5, 0.2], ids=["twice", "half", "fifth"])
def test_a_papers_grid_keeps_its_place(scale):
    """The notebook grid has as many squares at any scale, and darkens the paper as much."""
    bare = PaperStyle(paper_tooth=0.0, paper_worn=0.0, paper_vignette=0.0, paper_foxing=0.0)
    grid = PaperStyle(
        paper_tooth=0.0,
        paper_worn=0.0,
        paper_vignette=0.0,
        paper_foxing=0.0,
        grid=True,
        grid_spacing_px=50.0,
    )

    def taken(scale: float) -> np.ndarray:
        canvas = Canvas.pixels(w=round(W * scale), h=round(H * scale))
        plates = [paper_plate(_sheet(scale), canvas, style) for style in (bare, grid)]
        return (plates[0] - plates[1])[..., 0]

    row = taken(scale)[round(25 * scale)]
    starts = np.flatnonzero((row > 0) & (np.roll(row, 1) == 0)) + (row[0] > 0)
    assert len(starts) == W // 50
    assert taken(scale).mean() == pytest.approx(taken(1.0).mean(), rel=0.05)


@pytest.mark.parametrize("scale", [0.0, -1.0, np.nan, np.inf], ids=["0", "under", "nan", "inf"])
def test_a_scale_that_means_nothing_is_refused(scale):
    """A scale that is not over 0 or not finite is refused by name."""
    with pytest.raises(ValueError, match="scale is over 0"):
        Sheet(w=50, h=50, gran_px=4, scale=scale)
