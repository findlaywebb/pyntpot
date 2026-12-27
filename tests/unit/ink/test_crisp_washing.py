"""A wash on dry paper: how sharp its edge is, how far it wanders, and where it dries darkest."""

import numpy as np
import pytest

from pyntpot.ink import Shape, Sheet
from pyntpot.ink.crisp_washing import Drift, lay_crisp, narrow

W, H = 320, 240
BLOCK = np.zeros((H, W), np.float32)
BLOCK[40:200, 60:260] = 1.0


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """A sheet of cold-pressed paper."""
    return Sheet(w=W, h=H, gran_px=4.0, seed=5, fibre=0.25)


def laid(
    cover: np.ndarray, damp: float = 0.0, pool: float = 0.0, grain: float = 0.0, seed: int = 5
) -> np.ndarray:
    """One pigment laid at half strength."""
    paper = Sheet(w=W, h=H, gran_px=4.0, seed=seed, fibre=0.25, damp=damp)
    body = {"indigo": np.full((H, W), 0.5, np.float32)}
    return lay_crisp(cover, body, paper, Drift.of(paper), more=(pool, grain))["indigo"]


def edges(density: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """On each row, where the left edge is half laid, and how far it is from a tenth to nine."""
    rows = density[60:180, 40:80] / density[60:180, 64:70].mean(axis=1, keepdims=True)
    rising = np.maximum.accumulate(np.clip(rows, 0, 1), axis=1)
    places = np.arange(40) + 40.5
    low, half, high = (
        np.array([np.interp(share, row, places) for row in rising]) for share in (0.1, 0.5, 0.9)
    )
    return half, high - low


class TestEdge:
    """Where the paint stops."""

    def test_it_is_crisp_on_dry_paper_and_soft_on_wet(self) -> None:
        """A pixel and a half from paint to paper where it is dry, and three times that when soaked."""
        dry, soaked = (np.median(edges(laid(BLOCK, damp=damp))[1]) for damp in (0.0, 3.0))
        assert dry < 1.55
        assert soaked > 4.5

    def test_it_wanders_a_pixel_or_two(self) -> None:
        """To both sides of the line it was given, and not the same way on another sheet."""
        ways = [edges(laid(BLOCK, seed=seed))[0] - 60 for seed in range(8)]
        assert abs(np.mean(ways)) < 0.3
        assert 0.3 < np.std(ways) < 1.0
        assert 1.0 < np.abs(ways).max() < 3.0

    def test_a_blade_keeps_its_width(self) -> None:
        """One three pixels wide is not broken up by an edge that would wander as far."""
        blade = Shape.from_points(
            [[[30, 60], [290, 150], [290, 153.2], [30, 63.2]]], closed=True
        ).mask(w=W, h=H)
        wide = laid(blade)[:, 60:260].sum(axis=0) / 0.5
        assert wide.mean() == pytest.approx(3.0, rel=0.3)
        assert wide.min() > 1.2

    def test_nothing_is_nothing(self) -> None:
        """A wash with no cover lays no paint."""
        assert not laid(np.zeros((H, W), np.float32), pool=0.4).any()


class TestNarrow:
    """Where a shape is too thin to have an inside."""

    def test_a_block_is_nowhere_narrow_and_a_hair_is_everywhere(self) -> None:
        """Not at the block's soft edge nor its corners; and a line two pixels wide has no inside."""
        soft = Shape.from_points([[[60.5, 40.5], [90.5, 44.5], [84.5, 90.5]]], closed=True)
        assert not narrow(BLOCK).any()
        assert not narrow(soft.mask(w=W, h=H))[50:80, 60:84].any()
        hair = np.zeros((H, W), np.float32)
        hair[40:200, 60:62] = 0.4
        assert np.array_equal(narrow(hair), hair > 0)

    def test_the_part_of_a_blade_past_its_body_is(self) -> None:
        """A tail a pixel wide is narrow from three pixels past it, and one cut by the plate's edge is not made so."""
        tailed = BLOCK.copy()
        tailed[120, 260:300] = 1
        assert np.flatnonzero(narrow(tailed)[120]).tolist() == list(range(263, 300))
        cut = np.zeros((H, W), np.float32)
        cut[:2] = 1
        assert not narrow(cut).any()


class TestStrength:
    """How much paint there is inside."""

    def test_it_dries_darker_at_the_rim(self) -> None:
        """By most of the pool at first, less than half of it four pixels in, and a little at ten."""
        bare, pooled = laid(BLOCK), laid(BLOCK, pool=0.5)
        more = (pooled / np.maximum(bare, 0.05))[60:180].mean(axis=0) - 1
        assert 0.35 < more[61] < 0.8
        assert more[64] < more[61] / 2
        assert 0.02 < more[70] < 0.15
        assert more[160] < 0.01

    def test_grain_is_in_the_hollows(self, sheet: Sheet) -> None:
        """There is more where the paper is low, and as much in all."""
        plain, grained = laid(BLOCK), laid(BLOCK, grain=0.5)
        inside = (slice(60, 180), slice(80, 240))
        gain = grained[inside] / plain[inside]
        assert np.corrcoef(gain.ravel(), sheet.paper[inside].ravel())[0, 1] < -0.95
        assert gain.mean() == pytest.approx(1, abs=0.03)
        assert gain.std() > 0.05

    def test_it_drifts_and_is_as_strong_as_was_asked_on_average(self) -> None:
        """No even tone, and no paler or darker for it."""
        means = [laid(BLOCK, seed=seed)[60:180, 80:240] for seed in range(8)]
        assert np.mean(means) == pytest.approx(0.5, rel=0.06)
        assert min(one.std() / one.mean() for one in means) > 0.05

    def test_a_window_is_a_part_of_the_plate(self, sheet: Sheet) -> None:
        """Its edge, its rim and its drift are those the whole plate would have there."""
        window = slice(20, 220), slice(30, 290)
        body = {"indigo": np.full((H, W), 0.5, np.float32)}
        dry = Sheet(w=W, h=H, gran_px=4.0, seed=5, fibre=0.25, damp=0.0)
        drift = Drift.of(dry)
        whole = lay_crisp(BLOCK, body, dry, drift, more=(0.4, 0.3))["indigo"]
        small = {"indigo": body["indigo"][window]}
        part = lay_crisp(
            BLOCK[window], small, dry._window(*window), drift.window(window), more=(0.4, 0.3)
        )
        assert np.abs(part["indigo"] - whole[window]).max() < 1e-4
