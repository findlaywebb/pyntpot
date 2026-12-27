"""Electricity in and out of Great Britain by cable in 2025, in the manner of Charles Joseph Minard's flow maps.

A band is as wide as the electricity that went through a cable in the year: red for what came in and blue for what went
out, side by side. The land gives way to the numbers. The Strait of Dover is drawn at twice the scale of the rest, so
that three French cables have room to land.

It is a chart of `pyntpot.charts` in its `LITHOGRAPH` manner: a `FlowBand` for each way of each cable, a `Key` for how
wide an amount is, and `Lines` for the coast. The names along the bands, and where the coast breaks off under them
and round a word, are worked out in the picture's own scripts from the edges the bands give.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/electricity_by_cable.py out/`; it writes `out/electricity-by-cable.png`.
"""

from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import numpy as np
from cable_map import MAP, SIZE, WAYS, Cables, cables, coast, shallows
from cable_words import clearing, edges, figure, imprint, names, note, on_band, sums, table, title
from data_by_hand_kit import Folds, Plate
from history_kit import runs_outside
from painting_kit import paint_from_command

from pyntpot.charts import (
    LITHOGRAPH,
    Chart,
    Colouring,
    Drawn,
    FlowBand,
    Frame,
    Inked,
    Key,
    Linear,
    Lines,
    Panel,
    chart_layers,
)
from pyntpot.ink import Pen, filled
from pyntpot.letters import Setting

SEED = 1864
W, H = SIZE
#: How many pixels wide a band is for each gigawatt-hour: a millimetre, 6 px, is 400 of them.
PX_EACH = 6 / 400
#: What came in, what went out, and the shallow water along a coast.
RED, BLUE, SHOAL = "#d58a6d", "#79a5b6", "#6f8579"
#: The pen for the level lines along a shore.
WATERLINE = replace(Pen.ruling(1.3), ink=0.6, skip=0.1, dip_px=0.0)
#: The whole page, and the part of it that has the map, each measured in its own pixels.
PAGE = Panel((0, 0, W, H), Linear(0, W), Linear(H, 0))
SEA = Panel(MAP, Linear(MAP[0], MAP[2]), Linear(MAP[3], MAP[1]))
MANNER = replace(
    LITHOGRAPH, colouring=Colouring(kind="crayon", body=0.50, miss_px=3.0, grain_px=1.7)
)

#: What is lettered on each cable: the size of its name and how far along it stands, 0 to 1; the size of the larger
#: figure and where; and where the smaller one is.
LETTERED = {
    "IFA": (52.0, 0.25, 60.0, 0.46, 0.46),
    "IFA2": (40.0, 0.30, 48.0, 0.68, 0.72),
    "ElecLink": (38.0, 0.80, 48.0, 0.44, 0.85),
    "Nemo Link": (32.0, 0.34, 34.0, 0.68, 0.68),
    "BritNed": (32.0, 0.42, 32.0, 0.68, 0.68),
    "Viking Link": (38.0, 0.40, 46.0, 0.64, 0.64),
    "North Sea Link": (48.0, 0.42, 62.0, 0.72, 0.60),
    "Moyle": (32.0, 0.54, 29.0, 0.34, 0.80),
    "East West": (30.0, 0.42, 25.0, 0.64, 0.26),
    "Greenlink": (32.0, 0.36, 31.0, 0.62, 0.60),
}
#: The narrowest band that a figure, and a name, is written on. By a narrower one it stands beside.
FIGURED_PX, NAMED_PX = 25.0, 43.0
#: The shortest piece worth drawing of a coast that is broken off, in pixels.
SCRAP_PX = 24.0
#: What a band's edge is drawn with.
OUTLINE = replace(Pen.ruling(2.1), skip=0.1, dip_px=0.0)


def bands(held: Cables, n: int) -> tuple[FlowBand, FlowBand]:
    """The two bands of one cable, the way its path runs first and the way back beside it."""
    ways = ((float(held.came[n]), RED), (float(held.went[n]), BLUE))
    (out, colour), (home, other) = ways[::-1] if "Ireland" in held.country[n] else ways
    first = FlowBand(
        PAGE,
        WAYS[held.name[n]],
        out,
        PX_EACH,
        colour=colour,
        side="left",
        aside_px=(out - home) * PX_EACH / 2,
        curved=True,
    )
    return first, replace(first, amounts=home, colour=other, side="right")


def left_out(
    lines: Sequence[np.ndarray], over: Sequence[FlowBand], words: Sequence[Setting]
) -> list[np.ndarray]:
    """The pieces of a coast or its water that no band goes over and no word stands on."""
    rings = [np.concatenate([left, right[::-1]]) for left, right in map(edges, over)]
    rings += [clearing(word) for word in words]
    covered = filled([ring / 2 for ring in rings], w=W // 2, h=H // 2) > 0

    def hidden(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        column, row = (np.clip(at / 2, 0, n // 2 - 1).astype(int) for at, n in ((x, W), (y, H)))
        return covered[row, column]

    cut = [runs_outside(line, hidden) for line in lines]
    return [
        piece
        for pieces in cut
        for piece in pieces
        if len(pieces) == 1 or np.ptp(piece, axis=0).max() > SCRAP_PX
    ]


def lettered(name: str, first: FlowBand, second: FlowBand) -> list[Setting]:
    """A cable's name by or on the wider of its bands, and the figure of each."""
    size, at, large, place, other = LETTERED[name]
    amounts = [float(np.ravel(band.amounts)[0]) for band in (first, second)]
    wide, narrow = (amount * PX_EACH for amount in amounts)
    return [
        on_band(first, at, name, size, off=None if wide > NAMED_PX else second),
        on_band(first, place, figure(amounts[0]), large),
        on_band(
            second, other, figure(amounts[1]), 29.0, off=None if narrow > FIGURED_PX else first
        ),
    ]


def chart() -> Chart:
    """The whole sheet as one chart."""
    held = cables()
    pairs = [bands(held, n) for n in range(len(held.name))]
    words = [w for name, pair in zip(held.name, pairs, strict=True) for w in lettered(name, *pair)]
    words += [*title(), *note(), *names(), *sums(held), *imprint()]
    words.append(
        Setting(
            "Scale of the widths, in gigawatt-hours.",
            34.0,
            anchor=(2580.0, 2330.0),
            face="engraver-italic",
        )
    )
    every = [band for pair in pairs for band in pair]
    red, blue = pairs[0]
    parts = [
        Frame((92.0, 92.0, W - 92.0, H - 124.0)),
        Drawn(
            lines=[Inked(left_out(shallows(SEED), every, words), WATERLINE, "exact", colour=SHOAL)]
        ),
        Lines(SEA, left_out(coast(), every, words), pen="hair", gives_way=False),
        *every,
        Drawn(lines=[Inked([side for band in every for side in edges(band)], OUTLINE, "free")]),
        Key(red, 5000, "5,000 came in", (2580.0, 2396.0)),
        Key(blue, 5000, "5,000 went out", (2580.0, 2490.0)),
        table(held),
        Drawn(words=words),
    ]
    return Chart(size=SIZE, parts=parts, manner=MANNER)


def main(out_dir: Path, size: int = W) -> Path:
    """Draw the map into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `electricity-by-cable.png`.
    """
    layers = chart_layers(chart(), scale=size / W, seed=SEED)
    plate = Plate(layers.sheet, layers.style, image=layers.composited(), bare=layers.paper)
    plate = plate.age(seed=SEED, toned=0.35, folds=Folds(across=(0.5,), down=(0.5,)))
    return plate.write(out_dir / "electricity-by-cable.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", W)
