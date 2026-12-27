"""The block printer's kit in `block_print_kit.py` hides what is behind, and draws the shapes it is asked for."""

from types import SimpleNamespace

import numpy as np

from support.examples import load_script
from support.pictures import PICTURES_DIR

KIT = load_script(PICTURES_DIR / "block_print_kit.py", "kit")
SQUARE = np.array([(20, 20), (80, 20), (80, 80), (20, 80)], float)


def _drawing():
    """A drawing 100 pixels square, with two colours."""
    page = SimpleNamespace(sheet=SimpleNamespace(w=100, h=100, scale=1.0))
    return KIT["Drawing"](page, ("red", "blue"), seed=1)


class TestDrawing:
    """`Drawing` keeps the blocks clear of one another."""

    def test_a_shape_in_front_is_cut_out_of_every_block_behind_it(self) -> None:
        """Where a second shape lies over a first, only the second's colour is left, and none of the first's line."""
        page = _drawing()
        page.lay("red", SQUARE)
        page.lay("blue", SQUARE + 30, line=0)
        assert page.mask("red")[65, 65] == 0
        assert page.mask("blue")[65, 65] == 1
        assert page.mask("red")[35, 35] == 1
        assert page.mask("key")[65, 80] == 0

    def test_bare_paper_hides_too(self) -> None:
        """A shape in no colour leaves paper: nothing of what it covers is printed."""
        page = _drawing()
        page.lay("red", SQUARE)
        page.lay("bare", SQUARE + 30, line=0)
        assert page.mask("red")[65, 65] == 0

    def test_a_line_is_not_one_width(self) -> None:
        """A scored line swells and thins between its points."""
        page = _drawing()
        page.score(np.stack([np.linspace(5, 95, 12), np.full(12, 50.0)], axis=1), wide=8.0)
        width = page.mask("key")[:, 8:92].sum(axis=0)
        assert width.min() > 4
        assert width.max() - width.min() > 1


class TestShapes:
    """The shapes the pictures are made of."""

    def test_along_passes_through_its_places(self) -> None:
        """The smooth line begins and ends at its places and goes through the one between."""
        line = KIT["along"]([(0, 0), (50, 40), (100, 0)], 201)
        assert np.allclose(line[[0, -1]], [(0, 0), (100, 0)])
        assert np.hypot(*(line - (50, 40)).T).min() < 1

    def test_bars_close_round_the_print(self) -> None:
        """The four bars reach every corner of the frame."""
        bars = np.concatenate(KIT["bars"]((10, 20, 90, 70), wide=4.0, seed=3))
        for corner in ((10, 20), (90, 20), (90, 70), (10, 70)):
            assert np.hypot(*(bars - corner).T).min() < 4
