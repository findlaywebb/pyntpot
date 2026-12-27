"""Thirty-four eggs of British birds at one scale, after the plates of W. C. Hewitson, 1846.

Every length and breadth is Howard Saunders's, 1899, and so are the colours, which he gives in words: a sentence for
each egg, painted here as ground, under-marks and over-marks. The outline is drawn from the two
measures by Preston's curve, and how pointed each egg is, is the painter's. Hewitson's plates were lithographs
coloured by hand, so the roundness and the shadow are crayon grain and the colour is thin wash over it.

The measures are in `data/nature/eggs.json`; `natural-history.toml` says where they are from. It takes
`size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/birds_eggs.py out/`; it writes `out/birds-eggs.png`.
"""

import dataclasses
import json
from pathlib import Path

import numpy as np
from egg_kit import Marks, Shell, egg_patch, marks_on
from egg_table import EGGS, Egg
from nature_kit import Patch, Plate, loose_ring, mixed, paint, soft_noise, write
from painting_kit import paint_from_command

from pyntpot.ink import (
    Colour,
    PaperStyle,
    Pen,
    WashOptions,
    blurred,
    hatch,
    ink_lines,
    ramp,
    ruled,
    save_image,
    tint,
    wash,
)
from pyntpot.letters import ENGRAVED, PENCILLED, Setting

#: The picture's width and height in pixels, and how many of them an inch of egg is.
SIZE, HIGH = 3400, 2660
INCH = 200.0
MM = INCH / 25.4
SEED = 46
DATA = Path(__file__).parent / "data" / "nature" / "eggs.json"
#: The crayon's grey, the shadow's, and the ink.
CRAYON, SHADOW, INK = "#4b4340", "#5a5552", "#2b211a"
TITLE = "EGGS OF BRITISH BIRDS."
NOTE = "After the plates of W. C. Hewitson, 1846. The length and breadth of each, in millimetres, from H. Saunders, 1899."
#: How far round towards the shadow the outline has to be for the crayon to draw it: 0 is halfway, 1 is right in it.
TURNED = -0.15
#: The fewest points a stroke of the crayon is worth drawing with.
FEWEST = 4
#: How the ground is washed on, and how each touch of a marking is.
WASH = WashOptions(wobble=1.6, dry=0.8, rim_px=5.0, gran=0.22, uneven=0.25, tooth=0.42)
TOUCH = WashOptions(wobble=0.8, dry=0.5, rim_px=2.4, gran=0.25, uneven=0.25, tooth=0.25)
#: A plate printed on smooth, pale paper that has yellowed and spotted a little.
PAPER = PaperStyle(
    paper_hex=Colour("#f0e9da"),
    paper_tooth=0.06,
    paper_foxing=0.14,
    paper_worn=0.10,
    paper_vignette=0.02,
)


def _shaped(egg: Egg, sizes: dict[str, tuple[float, float]]) -> Shell:
    """The egg as a solid, at the size the Manual gives it."""
    long, broad = sizes[egg.bird]
    x, y = egg.at
    return Shell(
        x=x,
        y=y,
        length=long * INCH,
        breadth=broad * INCH,
        blunt=egg.blunt,
        oblong=egg.oblong,
        turn_deg=egg.turn,
    )


def _shadow(patch: Patch, shell: Shell, cover: np.ndarray, seed: int) -> None:
    """The shadow the egg throws on the paper, down and to the right: crayon, darkest where the two touch."""
    scale = patch.sheet.scale
    drop = shell.breadth * np.array([0.13, 0.15])
    ring = shell.outline()
    far = blurred(
        patch.filled([ring * 0.94 + 0.06 * np.array(shell.middle) + drop]),
        shell.breadth * 0.085 * scale,
    )
    near = blurred(patch.filled([ring + drop * 0.30]), shell.breadth * 0.028 * scale)
    uneven = 1 + 0.22 * soft_noise(patch, 60, seed)
    tone = np.clip((0.40 * far**1.2 + 0.40 * near**1.5) * uneven, 0, 0.86) * (1 - cover)
    grain = tint(tone.astype(np.float32), patch.sheet, kind="crayon", angle=0.9, seed=seed)
    patch.glaze([paint(grain * 0.80, SHADOW), paint(blurred(tone, 3 * scale) * 0.16, "indigo")])


