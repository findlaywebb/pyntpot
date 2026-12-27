"""Fine wind, clear morning: a red mountain under bands of cloud, printed from eight blocks, after Hokusai.

It is our own cutting, from memory, of the composition of about 1830; nothing in it is copied from a scan, and it has
no cartouche, no signature and no seal, since those would be his.
"""

from pathlib import Path

import numpy as np
from block_print_kit import Press, along, bars, oval, ribbon
from painting_kit import Page, paint_from_command

from pyntpot.ink import Canvas, Colour, PaperStyle, Sheet, paper_plate

SEED = 36
#: The picture's full size, and the print's edges on it.
W, H = 3000, 2040
LEFT, TOP, RIGHT, BOTTOM = 105, 100, 2895, 1930
#: Where the cloud begins and ends, from the top; and the length past which a streak of snow forks.
CLOUD_TOP, CLOUD_FOOT, FORKS = 430.0, 1480.0, 130.0
#: How far up the slope the last tree stands.
THINNED = 960.0
#: The mountain against the sky: the long slope, the notched top, and the steep slope.
LONG = (
    (60, 1500),
    (420, 1412),
    (780, 1270),
    (1100, 1085),
    (1380, 868),
    (1590, 660),
    (1750, 468),
    (1846, 346),
)
SUMMIT = (
    (1846, 346),
    (1874, 318),
    (1904, 327),
    (1938, 306),
    (1972, 318),
    (2012, 302),
    (2052, 317),
    (2092, 310),
    (2124, 342),
)
STEEP = ((2124, 342), (2196, 486), (2316, 712), (2462, 925), (2640, 1110), (2940, 1322))


def ridge() -> np.ndarray:
    """The mountain's edge, from the left of the print to the right."""
    return np.concatenate([along(LONG, 90), np.array(SUMMIT[1:-1], float), along(STEEP, 70)])


def clouds(rng: np.random.Generator) -> list[np.ndarray]:
    """Thin bands of small scallops, close together low in the sky, running out under the frame."""
    shapes = []
    y = CLOUD_TOP
    while y < CLOUD_FOOT:
        low = (y - CLOUD_TOP) / (CLOUD_FOOT - CLOUD_TOP)
        x = LEFT - rng.uniform(0, 500)
        while x < RIGHT + 60:
            long = rng.gamma(2.2, 120) + 90
            if rng.random() < 0.38 + 0.42 * low:
                shapes += band(x, y + rng.normal(0, 9), long, rng.uniform(9, 19), rng)
            x += long + rng.gamma(1.5, 60) + 16
        y += rng.uniform(22, 44) * (1.45 - 0.65 * low)
    return shapes


def band(
    x: float, y: float, long: float, tall: float, rng: np.random.Generator
) -> list[np.ndarray]:
    """One band: scallops above a line and a few below, large in its middle and small at its ends."""
    shapes = []
    at = 0.0
    drift = rng.normal(0, 0.010)
    while at < long:
        share = np.sin(np.pi * np.clip(at / long, 0.02, 0.98)) ** 0.6
        wide = rng.uniform(17, 50) * (0.45 + 0.55 * share)
        high = tall * share * rng.uniform(0.7, 1.7)
        up = float(rng.choice((-0.34, 0.3), p=(0.72, 0.28)))
        shapes.append(oval(x + at, y + drift * at + up * high, wide, high + 3))
        at += rng.uniform(0.6, 0.95) * wide
    bends = np.linspace(0, long, 5)
    line = along([(x + b, y + drift * b + rng.normal(0, 2.6)) for b in bends], 24)
    shapes.append(ribbon(line, 0.6 * tall * np.sin(np.linspace(0.08, np.pi - 0.08, 24)) ** 0.7))
    return shapes


def snow(edge: np.ndarray, rng: np.random.Generator) -> list[np.ndarray]:
    """What is left in the gullies: thin streaks from the top that fork as they go down."""
    shapes = []
    for x in np.linspace(1868, 2106, 23) + rng.uniform(-6, 6, 23):
        out = (x - 1985) / 125
        starts = np.interp(x, edge[:, 0], edge[:, 1]) + rng.uniform(5, 60)
        long = min(rng.gamma(2.6, 80) * (1.2 - 0.45 * abs(out)) + 35, 430)
        shapes += streak((x, starts), out, long, rng.uniform(3.5, 13), rng)
    return shapes


