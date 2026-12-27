"""How a hand strays from a face: smoothly, along the whole line, and never the same way twice."""

import numpy as np
import pytest

from pyntpot.ink.raster import fill_cov
from pyntpot.ink.sheet import Canvas
from pyntpot.letters import Setting
from pyntpot.letters.glyph_run import GlyphRun, glyph_run
from pyntpot.letters.placed_noise import noise_along, noise_at, noise_grid
from pyntpot.letters.wander import wandered

SIZE = 100.0


def run_of(text: str, face: str = "engraver-roman", size: float = SIZE) -> GlyphRun:
    """A line in a face."""
    return glyph_run(Setting(text, size, anchor=(0, 0), face=face))


def rings(run: GlyphRun) -> list[np.ndarray]:
    """Every contour of a line, in order."""
    return [ring for word in run.words for glyph in word.glyphs for ring in glyph.contours]


def root(owner: list[int], n: int) -> int:
    """The first stretch of the piece a stretch is in."""
    first = n
    for _ in owner:
        first = int(owner[first])
        if owner[first] == first:
            break
    owner[n] = first
    return first


def pieces(run: GlyphRun) -> int:
    """How many separate pieces of ink a line is, counted on its filled outlines."""
    points = np.concatenate(rings(run))
    low = points.min(0) - 3
    w, h = np.ceil(points.max(0) + 3 - low).astype(int)
    filled = [[(float(x), float(y)) for x, y in ring - low] for ring in rings(run)]
    ink = fill_cov(filled, Canvas.pixels(w=int(w), h=int(h)), 1) > 0
    owner: list[int] = []
    above: list[tuple[int, int, int]] = []
    for row in ink:
        turns = np.flatnonzero(np.diff(np.concatenate([[False], row, [False]]).astype(np.int8)))
        here = []
        for start, end in turns.reshape(-1, 2).tolist():
            owner.append(len(owner))
            here.append((start, end, len(owner) - 1))
            for left, right, other in above:
                if left <= end and start <= right:
                    owner[root(owner, other)] = root(owner, len(owner) - 1)
        above = here
    return len({root(owner, n) for n in range(len(owner))})


class TestNoise:
    """Noise that belongs to a place."""

    def test_a_grid_is_the_points_it_crosses(self) -> None:
        """The quick way over a window gives what the slow way gives at each of its points."""
        down, across = np.arange(30) * 0.7 + 3, np.arange(40) * 0.9 + 11
        x, y = np.meshgrid(across, down)
        np.testing.assert_allclose(
            noise_grid(5, down, across, 4.0), noise_at(5, x, y, 4.0), atol=1e-6
        )

    def test_a_window_moved_reads_the_same_places(self) -> None:
        """The value at a place does not depend on where the window starts."""
        places = np.arange(50.0)
        whole = noise_grid(5, places, places, 7.0)
        np.testing.assert_allclose(
            noise_grid(5, places[13:], places[21:], 7.0), whole[13:, 21:], atol=1e-6
        )

    def test_it_fills_its_range_and_no_more(self) -> None:
        """Values run from near -1 to near 1, about 0."""
        value = noise_along(3, np.linspace(0, 4000, 40_001), 1.0)
        assert -1 < value.min() < -0.98 < 0.98 < value.max() < 1
        assert abs(value.mean()) < 0.03

    def test_seeds_are_strangers(self) -> None:
        """Two seeds' fields have nothing to do with each other."""
        at = np.linspace(0, 2000, 20_001)
        assert abs(np.corrcoef(noise_along(3, at, 1.0), noise_along(4, at, 1.0))[0, 1]) < 0.1


class TestWander:
    """A line strayed from."""

    def test_no_wander_is_the_line_itself(self) -> None:
        """At an amount of 0 nothing moves."""
        run = run_of("Rydal")
        assert wandered(run, SIZE, 1, 0.0) is run

    def test_no_two_letters_are_alike(self) -> None:
        """Four e's in one word, each laid over the first, differ by a hundredth of an em or more."""
        glyphs = wandered(run_of("eeee"), SIZE, 1, 1.0).words[0].glyphs
        first = glyphs[0].contours[0] - (glyphs[0].centre, 0)
        for glyph in glyphs[1:]:
            apart = np.hypot(*(glyph.contours[0] - (glyph.centre, 0) - first).T)
            assert apart.max() > 1.0

    def test_writing_more_moves_nothing_before_it(self) -> None:
        """A word added at the end leaves every point of the words before it."""
        short, long = (rings(wandered(run_of(t), SIZE, 1, 1.0)) for t in ("Rydal", "Rydal Water"))
        for one, other in zip(short, long, strict=False):
            np.testing.assert_array_equal(one, other)

    def test_a_seed_is_a_hand(self) -> None:
        """The same seed writes the same line, and another writes another."""
        first, again, other = (rings(wandered(run_of("a"), SIZE, s, 1.0))[0] for s in (1, 1, 2))
        np.testing.assert_array_equal(first, again)
        assert np.abs(first - other).max() > 0.5

    def test_it_strays_in_proportion_and_not_far(self) -> None:
        """A quick hand strays under a tenth of an em, an engraver a fifth as far."""
        plain = wandered(run_of("Windermere"), SIZE, 1, 1e-12)
        quick, slow = (
            max(
                float(np.abs(a - b).max())
                for a, b in zip(rings(wandered(run_of("Windermere"), SIZE, 1, amount)), rings(plain), strict=True)
            )
            for amount in (1.0, 0.2)
        )  # fmt: skip
        assert 2 < quick < 12
        assert slow == pytest.approx(quick / 5, rel=0.01)

    @pytest.mark.parametrize("face", ["copperplate", "quick-cursive", "notebook-cursive"])
    @pytest.mark.parametrize("text", ["minimum", "canina"])
    def test_a_joined_face_stays_joined(self, face: str, text: str) -> None:
        """A word strayed from is in no more pieces than the font sets it in."""
        run = run_of(text, face, 400)
        assert pieces(wandered(run, 400, 3, 1.0)) <= pieces(run)
