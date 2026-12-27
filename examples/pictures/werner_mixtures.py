"""How each of Werner's colours is mixed again: at most three paints, and how strong each is, to match a swatch.

Syme's painter laid out 110 colours in 1821, and `data/nature/werner.json` holds what each looks like now in one scanned
copy. `swatches` takes that copy's Snow White for white, which takes the browning out of the rest, and `mixtures` finds
the paints. It tries every three of the box at a few strengths, on the same `composite`
that paints the picture, and then works the best of them closer. So a match is a mixture that can be painted, and where the
box cannot reach a colour the nearest is taken.

It is a helper for `werner_colours.py`, not a picture. It paints nothing.
"""

import dataclasses
import itertools
import json
from pathlib import Path

import numpy as np
from nature_kit import paint

from pyntpot.ink import PaperStyle, composite

#: The box of paints, from the ones laid first to the ones laid last. The last two are not in the library: a clear yellow and
#: a crimson lake, which Syme's day had as gamboge and carmine.
BOX = (
    "titanium_white",
    "naples_yellow",
    "blue_verditer",
    "potters_pink",
    "malachite",
    "cinnabar",
    "oil_soot",
    "yellow_ochre",
    "raw_sienna",
    "burnt_sienna",
    "cerulean",
    "ultramarine",
    "indigo",
    "sap_green",
    "perylene_maroon",
    "#f0c22e",
    "#c0274a",
)
#: What Snow White, the first of them, is painted as: a white laid thick.
WHITE = np.array([0.950, 0.950, 0.930])
#: The strengths first tried, and how far each is moved when the best is worked closer.
_FIRST = (0.0, 0.10, 0.22, 0.38, 0.58, 0.80, 1.0)
_MOVES = (0.12, 0.05, 0.02)
#: The least paint a swatch is laid with: a white has to be painted too.
_THINNEST = 0.45
#: How much a difference of lightness counts against one of hue: a pale tint a shade too dark still reads as itself.
_LIGHTNESS = 0.75

type Mixture = dict[str, float]


@dataclasses.dataclass(frozen=True, eq=False)
class Swatch:
    """One of the 110: its number, its name and the colour it should come to, each part from 0 to 1."""

    no: int
    name: str
    colour: np.ndarray


def swatches(data: Path) -> list[Swatch]:
    """The 110 colours as the scan has them, all balanced so that his Snow White is `WHITE`."""
    rows = json.loads(data.read_text(encoding="utf-8"))
    found = np.array([row["rgb"] for row in rows], float)
    seen = np.clip(found / found[0] * WHITE, 0.03, 0.97)
    return [Swatch(row["no"], row["name"], one) for row, one in zip(rows, seen, strict=True)]


def _seen(colour: np.ndarray) -> np.ndarray:
    """A colour as lightness and two hues, all of one weight to the eye, near enough."""
    red, green, blue = np.moveaxis(np.clip(colour, 0, 1) ** 0.9, -1, 0)
    light = 0.30 * red + 0.59 * green + 0.11 * blue
    return np.stack([light * _LIGHTNESS, 1.5 * (red - green), blue - light], -1)


def _laid(
    paints: tuple[str, ...], strengths: np.ndarray, style: PaperStyle, paper: np.ndarray
) -> np.ndarray:
    """What these paints come to on the paper at each row of strengths, `(n, 3)`."""
    layers = [paint(strengths[None, :, k], name) for k, name in enumerate(paints)]
    return composite(layers, np.broadcast_to(paper, (1, len(strengths), 3)), style)[0]


def mixtures(
    wanted: list[Swatch], style: PaperStyle, paper: np.ndarray
) -> list[tuple[Mixture, np.ndarray]]:
    """For each swatch, the paints and strengths nearest to it, and the colour they come to."""
    grid = np.array(list(itertools.product(_FIRST, repeat=3)), np.float32)
    grid = grid[grid.sum(1) > _THINNEST]
    aims = _seen(np.stack([one.colour for one in wanted]))
    best = np.full(len(wanted), np.inf)
    found: list[tuple[tuple[str, ...], np.ndarray]] = [((), grid[0])] * len(wanted)
    for paints in itertools.combinations(BOX, 3):
        seen = _seen(_laid(paints, grid, style, paper))
        off = np.linalg.norm(aims[:, None] - seen[None], axis=-1) + 0.004 * (grid > 0).sum(1)
        at = off.argmin(1)
        for n in np.flatnonzero(off.min(1) < best):
            best[n], found[n] = off[n, at[n]], (paints, grid[at[n]])
    return [_closer(aim, *one, style, paper) for aim, one in zip(aims, found, strict=True)]


def _closer(
    aim: np.ndarray,
    paints: tuple[str, ...],
    strengths: np.ndarray,
    style: PaperStyle,
    paper: np.ndarray,
) -> tuple[Mixture, np.ndarray]:
    """The same paints with their strengths moved a little and a little less, and what they come to."""
    steps = np.array(list(itertools.product((-1, 0, 1), repeat=3)), np.float32)
    for by in _MOVES:
        for _ in range(3):
            tried = np.clip(strengths + steps * by * (strengths > 0), 0, 1).astype(np.float32)
            seen = _seen(_laid(paints, tried, style, paper))
            strengths = tried[np.linalg.norm(seen - aim, axis=-1).argmin()]
    mix = {name: float(s) for name, s in zip(paints, strengths, strict=True) if s > 0}
    return mix, _laid(paints, strengths[None], style, paper)[0]
