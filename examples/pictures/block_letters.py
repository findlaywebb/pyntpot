"""Capitals ruled in single strokes, as a draughtsman letters a chart with a pen and a set square.

`ruled_capitals` gives the strokes of a line of capitals and figures, set flat or along a path, for a
pen; `broad` makes each stroke as wide as a flat nib, square at its ends, for `filled`. `Capitals` says how high
they are, how round their corners are and how far apart they stand. Small letters are written as capitals.

It is a helper, not a picture.
"""

import dataclasses
from collections.abc import Sequence

import numpy as np

#: The fewest points a line has.
_ENDS = 2
#: One more than the cosine of the sharpest turn a flat nib takes without lifting.
_SHARP = 0.55
#: The least gap between two letters, as a share of their height.
_CLOSE = 0.12
#: Two points nearer than this are one.
_SAME = 1e-6
#: Each letter's width as a share of its height, and its strokes on a grid 0 to 4 across and 0 to 8 down. A stroke
#: that begins with `~` has its corners rounded.
_LETTERS = {
    "A": (0.70, "0,8 2,0 4,8|0.7,5.4 3.3,5.4"),
    "B": (0.62, "0,0 0,8|~0,0 3.6,0 3.6,3.8 0,3.8|~0,3.8 4,3.8 4,8 0,8"),
    "C": (0.62, "~4,1.8 4,0 0,0 0,8 4,8 4,6.2"),
    "D": (0.64, "0,0 0,8|~0,0 4,0 4,8 0,8"),
    "E": (0.55, "4,0 0,0 0,8 4,8|0,3.9 3.2,3.9"),
    "F": (0.54, "4,0 0,0 0,8|0,3.9 3.2,3.9"),
    "G": (0.65, "~4,1.8 4,0 0,0 0,8 4,8 4,4.4|2.3,4.4 4,4.4"),
    "H": (0.63, "0,0 0,8|4,0 4,8|0,3.9 4,3.9"),
    "I": (0.0, "0,0 0,8"),
    "J": (0.5, "~4,0 4,8 0,8 0,6"),
    "K": (0.62, "0,0 0,8|4,0 0,4.8|1.2,3.7 4,8"),
    "L": (0.52, "0,0 0,8 4,8"),
    "M": (0.74, "0,8 0,0 2,5.4 4,0 4,8"),
    "N": (0.64, "0,8 0,0 4,8 4,0"),
    "O": (0.65, "~2,0 4,0 4,8 0,8 0,0 2,0"),
    "P": (0.60, "0,0 0,8|~0,0 4,0 4,4.3 0,4.3"),
    "Q": (0.65, "~2,0 4,0 4,8 0,8 0,0 2,0|2.4,5.9 4.2,8.4"),
    "R": (0.62, "0,0 0,8|~0,0 4,0 4,4.1 0,4.1|2,4.1 4,8"),
    "S": (0.60, "~4,1.7 4,0 0,0 0,3.8 4,3.8 4,8 0,8 0,6.3"),
    "T": (0.60, "0,0 4,0|2,0 2,8"),
    "U": (0.63, "~0,0 0,8 4,8 4,0"),
    "V": (0.68, "0,0 2,8 4,0"),
    "W": (0.90, "0,0 1,8 2,1.6 3,8 4,0"),
    "X": (0.64, "0,0 4,8|4,0 0,8"),
    "Y": (0.64, "0,0 2,4 4,0|2,4 2,8"),
    "Z": (0.60, "0,0 4,0 0,8 4,8"),
    "0": (0.60, "~2,0 4,0 4,8 0,8 0,0 2,0"),
    "1": (0.0, "0,0 0,8"),
    "2": (0.58, "~0,1.8 0,0 4,0 4,3.9 0,3.9 0,8|0,8 4,8"),
    "3": (0.58, "~0,1.4 0,0 4,0 4,3.8 1.2,3.8|~1.2,3.8 4,3.8 4,8 0,8 0,6.6"),
    "4": (0.62, "3.1,8 3.1,0 0,5.7 4,5.7"),
    "5": (0.58, "3.8,0 0,0 0,3.4|~0,3.4 4,3.4 4,8 0,8 0,6.5"),
    "6": (0.58, "~4,1.4 4,0 0,0 0,8 4,8 4,3.7 0,3.7"),
    "7": (0.56, "0,0 4,0 1.2,8"),
    "8": (0.60, "~2,0 3.8,0 3.8,3.8 0.2,3.8 0.2,0 2,0|~2,3.8 4,3.8 4,8 0,8 0,3.8 2,3.8"),
    "9": (0.58, "~4,4.3 0,4.3 0,0 4,0 4,8 0,8 0,6.6"),
    "&": (0.72, "~4,8 0.6,2.4 0.6,0 3,0 3,2.4 0,4.6 0,8 2.6,8 4,4.6"),
    "$": (0.60, "~4,1.7 4,0.6 0,0.6 0,3.9 4,3.9 4,7.4 0,7.4 0,6.2|2,-0.6 2,8.6"),
    "%": (
        1.0,
        "~1.2,0.2 2.2,0.2 1.8,2.7 0,2.7 0.4,0.2 1.2,0.2|3.6,-3 0.2,11|~3.2,4.6 4.2,4.6 3.9,7.2 1.8,7.2 2.2,4.6 3.2,4.6",
    ),
    ".": (0.0, "0,7.1 0,8"),
    ":": (0.0, "0,7.1 0,8|0,3.1 0,4"),
    ",": (0.06, "4,7.6 0,9.2"),
    "-": (0.36, "0,4.2 4,4.2"),
    "\u2014": (0.95, "0,4.2 4,4.2"),
    "'": (0.0, "0,0 0,1.8"),
    '"': (0.2, "0,0 0,1.6|4,0 4,1.6"),
    "(": (0.18, "~4,-0.6 0,1.2 0,6.8 4,8.6"),
    ")": (0.18, "~0,-0.6 4,1.2 4,6.8 0,8.6"),
    "?": (0.52, "~0,1.8 0,0 4,0 4,3.6 2,3.6 2,5.8|2,7.7 2,8"),
    "È": (0.55, "4,0 0,0 0,8 4,8|0,3.9 3.2,3.9|1,-2.2 2.4,-1"),
    "É": (0.55, "4,0 0,0 0,8 4,8|0,3.9 3.2,3.9|3,-2.2 1.6,-1"),
}


