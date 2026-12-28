"""A colour that is stronger in one place than another, and lines that are wider."""

from dataclasses import replace

import numpy as np
import pytest

from pyntpot.charts import (
    COPPER_ENGRAVING,
    GOUACHE,
    LITHOGRAPH,
    Chart,
    Coloured,
    Drawn,
    Inked,
    Tone,
    chart_layers,
    paint_chart,
)
from pyntpot.charts.colour_laying import _levelled, _toned, lay_colour
from pyntpot.charts.unevenness import Window
from pyntpot.ink import Pen, Sheet

#: A manner with no plate mark, for charts a few hundred pixels across.
PLAIN = replace(COPPER_ENGRAVING, plate_mark=False)


def _box(left: float, top: float, right: float, bottom: float) -> np.ndarray:
    return np.array([(left, top), (right, top), (right, bottom), (left, bottom)], float)


@pytest.mark.parametrize("manner", [PLAIN, LITHOGRAPH, GOUACHE], ids=["wash", "stone", "gouache"])
def test_a_tone_of_one_strength_is_as_dark_as_a_shape_of_it(manner) -> None:
    """A tone of 0.6 all over is laid as a strength of 0.6 is, to the last grain; in gouache, where a tone is blended and has no strokes, to a fiftieth on the whole."""
    tone = Tone(np.full((3, 5), 0.6), (0, 0, 200, 120))
    one, other = (
        Drawn(colours=[Coloured([_box(20, 20, 180, 100)], "#4f86a0", strength=each)])
        for each in (tone, 0.6)
    )
    first, second = (paint_chart(Chart((200, 120), [each], manner=manner)) for each in (one, other))
    if manner is GOUACHE:
        assert first[30:90, 30:170].mean() == pytest.approx(second[30:90, 30:170].mean(), rel=0.02)
    else:
        assert np.abs(first - second).max() < 1e-5


@pytest.mark.parametrize("scale", [1.0, 0.5, 0.25], ids=["print", "half", "quarter"])
def test_a_tone_is_as_strong_at_a_place_as_its_array_says(scale: float) -> None:
    """A tone that rises from 0 to 1 across its box is half as strong in the middle, whatever the proof, and nothing past it."""
    rising = np.tile(np.linspace(0.005, 0.995, 100), (2, 1))
    window = Window(round(20 * scale), round(40 * scale), 40, round(200 * scale), scale)
    laid = _toned(Tone(rising, (100, 0, 200, 100)), window)
    across = (np.arange(window.w) + window.left + 0.5) / scale
    inside = (across > 101) & (across < 199)
    assert laid[0][inside] == pytest.approx((across[inside] - 100) / 100, abs=0.004)
    assert not laid[0][(across < 100) | (across > 200)].any()


@pytest.mark.parametrize(
    ("values", "box", "message"),
    [
        ([1.0, 2.0], (0, 0, 9, 9), "rows and columns"),
        ([[1.0, -0.1]], (0, 0, 9, 9), "each 0 or more"),
        ([[1.0, np.nan]], (0, 0, 9, 9), "each 0 or more"),
        ([[1.0, 2.0]], (9, 0, 9, 9), "left, top, right and bottom"),
    ],
    ids=["flat", "under-0", "gap", "no-box"],
)
def test_strengths_that_no_colour_has_are_refused(values, box, message: str) -> None:
    """The message says what a tone is."""
    with pytest.raises(ValueError, match=message):
        Tone(np.array(values), box)


def test_levelling_takes_the_drift_out_and_keeps_the_grain() -> None:
    """A grain that is half as thick at one side as asked for and half as much again at the other comes to what was asked for at both, and is as rough."""
    drift = np.linspace(0.5, 1.5, 400)
    rough = 1 + 0.4 * np.where(np.indices((60, 400)).sum(axis=0) % 2, 1.0, -1.0)
    asked = np.full((60, 400), 0.4)
    level = _levelled(0.4 * drift * rough, asked, 10.0)
    for part in (slice(20, 60), slice(180, 220), slice(340, 380)):
        assert level[:, part].mean() == pytest.approx(0.4, rel=0.02)
        assert level[:, part].std() == pytest.approx(0.16, rel=0.05)


def test_levelling_lays_nothing_where_there_was_nothing() -> None:
    """Bare paper beside a colour stays bare, and a grain a tenth as thick as was asked for is made no more than twice as thick."""
    laid = np.zeros((40, 40))
    laid[:, :20] = 0.04
    level = _levelled(laid, np.where(laid > 0, 0.4, 0.0), 4.0)
    assert not level[:, 20:].any()
    assert level[:, :20] == pytest.approx(0.08)


@pytest.mark.parametrize(
    "manner", [COPPER_ENGRAVING, LITHOGRAPH, GOUACHE], ids=["wash", "crayon", "gouache"]
)
def test_even_colour_is_as_dark_in_a_small_shape_as_across_a_large_one(manner) -> None:
    """A block 700 pixels wide is as dark in the middle at its left as at its right, and as a box of 44 by 24, to a twentieth."""
    sheet = Sheet(w=900, h=300, gran_px=3)
    block, box = (
        np.array([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], np.float64)
        for x, y, w, h in ((30, 30, 700, 240), (800, 130, 44, 24))
    )
    laid = [
        lay_colour(
            Coloured([shape], "#8c3b2a", strength=0.8, even=True),
            sheet,
            manner.colouring,
            taken=np.zeros((300, 900), np.float32),
            seed=5,
        )
        for shape in (block, box)
    ]
    dense = [np.sum([layer[0] for layer in layers], axis=0) for layers in laid]
    middles = [dense[0][50:250, 60:240], dense[0][50:250, 520:700], dense[1][136:148, 807:837]]
    amounts = np.array([middle.mean() for middle in middles])
    assert np.ptp(amounts) < 0.05 * amounts.mean()


def test_a_line_is_as_wide_along_it_as_it_was_told() -> None:
    """A line of 2 to 10 pixels has five times the ink across it at its end as at its start."""
    line = Inked(
        [np.array([(20, 50), (380, 50)])],
        Pen(width_px=1),
        "exact",
        widths=[np.array([2.0, 10])],
    )
    density = chart_layers(Chart((400, 100), [Drawn(lines=[line])], manner=PLAIN)).ink[0][0]
    first, last = density[:, 30:60].sum(axis=0).mean(), density[:, 340:370].sum(axis=0).mean()
    assert last / first == pytest.approx((2 + 8 * 335 / 360) / (2 + 8 * 25 / 360), rel=0.15)


@pytest.mark.parametrize(
    ("told", "message"),
    [
        ({"hand": "exact", "widths": []}, "1 lines and widths for 0"),
        ({"hand": "free", "widths": [np.ones(2)]}, "drawn whole and by hand"),
        (
            {"hand": "exact", "widths": [np.ones(2)], "dash_px": (4, 4)},
            "drawn whole and by hand",
        ),
    ],
    ids=["too-few", "by-hand", "dashed"],
)
def test_widths_that_would_be_lost_are_refused(told, message: str) -> None:
    """Widths want one array a line, and lines that are drawn as they are given."""
    with pytest.raises(ValueError, match=message):
        Inked([np.zeros((2, 2))], **told)
