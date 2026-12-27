"""Tests for how a wet wash is called: boxes, proofs, repeats and refusals."""

from dataclasses import replace

import numpy as np
import pytest

from pyntpot.ink import Pigment, Sheet, WetWash, blurred, pigment, resized
from pyntpot.ink.sheet import rgb

from support.wet_plates import SIDE, block, densities, density, middle, sheet, spot

FULL = np.ones((SIDE, SIDE), np.float32)


def _laid(paper: Sheet, water: np.ndarray, amount: np.ndarray, box=None) -> np.ndarray:
    """One mark laid and let dry."""
    wash = WetWash(paper)
    wash.lay(water=water, pigments={"indigo": amount}, box=box)
    return density(wash)


@pytest.mark.parametrize("kind", ["cold", "xuan"])
def test_a_mark_in_its_box_is_the_mark_on_the_sheet(kind):
    """The part of the sheet the arrays are of makes no difference, to the bit."""
    paper, mark = sheet(kind), spot(31, at=(120.3, 99.0))
    x0, y0, x1, y1 = 71, 60, 170, 151
    part = mark[y0:y1, x0:x1]
    assert np.array_equal(
        _laid(paper, mark, mark * 0.5), _laid(paper, part, part * 0.5, (x0, y0, x1, y1))
    )


def test_an_array_is_laid_where_it_says():
    """A number is laid wherever there is water, and an array as it is."""
    wash = WetWash(sheet())
    amount = block() * np.linspace(0.1, 0.6, SIDE, dtype=np.float32)
    wash.lay(water=block(), pigments={"indigo": amount, "raw_sienna": 0.3})
    graded, even = densities(wash)
    assert graded[60:240, 220:240].mean() > 2 * graded[60:240, 60:80].mean()
    assert even[60:240, 220:240].mean() == pytest.approx(even[60:240, 60:80].mean(), rel=0.12)


@pytest.mark.parametrize("deep", [0.02, 0.1, 1.0])
def test_a_number_is_an_equal_array(deep):
    """In water however shallow, one amount said as a number or at every pixel dries to the same bits."""
    water = spot(50) * deep
    amount = np.where(water > 0, np.float32(0.5), np.float32(0))
    number = WetWash(sheet())
    number.lay(water=water, pigments={"indigo": 0.5})
    assert np.array_equal(density(number), _laid(sheet(), water, amount))


def test_no_water_does_nothing():
    """An empty box, or water nowhere, leaves the sheet dry and bare."""
    wash = WetWash(sheet())
    wash.lay(water=np.zeros((0, 9), np.float32), pigments={"indigo": 0.5}, box=(4, 4, 13, 4))
    wash.lay(water=FULL * 0, pigments={"indigo": 0.5})
    wash.fill(FULL * 0, {"indigo": 0.5})
    wash.fill(FULL, {"indigo": 0.0}, water=0)
    assert not any(plate.any() for plate in densities(wash))


def test_the_arrays_handed_in_are_not_changed():
    """What a caller lays is as it was after the wash has run."""
    water, amount = spot(50), spot(50) * 0.4
    kept = water.copy(), amount.copy()
    wash = WetWash(sheet())
    wash.lay(water=water, pigments={"indigo": amount})
    wash.fill(water, {"cerulean": amount})
    wash.lift(water)
    wash.dry()
    assert np.array_equal(water, kept[0])
    assert np.array_equal(amount, kept[1])


def test_the_same_calls_give_the_same_wash():
    """Two washes made alike are alike to the bit; another seed is another wash."""

    def painted(seed: int) -> np.ndarray:
        wash = WetWash(sheet(), seed=seed)
        wash.fill(block(), {"ultramarine": 0.4})
        return density(wash)

    first = painted(0)
    assert np.array_equal(first, painted(0))
    assert not np.array_equal(first, painted(1))


