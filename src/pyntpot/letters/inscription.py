"""Lettering a picture in a period face: outlines filled, strayed from and inked.

Key functions: `inscribe`, which lays settings on a picture; `lettering_density`, the ink they lay as
an array, for `composite` or a wash.

This is the way for an engraver's roman, a copperplate or a joined cursive, whose thicks and thins and
joins a nib run along a centre line would lose. `write_over` is the way for a plain hand in pen strokes, and `Hand.cover`
for letters washed with a brush.

It does not wrap or place text (`paragraph` and `mixed_line` do the first), choose a face, or lift the
paint underneath.

Invariants: a `Setting` is in render pixels, its size too, and an `InkingStyle` in full-size ones; the
hand of one setting is drawn from the seed, its text and its place, so adding a setting moves no
other; the image passed in is not written into.
"""

import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.colour import Colour
from pyntpot.ink.keyed import keyed_rng, uniform_at
from pyntpot.ink.noise import F32
from pyntpot.ink.polyline import Point
from pyntpot.ink.sheet import Sheet, rgb
from pyntpot.letters.faces import is_joined
from pyntpot.letters.glyph_run import GlyphRun, RunWord, glyph_run
from pyntpot.letters.inking import ENGRAVED, InkingStyle
from pyntpot.letters.letter_ink import LaidWord, word_density
from pyntpot.letters.setting import Setting
from pyntpot.letters.wander import wandered

#: How far apart the rows of a setting's `lines` are, in type sizes: `Hand`'s own.
_ROW_LEADING = 1.06
#: The part of a width that lies before where a text is held.
_HELD = {"start": 0.0, "middle": 0.5, "end": 1.0}
#: Added before a place is rounded down, so a centre on a half pixel is the same place at every scale.
_KEY_NUDGE = 0.25
_IMAGE_NDIM = 3
#: One step across the page.
_ACROSS = np.array([1.0, 0.0])
_SEEDS = 1 << 40

type _Laid = tuple[tuple[slice, slice], np.ndarray]


@dataclass(frozen=True, eq=False)
class _Line:
    """A line to write along, run on straight past both ends.

    `along` is each point's distance from where the text's own line starts; `turns` is the angle at
    the middle of each segment, and `middles` where those are.
    """

    points: np.ndarray
    along: np.ndarray
    turns: np.ndarray
    middles: np.ndarray

    def at(self, place: np.ndarray | float) -> tuple[np.ndarray, np.ndarray]:
        """The points at some distances along, `(..., 2)`, and the line's angle there."""
        x, y = (np.interp(place, self.along, self.points[:, k]) for k in (0, 1))
        return np.stack([x, y], -1), np.interp(place, self.middles, self.turns)


def lettering_density(
    settings: Sequence[Setting], sheet: Sheet, inking: InkingStyle = ENGRAVED, *, seed: int = 0
) -> np.ndarray:
    """The ink some settings lay, for laying with `composite`.

    Args:
        settings: What is written and where, in render pixels. A setting with no `face` is filled in the
            print hand. Each of its `lines` is a row, 1.06 of the size below the last. Its `ink` and
            `backing_wash` are not read.
        sheet: The paper it is written on, whose tooth a pencil shows and whose `scale` the inking follows.
        inking: What the hand and the ink do: `ENGRAVED`, `PENNED`, `PENCILLED`, `CRAYONED` or one
            made from them.
        seed: Which hand, among all that would write it.

    Returns:
        The ink, 0 to 1, `(h, w)`, `float32`. What runs off the sheet is cut.

    Raises:
        ValueError: When a face cannot write a character, or a face's name is not one the package carries.
    """
    out = np.zeros((sheet.h, sheet.w), F32)
    for setting in settings:
        for at, dens in _laid(setting, sheet, inking, seed):
            out[at] += (1 - out[at]) * dens
    return out


def inscribe(
    image: np.ndarray,
    settings: Sequence[Setting],
    sheet: Sheet,
    inking: InkingStyle = ENGRAVED,
    *,
    seed: int = 0,
) -> np.ndarray:
    """Letter a picture in the faces its settings name, and return the result.

    Args:
        image: The picture, `(h, w, 3)` float in 0 to 1; not written into.
        settings: What is written and where, in the image's pixels. A setting with no `face` is filled
            in the print hand. Each of its `lines` is a row, 1.06 of the size below the last. An `ink`
            of `"label"` is the inking's own; any other is a `#rrggbb`. `backing_wash` is not read.
            A joined face is bent along its `path`, and is seen to be where the curve's radius is
            under four times the size.
        sheet: The paper the picture was painted on, whose tooth a pencil shows and whose `scale` the
            inking follows.
        inking: What the hand and the ink do: `ENGRAVED`, `PENNED`, `PENCILLED`, `CRAYONED` or one
            made from them.
        seed: Which hand, among all that would write it.

    Returns:
        A new `(h, w, 3)` array of the image's dtype promoted with `float32`.

    Raises:
        ValueError: When `image` is not `(h, w, 3)` of the sheet's size, an `ink` is neither `"label"` nor
            a colour, a face cannot write a character, or a face's name is not one the package carries.
    """
    if image.ndim != _IMAGE_NDIM or image.shape != (sheet.h, sheet.w, 3):
        raise ValueError(f"image must be the sheet's {(sheet.h, sheet.w, 3)}, got {image.shape}")
    out = image.astype(np.result_type(image, F32))
    for setting in settings:
        colour = rgb(inking.ink if setting.ink == "label" else Colour(setting.ink))
        for at, dens in _laid(setting, sheet, inking, seed):
            out[at] += (colour - out[at]) * dens[..., None]
    return out


