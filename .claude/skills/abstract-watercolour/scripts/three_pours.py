"""Three pours worked wet and one dry stroke: an abstract in wash, 680 pixels wide.

One idea, large and small: warm runs into cool in one place only, and everything else keeps away from it.
"""

import argparse
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    BrushStroke,
    Canvas,
    Colour,
    Dip,
    Looseness,
    PaperStyle,
    Sheet,
    Tuft,
    WetWash,
    composite,
    filled,
    lay_strokes,
    paper_plate,
    pigment,
    ramp,
    redraw_line,
    rgb,
    save_image,
)

W, H, SEED = 680, 500, 12


def pour(
    middle: tuple[float, float], reach: tuple[float, float], turn: float, seed: int
) -> np.ndarray:
    """Where a pour was tipped out: a mask, round at one end and drawn out to one side where it ran."""
    round_ = np.linspace(0, 2 * np.pi, 160)
    swell = 1 + 0.16 * np.cos(2 * round_ + seed) + 0.07 * np.cos(3 * round_ + 2.3 * seed)
    x, y = reach[0] * swell * np.cos(round_), reach[1] * swell * np.sin(round_)
    turned = [x * np.cos(turn) - y * np.sin(turn), x * np.sin(turn) + y * np.cos(turn)]
    loose = Looseness(sway_px=7, sway_cell_px=55, tremor_px=0.7)
    return filled([redraw_line(np.column_stack(turned) + middle, loose, seed=seed)[0]], w=W, h=H)


def main(out_dir: Path) -> Path:
    """Paint it."""
    sheet = Sheet(w=W, h=H, gran_px=4.0, seed=SEED, kind="cold")
    style = PaperStyle(
        paper_hex=Colour("#f4eddd"), paper_foxing=0.0, paper_vignette=0.0, paper_worn=0.0
    )
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)

    # Water goes down first where the two are to meet, so that there, and only there, both edges are soft.
    wet = WetWash(sheet, tilt=(0.0, 0.1), seed=3)
    wet.fill(pour((372, 176), (74, 40), 0.9, 4), {}, water=0.8)
    wet.wait(0.05)
    ran = ramp(y - 0.5 * x, -90, 330)
    wet.fill(pour((150, 330), (330, 205), -0.42, 1), {"ultramarine": 0.14 + 0.6 * ran})
    wet.fill(pour((476, 122), (150, 62), 0.62, 2), {"yellow_ochre": 0.62 - 0.4 * ramp(x, 330, 560)})
    wet.wait(0.04)
    wet.fill(pour((392, 158), (30, 9), 1.0, 4), {"quinacridone_rose": 0.8}, water=1.5)
    # Half dry, one drop of clean water let into the blue runs back and leaves a ring.
    wet.wait(0.75)
    wet.fill(pour((120, 386), (26, 20), 0.3, 6), {}, water=5)
    layers = wet.dry()

    # The one dry mark: a brush with little in it, laid over, that breaks on the paper before it stops.
    drag = BrushStroke(
        points=[(346, 474), (428, 420), (520, 398), (652, 406)],
        tuft=Tuft(width_px=34, split=0.85, grain=0.6),
        dip=Dip(ink=0.8, wet=0.4, carry=9),
        press=[(0, 0.5), (0.2, 1.0), (1, 0.6)],
        lean=0.6,
        speed=0.7,
        seed=7,
    )
    dark = lay_strokes(np.zeros((H, W), np.float32), [drag], sheet)

    page = paper_plate(sheet, Canvas.pixels(w=W, h=H), style)
    page = composite([*layers, (dark, rgb(pigment("indigo").colour))], page, style)
    path = out_dir / "three-pours.png"
    save_image(np.clip(page, 0, 1), path)
    return path


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("out_dir", type=Path)
    main(ask.parse_args().out_dir)