def _colour(patch: Patch, shell: Shell, egg: Egg, seed: int) -> None:
    """The ground: one thin wash that wanders over the crayon's edge and stops short of it."""
    rng = np.random.default_rng(seed)
    loose = loose_ring(
        shell.outline() + rng.normal(0, 0.9, 2), min(4.2, shell.breadth * 0.026), seed
    )
    x, y = patch.grid()
    down = np.clip(
        (y - shell.y) / shell.length * 0.30 + (x - shell.x) / shell.length * 0.14, -0.3, 0.3
    )
    body = np.clip(0.92 + down + 0.12 * soft_noise(patch, 90, seed + 1), 0.4, 1.3).astype(
        np.float32
    )
    laid = wash(patch.filled([loose]), patch.sheet, body=body * 0.72, pool=0.24, options=WASH)
    patch.glaze(mixed(laid, egg.ground))


def _mark(patch: Patch, shell: Shell, marks: Marks, seed: int) -> None:
    """One kind of marking, each touch of it wet enough to darken at its edge."""
    laid = marks_on(shell, marks, MM, seed)
    if marks.kind == "spot":
        dens = patch.filled(laid) * np.clip(0.86 + 0.3 * soft_noise(patch, 6, seed), 0.4, 1)
    elif marks.kind == "blotch":
        body = np.clip(0.80 + 0.30 * soft_noise(patch, 14, seed), 0.3, 1.0).astype(np.float32)
        dens = wash(patch.filled(laid), patch.sheet, body=body, pool=0.30, options=TOUCH)
    else:
        thick = 0.34 if marks.kind == "scrawl" else 0.42
        width = thick * MM * (shell.breadth / (50 * MM)) ** 0.45
        pen = dataclasses.replace(
            Pen.pointed(max(width, 1.1)), swell=0.6, vary=0.5, lift_px=22, lift_to=0.1
        )
        dens = patch.inked(laid, pen, seed=seed)
    patch.glaze(mixed(dens * patch.filled([shell.outline()]), marks.mix))


def _model(patch: Patch, shell: Shell, egg: Egg, seed: int) -> None:
    """The crayon that makes it round: grain, then strokes round the form, and a broken line on its dark side."""
    scale = patch.sheet.scale
    dark, gleam = shell.shade(*patch.grid())
    cover = patch.filled([shell.outline()])
    fine = min(1.0, 0.45 + shell.breadth / 520)
    tone = ramp(dark, 0.04, 1.0) ** 0.9 * cover * (1 + 0.2 * soft_noise(patch, 40, seed))
    # A white shell throws the light about, so its dark side is never as dark as a coloured one's.
    depth = 0.66 + 0.34 * min(sum(egg.ground.values()) / 0.3, 1)
    tone = np.clip(tone * depth, 0, 1).astype(np.float32)
    grain = tint(tone * fine, patch.sheet, kind="crayon", grain_px=0.95, angle=0.7, seed=seed)
    strokes = _begun_unevenly(
        hatch(
            np.clip(tone - 0.07, 0, 1),
            angle=shell.round_it(*patch.grid()),
            spacing_px=(3.4 * scale, 11 * scale),
            length_px=max(shell.breadth * 0.42, 26) * scale,
            seed=seed,
        ),
        tone,
        reach=min(60.0, shell.breadth * 0.2) * scale,
        seed=seed,
    )
    crayon = dataclasses.replace(Pen.crayon(1.5), ink=0.6, vary=0.3, lift_to=0.1)
    thin = [np.sin(np.linspace(0.06, np.pi - 0.06, 9)) ** 0.7] * len(strokes)
    worked = ink_lines(strokes, crayon, patch.sheet, seed=seed, widths=thin)
    ring = np.concatenate([shell.outline()] * 2)
    out = ring - np.array(shell.middle)
    away = out @ np.array([0.62, 0.78]) / np.hypot(*out.T)
    line = patch.inked(_runs(ring, away > TURNED), Pen.crayon(1.7), seed=seed) * 0.75
    drawn = np.maximum(np.maximum(grain * 0.62, worked * 0.62 * fine), line)
    patch.glaze(
        [
            paint(tone * 0.14 * depth, "burnt_sienna"),
            paint(tone * 0.11, "indigo"),
            paint(drawn, CRAYON),
        ]
    )
    if egg.gloss:
        broken = np.clip(gleam * cover * (0.8 + 0.4 * soft_noise(patch, 9, seed)), 0, 1)
        patch.glaze([paint(broken * egg.gloss * 0.85, "chinese_white")])


def _begun_unevenly(
    strokes: list[np.ndarray], tone: np.ndarray, reach: float, seed: int
) -> list[np.ndarray]:
    """Strokes that each begin somewhere else at their lighter end, up to `reach` pixels in, as no hand starts in a line."""
    rng = np.random.default_rng(seed)
    out = []
    for stroke in strokes:
        ends = [
            tone[int(y), int(x)]
            for x, y in np.clip(stroke[[0, -1]], 0, np.array(tone.shape[::-1]) - 1)
        ]
        line = stroke if ends[0] <= ends[1] else stroke[::-1]
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        kept = line[(run >= rng.uniform(0, reach)) & (run <= run[-1] - rng.uniform(0, reach / 4))]
        if len(kept) >= FEWEST:
            out.append(kept)
    return out


