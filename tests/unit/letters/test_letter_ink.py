"""Ink let into paper through a word's outlines: how far it gains, and how it lies."""

import math
from dataclasses import replace

import numpy as np
import pytest

from pyntpot.ink.sheet import Sheet
from pyntpot.letters import CRAYONED, ENGRAVED, PENCILLED, PENNED, InkingStyle
from pyntpot.letters.letter_ink import LaidWord, word_density

#: Ink that only gains: nothing uneven, at full strength.
PLAIN = InkingStyle(strength=1, wander=0, rough_px=0, swell=0, breaks=0, mottle=0, starve=0)


def sheet(scale: float = 1.0, w: int = 200, h: int = 160) -> Sheet:
    """A small sheet at a scale, `w` by `h` at full size."""
    return Sheet(w=round(w * scale), h=round(h * scale), gran_px=3, seed=4, scale=scale)


def bar(
    width: float, size: float, *, angle: float = 90, scale: float = 1.0, dipped: float = 0.0
) -> LaidWord:
    """A straight stroke 100 long about (100, 80), at an angle from the page's level, as a word."""
    turn = math.radians(angle)
    way, side = (
        np.array([math.cos(turn), -math.sin(turn)]),
        np.array([math.sin(turn), math.cos(turn)]),
    )
    corners = [(-50, -0.5), (50, -0.5), (50, 0.5), (-50, 0.5)]
    ring = np.array([(100, 80) + along * way + across * width * side for along, across in corners])
    return LaidWord((ring * scale,), size * scale, (100 * scale, 80 * scale), 0.0, dipped)


def laid(word: LaidWord, paper: Sheet, inking: InkingStyle, seed: int = 1) -> np.ndarray:
    """The ink a word lays, over the whole sheet."""
    out = np.zeros((paper.h, paper.w), np.float32)
    found = word_density(word, paper, inking, seed)
    if found is not None:
        out[found[0]] = found[1]
    return out


class TestGain:
    """How much heavier a stroke is than its outline."""

    @pytest.mark.parametrize("scale", [1.0, 0.5, 0.2], ids=["print", "half", "fifth"])
    @pytest.mark.parametrize(("size", "gain"), [(14, 0.42), (60, 0.259)], ids=["small", "large"])
    def test_a_straight_edge_gains_what_it_says(
        self, size: float, gain: float, scale: float
    ) -> None:
        """A 10 pixel bar widens by its spread each side, more in small type, on a print or a proof."""
        ink = laid(bar(10, size, scale=scale), sheet(scale), PLAIN)
        middle = ink[round(60 * scale) : round(100 * scale)].mean(0)
        assert middle.sum() / scale == pytest.approx(10 + 2 * gain, abs=0.1)

    def test_a_hairline_in_small_type_is_kept(self) -> None:
        """A third of a pixel of outline at 14 pixels lays over half the ink of a pixel's width."""
        assert laid(bar(0.35, 14), sheet(), PLAIN)[80].sum() > 0.6

    def test_a_soft_edge_is_no_wider(self) -> None:
        """More blur changes how the edge looks and not where it is."""
        crisp, soft = (
            laid(bar(10, 30), sheet(), replace(PLAIN, soft_px=soft))[80].sum()
            for soft in (0.4, 0.8)
        )
        assert crisp == pytest.approx(soft, abs=0.1)

    @pytest.mark.parametrize("spread", [0.6, 1.2, 4.0])
    def test_paper_the_ink_cannot_reach_stays_bare(self, spread: float) -> None:
        """However much a large letter's ink is told to gain, none lies 3 pixels past the outline."""
        ink = laid(bar(20, 200), sheet(), replace(PLAIN, spread_px=spread))
        assert ink[80, 100] > 0.9
        assert max(ink[80, :87].max(), ink[80, 113:].max()) == 0

    @pytest.mark.parametrize("size", [18, 24, 27, 40])
    def test_paper_round_small_type_stays_bare(self, size: float) -> None:
        """A pen's stroke in a caption, told to gain twice what it does, inks no box of paper round it."""
        ink = laid(bar(size / 12, size), sheet(), replace(PENNED, spread_px=0.6))
        assert ink[80, 98:103].max() > 0.5
        assert max(ink[80, :94].max(), ink[80, 107:].max()) == 0

    def test_the_middle_of_a_broad_stroke_stays_solid(self) -> None:
        """However far a large letter's edge is told to draw back, a stroke 40 pixels wide is solid within."""
        inks = [laid(bar(40, 200), sheet(), replace(PLAIN, swell=0.03), seed) for seed in range(5)]
        assert min(ink[50:110, 80:120].sum() for ink in inks) < 40 * 60 - 100
        assert min(ink[60:100, 92:108].min() for ink in inks) > 0.99

    def test_no_edge_is_pushed_inside_the_outline_by_a_spread_of_none(self) -> None:
        """At a spread of 0 a bar is as wide as it is drawn."""
        assert laid(bar(10, 30), sheet(), replace(PLAIN, spread_px=0))[80].sum() == pytest.approx(
            10, abs=0.05
        )


