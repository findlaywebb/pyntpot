"""The world's people as a circle for each country, in 1950 and in 2025, in the manner of William Playfair's Statistical Breviary.

Each circle has the area of a country's people and stands as near its place on the map as the others let it. A darker circle in it
has the area of its people in 1950.

The figures are in `data/world/people-by-country.npz`; `atlas.toml` says where they are from. It takes `size=`, the picture's
width in pixels. Run it with `uv run python examples/pictures/people_in_circles.py out/`; it writes `out/people-in-circles.png`.
"""

import dataclasses
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from circle_words import Circle, foot_of, lettered, title, told
from data_by_hand_kit import Plate
from painting_kit import paint_from_command

from pyntpot import atlas, charts
from pyntpot.ink import Box
from pyntpot.letters import Setting

W, H = 2800, 1760
SEED = 1801
DATA = Path(__file__).parent / "data" / "world" / "people-by-country.npz"
BEFORE, NOW = 1950, 2025
#: No circle is drawn for fewer people than this.
FEWEST = 500_000
#: How large the circle of this many people is.
MOST, RADIUS_PX = 1.5e9, 232.0

MAP = atlas.MapPanel.between(
    (130.0, 130.0, W - 130.0, H - 170.0),
    lngs=(-128, 181),
    lats=(-48, 66),
    projection=atlas.EqualEarth(11),
)
TITLE_BOX = (590.0, 130.0, 1050.0, 600.0)
#: What the title fills of its box: its two rows of script are wider than those under them.
TITLE_ROWS = ((590.0, 130.0, 1050.0, 350.0), (650.0, 350.0, 990.0, 600.0))
KEY_BOX = (850.0, 1210.0, 1270.0, 1620.0)
TOLD_BOX = (1600.0, 1200.0, 2180.0, 1620.0)

#: The stain of each part of the world.
STAINS = {
    "Africa": "#dda23a",
    "Asia": "#c65f62",
    "Europe": "#4d86a3",
    "North America": "#6b9a62",
    "South America": "#6b9a62",
    "Oceania": "#8a6a9c",
}
SHORT = {
    "United Kingdom": "Britain",
    "Democratic Republic of the Congo": "D.R. Congo",
    "Republic of the Congo": "Congo",
    "Central African Republic": "Central Africa",
}
MANNER = dataclasses.replace(charts.COPPER_ENGRAVING, type_px=25.0)


def circles() -> tuple[list[Circle], list[str]]:
    """The circles, moved clear of one another, and the stain of each."""
    held = np.load(DATA)
    years = held["year"].tolist()
    before, now = (held["people"][:, years.index(year)].astype(float) for year in (BEFORE, NOW))
    known = atlas.countries()
    codes = held["iso3"].tolist()
    rows = [n for n, code in enumerate(codes) if code in known and now[n] >= FEWEST]
    discs = atlas.Discs(
        MAP, [codes[n] for n in rows], now[rows], most=MOST, radius_px=RADIUS_PX, apart=True
    )
    stain = {each.code: colour for part, colour in STAINS.items() for each in atlas.countries(part)}
    out = []
    for n, middle, radius in zip(rows, discs.centres, discs.radii, strict=True):
        name = known[codes[n]].name
        out.append(
            Circle(
                SHORT.get(name, name), middle, radius, discs.radius_of(before[n]), now[n], before[n]
            )
        )
    return out, [stain[codes[n]] for n in rows]


def drawn(some: Sequence[Circle], stains: Sequence[str]) -> charts.Drawn:
    """The circles: a thin stain over the whole of each, a second over the darker one in it, and both lines."""
    colours, outer, inner = [], [], []
    for circle, stain in zip(some, stains, strict=True):
        whole, core = _ring(circle.middle, circle.now), _ring(circle.middle, circle.before)
        colours += [
            charts.Coloured([whole], stain, strength=0.9, even=True),
            charts.Coloured([core], stain, strength=1.9, even=True),
        ]
        outer.append(whole)
        inner.append(core)
    return charts.Drawn(
        colours=colours,
        lines=[charts.Inked(outer, "fine", "exact"), charts.Inked(inner, "hair", "exact")],
    )


def _ring(middle: np.ndarray, radius: float) -> np.ndarray:
    """A circle's line, closed."""
    turn = np.linspace(-0.5 * np.pi, 1.5 * np.pi, max(int(radius * 1.5), 24))
    return middle + radius * np.stack([np.cos(turn), np.sin(turn)], axis=1)


def key(box: Box) -> charts.Drawn:
    """Three sizes of circle, one in another, with a line to what each stands for."""
    left, _, right, foot = box
    rings, lines, words = [], [], []
    x = left + 130
    for people, text in ((3e8, "300 million"), (1e8, "100 million"), (1e7, "10 million")):
        radius = RADIUS_PX * float(np.sqrt(people / MOST))
        rings.append(_ring(np.array([x, foot - 60 - radius]), radius))
        top = foot - 60 - 2 * radius
        lines.append(np.array([(x, top), (right - 150, top)]))
        words.append(Setting(text, 22.0, anchor=(right - 142, top + 7), face="engraver-roman"))
    return charts.Drawn(
        lines=[charts.Inked(rings, "fine", "exact"), charts.Inked(lines, "hair")], words=words
    )


def main(out_dir: Path, size: int = W) -> Path:
    """Print the plate into `out_dir`, `size` pixels wide, and return the picture's path."""
    some, stains = circles()
    names = lettered(some, (*TITLE_ROWS, KEY_BOX, TOLD_BOX))
    parts = [
        drawn(some, stains),
        names,
        charts.Drawn(words=foot_of((W, H))),
        title(((TITLE_BOX[0] + TITLE_BOX[2]) / 2, TITLE_BOX[1] + 110)),
        told(TOLD_BOX),
        key(KEY_BOX),
    ]
    layers = charts.chart_layers(
        charts.Chart((W, H), parts, manner=MANNER), scale=size / W, seed=SEED
    )
    plate = Plate(layers.sheet, layers.style, layers.composited(), layers.paper)
    return plate.age(seed=SEED, toned=0.7).write(out_dir / "people-in-circles.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", W)
