"""A sliced agate: some fifty bands of colour round a hollow of quartz crystals.

An agate grows inward, one skin on another, so each band follows the one outside it. Here a
band is every pixel whose depth from the stone's edge lies between two numbers, and so is every
crystal's face: the stone is one raster of labels, and `wash_cells` lays each label as a wash
with a pooled edge of its own. The bands' widths are uneven on purpose, narrow ones in runs.

The hollow's crystals are the points of a random scatter, each owning the pixels nearest to it,
split in two so that one face catches the light. They darken toward the middle, where the hollow
is deepest.

It takes `size=`, the picture's width and height in pixels. Run it with
`uv run python examples/pictures/agate.py out/`; it writes `out/agate.png`.
"""

from pathlib import Path

import numpy as np
from painting_kit import Page, depth, layer, paint_from_command

from pyntpot.ink import Sheet, WashOptions, blurred, filled, ramp, wash, wash_cells

#: The picture's width and height, in pixels.
SIZE = 1800
SEED = 7
#: The pigments the stone is painted with, in the order of the columns of a body table.
PIGMENTS = (
    "burnt_sienna",
    "raw_sienna",
    "yellow_ochre",
    "cerulean",
    "ultramarine",
    "indigo",
    "perylene_maroon",
)
#: The stone's colours from the rind in: the depth a zone ends at, and the paints its bands take in turn.
ZONES: tuple[tuple[float, tuple[tuple[str, float], ...]], ...] = (
    (0.05, (("perylene_maroon", 0.80), ("burnt_sienna", 0.95))),
    (0.15, (("burnt_sienna", 0.80), ("raw_sienna", 0.70), ("burnt_sienna", 0.42))),
    (
        0.30,
        (
            ("yellow_ochre", 0.20),
            ("raw_sienna", 0.46),
            ("yellow_ochre", 0.05),
            ("burnt_sienna", 0.34),
        ),
    ),
    (0.52, (("cerulean", 0.46), ("indigo", 0.62), ("cerulean", 0.10), ("ultramarine", 0.72))),
    (
        0.70,
        (
            ("ultramarine", 0.10),
            ("indigo", 0.92),
            ("cerulean", 0.22),
            ("ultramarine", 0.80),
            ("cerulean", 0.03),
        ),
    ),
    (9.00, (("ultramarine", 0.38), ("cerulean", 0.04), ("indigo", 0.55), ("cerulean", 0.02))),
)
#: How deep the hollow starts, and how many crystals line it.
HOLLOW, CRYSTALS = 0.74, 190
#: Half the width of the dark line round the hollow, as a depth.
LIP = 0.004


def _outline(size: int) -> np.ndarray:
    """The stone's edge: a lopsided oval with a few flat sides."""
    a = np.linspace(0, 2 * np.pi, 900, endpoint=False)
    r = 0.97 + 0.075 * np.cos(2 * a - 0.9) + 0.05 * np.cos(3 * a + 0.6) + 0.03 * np.cos(5 * a + 2.0)
    r += 0.012 * np.sin(11 * a + 1.0) + 0.006 * np.sin(23 * a) + 0.004 * np.sin(41 * a + 2.2)
    return size * np.c_[0.495 + 0.43 * r * np.cos(a), 0.5 + 0.41 * r * np.sin(a)]


def _bands(rng: np.random.Generator) -> np.ndarray:
    """How deep each band starts, from the rind to the hollow."""
    edges = [0.0]
    while edges[-1] < HOLLOW:
        edges.append(
            edges[-1]
            + rng.choice([0.007, 0.011, 0.018, 0.03, 0.045], p=[0.3, 0.3, 0.2, 0.12, 0.08])
        )
    return np.array(edges[1:-1])


def _paint(name: str, body: float) -> np.ndarray:
    """One row of a body table."""
    return np.array([body if name == p else 0.0 for p in PIGMENTS])


