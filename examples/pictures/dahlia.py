"""A botanical plate of a dahlia, its petals set out by the golden angle.

Each petal of a dahlia opens about 137.5 degrees round from the one before it, which is a full
turn divided in the golden ratio: no two petals ever line up, and spirals appear that nobody
drew. Here petal `n` stands at `n` times that angle, further out and larger as `n` grows, and
is laid under every petal nearer the middle.

The flower is one raster of labels, so `wash_cells` paints all 233 petals at once, each with a
pooled edge. Two fields made from where a pixel lies in its own petal do the modelling: the wash
is dark where a petal goes under the next, and fine veins run along it. The leaves are washes
with a second colour charged into them while wet, and their veins are left dry.

It takes `size=`, the picture's width in pixels; the picture is four thirds as high. Run it with
`uv run python examples/pictures/dahlia.py out/`; it writes `out/dahlia.png`.
"""

import math
from pathlib import Path

import numpy as np
from painting_kit import Page, layer, paint_from_command
from PIL import Image, ImageDraw

from pyntpot.ink import (
    PigmentLayer,
    WashOptions,
    blurred,
    brush_from_id,
    charge,
    filled,
    ink_lines,
    ramp,
    wash,
    wash_cells,
)
from pyntpot.letters import Setting

#: The picture's width in pixels.
SIZE = 1500
SEED = 21
#: A Fibonacci number of petals, so that the last spirals close.
PETALS = 233
GOLDEN_ANGLE = math.pi * (3 - math.sqrt(5))
#: The flower's centre and its reach, as shares of the width.
CENTRE, REACH = (0.50, 0.475), 0.395
#: How much the flower is tipped back, as its height over its width.
TIPPED = 0.95
#: Each leaf: where it leaves the stem, its angle in degrees, its length and its width, as shares of the width.
LEAVES = (
    ((0.505, 1.03), -26.0, 0.40, 0.170),
    ((0.500, 1.06), 207.0, 0.42, 0.175),
    ((0.512, 1.18), -10.0, 0.30, 0.120),
)


