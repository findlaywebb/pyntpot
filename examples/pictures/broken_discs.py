"""Broken discs: two and a half wheels of colour, each quarter painted on its own and none quite meeting.

Rings round a centre, cut into quarters, with the colours of one quarter set against those of the next: reds
beside greens, blues beside ochres, so that each looks brighter than it is. The quarters were painted at
different sittings from centres pricked a little apart, so no ring runs true across a cut. Some quarters were
never painted, one glaze went over the wrong ring and turned it brown, and one was so wet that it ran.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/broken_discs.py out/`; it writes `out/broken-discs.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from abstract_kit import Ground
from dab_kit import Brush, Dabs, pencilled
from painting_kit import layer, paint_from_command

from pyntpot.ink import rgb

#: The picture's width in pixels, and its height as a share of that.
SIZE, TALL = 3000, 0.80
SEED = 1912
#: How many of the pieces had water dropped in them while they dried, as a share.
BLOOMED = 0.22
#: Colours no tube here holds: red lead, and a green mixed from two blues and a yellow.
MIXED = {"vermilion": ("#cf4526", 0.18), "viridian": ("#1f6f60", 0.10)}
#: The mixtures, each by the letter the wheels are written in. A dot is bare paper.
PAINTS: dict[str, dict[str, float]] = {
    "v": {"vermilion": 0.88},
    "o": {"vermilion": 0.42, "yellow_ochre": 0.55},
    "y": {"yellow_ochre": 0.80},
    "p": {"yellow_ochre": 0.26},
    "u": {"ultramarine": 0.88},
    "c": {"cerulean": 0.62},
    "s": {"cerulean": 0.22, "ultramarine": 0.05},
    "g": {"viridian": 0.72},
    "l": {"viridian": 0.26},
    "r": {"quinacridone_rose": 0.62},
    "k": {"quinacridone_rose": 0.24},
    "n": {"indigo": 0.95, "perylene_maroon": 0.40},
    "b": {"burnt_sienna": 0.75},
}


@dataclasses.dataclass(frozen=True)
class Wheel:
    """One disc: its middle and radius as shares of the width, where its rings end, and its paints.

    `quarters` holds one word a quarter, clockwise from the lower right, with a letter a ring from the middle out.
    """

    x: float
    y: float
    radius: float
    rings: tuple[float, ...]
    quarters: tuple[str, str, str, str]
    turn: float


WHEELS = (
    Wheel(
        0.622,
        0.385,
        0.335,
        (0.17, 0.31, 0.46, 0.66, 0.83, 1.0),
        ("vlyurp", "nrsogy", "yuvlc.", "cv.yns"),
        0.09,
    ),
    Wheel(0.285, 0.545, 0.175, (0.24, 0.47, 0.75, 1.0), ("uyrg", "vcno", "g.ys", "rnvl"), -0.16),
    Wheel(0.175, 0.170, 0.070, (0.40, 1.0), ("y.", "nv", "..", "s."), 0.30),
)
#: The bars that stand between the wheels: four corners each, as shares of the width, and the paint.
BARS: tuple[tuple[tuple[tuple[float, float], ...], str], ...] = (
    (((0.452, 0.628), (0.505, 0.640), (0.492, 0.768), (0.447, 0.760)), "b"),
    (((0.512, 0.660), (0.556, 0.690), (0.548, 0.775), (0.503, 0.770)), "s"),
    (((0.395, 0.690), (0.440, 0.672), (0.436, 0.750), (0.392, 0.752)), "y"),
)


def _arc(x: float, y: float, radius: float, start: float, end: float) -> np.ndarray:
    """Points along part of a circle."""
    a = np.linspace(start, end, 60)
    return np.stack([x + radius * np.cos(a), y + radius * np.sin(a)], axis=1)


def _turned(hand: np.random.Generator, dabs: Dabs, wheel: Wheel, size: int) -> None:
    """One wheel, a quarter at a time, each from a centre of its own."""
    for nth, letters in enumerate(wheel.quarters):
        x, y = np.array([wheel.x, wheel.y]) + hand.normal(0, 0.020 * wheel.radius + 0.001, 2)
        start = wheel.turn + nth * np.pi / 2 + hand.normal(0, 0.035)
        ends = np.array([0.0, *wheel.rings]) * wheel.radius
        ends[1:] += hand.normal(0, 0.016, len(letters)) * wheel.radius
        for ring, letter in enumerate(letters):
            if letter == ".":
                continue
            inner, outer = ends[ring], ends[ring + 1]
            slack = hand.normal(0.0, 0.0022, 4)
            shy = hand.normal(0.012, 0.022, 2)
            shape = np.concatenate(
                [
                    _arc(
                        x, y, max(outer + slack[0], 0), start + shy[0], start + np.pi / 2 - shy[1]
                    ),
                    _arc(
                        x, y, max(inner + slack[1], 0), start + np.pi / 2 - shy[1], start + shy[0]
                    ),
                ]
            )
            brush = Brush(
                PAINTS[letter],
                load=float(np.clip(hand.normal(1.06, 0.20), 0.55, 1.35)),
                wet=float(np.clip(hand.normal(0.62, 0.25), 0.1, 1)),
                pull=start + np.pi / 4,
                loose=float(hand.uniform(4, 10)),
                about=(x * SIZE, y * SIZE),
                bloom=float(hand.uniform(0.3, 0.6)) if hand.random() < BLOOMED else 0.0,
            )
            dabs.lay(shape * size, brush)


def _spoiled(dabs: Dabs, size: int) -> None:
    """The two mistakes: a glaze over the wrong ring, and a run of wet blue down the sheet."""
    big = WHEELS[0]
    ends = 0.46 * big.radius, 0.64 * big.radius
    wrong = np.concatenate(
        [_arc(big.x, big.y, ends[1], 1.75, 2.62), _arc(big.x, big.y, ends[0], 2.62, 1.75)]
    )
    dabs.lay(
        wrong * size, Brush({"cerulean": 0.50}, 0.95, 0.7, 2.2, 8, (big.x * SIZE, big.y * SIZE))
    )
    t = np.linspace(0, 1, 40)
    for x, top, foot, wide in ((0.704, 0.596, 0.752, 0.0028), (0.722, 0.590, 0.664, 0.0024)):
        middle = x + 0.0016 * np.sin(5 * t + 60 * x) + 0.002 * t
        half = wide * (0.75 + 0.5 * np.sin(3 * t + 1) ** 2) + 0.0030 * np.exp(
            -(((t - 0.965) / 0.028) ** 2)
        )
        half *= np.clip((1 - t) / 0.012, 0, 1) ** 0.5
        y = top + (foot - top) * t
        run = np.concatenate(
            [np.stack([middle - half, y], 1), np.stack([middle + half, y], 1)[::-1]]
        )
        dabs.lay(run * size, Brush({"ultramarine": 0.70}, 1.3, 1.0, np.pi / 2, 2))


def _compassed(hand: np.random.Generator, size: int) -> list[np.ndarray]:
    """The circles and cuts as they were first set out, in pencil."""
    lines = []
    for wheel in WHEELS:
        for ring in (*wheel.rings, 1.06 * wheel.rings[-1]):
            start = hand.uniform(0, 2 * np.pi)
            lines.append(
                _arc(wheel.x, wheel.y, ring * wheel.radius, start, start + hand.uniform(2.5, 6.6))
            )
        for nth in range(2):
            way = wheel.turn + nth * np.pi / 2
            reach = np.array([[-1], [1]]) * wheel.radius * hand.uniform(1.05, 1.3, (2, 1))
            lines.append(np.array([wheel.x, wheel.y]) + reach * (np.cos(way), np.sin(way)))
    return [line * size for line in lines]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the discs into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `broken-discs.png`.
    """
    ground = Ground.of(
        size, round(size * TALL), seed=SEED, scale=size / SIZE, tint="#f2e9d6", rough=1.25
    )
    hand = np.random.default_rng(SEED)
    drawn = pencilled(ground, hand, _compassed(hand, size))
    dabs = Dabs(ground, np.random.default_rng(SEED + 1))
    for wheel in WHEELS:
        _turned(hand, dabs, wheel, size)
    for corners, letter in BARS:
        brush = Brush(PAINTS[letter], float(hand.uniform(0.75, 1.1)), 0.55, np.pi / 2, 7)
        dabs.lay(np.array(corners) * size, brush)
    _spoiled(dabs, size)
    layers = [(drawn, rgb("#4a4845"), 0.1)]
    for name, laid in dabs.laid.items():
        if name in MIXED:
            colour, clear = MIXED[name]
            layers.append((np.clip(laid, 0, 1), rgb(colour), clear))
        else:
            layers.append(layer(laid, name))
    return ground.page.glaze(layers).write(out_dir / "broken-discs.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
