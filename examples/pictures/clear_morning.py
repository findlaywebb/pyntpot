"""Fine wind, clear morning: a red mountain under bands of cloud, printed from eight blocks, after Hokusai.

It is our own cutting, from memory, of the composition of about 1830; nothing in it is copied from a scan, and it has
no cartouche, no signature and no seal, since those would be his.
"""

from pathlib import Path

import numpy as np
from block_print_kit import Press, along, oval, ribbon
from painting_kit import Page, paint_from_command

from pyntpot.ink import Canvas, Colour, PaperStyle, Sheet, paper_plate

SEED = 36
#: The picture's full size, and the print's edges on it.
W, H = 3000, 2040
LEFT, TOP, RIGHT, BOTTOM = 105, 100, 2895, 1930
#: Where the cloud begins and ends, from the top; and the length past which a streak of snow forks.
CLOUD_TOP, CLOUD_FOOT, FORKS = 430.0, 1480.0, 170.0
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
    """Thin bands of small scallops, most of them low in the sky, running out under the frame."""
    shapes = []
    y = CLOUD_TOP
    while y < CLOUD_FOOT:
        low = (y - CLOUD_TOP) / (CLOUD_FOOT - CLOUD_TOP)
        x = LEFT - rng.uniform(0, 500)
        while x < RIGHT:
            long = rng.gamma(3.0, 130) + 160
            if rng.random() < 0.55 + 0.3 * low:
                shapes += band(x, y + rng.normal(0, 7), long, rng.uniform(13, 27), rng)
            x += long + rng.gamma(1.6, 90) + 30
        y += rng.uniform(34, 62) * (1.35 - 0.5 * low)
    return shapes


def band(
    x: float, y: float, long: float, tall: float, rng: np.random.Generator
) -> list[np.ndarray]:
    """One band: scallops along a line, large in its middle and small at its ends."""
    shapes = []
    at = 0.0
    drift = rng.normal(0, 0.012)
    while at < long:
        share = np.sin(np.pi * np.clip(at / long, 0.02, 0.98)) ** 0.6
        wide = rng.uniform(30, 74) * (0.45 + 0.55 * share)
        high = tall * share * rng.uniform(0.6, 1.25)
        shapes.append(
            oval(x + at, y + drift * at - 0.22 * high + rng.normal(0, 1.5), wide, high + 4)
        )
        at += 0.42 * wide
    line = along([(x, y), (x + long / 2, y + drift * long / 2), (x + long, y + drift * long)], 24)
    shapes.append(ribbon(line, 0.55 * tall * np.sin(np.linspace(0.08, np.pi - 0.08, 24)) ** 0.7))
    return shapes


def snow(edge: np.ndarray, rng: np.random.Generator) -> list[np.ndarray]:
    """What is left in the gullies: thin streaks from the top that fork as they go down."""
    shapes = []
    for x in np.sort(rng.uniform(1862, 2108, 17)):
        out = (x - 1985) / 125
        starts = np.interp(x, edge[:, 0], edge[:, 1]) + rng.uniform(6, 34)
        long = rng.gamma(4.0, 62) * (1.15 - 0.45 * abs(out)) + 40
        shapes += streak((x, starts), out, long, rng.uniform(6, 15), rng)
    return shapes


def streak(
    start: tuple[float, float], out: float, long: float, wide: float, rng: np.random.Generator
) -> list[np.ndarray]:
    """One streak, wavering, widest near its head, and perhaps a fork of it."""
    t = np.linspace(0, 1, 12)
    lean = 0.62 * out * long
    x = start[0] + lean * t**1.3 + np.cumsum(rng.normal(0, 2.0, 12))
    line = np.stack([x, start[1] + long * t], axis=1)
    shape = wide * (0.35 + np.sin(np.pi * np.clip(1.25 * t + 0.1, 0, 1))) * (1 - 0.75 * t) + 1.5
    shapes = [ribbon(line, shape * rng.uniform(0.75, 1.25, 12))]
    if long > FORKS:
        at = int(rng.integers(3, 7))
        aside = float(rng.choice((-1.0, 1.0)) * rng.uniform(0.12, 0.3))
        shapes += streak(tuple(line[at]), out + aside, 0.45 * long, 0.5 * wide, rng)
    return shapes


def trees(edge: np.ndarray, rng: np.random.Generator) -> list[np.ndarray]:
    """Small upright ticks, close at the foot and fewer and smaller up the slope."""
    ticks = []
    for _ in range(9000):
        x = rng.uniform(LEFT, RIGHT)
        foot = 1640 + 40 * np.sin(x / 410) - 0.03 * (x - 1500)
        y = foot + 60 - rng.exponential(95) * (1 + 0.5 * np.sin(x / 173) * np.sin(x / 61))
        if y < np.interp(x, edge[:, 0], edge[:, 1]) + 26 or y > BOTTOM:
            continue
        up = np.clip((foot - y) / 420, 0, 1)
        tall, wide = rng.uniform(11, 26) * (1 - 0.6 * up), rng.uniform(4.5, 8.5) * (1 - 0.45 * up)
        lean = rng.normal(0, 1.2)
        ticks.append(
            np.array(
                [
                    (x - wide / 2, y),
                    (x + lean - 0.8, y - tall),
                    (x + lean + 1, y - tall),
                    (x + wide / 2, y + 1),
                ]
            )
        )
    return ticks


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

    press.pull(lit, "cerulean", 0.34, grain=0.45, baren=0.2)
    press.pull(whole, "indigo", 0.9 * press.wiped(TOP + 40, 430), grain=0.4)
    press.pull(body, "burnt_sienna", 0.62 * press.wiped(900, 1610, low=0.10), grain=0.35)
    press.pull(body, "malachite", 0.62 * press.wiped(1700, 1290), grain=0.3)
    press.pull(body, "indigo", 0.6 * press.wiped(340, 720), grain=0.3)
    press.pull(wood, "indigo", 0.6, grain=0.2)
    border = frame - press.mask(
        [
            np.array(
                [
                    (LEFT + 5, TOP + 5),
                    (RIGHT - 5, TOP + 5),
                    (RIGHT - 5, BOTTOM - 5),
                    (LEFT + 5, BOTTOM - 5),
                ],
                float,
            )
        ]
    )
    swell = 6.0 + 2.2 * np.sin(np.linspace(0, 11, len(edge))) * np.sin(
        np.linspace(0, 4.1, len(edge))
    )
    press.line(
        press.cut(np.maximum(border, press.mask([ribbon(edge, swell)]) * frame)), "indigo", 0.78
    )
    return press.finish(np.maximum(whole, body)).write(out_dir / "clear-morning.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__, W)