@dataclasses.dataclass(frozen=True, kw_only=True)
class Capitals:
    """How a line of capitals is ruled.

    `high` is their height in pixels and `pen` the pen's width, which is part of a letter's own. `rounding` is a
    corner's radius and `apart` the gap between two letters, as shares of the height. `unsure` is how far
    a letter strays, as a share of the height. `cut` takes each rounded corner off straight, as a stencil has it, and
    `stretch` makes every letter wider or narrower.
    """

    high: float
    pen: float
    rounding: float = 0.2
    apart: float = 0.26
    space: float = 0.62
    unsure: float = 0.014
    cut: bool = False
    stretch: float = 1.0

    def wide(self, text: str) -> float:
        """How wide a line of them is, in pixels."""
        return sum(self._steps(text)) - self.apart * self.high

    def _steps(self, text: str) -> list[float]:
        """How far on each letter's successor stands."""
        gap = self.apart * self.high
        return [
            self.space * self.high if c == " " else _LETTERS[c][0] * self.stretch * self.high + gap
            for c in text.upper()
        ]


def ruled_capitals(
    text: str,
    how: Capitals,
    along: Sequence[tuple[float, float]] | np.ndarray,
    *,
    align: str = "start",
    seed: int = 0,
) -> list[np.ndarray]:
    """The strokes of a line of capitals standing on a path, each `(n, 2)` pixels.

    A path of one point is a level line from there. `align` puts the start, the middle or the end of the words
    at the path's start, middle or end; on one point, that part of the words is at the point.
    """
    rng = np.random.default_rng([seed, *text.encode()])
    path = np.asarray(along, np.float64).reshape(-1, 2)
    held = {"start": 0.0, "middle": 0.5, "end": 1.0}[align]
    if len(path) < _ENDS:
        path = path[0] + np.array([[-9e4, 0.0], [0.0, 0.0], [9e4, 0.0]])
        start = 9e4 - held * how.wide(text)
    else:
        length = float(np.hypot(*np.diff(path, axis=0).T).sum())
        start = held * (length - how.wide(text))
    strokes = []
    for char, step in zip(text.upper(), how._steps(text), strict=True):
        if char != " ":
            wide = _LETTERS[char][0] * how.stretch * how.high
            strokes += _placed(
                _strokes(char, how), path, start + wide / 2, rng.normal(0, how.unsure, 4)
            )
        start += step
    return strokes


