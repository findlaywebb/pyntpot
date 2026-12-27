"""What a recipe lays on a small sheet, against the same thing on the full-size one."""

import dataclasses
from collections.abc import Sequence

import numpy as np
import pytest

from pyntpot.ink import Handling, Pen, Shape, Sheet, ink_lines

from support.recipes import GREEN, RED, box, laid, only

#: The print's size, how many times smaller the proof is, and the side of a block of the proof.
W, H, K, BLOCK = 180, 120, 3, 5


def drawing(k: float) -> list[Shape]:
    """A box that lies partly behind another, both outlined, so many times the size."""
    look = {"fill": GREEN, "stroke": RED, "stroke_width": 3 * k}
    back, front = (18, 18, 111, 102), (81, 42, 162, 87)
    return [box(*(at * k for at in corners), **look) for corners in (back, front)]


def own_stroke(lines: Sequence[np.ndarray], width: float, sheet: Sheet, seed: int) -> np.ndarray:
    """A caller's own stroke: an even pen, half as wide again as it is told."""
    return ink_lines(lines, Pen.ruling(1.5 * width), sheet, seed=seed)


def blocks(density: np.ndarray, side: int) -> np.ndarray:
    """The mean of each block."""
    h, w = density.shape
    return density.reshape(h // side, side, w // side, side).mean(axis=(1, 3))


FILL = Handling(stroke="none", pigment="indigo")
LINE = Handling(body=0.0, ink="indigo")
APART = (9.0, 9.0)
#: Each way to lay a part, how far the whole of it may be out as a share, and how far one block may be.
CASES = {
    "wash": (FILL, 0.03, 0.1),
    "gap": (dataclasses.replace(FILL, gap_px=9), 0.03, 0.1),
    "soft": (dataclasses.replace(FILL, damp=2), 0.03, 0.1),
    "wet": (dataclasses.replace(FILL, fill="wet"), 0.03, 0.15),
    "ruled": (dataclasses.replace(FILL, fill="ruled", body=0.5, spacing_px=APART), 0.05, 0.3),
    "hatch": (dataclasses.replace(FILL, fill="hatch", spacing_px=APART, length_px=24), 0.3, 0.3),
    "pen": (dataclasses.replace(LINE, width=1.5), 0.05, 0.1),
    "own stroke": (dataclasses.replace(LINE, stroke=own_stroke), 0.05, 0.1),
    "stops short": (dataclasses.replace(LINE, stroke=own_stroke, line_gap_px=9), 0.05, 0.1),
}


@pytest.mark.parametrize(("how", "share", "most"), CASES.values(), ids=CASES.keys())
def test_a_proof_is_the_print_made_small(how: Handling, share: float, most: float) -> None:
    """As much is laid, in the same places, whatever lays it."""
    full = Sheet(w=W, h=H, gran_px=6.0, seed=0, kind="cold")
    small = Sheet(w=W // K, h=H // K, gran_px=6.0, seed=0, kind="cold", scale=1 / K)
    whole = only(laid(drawing(1), {"*": how}, full))
    proof = only(laid(drawing(1 / K), {"*": how}, small))
    assert proof.mean() == pytest.approx(whole.mean(), rel=share)
    assert abs(blocks(proof, BLOCK) - blocks(whole, BLOCK * K)).max() < most


@pytest.mark.parametrize("fill", ["wash", "crayon", "mezzotint", "stipple", "ruled", "hatch"])
@pytest.mark.parametrize(
    ("wide", "scale"), [(1, 1.0), (3, 1.0), (4, 0.2)], ids=["hair", "stem", "stem-on-a-proof"]
)
def test_a_thin_part_is_laid_wherever_it_falls(fill: str, wide: float, scale: float) -> None:
    """Moved an eighth of a pixel at a time a thin stem is never dropped, and never under a third of its usual paint."""
    sheet = Sheet(w=40, h=60, gran_px=4.0, seed=2, scale=scale)
    how = Handling(stroke="none", pigment="indigo", fill=fill, body=0.6)
    paint = []
    for eighth in range(8):
        x = 18 + eighth / 8
        stem = box(x, 10, x + wide * scale, 50, fill=GREEN)
        density = only(laid([stem], {"*": how}, sheet))
        assert not density[:, : 18 - 3].any()
        paint.append(density.sum())
    assert min(paint) > np.median(paint) / 3


def test_a_wash_is_as_heavy_on_a_thin_part_as_on_a_thick_one() -> None:
    """Whether a line of 1 to 3 pixels covers whole pixels or halves, it has nearly its own area of paint."""
    sheet = Sheet(w=40, h=60, gran_px=4.0, seed=2)
    how = Handling(stroke="none", pigment="indigo", body=0.6, pool=0.0, grain=0.0)
    thick = only(laid([box(5, 10, 35, 50, fill=GREEN)], {"*": how}, sheet))[14:46, 10:30].mean()
    for wide in (1.0, 1.5, 2.0, 3.0):
        for x in (18.0, 18.34, 18.5):
            stem = only(laid([box(x, 10, x + wide, 50, fill=GREEN)], {"*": how}, sheet))
            assert stem[14:46].sum() / (32 * wide * thick) == pytest.approx(1, abs=0.2)
