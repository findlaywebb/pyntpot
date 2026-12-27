"""How strong one part of a drawing is at each pixel, and how it is told from the next."""

import dataclasses
import math

import numpy as np
import pytest

from pyntpot.ink.handling import Settled
from pyntpot.ink.part_laying import graded, part_seed, strengths_of
from pyntpot.ink.shapes import line_arrays, with_lines
from pyntpot.ink.sheet import Sheet

from support.recipes import box

#: A part 11 pixels wide and 5 tall, on a larger window.
PINNED = {"indigo": 0.570204, "sap_green": 0.432373}
WHOLE = np.zeros((9, 21), np.float32)
WHOLE[2:7, 5:16] = 1.0


class TestGraded:
    """A strength that runs from one end of a part to the other."""

    @pytest.mark.parametrize("strength", [0.4, (0.2, 0.8)], ids=["one", "pair"])
    def test_it_is_as_small_as_a_plate_is(self, strength: float | tuple[float, float]) -> None:
        """An array of the part's shape, in single precision."""
        out = graded(WHOLE, strength, 0.0)
        assert (out.shape, out.dtype) == (WHOLE.shape, np.float32)

    def test_a_pair_runs_across_the_part_and_stops_at_its_ends(self) -> None:
        """The first strength at one edge, the last at the other, and no further beyond them."""
        out = graded(WHOLE, (0.2, 0.8), 0.0)
        np.testing.assert_allclose(out[4, 5:16], np.linspace(0.2, 0.8, 11), atol=1e-6)
        np.testing.assert_allclose(out[4, [0, 4, 16, 20]], [0.2, 0.2, 0.8, 0.8], atol=1e-6)
        down = graded(WHOLE, (0.2, 0.8), math.radians(90))
        np.testing.assert_allclose(down[2:7, 9], np.linspace(0.2, 0.8, 5), atol=1e-6)

    def test_a_part_thinner_than_a_pixel_is_as_strong_as_it_starts(self) -> None:
        """With no pixel of its own there is nothing to run across."""
        np.testing.assert_allclose(graded(0.3 * WHOLE, (0.2, 0.8), 0.0), np.float32(0.2))


class TestVaried:
    """One part's strength against the next one's."""

    def test_each_pigment_goes_its_own_way_and_none_past_1(self) -> None:
        """What a seed comes to is pinned, so that a painted drawing stays as it is."""
        how = Settled(body=0.5, body_varies=0.3)
        mix = {"indigo": 1.0, "sap_green": 1.0, "raw_sienna": 0.0}
        one = {name: float(at[0, 0]) for name, at in strengths_of(how, mix, WHOLE, seed=1).items()}
        assert one == pytest.approx(PINNED, abs=1e-5)
        far = dataclasses.replace(how, body=1.0, body_varies=1.0)
        most = [strengths_of(far, mix, WHOLE, seed=seed)["indigo"].max() for seed in range(20)]
        assert max(most) == 1.0
        assert min(most) < 0.5


@pytest.mark.parametrize("scale", [0.2, 0.3, 1 / 3, 0.4, 0.6, 0.7])
def test_a_part_has_one_seed_between_two_pixels(scale: float) -> None:
    """On half pixels, which a change of scale would tip one way or the other, it is still the print's."""
    shapes = [box(30.5 + x, 31.5, 90.5 + 2 * x, 60.5) for x in range(12)]
    full, small = (Sheet(w=12, h=9, gran_px=6.0, scale=k) for k in (1.0, scale))
    proofs = [with_lines(one, [line * scale for line in line_arrays(one)]) for one in shapes]
    assert [part_seed(one, small, 4) for one in proofs] == [
        part_seed(one, full, 4) for one in shapes
    ]


def test_a_part_has_one_seed_at_every_scale() -> None:
    """Its place at full size is what it is drawn from, with the drawing's own seed."""
    shape = box(30, 30, 90, 60)
    third = with_lines(shape, [line / 3 for line in line_arrays(shape)])
    full, small = Sheet(w=120, h=90, gran_px=6.0), Sheet(w=40, h=30, gran_px=6.0, scale=1 / 3)
    seed = part_seed(shape, full, 4)
    assert part_seed(third, small, 4) == seed
    others = [part_seed(shape, full, 5), part_seed(box(33, 30, 90, 60), full, 4)]
    assert seed not in others
