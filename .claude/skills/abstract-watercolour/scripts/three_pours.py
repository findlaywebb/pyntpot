"""Three pours and one dark stroke: an abstract in wash, 680 pixels wide.

One idea, large and small: warm runs into cool in one place only, and everything else keeps away from it.
"""

import argparse
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    Canvas,
    Colour,
    Looseness,
    PaperStyle,
    Sheet,
    WashOptions,
    blurred,
    brush_from_id,
    charge,
    composite,
    filled,
    ink_lines,
    paper_plate,
    pigment,
    ramp,
    redraw_line,
    resist,
    rgb,
    save_image,
    wash,
)

W, H, SEED = 680, 500, 12


def pour(
    middle: tuple[float, float], reach: tuple[float, float], turn: float, seed: int
) -> np.ndarray:
    """The outline of a pour: round where it was tipped out, drawn out to one side where it ran."""
    round_ = np.linspace(0, 2 * np.pi, 160)
    swell = 1 + 0.16 * np.cos(2 * round_ + seed) + 0.07 * np.cos(3 * round_ + 2.3 * seed)
    x, y = reach[0] * swell * np.cos(round_), reach[1] * swell * np.sin(round_)
    line = (
        np.column_stack([x * np.cos(turn) - y * np.sin(turn), x * np.sin(turn) + y * np.cos(turn)])
        + middle
    )
    return redraw_line(line, Looseness(sway_px=7, sway_cell_px=55, tremor_px=0.7), seed=seed)[0]


def main(out_dir: Path) -> Path:
    """Paint it."""
    sheet = Sheet(w=W, h=H, gran_px=4.0, seed=SEED, fibre=0.35, damp=0.8)
    style = PaperStyle(
        paper_hex=Colour("#f4eddd"), paper_foxing=0.0, paper_vignette=0.0, paper_worn=0.0
    )
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)

    # The tone of each pour is decided by where the water went, not by its outline.
    blue = filled([pour((150, 330), (330, 205), -0.42, 1)], w=W, h=H)
    ochre = filled([pour((470, 128), (150, 62), 0.62, 2)], w=W, h=H)
    grey = filled([pour((604, 330), (22, 9), -0.3, 3)], w=W, h=H)
    ran = ramp(y - 0.5 * x, -90, 330)
    deep = wash(
        blue,
        sheet,
        body=blue * (0.12 + 0.72 * ran),
        pool=0.34 * blue,
        options=WashOptions(rim_px=4, gran=0.5, bleed_px=9),
    )
    warm = wash(
        ochre,
        sheet,
        body=ochre * (0.62 - 0.42 * ramp(x, 330, 560)),
        pool=0.2 * ochre,
        options=WashOptions(rim_px=3, gran=0.12),
    )
    haze = wash(grey, sheet, body=0.22, pool=0.12, options=WashOptions(rim_px=3))

    # Where the two are wet together, and only there, rose is dropped in and runs both ways.
    both = blurred(blue, 16) * blurred(ochre, 16)
    drop = filled([pour((396, 150), (34, 10), 1.0, 4)], w=W, h=H)
    rose = charge(0.62 * drop, sheet, reach_px=74, wet=np.clip(4 * both, 0, 1), seed=5)

    dry, _ = brush_from_id("MAJ4-e", 30.0)
    wax = ink_lines(
        [np.array([[-10, 396], [120, 330], [270, 318], [330, 336]])], dry, sheet, seed=6
    )
    deep = resist(deep, wax, sheet, grip=0.55)
    drag = np.array([[352, 470], [430, 418], [520, 396], [640, 402]])
    dark = (
        ink_lines([drag], dry, sheet, seed=7, widths=[np.array([0.7, 1.2, 1.0, 0.8, 0.5])]) * 0.85
    )

    layers = [
        (warm, "yellow_ochre"),
        (deep, "ultramarine"),
        (rose, "quinacridone_rose"),
        (haze, "paynes_grey"),
        (dark, "indigo"),
    ]
    page = paper_plate(sheet, Canvas.pixels(w=W, h=H), style)
    page = composite(
        [(density, rgb(pigment(name).colour)) for density, name in layers], page, style
    )
    path = out_dir / "three-pours.png"
    save_image(np.clip(page, 0, 1), path)
    return path


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("out_dir", type=Path)
    main(ask.parse_args().out_dir)
