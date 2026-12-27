"""Tests for a block cut and printed by hand: what the knife leaves, and what shows in the colour."""

import numpy as np
import pytest

from pyntpot.ink import Impression, Sheet, cut_block, emboss, print_block, wood_grain
from pyntpot.ink.mask_tracing import traced

W, H = 360, 240


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """A sheet of plain paper."""
    return Sheet(w=W, h=H, gran_px=4, seed=5)


@pytest.fixture(scope="module")
def disc() -> np.ndarray:
    """A disc of radius 70 in the middle of the sheet, its edge soft over a pixel."""
    row, column = np.ogrid[0:H, 0:W]
    out = 70 - np.hypot(row + 0.5 - H / 2, column + 0.5 - W / 2)
    return np.clip(out + 0.5, 0, 1).astype(np.float32)


def _bar(top: int, tall: int, strength: float = 1.0) -> np.ndarray:
    """A bar across the sheet that stops 40 pixels short of either side."""
    bar = np.zeros((H, W), np.float32)
    bar[top : top + tall, 40 : W - 40] = strength
    return bar


def _plain(**changed: float | tuple[float, float]) -> Impression:
    """An impression that shows nothing but what is named."""
    settings = {"baren": 0.0, "fleck": 0.0, "grain_share": 0.0} | changed
    return Impression(**settings)  # ty: ignore[invalid-argument-type]


class TestCut:
    """What a knife leaves standing."""

    def test_a_curve_comes_out_in_facets(self, disc, sheet):
        """A disc is a polygon of a dozen or so sides, of the same size, that strays by no more than it may."""
        block = cut_block(disc, sheet, facet_px=1.5)
        (ring,) = traced(block, 0.4)
        assert 6 <= len(ring) - 1 <= 20
        assert block.sum() == pytest.approx(disc.sum(), rel=0.03)
        out = np.hypot(*(ring - (W / 2, H / 2)).T)
        assert np.abs(out - 70).max() < 1.5 + 0.6

    def test_a_finer_knife_makes_more_facets(self, disc, sheet):
        """The corners rise as the distance a cut may stray falls."""
        fine, coarse = (
            len(traced(cut_block(disc, sheet, facet_px=size), 0.35)[0]) for size in (0.4, 3.0)
        )
        assert fine > 1.5 * coarse

    def test_its_edge_is_crisp_where_the_drawing_was_soft(self, sheet):
        """A bar whose edge fades over twelve pixels is cut to one that fades over two at most."""
        soft = np.clip((np.arange(H) - 100) / 12, 0, 1)[:, None] * np.ones(W)
        block = cut_block(soft.astype(np.float32), sheet)
        between = ((block > 0.02) & (block < 0.98)).sum(axis=0)
        assert between[20:-20].max() <= 2

    def test_a_line_that_tapers_ends_short_and_blunt(self, sheet):
        """A wedge from ten pixels to nothing is cut off where it is thinner than can stand."""
        wide = np.linspace(10, 0, 280)
        wedge = np.zeros((H, W), np.float32)
        away = np.abs(np.arange(H) - 119.5)[:, None]
        wedge[:, 40:320] = np.clip(wide / 2 - away + 0.5, 0, 1)
        block = cut_block(wedge, sheet, finest_px=3.0)
        height = block.sum(axis=0)
        last = int(np.flatnonzero(height > 0.05)[-1])
        assert 1.8 < wide[last - 40] < 4.0
        assert height[last - 4] > 1.4
        assert height[60] == pytest.approx(wedge.sum(axis=0)[60], abs=0.6)

    def test_what_is_thinner_than_the_finest_does_not_stand(self, sheet):
        """A bar two pixels tall is gone at a finest of three, and whole at one of one."""
        bar = _bar(100, 2)
        assert not cut_block(bar, sheet, finest_px=3.0).any()
        assert cut_block(bar, sheet, finest_px=1.0).sum() == pytest.approx(bar.sum(), rel=0.1)

    def test_a_line_in_thinner_ink_is_cut_as_wide(self, sheet):
        """A brush line at 0.85 of full strength is as wide on the block as one at full."""
        full, thin = (cut_block(_bar(100, 4, ink), sheet).sum() for ink in (1.0, 0.85))
        assert thin == pytest.approx(full, rel=0.02)

    def test_a_block_cut_to_the_edge_prints_to_it(self, sheet):
        """A sky that fills the top of the sheet is whole along its three edges there."""
        sky = np.zeros((H, W), np.float32)
        sky[:90] = 1
        block = cut_block(sky, sheet)
        assert block[:88].min() == 1
        assert not block[92:].any()

    def test_bare_wood_and_what_is_refused(self, sheet):
        """Nothing drawn is nothing cut; a wrong shape or a length under nought is refused by name."""
        assert not cut_block(np.zeros((H, W), np.float32), sheet).any()
        with pytest.raises(ValueError, match="drawn has shape"):
            cut_block(np.zeros((H, W + 1), np.float32), sheet)
        for name in ("facet_px", "finest_px"):
            with pytest.raises(ValueError, match=name):
                cut_block(_bar(1, 9), sheet, **{name: -1.0})


