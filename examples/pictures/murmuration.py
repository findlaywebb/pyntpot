"""Starlings over a marsh at dusk: fourteen thousand birds as one turning ribbon.

A murmuration looks like cloth because it is a thin sheet of birds seen from the side: where the
sheet turns edge on the birds pile up and it goes dark, and where it turns to face you it thins.
So the flock here is a ribbon that twists as it goes. Each bird is a random point of the ribbon,
seen flat, and is one short pen stroke with its wings a little raised; `ink_lines` inks them all.

The sky is four washes graded by a field each, laid together so they glaze. The bars of cloud
are drops of a second colour let run into it while it is wet, with `charge`. The marsh is left
pale where water lies in it, and the reeds are pen strokes that thin toward their tips.

It takes `size=`, the picture's width in pixels; the picture is three fifths as high. Run it with
`uv run python examples/pictures/murmuration.py out/`; it writes `out/murmuration.png`.
"""

from pathlib import Path

import numpy as np
from painting_kit import Page, layer, paint_from_command

from pyntpot.ink import (
    PigmentLayer,
    WashOptions,
    blurred,
    brush_from_id,
    charge,
    ink_lines,
    ramp,
    wash,
)

#: The picture's width in pixels.
SIZE = 2200
SEED = 3
BIRDS, REEDS = 14000, 380
#: The share of the reeds with a seed head.
SEEDED = 0.3
#: Where the horizon lies, as a share of the height, and where the sun has just gone.
HORIZON, SUNSET = 0.80, 0.66
#: The bare margin, as a share of the width.
MARGIN = 0.03
#: Soft, even washes, as a big sky wants.


def _sky(page: Page, box: np.ndarray, rng: np.random.Generator) -> list[PigmentLayer]:
    """The dusk: gold at the horizon, rose above it, blue at the top, and bars of cloud."""
    x, y = page.grid()
    w, h = page.sheet.w, page.sheet.h
    up = np.clip(1 - y / (HORIZON * h), 0, 1)
    near = np.exp(-(((x / w - SUNSET) / 0.34) ** 2))
    gold = 0.16 + 0.40 * np.exp(-((up / 0.20) ** 2)) * (0.45 + 0.75 * near)
    rose = 0.30 * np.exp(-(((up - 0.24) / 0.16) ** 2)) * (0.6 + 0.5 * near)
    blue = 0.42 * ramp(up, 0.22, 1.05)
    dark = 0.26 * ramp(up, 0.55, 1.15)
    bars = np.zeros_like(x)
    for _ in range(15):
        cx, cy = rng.uniform(0.05, 0.95), rng.uniform(0.10, 0.42)
        long, thin = rng.uniform(0.05, 0.20), rng.uniform(0.002, 0.006)
        wave = 0.006 * np.sin(x / w * rng.uniform(18, 40) + rng.uniform(0, 6))
        bar = np.exp(-(((x / w - cx) / long) ** 4) - ((up - cy + wave) / thin / 1.6) ** 2)
        # One stroke of a loaded brush, as wet at its edge as in its middle.
        bars = np.maximum(bars, ramp(bar, 0, 0.02) * rng.uniform(0.4, 1.0))
    cloud = charge(bars * box, page.sheet, reach_px=0.010 * w, wet=box, seed=SEED, feather=0.8)
    lit = np.roll(cloud, round(0.008 * h), axis=0) * box
    options = WashOptions(gran=0.16, tooth=0.16, uneven=0.5, rim_px=8 * page.sheet.w / SIZE)
    return [
        layer(wash(box, page.sheet, body=gold, pool=0.03, options=options), "yellow_ochre"),
        layer(wash(box, page.sheet, body=rose, pool=0.0, options=options), "quinacridone_rose"),
        layer(wash(box, page.sheet, body=blue, pool=0.10, options=options), "cerulean"),
        layer(wash(box, page.sheet, body=dark, pool=0.10, options=options), "ultramarine"),
        layer(0.34 * cloud, "ultramarine"),
        layer(0.30 * lit, "quinacridone_rose"),
        layer(0.16 * cloud, "indigo"),
    ]


