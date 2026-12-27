"""Tests for the marks a wet wash makes: each comes of the water, and each is measured here."""

import numpy as np
import pytest

from pyntpot.ink import BEHAVIOURS, Sheet, WetWash, blurred

from support.wet_plates import SIDE, block, density, dried_one, inside, middle, sheet, spot

pytestmark = pytest.mark.xdist_group("wet_wash_looks")


@pytest.fixture(scope="module")
def flat() -> dict[str, np.ndarray]:
    """One flat wash let dry on cold paper, for each of three pigments; no test changes them."""
    names = ("ultramarine", "quinacridone_rose", "indigo")
    plates = {name: dried_one(name) for name in names}
    for plate in plates.values():
        plate.flags.writeable = False
    return plates


def _rim(plate: np.ndarray) -> float:
    """How much darker a wash is just inside its edge than in its middle."""
    laid = inside((plate > 0.05).astype(np.float32))
    return float(plate[(laid > 0) & (laid < 4)].mean() / plate[middle(block())].mean())


@pytest.mark.parametrize("kind", ["cold", "rough"])
def test_a_wash_dries_dark_at_its_edge(kind):
    """On a watercolour paper the water that dries at the edge is replaced, and brings pigment."""
    assert _rim(dried_one("indigo", kind)) > 1.1


@pytest.mark.parametrize("kind", ["silk", "washi", "xuan"])
def test_ink_papers_leave_no_dark_edge(kind):
    """On silk and on papers that drink, a wash is no darker at its edge."""
    assert _rim(dried_one("indigo", kind)) < 1


def test_a_wash_keeps_the_pigment_it_was_given(flat):
    """The density laid is about the density dried, over the wash as a whole."""
    for name, plate in flat.items():
        assert plate.sum() == pytest.approx(0.35 * block().sum(), rel=0.06), name


def test_a_granulating_pigment_lies_in_the_hollows(flat):
    """Ultramarine follows the paper's low places; a stain hardly does, and lies flatter."""
    paper = sheet().paper
    hollow = blurred(paper, 5) - paper
    deep = middle(block())
    follows = {
        name: np.corrcoef(plate[deep], hollow[deep])[0, 1]
        for name, plate in flat.items()
        if name != "indigo"
    }
    assert follows["ultramarine"] > 0.6
    grain = {name: (plate - blurred(plate, 5))[deep].std() for name, plate in flat.items()}
    assert grain["ultramarine"] > 3 * grain["quinacridone_rose"]


