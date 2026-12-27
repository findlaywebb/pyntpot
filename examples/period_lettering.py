"""Period lettering: a plate in an engraver's letters and a page in a naturalist's hand.

`figure="plate"` letters a small plate as the engravers of 1786 did: a title of roman, spaced small
capitals and italic centred as one line (`mixed_line`), a name bent along an arc, a note wrapped with a
hanging indent (`paragraph`), and a scale of heights (`axis`) with each fell's name on a slant above its own.
`figure="notebook"` is the other hand: a plant's name and a note in brown ink that runs down and is
dipped again (`PENNED`), and two remarks in pencil (`PENCILLED`). Both lay their settings with `inscribe`.

The heights are the fells' own, in metres.

Public names it uses: from `pyntpot.ink`, `Canvas`, `PaperStyle`, `Pen`, `Sheet`, `composite`, `ink_lines`,
`paper_plate`, `rgb`, `ruled` and `save_image`; from `pyntpot.letters`, `PENCILLED`, `PENNED`, `Setting`, `TickStyle`,
`axis`, `inscribe`, `mixed_line` and `paragraph`.

It writes `period-plate.png` or `period-notebook.png` into the directory it is given. Every seed is fixed.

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
    composite,
    ink_lines,
    paper_plate,
    rgb,
    ruled,
    save_image,
)
from pyntpot.letters import (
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
#: The height of the plate and of the notebook's page, in pixels.
PLATE_H, PAGE_H = 420, 400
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


#: What paints each figure.
FIGURES = {"plate": plate, "notebook": notebook}


def main(out_dir: Path, figure: str = "plate") -> Path:
    """Paint one of the two and return where it was written.

    Args:
        out_dir: Where the picture goes; made if it is not there.
        figure: The engraver's plate or the naturalist's page.

    Raises:
        ValueError: When `figure` is neither.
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
    parser = argparse.ArgumentParser(description="Paint a plate or a page in period letters.")
    parser.add_argument("out_dir", type=Path, help="where the picture goes")
    parser.add_argument("--figure", choices=tuple(FIGURES), default="plate")
    arguments = parser.parse_args()
    main(arguments.out_dir, arguments.figure)
