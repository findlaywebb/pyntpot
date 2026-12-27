"""Period lettering: an engraver's plate, a page in a naturalist's hand and a poster in crayon.

`figure="plate"` letters a small plate as the engravers of 1786 did: a title of roman, spaced small
capitals and italic centred as one line (`mixed_line`), a name bent along an arc, a note wrapped with a
hanging indent (`paragraph`), and a scale of heights (`axis`) with each fell's name on a slant above its own.
`figure="notebook"` is the other hand: a plant's name and a note in brown ink that runs down and is
dipped again (`PENNED`), and two remarks in pencil (`PENCILLED`).
`figure="poster"` is a chart to be read across a room, in flat colours: a title in lithographic crayon
(`CRAYONED`) and block capitals made of the print hand with a `weight`. All three lay their settings with `inscribe`.

The heights are the fells' own, in metres. The depths are in feet, as H. R. Mill sounded them
in 1893 and 1894.

Public names it uses: from `pyntpot.ink`, `Canvas`, `PaperStyle`, `Pen`, `Sheet`, `WashOptions`, `composite`, `ink_lines`,
`paper_plate`, `rgb`, `ruled`, `save_image` and `wash`; from `pyntpot.letters`, `CRAYONED`, `ENGRAVED`, `PENCILLED`, `PENNED`, `Setting`, `TickStyle`,
`axis`, `inscribe`, `mixed_line` and `paragraph`.

It writes `period-plate.png`, `period-notebook.png` or `period-poster.png` into the directory it is given. Every seed is fixed.

Run it with:

    uv run python examples/period_lettering.py out/
"""

import argparse
import logging
from dataclasses import replace
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    Canvas,
    PaperStyle,
    Pen,
    Sheet,
    WashOptions,
    composite,
    ink_lines,
    paper_plate,
    rgb,
    ruled,
    save_image,
    wash,
)
from pyntpot.letters import (
    CRAYONED,
    ENGRAVED,
    PENCILLED,
    PENNED,
    Setting,
    TickStyle,
    axis,
    inscribe,
    mixed_line,
    paragraph,
)

logger = logging.getLogger(__name__)

#: The picture's width, in pixels.
W = 720
#: The height of the plate, of the notebook's page and of the poster, in pixels.
PLATE_H, PAGE_H, POSTER_H = 420, 400, 270
#: The seed of the paper, the hand and the dither the file is written with.
SEED = 5
#: The fells about Ambleside and their heights, in metres.
FELLS = {
    "Loughrigg Fell": 335,
    "Wansfell Pike": 482,
    "Red Screes": 776,
    "Fairfield": 873,
    "Helvellyn": 950,
}
NOTE = (
    "Helvellyn is the highest of these; & Loughrigg Fell, which stands over Rydal Water, "
    "is the least.\n"
    "The heights are taken from the level of the sea."
)
#: Where the scale of heights starts, and how many pixels a metre is.
SCALE_X, SCALE_Y, PX_A_METRE = 70, 356, 0.58
#: Flat, thick paint.
GOUACHE = WashOptions(wobble=0.4, dry=0.3, rim_px=2, gran=0.08, uneven=0.12, tooth=0.15)
#: The deepest lakes, their depth in feet by H. R. Mill's survey, and the colour of each one's bar.
LAKES = (
    ("Wastwater", 258, "#1f1b18"),
    ("Windermere", 219, "#c2283a"),
    ("Ullswater", 205, "#e5a823"),
    ("Coniston", 184, "#3f6b4f"),
)
PLANT = (
    "Dog rose, in the hedge by the beck above Rydal. Petals five, pale pink and soon fallen; "
    "the hips smooth and oval, red by October."
)


def paper(height: int) -> tuple[Sheet, np.ndarray]:
    """Return a sheet and its bare paper, `height` pixels tall."""
    sheet = Sheet(w=W, h=height, gran_px=3.0, seed=SEED)
    return sheet, paper_plate(sheet, Canvas.pixels(w=W, h=height), PaperStyle())


def title() -> tuple[Setting, ...]:
    """Return the plate's title: three faces and sizes, centred as one line."""
    first = Setting(
        "Heights of the ", 24, anchor=(W / 2, 58), align="middle", face="engraver-roman"
    )
    return mixed_line(
        [
            first,
            replace(first, text="Fells about Ambleside", size=30, small_caps=True, tracking=0.06),
            replace(first, text=" in metres", face="engraver-italic"),
        ]
    )


