"""An attractor in drypoint: the folds of a strange attractor, scratched into a plate and printed with their burr.

A point is moved by two lines of sines and cosines, over and over, and never settles, yet it never leaves
one folded shape. Dots would show the shape; a needle needs lines. So each scratch here is a very short one,
drawn beside a point of the shape and moved with it five times: every move stretches it along the
fold it lies in, until it is as long as a stroke of the hand and bends as the fold does.

A needle throws up a ridge of copper at one side of its line. The ridge, the burr, holds ink, and prints as
a soft dark fringe on that side. The plate is wiped by hand, so a film stays on it, and it leaves its own mark
in the paper.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/attractor_drypoint.py out/`; it writes `out/attractor-drypoint.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from abstract_kit import Ground, eased, grain, tiled
from painting_kit import blurred, paint_from_command, ramp

from pyntpot.ink import rgb

#: The picture's width in pixels, and its height as a share of that.
SIZE, TALL = 3000, 0.80
SEED = 1653
#: The numbers of the shape: x becomes sin(A y) - cos(B x), and y becomes sin(C x) - cos(D y).
A, B, C, D = 2.01, -2.53, 1.61, -0.33
#: The plate's left, top, right and bottom, as shares of the width.
PLATE = (0.082, 0.072, 0.922, 0.712)
#: The box the shape fills, as the plate is; its tail is let run a little closer to the right than to the left.
SHAPE = (0.135, 0.125, 0.845, 0.610)
#: How many scratches, the points in each, and how many times each is moved.
SCRATCHES, POINTS, MOVES = 17000, 56, 5
#: The patches of hatching laid across the folds, and the most lines in one.
PATCHES, LINES = 330, 17
#: The shortest and the longest stroke a hand makes on this plate, as shares of the width.
STROKE = (0.009, 0.42)
INK = "#1d1815"
#: How far inside the plate's edge the paper starts to bend.
_LIP = 0.0004


@dataclasses.dataclass(frozen=True)
class Needle:
    """Every place the needle passed, a pixel apart: where, which way was across, how hard, and how rough."""

    x: np.ndarray
    y: np.ndarray
    across: np.ndarray
    weight: np.ndarray
    burr: np.ndarray


def _moved(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """One move of the attractor."""
    return np.sin(A * y) - np.cos(B * x), np.sin(C * x) - np.cos(D * y)


def _folds(hand: np.random.Generator) -> np.ndarray:
    """The scratches in the shape's own units, `(n, points, 2)`: short lines stretched along its folds."""
    x, y = hand.uniform(-1, 1, (2, SCRATCHES))
    dx, dy = hand.normal(0, 1, (2, SCRATCHES))
    for _ in range(60):
        dx, dy = (
            A * np.cos(A * y) * dy + B * np.sin(B * x) * dx,
            C * np.cos(C * x) * dx + D * np.sin(D * y) * dy,
        )
        x, y = _moved(x, y)
        long = np.hypot(dx, dy)
        dx, dy = dx / long, dy / long
    short = 10 ** hand.uniform(-3.2, -1.7, (SCRATCHES, 1)) * np.linspace(0, 1, POINTS)
    x, y = x[:, None] + short * dx[:, None], y[:, None] + short * dy[:, None]
    for _ in range(MOVES):
        x, y = _moved(x, y)
    return np.stack([x, y], axis=2)


def _drawn(hand: np.random.Generator, lines: list[np.ndarray], size: int, press: float) -> Needle:
    """The needle's passes along some lines, in pixels: each with its own weight, shake and lift."""
    parts: list[tuple[np.ndarray, ...]] = []
    for line in lines:
        run = np.cumsum([0, *np.hypot(*np.diff(line, axis=0).T)])
        t = np.linspace(0, 1, max(int(run[-1] * size / 0.9), 6))
        x, y = (np.interp(t * run[-1], run, line[:, axis]) for axis in (0, 1))
        sway, beat = hand.normal(0, 0.0045 * run[-1] + 0.0001, (2, 2)), hand.uniform(3, 11, (2, 2))
        x += sway[0, 0] * np.sin(beat[0, 0] * t) + 0.3 * sway[0, 1] * np.sin(4 * beat[0, 1] * t)
        y += sway[1, 0] * np.sin(beat[1, 0] * t) + 0.3 * sway[1, 1] * np.sin(4 * beat[1, 1] * t)
        tx, ty = np.gradient(x), np.gradient(y)
        long = np.maximum(np.hypot(tx, ty), 1e-9)
        across = np.stack([-ty / long, tx / long], axis=1)
        # The needle leans one way in the hand, so the burr is always thrown toward the lower right.
        across *= np.where(across @ np.array([0.55, 0.83]) < 0, -1, 1)[:, None]
        knots = np.linspace(0, 1, 6)
        hard = press * hand.gamma(2.2, 0.45) * np.interp(t, knots, hand.uniform(0.35, 1.25, 6))
        hard = hard * np.clip(t / hand.uniform(0.03, 0.3), 0, 1) ** 0.7
        hard = hard * np.clip((1 - t) / hand.uniform(0.06, 0.6), 0, 1)
        rough = hand.gamma(0.8, 0.9) * np.interp(t, knots, hand.uniform(0.0, 1.3, 6))
        parts.append(
            (x * size, y * size, across, hard, np.minimum(rough, 1.6) * np.minimum(hard, 1.5))
        )
    return Needle(*(np.concatenate([part[nth] for part in parts]) for nth in range(5)))


