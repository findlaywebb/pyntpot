"""The length of the day at 54 degrees north, ruled, tinted and lettered after Playfair, 680 pixels wide.

The numbers are worked out here, from Cooper's formula for the Sun's declination and the hour angle at which
its centre crosses a level horizon; refraction, some eight minutes a day, is left out. `hours` is the data.
"""

import argparse
from dataclasses import replace
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    Canvas,
    Colour,
    Looseness,
    PaperStyle,
    Pen,
    Sheet,
    composite,
    engraved_border,
    filled,
    grid_lines,
    hand_colour,
    ink_lines,
    misfit,
    paper_plate,
    pigment,
    redraw_line,
    rgb,
    ruled,
    save_image,
    tint,
)
from pyntpot.letters import Setting, axis, inscribe, mixed_line

W, H, SEED = 680, 470, 4
LEFT, TOP, RIGHT, FOOT = 46.0, 78.0, 626.0, 408.0
INK = "#2b211a"
MONTHS = [
    "Jan.",
    "Feb.",
    "March",
    "April",
    "May",
    "June",
    "July",
    "Aug.",
    "Sept.",
    "Oct.",
    "Nov.",
    "Dec.",
]
STARTS = np.array([0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334, 365])


def hours(day: np.ndarray) -> np.ndarray:
    """Hours from sunrise to sunset on a day of the year, counted from 0."""
    tilt = np.radians(23.45) * np.sin(2 * np.pi * (284 + day + 1) / 365)
    return 24 / np.pi * np.arccos(-np.tan(np.radians(54)) * np.tan(tilt))


def across(day: np.ndarray | float) -> np.ndarray:
    """Where a day stands on the plate."""
    return LEFT + (RIGHT - LEFT) * np.asarray(day) / 365


def up(hour: np.ndarray | float) -> np.ndarray:
    """Where a length of day stands on the plate, 6 hours at the foot and 18 at the top."""
    return FOOT - (FOOT - TOP) * (np.asarray(hour) - 6) / 12


def main(out_dir: Path) -> Path:
    """Paint the plate."""
    sheet = Sheet(w=W, h=H, gran_px=4.0, seed=SEED, fibre=0.25, damp=0.25)
    style = PaperStyle(
        paper_hex=Colour("#efe4cc"), paper_edge="aged", paper_vignette=0.25, paper_pulp=0.1
    )
    day = np.linspace(0, 365, 120)
    curve = np.column_stack([across(day), up(hours(day))])
    level = float(up(12))

    # A tint a side of the twelve-hour line. Each goes over its line by itself, so the two never meet cleanly.
    between = filled([np.vstack([curve, [[RIGHT, level], [LEFT, level]]])], w=W, h=H)
    rows = np.arange(H, dtype=np.float32)[:, None]
    longer = misfit(between * (rows < level), miss_px=2.5, seed=1)
    shorter = misfit(between * (rows >= level), miss_px=2.5, seed=2)
    fills = [
        (tint(longer * 0.45, sheet, angle=0.7, seed=3), rgb(pigment("yellow_ochre").colour)),
        (
            hand_colour(shorter, sheet, body=0.2, miss_px=0, seed=4),
            rgb(pigment("perylene_maroon").colour),
        ),
    ]
    # The line is a hairline with a stripe of colour laid beside it by another movement of the hand.
    strays = redraw_line(curve, Looseness(sway_px=1.3, sway_cell_px=70, shift_px=0.8), seed=5)
    stripe = ink_lines(
        [np.add(line, (2.2, 1.2)) for line in strays],
        replace(Pen.crayon(4.6), ink=0.6),
        sheet,
        seed=6,
    )

    box = (LEFT, TOP, RIGHT, FOOT)
    grid = grid_lines(box, across(STARTS[1:-1]).tolist(), up(np.arange(7, 18)).tolist())
    twelve = [np.array([[LEFT, level + d], [RIGHT, level + d]]) for d in (-1.3, 1.1)]
    pulls = redraw_line(curve, Looseness(sway_px=0.4, pull_px=150, ends_px=2), seed=7)
    pen = [
        ink_lines(ruled(grid, seed=8), replace(Pen.ruling(0.8), skip=0.1), sheet, seed=9) * 0.7,
        ink_lines(
            [*ruled(twelve, seed=10), *pulls], replace(Pen.ruling(1.1), skip=0.1), sheet, seed=11
        ),
        engraved_border((14, 58, W - 14, FOOT + 28), sheet, heavy_px=3.6, fine_px=1.0, gap_px=4),
    ]
    words = Setting("", 12.5, anchor=(0, 0), face="engraver-roman")
    pitch = (RIGHT - LEFT) / 365
    months = list(zip(((STARTS[:-1] + STARTS[1:]) / 2 * pitch).tolist(), MONTHS, strict=True))
    foot = axis(months, [(LEFT, FOOT), (RIGHT, FOOT)], words, ticks_at=(STARTS * pitch).tolist())
    rise = (FOOT - TOP) / 12
    side = axis(
        [(k * rise, str(6 + k)) for k in range(0, 13, 2)], [(RIGHT, FOOT), (RIGHT, TOP)], words
    )
    pen.append(ink_lines([*foot.ticks, *side.ticks], Pen.ruling(0.9), sheet, seed=12))

    page = paper_plate(sheet, Canvas.pixels(w=W, h=H), style)
    ink = np.clip(sum(pen), 0, 1).astype(np.float32)
    page = composite(
        [*fills, (stripe, rgb(pigment("quinacridone_rose").colour)), (ink, rgb(INK))], page, style
    )
    first = Setting("The ", 17, anchor=(W / 2, 36), align="middle", face="engraver-italic")
    caps = replace(
        first,
        text="Length of the Day",
        face="engraver-roman",
        small_caps=True,
        tracking=0.08,
        size=21,
    )
    title = mixed_line([first, caps, replace(first, text=" at 54° North")])
    notes = [
        Setting("Longer than the night", 17, anchor=(338, 214), align="middle", face="engraver-italic"),
        Setting("Shorter", 14.5, anchor=(56, 268), face="engraver-italic"),
        Setting("The Bottom line is divided into Months, the Right hand line into Hours.", 14.5,
                anchor=(W / 2, 460), align="middle", face="engraver-italic"),
    ]  # fmt: skip
    page = inscribe(page, [*title, *notes, *foot.words, *side.words], sheet, seed=SEED)
    path = out_dir / "length-of-day.png"
    save_image(np.clip(page, 0, 1), path)
    return path


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("out_dir", type=Path)
    main(ask.parse_args().out_dir)
