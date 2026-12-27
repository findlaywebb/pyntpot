"""Salt, resist and spatter: what each does to a wash, and what it leaves alone."""

from itertools import pairwise

import numpy as np
import pytest

from pyntpot.ink.sheet import Sheet
from pyntpot.ink.textures import resist, salt, spatter

H, W = 140, 200


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """One sheet for every texture here."""
    return Sheet(w=W, h=H, gran_px=5.0, seed=3)


def flat(value: float = 0.6) -> np.ndarray:
    """An even density over the whole sheet."""
    return np.full((H, W), value, np.float32)


def band() -> np.ndarray:
    """A coverage mask of a band across the sheet."""
    cover = np.zeros((H, W), np.float32)
    cover[50:90] = 1.0
    return cover


def drops(cover: np.ndarray) -> list[int]:
    """The size in pixels of each joined patch of a mask, found by flooding."""
    left = {(int(y), int(x)) for y, x in np.argwhere(cover > 0.5)}
    sizes = []
    while left:
        edge, size = [left.pop()], 1
        while edge:
            y, x = edge.pop()
            beside = {(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)} & left
            left -= beside
            edge += beside
            size += len(beside)
        sizes.append(size)
    return sizes


class TestSalt:
    """Crystals that lift the pigment under them and push it out."""

    def test_a_crystal_may_be_smaller_than_a_pixel(self, sheet: Sheet) -> None:
        """Salt as fine as half a pixel still marks the wash."""
        assert salt(flat(), sheet, count=40, size_px=0.5).min() < 0.5

    def test_a_crystal_lifts_its_middle_and_darkens_round_it(self, sheet: Sheet) -> None:
        """One crystal leaves its share of the pigment at its centre, and more than there was in a ring."""
        got = salt(flat(), sheet, count=1, size_px=20.0, seed=4, lift=0.75)
        y, x = np.unravel_index(int(got.argmin()), got.shape)
        away = np.hypot(np.arange(W) - x, np.arange(H)[:, None] - y)
        assert got.min() == pytest.approx(0.6 * 0.25, abs=0.02)
        assert got[away < 4].mean() < 0.35
        assert got.max() > 0.62
        assert 10 < away[got == got.max()].min() < 32
        assert np.allclose(got[away > 120], 0.6)

    def test_the_box_a_crystal_is_worked_in_leaves_no_seam(self, sheet: Sheet) -> None:
        """Nowhere far from the crystals does the density step from one pixel to the next."""
        got = salt(flat(), sheet, count=1, size_px=14.0, seed=2)
        y, x = np.unravel_index(int(got.argmin()), got.shape)
        beyond = np.hypot(np.arange(W) - x, np.arange(H)[:, None] - y) > 2.4 * 14.0 * 1.4
        assert np.abs(got - 0.6)[beyond].max() < 0.02

    def test_bare_paper_stays_bare(self, sheet: Sheet) -> None:
        """Salt on a wash lays nothing on the paper beside it."""
        dens = flat() * band()
        got = salt(dens, sheet, count=30, size_px=12.0)
        assert not got[dens == 0].any()
        assert got.any()

    def test_crowded_crystals_lift_a_wash_and_do_not_darken_it(self, sheet: Sheet) -> None:
        """However many rings cross, nothing is darker than one ring makes it, and the wash is paler."""
        got = salt(flat(), sheet, count=60, size_px=12.0, lift=0.75)
        assert got.max() <= 0.6 * (1 + 0.35 * 0.75) + 1e-6
        assert got.mean() < 0.58

    def test_the_density_given_is_left_alone(self, sheet: Sheet) -> None:
        """The caller's array is read and never written, and no crystals give a copy of it."""
        dens = flat()
        salt(dens, sheet, count=10, size_px=12.0)
        assert np.array_equal(dens, flat())
        none = salt(dens, sheet, count=0, size_px=12.0)
        assert np.array_equal(none, dens)
        assert none is not dens

    def test_no_paint_takes_no_salt(self, sheet: Sheet) -> None:
        """A bare sheet has nowhere for a crystal to lie, and stays bare."""
        assert not salt(flat(0.0), sheet, count=20, size_px=12.0).any()

    def test_the_crystals_repeat_for_a_seed(self, sheet: Sheet) -> None:
        """One seed scatters one set of crystals, and adding one more moves none of them."""
        few = salt(flat(), sheet, count=5, size_px=8.0, seed=1)
        assert np.array_equal(few, salt(flat(), sheet, count=5, size_px=8.0, seed=1))
        assert not np.array_equal(few, salt(flat(), sheet, count=5, size_px=8.0, seed=2))
        more = salt(flat(), sheet, count=6, size_px=8.0, seed=1)
        assert (np.abs(more - few) > 1e-6).mean() < 0.12