def test_a_layer_has_the_pigments_colour_and_body():
    """A layer is what `composite` takes: a density, a colour, and a transparency when it has one."""
    wash = WetWash(sheet())
    own = Pigment(name="own", colour=pigment("#336699").colour, transparency=0.7, colour_index=None)
    wash.fill(spot(40), {"indigo": 0.4, "#336699": 0.2, own: 0.1})
    known, plain, bodied = wash.dry()
    assert known[2:] == (pigment("indigo").transparency,)
    assert plain[2:] == ()
    assert bodied[2:] == (0.7,)
    assert np.allclose(plain[1], bodied[1])


def test_a_dried_wash_says_which_pigment_is_which():
    """By name or as layers the densities are the same, in the order the pigments were first laid."""

    def painted() -> WetWash:
        wash = WetWash(sheet())
        wash.fill(spot(60), {"raw_sienna": 0.3})
        wash.fill(spot(30), {"indigo": 0.4, "raw_sienna": 0.1})
        return wash

    named = painted().dry_by_pigment()
    assert list(named) == ["raw_sienna", "indigo"]
    for plate, layer in zip(named.values(), densities(painted()), strict=True):
        assert np.array_equal(plate, layer)


def test_a_dried_wash_is_taken_off():
    """After `dry` the wash is bare, and what is laid next is a wash of its own on dry paper."""
    wash = WetWash(sheet())
    wash.fill(block(), {"ultramarine": 0.4})
    wash.dry()
    wash.fill(spot(50), {"indigo": 0.4})
    second = density(wash)
    fresh = WetWash(sheet())
    fresh.fill(spot(50), {"indigo": 0.4})
    assert np.array_equal(second, density(fresh))


@pytest.mark.parametrize(("w", "h"), [(60, 1), (1, 60), (1, 1)])
def test_a_sheet_a_pixel_across_can_be_laid_twice(w, h):
    """A second wash across half of a dried one is finite and lays its pigment, on however thin a strip."""
    wash = WetWash(Sheet(w=w, h=h, gran_px=4, seed=3, kind="cold"))
    whole = np.ones((h, w), np.float32)
    wash.fill(whole, {"indigo": 0.3})
    wash.wait(3)
    half = np.where(np.arange(w * h).reshape(h, w) < 30, whole, 0)
    wash.fill(half, {"cerulean": 0.3})
    first, second = densities(wash)
    assert np.isfinite(first).all()
    assert second.max() > 0.1


@pytest.mark.parametrize("top", [0, 60], ids=["whole-sheet", "lower-half"])
@pytest.mark.parametrize("lean", [0.4, 0.9])
def test_a_wash_that_runs_to_the_foot_dries_with_no_more_than_was_laid(top, lean):
    """A bead along the sheet's edge is counted once: a tilted wash has no more pigment than a level one."""
    cover = np.zeros((120, 120), np.float32)
    cover[top:] = 1
    dried = []
    for tilt in (0.0, lean):
        wash = WetWash(Sheet(w=120, h=120, gran_px=4, seed=3, kind="rough"))
        wash.fill(cover, {"ultramarine": 0.3})
        wash.tilt(0, tilt)
        dried.append(density(wash).sum())
    assert 0.85 < dried[1] / dried[0] < 1.0


