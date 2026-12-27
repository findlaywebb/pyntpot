"""The temperature of central England as dabs of paint, one for each year from 1659 to 2025.

A colourman's sample sheet: rows of twenty-five dabs, each pulled once from a loaded brush, from blue for a cold year
through ochre to red for a warm one. All of them are laid wet on one sheet and left to run and dry together with
`WetWash`, so no two are alike. The strip along the foot is mixed the same way, half a degree at a time, and is the key. The
rest is pencil: the rules, the years, and what the painter noticed.

The temperatures are in `data/history/cet.npz`; `data-by-hand.toml` says where they are from. It takes `size=`, the picture's
width in pixels. Run it with `uv run python examples/pictures/colour_for_every_year.py out/`; it writes
`out/colour-for-every-year.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from data_by_hand_kit import Plate, noise
from history_kit import inked, slow
from painting_kit import paint_from_command

from pyntpot.ink import (
    Canvas,
    Colour,
    PaperStyle,
    Pen,
    Sheet,
    WetWash,
    composite,
    filled,
    paper_plate,
    ramp,
    ruled,
)
from pyntpot.letters import PENCILLED, Setting

SIZE, HIGH = 3000, 2600
SEED = 1659
DATA = Path(__file__).parent / "data" / "history" / "cet.npz"
GRAPHITE = "#4a4744"
#: The year the first row begins with, how many dabs a row has, and how many rows there are.
FIRST, ACROSS, DOWN = 1650, 25, 16
#: Where the first dab's middle is, how far apart they are across and down, and half a dab.
START, PITCH, HALF = np.array([330.0, 400.0]), np.array([101.0, 116.0]), np.array([42.0, 47.0])
#: The key: its temperatures, in degrees, and where its first dab is.
KEY, KEY_AT, KEY_PITCH = np.arange(7.0, 11.6, 0.5), np.array([734.0, 2394.0]), 202.0
#: What is mixed at each temperature: how much of each pigment.
AT = (6.8, 7.8, 8.6, 9.1, 9.5, 10.0, 10.6, 11.3)
MIXED = {
    "ultramarine": (0.62, 0.42, 0.17, 0.03, 0.0, 0.0, 0.0, 0.0),
    "cerulean": (0.24, 0.26, 0.20, 0.07, 0.0, 0.0, 0.0, 0.0),
    "yellow_ochre": (0.0, 0.0, 0.03, 0.17, 0.30, 0.34, 0.24, 0.10),
    "quinacridone_rose": (0.0, 0.0, 0.0, 0.0, 0.02, 0.10, 0.30, 0.52),
    "burnt_sienna": (0.0, 0.0, 0.0, 0.0, 0.0, 0.10, 0.22, 0.34),
}


@dataclasses.dataclass(frozen=True)
class Dab:
    """A dab: where its middle is, the temperature it stands for, and its outline."""

    at: np.ndarray
    warmth: float
    ring: np.ndarray


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint it."""
    held = np.load(DATA)
    known = ~np.isnan(held["annual"])
    years = dict(zip(held["year"][known].tolist(), held["annual"][known].tolist(), strict=True))
    plate = _paper(size / SIZE)
    plate = _ruled(plate)
    rng = np.random.default_rng(SEED)
    dabs = [_dab(rng, place(year), warmth) for year, warmth in years.items()]
    dabs += [
        _dab(rng, KEY_AT + np.array([KEY_PITCH * n, 0]), warmth) for n, warmth in enumerate(KEY)
    ]
    plate = _painted(plate, dabs, rng)
    plate = _noted(plate, years)
    plate = plate.age(seed=SEED, toned=0.55)
    return plate.write(out_dir / "colour-for-every-year.png")