def _band_colours(edges: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """The body table of the bands: each takes the next paint of its zone, a little stronger or weaker."""
    rows = []
    for nth, start in enumerate([0.0, *edges]):
        paints = next(paints for end, paints in ZONES if start < end)
        rows.append(_paint(*paints[nth % len(paints)]) * rng.uniform(0.95, 1.3))
    return np.array(rows)


def _crystals(
    deep: np.ndarray, sheet: Sheet, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """The hollow as two faces a crystal: the labels from 1, and the body table."""
    y, x = np.nonzero(deep >= HOLLOW)
    pick = rng.choice(len(y), CRYSTALS, replace=False)
    owner, nearest = np.zeros(len(y), int), np.full(len(y), np.inf)
    lean = rng.uniform(0, 2 * np.pi, CRYSTALS)
    for nth, (cx, cy) in enumerate(zip(x[pick], y[pick], strict=True)):
        away = (x - cx) ** 2 + (y - cy) ** 2
        owner[away < nearest] = nth
        nearest = np.minimum(nearest, away)
    lit = (x - x[pick][owner]) * np.cos(lean[owner]) + (y - y[pick][owner]) * np.sin(
        lean[owner]
    ) > 0
    labels = np.zeros((sheet.h, sheet.w), int)
    labels[y, x] = 1 + 2 * owner + lit
    dark = ramp(deep[y[pick], x[pick]], 0.80, 1.0)[:, None]
    shade = rng.uniform(0, 1, (CRYSTALS, 2)) ** 2.2 * (0.10, 0.34) + (0.02, 0.06)
    shade = np.clip(shade * (1 + 1.4 * dark) + dark * (0.10, 0.34), 0, 1).ravel()
    body = shade[:, None] * _paint("indigo", 0.75) + shade[:, None] * _paint("ultramarine", 0.45)
    return labels, body


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the agate into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width and height in pixels.

    Returns:
        The path of the image, `agate.png`.
    """
    rng = np.random.default_rng(SEED)
    page = Page.blank(size, size, seed=SEED, wet_share=0.35)
    sheet, k = page.sheet, size / SIZE
    outline = _outline(size)
    stone = filled([outline], w=size, h=size)
    inward = depth(outline, size, size)
    x, y = page.grid()
    # The bands follow the rind at first and then a hollow that sits off its middle.
    off = np.hypot((x / size - 0.455) / 0.40, (y / size - 0.53) / 0.31)
    deep = 0.62 * inward / inward[stone > 0].max() + 0.46 * (1 - np.clip(off, 0, 1.15))
    deep += 0.05 * (sheet.noise(260 * k, 3) - 0.5) + 0.016 * (sheet.noise(50 * k, 3) - 0.5)
    deep -= deep[stone > 0].min()
    deep = deep / np.quantile(deep[stone > 0], 0.998)
    edges = _bands(rng)
    labels = np.where(stone > 0, 1 + np.searchsorted(edges, deep), 0)
    faces, face_body = _crystals(np.where(stone > 0, deep, 0), sheet, rng)
    bands = len(edges) + 1
    labels = np.where(faces > 0, faces + bands, labels)
    body = np.concatenate([_band_colours(edges, rng), face_body])
    options = WashOptions(wobble=1.0, dry=0.7, rim_px=5 * k, gran=0.34, uneven=0.45)
    washes = wash_cells(labels, sheet, body=body, pool_share=0.5, options=options)
    # The whole stone is glazed once more, so that it is one thing and is darker at its rim.
    whole = wash(stone, sheet, body=0.05, pool=0.4, options=WashOptions(rim_px=26 * k, uneven=0.9))
    lip = (np.abs(deep - HOLLOW) < LIP) & (stone > 0)
    shadow = blurred(np.where(faces > 0, np.exp(-(deep - HOLLOW) / 0.03), 0), 4 * k)
    glazes = [
        layer(whole, "burnt_sienna"),
        layer(0.5 * shadow, "indigo"),
        layer(0.5 * blurred(lip, 1), "indigo"),
    ]
    page = page.glaze([layer(d, p) for d, p in zip(washes, PIGMENTS, strict=True)] + glazes)
    return page.write(out_dir / "agate.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
