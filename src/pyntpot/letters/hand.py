"""The hand: it writes a setting in a real face, a little differently each time.

Key types: `Hand`, which opens the face a `FaceStyle` names and writes a
`Setting` as `Mark`s or fills it as a coverage mask, and measures text in that face; the `Setting` and `Mark`
it trades in live in `letters.setting`.

The face gives the proportions, which is the whole reason for taking one: a
stroke font is a skeleton somebody plotted and a handwriting face is a hand
somebody drew. What the hand adds is everything a designed face has no way to
say, because a font is by construction the same shape every time: a letter
leans a shade differently in every word, a baseline drifts, and the pen is
never held at quite the same angle twice. Every one of those draws comes from
the generator the caller passes to `write`, so the caller decides what an
instance is seeded by and may carry the same generator on into whatever else it
draws beside the text: `generator` makes one, `stroke` wanders a line the
caller drew along it with the same hand.

The caller's generator gives a name only what belongs to the whole name: the
pen's tilt, a flat block's tilt, and one seed. Each glyph then draws from a
generator of its own, keyed by that seed, the glyph's row, its place in the row
(spaces counted) and its character (`ink.keyed`). A glyph whose strokes change is
written differently itself and leaves every other glyph of the name, and
whatever the caller draws after the name, as they were.

`cover` sets the same letters as shapes to be washed, not strokes to be inked. It takes the
draws `write` takes, so a title may be filled and then inked over, and it varies a glyph whole:
all of its contours take one glyph's draws, so a counter stays where it is in its letter.

A sign the face lacks is set as a plain likeness where the face has one (a prime as a straight
quote). Any other character it lacks is left as a gap, and a warning is logged that names the
character and the text. Nothing is raised, because a map's names come from outside.

It does not choose where a name sits, which way along a line it reads, how far
it is lifted off a feature or which ink a class of feature takes: those arrive
in the setting. It draws no furniture and it never reverses or lifts a path.

Invariants: one `write` takes the same draws from the caller's generator
whatever it writes along a line (the pen's tilt, then the glyphs' seed) and
whatever it writes flat (the pen's tilt, the block's tilt, then the glyphs'
seed); a glyph's own draw order is fixed (its drift, then for each of its
strokes the lean, scale, rotation, nudge and wobble); so the same setting and a
generator in the same state write the same marks, and a glyph's marks depend on
no other glyph's strokes; a stroke written along a line carries its glyph's tangent
angle as `Mark.line_angle` and a flat one carries 0; `measure` is the face's own width, with no padding.
"""

import logging
import math
from collections.abc import Iterator, Sequence

import numpy as np

from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.polyline import Point, cumulative_length, deform_line
from pyntpot.ink.raster import fill_cov
from pyntpot.ink.sheet import Canvas
from pyntpot.letters.faces import face_path
from pyntpot.letters.font import OutlineFont
from pyntpot.letters.font import load as load_font
from pyntpot.letters.setting import Mark, Setting
from pyntpot.letters.style import FaceStyle, HandStyle
from pyntpot.letters.trace import OUTLINE

log = logging.getLogger(__name__)

#: The mask a seed is cut to, so it is a non-negative 31-bit number.
_SEED_MASK = 0x7FFFFFFF

#: The glyphs' seed is drawn below this, so it is a non-negative 63-bit number.
_GLYPH_SEEDS = 1 << 63

#: The fewest points a line can be wandered along: it needs two ends.
_LINE_ENDS = 2

#: How far a flat block's rows sit apart, as a share of the type size.
_ROW_LEADING = 1.06


