"""Benchmarks for the ink engine: the sheet, the distance transform, strokes, washes and the stack."""

import math

import numpy as np
import pytest
from pytest_benchmark.fixture import BenchmarkFixture

from pyntpot.ink import PIGMENTS, TRANSPARENCY
from pyntpot.ink.bloom import Blooms
from pyntpot.ink.brush import brush_from_id, ink_aux
from pyntpot.ink.brush_style import BrushStyle
from pyntpot.ink.compositing import PigmentLayer, composite
from pyntpot.ink.effect_distance import contour_distance
from pyntpot.ink.line_inking import ink_lines
from pyntpot.ink.noise import chamfer_distance
from pyntpot.ink.raster import deform_rings, fill_cov
from pyntpot.ink.sheet import Canvas, Sheet, rgb
from pyntpot.ink.stamping import stamp
from pyntpot.ink.style import PaperStyle
from pyntpot.ink.tuft import BrushStroke, Dip, Tuft
from pyntpot.ink.tuft_marking import lay_strokes
from pyntpot.ink.washing import Flow, WashOptions, wash

from support.flags_off import flags_off

pytestmark = pytest.mark.benchmark

#: The side of every square plate here, in render pixels.
SIDE = 512

#: The points along a winding stroke.
STROKE_POINTS = 2000

#: The compositing modes, by id: plain multiply and Kubelka-Munk glazing.
GLAZING = {"multiply": False, "kubelka-munk": True}


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """One square sheet, built once."""
    return Sheet(w=SIDE, h=SIDE, gran_px=6.0, seed=3)


def _blob() -> np.ndarray:
    """A coverage mask: a lumpy disc filling the middle of the plate."""
    yy, xx = np.mgrid[0:SIDE, 0:SIDE].astype(np.float32)
    angle = np.arctan2(yy - SIDE / 2, xx - SIDE / 2)
    radius = SIDE * (0.30 + 0.05 * np.sin(5.0 * angle))
    inside = np.hypot(xx - SIDE / 2, yy - SIDE / 2) < radius
    return inside.astype(np.float32)


def _meander() -> np.ndarray:
    """A winding path across the plate, `STROKE_POINTS` long, in render pixels."""
    t = np.linspace(0.0, 1.0, STROKE_POINTS)
    x = 24.0 + (SIDE - 48.0) * t
    y = SIDE / 2 + 0.35 * SIDE * np.sin(t * 3.0 * math.tau) * np.cos(t * math.pi)
    return np.stack([x, y], axis=1)


def test_stamp_a_2000_point_path(benchmark: BenchmarkFixture) -> None:
    """Times stamping a plain river brush, every phase flag off, along a 2000 point sine path."""
    x = np.linspace(20, 1180, 2000)
    path = np.stack([x, 200 + 120 * np.sin(x / 90)], axis=1)
    brush, _ = brush_from_id("RIV1-a", 3.0, scale=2.0, style=flags_off(BrushStyle))
    benchmark(
        lambda: stamp(np.zeros((400, 1200), np.float32), path, brush, np.random.default_rng(7))
    )


def test_a_thousand_short_strokes(benchmark: BenchmarkFixture, sheet: Sheet) -> None:
    """Times `ink_lines` over 1000 strokes of 6 pixels with an organic pen, which are worked out together."""
    rng = np.random.default_rng(3)
    starts, ways = rng.uniform(8, SIDE - 8, (1000, 2)), rng.uniform(0, math.tau, 1000)
    ends = starts + 6 * np.stack([np.cos(ways), np.sin(ways)], axis=1)
    style = flags_off(
        BrushStyle,
        brush_organic=True,
        stroke_smooth=True,
        pen_starve=True,
        ink_starve=True,
        dry_directional=True,
    )
    pen, _ = brush_from_id("MAJ6-e", 2.0, style=style)
    assert pen.organic
    benchmark(ink_lines, list(np.stack([starts, ends], axis=1)), pen, sheet)


def test_building_a_sheet(benchmark: BenchmarkFixture) -> None:
    """Times building a sheet's five noise fields from one seed."""
    benchmark(Sheet, w=SIDE, h=SIDE, gran_px=6.0, seed=11)


def test_the_distance_transform(benchmark: BenchmarkFixture) -> None:
    """Times the chamfer distance from every cell to a winding line."""
    mask = np.zeros((SIDE, SIDE), dtype=bool)
    pts = _meander().round().astype(int)
    mask[pts[:, 1], pts[:, 0]] = True
    benchmark(chamfer_distance, mask)


@pytest.mark.parametrize("radius", [3.0, 8.0], ids=["narrow", "wide"])
def test_the_contour_distance(benchmark: BenchmarkFixture, radius: float) -> None:
    """Times the sub-pixel distance from the edge of a lumpy disc, out to a radius."""
    benchmark(lambda: contour_distance(_blob(), threshold=0.3, radius=radius))


