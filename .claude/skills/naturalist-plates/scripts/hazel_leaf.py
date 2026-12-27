"""A leaf and a nut of hazel, drawn, washed and keyed after a naturalist's plate, 680 pixels wide.

The outline is drawn by hand as points: half a blade, doubly toothed. Its veins are what everything else follows:
the hatching runs with them, and the second colour is dropped in between them.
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
    Variation,
    WashOptions,
    charge,
    composite,
    edge_distance,
    filled,
    hatch,
    ink_lines,
    line_distances,
    misfit,
    paper_plate,
    pigment,
    ramp,
    redraw_line,
    resist,
    rgb,
    save_image,
    stipple,
    tint,
    vary,
    wash,
)
from pyntpot.letters import PENCILLED, Setting, inscribe, leader, paragraph

W, H, SEED = 680, 560, 8
BASE, TIP = np.array([112.0, 392.0]), np.array([446.0, 92.0])
#: The half-width of the blade along the midrib: heart-shaped at the foot, broadest past the middle, a short point.
BLADE = [
    (0, 0.02),
    (0.02, 0.13),
    (0.1, 0.23),
    (0.3, 0.3),
    (0.55, 0.33),
    (0.72, 0.26),
    (0.84, 0.12),
    (0.91, 0.035),
    (1, 0),
]


def on_leaf(along: np.ndarray, off: np.ndarray) -> np.ndarray:
    """Points of the leaf, given as shares of its length along the midrib and off it, on a midrib that bows."""
    run = TIP - BASE
    side = np.array([-run[1], run[0]])
    bow = 0.05 * np.sin(np.pi * along)
    return BASE + np.outer(along, run) + np.outer(off + bow, side)


def outline(rng: np.random.Generator) -> np.ndarray:
    """The blade's edge, small teeth on large ones, no two alike."""
    t = np.linspace(0, 1, 420)
    edges = []
    for side in (-1, 1):
        half = np.interp(t, *np.array(BLADE).T)
        large = np.interp(t, np.linspace(0, 1, 11), rng.uniform(0.7, 1.3, 11))
        teeth = 0.03 * large * ((t * 9 + rng.uniform()) % 1) + 0.014 * (
            (t * 34 + rng.uniform()) % 1
        )
        edges.append(on_leaf(t, side * (half + teeth * np.sqrt(half))))
    return np.vstack([edges[0], edges[1][::-1]])


def veins(rng: np.random.Generator) -> list[np.ndarray]:
    """The midrib, then seven veins a side, which leave it at uneven places and curve toward the tip."""
    lines = [on_leaf(np.linspace(-0.13, 0.97, 40), np.zeros(40))]
    for side in (-1, 1):
        for start in np.linspace(0.03, 0.8, 7) + rng.uniform(-0.025, 0.025, 7):
            reach = np.linspace(0, 1, 20)
            along = start + 0.24 * reach * (1 - 0.35 * reach)
            edge = np.interp(start + 0.16, *np.array(BLADE).T)
            lines.append(on_leaf(along, side * edge * 0.93 * reach))
    return lines


def lettered(page: np.ndarray, sheet: Sheet, style: PaperStyle) -> np.ndarray:
    """The page with its letters, their leaders, the name on its pencilled guide lines, and the key."""
    a_part = on_leaf(np.array([0.72]), np.array([0.25]))[0].tolist()
    first = Setting("a", 17, anchor=(486, 176), face="engraver-italic")
    a = leader(first, (a_part[0], a_part[1]), bend_px=5)
    b = leader(replace(first, text="b", anchor=(618, 366)), (580, 384), bend_px=-3)
    guides = [np.array([[190, 474], [492, 473]]), np.array([[196, 457.5], [486, 457]])]
    rules = ink_lines([*a.rules, *b.rules], Pen.pencil(0.9), sheet, seed=11)
    guide = ink_lines(guides, Pen.pencil(0.8), sheet)
    page = composite([(np.maximum(rules, guide * 0.5), rgb("#55555a"))], page, style)

    title = Setting(
        "Corylus avellana", 26, anchor=(W / 2, 474), align="middle", face="engraver-italic"
    )
    words = "a, the upper side of a leaf; b, the nut out of its husk."
    key = paragraph(
        replace(title, text=words, size=15, anchor=(W / 2, 502), face="engraver-roman"), 380
    )
    page = inscribe(page, [title, *key, *a.words, *b.words], sheet, seed=1)
    pencilled = Setting("Hazel", 24, anchor=(40, 58), face="notebook-cursive")
    return inscribe(page, [pencilled], sheet, PENCILLED, seed=2)