class TestResist:
    """Marks that keep a wash off the paper."""

    def test_a_full_grip_keeps_the_marks_white(self, sheet: Sheet) -> None:
        """At a grip of 1 nothing is left on the marks, and nothing changes off them."""
        got = resist(flat(), band(), sheet)
        assert not got[50:90].any()
        assert np.array_equal(got[:50], flat()[:50])
        assert np.array_equal(got[90:], flat()[90:])

    def test_no_grip_holds_nothing(self, sheet: Sheet) -> None:
        """At a grip of 0 the wash is as it was."""
        assert np.array_equal(resist(flat(), band(), sheet, grip=0.0), flat())

    def test_a_firmer_grip_holds_more(self, sheet: Sheet) -> None:
        """The pigment left on the marks falls as the grip grows, about in step with it."""
        left = [
            float(resist(flat(), band(), sheet, grip=g)[50:90].mean())
            for g in (0.0, 0.25, 0.5, 0.75, 1.0)
        ]
        assert left == sorted(left, reverse=True)
        assert min(a - b for a, b in pairwise(left)) > 0.03

    def test_wax_holds_the_high_places(self, sheet: Sheet) -> None:
        """At half a grip the paper kept white is the paper that stands highest."""
        got = resist(flat(), np.ones((H, W), np.float32), sheet, grip=0.5)
        held, painted = sheet.paper[got < 0.01], sheet.paper[got > 0.59]
        assert held.min() > painted.max()
        assert 0.35 < (got < 0.3).mean() < 0.65

    def test_the_grip_is_measured_on_the_whole_sheet(self, sheet: Sheet) -> None:
        """The same mark holds more on a high part of the sheet than on a low one."""
        columns = np.argsort(sheet.paper.mean(axis=0))
        low, high = np.zeros((2, H, W), np.float32)
        low[:, columns[:30]] = 1.0
        high[:, columns[-30:]] = 1.0
        kept = [
            float(flat().sum() - resist(flat(), mark, sheet, grip=0.5).sum())
            for mark in (low, high)
        ]
        assert kept[1] > 1.2 * kept[0]

    def test_half_a_cover_holds_half(self, sheet: Sheet) -> None:
        """The marks' own coverage scales what they hold, so their edges stay soft."""
        assert np.allclose(resist(flat(), band() * 0.5, sheet)[50:90], 0.3)

    def test_marks_thicker_than_full_are_full(self, sheet: Sheet) -> None:
        """Cover that adds up to more than 1 leaves bare paper, not less than none."""
        assert np.array_equal(resist(flat(), band() * 3, sheet), resist(flat(), band(), sheet))


