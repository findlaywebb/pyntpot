"""Carbon dioxide in every country's electricity in 2024, in the manner of Francis Walker's Statistical Atlas of 1874.

Three stones: black for the map, a pale tint for the countries, and a dark one whose ruled lines deepen it step by step. Europe is
drawn again at three times the scale, and the key is a scale of grams with countries along it.

The figures are in `data/world/electricity.npz`; `atlas.toml` says where they are from. It takes `size=`, the picture's width in
pixels. Run it with `uv run python examples/pictures/carbon_in_electricity.py out/`; it writes `out/carbon-in-electricity.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from carbon_words import GramScale, at_sea, beside, foot_of, named, seas, title
from data_by_hand_kit import Folds, Plate
from painting_kit import paint_from_command
from statistical_map_kit import (
    Ruling,
    cut_out,
    ground,
    round_words,
    ruled_tint,
    sea_tint,
    shore_lines,
)

from pyntpot import atlas, charts
from pyntpot.atlas import MapPanel
from pyntpot.ink import Looseness, Pen, box_lines, filled, rgb

W, H = 2800, 2060
SEED = 1874
DATA = Path(__file__).parent / "data" / "world" / "electricity.npz"
YEAR = 2024

FRAME = (84.0, 84.0, W - 84.0, H - 104.0)
WORLD = MapPanel.between(
    (104.0, 112.0, W - 104.0, 1212.0),
    lngs=(-169, 191),
    lats=(-58, 90),
    projection=atlas.EqualEarth(11),
    disputed={"Somaliland": "Somalia"},  # as Ember's figures count it
)
EUROPE = MapPanel.between((1000.0, 1120.0, 1880.0, 1930.0), lngs=(-13.5, 37), lats=(36, 66))
#: Where one step ends and the next begins, in grams, and how each is printed.
STEPS = (100, 250, 400, 550, 700)
RULED = (
    Ruling(0.14),
    Ruling(0.21, along=0.055),
    Ruling(0.30, along=0.14),
    Ruling(0.36, along=0.14, over=0.08),
    Ruling(0.45, along=0.24, over=0.17),
    Ruling(0.54, along=0.32, over=0.28),
)
#: The stones in colour: the countries' flat tint, the rules over it, and the sea.
FLAT, RULES, SEA = "#b9776a", "#4d2d3a", "#7596a0"
SCALE = GramScale((2170.0, 1880.0), STEPS)

MANNER = dataclasses.replace(
    charts.LITHOGRAPH,
    pens=charts.Pens(
        hair=dataclasses.replace(Pen.ruling(1.15), skip=0.1, dip_px=0.0, ink=0.8),
        fine=dataclasses.replace(Pen.ruling(1.5), skip=0.06, dip_px=0.0),
        outline=dataclasses.replace(Pen.ruling(2.0), skip=0.06, dip_px=0.0),
        heavy=dataclasses.replace(Pen.ruling(5.5), skip=0.05, dip_px=0.0),
    ),
    hand=Looseness(sway_px=0.35, sway_cell_px=60, tremor_px=0.2, tremor_cell_px=9),
    type_px=25.0,
    damp=0.15,
)


def figures() -> tuple[dict[str, float], float]:
    """The grams of carbon dioxide to a kilowatt-hour that each country made in the year, by its code, and the whole world's."""
    held = np.load(DATA)
    year = held["year"].tolist().index(YEAR)
    grams, made = held["grams"][:, year].astype(float), held["total"][:, year].astype(float)
    known = np.isfinite(grams) & np.isfinite(made)
    whole = float((grams * made)[known].sum() / made[known].sum())
    return dict(zip(held["iso3"].tolist(), grams.tolist(), strict=True)), whole


def drawn_map(
    shaded: atlas.Shaded, grams: dict[str, float], every: float
) -> list[charts.ChartPart]:
    """One map in black: its sea, its coasts and borders, its degrees, its names, and lines where there is no figure."""
    on = shaded.on
    sea = []
    for n, lines in enumerate(shore_lines(on, (W, H))):
        pen = dataclasses.replace(Pen.ruling(1.15), skip=0.1, dip_px=0.0, ink=0.92 - 0.06 * n)
        sea.append(charts.Inked(lines, pen, "exact", gives_way=True))
    return [
        charts.Drawn(lines=sea),
        charts.Drawn(lines=shaded.drawn(MANNER).lines),
        atlas.Land(on, coast="outline", borders="fine"),
        atlas.Graticule(on, every=every),
        named(shaded, grams, MANNER),
    ]


def main(out_dir: Path, size: int = W) -> Path:
    """Print the sheet into `out_dir`, `size` pixels wide, and return the picture's path."""
    grams, whole = figures()
    world, europe = (
        atlas.Shaded(on, list(grams), list(grams.values()), STEPS, may_leave_out=True)
        for on in (WORLD, EUROPE)
    )
    border = [
        charts.Inked(box_lines(FRAME), "heavy"),
        charts.Inked(box_lines(FRAME, -11.0), "fine"),
    ]
    parts = [
        charts.Drawn(lines=border, words=[*seas(WORLD), *foot_of((W, H))]),
        *(cut_out(part, EUROPE.box, MANNER) for part in drawn_map(world, grams, 20)),
        *drawn_map(europe, grams, 10),
        beside(EUROPE, grams),
        at_sea(WORLD, grams),
        title((535.0, 1296.0), 800.0),
        SCALE.drawn(grams, whole),
    ]
    layers = charts.chart_layers(
        charts.Chart((W, H), parts, manner=MANNER), scale=size / W, seed=SEED
    )
    sheet = layers.sheet
    *samples, _ = SCALE.boxes()
    bare = 1 - round_words(np.max([density for density, _ in layers.words], axis=0), sheet)
    dry = [ground(on, sheet) for on in (WORLD, EUROPE)]
    for n, how in enumerate(RULED):
        cover = [
            each.on.mask(each.groups[n], sheet) * land
            for each, land in zip((world, europe), dry, strict=True)
        ]
        cover.append(filled([samples[n] * sheet.scale], w=sheet.w, h=sheet.h))
        flat, rules = ruled_tint(np.max(cover, axis=0), how, sheet, seed=SEED + n)
        layers.colour += [
            (flat * (0.5 + 0.5 * bare), rgb(FLAT), 0.6),
            (rules * bare, rgb(RULES), 0.6),
        ]
    sea = sea_tint((WORLD, EUROPE), sheet, seed=SEED)
    layers.colour.append((sea * (0.35 + 0.65 * bare), rgb(SEA), 0.7))
    plate = Plate(sheet, layers.style, layers.composited(), layers.paper)
    plate = plate.age(seed=SEED, toned=0.5, folds=Folds(across=(0.5,)))
    return plate.write(out_dir / "carbon-in-electricity.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", W)