def main(out_dir: Path) -> Path:
    """Paint the plate."""
    rng = np.random.default_rng(SEED)
    sheet = Sheet(w=W, h=H, gran_px=4.0, seed=SEED, fibre=0.25, damp=0.15)
    style = PaperStyle(
        paper_hex=Colour("#f1e8d3"), paper_edge="aged", paper_vignette=0.25, paper_pulp=0.1
    )
    edge, ribs = outline(rng), veins(rng)
    leaf = misfit(filled([edge], w=W, h=H), miss_px=3.0, seed=1)
    midrib = line_distances(ribs[0], w=W, h=H)
    vein = ink_lines(ribs, Pen.pointed(2.6), sheet, seed=2)

    # Light falls from the top left: the near half of the blade is pale, and the wash runs out before the foot.
    light = np.clip(0.52 + 0.0035 * midrib.off, 0.26, 0.74) * ramp(midrib.along, -40, 150)
    green = wash(leaf, sheet, body=light, pool=0.22 * leaf, options=WashOptions(rim_px=3))
    r = np.linspace(0, 2 * np.pi, 70)
    spots = (
        (0.8, 0.2, 0.03),
        (0.62, 0.27, 0.05),
        (0.7, 0.24, 0.018),
        (0.9, -0.05, 0.022),
        (0.24, -0.2, 0.012),
    )
    touches = [on_leaf(a + size * np.cos(r), o + 0.6 * size * np.sin(r)) for a, o, size in spots]
    rust = charge(filled(touches, w=W, h=H) * 0.42 * leaf, sheet, reach_px=26, wet=leaf, seed=3)

    # A nut, seen from the side: stipple for its round, and hardly any colour.
    nut = np.column_stack(
        [548 + 34 * np.cos(r), 392 + 41 * np.sin(r) - 7 * np.exp(-((r - 4.71) ** 2) / 0.05)]
    )
    [nut] = vary([nut], Variation(form=0.02, turn_deg=9), seed=5)
    round_ = filled([nut], w=W, h=H)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    shade = round_ * np.clip((x - 532) / 55 + (y - 392) / 90, 0.04, 0.85)
    brown = wash(misfit(round_, miss_px=2.5, seed=6), sheet, body=0.16 + 0.3 * shade, pool=0.1)
    # Its shadow is on the side away from the light and nowhere else, darkest where the two touch.
    fall = filled([np.add(nut, (13, 9))], w=W, h=H) * (1 - round_)
    far = ramp(-edge_distance(round_), 0, 15)
    cast = tint(fall * 0.55 * (1 - far), sheet, kind="stipple", grain_px=1.5, seed=4)

    green, rust = (resist(each, vein, sheet, grip=0.62) for each in (green, rust))
    page = paper_plate(sheet, Canvas.pixels(w=W, h=H), style)
    washes = [(green, "sap_green"), (rust, "burnt_sienna"), (brown, "raw_sienna")]
    page = composite(
        [(density, rgb(pigment(name).colour)) for density, name in washes], page, style
    )

    how = Looseness(sway_px=0.7, sway_cell_px=60, tremor_px=0.25, pull_px=120, ends_px=4, again=0.1)
    drawn = [part for n, line in enumerate((edge, nut)) for part in redraw_line(line, how, seed=n)]
    tone = np.clip(leaf * (midrib.off > 0) * (1 - ramp(edge_distance(leaf), 2, 26)), 0, 1) * 0.8
    strokes = hatch(
        tone,
        angle=np.arctan2(*(ribs[10][-1] - ribs[10][0])[::-1]),
        spacing_px=(3.4, 9),
        length_px=26,
        seed=7,
    )
    pen = ink_lines(drawn, Pen.pointed(1.25), sheet, seed=8)
    stalk = [np.add(ribs[0], (0.8, 1.6)), *(np.add(line[3:16], (0.4, 1.4)) for line in ribs[8:])]
    fine = ink_lines(
        [*strokes, *stalk, *stipple(shade, spacing_px=(2.6, 12), seed=9)],
        Pen.pointed(0.85),
        sheet,
        seed=10,
    )
    page = composite(
        [(np.maximum.reduce([pen, fine * 0.8, cast * 0.8]), rgb("#3b2a1c"))], page, style
    )
    page = lettered(page, sheet, style)
    path = out_dir / "hazel-leaf.png"
    save_image(np.clip(page, 0, 1), path)
    return path


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("out_dir", type=Path)
    main(ask.parse_args().out_dir)
