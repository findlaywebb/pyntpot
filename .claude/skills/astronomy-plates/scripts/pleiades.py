"""The Pleiades as an observer would draw them on dark paper, white on night, 640 pixels wide.

Every star is where the catalogue has it and as bright; nothing else is on the sheet but the circle of the field, a
scale, the names and a rub of chalk for the stars' glare, which is not the nebula there. The stars are read from the showpieces' `sky.npz`, which goes down to magnitude 6.
"""

import argparse
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    PAPERS,
    Canvas,
    Colour,
    Looseness,
    Pen,
    Sheet,
    blurred,
    composite,
    ink_lines,
    paper_plate,
    pastel,
    pigment,
    redraw_line,
    rgb,
    save_image,
)
from pyntpot.letters import InkingStyle, Setting, inscribe, scale_bar

SKY = Path(__file__).resolve().parents[4] / "examples/pictures/data/sky.npz"
W, H, SEED = 640, 640, 3
#: The middle of the field, right ascension and declination in degrees, and pixels to a degree.
AT, PITCH, MIDDLE, RADIUS = (56.75, 24.1), 225.0, (330.0, 292.0), 238.0
CHALK = InkingStyle(
    ink=Colour("#e9e6da"), strength=0.75, wander=0.6, grain=0.45, upstroke_lift=0.3, soft_px=0.6
)
#: Names, by the order of brightness in the field, and the way each stands off its star.
NAMES = {
    "Alcyone": (12, -10),
    "Atlas": (-14, 24),
    "Electra": (12, 16),
    "Maia": (-12, -4),
    "Merope": (8, 22),
    "Taygeta": (10, -8),
}


def on_sheet(star: np.ndarray) -> np.ndarray:
    """Where stars stand on the sheet, north up and east to the left, as the sky is seen."""
    ra, dec = np.radians(star[:, 0] - AT[0]), np.radians(star[:, 1])
    middle = np.radians(AT[1])
    away = np.sin(middle) * np.sin(dec) + np.cos(middle) * np.cos(dec) * np.cos(ra)
    east = np.cos(dec) * np.sin(ra) / away
    north = (np.cos(middle) * np.sin(dec) - np.sin(middle) * np.cos(dec) * np.cos(ra)) / away
    return np.degrees(np.column_stack([-east, -north])) * PITCH + MIDDLE


def main(out_dir: Path) -> Path:
    """Paint the drawing."""
    rng = np.random.default_rng(SEED)
    sheet = Sheet(w=W, h=H, gran_px=4.0, seed=SEED, fibre=0.3)
    style = PAPERS["night"]
    page = paper_plate(sheet, Canvas.pixels(w=W, h=H), style)

    star = np.load(SKY)["star"]
    at = on_sheet(star)
    seen = np.hypot(*(at - MIDDLE).T) < RADIUS - 8
    star, at = star[seen], at[seen]
    # A star is a touch of a loaded point: its breadth goes with its light, and no touch is quite round.
    dots = np.zeros((H, W), np.float32)
    for (x, y), size in zip(at, 7.4 * 10 ** (-0.13 * (star[:, 2] - 2.9)), strict=True):
        round_ = np.linspace(0, 2 * np.pi, 9)
        wide = size * (1 + 0.12 * rng.normal(size=9))
        touch = np.column_stack([x + 0.3 * wide * np.cos(round_), y + 0.3 * wide * np.sin(round_)])
        dots = np.maximum(
            dots,
            ink_lines([touch], Pen(width_px=0.55 * size, ragged_px=0.4), sheet, seed=int(10 * x)),
        )
    # The glow is chalk rubbed in with a finger: how hard it was pressed is how bright it is, and it stays small.
    glow = blurred(dots, 13)
    glow *= 0.34 / glow.max()
    veil = pastel(np.ones((H, W), np.float32), sheet, pressure=glow, rub=0.9, rub_angle=0.7, seed=4)

    turn = np.linspace(-0.6, 2 * np.pi - 0.5, 140)
    ring = MIDDLE + RADIUS * np.column_stack([np.cos(turn), np.sin(turn)])
    ring = redraw_line(
        ring, Looseness(sway_px=1.3, sway_cell_px=120, ends_px=6, again=1.0, again_px=1.4), seed=1
    )
    bar = scale_bar(
        [(0, "0"), (PITCH / 2, "30\N{PRIME}")],
        (60, 588),
        Setting("", 15, anchor=(0, 0), face="notebook-cursive"),
    )
    chalk = ink_lines([*ring, *bar.rules, *bar.ticks], Pen.pencil(1.5), sheet, seed=2)

    white, pale = pigment("titanium_white"), pigment("chinese_white")
    page = composite(
        [(np.clip(veil + 0.4 * chalk, 0, 1), rgb(pale.colour), pale.transparency or 0.8)],
        page,
        style,
    )
    page = composite([(dots, rgb(white.colour), white.transparency or 0.95)], page, style)

    order = np.argsort(star[:, 2])
    names = [
        Setting(name, 23, anchor=(at[n][0] + off[0], at[n][1] + off[1]), face="notebook-cursive",
                align="end" if off[0] < 0 else "start")
        for n, (name, off) in zip([0, 1, 2, 3, 4, 5], NAMES.items(), strict=True) for n in [order[n]]
    ]  # fmt: skip
    note = Setting(
        "The Pleiades, to the 6th magnitude. North is up, East to the left.",
        21,
        anchor=(212, 592),
        face="notebook-cursive",
        lines=("The Pleiades, to the 6th magnitude.", "North is up, East to the left."),
    )
    page = inscribe(page, [*names, note, *bar.words], sheet, CHALK, seed=SEED)
    path = out_dir / "pleiades.png"
    save_image(np.clip(page, 0, 1), path)
    return path


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("out_dir", type=Path)
    main(ask.parse_args().out_dir)