def _laid(setting: Setting, sheet: Sheet, inking: InkingStyle, seed: int) -> Iterator[_Laid]:
    """The ink of each word of a setting that reaches the sheet, and where it lies."""
    runs = [glyph_run(setting, row) for row in setting.lines or (setting.text,)]
    width = max(run.width for run in runs)
    x, y = setting.path[0] if setting.path is not None else (setting.anchor or (0.0, 0.0))
    start = (float(x), float(y))
    key = _place_key(start, sheet.scale)
    for row, run in enumerate(runs):
        own = int(keyed_rng(seed, setting.text, *key, row).integers(_SEEDS))
        line, before = _line(setting, start, row, width)
        strayed = wandered(run, setting.size, own, inking.wander)
        before += (width - run.width) * _HELD[setting.align]
        dips = _dips(run, setting.size, inking, own)
        for word, dipped in zip(strayed.words, dips, strict=True):
            laid = word_density(_on_line(word, dipped, setting, line, before), sheet, inking, own)
            if laid is not None:
                yield laid


def _place_key(place: Point, scale: float) -> tuple[int, int]:
    """The full-size pixel a place is in, which names the setting there whatever the scale."""
    x, y = (math.floor(value / scale + _KEY_NUDGE) for value in place)
    return x, y


def _line(setting: Setting, start: Point, row: int, width: float) -> tuple[_Line, float]:
    """The line a row is written along, and how far along it the setting's left edge is."""
    held = _HELD[setting.align]
    if setting.path is None:
        at = np.array([start[0], start[1] + row * _ROW_LEADING * setting.size])
        points, before = np.stack([at, at + _ACROSS]), -held * width
    else:
        points = _without_repeats(np.asarray(setting.path, np.float64))
        before = held * max(float(np.hypot(*np.diff(points, axis=0).T).sum()) - width, 0.0)
    steps = np.diff(points, axis=0)
    first, last = (step / np.hypot(*step) for step in (steps[0], steps[-1]))
    far = width + setting.size * 4
    points = np.concatenate([[points[0] - first * far], points, [points[-1] + last * far]])
    steps = np.diff(points, axis=0)
    along = np.concatenate([[0.0], np.cumsum(np.hypot(*steps.T))]) - far
    turns = np.unwrap(np.arctan2(steps[:, 1], steps[:, 0]))
    return _Line(points, along, turns, (along[1:] + along[:-1]) / 2), before


def _without_repeats(points: np.ndarray) -> np.ndarray:
    """A path with no point where the last one was; a path of one place runs across the page."""
    kept = points[np.concatenate([[True], np.any(np.diff(points, axis=0) != 0, axis=1)])]
    return kept if len(kept) > 1 else np.stack([kept[0], kept[0] + _ACROSS])


def _on_line(
    word: RunWord, dipped: float, setting: Setting, line: _Line, before: float
) -> LaidWord:
    """A word put where it lies: bent along the line if its face is joined, or turned a letter at a time."""
    joined = is_joined(setting.face)
    rings = []
    for glyph in word.glyphs:
        for ring in glyph.contours:
            held = ring[:, 0] if joined else np.full(len(ring), glyph.centre)
            on, turn = line.at(before + held)
            cos, sin, x, y = np.cos(turn), np.sin(turn), ring[:, 0] - held, ring[:, 1]
            rings.append(on + np.stack([x * cos + y * sin, x * sin - y * cos], 1))
    start, _ = line.at(before + word.start)
    _, turn = line.at(before + (word.start + word.end) / 2)
    return LaidWord(
        tuple(rings), setting.size, (float(start[0]), float(start[1])), float(turn), dipped
    )


def _dips(run: GlyphRun, size: float, inking: InkingStyle, seed: int) -> list[float]:
    """How far the pen has written on its dip at the start of each word, in type sizes.

    It is dipped before a word that would take it past what a dip carries, and never inside one.
    """
    carries = inking.dip_em * (0.8 + 0.4 * uniform_at(seed, np.arange(len(run.words) + 1)))
    dipped_at = -0.5 * float(carries[-1]) * float(uniform_at(seed, len(run.words) + 1))
    out = []
    for word, carried in zip(run.words, carries, strict=False):
        start, end = word.start / size, word.end / size
        if out and end - dipped_at > carried:
            dipped_at = start
        out.append(start - dipped_at)
    return out
