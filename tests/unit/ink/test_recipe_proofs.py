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