def _runs(ring: np.ndarray, kept: np.ndarray) -> list[np.ndarray]:
    """The longest stretch of a ring, given twice over, whose points are kept."""
    breaks = np.flatnonzero(np.diff(kept.astype(int)))
    pieces = [piece for piece in np.split(np.arange(len(ring)), breaks + 1) if kept[piece[0]]]
    return [ring[max(pieces, key=len)]]


def paint_egg(plate: Plate, egg: Egg, sizes: dict[str, tuple[float, float]], seed: int) -> None:
    """One egg: its shadow, its colour, its marks, and then the crayon over them all."""
    shell = _shaped(egg, sizes)
    patch = egg_patch(plate, shell)
    _shadow(patch, shell, patch.filled([shell.outline()]), seed)
    _colour(patch, shell, egg, seed + 1)
    for n, marks in enumerate(egg.marks):
        _mark(patch, shell, marks, seed + 10 + n)
    _model(patch, shell, egg, seed + 2)


def _words(sizes: dict[str, tuple[float, float]]) -> tuple[list[Setting], list[Setting]]:
    """What is engraved on the plate, and what somebody has since pencilled on it."""
    engraved: list[Setting] = []
    pencilled: list[Setting] = []
    for n, egg in enumerate(EGGS):
        shell = _shaped(egg, sizes)
        ring = shell.outline()
        x, foot = shell.x + shell.breadth * 0.03 + egg.aside, float(ring[:, 1].max()) + 52
        name = Setting(egg.bird, 31, anchor=(x, foot), align="middle", face="engraver-italic")
        long, broad = (round(inches * 25.4) for inches in sizes[egg.bird])
        size = Setting(
            f"{long} \u00d7 {broad}",
            23,
            anchor=(x, foot + 33),
            align="middle",
            face="engraver-roman",
        )
        engraved += [name, size]
        corner = (float(ring[:, 0].max()) - 6, float(ring[:, 1].min()) + 12)
        pencilled.append(Setting(str(n + 1), 34, anchor=corner, face="notebook-cursive"))
    title = Setting(
        TITLE,
        62,
        anchor=(SIZE / 2, HIGH - 150),
        align="middle",
        tracking=0.12,
        face="engraver-roman",
    )
    note = Setting(NOTE, 27, anchor=(SIZE / 2, HIGH - 92), align="middle", face="engraver-italic")
    return [*engraved, title, note], pencilled


def _rule(plate: Plate) -> list[Setting]:
    """Fifty millimetres at the scale of the eggs, ruled in the corner, and the figures along it."""
    x, y = SIZE - 170 - 50 * MM, HIGH - 118
    ends = [np.array([[x, y], [x + 50 * MM, y]])]
    ticks = [
        np.array([[x + n * MM, y], [x + n * MM, y - (20 if n % 10 == 0 else 11)]])
        for n in range(0, 51, 5)
    ]
    window = plate.patch(x - 20, y - 40, x + 50 * MM + 20, y + 20)
    drawn = window.inked(
        ruled([*ends, *ticks], over_px=2.0, slack_px=0.4, seed=SEED), Pen.ruling(1.7), seed=SEED
    )
    window.glaze([paint(drawn * 0.9, INK)])
    figures = Setting("0", 22, anchor=(x, y + 30), align="middle", face="engraver-roman")
    others = [
        dataclasses.replace(figures, text=str(n), anchor=(x + n * MM, y + 30))
        for n in (10, 20, 30, 40)
    ]
    return [
        figures,
        *others,
        dataclasses.replace(figures, text="50 mm", anchor=(x + 50 * MM + 14, y + 30)),
    ]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the plate."""
    read = json.loads(DATA.read_text(encoding="utf-8"))
    sizes = {one["bird"]: (one["length_in"], one["breadth_in"]) for one in read}
    plate = Plate.blank(SIZE, HIGH, scale=size / SIZE, seed=SEED, style=PAPER)
    for n, egg in enumerate(EGGS):
        paint_egg(plate, egg, sizes, seed=SEED + 100 * n)
    engraved, pencilled = _words(sizes)
    write(plate, [*engraved, *_rule(plate)], ENGRAVED, seed=SEED)
    write(plate, pencilled, dataclasses.replace(PENCILLED, strength=0.7), seed=SEED)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "birds-eggs.png"
    save_image(np.clip(plate.image, 0, 1), path, seed=SEED)
    return path


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
