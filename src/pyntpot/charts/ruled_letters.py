"""Capitals ruled in single strokes, as a draughtsman letters a chart with a pen and a set square.

Key function: `ruled_words`, some settings as ruled capitals, in the place and of the width their face would have had.

A face says how wide each word is and so where everything about it goes; here that word is drawn over again in straight
strokes and square corners. The small letters are written as capitals. A word with a character that has no strokes here
is left to its face.

Invariants: a word's strokes are as long from end to end as it measures in its face, or a little longer where the
letters would touch.
"""

import dataclasses
from collections.abc import Sequence

import numpy as np

from pyntpot.ink import (
    Colour,
    Pen,
    Sheet,
    filled,
    ink_lines,
    rgb,
    ruled,
)
from pyntpot.ink.keyed import keyed_rng
from pyntpot.letters import Setting, measure_setting

#: A capital's height and a pen's width in it, for a label and for a title's heavy row, as shares.
_HIGH, _LIGHT, _HEAVY = 0.66, 0.095, 0.165
#: The thinnest pen, in full-size pixels.
_FINEST_PX = 1.4
#: A pencil line at head and foot of a heavy row runs on so far past it, in heights, and is so wide and so grey.
_RUNS_ON, _LEAD_PX, _LEAD = 0.6, 1.1, Colour("#8d867b")
#: How far each way a level word's line goes, and how far apart two rows are, in type sizes.
_FAR, _ROWS_APART = 9e4, 1.06
#: The nearest two letters stand and the most, and the space between two words, as shares of their height.
_CLOSE, _LOOSE, _SPACE, _LOWEST = 0.3, 1.0, 0.62, 0.86
#: One more than the cosine of the sharpest turn a flat nib takes without lifting.
_SHARP = 0.55
#: Two points nearer than this are one.
_SAME = 1e-6
#: How far a letter leans and strays, as a share of its height.
_UNSURE = 0.012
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
    "£": (0.60, "~4,1.8 4,0 1,0 1,8|0,8 4,8|0,4.2 2.8,4.2"),
    "€": (0.62, "~4,1.8 4,0 0.8,0 0.8,8 4,8 4,6.2|0,3.2 3,3.2|0,4.8 3,4.8"),
    "$": (0.60, "~4,1.7 4,0.6 0,0.6 0,3.9 4,3.9 4,7.4 0,7.4 0,6.2|2,-0.6 2,8.6"),
    "%": (
        1.0,
        "~1.2,0.2 2.2,0.2 1.8,2.7 0,2.7 0.4,0.2 1.2,0.2|3.6,-3 0.2,11|~3.2,4.6 4.2,4.6 3.9,7.2 1.8,7.2 2.2,4.6 3.2,4.6",
    ),
    ".": (0.0, "0,7.1 0,8"),
    ",": (0.06, "4,7.6 0,9.2"),
    "-": (0.36, "0,4.2 4,4.2"),
    "\u2014": (0.95, "0,4.2 4,4.2"),
    "'": (0.0, "0,0 0,1.8"),
    '"': (0.2, "0,0 0,1.6|4,0 4,1.6"),
    "(": (0.18, "~4,-0.6 0,1.2 0,6.8 4,8.6"),
    ")": (0.18, "~0,-0.6 4,1.2 4,6.8 0,8.6"),
    "+": (0.50, "0,4.2 4,4.2|2,2.2 2,6.2"),
    "=": (0.50, "0,3.4 4,3.4|0,5 4,5"),
    "/": (0.42, "4,-0.4 0,8.6"),
    ":": (0.0, "0,2.6 0,3.4|0,7.1 0,8"),
    ";": (0.06, "2,2.6 2,3.4|4,7.6 0,9.2"),
    "!": (0.0, "0,0 0,5.6|0,7.1 0,8"),
    "\u00b0": (0.22, "~2,0 4,0 4,1.8 0,1.8 0,0 2,0"),
    "\u2019": (0.06, "4,0 0,1.8"),
    "\u2013": (0.55, "0,4.2 4,4.2"),
    "?": (0.52, "~0,1.8 0,0 4,0 4,3.6 2,3.6 2,5.8|2,7.7 2,8"),
    "È": (0.55, "4,0 0,0 0,8 4,8|0,3.9 3.2,3.9|1,-2.2 2.4,-1"),
    "É": (0.55, "4,0 0,0 0,8 4,8|0,3.9 3.2,3.9|3,-2.2 1.6,-1"),
}


type _Density = tuple[np.ndarray, np.ndarray]


@dataclasses.dataclass(frozen=True, kw_only=True)
class _Capitals:
    """How a line of capitals is ruled: its height, its pen's width, and the corners' and the gaps' size in heights."""

    high: float
    pen: float
    rounding: float
    apart: float
    cut: bool

    def wide(self, text: str) -> float:
        """How wide a line of them is, in pixels."""
        return sum(self.steps(text)) - self.apart * self.high

    def steps(self, text: str) -> list[float]:
        """How far on each letter's successor stands."""
        gap = self.apart * self.high
        return [_SPACE * self.high if c == " " else _LETTERS[c][0] * self.high + gap for c in text]


