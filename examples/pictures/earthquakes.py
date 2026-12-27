"""Fifty years of earthquakes, and nothing else: the plates the Earth's shell is in, drawn by what happens at their edges.

Every earthquake of magnitude 5.5 and more from 1976 to 2025 is one touch of gouache on night paper, in the place it
happened. There is no coast and no border. A dab is twice as wide for each whole magnitude, and its colour is how deep it was.
A speck on this sheet is an earthquake, so nothing is spattered for its looks.

It takes `size=`, the picture's width in pixels. Run it with `uv run python examples/pictures/earthquakes.py out/`; it writes
`out/earthquakes.png`.
"""

import dataclasses
import math
from itertools import pairwise
from pathlib import Path
from typing import Literal

import numpy as np
from painting_kit import paint_from_command

from pyntpot import atlas
from pyntpot.ink import (
    PAPERS,
    Canvas,
    Colour,
    Looseness,
    Pen,
    PigmentLayer,
    Sheet,
    WashOptions,
    composite,
    filled,
    ink_lines,
    paper_plate,
    redraw_line,
    resized,
    rgb,
    save_image,
    wash,
)
from pyntpot.letters import PENCILLED, PENNED, InkingStyle, Setting, inscribe, paragraph

type Align = Literal["start", "middle", "end"]

SIZE, HIGH = 3200, 2120
SEED = 11
TABLE = Path(__file__).parent / "data" / "atlas" / "earthquakes.npz"
NIGHT = dataclasses.replace(PAPERS["night"], paper_vignette=0.10, paper_worn=0.22)
#: Where the map is on the sheet, and the longitude down its middle: it is cut from Norway to the Cape, where fewest fall.
MAP, MIDDLE = (110.0, 70.0, 3090.0, 1560.0), 190.0
#: The bands of depth, in kilometres. A depth that is set and not measured, 10 or 33, falls in the first with the rest near it.
BANDS = ((-10, 70), (70, 300), (300, 1000))
#: The gouache of each band, in the three mixings the brush was filled with, and what share of the light it keeps out.
PAINTS = (
    ("#f8efd6", "#e3cf9e", "#bdb29f"),
    ("#f0975c", "#d2632f", "#ecb584"),
    ("#8ccfd8", "#4b97b8", "#b3e0d8"),
)
COVERS = 0.93
#: How wide half a dab of magnitude 5.5 is, in pixels, and the magnitude from which one is a drop with a rim.
LEAST, FROM, DROP = 1.5, 5.5, 7.0
CHALK = "#e9dec6"
_NIB = 3.0
#: How many coats of drops there may be, one over another.
_COATS = 9
#: How far apart two drops of one coat are at the least, in pixels.
_APART = 2


@dataclasses.dataclass(frozen=True)
class Quakes:
    """Earthquakes on the sheet: where each is, in full-size pixels, half how wide its dab is, and its band of depth."""

    at: np.ndarray
    half: np.ndarray
    band: np.ndarray

    def of(self, which: np.ndarray) -> "Quakes":
        """Some of them."""
        return Quakes(self.at[which], self.half[which], self.band[which])


def the_map() -> atlas.MapPanel:
    """The whole Earth with the Pacific in the middle, every area true."""
    return atlas.MapPanel.world(MAP, MIDDLE)


def half_width(magnitude: np.ndarray | float) -> np.ndarray:
    """Half how wide a dab is, in full-size pixels: twice as wide for each whole magnitude."""
    return LEAST * 2.0 ** (np.asarray(magnitude, np.float64) - FROM)


def read(on: atlas.MapPanel) -> Quakes:
    """Every earthquake of the table, in the order they happened."""
    with np.load(TABLE, allow_pickle=False) as held:
        lngs, lats = held["at"].astype(np.float64).T
        depth, magnitude = held["depth_km"], held["magnitude"]
    band = np.searchsorted([start for start, _ in BANDS[1:]], depth, side="right")
    return Quakes(on.at(lngs, lats), half_width(magnitude), band)