class TestWeight:
    """A face made heavier."""

    @pytest.mark.parametrize("scale", [1.0, 0.5], ids=["print", "half"])
    @pytest.mark.parametrize("size", [40, 160])
    def test_a_stroke_is_wider_by_a_share_of_the_size(self, size: int, scale: float) -> None:
        """A weight of 0.02 puts a fiftieth of the type size on each side of a stroke, at any scale."""
        plain, heavy = (
            laid(bar(10, size, scale=scale), sheet(scale), replace(PLAIN, weight=weight))
            for weight in (0.0, 0.02)
        )
        across = [
            ink[round(60 * scale) : round(100 * scale)].mean(0).sum() for ink in (plain, heavy)
        ]
        assert (across[1] - across[0]) / scale == pytest.approx(0.04 * size, abs=0.1)

    def test_a_heavy_word_is_not_cut_off(self) -> None:
        """The part of the sheet worked on grows with the weight: nothing touches its border."""
        found = word_density(bar(10, 100), sheet(), replace(PLAIN, weight=0.2), 1)
        assert found is not None
        ink = found[1]
        assert max(ink[0].max(), ink[-1].max(), ink[:, 0].max(), ink[:, -1].max()) == 0

    def test_a_hairline_is_thickened_as_much(self) -> None:
        """A line a third of a pixel wide is given the weight a broad stroke is."""
        ink = laid(bar(0.35, 60), sheet(), replace(PLAIN, weight=0.05))
        assert ink[80].sum() == pytest.approx(0.35 + 2 * (3 + 0.259), abs=0.4)

    def test_a_line_that_fills_nothing_is_left(self) -> None:
        """A line too fine to be filled at all lays no ink, however heavy it is told to be."""
        assert laid(bar(0.001, 60), sheet(), replace(PLAIN, weight=0.05)).max() == 0


class TestCrayon:
    """A lithographer's crayon."""

    def test_the_paper_shows_all_through_a_broad_stroke(self) -> None:
        """A crayon's stroke is speckled in its middle, where an engraver's is solid."""
        crayon, plate = (
            laid(bar(30, 120), sheet(), inking)[50:110, 92:108] for inking in (CRAYONED, ENGRAVED)
        )
        assert crayon.std() > 4 * plate.std()
        assert 0.4 < crayon.mean() < 0.85


