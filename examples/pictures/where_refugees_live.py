"""Where the world's refugees lived at the end of 2025, in the manner of Charles Minard's map of the world's emigrants.

Each band is as wide as its people are many, in the colour of the country they fled. Bands from one country leave it together
and part on the way, and where one passes under another its edges go on as broken lines.

The figures are in `data/world/refugees.npz`; `atlas.toml` says where they are from. It takes `size=`, the picture's width in
pixels. Run it with `uv run python examples/pictures/where_refugees_live.py out/`; it writes `out/where-refugees-live.png`.
"""

import dataclasses
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
from branching_bands_kit import Band, BandTree, Stretch, parted
from contour_kit import level_lines
from data_by_hand_kit import Folds, Plate
from painting_kit import paint_from_command
from refugee_ways import GATHERED, PLACES, WAYS
from refugee_words import BY_THE_NAME, EARLIER, ColourKey, figure_on, foot_of, names, title, told

from pyntpot import atlas, charts
from pyntpot.ink import Box, Looseness, Pen, Sheet, blurred, box_lines
from pyntpot.letters import Setting

W, H = 2800, 1740
SEED = 1858
DATA = Path(__file__).parent / "data" / "world" / "refugees.npz"
YEAR = 2025
#: No band is drawn for fewer people than this.
FEWEST = 150_000
PX_EACH = 20 / 1e6

FRAME = (84.0, 84.0, W - 84.0, H - 104.0)
MAP = atlas.MapPanel.between(FRAME, lngs=(-117, 106), lats=(-39, 66), projection=atlas.Mercator())
TITLE_BOX = (84.0, 84.0, 860.0, 366.0)
KEY_BOX = (2110.0, 84.0, W - 84.0, 514.0)
TOLD_BOX = (2010.0, 1220.0, W - 84.0, H - 104.0)

COLOURS = {
    "VEN": ("Venezuela", "#5f9a58"),
    "UKR": ("Ukraine", "#d9ab2e"),
    "SYR": ("Syria", "#d98379"),
    "AFG": ("Afghanistan", "#33788f"),
    "SDN": ("Sudan", "#a55f38"),
    "SSD": ("South Sudan", "#8b7f92"),
}
OTHER = ("Others, or not known", "#564b42")

MANNER = dataclasses.replace(
    charts.LITHOGRAPH,
    pens=charts.Pens(
        hair=dataclasses.replace(Pen.ruling(1.2), skip=0.08, dip_px=0.0, ink=0.8),
        fine=dataclasses.replace(Pen.ruling(1.7), skip=0.04, dip_px=0.0),
        outline=dataclasses.replace(Pen.ruling(2.0), skip=0.04, dip_px=0.0),
        heavy=dataclasses.replace(Pen.ruling(5.5), skip=0.05, dip_px=0.0),
    ),
    colouring=charts.Colouring(kind="wash", body=0.62, miss_px=2.5),
    hand=Looseness(sway_px=0.8, sway_cell_px=60, tremor_px=0.35, tremor_cell_px=11),
    type_px=25.0,
    damp=0.15,
)


def people() -> tuple[dict[tuple[str, str], float], float]:
    """How many people had fled one country and lived in another, by the two countries' codes, and all of them in the world."""
    held = np.load(DATA)
    year = held["year"].tolist().index(YEAR)
    counts = held["people"][:, year].sum(axis=1).astype(float)
    pairs = zip(held["from_iso3"].tolist(), held["to_iso3"].tolist(), strict=True)
    return dict(zip(pairs, counts.tolist(), strict=True)), float(held["world"][year].sum())


def band_trees(pairs: Mapping[tuple[str, str], float]) -> dict[str, BandTree]:
    """The bands that leave each country, and those that come together on their way to one, by where they set out from."""
    places = {name: MAP.at(*place)[0] for name, place in PLACES.items()}
    trees = {}
    for start, ways in WAYS.items():
        bands = [Band((start, *way.split(" > ")), pairs[start[:3], _code(way)]) for way in ways]
        trees[start] = BandTree(bands, places, PX_EACH)
    for start, ways in GATHERED.items():
        bands = [Band((start, *way.split(" > ")), pairs[_code(way), "USA"]) for way in ways]
        trees[start] = BandTree(bands, places, PX_EACH)
    drawn = {(start[:3], _code(way)) for start, ways in WAYS.items() for way in ways}
    drawn |= {(_code(way), "USA") for ways in GATHERED.values() for way in ways}
    if drawn != {pair for pair, n in pairs.items() if n >= FEWEST}:
        raise ValueError(f"the ways are not those of the groups of {FEWEST:,} people and more")
    return trees


def _code(way: str) -> str:
    """The code of the country that a way ends in."""
    return way.rsplit(" > ", maxsplit=1)[-1][:3]