@pytest.mark.parametrize("brush_id", ["TRK4-d", "RIV1-a"], ids=["dry-track", "wet-river"])
def test_stamping_a_long_stroke(benchmark: BenchmarkFixture, brush_id: str) -> None:
    """Times stamping one plain brush, every phase flag off, along a winding 2000 point path."""
    brush, _ = brush_from_id(brush_id, 3.0, scale=2.0, style=flags_off(BrushStyle))
    pts = _meander()
    aux = ink_aux((SIDE, SIDE), brush)
    benchmark(
        lambda: stamp(
            np.zeros((SIDE, SIDE), np.float32), pts, brush, np.random.default_rng(7), aux=aux
        )
    )


def test_stamping_a_starved_directional_brush(benchmark: BenchmarkFixture) -> None:
    """Times a stroke with the reservoir and the directional break on and every other flag off."""
    style = flags_off(BrushStyle, ink_starve=True, dry_directional=True)
    brush, _ = brush_from_id("TRK4-d", 3.0, scale=2.0, style=style, override="track")
    pts = _meander()
    aux = ink_aux((SIDE, SIDE), brush)
    benchmark(
        lambda: stamp(
            np.zeros((SIDE, SIDE), np.float32), pts, brush, np.random.default_rng(7), aux=aux
        )
    )


def test_laying_a_wash(benchmark: BenchmarkFixture, sheet: Sheet) -> None:
    """Times one pigment's wash over a lumpy disc, on the plain edge."""
    cover = _blob()
    benchmark(wash, cover, sheet, body=0.52, pool=0.20)


def test_laying_a_wet_wash(benchmark: BenchmarkFixture, sheet: Sheet) -> None:
    """Times a wash inside a wet area, bleeding and granulating from the paper's pits."""
    cover = _blob()
    options = WashOptions(wet=np.clip(cover * 0.8, 0.0, 1.0), gran_gamma=1.6)
    benchmark(wash, cover, sheet, body=0.52, pool=0.20, options=options)


def _lumpy_ring() -> list[tuple[float, float]]:
    """The lumpy disc's outline, 360 points round it, in metres one per render pixel."""
    angle = np.linspace(0.0, math.tau, 360, endpoint=False)
    radius = SIDE * (0.30 + 0.05 * np.sin(5.0 * angle))
    return [
        (SIDE / 2 + float(r * math.cos(t)), SIDE / 2 + float(r * math.sin(t)))
        for r, t in zip(radius, angle, strict=True)
    ]


def test_laying_a_deformed_wash_with_blooms(benchmark: BenchmarkFixture, sheet: Sheet) -> None:
    """Times a deformed outline filled and laid with the flow rim and six blooms."""
    canvas = Canvas(0.0, 0.0, float(SIDE), float(SIDE), SIDE, SIDE)
    ring = [_lumpy_ring()]
    options = WashOptions(
        flow=Flow(exp=0.125, ref_frac=0.02, frac=0.38),
        blooms=Blooms(seed=57, count=6, radius_frac=0.17, lift=0.45, warp=0.45),
    )

    def lay() -> np.ndarray:
        cover = fill_cov(deform_rings(ring, (9, 0.26, 4, 0.55, 16.0, 0.5)), canvas)
        return wash(cover, sheet, body=0.52, pool=0.20, options=options)

    benchmark(lay)


@pytest.mark.parametrize("glazing", GLAZING.values(), ids=GLAZING.keys())
def test_compositing_a_stack(benchmark: BenchmarkFixture, sheet: Sheet, glazing: bool) -> None:
    """Times compositing four washes over the paper, by multiply or by glazing."""
    cover = _blob()
    keys = ("farmland", "wood", "water", "heath")
    layers: list[PigmentLayer] = [
        (
            wash(np.roll(cover, 40 * i, axis=1), sheet, body=0.5, pool=0.2),
            rgb(PIGMENTS[k]),
            TRANSPARENCY[k],
        )
        for i, k in enumerate(keys)
    ]
    base = np.ones((SIDE, SIDE, 3), np.float32)
    benchmark(composite, layers, base, flags_off(PaperStyle, km_glazing=glazing))


def test_two_hundred_pine_needles(benchmark: BenchmarkFixture, sheet: Sheet) -> None:
    """Times laying 200 strokes of a soft brush, each 60 pixels long and 4 wide."""
    turns = np.linspace(0.0, math.tau, 200, endpoint=False)
    needles = [
        BrushStroke(
            points=[(256.0, 256.0), (256.0 + 60 * math.cos(a), 256.0 + 60 * math.sin(a))],
            tuft=Tuft(width_px=4, split=0.2),
            dip=Dip(),
            press=(0.8, 0.05),
        )
        for a in turns
    ]
    bare = np.zeros((SIDE, SIDE), np.float32)
    benchmark(lay_strokes, bare, needles, sheet)
