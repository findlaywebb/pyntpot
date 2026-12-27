"""Light on dark paper: a Moon in chalk and body colour, or the six toned papers side by side.

The script of the guide "Paint light on dark paper". Two figures, selected by `figure=`:

- `moon`: a waxing Moon on the `night` paper. Its light is drawn as the pressure of a stick of
  pastel, the glow round it is rubbed with a finger, and the stars are drops of Chinese white.
- `papers`: the six of `PAPERS`, each with the same small Moon in chalk over the six body colours,
  a stroke of pastel above and a wash of gouache below. The paper's name is lettered under it.

The Moon is a ball lit from the right with a few soft dark patches. It is not a map of the real one.

Public names it uses: from `pyntpot.ink`, `PAPERS`, `Sheet`, `Canvas`,
`PigmentLayer`, `WashOptions`, `blurred`, `composite`, `filled`, `paper_plate`, `pastel`, `pigment`, `ramp`,
`rgb`, `save_image`, `spatter` and `wash`; from `pyntpot.letters`, `Setting` and `write_over`;
and `GridSpec` and `grid_paper` from `labelled_grid.py`.

Run it with `uv run python examples/how_to_dark_paper.py out/`; it writes
`out/dark-paper-moon.png`.
"""

import argparse
import logging
from pathlib import Path

import numpy as np
from labelled_grid import GridSpec, grid_paper

from pyntpot.ink import (
    PAPERS,
    Canvas,
    PigmentLayer,
    Sheet,
    WashOptions,
    blurred,
    composite,
    filled,
    paper_plate,
    pastel,
    pigment,
    ramp,
    rgb,
    save_image,
    spatter,
    wash,
)
from pyntpot.letters import Setting, write_over

logger = logging.getLogger(__name__)

#: The figures, the guide's own first.
FIGURES: tuple[str, ...] = ("moon", "papers")
#: Each figure's width, and the Moon's height, in pixels.
W, H = 720, 480
#: The seed of the papers, the powder and the stars.
SEED = 9
#: The pigments that cover, palest first.
BODY_COLOURS: tuple[str, ...] = (
    "titanium_white",
    "chinese_white",
    "lead_white",
    "naples_yellow",
    "blue_verditer",
    "potters_pink",
)


def laid(density: np.ndarray, name: str) -> PigmentLayer:
    """Return a layer of a named pigment, at its own transparency."""
    paint = pigment(name)
    return density, rgb(paint.colour), paint.transparency or 0.0


def moonlight(sheet: Sheet, x: float, y: float, radius: float) -> tuple[np.ndarray, np.ndarray]:
    """Return a Moon's disc as a mask, and how brightly each pixel of it is lit, in 0 to 1."""
    turn = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    disc = filled(
        [np.c_[x + radius * np.cos(turn), y + radius * np.sin(turn)]], w=sheet.w, h=sheet.h
    )
    down, right = (np.mgrid[0 : sheet.h, 0 : sheet.w] - np.array([y, x])[:, None, None]) / radius
    toward = np.sqrt(np.clip(1 - right**2 - down**2, 0, 1))
    lit = np.clip(0.80 * right - 0.25 * down + 0.45 * toward, 0, 1)
    seas = ramp(blurred(sheet.noise(0.9 * radius, 4), 0.04 * radius), 0.48, 0.66)
    return disc, (lit * (1 - 0.55 * seas)).astype(np.float32)


def moon() -> np.ndarray:
    """Paint the guide's picture: a Moon, its glow and some stars on the `night` paper."""
    night = PAPERS["night"]
    sheet = Sheet(w=W, h=H, gran_px=4.0, seed=SEED, damp=0.0)
    paper = paper_plate(sheet, Canvas.pixels(w=W, h=H), night)

    disc, light = moonlight(sheet, 0.56 * W, 0.47 * H, 0.31 * H)
    ground = pastel(disc, sheet, pressure=0.65 * light, rub=0.9, rub_angle=1.2, seed=1)
    lights = pastel(disc, sheet, pressure=np.clip(1.15 * light - 0.35, 0, 1), rub=0.2, seed=2)

    everywhere = np.ones((H, W), np.float32)
    glow = np.clip(0.9 * blurred(disc * light, 0.12 * H), 0, 1)
    haze = pastel(everywhere, sheet, pressure=glow, rub=0.9, rub_angle=1.2, seed=3)

    drops = spatter(w=W, h=H, count=150, size_px=(1.2, 3.6), seed=SEED) * (1 - disc)
    stars = wash(drops, sheet, body=0.85, pool=0.1, options=WashOptions(wobble=0.5, dry=1.0))

    return composite(
        [
            laid(haze * (1 - disc), "blue_verditer"),
            laid(ground * disc, "lead_white"),
            laid(lights * disc, "chinese_white"),
            laid(stars, "titanium_white"),
        ],
        paper,
        night,
    )


def on_a_paper(name: str, w: int, h: int, seed: int) -> np.ndarray:
    """Paint one paper with a Moon in chalk and the six body colours, as sticks and as washes."""
    style = PAPERS[name]
    sheet = Sheet(w=w, h=h, gran_px=4.0, seed=seed, damp=0.0)
    disc, light = moonlight(sheet, 0.5 * w, 0.36 * h, 0.27 * h)
    layers = [laid(pastel(disc, sheet, pressure=0.85 * light), "chinese_white")]
    room = w / (len(BODY_COLOURS) + 1)
    y, x = np.mgrid[0:h, 0:w]
    for i, paint in enumerate(BODY_COLOURS, start=1):
        column = np.abs(x - i * room) < 0.36 * room
        stick, brush = (
            blurred(column & (np.abs(y - at * h) < 0.055 * h), 1.0) for at in (0.76, 0.90)
        )
        layers.append(laid(pastel(stick, sheet, pressure=0.6, seed=i), paint))
        layers.append(laid(wash(brush, sheet, body=0.6, pool=0.1), paint))
    return composite(layers, paper_plate(sheet, Canvas.pixels(w=w, h=h), style), style)


def papers() -> np.ndarray:
    """Paint the six papers in two rows, each with its name under it."""
    spec = GridSpec(width=W, cols=3, rows=2, cell_h=210, left=14, top=14, gap=34, pad_bottom=38)
    page = grid_paper(Sheet(w=W, h=spec.height, gran_px=4.0, seed=SEED)).copy()
    names = []
    boxes = [box for row in spec.boxes() for box in row]
    for i, (name, (x, y, w, h)) in enumerate(zip(PAPERS, boxes, strict=True)):
        page[y : y + h, x : x + w] = on_a_paper(name, w, h, SEED + i)
        names.append(Setting(name, 17, anchor=(x + w / 2, y + h + 21), align="middle"))
    return write_over(page, names, gran_px=4.0, seed=SEED)


def main(out_dir: Path, figure: str = "moon") -> Path:
    """Paint one figure, write it into `out_dir` as `dark-paper-<figure>.png` and return that path.

    Raises:
        ValueError: When `figure` is not one of `FIGURES`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"dark-paper-{figure}.png"
    save_image(moon() if figure == "moon" else papers(), path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint light on dark paper and write a PNG.")
    parser.add_argument("out_dir", type=Path, help="the directory the PNG is written into")
    parser.add_argument("--figure", choices=FIGURES, default="moon", help="the figure to paint")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir, args.figure)