def streak(
    start: tuple[float, float], out: float, long: float, wide: float, rng: np.random.Generator
) -> list[np.ndarray]:
    """One streak, wavering, widest near its head, and perhaps a fork of it."""
    t = np.linspace(0, 1, 12)
    lean = 0.62 * out * long
    x = start[0] + lean * t**1.3 + np.cumsum(rng.normal(0, 0.017 * long + 1.2, 12))
    line = np.stack([x, start[1] + long * t], axis=1)
    shape = wide * (0.35 + np.sin(np.pi * np.clip(1.25 * t + 0.1, 0, 1))) * (1 - 0.75 * t) + 1.5
    shapes = [ribbon(line, shape * rng.uniform(0.75, 1.25, 12))]
    if long > FORKS:
        at = int(rng.integers(3, 7))
        aside = float(rng.choice((-1.0, 1.0)) * rng.uniform(0.12, 0.3))
        shapes += streak(tuple(line[at]), out + aside, 0.45 * long, 0.5 * wide, rng)
    return shapes


def trees(edge: np.ndarray, rng: np.random.Generator) -> list[np.ndarray]:
    """Small upright ticks, close at the foot, then in clumps, then one by one, and smaller up the slope."""
    ticks = []
    y = BOTTOM + 6.0
    while y > THINNED:
        up = max((BOTTOM - y) / (BOTTOM - THINNED), 0.0)
        for x in np.arange(LEFT, RIGHT, 12.5) + rng.uniform(-6, 6):
            clump = np.sin(x / 173 + 1.3) + np.sin(x / 61 + y / 90) + 0.8 * np.sin(x / 29 - y / 47)
            if rng.random() > 0.84 * np.exp(-((up / (0.44 + 0.09 * clump)) ** 2.4)) + 0.006:
                continue
            at, foot = x + rng.uniform(-6, 6), y + rng.uniform(-8, 8)
            if foot > np.interp(at, edge[:, 0], edge[:, 1]) + 30:
                ticks.append(tick(at, foot, 1 - 0.55 * up, rng))
        y -= 17 - 5 * up
    return ticks


def tick(x: float, y: float, size: float, rng: np.random.Generator) -> np.ndarray:
    """One tree: a cut or two of the knife, wider at its foot."""
    tall, wide = rng.uniform(12, 27) * size, rng.uniform(4.5, 9) * size
    lean = rng.normal(0, 1.4)
    return np.array(
        [
            (x - wide / 2, y),
            (x + lean - 0.9, y - tall),
            (x + lean + 0.9, y - tall),
            (x + wide / 2, y + rng.uniform(-2, 2)),
        ]
    )


def main(out_dir: Path, size: int = W) -> Path:
    """Print it, `size` pixels wide, as `clear-morning.png` in a directory."""
    scale = size / W
    sheet = Sheet(w=size, h=round(H * scale), gran_px=4.0, seed=SEED, scale=scale)
    style = PaperStyle(
        paper_hex=Colour("#efe3c8"), paper_edge="aged", paper_vignette=0.2, paper_pulp=0.12
    )
    page = Page(sheet, style, paper_plate(sheet, Canvas.pixels(w=sheet.w, h=sheet.h), style))
    press = Press(page, line_px=21, seed=SEED)
    rng = np.random.default_rng(SEED)

    edge = ridge()
    frame = press.mask(
        [np.array([(LEFT, TOP), (RIGHT, TOP), (RIGHT, BOTTOM), (LEFT, BOTTOM)], float)]
    )
    ground = np.concatenate([edge, [(RIGHT + 60, H), (LEFT - 60, H)]])
    mountain = press.mask([ground]) * frame
    sky = frame - mountain
    lit = press.cut(sky * (1 - press.mask(clouds(rng))), finest_px=2.5)
    whole = press.cut(sky)
    body = press.cut(mountain * (1 - press.mask(snow(edge, rng))), finest_px=2.2)
    wood = press.cut(press.mask(trees(edge, rng)) * mountain)

    press.pull(lit, "azurite", 0.46, grain=0.45, baren=0.2)
    press.pull(whole, "indigo", 0.9 * press.wiped(TOP + 40, 420), grain=0.4)
    press.pull(body, "burnt_sienna", 0.62 * press.wiped(900, 1600, low=0.12), grain=0.35)
    press.pull(body, "malachite", 0.66 * press.wiped(1720, 1270), grain=0.3)
    press.pull(body, "indigo", 0.6 * press.wiped(340, 700), grain=0.3)
    press.pull(body, "indigo", 0.42 * press.wiped(BOTTOM + 40, 1610), grain=0.3)
    press.pull(wood, "indigo", 0.66, grain=0.2)
    border = press.mask(bars((LEFT, TOP, RIGHT, BOTTOM), wide=5.0, seed=SEED))
    t = np.linspace(0, 1, len(edge))
    swell = 3.7 + 1.3 * np.sin(11 * t) * np.sin(4.1 * t) + 0.7 * np.sin(37 * t)
    drawn = np.maximum(border, press.mask([ribbon(edge, swell)]) * frame)
    press.line(press.cut(drawn, finest_px=1.2), "indigo", 0.54)
    return press.finish(np.maximum(whole, body)).write(out_dir / "clear-morning.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", W)