def spread(text: str, how: Capitals, span: float) -> Capitals:
    """The same capitals, as far apart as makes a line of them `span` pixels wide."""
    tight, loose = (dataclasses.replace(how, apart=apart).wide(text) for apart in (0.0, 1.0))
    return dataclasses.replace(how, apart=max((span - tight) / (loose - tight), _CLOSE))


def broad(strokes: Sequence[np.ndarray], wide: float) -> list[np.ndarray]:
    """Each stroke as a flat nib's mark, `wide` pixels across and square at its ends: four-sided pieces for `filled`.

    Where a stroke doubles back sharply, as in an N, the nib is lifted and set down again.
    """
    pieces = []
    for stroke in strokes:
        way = np.diff(stroke, axis=0)
        way /= np.maximum(np.hypot(*way.T), 1e-6)[:, None]
        normal = np.stack([-way[:, 1], way[:, 0]], 1) * wide / 2
        for n in range(len(way)):
            start = _join(normal[n], normal[n - 1]) if n else normal[n]
            end = _join(normal[n], normal[n + 1]) if n + 1 < len(way) else normal[n]
            a, b = stroke[n], stroke[n + 1]
            pieces.append(np.stack([a + start, b + end, b - end, a - start]))
    return pieces


def _join(own: np.ndarray, other: np.ndarray) -> np.ndarray:
    """The side of a stroke at a bend, on the line that halves it; its own side where the bend is sharp."""
    straight = 1 + float(own @ other) / float(own @ own)
    return (own + other) / straight if straight > _SHARP else own


def _strokes(char: str, how: Capitals) -> list[np.ndarray]:
    """A letter's strokes in pixels, its foot at 0 and its middle at 0."""
    wide, drawn = _LETTERS[char]
    wide *= how.stretch
    size = np.array([wide / 4, 1 / 8]) * how.high
    out = []
    for stroke in drawn.split("|"):
        points = np.array(
            [[float(n) for n in pair.split(",")] for pair in stroke.lstrip("~").split()]
        )
        points = points * size - (wide * how.high / 2, how.high)
        # The pen's own width is inside the letter's height, so that broad and fine letters are as high.
        points[:, 1] = (points[:, 1] + how.high / 2) * (1 - how.pen / how.high) - how.high / 2
        if stroke[0] == "~":
            points = _rounded(points, how.rounding * how.high, cut=how.cut)
        out.append(points)
    return out


def _rounded(points: np.ndarray, radius: float, *, cut: bool) -> np.ndarray:
    """A bent line with each corner taken as a curve that starts `radius` before it, or halfway if that is nearer.

    With `cut` it is a straight line from where the curve would start to where it would end.
    """
    out = [points[:1]]
    for before, corner, after in zip(points[:-2], points[1:-1], points[2:], strict=True):
        sides = []
        for other, last in ((before, points[0]), (after, points[-1])):
            way = other - corner
            long = float(np.hypot(*way))
            share = 1.0 if np.array_equal(other, last) else 0.5
            sides.append(corner + way * min(radius / max(long, 1e-6), share))
        if cut:
            out.append(np.stack(sides))
            continue
        t = np.linspace(0, 1, 9)[:, None]
        # A little fuller than a parabola, nearer to a quarter of a circle.
        pull = corner + 0.12 * (corner - (sides[0] + sides[1]) / 2)
        out.append((1 - t) ** 2 * sides[0] + 2 * t * (1 - t) * pull + t**2 * sides[1])
    out.append(points[-1:])
    line = np.concatenate(out)
    return line[np.concatenate([[True], np.hypot(*np.diff(line, axis=0).T) > _SAME])]


def _placed(
    strokes: list[np.ndarray], path: np.ndarray, at: float, stray: np.ndarray
) -> list[np.ndarray]:
    """A letter's strokes stood on the path, its middle `at` along, turned with it and a little astray."""
    steps = np.hypot(*np.diff(path, axis=0).T)
    along = np.concatenate([[0], np.cumsum(steps)])
    n = int(np.clip(np.searchsorted(along, at, "right") - 1, 0, len(steps) - 1))
    way = (path[n + 1] - path[n]) / steps[n]
    foot = path[n] + way * (at - along[n])
    lean = stray[0]
    turn = np.array(
        [way + lean * np.array([-way[1], way[0]]), np.array([-way[1], way[0]]) - lean * way]
    )
    high = max(float(np.ptp(np.concatenate(strokes)[:, 1])), 1.0)
    return [(stroke * (1 + stray[1]) + stray[2:] * high) @ turn + foot for stroke in strokes]