def land(boxes: Sequence[Box]) -> charts.Drawn:
    """The land in one flat tint inside a plain coast, without the fjords and the small islands, and its borders.

    None of it is in the boxes, which are ruled off with bare paper in them.
    """
    bare = [
        np.array([(left, top), (right, top), (right, foot), (left, foot)])
        for left, top, right, foot in boxes
    ]
    every = MAP.mask(MAP.countries, Sheet(w=W, h=H, gran_px=1.0, seed=0, scale=1.0))
    left, top, right, foot = (round(side) for side in FRAME)
    soft = np.pad(blurred(every, 3.2)[top:foot, left:right], 1)
    corner = np.array([left - 0.5, top - 0.5])
    coasts = [line + corner for line in level_lines(soft, 0.5) if len(line) > 40]  # noqa: PLR2004 - islets
    borders = atlas.Land(MAP, coast=None).drawn(MANNER).lines
    return charts.Drawn(
        colours=[charts.Coloured(coasts, "#c79a62", holes=bare, strength=0.38, even=True)],
        lines=[
            *(dataclasses.replace(each, gives_way=True, colour="#8b7450") for each in borders),
            charts.Inked(coasts, "fine", "free", gives_way=True),
            charts.Inked([line for box in boxes for line in box_lines(box)], "fine"),
        ],
        clear=bare,
    )


def bands_drawn(trees: Mapping[str, BandTree]) -> charts.Drawn:
    """The bands in their colours, each over those after it, with a figure on every stretch that has room for one."""
    colours, edges, beneath, words = [], [], [], []
    over: list[np.ndarray] = []
    for start, tree in trees.items():
        shape = tree.shape()
        colour = COLOURS.get(start, OTHER)[1]
        colours.append(charts.Coloured(shape, colour, holes=list(over)))
        for ring in shape:
            seen, hidden = parted(ring, over, (W, H))
            edges += seen
            beneath += hidden
        over += shape
        words += [figure_on(stretch) for stretch in tree.stretches if _has_room(stretch, tree)]
    return charts.Drawn(
        colours=colours,
        lines=[
            charts.Inked(edges, "fine", "exact"),
            charts.Inked(beneath, "hair", "exact", dash_px=(6.0, 5.0)),
        ],
        words=words,
        clear=over,
    )


def _has_room(stretch: Stretch, tree: BandTree) -> bool:
    """Whether a figure is written on a stretch: on each that ends a band, and on a broad one that is long.

    A few short ones have theirs beside the country's name, or further back.
    """
    end = stretch.way[-1]
    if any(band.way == stretch.way for band in tree.bands):
        return end not in BY_THE_NAME and end not in EARLIER
    if stretch.way[0] == "AFG" and end in EARLIER.values():
        return True
    long = float(np.hypot(*np.diff(stretch.middle, axis=0).T).sum())
    return stretch.width > 40 and long > 90  # noqa: PLR2004 - pixels


def main(out_dir: Path, size: int = W) -> Path:
    """Print the sheet into `out_dir`, `size` pixels wide, and return the picture's path."""
    pairs, whole = people()
    fled = {code: sum(n for (start, _), n in pairs.items() if start == code) for code in COLOURS}
    key = {name: (colour, fled[code]) for code, (name, colour) in COLOURS.items()}
    key[OTHER[0]] = (OTHER[1], whole - sum(fled.values()))
    trees = band_trees(pairs)
    drawn = sum(band.amount for tree in trees.values() for band in tree.bands)
    border = [
        charts.Inked(box_lines(FRAME), "heavy"),
        charts.Inked(box_lines(FRAME, -11.0), "fine"),
    ]
    equator = MAP.at([-117, 106], [0, 0])
    parts = [
        charts.Drawn(lines=border, words=foot_of((W, H))),
        land((TITLE_BOX, KEY_BOX, TOLD_BOX)),
        charts.Drawn(
            lines=[charts.Inked([equator], "hair", gives_way=True)],
            words=[
                Setting(
                    "Equator",
                    23.0,
                    anchor=(MAP.at(-20, 0)[0][0], equator[0, 1] - 7),
                    face="engraver-roman",
                )
            ],
        ),
        bands_drawn(trees),
        names(MAP, {name: f"{pairs[pair] / 1000:,.0f}" for name, pair in BY_THE_NAME.items()}),
        title(TITLE_BOX),
        told(TOLD_BOX, PX_EACH, drawn, whole),
        ColourKey(KEY_BOX, key).drawn(),
    ]
    layers = charts.chart_layers(
        charts.Chart((W, H), parts, manner=MANNER), scale=size / W, seed=SEED
    )
    plate = Plate(layers.sheet, layers.style, layers.composited(), layers.paper)
    plate = plate.age(seed=SEED, toned=0.6, folds=Folds(across=(0.5,)))
    return plate.write(out_dir / "where-refugees-live.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", W)
