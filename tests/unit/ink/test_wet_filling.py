"""Fills that run together: the parts of one thing in one wet wash."""

import dataclasses

import numpy as np
import pytest

from pyntpot.ink import Colour, Group, Handling, Recipe, Shape, Sheet, paint_by_recipe

from support.recipes import H, Parts, W, box, laid, levels

BLUE, BROWN = levels("indigo"), levels("raw_sienna")
#: Where a density is looked at: a run of rows, clear of the ends of the boxes.
ROWS = slice(45, 65)


def part(x0: float, x1: float, name: str, thing: str) -> Shape:
    """An upright box in a group, which is the thing."""
    return dataclasses.replace(
        box(x0, 25, x1, 85, fill=Colour("#4f7d36"), classes=(name,)),
        groups=(Group(name=thing, classes=("wing",)),),
    )


#: A brown box, and a blue one that meets it at 75 across.
PAIR = [part(20, 80, "left", "one"), part(75, 130, "right", "one")]
MIX: Parts = {
    ".left": Handling(pigment="raw_sienna", body=0.6),
    ".right": Handling(pigment="indigo", body=0.6),
}
WET: Parts = {**MIX, ".wing": Handling(fill="wet", wait=0.2)}


@pytest.fixture
def paper() -> Sheet:
    """A small sheet of cold-pressed paper."""
    return Sheet(w=W, h=H, gran_px=6.0, seed=0, kind="cold")


def across(density: np.ndarray) -> np.ndarray:
    """A density by how far across it is, over the middle rows."""
    return density[ROWS].mean(axis=0)


def width_of_fade(profile: np.ndarray) -> int:
    """How many pixels a profile takes to go from four fifths of its middle to a fifth."""
    whole = float(np.median(profile[profile > 0.1]))
    return int(((profile > whole / 5) & (profile < whole * 4 / 5)).sum())


class TestRunTogether:
    """What `fill="wet"` does with a thing of several parts."""

    def test_the_parts_of_one_thing_mingle_and_its_own_edge_is_hard(self, paper: Sheet) -> None:
        """Blue fades far into the brown it was dropped in, and stops at once at the outer edge."""
        densities = laid(PAIR, WET, paper)
        blue = across(densities[BLUE])
        assert width_of_fade(blue[:100]) > 6
        assert blue[60:74].mean() > 0.05
        assert width_of_fade(blue[100:]) <= 4
        assert blue[134:].max() < 0.02
        apart = across(laid(PAIR, MIX, paper)[BLUE])
        assert apart[60:73].max() < 0.02

    def test_two_things_do_not(self, paper: Sheet) -> None:
        """The same two boxes in two groups each dry by themselves."""
        pair = [part(20, 80, "left", "one"), part(75, 130, "right", "two")]
        densities = laid(pair, WET, paper)
        assert across(densities[BLUE])[60:73].max() < 0.02
        assert across(densities[BROWN])[80:].max() < 0.02

    def test_the_longer_the_wait_the_less_they_mingle(self, paper: Sheet) -> None:
        """A part dropped into a wash that is nearly dry keeps nearly to its own shape."""
        reach = []
        for wait in (0.02, 0.9):
            late = {**MIX, ".wing": Handling(fill="wet", wait=wait)}
            reach.append(across(laid(PAIR, late, paper)[BLUE])[50:73].sum())
        assert reach[1] < reach[0] / 3

    @pytest.mark.parametrize("wait", [0.2, 0.15], ids=["with it", "before it"])
    def test_a_wait_is_counted_from_the_first_part_laid(self, wait: float, paper: Sheet) -> None:
        """A part laid in between puts the next one off by nothing, whether it went in with it or before."""
        far = part(22, 34, "far", "one")
        parts: Parts = {**WET, ".far": Handling(pigment="raw_sienna", body=0.6, wait=wait)}
        reach = across(laid([PAIR[0], far, PAIR[1]], parts, paper)[BLUE])[50:73].sum()
        assert reach > 0.8 * across(laid(PAIR, WET, paper)[BLUE])[50:73].sum()

    def test_a_proof_is_the_print_made_small(self, paper: Sheet) -> None:
        """At a third of the size the same colour has run the same way."""
        size = {"w": W // 3, "h": H // 3}
        small = Sheet(**size, gran_px=6.0, seed=0, kind="cold", scale=1 / 3)
        thirds = [dataclasses.replace(s, lines=[np.array(s.lines[0]) / 3]) for s in PAIR]
        proof, whole = laid(thirds, WET, small), laid(PAIR, WET, paper)
        inside = slice(8, 42)
        for name in (BLUE, BROWN):
            small_way = proof[name][15:21].mean(axis=0)
            its_way = whole[name][45:63].mean(axis=0).reshape(-1, 3).mean(axis=1)
            assert abs(small_way - its_way)[inside].max() < 0.08

    def test_a_part_is_dropped_into_what_is_behind_it_and_not_laid_round(
        self, paper: Sheet
    ) -> None:
        """The brown runs on under a spot that is dropped in once it is dry."""
        spot = part(35, 60, "right", "one")
        parts: Parts = {**MIX, ".wing": Handling(fill="wet", wait=1.5)}
        densities = laid([PAIR[0], spot], parts, paper)
        inside = (ROWS, slice(41, 54))
        assert min(densities[BROWN][inside].min(), densities[BLUE][inside].min()) > 0.2

    def test_what_is_in_front_of_the_thing_stays_clear(self, paper: Sheet) -> None:
        """A box that is no part of it, between the two or before both, is laid round."""
        front = box(60, 40, 90, 70, fill=Colour("#4f7d36"), classes=("seal",))
        parts = {**WET, ".seal": Handling(body=0.0)}
        densities = laid([*PAIR, front], parts, paper)
        between = laid([PAIR[0], front, PAIR[1]], parts, paper)
        inside = (slice(46, 64), slice(66, 84))
        assert densities[BLUE][inside].max() < 0.05 > densities[BROWN][inside].max()
        assert between[BLUE][inside][:, 12:].min() > 0.1
        assert densities[BROWN][ROWS, 30:50].min() > 0.1

    def test_a_bare_part_of_it_is_kept_white(self, paper: Sheet) -> None:
        """No strength is a reserve in the wash, unless a painted part lies in front of it."""
        spot = part(35, 60, "spot", "one")
        parts = {**WET, ".spot": Handling(body=0.0)}
        over = laid([*PAIR, spot], parts, paper)[BROWN]
        under = laid([spot, *PAIR], parts, paper)[BROWN]
        inside = (ROWS, slice(41, 54))
        assert over[inside].max() < 0.05
        assert under[inside].min() > 0.1

    def test_a_later_entry_takes_a_part_out_of_it(self, paper: Sheet) -> None:
        """A part given another fill is washed by itself, over the rest."""
        parts = {**WET, ".right": Handling(pigment="indigo", body=0.6, fill="wash")}
        order: Parts = {name: parts[name] for name in (".left", ".wing", ".right")}
        assert across(laid(PAIR, order, paper)[BLUE])[60:73].max() < 0.02


def test_a_sheet_with_no_kind_is_refused(paper: Sheet) -> None:
    """Water has to know the paper; and the paper `paint_by_recipe` makes is one it knows."""
    del paper
    with pytest.raises(ValueError, match="kind"):
        laid(PAIR, WET, Sheet(w=W, h=H, gran_px=6.0, seed=0))
    dry, wet = (paint_by_recipe(PAIR, Recipe(parts=parts), w=W, h=H) for parts in (MIX, WET))
    assert wet.shape == dry.shape
    assert not np.array_equal(wet, dry)