class Hand:
    """The writer: a real face, per-instance variation, and marks to stroke.

    Args:
        face: Which face to open and how a glyph becomes a pen path.
        hand: The style whose `label_seed` every generator is mixed with.
        trace: The trace, `centreline` or `outline`; the face style's when not given.

    Attributes:
        trace: `centreline` or `outline`, the way a glyph becomes a pen path.
        font: The opened face, traced by `trace`.
        seed: The style's `label_seed`, mixed into every generator.
    """

    def __init__(self, face: FaceStyle, hand: HandStyle, trace: str | None = None) -> None:
        """Open the face the style names."""
        self.trace = trace or face.label_trace
        self.font = load_font(str(face_path(face.label_face)), self.trace)
        self.seed = int(hand.label_seed)

    def measure(self, text: str, size: float, tracking: float = 0.0) -> tuple[float, float]:
        """How wide and how tall a text is set, from the face's own metrics.

        Args:
            text: What is set.
            size: The type size, in display pixels.
            tracking: Extra letter spacing, in em units.

        Returns:
            The set width and the height, with no room added around them.
        """
        return self.font.measure(text, size, tracking)

    def generator(self, seed: int) -> np.random.Generator:
        """This instance's own generator: the style's seed mixed with the caller's.

        Every draw a name makes comes from here, so an unchanged set of names letters
        identically on every render and a deliberate reshuffle is one number in
        the style.
        """
        return np.random.default_rng((self.seed ^ int(seed)) & _SEED_MASK)

    def stroke(self, points: list[Point], rng: np.random.Generator, amount: float) -> list[Point]:
        """A hand's own wander along a line the caller drew, a different curve every instance.

        Args:
            points: The line, in display pixels; its ends stay where they were.
            rng: The generator the wander is drawn from.
            amount: How far it wanders; nothing is drawn when it is not positive.

        Returns:
            The wandered line, or a copy of it when `amount` is not positive or
            the line has fewer than two points.
        """
        if amount <= 0 or len(points) < _LINE_ENDS:
            return list(points)
        got = deform_line(points, (rng, amount * 0.14, 2, 0.55, amount * 1.3, 1.4))
        return [(float(x), float(y)) for x, y in got]

    def write(self, setting: Setting, rng: np.random.Generator) -> list[Mark]:
        """A setting as one mark a glyph stroke, in display pixels.

        Args:
            setting: What to write and how it is set.
            rng: The generator the name's own draws come from: the pen's tilt, a
                flat block's tilt and the seed of the glyphs' generators. It is
                left positioned after those, wherever the glyphs took their draws.

        Returns:
            The glyph marks, in the order the pen lays them down.
        """
        pen = _pen_tilt(rng)
        strokes = self._set(setting, rng, whole=False)
        return [
            Mark(
                pts=pts,
                role="glyph",
                ink=setting.ink,
                size=setting.size,
                pen=pen,
                line_angle=line_angle,
                backing_wash=setting.backing_wash,
            )
            for pts, line_angle in strokes
        ]

    def cover(self, setting: Setting, rng: np.random.Generator, *, w: int, h: int) -> np.ndarray:
        """A setting's letters filled, as a coverage mask for `wash`.

        The letters are the face's own outlines whichever trace the hand writes
        with, each leaned, turned and nudged as `write` does it, and their
        counters are open. From a generator in the same state `write` puts the
        same letters in the same places.

        Args:
            setting: What to fill and how it is set, in the mask's own pixels.
                Its `ink` and `backing_wash` are the pen's and are not read.
            rng: The generator the name's own draws come from. It is left where
                `write` leaves it.
            w: The mask's width, in render pixels.
            h: The mask's height, in render pixels.

        Returns:
            Coverage in 0 to 1, `(h, w)`. What runs off the mask is cut.
        """
        _pen_tilt(rng)
        # The canvas has y up, as a map has, and a setting has y down, as a page has.
        rings = [[(x, h - y) for x, y in pts] for pts, _ in self._set(setting, rng, whole=True)]
        return fill_cov(rings, Canvas.pixels(w=w, h=h))

    def _set(
        self, setting: Setting, rng: np.random.Generator, *, whole: bool
    ) -> list[tuple[list[Point], float]]:
        """A setting's paths with the angle of the line each is on: pen strokes, or whole outlines.

        Raises:
            ValueError: When the setting asks for a face, small capitals, a rise or a word space.
        """
        if setting.face or setting.small_caps or setting.rise or setting.word_space:
            msg = "a hand writes in its own face: lay a setting with a face, small_caps, rise or word_space with inscribe"
            raise ValueError(msg)
        self._tell_of_gaps(setting.lines or (setting.text,))
        if setting.path is not None:
            return self._along(setting, setting.path, rng, whole=whole)
        if setting.anchor is not None:
            return self._flat(setting, setting.anchor, rng, whole=whole)
        return []  # unreachable: a setting is built with one of the two

    def _tell_of_gaps(self, rows: Sequence[str]) -> None:
        """Log a warning for each character of a row that the face can only leave as a gap."""
        for row in rows:
            for ch in dict.fromkeys(row):
                if self.font.likeness(ch) is None and not ch.isspace():
                    msg = "the face %s has no %r (U+%04X), so there is a gap for it in %r"
                    log.warning(msg, self.font.name, ch, ord(ch), row)

    def _face(self, *, whole: bool) -> OutlineFont:
        """The face as this hand traces it, or as whole outlines: opened once, and then kept."""
        return load_font(str(self.font.path), OUTLINE) if whole else self.font

    def _along(
        self,
        setting: Setting,
        walk: Sequence[Point] | np.ndarray,
        rng: np.random.Generator,
        *,
        whole: bool,
    ) -> list[tuple[list[Point], float]]:
        """The text set along a line, each glyph on its own tangent.

        Each stroke comes with its glyph's tangent angle, which the stroke is
        turned by and the nib may be.
        """
        line = [(float(x), float(y)) for x, y in walk]
        cum = cumulative_length(line)
        seed = _glyph_seed(rng)
        out: list[tuple[list[Point], float]] = []
        size, track = setting.size, setting.tracking
        spare = max(cum[-1] - self.font.measure(setting.text, size, track)[0], 0.0)
        start = _held_back(setting.align, spare)
        font = self._face(whole=whole)
        for place, (ch, pen_x, adv, paths) in enumerate(font.run(setting.text, size, track)):
            if not paths:
                continue
            (ox, oy), theta = _on_line(line, cum, start + pen_x + adv * 0.5)
            cos_t, sin_t = math.cos(theta), math.sin(theta)
            words = (seed, 0, place, ch)
            for glyph, own in self._glyph(paths, setting, words, size * 0.02, whole=whole):
                pts = []
                for gx, y in glyph:
                    x = gx - adv * 0.5
                    pts.append((ox + x * cos_t + y * sin_t, oy + x * sin_t - y * cos_t))
                out.append((pts if whole else self.stroke(pts, own, 0.14), theta))
        return out

    def _flat(
        self, setting: Setting, anchor: Point, rng: np.random.Generator, *, whole: bool
    ) -> list[tuple[list[Point], float]]:
        """The text set horizontally from its anchor, one row at a time.

        Each stroke comes with a line angle of 0: the page's horizontal is the
        line a flat block is written along, which the nib is already held to.

        Each row is aligned on the block, not on itself, so a `start` block
        stays flush left and a `middle` block stays centred.
        """
        ax, ay = anchor
        rows = setting.lines or (setting.text,)
        size, track = setting.size, setting.tracking
        width = max(self.font.measure(row, size, track)[0] for row in rows)
        tilt = float(rng.normal(0.0, 0.012))
        cos_t, sin_t = math.cos(tilt), math.sin(tilt)
        seed = _glyph_seed(rng)
        font = self._face(whole=whole)
        out: list[tuple[list[Point], float]] = []
        for index, text in enumerate(rows):
            run = self.font.measure(text, size, track)[0]
            x0 = ax - _held_back(setting.align, width) + _row_pad(setting.align, width, run)
            baseline = ay + index * size * _ROW_LEADING
            for place, (ch, pen_x, _adv, paths) in enumerate(font.run(text, size, track)):
                words = (seed, index, place, ch)
                for glyph, own in self._glyph(paths, setting, words, size * 0.022, whole=whole):
                    pts = []
                    for gx, y in glyph:
                        x = pen_x + gx
                        pts.append((x0 + x * cos_t + y * sin_t, baseline + x * sin_t - y * cos_t))
                    out.append((pts if whole else self.stroke(pts, own, 0.14), 0.0))
        return out

    def _glyph(
        self,
        paths: list[list[Point]],
        setting: Setting,
        words: tuple[int, int, int, str],
        sway: float,
        *,
        whole: bool,
    ) -> Iterator[tuple[list[Point], np.random.Generator]]:
        """A glyph's paths, this time, each with the generator its next draws come from.

        A pen stroke takes draws of its own, one after another. The contours of a
        whole glyph all take the first one's, from a generator started afresh, so
        they move as one shape.
        """
        own = keyed_rng(*words)
        drift = float(own.normal(0.0, sway))
        for nth, path in enumerate(paths):
            if whole and nth:
                own = keyed_rng(*words)
                own.normal(0.0, sway)
            yield [(x, y + drift) for x, y in self._vary(path, setting, own)], own

    def _vary(self, path: list[Point], setting: Setting, rng: np.random.Generator) -> list[Point]:
        """One stroke of a glyph, this time: leaned, scaled, turned and nudged a little."""
        lean = setting.slant + float(rng.normal(0.0, 0.03))
        sx = 1.0 + float(rng.normal(0.0, 0.022))
        sy = 1.0 + float(rng.normal(0.0, 0.028))
        rot = float(rng.normal(0.0, 0.024))
        dx = float(rng.normal(0.0, setting.size * 0.012))
        cos_r, sin_r = math.cos(rot), math.sin(rot)
        out = []
        for x, y in path:
            gx, gy = x * sx, y * sy
            gx += lean * gy
            out.append((gx * cos_r - gy * sin_r + dx, gx * sin_r + gy * cos_r))
        return out