class TestScale:
    """A proof is the print seen smaller."""

    @pytest.mark.parametrize("inking", [ENGRAVED, PENNED, PENCILLED], ids=["ink", "pen", "pencil"])
    @pytest.mark.parametrize("scale", [2.0, 0.5, 0.25, 0.2])
    @pytest.mark.parametrize(("width", "size"), [(1.2, 14), (2.0, 20), (6.0, 60)])
    def test_a_proof_lays_the_ink_of_the_print(
        self, inking: InkingStyle, scale: float, width: float, size: float
    ) -> None:
        """At any scale a stroke lays the ink it lays at full size, within 15%."""
        full = laid(bar(width, size), sheet(), inking).sum()
        proof = laid(bar(width, size, scale=scale), sheet(scale), inking).sum() / scale**2
        assert proof == pytest.approx(full, rel=0.15)

    def test_a_proof_is_uneven_where_the_print_is(self) -> None:
        """Averaged down to the proof's size, the print's ink is the proof's."""
        uneven = replace(ENGRAVED, mottle=1, breaks=0)
        full = laid(bar(20, 60), sheet(), uneven)
        proof = laid(bar(20, 60, scale=0.5), sheet(0.5), uneven)
        small = full.reshape(80, 2, 100, 2).mean((1, 3))
        inside = small > 0.2
        assert np.corrcoef(small[inside], proof[inside])[0, 1] > 0.9


class TestPlate:
    """An engraver's ink."""

    def test_hairlines_of_large_letters_give_out(self) -> None:
        """With every hairline ready to break, one has gaps, and at 20 pixels it has none."""
        broken = replace(PLAIN, breaks=1)
        large, small = (
            laid(bar(1.4, size), sheet(), broken, 3).max(1)[40:120] for size in (110, 20)
        )
        assert large.min() < 0.05
        assert large.max() > 0.8
        assert small.min() > 0.8

    def test_a_broad_stroke_swells(self) -> None:
        """A stem of a large letter is wider in one place than another, and a small one is not."""
        swelling = replace(PLAIN, swell=0.01)
        spans = [
            np.ptp(laid(bar(12, size), sheet(), swelling)[40:120].sum(1)) for size in (110, 30)
        ]
        assert spans[0] > 0.8
        assert spans[1] < 0.1

    def test_a_starved_stem_thins_most_at_its_edges(self) -> None:
        """Where the plate's ink fails, the sides of a stem lose more than its middle."""
        full = laid(bar(16, 110), sheet(), PLAIN)
        lost = [
            (full - laid(bar(16, 110), sheet(), replace(PLAIN, starve=1), seed))[40:120].mean(0)
            for seed in range(12)
        ]
        lost = np.mean(lost, axis=0)
        assert lost[93:95].mean() > 1.5 * lost[99:101].mean() > 0


class TestPen:
    """A pen's ink."""

    def test_ink_runs_down_along_a_dip(self) -> None:
        """The same stroke far into a dip is paler than on a fresh one."""
        fresh, spent = (laid(bar(6, 30, dipped=d), sheet(), PENNED).sum() for d in (0.5, 15.5))
        assert spent < 0.75 * fresh

    def test_a_dip_runs_down_along_a_line_that_is_turned(self) -> None:
        """On a line 60 degrees down the page the second half of a stroke is as much paler as on a level one."""
        shares = []
        for turn in (0, 60):
            way = math.radians(turn)
            word = replace(bar(6, 30, angle=-turn, dipped=6), turn=way)
            ink = laid(word, sheet(), replace(PLAIN, fade=0.42))
            rows, columns = np.indices(ink.shape)
            later = (columns - 100) * math.cos(way) + (rows - 80) * math.sin(way) > 0
            shares.append(ink[later].sum() / ink[~later].sum())
        assert shares[1] == pytest.approx(shares[0], abs=0.01) != 1

    def test_a_pen_that_has_run_down_still_writes(self) -> None:
        """Ink stops failing where a dip is spent, so a word twice as long as a dip is no paler at its end."""
        down, twice = (laid(bar(6, 30, dipped=d), sheet(), PENNED).sum() for d in (18.0, 40.0))
        assert twice == pytest.approx(down, rel=0.15)

    def test_an_engraver_s_ink_does_not(self) -> None:
        """Without a fade it makes no difference how far along the line a word is."""
        one, other = (laid(bar(6, 30, dipped=d), sheet(), ENGRAVED) for d in (0.5, 15.5))
        np.testing.assert_array_equal(one, other)

    def test_a_broad_stroke_dries_darker_at_its_edge(self) -> None:
        """The rim of a wide stroke holds more ink than its middle."""
        row = laid(bar(16, 60), sheet(), replace(PLAIN, strength=0.6, rim=0.5))[80]
        assert row[93:95].mean() > 1.1 * row[99:101].mean()

    def test_a_thin_stroke_is_paler(self) -> None:
        """A hairline of ink is lighter than a stem by its fade."""
        thin, broad = (
            laid(bar(w, 60), sheet(), replace(PLAIN, hairline_fade=0.5))[80].max()
            for w in (1.5, 14)
        )
        assert thin < 0.75 * broad


