"""Kinds of paper: the relief a sheet has, and how it takes water.

Key names: `PaperKind`, what sets one kind apart; `PAPER_KINDS`, the six; `paper_kind`, the lookup
that refuses any other; `relief`, a kind's height drawn from a seed.

A relief is irregular bumps at four sizes, or fibres laid at random, or a weave. It is drawn at
full size: a sheet of another scale brings it down.

It paints nothing and holds no sheet.

Invariants: a relief is `float32`, with a mean of 0 and a spread of 1; it is a pure function of the
kind, the shape and the seed.
"""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

import numpy as np
from PIL import Image, ImageDraw

from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import F32, blur

#: How wide the bumps of each size are: the broad and the fine in teeth, the grain in pixels.
_BROAD, _FINE, _GRAIN_PX = 2.4, 0.62, 3.9
#: The two threads of a weave, in pixels: how far apart, and how far each wanders.
_THREADS_PX, _WANDER_PX = (2.9, 3.35), 1.1
#: How long a thick or thin place in a thread is, in pixels, how much of a thread's weight that is,
#: and how much is its own from end to end.
_SLUB_PX, _SLUBBED, _UNEQUAL = 26.0, 0.4, 0.3
#: The points a fibre is drawn through.
_FIBRE_POINTS = 6


@dataclass(frozen=True, kw_only=True)
class PaperKind:
    """What sets one kind of paper apart.

    Attributes:
        tooth_px: How far apart its commonest bumps are, in full-size pixels.
        sizes: How much of the relief is broad, tooth, fine and grain.
        fibre: How much of it is fibres.
        fibre_teeth: How long a fibre is, in teeth.
        woven: Whether it is a weave and not a felt.
        depth: How deep it is, beside a cold-pressed sheet's 0.75.
        sizing: How far it is sized: 1 holds water on its face, 0 drinks it.
        rim: How strongly a wash dries from its edge.
        cockle: How far it buckles when it is wet, beside a cold-pressed sheet.
    """

    tooth_px: float
    sizes: tuple[float, float, float, float]
    fibre: float = 0.0
    fibre_teeth: float = 0.0
    woven: bool = False
    depth: float
    sizing: float = 1.0
    rim: float = 1.0
    cockle: float = 1.0


#: The kinds of paper, by name; read-only.
PAPER_KINDS: Mapping[str, PaperKind] = MappingProxyType(
    {
        "hot": PaperKind(tooth_px=7.2, sizes=(0.5, 0.45, 0.6, 0.6), depth=0.3, cockle=0.7),
        "cold": PaperKind(tooth_px=9.0, sizes=(0.4, 0.75, 0.5, 0.5), depth=0.75),
        "rough": PaperKind(tooth_px=14.4, sizes=(0.4, 0.9, 0.5, 0.4), depth=1.25),
        "xuan": PaperKind(
            tooth_px=6.0,
            sizes=(0.35, 0.6, 0.2, 0.2),
            fibre=0.7,
            fibre_teeth=7.0,
            depth=0.12,
            sizing=0.0,
            rim=0.0,
            cockle=0.0,
        ),
        "washi": PaperKind(
            tooth_px=6.0,
            sizes=(0.35, 0.3, 0.2, 0.2),
            fibre=1.1,
            fibre_teeth=16.0,
            depth=0.25,
            sizing=0.35,
            rim=0.0,
            cockle=0.3,
        ),
        "silk": PaperKind(
            tooth_px=6.0,
            sizes=(0.0, 0.6, 0.3, 0.0),
            woven=True,
            depth=0.25,
            rim=0.0,
            cockle=0.0,
        ),
    }
)


def paper_kind(name: str) -> PaperKind:
    """The kind of paper of a name.

    Raises:
        ValueError: When there is none.
    """
    found = PAPER_KINDS.get(name)
    if found is None:
        raise ValueError(f"kind is one of {', '.join(PAPER_KINDS)}, got {name!r}")
    return found