def _pen_tilt(rng: np.random.Generator) -> float:
    """The first draw a name takes: how far off its usual angle the pen is held."""
    return float(rng.normal(0.0, 0.09))


def _glyph_seed(rng: np.random.Generator) -> int:
    """The one draw a name gives its glyphs: the seed their own generators are keyed by."""
    return int(rng.integers(0, _GLYPH_SEEDS))


def _held_back(align: str, width: float) -> float:
    """The share of a width that lies before the part a text is aligned on."""
    if align == "end":
        return width
    return width / 2 if align == "middle" else 0.0


def _row_pad(align: str, width: float, run: float) -> float:
    """How far a row is moved in from its block's left edge."""
    if align == "start":
        return 0.0
    return width - run if align == "end" else (width - run) / 2


def _on_line(line: list[Point], cum: list[float], at: float) -> tuple[Point, float]:
    """The point at an arc length along a line, and the tangent's angle there."""
    at = min(max(at, 0.0), cum[-1])
    i = min(_segment(cum, at), len(line) - 2)
    run = max(cum[i + 1] - cum[i], 1e-9)
    t = (at - cum[i]) / run
    (ax, ay), (bx, by) = line[i], line[i + 1]
    return ((ax + (bx - ax) * t, ay + (by - ay) * t), math.atan2(by - ay, bx - ax))


def _segment(cum: list[float], at: float) -> int:
    """The segment an arc length falls in."""
    lo, hi = 0, len(cum) - 1
    while lo < hi - 1:
        mid = (lo + hi) // 2
        if cum[mid] <= at:
            lo = mid
        else:
            hi = mid
    return lo
