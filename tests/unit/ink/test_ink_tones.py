"""Tests for the five tones of ink, and for the pigments a Chinese or Japanese painter names."""

import numpy as np
import pytest

from pyntpot.ink import (
    INK_TONES,
    PIGMENT_REGISTRY,
    Canvas,
    PaperStyle,
    Pigment,
    Sheet,
    composite,
    paper_plate,
    rgb,
)

INKS = ("pine_soot", "oil_soot", "cinnabar", "azurite", "malachite")
_LUMINANCE = np.array([0.2126, 0.7152, 0.0722], np.float32)


def _colour(ink: Pigment, density: float) -> np.ndarray:
    """The mean colour of a flat field of ink on the default paper."""
    style = PaperStyle()
    paper = paper_plate(Sheet(w=48, h=48, gran_px=4), Canvas.pixels(w=48, h=48), style)
    assert ink.transparency is not None
    layer = (np.full((48, 48), density, np.float32), rgb(ink.colour), ink.transparency)
    return composite([layer], paper, style).mean(axis=(0, 1))


def _lightness(colour: np.ndarray) -> float:
    """CIE lightness, 0 to 100, of a colour in sRGB."""
    linear = np.where(colour <= 0.04045, colour / 12.92, ((colour + 0.055) / 1.055) ** 2.4)
    return float(116 * (linear @ _LUMINANCE) ** (1 / 3) - 16)


def test_the_tones_are_five_from_the_palest():
    """Their names and densities are pinned, palest first, and cannot be changed in place."""
    assert dict(INK_TONES) == {
        "clear": 0.08,
        "pale": 0.19,
        "heavy": 0.32,
        "thick": 0.52,
        "scorched": 0.93,
    }
    assert list(INK_TONES) == ["clear", "pale", "heavy", "thick", "scorched"]
    with pytest.raises(TypeError):
        INK_TONES["clear"] = 0.1  # ty: ignore[invalid-assignment]


@pytest.mark.parametrize("name", ["pine_soot", "oil_soot"])
def test_the_tones_step_evenly_to_the_eye(name):
    """From the paper to the darkest, each step in lightness is within a sixth of the mean step."""
    ink = PIGMENT_REGISTRY.get(name)
    steps = -np.diff([_lightness(_colour(ink, tone)) for tone in (0.0, *INK_TONES.values())])
    assert steps == pytest.approx(steps.mean(), rel=1 / 6)


def test_pine_soot_is_cool_and_oil_soot_is_warm():
    """Thinned to the pale tone, pine soot is bluer against its red than oil soot, on one paper."""
    pine, oil = (
        _colour(PIGMENT_REGISTRY.get(f"{n}_soot"), INK_TONES["pale"]) for n in ("pine", "oil")
    )
    assert (pine[2] - pine[0]) - (oil[2] - oil[0]) > 0.03


@pytest.mark.parametrize("name", INKS)
def test_an_ink_covers_and_is_never_the_nearest(name):
    """Every ink covers, so a drawing that has its very colour is still painted in a wash."""
    ink = PIGMENT_REGISTRY.get(name)
    assert ink.covers
    assert PIGMENT_REGISTRY.nearest(str(ink.colour)).name not in INKS


def test_nearest_answers_as_it_did_before_there_were_inks():
    """Over a grid of 216 colours, the answer is the one the first 25 pigments alone would give."""
    washes = PIGMENT_REGISTRY.pigments[:25]
    for r, g, b in np.ndindex(6, 6, 6):
        want = (51 * r, 51 * g, 51 * b)
        first = min(
            washes, key=lambda p: sum(abs(x - y) for x, y in zip(p.colour.rgb8, want, strict=True))
        )
        assert PIGMENT_REGISTRY.nearest("#{:02x}{:02x}{:02x}".format(*want)) is first