class TestPencil:
    """Graphite."""

    def test_an_upstroke_is_lighter_than_a_downstroke(self) -> None:
        """A stroke at 68 degrees is heavier than one at 20 in pencil, and no different in ink."""
        lifted = replace(PLAIN, upstroke_lift=0.5)
        down, up = (laid(bar(3, 40, angle=a), sheet(), lifted).sum() for a in (68, 20))
        assert up < 0.75 * down
        down, up = (laid(bar(3, 40, angle=a), sheet(), PLAIN).sum() for a in (68, 20))
        assert up == pytest.approx(down, rel=0.02)

    def test_the_stroke_s_lean_is_taken_from_its_line(self) -> None:
        """On a line that runs down the page the same stroke across it is a downstroke."""
        lifted = replace(PLAIN, upstroke_lift=0.5)
        level = laid(bar(3, 40, angle=68), sheet(), lifted).sum()
        turned = laid(replace(bar(3, 40, angle=-22), turn=math.pi / 2), sheet(), lifted).sum()
        assert turned == pytest.approx(level, rel=0.03)

    def test_it_catches_the_high_paper(self) -> None:
        """More graphite is left on the paper's fine ridges than in its hollows."""
        paper = sheet()
        paper.paper = np.where(np.indices((160, 200))[0] % 4 < 2, 0.65, 0.35).astype(np.float32)
        rows = laid(bar(16, 60), paper, PENCILLED)[40:120, 95:105].mean(1)
        rises = np.arange(40, 120) % 4 < 2
        assert rows[rises].mean() > 1.15 * rows[~rises].mean()

    def test_a_slow_rise_in_the_paper_makes_no_blotch(self) -> None:
        """Paper that is high on one side of the sheet and low on the other takes the same graphite."""
        paper, flat = sheet(), sheet()
        paper.paper = np.tile(np.linspace(0, 1, 160, dtype=np.float32)[:, None], (1, 200))
        flat.paper = np.full((160, 200), 0.5, np.float32)
        sloped, level = (laid(bar(16, 60), p, PENCILLED)[45:115].sum() for p in (paper, flat))
        assert sloped == pytest.approx(level, rel=0.02)

    def test_one_edge_is_darker(self) -> None:
        """The right of a stroke is pressed harder than its left."""
        row = laid(bar(12, 60), sheet(), PENCILLED)[40:120].mean(0)
        assert row[103:105].mean() > 1.05 * row[95:97].mean()


class TestWindow:
    """Where a word lies."""

    def test_a_word_off_the_sheet_lays_nothing(self) -> None:
        """A word wholly past an edge is not worked at all."""
        gone = replace(bar(10, 20), rings=(bar(10, 20).rings[0] + 400,))
        assert word_density(gone, sheet(), ENGRAVED, 1) is None

    def test_a_word_over_the_top_and_left_is_inked_to_the_edge(self) -> None:
        """The first row and the first column of the sheet have ink where a word lies across them."""
        across = LaidWord((np.array([(-9.0, -9), (9, -9), (9, 9), (-9, 9)]),), 20, (0, 0), 0, 0)
        ink = laid(across, sheet(), PLAIN)
        assert min(ink[0, :8].min(), ink[:8, 0].min()) > 0.9

    def test_a_word_over_the_edge_is_cut(self) -> None:
        """What is on the sheet is what would be there were the sheet larger."""
        whole = laid(bar(10, 20), sheet(), PENNED)
        cut = laid(bar(10, 20), sheet(h=90), PENNED)
        np.testing.assert_allclose(cut[:80], whole[:80], atol=2e-3)