def bumps(shape: tuple[int, int], across: float, rng: np.random.Generator) -> np.ndarray:
    """Irregular bumps about `across` apart, with a mean of 0 and a spread of 1.

    White noise with what is finer and what is coarser taken out, so it has no lattice.
    """
    noise = rng.standard_normal(shape, dtype=F32)
    field = blur(noise, across * 0.24)
    field += F32(0.6) * blur(noise, across * 0.15)
    field -= blur(field, across * 0.55)
    return _unit(field)


def relief(name: str, shape: tuple[int, int], seed: int) -> np.ndarray:
    """The height of a sheet of a kind, about a mean of 0 with a spread of 1.

    The sizes and depths are chosen by eye beside scans of painted sheets, and measure no paper.

    Args:
        name: The kind.
        shape: The full-size sheet's rows and columns.
        seed: The sheet's seed.
    """
    kind = paper_kind(name)
    across = (_BROAD * kind.tooth_px, kind.tooth_px, _FINE * kind.tooth_px, _GRAIN_PX)
    field = np.zeros(shape, F32)
    for size, (share, apart) in enumerate(zip(kind.sizes, across, strict=True)):
        if share:
            field += F32(share) * bumps(shape, apart, keyed_rng(seed, "relief", name, size))
    rng = keyed_rng(seed, "relief", name, "laid")
    if kind.fibre:
        field += F32(kind.fibre) * _fibres(shape, kind.fibre_teeth * kind.tooth_px, rng)
    if kind.woven:
        field += _weave(shape, rng)
    return _unit(field)


def _unit(field: np.ndarray) -> np.ndarray:
    """A field moved to a mean of 0 and stretched to a spread of 1, in place."""
    field -= F32(field.mean(dtype=np.float64))
    field /= F32(max(float(field.std(dtype=np.float64)), 1e-6))
    return field


def _fibres(shape: tuple[int, int], length: float, rng: np.random.Generator) -> np.ndarray:
    """Long fibres at every angle, slightly bent, enough of them to cover the sheet once."""
    h, w = shape
    count = round(h * w * 0.8 / length)
    at = np.stack([rng.random(count) * w, rng.random(count) * h])
    angle, bend = rng.random(count) * math.pi, rng.normal(0.0, 0.2, count)
    step = length * rng.gamma(3.0, 1 / 3, count) / (_FIBRE_POINTS - 1)
    points = np.empty((count, _FIBRE_POINTS, 2))
    for i in range(_FIBRE_POINTS):
        points[:, i] = at.T
        at = at + np.stack([np.cos(angle), np.sin(angle)]) * step
        angle = angle + bend
    thickness = rng.integers(110, 255, count)
    image = Image.new("L", (w, h), 0)
    pen = ImageDraw.Draw(image)
    for line, value in zip(points, thickness, strict=True):
        pen.line([tuple(p) for p in line], fill=int(value), width=1)
    return _unit(blur(np.asarray(image, F32), 1.4))


def _weave(shape: tuple[int, int], rng: np.random.Generator) -> np.ndarray:
    """Threads across threads, no two of a weight, each thicker in places, and none quite straight."""
    lays = []
    for along, apart in enumerate(_THREADS_PX):
        reach, across = shape if along == 0 else shape[::-1]
        wander = bumps((reach, across), 34.0, rng) * F32(_WANDER_PX * 0.5)
        place = (np.arange(across, dtype=F32)[None, :] + wander) / F32(apart)
        count = int(across / apart) + 4
        thread = np.clip(np.floor(place).astype(np.int32) + 1, 0, count - 1)
        part = np.arange(reach, dtype=F32)[:, None] / _SLUB_PX
        knot = part.astype(np.int32)
        on = part - knot
        on = on * on * (3 - 2 * on)
        slubs = rng.standard_normal((count, int(reach / _SLUB_PX) + 2), dtype=F32)
        weight = slubs[thread, knot] * (1 - on) + slubs[thread, knot + 1] * on
        weight = F32(_SLUBBED) * weight + F32(_UNEQUAL) * rng.standard_normal(count, F32)[thread]
        # A thread is nothing at its sides, so that two of different weights meet with no step.
        lay = (1 - np.cos(place * F32(2 * math.pi))) * np.exp(weight)
        lays.append(lay if along == 0 else lay.T)
    return _unit(lays[0] + lays[1])