def _flock(w: int, h: int, rng: np.random.Generator) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """Every bird as a stroke of three points, wing tip to wing tip, and its widths."""
    along = rng.beta(1.9, 1.6, BIRDS)
    across = rng.uniform(-1, 1, BIRDS) + rng.normal(0, 0.10, BIRDS)
    # A few have broken away.
    across[: BIRDS // 60] *= 1.7
    turn = 0.3 + 8.4 * along + 0.8 * np.sin(5.2 * along)
    half = 0.115 * np.sin(np.pi * np.clip(along, 0.03, 0.97)) ** 0.6
    half *= 0.80 + 0.40 * np.sin(4.5 * along + 1.2)
    # The sheet is bowed as well as turned, so it folds over itself along its edges.
    bow = 0.42 * np.sin(2.6 * across + 9 * along) + rng.normal(0, 0.10, BIRDS)
    side = half * (across * np.cos(turn) + bow * np.sin(turn))
    away = across * np.sin(turn) - bow * np.cos(turn)
    # The path the ribbon is flown along, and the way it runs at each bird.
    px = 0.12 + 0.68 * along + 0.05 * np.sin(6 * along)
    py = 0.255 - 0.095 * np.sin(5.4 * along - 0.5) + 0.05 * along
    dx = 0.68 + 0.30 * np.cos(6 * along)
    dy = -0.513 * np.cos(5.4 * along - 0.5) + 0.05
    speed = np.hypot(dx, dy)
    centre = np.c_[px - side * dy / speed, py + side * dx / speed] * w
    heading = np.arctan2(dy, dx) + 0.5 * away + rng.normal(0, 0.45, BIRDS)
    span = w * 0.0021 * (1 + 0.32 * away) * rng.uniform(0.65, 1.3, BIRDS)
    beat = rng.uniform(-0.5, 0.9, BIRDS)
    on = np.c_[np.cos(heading), np.sin(heading)] * (span * beat)[:, None]
    wing = np.c_[-np.sin(heading), np.cos(heading)] * span[:, None]
    clear = (centre > 0.045 * w).all(axis=1) & (centre < (0.955 * w, HORIZON * h - 0.01 * w)).all(
        axis=1
    )
    birds = np.stack([centre + wing - on, centre, centre - wing - on], axis=1)[clear]
    shape = (
        np.array([0.20, 0.78, 0.20])
        * (rng.uniform(0.5, 0.9, BIRDS) * (1 + 0.3 * away))[clear, None]
    )
    return list(birds), list(shape)


def _marsh(page: Page, box: np.ndarray) -> list[PigmentLayer]:
    """The far shore, the wet ground, and the water that holds the last of the light."""
    x, y = page.grid()
    w, h = page.sheet.w, page.sheet.h
    down = (y / h - HORIZON) / (1 - HORIZON)
    shore = (
        0.05 + 0.030 * np.sin(x / w * 9 + 1) + 0.018 * np.sin(x / w * 31) + 0.012 * page.sheet.fine
    )
    far = box * (down < 0) * (down > -shore)
    ground = box * (down >= 0)
    near = np.clip(down, 0, 1)
    # Pools lie flatter the further off they are, so the noise is read in rows squeezed together there.
    flow = page.sheet.noise(0.16 * w, 3)
    row = np.clip(h * (0.15 + 0.85 * np.sqrt(near)), 0, h - 1).astype(int)
    level = flow[row, x.astype(int)]
    channel = np.abs(x / w - (0.62 + 0.13 * np.sin(6.0 * np.sqrt(near)) - 0.18 * near))
    level += 0.55 * np.exp(-((channel / (0.03 + 0.10 * near)) ** 2))
    wet = blurred(ramp(level, 0.60, 0.66) * ground, 1.5)
    land = (1 - wet) * ground
    coat = WashOptions(gran=0.24, uneven=0.6, rim_px=7 * page.sheet.w / SIZE)
    return [
        layer(wash(far, page.sheet, body=0.42, pool=0.1, options=coat), "indigo"),
        layer(
            wash(ground, page.sheet, body=(0.26 + 0.26 * near) * land, pool=0.0, options=coat),
            "perylene_maroon",
        ),
        layer(
            wash(ground, page.sheet, body=(0.62 + 0.30 * near) * land, pool=0.0, options=coat),
            "indigo",
        ),
        layer(0.45 * wet * near, "quinacridone_rose"),
        layer(0.40 * wet * near**1.5, "ultramarine"),
    ]


def _reeds(w: int, h: int, rng: np.random.Generator) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """Reeds along the near edge, leaning one way, some with a seed head."""
    lines, widths = [], []
    for _ in range(REEDS):
        clump = rng.choice([0.08, 0.20, 0.33, 0.82, 0.92], p=[0.34, 0.22, 0.08, 0.10, 0.26])
        x = np.clip(rng.normal(clump, 0.05), MARGIN + 0.012, 1 - MARGIN - 0.03) * w
        tall = rng.gamma(9, 0.012) * h * (1.35 if clump < HORIZON else 1.0) * rng.uniform(0.5, 1.15)
        t = np.linspace(0, 1, 9)
        lean = rng.normal(0.16, 0.10) * tall
        stem = np.c_[x + lean * t**2.2, h * (1 - 0.052) - tall * t]
        lines.append(stem)
        widths.append(np.linspace(1.0, 0.25, 5) * rng.uniform(0.5, 1.1))
        if rng.random() < SEEDED:
            head = np.linspace(0, 1, 4)[:, None] * (0.12 * lean + 0.001 * w, -0.030 * h) + stem[-1]
            lines.append(head)
            widths.append(np.array([0.8, 2.6, 2.0, 0.4]) * rng.uniform(0.7, 1.1))
    return lines, widths


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the murmuration into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `murmuration.png`.
    """
    w, h = size, size * 3 // 5
    rng = np.random.default_rng(SEED)
    page = Page.blank(w, h, seed=SEED, wet_share=0.45)
    edge = MARGIN * w
    box = page.panel(edge, edge, w - edge, h - edge)
    page = page.glaze(_sky(page, box, rng))
    page = page.glaze(_marsh(page, box))
    pen = brush_from_id("MAJ6-e", 2.4 * w / SIZE)[0]
    birds, wings = _flock(w, h, rng)
    reeds, stems = _reeds(w, h, rng)
    flock = ink_lines(birds, pen, page.sheet, seed=SEED, widths=wings)
    grass = ink_lines(reeds, pen, page.sheet, seed=SEED + 1, widths=stems) * box
    page = page.glaze([layer(flock, "indigo", 0.25), layer(grass, "indigo", 0.25)])
    return page.write(out_dir / "murmuration.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