def _petals(size: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The petals as labels from 1, the innermost first, and where each pixel lies in its own.

    Returns:
        The labels; how far along its petal each pixel is, 0 at the root and 1 at the tip; and
        how far across, from -1 to 1.
    """
    h = size * 4 // 3
    image = Image.new("I", (size, h))
    draw = ImageDraw.Draw(image)
    age = np.arange(PETALS + 1) / PETALS
    turn = np.arange(PETALS + 1) * GOLDEN_ANGLE + rng.normal(0, 0.03, PETALS + 1)
    long = size * (0.045 + 0.150 * age**0.75)
    wide = size * (0.021 + 0.060 * age**0.85) * rng.uniform(0.92, 1.08, PETALS + 1)
    root = np.maximum(size * REACH * age**0.60 - long, 0)
    s = np.linspace(0, 1, 28)
    half = np.sin(np.pi * s**0.68) ** 0.75 * (1 - 0.18 * s) / 2
    for n in range(PETALS, 0, -1):
        along, across = root[n] + s * long[n], half * wide[n]
        x, y = np.r_[along, along[::-1]], np.r_[across, -across[::-1]]
        c, d = math.cos(turn[n]), math.sin(turn[n])
        edge = np.c_[x * c - y * d, (x * d + y * c) * TIPPED] + np.multiply(CENTRE, size)
        draw.polygon([(float(a), float(b)) for a, b in edge], fill=n)
    labels = np.asarray(image, int)
    y, x = np.mgrid[0:h, 0:size].astype(np.float32)
    x, y = x - CENTRE[0] * size, (y - CENTRE[1] * size) / TIPPED
    c, d = np.cos(turn)[labels], np.sin(turn)[labels]
    along = np.clip((x * c + y * d - root[labels]) / long[labels], 0, 1)
    across = np.clip((y * c - x * d) / wide[labels] * 2, -1, 1)
    return labels, along.astype(np.float32), across.astype(np.float32)


def _flower(
    page: Page, k: float, rng: np.random.Generator
) -> tuple[np.ndarray, list[PigmentLayer]]:
    """The flower's mask and its washes: rose, maroon in the depths, and ochre at the lit tips."""
    labels, along, across = _petals(page.sheet.w, rng)
    age = np.linspace(0, 1, PETALS)
    body = np.stack(
        [
            np.clip(0.80 - 0.18 * age, 0, 1) * rng.uniform(0.75, 1.1, PETALS),
            np.clip(0.80 * (1 - age) ** 1.2 + 0.10, 0, 1) * rng.uniform(0.6, 1.2, PETALS),
        ],
        axis=1,
    )
    options = WashOptions(wobble=1.0, dry=0.6, rim_px=4 * k, gran=0.22, uneven=0.4)
    rose, maroon = wash_cells(
        labels, page.sheet, body=body, pool_share=0.55, gap_px=0.8 * k, options=options
    )
    flower = (labels > 0).astype(np.float32)
    under = (1 - along) ** 1.3
    keel = np.exp(-((across / 0.16) ** 2)) * ramp(along, 0.1, 0.4) * (1 - ramp(along, 0.75, 1.0))
    # Seven veins a petal, faint, running out before the tip.
    vein = np.clip(np.cos(across * 7 * np.pi), 0, 1) ** 6 * (1 - along) ** 0.8 * ramp(along, 0, 0.2)
    lit = np.exp(-(((along - 0.92) / 0.22) ** 2)) * (1 - np.abs(across)) * flower
    return flower, [
        layer(0.22 * lit, "yellow_ochre"),
        layer(
            rose * (0.20 + 1.05 * under + 0.22 * np.abs(across) ** 2 + 0.10 * keel),
            "quinacridone_rose",
        ),
        layer(maroon * (0.10 + 1.15 * under**1.4) + 0.55 * flower * under**4, "perylene_maroon"),
        layer(0.16 * vein * flower, "perylene_maroon"),
    ]


def _leaf(
    size: int, spec: tuple[tuple[float, float], float, float, float]
) -> tuple[np.ndarray, list[np.ndarray]]:
    """A leaf's toothed outline and its veins, the middle one first."""
    (x0, y0), degrees, long, wide = spec
    a, s = math.radians(degrees), np.linspace(0, 1, 90)
    side = 1 if math.cos(a) > 0 else -1
    # The leaf droops as it goes: its angle turns toward the ground.
    bend = a + side * 0.75 * s**1.5
    mid = np.c_[np.cumsum(np.cos(bend)), np.cumsum(np.sin(bend))] / len(s) * long + (x0, y0)
    out = np.c_[-np.sin(bend), np.cos(bend)]
    teeth = 1 + 0.13 * (1 - (s * 9) % 1) * ramp(s, 0.1, 0.25)
    half = 0.5 * wide * np.sin(np.pi * s**0.62) ** 0.95 * teeth * (1 - 0.1 * s)
    edge = np.r_[mid + out * half[:, None], (mid - out * half[:, None])[::-1]] * size
    veins = [mid * size]
    for i in range(8, 76, 9):
        for way in (1, -1):
            j = np.minimum(i + np.arange(0, 15, 3), 89)
            reach = np.linspace(0, 0.86, len(j)) ** 1.1
            veins.append((mid[j] + way * out[j] * (half[j] * reach)[:, None]) * size)
    return edge, veins


def _greenery(page: Page, k: float, flower: np.ndarray) -> list[PigmentLayer]:
    """The stem and three leaves, their veins left as dry paper, behind the flower."""
    size, sheet = page.sheet.w, page.sheet
    s = np.linspace(0, 1, 40)[:, None]
    stem = np.array([0.497, 0.74]) + s * (0.022, 0.51) + np.sin(s * 3.0) * (0.010, 0)
    drawn = [_leaf(size, spec) for spec in LEAVES]
    leaves = filled([edge for edge, _ in drawn], w=sheet.w, h=sheet.h)
    veins = [vein for _, each in drawn for vein in each]
    widths = [
        np.linspace(1.3, 0.35, 6) if len(v) > len(s) else np.linspace(0.55, 0.2, 5) for v in veins
    ]
    pen = brush_from_id("MAJ6-e", 4.0 * k)[0]
    dry = ink_lines(veins, pen, sheet, seed=SEED, widths=widths)
    stalk = ink_lines([stem * size], brush_from_id("MAJ6-e", 19 * k)[0], sheet, seed=2)
    cover = np.maximum(leaves, stalk) * (1 - blurred(flower, 1.5))
    clear = 1 - 0.75 * blurred(dry, 1)
    x, _ = page.grid()
    shade = np.exp(-(((x / size - 0.505) / 0.07) ** 2))
    green = wash(
        cover,
        sheet,
        body=0.52 + 0.10 * shade,
        pool=0.35,
        options=WashOptions(uneven=0.9, rim_px=6 * k),
    )
    spots = (sheet.noise(110 * k, 2) > np.quantile(sheet.coarse, 0.66)) * cover
    blue = charge(spots.astype(np.float32), sheet, reach_px=52 * k, wet=cover, seed=3)
    warm = charge(
        np.roll(spots, round(90 * k), axis=1).astype(np.float32) * cover,
        sheet,
        reach_px=40 * k,
        wet=cover,
        seed=4,
    )
    return [
        layer(green * clear, "sap_green"),
        layer(0.26 * blue * clear, "indigo"),
        layer(0.16 * warm * clear, "burnt_sienna"),
        layer(0.16 * shade * cover * clear, "indigo"),
    ]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the dahlia into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `dahlia.png`.
    """
    rng = np.random.default_rng(SEED)
    page = Page.blank(size, size * 4 // 3, seed=SEED, wet_share=0.6)
    k = size / SIZE
    flower, petals = _flower(page, k, rng)
    page = page.glaze(_greenery(page, k, flower) + petals)
    name = Setting("Dahlia", 62 * k, anchor=(0.072 * size, 1.225 * size), tracking=0.02)
    note = "233 petals, each 137.5° on from the last"
    page = page.letter([name], pen_px=2.6 * k)
    small = Setting(note, 26 * k, anchor=(0.075 * size, 1.262 * size), tracking=0.03)
    return page.letter([small], pen_px=1.3 * k).write(out_dir / "dahlia.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