def ruled_words(
    words: Sequence[Setting], sheet: Sheet, *, heavy_from: float, seed: int
) -> tuple[list[_Density], list[Setting]]:
    """Some settings as ruled capitals, and those that have to be left to their face.

    Args:
        words: The settings, in full-size pixels.
        sheet: The paper.
        heavy_from: The type size from which a word is laid broad, with its corners cut off, between two pencil
            lines, as a title is.
        seed: The seed.

    Returns:
        A density and a colour for the pencil and for each colour of ink, `(h, w)` and `(3,)`, and the settings
        with a character that has no strokes.
    """
    left: list[Setting] = []
    light: dict[tuple[str, float], list[np.ndarray]] = {}
    heavy: dict[str, list[np.ndarray]] = {}
    pencil: list[np.ndarray] = []
    for word in words:
        rows = [row.upper() for row in (word.lines or (word.text,))]
        if any(char != " " and char not in _LETTERS for row in rows for char in row):
            left.append(word)
            continue
        for n, row in enumerate(rows):
            broad = word.size >= heavy_from
            strokes, how = _row(row, word, n, broad=broad, seed=seed)
            if broad:
                heavy.setdefault(word.ink, []).extend(_broad(strokes, how.pen))
                pencil += _guides(strokes, how.high)
            else:
                light.setdefault((word.ink, round(how.pen, 2)), []).extend(strokes)
    laid = _pencilled(pencil, sheet, seed)
    for ink, pieces in heavy.items():
        solid = filled([piece * sheet.scale for piece in pieces], w=sheet.w, h=sheet.h)
        laid.append((0.96 * solid, _colour(ink)))
    for (ink, pen), strokes in light.items():
        nib = dataclasses.replace(Pen.ruling(pen), skip=0.08, dip_px=0.0)
        drawn = ink_lines([stroke * sheet.scale for stroke in strokes], nib, sheet, seed=seed)
        laid.append((drawn, _colour(ink)))
    return laid, left


def _colour(ink: str) -> np.ndarray:
    """The colour of a word's ink, which the painter has given it."""
    return rgb(Colour(ink))


def _row(
    text: str, word: Setting, n: int, *, broad: bool, seed: int
) -> tuple[list[np.ndarray], _Capitals]:
    """One row's strokes, spread to the width it measures in its own face."""
    high = _HIGH * word.size
    pen = _HEAVY * high if broad else max(_LIGHT * high, _FINEST_PX)
    how = _Capitals(high=high, pen=pen, rounding=0.11 if broad else 0.3, apart=0.0, cut=broad)
    if not text.strip():
        return [], how
    source = word.lines[n] if word.lines else word.text
    span = measure_setting(dataclasses.replace(word, text=source, lines=()))[0]
    close = dataclasses.replace(how, apart=_CLOSE).wide(text)
    if close > span:
        # Capitals are broader than the small letters the word was measured in: made lower, before they are let crowd.
        how = dataclasses.replace(how, high=high * max(span / close, _LOWEST))
    apart = _CLOSE
    if len(text.replace(" ", "")) > 1:
        # A letter alone has no gap to spread, whatever its face makes of it.
        tight, loose = (dataclasses.replace(how, apart=gap).wide(text) for gap in (0.0, _LOOSE))
        apart = max((span - tight) / (loose - tight), _CLOSE)
    how = dataclasses.replace(how, apart=apart)
    high = how.high
    if word.path is not None:
        path = np.asarray(word.path, np.float64)
    else:
        x, y = word.anchor or (0.0, 0.0)
        foot = y + n * _ROWS_APART * word.size
        path = np.array([[x - _FAR, foot], [x, foot], [x + _FAR, foot]])
    held = {"start": 0.0, "middle": 0.5, "end": 1.0}[word.align]
    length = float(np.hypot(*np.diff(path, axis=0).T).sum())
    at = _FAR if word.path is None else held * length
    at -= held * how.wide(text)
    rng = keyed_rng(seed, "ruled", text)
    strokes: list[np.ndarray] = []
    for char, step in zip(text, how.steps(text), strict=True):
        if char != " ":
            half = _LETTERS[char][0] * high / 2
            strokes += _placed(_strokes(char, how), path, at + half, rng.normal(0, _UNSURE, 4))
        at += step
    return strokes, how


def _guides(strokes: Sequence[np.ndarray], high: float) -> list[np.ndarray]:
    """The two pencil lines a heavy row was set out between."""
    if not strokes:
        return []
    points = np.concatenate(strokes)
    (left, top), (right, foot) = points.min(axis=0), points.max(axis=0)
    off = _RUNS_ON * high
    return [np.array([[left - off, y], [right + off, y + 0.6]]) for y in (top, foot)]


def _pencilled(lines: list[np.ndarray], sheet: Sheet, seed: int) -> list[_Density]:
    """The pencil lines, if there are any."""
    if not lines:
        return []
    loose = [line * sheet.scale for line in ruled(lines, over_px=8, slack_px=0.8, seed=seed)]
    return [(ink_lines(loose, Pen.pencil(_LEAD_PX), sheet, seed=seed), rgb(_LEAD))]


def _broad(strokes: Sequence[np.ndarray], wide: float) -> list[np.ndarray]:
    """Each stroke as a flat nib's mark, square at its ends: four-sided pieces, `wide` pixels across.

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


def _strokes(char: str, how: _Capitals) -> list[np.ndarray]:
    """A letter's strokes in pixels, its foot at 0 and its middle at 0."""
    wide, drawn = _LETTERS[char]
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