class TestSpatter:
    """Drops flicked from a brush."""

    def test_the_drops_are_counted_and_sized(self) -> None:
        """A sparse plate holds the drops asked for, no smaller and no larger than their range."""
        sizes = drops(spatter(w=1200, h=900, count=12, size_px=(3.0, 12.0), seed=5))
        across = 2 * np.sqrt(np.array(sizes) / np.pi)
        assert len(sizes) == 12
        assert across.min() > 2 * 3.0 * 0.85
        assert across.max() < 2 * 12.0 * 1.1
        assert np.median(across) < 3.0 + 12.0

    def test_a_field_says_where_they_fall(self) -> None:
        """Drops fall only where the field is over 0, but for their own width."""
        at = np.zeros((H, W))
        at[:, 100:] = 1.0
        got = spatter(w=W, h=H, count=80, size_px=(1.0, 3.0), at=at)
        assert got[:, 105:].any()
        assert not got[:, :95].any()

    def test_a_heavier_place_takes_more(self) -> None:
        """Drops fall in proportion to the field."""
        at = np.ones((H, W))
        at[:, 100:] = 4.0
        got = spatter(w=W, h=H, count=150, size_px=(1.0, 1.0), at=at)
        assert got[:, 100:].sum() > 2 * got[:, :100].sum()

    def test_a_drop_may_fall_on_one_pixel_alone(self) -> None:
        """A field that is over 0 at its last pixel only sends every drop there."""
        at = np.zeros((H, W))
        at[-1, -1] = 1.0
        got = spatter(w=W, h=H, count=5, size_px=(2.0, 3.0), at=at)
        assert got[-1, -1] == 1.0
        assert not got[: H - 9].any()

    def test_only_the_shares_of_the_field_matter(self) -> None:
        """A field a million times fainter lets the same drops fall in the same places."""
        at = np.linspace(0.1, 1.0, W) * np.ones((H, 1))
        first = spatter(w=W, h=H, count=20, size_px=(1.0, 4.0), at=at)
        assert np.array_equal(first, spatter(w=W, h=H, count=20, size_px=(1.0, 4.0), at=at / 2**20))

    def test_the_drops_repeat_for_a_seed(self) -> None:
        """One seed flicks one set of drops, another seed another, and none is a bare mask."""
        first = spatter(w=W, h=H, count=9, size_px=(1.0, 4.0), seed=1)
        assert np.array_equal(first, spatter(w=W, h=H, count=9, size_px=(1.0, 4.0), seed=1))
        assert not np.array_equal(first, spatter(w=W, h=H, count=9, size_px=(1.0, 4.0), seed=2))
        assert not spatter(w=W, h=H, count=0, size_px=(1.0, 4.0)).any()
        assert first.min() == 0.0
        assert first.max() == 1.0


class TestRefusals:
    """Arguments that mean nothing are refused by name."""

    @pytest.mark.parametrize(
        ("given", "message"),
        [
            ({"count": -1}, "count has a value under 0"),
            ({"size_px": 0.0}, "size_px is over 0, got 0.0"),
            ({"size_px": np.inf}, "size_px is over 0, got inf"),
            ({"lift": 1.5}, "lift is 0 to 1, got 1.5"),
            ({"dens": np.zeros((3, 4))}, r"dens has shape \(3, 4\), and the sheet is \(140, 200\)"),
        ],
        ids=["count", "size", "endless", "lift", "shape"],
    )
    def test_salt_refuses(self, sheet: Sheet, given: dict[str, object], message: str) -> None:
        """A negative count, no size, a lift over 1 and another shape each raise."""
        settings: dict[str, object] = {"dens": flat(), "count": 3, "size_px": 9.0} | given
        with pytest.raises(ValueError, match=f"^{message}$"):
            salt(settings.pop("dens"), sheet, **settings)  # ty: ignore[invalid-argument-type]

    def test_resist_refuses(self, sheet: Sheet) -> None:
        """A grip outside 0 to 1 and marks of another shape each raise."""
        with pytest.raises(ValueError, match=r"^grip is 0 to 1, got -0\.1$"):
            resist(flat(), band(), sheet, grip=-0.1)
        with pytest.raises(ValueError, match=r"^cover has shape \(3, 4\), and the sheet is"):
            resist(flat(), np.zeros((3, 4)), sheet)
        with pytest.raises(ValueError, match=r"^dens has shape \(3, 4\), and the sheet is"):
            resist(np.zeros((3, 4)), band(), sheet)

    @pytest.mark.parametrize(
        ("given", "message"),
        [
            ({"size_px": (4.0, 2.0)}, r"size_px is \(smallest, largest\), both over 0, got"),
            ({"size_px": (0.0, 2.0)}, r"size_px is \(smallest, largest\), both over 0, got"),
            ({"size_px": (1.0, np.inf)}, r"size_px is \(smallest, largest\), both over 0, got"),
            ({"at": np.zeros((H, W))}, "at is 0 everywhere, so no drop can fall"),
            ({"at": np.ones((3, 4))}, r"at has shape \(3, 4\), and the sheet is \(140, 200\)"),
            ({"count": -2}, "count has a value under 0"),
        ],
        ids=["order", "zero", "endless", "nowhere", "shape", "count"],
    )
    def test_spatter_refuses(self, given: dict[str, object], message: str) -> None:
        """Sizes out of order, a field with nowhere to fall, another shape and a negative count each raise."""
        settings: dict[str, object] = {"count": 3, "size_px": (1.0, 4.0)} | given
        with pytest.raises(ValueError, match=f"^{message}"):
            spatter(w=W, h=H, **settings)  # ty: ignore[invalid-argument-type]