def _by_reach(quakes: Quakes) -> np.ndarray:
    """An order in which a hand gets round them: a patch of the sheet at a time, so that the paint thins by patches."""
    column, row = (quakes.at // 150).astype(int).T
    return np.lexsort((quakes.at[:, 0], np.where(column % 2, -row, row), column))


def dabbed(quakes: Quakes, sheet: Sheet, seed: int) -> list[PigmentLayer]:
    """The small ones, each a touch of the brush: a short stroke, leaning as the hand leans there, in one of three mixings."""
    rng = np.random.default_rng(seed)
    quakes = quakes.of(_by_reach(quakes))
    mixing = rng.integers(0, 3, len(quakes.half))
    pen = dataclasses.replace(
        Pen.pointed(_NIB), dip_px=260, drain=0.35, vary=0.12, swell=0.05, skip=0.0
    )
    layers: list[PigmentLayer] = []
    for band, paints in enumerate(PAINTS):
        for n, paint in enumerate(paints):
            these = quakes.of((quakes.band == band) & (mixing == n))
            lean = 0.7 + 0.5 * np.sin(these.at[:, 0] / 310) + rng.normal(0, 0.35, len(these.half))
            reach = 0.32 * these.half * rng.uniform(0.2, 1.0, len(these.half))
            along = reach[:, None] * np.stack([np.cos(lean), np.sin(lean)], 1)
            strokes = [
                np.stack([at - by, at + by]) * sheet.scale
                for at, by in zip(these.at, along, strict=True)
            ]
            widths = [
                np.full(2, 1.84 * half / _NIB)
                for half in these.half * rng.uniform(0.94, 1.06, len(these.half))
            ]
            laid = ink_lines(strokes, pen, sheet, seed=seed + 10 * band + n, widths=widths)
            layers.append((0.94 * laid, rgb(paint), COVERS))
    return layers


def _drop(at: np.ndarray, half: float, rng: np.random.Generator) -> np.ndarray:
    """The edge of a drop: nearly round, longer one way, and never the same twice."""
    t = np.linspace(0, math.tau, 40, endpoint=False)
    out = np.ones_like(t)
    for n in range(2, 6):
        out += rng.normal(0, 0.10 / n) * np.cos(n * t + rng.uniform(0, math.tau))
    return at + half * out[:, None] * np.stack([np.cos(t), np.sin(t)], 1)


def _coats(quakes: Quakes) -> np.ndarray:
    """Which coat each drop is laid in: the first where it touches none that is there already, so that each dries with a rim of its own."""
    coat = np.zeros(len(quakes.half), int)
    for n in range(1, len(coat)):
        gap = np.hypot(*(quakes.at[:n] - quakes.at[n]).T) - quakes.half[:n] - quakes.half[n]
        taken = set(coat[:n][gap < _APART].tolist())
        coat[n] = next(c for c in range(n + 1) if c not in taken)
    return np.minimum(coat, _COATS - 1)


def dropped(quakes: Quakes, sheet: Sheet, seed: int) -> list[PigmentLayer]:
    """The great ones, each a drop of thin paint that dried with a rim, so that what is over it and under it shows."""
    rng = np.random.default_rng(seed)
    how = WashOptions(rim_px=3.0, gran=0.25, uneven=0.4, tooth=0.25, wobble=0.6, dry=0.8)
    quakes = quakes.of(np.argsort(-quakes.half, kind="stable"))
    layers: list[PigmentLayer] = []
    for band, paints in enumerate(PAINTS):
        these = quakes.of(quakes.band == band)
        coat = _coats(these)
        for n in np.unique(coat):
            some = these.of(coat == n)
            drops = [
                _drop(at, half, rng) * sheet.scale
                for at, half in zip(some.at, some.half, strict=True)
            ]
            cover = filled(drops, w=sheet.w, h=sheet.h)
            laid = wash(cover, sheet, body=0.13, pool=0.50, options=how)
            layers.append((laid, rgb(paints[n % 2]), COVERS))
    return layers


def _wavering(
    start: tuple[float, float], stop: tuple[float, float], rng: np.random.Generator
) -> np.ndarray:
    """A side of the ground, as a wide brush leaves one: nearly straight, and nowhere quite."""
    share = np.linspace(0, 1, 120)
    sway = np.zeros_like(share)
    for n in range(1, 9):
        size, turn = rng.normal(0, 4.5 / n), rng.uniform(0, math.tau)
        sway += size * np.sin(1.7 * math.pi * n * share + turn)
    along = np.subtract(stop, start)
    aside = np.array([-along[1], along[0]]) / math.dist(start, stop)
    return np.add(start, share[:, None] * along) + sway[:, None] * aside


def ground(sheet: Sheet) -> list[PigmentLayer]:
    """One coat of night over the paper, stopping short of its edges: thinner here than there, with a breath of the brush in it."""
    rng = np.random.default_rng(SEED)
    left, top, right, bottom = 44, 40, SIZE - 48, HIGH - 46
    corners = ((left, top), (right, top), (right, bottom), (left, bottom), (left, top))
    edge = np.concatenate([_wavering(a, b, rng) for a, b in pairwise(corners)])
    hairs = resized(rng.normal(0, 1, (HIGH // 7, 5)).astype(np.float32), w=sheet.w, h=sheet.h)
    clouds = resized(rng.normal(0, 1, (5, 7)).astype(np.float32), w=sheet.w, h=sheet.h)
    body = np.clip(0.24 + 0.018 * hairs + 0.055 * clouds, 0.08, 1)
    how = WashOptions(rim_px=7.0, gran=0.35, uneven=0.5, tooth=0.45, wobble=3.0, dry=3.0)
    cover = filled([edge * sheet.scale], w=sheet.w, h=sheet.h)
    return [(wash(cover, sheet, body=body, pool=0.10, options=how), rgb("#10131f"), 0.1)]


def key() -> tuple[Quakes, list[Setting]]:
    """The key: a few dabs of each depth with its name, and one of each of four sizes. It is under the map and off it."""
    rng = np.random.default_rng(3)
    dabs: list[tuple[float, float, float, int]] = []
    words = []
    for band, text in enumerate(("less than 70 km down", "70 to 300 km", "300 km and deeper")):
        y = 1732 + 64 * band
        dabs += [
            (x + rng.normal(0, 5), y - 11 + rng.normal(0, 7), rng.uniform(5.8, 6.7), band)
            for x in np.linspace(2010, 2110, 7)
        ]
        words.append(_noted(text, 33, (2150, y)))
    for magnitude, x in ((5.5, 2690), (6.5, 2785), (7.5, 2885), (8.5, 3000)):
        more = ((-13, 6), (12, 9)) if magnitude == FROM else ()  # one alone is too small to find
        dabs += [(x + a, 1735 + b, magnitude, 0) for a, b in ((0, -6 if more else 0), *more)]
        words.append(_noted(f"{magnitude}", 33, (x, 1808), align="middle"))
    words.append(_noted("magnitude", 33, (2845, 1862), align="middle"))
    x, y, magnitude, band = np.array(dabs).T
    return Quakes(np.stack([x, y], 1), half_width(magnitude), band.astype(int)), words


def _noted(text: str, size: float, at: tuple[float, float], *, align: Align = "start") -> Setting:
    """A note in a plain round hand."""
    return Setting(
        text, size, anchor=at, face="notebook-cursive", align=align, word_space=0.16, ink=CHALK
    )


STORY = (
    "Every earthquake of magnitude 5.5 and more from 1976 to 2025 is here, 23,557 of them, and nothing else is: no coast and no "
    "border. Most fall where the plates of the Earth\u2019s shell meet, and so they draw them."
)
CAVEAT = (
    "More than a third are put at exactly 10 or 33 km down, which is often a set figure and not a measured one. "
    "All of those are among the pale."
)
CREDIT = "Earthquakes: U.S. Geological Survey. Painted in 2026."


def words() -> list[Setting]:
    """The title, the story and the credit."""
    return [
        Setting(
            "Fifty Years of Earthquakes", 124, anchor=(170, 1742), face="copperplate", ink=CHALK
        ),
        *paragraph(_noted(STORY, 34, (182, 1838)), 1560, leading=1.5),
        *paragraph(_noted(CAVEAT, 28, (2000, 1950)), 1060, leading=1.5),
        Setting(CREDIT, 24, anchor=(182, 2036), face="engraver-italic", ink=CHALK),
    ]


def names(on: atlas.MapPanel) -> list[Setting]:
    """Three names, for a reader to find the rest by."""
    said: tuple[tuple[str, tuple[float, float], Align], ...] = (
        ("Japan", (150.0, 35.0), "start"),
        ("the Andes", (-82.0, -24.0), "end"),
        ("Iceland", (-26.0, 66.5), "end"),
    )
    return [_noted(text, 34, tuple(on.at(*place)[0]), align=align) for text, place, align in said]


def _scaled(word: Setting, k: float) -> Setting:
    """A setting in full-size pixels as render pixels."""
    x, y = word.anchor or (0.0, 0.0)
    return dataclasses.replace(word, size=word.size * k, anchor=(x * k, y * k))


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the earthquakes into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `earthquakes.png`.
    """
    k = size / SIZE
    sheet = Sheet(w=size, h=round(HIGH * k), gran_px=4.0, seed=SEED, kind="cold", scale=k, damp=0.0)
    on = the_map()
    page = paper_plate(sheet, Canvas.pixels(w=sheet.w, h=sheet.h), NIGHT)
    rim = redraw_line(
        on.rim, Looseness(sway_px=1.2, sway_cell_px=240, pull_px=900, pull_gap_px=30), seed=SEED
    )
    pencil = dataclasses.replace(Pen.pencil(2.1), ink=0.62)
    page = composite(ground(sheet), page, NIGHT)
    page += (rgb("#828b9e") - page) * ink_lines(
        [line * k for line in rim], pencil, sheet, seed=SEED
    )[..., None]
    shown, (keyed, key_words) = read(on), key()
    for quakes in (shown, keyed):
        great = quakes.half >= half_width(DROP)
        page = composite(dropped(quakes.of(great), sheet, SEED), page, NIGHT)
        page = composite(dabbed(quakes.of(~great), sheet, SEED), page, NIGHT)
    ink: InkingStyle = dataclasses.replace(
        PENNED, ink=Colour(CHALK), wander=0.6, fade=0.3, grain=0.25
    )
    chalk = dataclasses.replace(PENCILLED, ink=Colour("#aab0bb"))
    page = inscribe(
        page, [_scaled(word, k) for word in [*words(), *key_words]], sheet, ink, seed=SEED
    )
    page = inscribe(
        page,
        [dataclasses.replace(_scaled(word, k), ink="#aab0bb") for word in names(on)],
        sheet,
        chalk,
        seed=SEED,
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "earthquakes.png"
    save_image(np.clip(page, 0, 1), path, seed=SEED)
    return path


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