class TestPrint:
    """One block's colour on the paper."""

    def test_bare_wood_prints_nothing(self, disc, sheet):
        """All of the colour lies where the block stands, and most of it is there."""
        block = cut_block(disc, sheet)
        printed = print_block(block, sheet, tone=0.6)
        assert not printed[block == 0].any()
        assert printed[block == 1].min() > 0.15
        assert printed.dtype == np.float32

    def test_a_shift_moves_the_print_and_not_the_paper(self, sheet):
        """Shifted by three pixels and two, the block is there, and the bare fibres stay where they were."""
        block = _bar(80, 80)
        here = print_block(block, sheet, impression=_plain(fleck=1.0))
        there = print_block(block, sheet, impression=_plain(fleck=1.0, shift_px=(3, 2)))
        assert np.flatnonzero(there.any(axis=1))[[0, -1]].tolist() == [82, 161]
        assert np.flatnonzero(there.any(axis=0))[[0, -1]].tolist() == [43, W - 38]
        inside = np.s_[90:150, 60:300]
        assert np.corrcoef(here[inside].ravel(), there[inside].ravel())[0, 1] > 0.99

    def test_half_a_pixel_of_shift_is_halfway(self, sheet):
        """The edge row holds half of what the row inside it does."""
        printed = print_block(_bar(80, 80), sheet, tone=0.5, impression=_plain(shift_px=(0, 0.5)))
        assert printed[80, 100:200].mean() == pytest.approx(
            printed[81, 100:200].mean() / 2, rel=0.15
        )

    def test_a_shift_off_the_sheet_prints_nothing(self, sheet):
        """A block that lands past the edge leaves the paper bare."""
        gone = print_block(_bar(80, 80), sheet, impression=_plain(shift_px=(W + 5, 0)))
        assert gone.shape == (H, W)
        assert not gone.any()

    def test_colour_is_squeezed_to_the_edges(self, sheet):
        """In an even flat the rows at its edge hold a sixth or so more than those inside it."""
        printed = print_block(_bar(60, 120), sheet, tone=0.5, impression=_plain())
        rows = printed[:, 60:300].mean(axis=1)
        assert rows[[60, 179]].mean() > 1.1 * rows[80:160].mean()

    def test_fleck_leaves_fibres_bare(self, sheet):
        """The more fleck, the more of a flat is under two thirds of its tone; at none, hardly any."""
        bare = []
        for fleck in (0.0, 0.35, 1.0):
            printed = print_block(_bar(20, 200), sheet, tone=0.6, impression=_plain(fleck=fleck))
            bare.append((printed[40:200, 60:300] < 0.4).mean())
        assert bare[0] < 0.001
        assert bare[0] < bare[1] < bare[2]
        assert 0.01 < bare[2] < 0.3

    def test_bare_fibres_lie_along_the_page(self, sheet):
        """Neighbours along the page are more alike than neighbours down it, five pixels off."""
        printed = print_block(_bar(20, 200), sheet, tone=0.6, impression=_plain(fleck=1.0))
        flat = printed[40:200, 60:300] - printed[40:200, 60:300].mean()
        along = (flat[:, 5:] * flat[:, :-5]).mean() / flat.var()
        down = (flat[5:] * flat[:-5]).mean() / flat.var()
        assert along > down + 0.15

    def test_the_same_fibres_stand_proud_of_every_block(self, sheet):
        """Two blocks with seeds of their own miss the same places of one sheet, and not of another."""
        one, two = (
            print_block(_bar(20, 200), sheet, tone=0.6, impression=_plain(fleck=1.0), seed=seed)
            for seed in (1, 2)
        )
        other = Sheet(w=W, h=H, gran_px=4, seed=6)
        three = print_block(_bar(20, 200), other, tone=0.6, impression=_plain(fleck=1.0), seed=1)
        inside = np.s_[40:200, 60:300]
        assert not (one == two).all()
        assert np.corrcoef(one[inside].ravel(), two[inside].ravel())[0, 1] > 0.8
        assert abs(np.corrcoef(one[inside].ravel(), three[inside].ravel())[0, 1]) < 0.2

    def test_fibres_kept_from_one_block_are_not_used_on_other_paper(self, disc):
        """A sheet whose paper or seed is changed between two blocks prints as a sheet that began so."""
        used, begun = (Sheet(w=W, h=H, gran_px=4, seed=5) for _ in range(2))
        first = print_block(disc, used)
        assert np.array_equal(first, print_block(disc, used))
        used.paper = begun.paper = 1 - used.paper
        used.seed = begun.seed = 9
        after = print_block(disc, used)
        assert np.array_equal(after, print_block(disc, begun))
        assert not np.array_equal(after, first)

    def test_hard_wood_prints_pale(self, sheet):
        """The plank's lines are paler by the share asked for, where the field is at its height."""
        plank = np.zeros((H, W), np.float32)
        plank[100:110] = 1
        ways = [
            print_block(_bar(20, 200), sheet, tone=0.5, impression=how)
            for how in (
                Impression(baren=0, fleck=0),
                Impression(grain=plank, grain_share=0.4, baren=0, fleck=0),
            )
        ]
        assert ways[1][100:110, 60:300] == pytest.approx(0.6 * ways[0][100:110, 60:300], abs=1e-5)
        assert (ways[1][120:200] == ways[0][120:200]).all()

    def test_a_baren_leaves_arcs_and_another_seed_others(self, sheet):
        """With it the tone moves by up to its share, both ways; without, it does not."""
        plain, turned, again = (
            print_block(_bar(20, 200), sheet, tone=0.5, impression=_plain(baren=baren), seed=seed)
            for baren, seed in ((0.0, 1), (0.2, 1), (0.2, 2))
        )
        inside = np.s_[40:200, 60:300]
        moved = turned[inside] / plain[inside] - 1
        assert -0.21 < moved.min() < -0.03
        assert 0.03 < moved.max() < 0.21
        assert abs(moved.mean()) < 0.02
        assert not np.allclose(turned, again)

    def test_a_field_of_tone_is_followed(self, sheet):
        """A tone that rises across the page gives a print that does."""
        tone = np.broadcast_to(np.linspace(0, 1, W, dtype=np.float32), (H, W))
        printed = print_block(np.ones((H, W), np.float32), sheet, tone=tone)
        across = printed[20:-20].mean(axis=0)
        assert np.corrcoef(across, tone[0])[0, 1] > 0.99

    def test_a_proof_has_the_prints_tone(self):
        """At a third of the size, a flat with its grain is the print brought down, near enough."""
        full, third = (
            Sheet(w=int(720 * k), h=int(480 * k), gran_px=4, seed=5, scale=k) for k in (1.0, 1 / 3)
        )
        prints = [
            print_block(
                np.ones((s.h, s.w), np.float32),
                s,
                tone=0.6,
                impression=Impression(grain=wood_grain(s, line_px=14), baren=0),
            )
            for s in (full, third)
        ]
        small = prints[0].reshape(160, 3, 240, 3).mean(axis=(1, 3))
        assert prints[1].mean() == pytest.approx(small.mean(), rel=0.05)
        inside = np.s_[5:-5, 5:-5]
        assert np.corrcoef(prints[1][inside].ravel(), small[inside].ravel())[0, 1] > 0.75

    @pytest.mark.parametrize(("side", "scale"), [(1, 1.0), (2, 2.0), (1, 0.2)])
    def test_a_sheet_of_one_pixel_prints(self, side, scale):
        """It has no fibres to tell apart, and takes the colour."""
        tiny = Sheet(w=side, h=side, gran_px=4, seed=5, scale=scale)
        printed = print_block(np.ones((side, side), np.float32), tiny, tone=0.6)
        assert np.isfinite(printed).all()
        assert printed.mean() == pytest.approx(0.6, abs=0.2)

    def test_what_is_handed_in_is_not_changed(self, disc, sheet):
        """The block, the tone and the plank are as they were."""
        plank, tone = wood_grain(sheet), np.full((H, W), 0.5, np.float32)
        before = [a.copy() for a in (disc, plank, tone)]
        print_block(disc, sheet, tone=tone, impression=Impression(grain=plank, shift_px=(1, 1)))
        for was, now in zip(before, (disc, plank, tone), strict=True):
            assert (was == now).all()

    def test_what_is_refused(self, disc, sheet):
        """A wrong shape, a tone over full, a share out of range and a shift that is no number."""
        with pytest.raises(ValueError, match="block has shape"):
            print_block(disc[1:], sheet)
        with pytest.raises(ValueError, match="tone is 0 to 1"):
            print_block(disc, sheet, tone=1.2)
        with pytest.raises(ValueError, match="grain has shape"):
            print_block(disc, sheet, impression=Impression(grain=disc[1:]))
        for name in ("grain_share", "baren", "fleck"):
            with pytest.raises(ValueError, match=f"{name} is 0 to 1"):
                Impression(**{name: 1.5})  # ty: ignore[invalid-argument-type]
        with pytest.raises(ValueError, match="shift_px"):
            Impression(shift_px=(float("nan"), 0))