def _edge_width(*, wet: bool) -> int:
    """How far the edge of a half-sheet wash takes to fall from nine tenths to one, in pixels."""
    wash = WetWash(sheet())
    if wet:
        wash.fill(block(12), {})
        wash.wait(0.05)
    half = block(12)
    half[:, SIDE // 2 :] = 0
    wash.fill(half, {"indigo": 0.35})
    across = density(wash)[60:240].mean(0)[SIDE // 2 - 60 :]
    level = across[:20].mean()
    return int(np.argmax(across < 0.1 * level) - np.argmax(across < 0.9 * level))


def test_an_edge_is_hard_on_dry_paper_and_soft_on_wet():
    """The same edge runs over five times as wide where the paper was wet first."""
    assert _edge_width(wet=True) > 5 * _edge_width(wet=False)


def _dropped(after: float) -> np.ndarray:
    """The density out from a drop of clean water let into a wash some time after it was laid."""
    wash = WetWash(sheet())
    wash.fill(block(20), {"indigo": 0.35})
    wash.wait(after)
    wash.fill(spot(26), {}, water=5)
    plate = density(wash)
    rows, columns = np.indices(plate.shape) - SIDE / 2
    out = np.hypot(rows, columns)
    far = plate[(out > 95) & (out < 120)].mean()
    return np.array([plate[(out >= r) & (out < r + 5)].mean() for r in range(0, 90, 5)]) / far


def test_water_let_into_a_half_dry_wash_runs_back():
    """A backrun: a pale middle, and round it a ring darker than the wash."""
    out = _dropped(0.7)
    assert out[0] < 0.5
    assert out.max() > 1.25
    assert out.argmax() > 5


def test_a_later_drop_leaves_a_sharper_ring():
    """The drier the wash, the steeper the step from the pale middle to the ring."""
    assert np.diff(_dropped(0.7)).max() > 1.2 * np.diff(_dropped(0.15)).max()


def test_a_drop_of_colour_has_no_even_edge():
    """Let into a wet wash a round drop is drawn out unevenly; on dry paper it stays round."""

    def unevenness(*, wet: bool) -> float:
        wash = WetWash(sheet())
        if wet:
            wash.fill(block(12), {})
            wash.wait(0.05)
        wash.fill(spot(40), {"quinacridone_rose": 0.6})
        plate = blurred(density(wash), 3)
        rows, columns = np.indices(plate.shape) - SIDE / 2
        out, turn = np.hypot(rows, columns), np.arctan2(rows, columns)
        dark = plate > 0.25 * plate.max()
        reach = [out[dark & (np.abs(turn - a) < 0.15)].max() for a in np.linspace(-2.9, 2.9, 24)]
        return float(np.std(reach) / np.mean(reach))

    assert unevenness(wet=True) > 2.5 * unevenness(wet=False)


@pytest.mark.parametrize(("fall", "least", "most"), [(0.0, 0.85, 1.15), (0.4, 1.8, 20.0)])
def test_a_tilted_wash_is_darker_at_its_foot(fall, least, most):
    """A level wash is even from head to foot; a tilted one grades, and its pigment stays on it."""
    wash = WetWash(sheet(), tilt=(0.0, fall))
    wash.fill(block(), {"indigo": 0.3})
    plate = density(wash)
    ratio = plate[190:240, 70:230].mean() / plate[60:110, 70:230].mean()
    assert least < ratio < most
    assert plate.sum() == pytest.approx(0.3 * block().sum(), rel=0.12)


def test_a_thirsty_brush_leaves_more_of_a_stain():
    """What is left where a brush was pressed rises with how the pigment stains."""
    left = {}
    for name in ("ultramarine", "perylene_maroon"):
        wash = WetWash(sheet())
        wash.fill(block(20), {name: 0.35})
        wash.wait(0.6)
        wash.lift(spot(35))
        plate = density(wash)
        rest = middle(block(20), deep=20) & (spot(75) == 0)
        left[name] = plate[spot(22) > 0].mean() / plate[rest].mean()
    assert BEHAVIOURS["perylene_maroon"].staining > BEHAVIOURS["ultramarine"].staining
    assert left["ultramarine"] < 0.75
    assert left["perylene_maroon"] > 1.15 * left["ultramarine"]


def _crossing(kind: str, after: float) -> float:
    """How steep the side of a dark band is where it crosses a pale one laid some time before."""
    pale, dark = np.zeros((SIDE, SIDE), np.float32), np.zeros((SIDE, SIDE), np.float32)
    pale[110:190, 20:280], dark[40:260, 135:165] = 1, 1
    wash = WetWash(sheet(kind))
    wash.fill(pale, {"indigo": 0.2}, water=1.3)
    wash.wait(after)
    wash.fill(dark, {"indigo": 0.5}, water=0.6)
    across = density(wash)[125:175].mean(0)
    return float(np.abs(np.diff(blurred(across[None].repeat(3, 0), 1.0)[1])).max())


@pytest.mark.parametrize("kind", ["cold", "xuan"])
def test_a_stroke_mingles_with_a_wet_one_and_crosses_a_dry_one(kind):
    """Laid at once a second stroke loses its edge in the first; laid long after it keeps it."""
    assert _crossing(kind, 6.0) > 1.5 * _crossing(kind, 0.02)


def test_raw_paper_lets_the_water_run_ahead_of_the_ink():
    """On xuan a full stroke runs well past the brush, and is paler where it ran."""
    stroke = np.zeros((SIDE, SIDE), np.float32)
    stroke[125:175, 40:260] = 1
    wash = WetWash(sheet("xuan"))
    wash.fill(stroke, {"indigo": 0.4}, water=1.3)
    plate = density(wash)
    past = -inside(stroke)
    ran = plate[(past > 8) & (past < 11)]
    assert (ran > 0.01).mean() > 0.6
    assert ran.mean() < 0.5 * plate[middle(stroke, deep=12)].mean()


def test_a_large_wash_has_quiet_stretches_and_rough_ones():
    """Over a large sheet some of a wash dries smooth and some mottled, not all of it alike."""
    side, across = 480, 68
    large = Sheet(w=side, h=side, gran_px=4, seed=1, kind="cold", scale=0.4)
    cover = np.zeros((side, side), np.float32)
    cover[12:-12, 12:-12] = 1
    wash = WetWash(large)
    wash.fill(cover, {"quinacridone_rose": 0.3})
    plate = density(wash)
    mottle = (blurred(plate, 2) - blurred(plate, 10))[36:444, 36:444]
    patches = mottle.reshape(6, across, 6, across).std((1, 3))
    quiet, rough = np.percentile(patches, [10, 90])
    assert rough > 1.5 * quiet
