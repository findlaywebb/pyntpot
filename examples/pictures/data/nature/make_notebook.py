"""Draw what is studied in the field notebook, as `notebook.svg`: the wild daffodil and the swift, in millimetres.

The daffodil's six segments and its trumpet are sheets bent in space and seen from the side, as the rose's petals are. The swift is drawn
flat, from beneath, by its proportions: wings half as long again as its body, of which the hand is the most, and a
short forked tail. They are drawings of the kinds, and of no one flower or bird.

Each figure is a group with an id: `daffodil`, `daffodil-line`, `daffodil-begun`, `swift-under`, `swift-turning`, `swift-banking`, `swift-far`.
Run it with `uv run python examples/pictures/data/nature/make_notebook.py`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from make_rose import Sketch, ribbon, smooth, unit

WIDE, HIGH = 300.0, 200.0
#: Half a segment of the flower from its foot to its point, as (across, along).
SEGMENT = np.array(
    [
        [0.03, 0.0],
        [0.13, 0.10],
        [0.235, 0.32],
        [0.25, 0.52],
        [0.19, 0.76],
        [0.085, 0.93],
        [0.0, 1.0],
    ]
)
#: Half a swift from beneath, from the middle of its brow round by the wing to the middle of its tail, in body lengths.
SWIFT = np.array(
    [
        [0.0, 0.030], [0.06, 0.042], [0.104, 0.082], [0.128, 0.120], [0.18, 0.142], [0.28, 0.158], [0.42, 0.20], [0.62, 0.32], [0.85, 0.53],
        [1.02, 0.75], [1.12, 0.96], [1.05, 0.91], [0.88, 0.75], [0.66, 0.58], [0.46, 0.465], [0.30, 0.41], [0.17, 0.42], [0.122, 0.50],
        [0.098, 0.62], [0.072, 0.74], [0.088, 0.85], [0.125, 1.0], [0.07, 0.945], [0.0, 0.90],
    ]
)  # fmt: skip


@dataclasses.dataclass(frozen=True)
class Head:
    """A daffodil's flower: where its trumpet joins the segments, which way it looks, how long a segment is, and the turn of the first."""

    at: np.ndarray
    axis: np.ndarray
    long: float
    turn: float = 0.2

    def ways(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Out along the flower, and two directions across it."""
        axis = unit(self.axis)
        first = unit(np.cross(axis, (0.1, 0.98, 0.17)))
        return axis, first, np.cross(axis, first)


def segment(head: Head, n: int, flat: np.ndarray) -> np.ndarray:
    """Places on the flower's nth segment, given on it laid flat, in space: they lean forward, and twist a little."""
    axis, first, second = head.ways()
    a = head.turn + n * np.pi / 3
    out = np.cos(a) * first + np.sin(a) * second
    side = np.cross(axis, out)
    rng = np.random.default_rng(40 + n)
    lean, twist = (0.42 if n % 2 else 0.62) + rng.normal(0, 0.10), rng.normal(0, 0.28)
    across, along = flat[:, 0], flat[:, 1]
    rise = (
        np.sin(lean) * along
        + 0.10 * np.sin(np.pi * along)
        - 0.10 * along**2
        + across * twist * along
        + 0.9 * across**2
    )
    return head.at + head.long * (
        np.cos(lean) * along[:, None] * out + across[:, None] * side + rise[:, None] * axis
    )


def trumpet(head: Head, along: float, around: np.ndarray, *, frill: float = 0.0) -> np.ndarray:
    """A ring round the trumpet, a share of the way along it, wider at its mouth, where it is frilled."""
    axis, first, second = head.ways()
    wide = head.long * (0.17 + 0.075 * along + 0.10 * along**6)
    wave = frill * head.long * (0.030 * np.sin(12 * around) + 0.018 * np.sin(19 * around + 1))
    ring = np.cos(around)[:, None] * first + np.sin(around)[:, None] * second
    return (
        head.at
        + (wide + wave)[:, None] * ring
        + head.long * (0.98 * along + 0.5 * wave / head.long)[:, None] * axis
        if frill
        else (head.at + wide * ring + head.long * 0.98 * along * axis)
    )


def daffodil(sketch: Sketch, head: Head, foot: np.ndarray, *, whole: bool = True) -> None:
    """A flower on its stalk: the segments behind, the trumpet, those in front, then the ovary, the papery sheath and the stalk."""
    half = smooth(SEGMENT, 50)
    flat = np.concatenate([half, (half * (-1, 1))[::-1][1:]])
    axis = unit(head.axis)
    neck = head.at - axis * head.long * 0.30
    pieces = sorted(range(6), key=lambda n: segment(head, n, flat)[:, 2].mean())
    sketch.open("flower")
    for place, n in enumerate(pieces):
        if place == len(pieces) // 2:
            _trumpet(sketch, head)
        sketch.shape(segment(head, n, flat), "segment", "#f3e6a0", "#8a7a3a")
        for f in (-0.6, -0.3, 0.0, 0.3, 0.6):
            s = np.linspace(0.08, 0.90 - 0.15 * abs(f), 16)
            wide = np.interp(s, *smooth(SEGMENT, 50)[:, ::-1].T)
            sketch.line(segment(head, n, np.stack([f * wide, s], -1)), "vein", "#b7a24c", 0.10)
    tube = smooth([neck, (neck + head.at) / 2, head.at], 12)
    ribbon(sketch, tube, head.long * 0.16, head.long * 0.30, "tube", "#c3c67a")
    sketch.close()
    bend = neck - axis * head.long * 0.24
    ribbon(
        sketch,
        smooth([neck + axis * 0.6, (neck + bend) / 2, bend], 16),
        head.long * 0.15,
        head.long * 0.13,
        "ovary",
        "#7f9a52",
    )
    if not whole:
        return
    flatway = unit(np.array([axis[0], axis[1]]))
    long = head.long
    top = bend[:2] - flatway * long * 0.24 + np.array([0, -0.03 * long])
    turn = bend[:2] - flatway * long * 0.42 + np.array([0, 0.14 * long])
    below = turn * 0.93 + foot * 0.07 - flatway * long * 0.05
    sheath = smooth(
        [
            below + np.array([0.6, 3]),
            below - flatway * 2.2,
            turn - flatway * 2.0 + np.array([0, -2.6]),
            top + np.array([0, -3.2]),
            bend[:2] + np.array([0, -2.6]),
            top + np.array([0, 0.6]),
            turn + flatway * 1.4,
        ],
        50,
    )
    sketch.shape(sheath, "sheath", "#d3c292", "#7a6844")
    line = smooth([bend[:2], top, turn, below, (below + foot) / 2 + (1.2, 0), foot], 90)
    ribbon(sketch, line, long * 0.075, long * 0.18, "stalk", "#86a058")


def _trumpet(sketch: Sketch, head: Head) -> None:
    """The trumpet: its wall, the dark of its mouth, the stamens in it and the frill round it."""
    around = np.linspace(0, 2 * np.pi, 140)
    axis = unit(head.axis)
    flat = np.array([-axis[1], axis[0]])
    sides = []
    for flip in (-1, 1):
        wall = []
        for along in np.linspace(0, 1, 16):
            ring = trumpet(head, float(along), around, frill=1.0 if along == 1 else 0.0)[:, :2]
            wall.append(ring[np.argmax(flip * (ring @ flat))])
        sides.append(np.array(wall))
    sketch.shape(np.concatenate([sides[0], sides[1][::-1]]), "wall", "#ecc03c", "#8a6418")
    for f in np.linspace(0.12, 0.88, 9):
        curve = sides[0] * (1 - f) + sides[1] * f
        sketch.line(curve[1:15], "rib", "#b88a1e", 0.12)
    mouth = trumpet(head, 1.0, around, frill=1.0)
    if axis[2] > 0:
        sketch.shape(mouth, "mouth", "#d9982a", "#8a6418")
        for n in range(6):
            a = n * np.pi / 3 + 0.3
            _, first, second = head.ways()
            tip = head.at + head.long * (
                0.90 * axis + 0.055 * (np.cos(a) * first + np.sin(a) * second)
            )
            ribbon(
                sketch,
                np.array([tip - axis * head.long * 0.1, tip, tip + axis * head.long * 0.08]),
                0.9,
                0.9,
                "anther",
                "#e9c95a",
            )


def blade(sketch: Sketch, line: object, wide: float) -> None:
    """A leaf: a long strap with a blunt end, one side of its fold paler than the other."""
    path = smooth(line, 60)
    way = np.gradient(path, axis=0)
    way = way / np.hypot(*way.T)[:, None]
    side = np.stack([-way[:, 1], way[:, 0]], -1)
    s = np.linspace(0, 1, 60)
    broad = (
        wide * np.clip(np.minimum(0.75 + 0.5 * s, 1.0), 0, 1) * np.sqrt(np.clip((1 - s) * 14, 0, 1))
    )
    for flip, kind, fill in ((1, "blade near", "#6f9466"), (-1, "blade far", "#89a884")):
        edge = path + flip * (broad * (0.5 + 0.08 * flip))[:, None] * side
        sketch.shape(np.concatenate([path, edge[::-1]]), kind, fill, "#3f5a40")


def swift(
    sketch: Sketch,
    middle: np.ndarray,
    size: float,
    turn: float,
    *,
    near: float = 1.0,
    far: float = 1.0,
) -> None:
    """A swift from beneath, `turn` radians from flying up the page, each wing as long as it looks as the bird tilts."""
    half = SWIFT
    cos, sin = np.cos(turn), np.sin(turn)
    spin = np.array([[cos, sin], [-sin, cos]])

    def put(points: np.ndarray) -> np.ndarray:
        """Body lengths from the middle of the back, on the page."""
        return middle + size * (points - (0, 0.4)) @ spin

    right, left = half * (1, 1), half * (-1, 1)
    for wing, share in ((right, near), (left, far)):
        out = np.abs(wing[:, 0]) > REACH
        wing[out, 0] = np.sign(wing[out, 0]) * (REACH + (np.abs(wing[out, 0]) - REACH) * share)
    ring = np.concatenate([_sharp(right), _sharp(left)[::-1]])
    sketch.open("swift")
    sketch.shape(put(ring), "bird", "#4a4038", "#2a231e")
    throat = smooth(
        [
            [0, 0.055],
            [0.034, 0.07],
            [0.038, 0.10],
            [0, 0.122],
            [-0.038, 0.10],
            [-0.034, 0.07],
            [0, 0.055],
        ],
        30,
    )
    sketch.shape(put(throat), "throat", "#d8cfbf")
    for wing in (right, left):
        for n in range(9):
            f = n / 9
            back = smooth(wing[10:16], 50)
            tip = back[3 + int(f * 44)]
            root = wing[7] * (1 - f) + wing[4] * f
            mid = root * 0.35 + tip * 0.65 - np.array([0, 0.012])
            sketch.line(
                put(smooth([root * 0.65 + tip * 0.35, mid, root * 0.06 + tip * 0.94], 14)),
                "quill",
                "#2a231e",
                0.10,
            )
    sketch.close()


def _sharp(half: np.ndarray) -> np.ndarray:
    """An outline with its two points, at the wing's tip and the tail's, left sharp."""
    return np.concatenate([smooth(half[:11], 60), smooth(half[10:22], 60), smooth(half[21:], 12)])


#: How far out from the middle a swift's shoulder is, in body lengths: beyond it is wing.
REACH = 0.10


def _daffodil(
    sketch: Sketch, x: float, axis: tuple[float, float, float], long: float, *, leaves: bool
) -> None:
    """One daffodil where it stands on the sheet, with its leaves or without."""
    foot = np.array([x, 190.0])
    if leaves:
        blade(sketch, [[x - 5, 192], [x - 13, 150], [x - 17, 112], [x - 26, 84]], 7.0)
        blade(sketch, [[x + 5, 192], [x + 12, 150], [x + 14, 118], [x + 22, 98]], 6.5)
    daffodil(sketch, Head(at=np.array([x + 4, 62.0, 0.0]), axis=np.array(axis), long=long), foot)
    if leaves:
        blade(sketch, [[x - 1, 193], [x + 2, 160], [x - 5, 128], [x - 4, 104]], 6.5)


FIGURES = {
    "daffodil": lambda sketch: _daffodil(sketch, 45, (0.80, 0.22, 0.56), 26, leaves=True),
    "daffodil-line": lambda sketch: _daffodil(sketch, 105, (-0.93, 0.26, 0.22), 24, leaves=False),
    "daffodil-begun": lambda sketch: daffodil(
        sketch,
        Head(np.array([150.0, 60.0, 0.0]), np.array([0.25, 0.15, 0.95]), 24),
        np.array([150.0, 190.0]),
        whole=False,
    ),
    "swift-under": lambda sketch: swift(sketch, np.array([215.0, 55.0]), 44, 0.5),
    "swift-turning": lambda sketch: swift(
        sketch, np.array([205.0, 130.0]), 30, -1.1, near=0.95, far=0.62
    ),
    "swift-banking": lambda sketch: swift(
        sketch, np.array([250.0, 150.0]), 26, 2.3, near=0.45, far=1.0
    ),
    "swift-far": lambda sketch: swift(sketch, np.array([275.0, 105.0]), 12, 1.0, near=0.8),
}


def main() -> None:
    """Write the drawing."""
    parts = []
    for name, draw in FIGURES.items():
        sketch = Sketch()
        draw(sketch)
        parts.append(f'<g id="{name}">\n' + "\n".join(sketch.out) + "\n</g>")
    box = f"0 0 {WIDE:.0f} {HIGH:.0f}"
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}">\n'
        + "\n".join(parts)
        + "\n</svg>\n"
    )
    Path(__file__).with_name("notebook.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