def test_a_wash_laid_across_a_dry_one_keeps_its_edge():
    """A second passage over one that has dried has a dark line along its own edge."""
    half = block(20)
    half[:, SIDE // 2 :] = 0
    wash = WetWash(sheet())
    wash.fill(block(20), {"raw_sienna": 0.3})
    wash.wait(5)
    wash.fill(half, {"indigo": 0.3})
    _, indigo = densities(wash)
    across = indigo[60:240].mean(0)
    assert across[SIDE // 2 - 6 : SIDE // 2].max() > 1.1 * across[80:120].mean()
    assert across[SIDE // 2 + 8 :].max() < 0.1 * across[80:120].mean()


@pytest.mark.parametrize("scale", [1 / 3, 0.2], ids=["third", "fifth"])
def test_a_proof_is_the_print_made_small(scale):
    """The same wash on a proof is the print averaged down: as dark, and in the same places."""

    def painted(paper: Sheet) -> np.ndarray:
        size = {"w": paper.w, "h": paper.h}
        wash = WetWash(paper)
        wash.fill(np.clip(resized(block(), **size), 0, 1), {"ultramarine": 0.4})
        wash.wait(0.5)
        wash.fill(np.clip(resized(spot(20), **size), 0, 1), {}, water=5)
        return density(wash)

    small = round(SIDE * scale)
    want = resized(painted(sheet()), w=small, h=small)
    got = painted(sheet(side=small, scale=scale))
    assert np.abs(want - got).mean() < 0.03
    assert np.corrcoef(want.ravel(), got.ravel())[0, 1] > 0.97


@pytest.mark.parametrize("scale", [1.0, 0.5], ids=["print", "proof"])
def test_a_wash_in_a_window_settles_in_the_papers_own_hollows(scale):
    """In a part of a sheet the grain lies where that part's paper is low, not where another's is."""
    whole = sheet(side=round(600 * scale), scale=scale)
    side = whole.h // 2
    part = whole._window(slice(side // 3, side // 3 + side), slice(side // 2, side // 2 + side))
    wash = WetWash(part)
    wash.fill(np.ones((side, side)), {"ultramarine": 0.4})
    hollow = blurred(part.paper, 5 * scale) - part.paper
    inner = slice(side // 8, -side // 8)
    follows = np.corrcoef(density(wash)[inner, inner].ravel(), hollow[inner, inner].ravel())
    assert follows[0, 1] > 0.5


def test_masking_fluid_keeps_the_paper_white():
    """Nothing dries where the paper is masked, and what was laid on it is not piled up beside it."""
    masked = spot(40)
    wash = WetWash(sheet(), masked=masked)
    wash.fill(block(), {"indigo": 0.35})
    plate = density(wash)
    assert plate[masked == 1].max() == 0
    assert plate.sum() == pytest.approx(0.35 * (block() - masked).sum(), rel=0.08)
    far, near = middle(block()) & (spot(60) == 0), (spot(43) > 0) & (masked == 0)
    assert 1.1 < plate[near].mean() / plate[far].mean() < 2.5


def test_water_does_not_cross_masking_fluid():
    """A flood on one side of a masked line leaves the other side dry, with the board tilted."""
    line = np.zeros((SIDE, SIDE), np.float32)
    line[:, 146:154] = 1
    flood = block()
    flood[:, 146:] = 0
    reached = []
    for masked in (None, line):
        wash = WetWash(sheet(), tilt=(0.5, 0.0), masked=masked)
        wash.fill(flood, {"indigo": 0.3}, water=3)
        reached.append(density(wash)[:, 156:].sum())
    assert reached[0] > 100
    assert reached[1] == 0


def test_a_dry_brush_touches_the_peaks():
    """A brush dragged nearly dry leaves the hollows bare; a loaded one leaves none."""
    bare = {}
    for dryness in (0.0, 0.8):
        wash = WetWash(sheet())
        wash.fill(block(), {"indigo": 0.4}, water=0.4, dryness=dryness)
        plate, deep = density(wash), middle(block())
        bare[dryness] = plate < 0.05
        share = bare[dryness][deep].mean()
        assert share == 0 if dryness == 0 else 0.25 < share < 0.75
    deep, height = middle(block()), sheet().height
    assert height[deep & bare[0.8]].mean() < 0.4
    assert height[deep & ~bare[0.8]].mean() > 0.6


def test_a_wait_can_be_cut_up():
    """Ten short waits are one long one, though none of them is a whole number of steps."""
    washes = [WetWash(sheet()), WetWash(sheet())]
    for wash in washes:
        wash.fill(block(), {"indigo": 0.4})
    washes[0].wait(0.4)
    for _ in range(10):
        washes[1].wait(0.04)
    assert washes[0]._film.water.sum() == pytest.approx(washes[1]._film.water.sum(), rel=0.02)


def test_two_pigments_of_one_name_are_refused():
    """The wash holds the first; one of another colour is told to take a name, and with it both are kept."""
    blue = pigment("ultramarine")
    red = replace(blue, colour=pigment("burnt_sienna").colour)
    wash = WetWash(sheet())
    wash.fill(spot(60), {blue: 0.2})
    for lay in (
        lambda: wash.fill(spot(60), {red: 0.6}),
        lambda: wash.lay(water=spot(60), pigments={red: 0.6}),
    ):
        with pytest.raises(ValueError, match=r"another ultramarine in this wash.*name of its own"):
            lay()
    wash.fill(spot(60), {"ultramarine": 0.1, replace(red, name="my red"): 0.3})
    assert [layer[1].tolist() for layer in wash.dry()] == [
        rgb(paint.colour).tolist() for paint in (blue, red)
    ]
    wash.fill(spot(60), {red: 0.3})
    with pytest.raises(ValueError, match="another ultramarine"):
        WetWash(sheet()).fill(spot(60), {blue: 0.2, red: 0.6})


def _refused(call, match: str) -> None:
    """The call is refused with a message that names what was wrong."""
    with pytest.raises(ValueError, match=match):
        call(WetWash(sheet()))


@pytest.mark.parametrize(
    ("call", "match"),
    [
        (lambda w: w.lay(water=FULL[1:], pigments={}), "water has shape"),
        (lambda w: w.lay(water=-FULL, pigments={}), "water has a value under 0"),
        (lambda w: w.lay(water=FULL * np.nan, pigments={}), "water has a value that is not"),
        (lambda w: w.lay(water=FULL, pigments={"indgo": 1.0}), "indgo"),
        (lambda w: w.lay(water=FULL, pigments={"indigo": -1.0}), "indigo has a value under 0"),
        (lambda w: w.lay(water=spot(9), pigments={"indigo": FULL}), "indigo is laid where"),
        (lambda w: w.lay(water=FULL, pigments={}, box=(0, 0, SIDE + 1, 9)), "box"),
        (lambda w: w.lay(water=FULL, pigments={}, box=(0, 0, 9, 9)), "water has shape"),
        (lambda w: w.fill(FULL[1:], {}), "cover has shape"),
        (lambda w: w.fill(FULL, {}, water=-1), "water has a value under 0"),
        (
            lambda w: w.fill(FULL, {"indigo": 0.5}, water=0),
            "indigo is laid where there is no water",
        ),
        (lambda w: w.fill(FULL, {}, dryness=1.2), "dryness is 0 to 1"),
        (lambda w: w.wait(-1), "drying_times has a value under 0"),
        (lambda w: w.wait(float("inf")), "drying_times has a value that is not finite"),
        (lambda w: w.tilt(float("nan"), 0), "tilt is two finite"),
        (lambda w: w.lift(FULL[1:]), "cover has shape"),
        (lambda w: w.lift(FULL, strength=1.5), "strength is 0 to 1"),
        (lambda w: WetWash(w.sheet, masked=FULL[1:]), "masked has shape"),
        (lambda w: WetWash(w.sheet, masked=-FULL), "masked has a value under 0"),
    ],
)
def test_what_means_nothing_is_refused(call, match):
    """A shape, a value or a name that means nothing is refused by the argument's own name."""
    _refused(call, match)


def test_a_plain_sheet_is_refused():
    """A sheet with no kind does not say how it takes water, so a wash on it is refused."""
    with pytest.raises(ValueError, match="kind='cold'"):
        WetWash(Sheet(w=20, h=20, gran_px=4))


def test_a_loaded_edge_catches_in_short_places():
    """Along a stroke's edge the brush catches on the tooth, runs free and catches again."""
    caught = WetWash(sheet())._touched._catch > 0.3
    changes = np.abs(np.diff(caught.astype(int), axis=1)).sum(1)
    assert changes.mean() > 2.5