class TestEmboss:
    """Paper pressed with no colour."""

    def test_flat_paper_is_as_it_was(self, sheet):
        """Away from the block's edges nothing moves, inside it and out."""
        base = np.full((H, W, 3), 0.8, np.float32)
        pressed = emboss(base, _bar(80, 80), sheet)
        assert pressed[100:140, 60:300] == pytest.approx(base[100:140, 60:300], abs=1e-6)
        assert (pressed[:60] == base[:60]).all()
        assert base.min() == base.max()

    def test_it_is_lit_from_the_upper_left(self, sheet):
        """What is pressed in has its top and left in shade and its foot and right in light."""
        pressed = emboss(np.full((H, W, 3), 0.8), _bar(80, 80), sheet, depth=0.1)[..., 0]
        assert max(pressed[80, 100:200].max(), pressed[100:140, 40].max()) < 0.79
        assert min(pressed[159, 100:200].min(), pressed[100:140, W - 41].min()) > 0.81
        assert np.abs(pressed / 0.8 - 1).max() <= 0.1 + 1e-9

    @pytest.mark.parametrize("shape", [(1, 30), (30, 1), (1, 1)])
    def test_a_strip_a_pixel_across_is_pressed_along_itself(self, shape):
        """The end of a block shows on it, and nothing across it."""
        strip = Sheet(w=shape[1], h=shape[0], gran_px=4, seed=5)
        block = (np.arange(np.prod(shape)).reshape(shape) >= 15).astype(np.float32)
        pressed = emboss(np.full((*shape, 3), 0.8), block, strip, depth=0.1)
        assert np.isfinite(pressed).all()
        assert (pressed.min() < 0.79) == (max(shape) > 1)

    def test_what_is_refused(self, sheet):
        """A base with no colours, and a depth under nought."""
        with pytest.raises(ValueError, match="base has shape"):
            emboss(np.ones((H, W)), _bar(80, 80), sheet)
        with pytest.raises(ValueError, match="depth"):
            emboss(np.ones((H, W, 3)), _bar(80, 80), sheet, depth=-0.1)