def place(year: int) -> np.ndarray:
    """The middle of a year's dab."""
    return START + PITCH * ((year - FIRST) % ACROSS, (year - FIRST) // ACROSS)


def _paper(scale: float) -> Plate:
    """A sheet of cold pressed watercolour paper."""
    style = PaperStyle(
        paper_hex=Colour("#f2ebdb"),
        paper_worn=0.0,
        paper_vignette=0.0,
        paper_foxing=0.0,
    )
    w, h = round(SIZE * scale), round(HIGH * scale)
    sheet = Sheet(w=w, h=h, gran_px=3.0, seed=SEED, scale=scale, kind="cold")
    paper = paper_plate(sheet, Canvas.pixels(w=w, h=h), style)
    return Plate(sheet, style, paper, paper)


def _dab(rng: np.random.Generator, middle: np.ndarray, warmth: float) -> Dab:
    """One pull of a flat brush, downwards: squarish, never square, and a little lower at one corner."""
    n = 72
    turn = np.linspace(0, 2 * np.pi, n, endpoint=False)
    square = rng.uniform(0.36, 0.62, 2)
    round_it = np.stack([np.cos(turn), np.sin(turn)], 1)
    shape = np.sign(round_it) * np.abs(round_it) ** square
    half = HALF * (1 + rng.normal(0, 0.055, 2))
    shape *= half
    shape[:, 0] *= 1 + rng.normal(0, 0.06) * shape[:, 1] / half[1]
    shape[:, 0] += rng.normal(0, 0.07) * shape[:, 1]
    shape[:, 1] += rng.normal(0, 0.10) * shape[:, 0]
    wave = slow(rng, n + 1, 7) + 0.5 * slow(rng, n + 1, 3)
    wave -= np.linspace(0, wave[-1] - wave[0], n + 1)
    shape *= 1 + 0.045 * wave[:n, None]
    return Dab(middle, warmth, middle + rng.normal(0, 3.4, 2) + shape)


def mixture(warmth: float) -> dict[str, float]:
    """How much of each pigment a temperature is mixed from."""
    return {name: float(np.interp(warmth, AT, amounts)) for name, amounts in MIXED.items()}


def _painted(plate: Plate, dabs: list[Dab], rng: np.random.Generator) -> Plate:
    """The plate with every dab laid wet, dropped into here and there, and left to dry on a sloping board."""
    k, (h, w) = plate.sheet.scale, plate.shape
    wash = WetWash(plate.sheet, tilt=(0.02, 0.17), seed=SEED)
    cover = np.zeros((h, w), np.float32)
    amounts = {name: np.zeros((h, w), np.float32) for name in MIXED}
    dryness = np.zeros((h, w), np.float32)
    drops = np.zeros((h, w), np.float32)
    charged = {name: np.zeros((h, w), np.float32) for name in MIXED}
    hairs = noise((h, w), (46 * k, 2.6 * k), 5)
    for dab in dabs:
        low = np.floor((dab.ring.min(0) - 4) * k).astype(int)
        high = np.ceil((dab.ring.max(0) + 4) * k).astype(int)
        part = np.s_[low[1] : high[1], low[0] : high[0]]
        inside = filled([dab.ring * k - low], w=high[0] - low[0], h=high[1] - low[1])
        y, x = np.mgrid[low[1] : high[1], low[0] : high[0]].astype(np.float32) / k
        down = (y - dab.at[1]) / HALF[1]
        load = 1 + rng.normal(0, 0.04) - 0.10 * down
        cover[part] = np.maximum(cover[part], inside)
        for name, amount in mixture(dab.warmth).items():
            amounts[name][part] += inside * load * amount
        if rng.random() < 0.24:  # noqa: PLR2004 - about one brush in four was nearly out
            dryness[part] += (
                0.75 * ramp(down + 1.6 * (hairs[part] - 0.5), rng.uniform(0.1, 0.6), 1.3) * inside
            )
        spot = dab.at + HALF * rng.uniform(-0.65, 0.65, 2)
        near = np.hypot(x - spot[0], (y - spot[1]) * rng.uniform(0.7, 1.3))
        drop = np.clip(1.4 - near / rng.uniform(5, 13), 0, 1) * inside
        chance = rng.random()
        if chance < 0.20:  # noqa: PLR2004 - a drop of clean water
            drops[part] += 0.55 * drop
        elif chance < 0.62:  # noqa: PLR2004 - or of more paint
            drops[part] += 0.35 * drop
            for name, amount in mixture(dab.warmth).items():
                charged[name][part] += drop * amount * 0.55
    wash.fill(
        cover,
        {name: np.where(cover > 0, a, 0) for name, a in amounts.items()},
        dryness=np.clip(dryness, 0, 0.9),
    )
    wash.wait(0.42)
    wash.lay(water=drops, pigments={name: np.where(drops > 0, a, 0) for name, a in charged.items()})
    image = composite(wash.dry(), plate.image, plate.style)
    return dataclasses.replace(plate, image=image.astype(np.float32))


def _ruled(plate: Plate) -> Plate:
    """The plate with the painter's pencil guides, drawn first: a line under each row, and one at every fifth year."""
    left, top = START - PITCH / 2
    right, foot = START + PITCH * (ACROSS - 0.5, DOWN - 0.5)
    rng = np.random.default_rng(4)
    rows = [
        [(left - rng.uniform(4, 44), y), (right + rng.uniform(-30, 34), y + rng.normal(0, 2.5))]
        for y in top + PITCH[1] * np.arange(DOWN + 1)
    ]
    fifths = [
        [(x, top - rng.uniform(6, 34)), (x + rng.normal(0, 2.5), foot + rng.uniform(-8, 30))]
        for x in left + PITCH[0] * np.arange(0, ACROSS + 1, 5)
    ]
    pen = dataclasses.replace(Pen.pencil(2.2), ink=0.22)
    return plate.cover(inked(plate, [(ruled(rows + fifths, seed=4), 1.0)], pen, seed=4), GRAPHITE)


def _noted(plate: Plate, years: dict[int, float]) -> Plate:
    """The plate with everything written on it in pencil."""
    coldest, warmest = min(years, key=years.__getitem__), max(years, key=years.__getitem__)
    hand = Setting("", 34, anchor=(0, 0), face="notebook-cursive", align="middle")
    left = START[0] - PITCH[0] / 2

    def write(text: str, x: float, y: float, size: float = 27, align: str = "start") -> Setting:
        return dataclasses.replace(hand, text=text, anchor=(x, y), size=size, align=align)

    words = [write("Central England: a colour for every year", left, 168, 62)]
    words.append(
        write(
            "one dab for the mean temperature of each year, 1659 to 2025",
            left + 6,
            246,
            33,
        )
    )
    for row in range(DOWN):
        words.append(
            write(str(FIRST + ACROSS * row), left - 38, START[1] + PITCH[1] * row + 12, 34, "end")
        )
    for column in range(0, ACROSS, 5):
        words.append(
            write(
                str(column),
                START[0] + PITCH[0] * column,
                START[1] - 78,
                30,
                "middle",
            )
        )
    first = place(min(years))
    words.append(write("the record begins in 1659", START[0] - 20, first[1] + 10, 33))
    last = place(max(years))
    words.append(
        write(
            f"{warmest}, the warmest so far: {years[warmest]:.1f}°", last[0] + 78, last[1] - 4, 34
        )
    )
    words.append(
        write("the rest of the row is left for what comes", last[0] + 78, last[1] + 40, 27)
    )
    for n, warmth in enumerate(KEY):
        words.append(
            write(f"{warmth:.1f}°", KEY_AT[0] + KEY_PITCH * n, KEY_AT[1] + 106, 32, "middle")
        )
    words += [
        write("the key", left, KEY_AT[1] + 2, 36),
        write("half a degree at a time", left, KEY_AT[1] + 42, 25),
        write("ultramarine, cerulean", KEY_AT[0] - 30, KEY_AT[1] - 76, 27),
        write("ochre", KEY_AT[0] + KEY_PITCH * 4.6, KEY_AT[1] - 76, 27),
        write("rose, burnt sienna", KEY_AT[0] + KEY_PITCH * 7.2, KEY_AT[1] - 76, 27),
    ]
    at = place(coldest)
    x = START[0] + PITCH[0] * (ACROSS - 0.5) + 26
    words += [
        write(f"{coldest},", x, at[1] - 16, 32),
        write("coldest:", x, at[1] + 20, 28),
        write(f"{years[coldest]:.1f}°", x, at[1] + 56, 32),
    ]
    plate = plate.letter(words, dataclasses.replace(PENCILLED, ink=GRAPHITE), seed=8)
    return plate.cover(_rings(plate, [coldest, warmest]), GRAPHITE)


def _rings(plate: Plate, years: list[int]) -> np.ndarray:
    """A loose pencil ring about each of some years, gone round once and a bit."""
    rng = np.random.default_rng(12)
    lines = []
    for year in years:
        turn = np.linspace(-0.6, 2 * np.pi + rng.uniform(0.1, 0.7), 90)
        reach = np.array([57.0, 63.0]) * (
            1 + 0.05 * slow(rng, 90, 22)[:, None] + np.linspace(-0.03, 0.05, 90)[:, None]
        )
        lines.append(place(year) + reach * np.stack([np.cos(turn), np.sin(turn)], 1))
    return inked(plate, [(lines, 1.0)], dataclasses.replace(Pen.pencil(2.6), ink=0.8), seed=12)


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