def _placed(folds: np.ndarray) -> list[np.ndarray]:
    """The scratches brought to the plate, but for those too short or too long for a stroke of the hand."""
    left, top, right, bottom = SHAPE
    low, high = np.quantile(folds, 0.0005, axis=(0, 1)), np.quantile(folds, 0.9995, axis=(0, 1))
    on = (folds - low) / (high - low) * (right - left, bottom - top) + (left, top)
    long = np.hypot(*np.moveaxis(np.diff(on, axis=1), 2, 0)).sum(axis=1)
    return list(on[(long > STROKE[0]) & (long < STROKE[1])])


def _hatched(hand: np.random.Generator, lines: list[np.ndarray]) -> list[np.ndarray]:
    """Patches of short lines, all leaning about one way: across the darkest folds, and a shadow under them."""
    middles = np.array([line[POINTS // 2] for line in lines])
    low = middles[:, 1] - 0.45 * middles[:, 0]
    out = []
    for nth in range(PATCHES):
        under = nth % 5 in (0, 1)
        at = middles[hand.choice(np.flatnonzero(low > (0.235 if under else 0.13)))]
        shift = (hand.uniform(-0.03, 0.0), hand.uniform(0.004, 0.034)) if under else (-0.006, 0.010)
        way = hand.normal(-1.02, 0.07) if nth % 3 else hand.normal(-0.42, 0.07)
        ahead, aside = np.array([np.cos(way), np.sin(way)]), np.array([-np.sin(way), np.cos(way)])
        gap, long = hand.uniform(0.0016, 0.0027), hand.uniform(0.024, 0.062)
        for each in range(hand.integers(LINES // 3, LINES)):
            start = at + shift + aside * gap * (each + hand.normal(0, 0.18))
            start = start + ahead * hand.normal(0, 0.0035)
            t = np.linspace(-0.5, 0.5, 12)[:, None] * long * hand.uniform(0.75, 1.1)
            out.append(start + ahead * t + aside * 0.09 * t**2 / long)
    # The needle slipped twice, and there is no rubbing out on copper.
    for x0, y0, x1, y1 in ((0.700, 0.512, 0.873, 0.655), (0.246, 0.330, 0.158, 0.583)):
        t = np.linspace(0, 1, 30)[:, None]
        out.append((1 - t) * (x0, y0) + t * (x1, y1) + 0.012 * np.sin(np.pi * t) * (1, -0.4))
    return out


def _splashed(
    x: np.ndarray, y: np.ndarray, weight: np.ndarray, shape: tuple[int, int]
) -> np.ndarray:
    """Points added up on the page, each shared between the four pixels round it."""
    h, w = shape
    left, top = np.floor(x - 0.5), np.floor(y - 0.5)
    fx, fy = x - 0.5 - left, y - 0.5 - top
    total = np.zeros(h * w)
    for right, down, share in (
        (0, 0, (1 - fx) * (1 - fy)),
        (1, 0, fx * (1 - fy)),
        (0, 1, (1 - fx) * fy),
        (1, 1, fx * fy),
    ):
        col, row = (left + right).astype(int), (top + down).astype(int)
        on = (col >= 0) & (col < w) & (row >= 0) & (row < h)
        total += np.bincount(row[on] * w + col[on], (weight * share)[on], h * w)
    return total.reshape(shape).astype(np.float32)


def _bitten(ground: Ground, needle: Needle) -> tuple[np.ndarray, np.ndarray]:
    """The lines, and their burr, as ink on the plate."""
    rng, k, n = ground.rng, ground.scale, needle.x.size
    passes = [
        (rng.normal(0, 0.38, n) * (0.5 + needle.weight), 0.42 * needle.weight) for _ in range(2)
    ]
    fringe = 4.6 * (0.35 + needle.burr)
    ragged = [
        (0.8 + np.minimum(rng.exponential(1, n), 2.6) * fringe, 0.34 * needle.burr)
        for _ in range(3)
    ]
    line, burr = np.zeros(ground.shape, np.float32), np.zeros(ground.shape, np.float32)
    for total, each in ((line, passes), (burr, ragged)):
        for off, much in each:
            x = needle.x + k * off * needle.across[:, 0]
            y = needle.y + k * off * needle.across[:, 1]
            np.add(total, _splashed(x, y, much, ground.shape), out=total)
    return line, eased(burr)


def _film(ground: Ground, x: np.ndarray, y: np.ndarray, ink: np.ndarray) -> np.ndarray:
    """The ink the wiping left on the bare plate: streaked by the hand, more of it at the edges and by the lines."""
    k = ground.scale
    streaks = grain(ground.rng, (1000, 1000), 4.5, 60.0)
    wiped = np.zeros_like(x)
    for cx, cy, much in ((1.05, 1.45, 1.0), (-0.35, 1.10, 0.7)):
        away, turned = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx)
        part = ramp(ground.clouds(3), -0.6, 1.2)
        wiped += much * part * tiled(streaks, 300 * (turned + np.pi), 1500 * away)
    left, top, right, bottom = PLATE
    inward = np.minimum(np.minimum(x - left, right - x), np.minimum(y - top, bottom - y))
    film = (
        0.045
        + 0.020 * ground.clouds(3)
        + 0.011 * wiped
        + 0.05 * np.exp(-inward / 0.016) * np.clip(1 + 0.7 * ground.clouds(8), 0, 3)
    )
    film += 0.055 * ramp(x + 0.6 * y, 0.60, 0.12) + 0.05 * ramp(x - y, 0.45, 0.85) * ramp(
        ground.clouds(4), -1, 1
    )
    film += 0.17 * blurred(ink, 12 * k) + 0.07 * blurred(ink, 40 * k)
    return np.clip(film, 0.015, 1) * (1 + 0.10 * ground.tooth)


def _pressed(
    ground: Ground, x: np.ndarray, y: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The plate's own mark: where the plate was, the ink its bevel held, and the light on the dented paper."""
    left, top, right, bottom = PLATE
    wave = 0.00035 * ground.clouds(9)
    half = (right - left) / 2, (bottom - top) / 2
    dx, dy = (
        np.abs(x - left - half[0]) - half[0],
        np.abs(y - top - half[1] + 0.004 * (x - 0.5)) - half[1],
    )
    corner = 0.006
    out = np.hypot(np.maximum(dx + corner, 0), np.maximum(dy + corner, 0)) - corner
    out = np.where(np.maximum(dx, dy) < -corner, np.maximum(dx, dy), out) + wave
    inside = ramp(-out, -0.0002, 0.0004)
    held = np.exp(-(((out + 0.0011) / 0.0007) ** 2)) * np.clip(
        0.34 + 0.32 * ground.clouds(12), 0.0, 0.9
    )
    step = np.exp(-np.abs(out - 0.0016) / 0.0018) * (out > -_LIP)
    facing = np.where(dy > dx, np.sign(y - 0.39), np.sign(x - 0.50))
    return inside, held, step * facing


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the print into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `attractor-drypoint.png`.
    """
    k = size / SIZE
    ground = Ground.of(size, round(size * TALL), seed=SEED, scale=k, tint="#efe4cc", rough=0.7)
    hand = np.random.default_rng(SEED)
    folds = _placed(_folds(hand))
    x, y = (at / np.float32(size) for at in ground.page.grid())
    line, burr = _bitten(ground, _drawn(hand, folds, size, 0.85))
    more, fringe = _bitten(ground, _drawn(hand, _hatched(hand, folds), size, 0.66))
    inside, held, step = _pressed(ground, x, y)
    ink = (line + burr + more + 0.5 * fringe) * (1 - 0.13 * ground.tooth)
    # The point of the upper fold was wrong, and was scraped down, but not all the way.
    scraped = ramp(
        np.hypot((x - 0.735) / 2.0, y - 0.156 + 0.05 * (x - 0.735)) + 0.004 * ground.clouds(20),
        0.030,
        0.018,
    )
    ink = 1 - np.exp(-ink)
    ink *= 1 - scraped * np.clip(0.70 + 0.22 * grain(ground.rng, ground.shape, 5 * k, 14), 0, 0.97)
    ink = np.maximum(np.maximum(ink, _film(ground, x, y, ink)), held) * inside
    page = ground.page.glaze([(np.clip(ink, 0, 1), rgb(INK), 0.05)])
    page.image[...] *= (1 + 0.055 * step)[..., None]
    return page.write(out_dir / "attractor-drypoint.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