def bent_name() -> Setting:
    """Return a name along an arc, about its middle."""
    turn = np.linspace(-0.62, 0.62, 60)
    arc = np.stack([200 + 230 * np.sin(turn), 372 - 230 * np.cos(turn)], axis=1)
    return Setting(
        "WESTMORLAND",
        30,
        path=arc,
        align="middle",
        face="engraver-italic",
        tracking=0.12,
    )


def names(style: Setting) -> list[Setting]:
    """Return each fell's name on a slant, rising from above its own height on the scale."""
    slant = np.array([[0.0, 0.0], [100.0, -100.0]])
    starts = {name: (SCALE_X + metres * PX_A_METRE, SCALE_Y - 9) for name, metres in FELLS.items()}
    return [
        replace(style, text=name, anchor=None, path=slant + start) for name, start in starts.items()
    ]


def plate() -> np.ndarray:
    """Return the engraver's plate."""
    sheet, image = paper(PLATE_H)
    italic = Setting("", 17, anchor=(396, 116), face="engraver-italic")
    note = paragraph(replace(italic, text=NOTE), 280, leading=1.3, hang=1.2)
    heights = axis(
        [(metres * PX_A_METRE, str(metres)) for metres in range(0, 1001, 100)],
        [(SCALE_X, SCALE_Y), (SCALE_X + 1000 * PX_A_METRE, SCALE_Y)],
        replace(italic, size=16),
        style=TickStyle(tick_px=7),
    )
    lines = ink_lines(ruled(heights.lines, seed=SEED), Pen(width_px=1.1), sheet, seed=SEED)
    image = composite([(lines, rgb("#2b211a"), 1.0)], image, PaperStyle())
    words = [*title(), bent_name(), *note, *names(replace(italic, size=16)), *heights.words]
    return inscribe(image, words, sheet, seed=SEED)


def notebook() -> np.ndarray:
    """Return the naturalist's page: ink first, then pencil."""
    sheet, image = paper(PAGE_H)
    name = Setting("Rosa canina, L.", 62, anchor=(48, 88), face="quick-cursive")
    note = replace(name, text=PLANT, size=19, anchor=(50, 142), face="notebook-cursive")
    image = inscribe(image, [name, *paragraph(note, 610, leading=1.65)], sheet, PENNED, seed=SEED)
    remarks = [
        replace(note, text="leaflets five or seven, toothed; thorns hooked", anchor=(50, 290)),
        replace(name, text="no colour yet; wet paper", size=46, anchor=(250, 350)),
    ]
    return inscribe(image, remarks, sheet, PENCILLED, seed=SEED)


def poster() -> np.ndarray:
    """Return the chart: a crayon title, and a flat bar and heavy capitals for each lake."""
    sheet, image = paper(POSTER_H)
    heavy = Setting("", 24, anchor=(0, 0), face="print-hand", tracking=0.1)
    headline = replace(
        heavy, text="THE DEEPEST LAKES, IN FEET", size=46, anchor=(W / 2, 62), align="middle"
    )
    image = inscribe(image, [headline], sheet, CRAYONED, seed=SEED)
    names = []
    for row, (lake, feet, colour) in enumerate(LAKES):
        foot = 122 + 38 * row
        end = round(206 + 1.6 * feet)
        painted, taped = np.zeros((2, POSTER_H, W), np.float32)
        painted[foot - 30 : foot + 10, 198 : end + 8] = 1
        taped[foot - 22 : foot + 2, 206:end] = 1
        # Painted past its edges and lifted off with the tape, which leaves them crisp.
        laid = taped * wash(painted, sheet, body=0.9, pool=0.1, options=GOUACHE)
        image = composite([(laid, rgb(colour), 0.0)], image, PaperStyle())
        names.append(replace(heavy, text=lake.upper(), anchor=(192, foot), align="end"))
        names.append(replace(heavy, text=str(feet), anchor=(216 + 1.6 * feet, foot)))
    return inscribe(image, names, sheet, replace(ENGRAVED, weight=0.024), seed=SEED)


#: What paints each figure.
FIGURES = {"plate": plate, "notebook": notebook, "poster": poster}


def main(out_dir: Path, figure: str = "plate") -> Path:
    """Paint one of the three and return where it was written.

    Args:
        out_dir: Where the picture goes; made if it is not there.
        figure: The engraver's plate, the naturalist's page or the poster.

    Raises:
        ValueError: When `figure` is none of them.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure: {figure!r}")
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"period-{figure}.png"
    save_image(FIGURES[figure](), path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(
        description="Paint a plate, a page or a poster in period letters."
    )
    parser.add_argument("out_dir", type=Path, help="where the picture goes")
    parser.add_argument("--figure", choices=tuple(FIGURES), default="plate")
    arguments = parser.parse_args()
    main(arguments.out_dir, arguments.figure)
