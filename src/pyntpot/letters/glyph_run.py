"""One line of text as outlines, set in a face: kerned, letterspaced, in small capitals, raised.

Key types: `GlyphRun`, a line's words and its width; `RunWord`, one word's letters; `RunGlyph`,
one letter's outline. Key functions: `glyph_run`, which sets one row of a setting, and
`measure_setting`, how wide and tall a setting is.

A character the face lacks is not left as a gap. A sign with a plain likeness is set as that (a
prime as a straight quote), and an accented letter is built from its base letter and the face's own
accent. A character it still cannot set is refused.

It does not place the line on the page, vary it or ink it. `OutlineFont.run` is the spacing a
map's names are written with, unkerned; this one is a plate's.

Invariants: outlines are in the setting's own pixels, the baseline at y zero and y up, x from the
start of the line; every letter is whole, its counters with it; a word is what lies between two
spaces, and its letters are in the order they are read.
"""

import functools
import unicodedata
from dataclasses import dataclass, field

import numpy as np

from pyntpot.letters.faces import face_path
from pyntpot.letters.font import OutlineFont
from pyntpot.letters.font import load as load_font
from pyntpot.letters.setting import Setting
from pyntpot.letters.trace import OUTLINE

#: The size of a small capital, as a share of the type size.
SMALL_CAPITAL = 0.78

#: What a sign is set as in a face that has not got it.
_LIKENESS = {"\u2032": "'", "\u2033": '"', "\u2212": "\u2013", "\u2044": "/"}

#: The spacing accent that stands for each combining one, when a letter has to be built.
_ACCENTS = {
    "\u0300": "`",
    "\u0301": "\u00b4",
    "\u0302": "\u02c6",
    "\u0303": "\u02dc",
    "\u0308": "\u00a8",
}
#: The space between a letter and an accent set over it, in em units.
_ACCENT_GAP = 0.05
#: How far an accent is moved along for each em it is lifted, in a face whose letters lean.
_ACCENT_LEAN = 0.12
#: A letter that is built is a base letter and one accent.
_BUILT_PARTS = 2


@dataclass(frozen=True, eq=False)
class RunGlyph:
    """One letter's outline on its line.

    Attributes:
        contours: Its closed contours, each `(n, 2)`, in pixels with y up.
        centre: Where the middle of its width is along the line.
    """

    contours: tuple[np.ndarray, ...]
    centre: float


@dataclass(frozen=True, eq=False)
class RunWord:
    """One word's letters, and where along the line it starts and ends."""

    glyphs: tuple[RunGlyph, ...]
    start: float
    end: float


@dataclass(frozen=True, eq=False)
class GlyphRun:
    """One line's words, and the width it is set to, which counts the spaces at its ends."""

    words: tuple[RunWord, ...]
    width: float


@dataclass
class _Pen:
    """Where the line has got to, and the word being set."""

    at: float = 0.0
    start: float = 0.0
    glyphs: list[RunGlyph] = field(default_factory=list)
    words: list[RunWord] = field(default_factory=list)

    def end_word(self) -> None:
        """Close the word being set, if there is one."""
        if self.glyphs:
            self.words.append(RunWord(tuple(self.glyphs), self.start, self.at))
        self.glyphs = []


def glyph_run(setting: Setting, text: str | None = None) -> GlyphRun:
    """Set one row of a setting as outlines.

    Args:
        setting: The face, the size, and how the letters are spaced, leaned, lifted and capitalled.
        text: The row; the setting's own text when it is not given.

    Returns:
        The row's words, from x zero.

    Raises:
        ValueError: When the face cannot set a character of the text.
    """
    font = load_font(str(face_path(setting.face)), OUTLINE)
    pen, before = _Pen(), ""
    trailing = 0.0
    for asked in setting.text if text is None else text:
        ch, share = _case(asked, small=setting.small_caps)
        size = setting.size * share
        outline = _outline(font, ch)
        if before:
            pen.at += font.kern(before, outline.ch) * size
        if ch.isspace():
            pen.end_word()
        elif not pen.glyphs:
            pen.start = pen.at
        if outline.contours:
            pen.glyphs.append(_set_down(outline, setting, size, pen.at))
        trailing = setting.tracking * size
        pen.at += outline.advance * size + trailing
        if ch.isspace():
            pen.at += setting.word_space * size
        before = outline.ch
    pen.end_word()
    return GlyphRun(tuple(pen.words), pen.at - trailing)


def measure_setting(setting: Setting) -> tuple[float, float]:
    """How wide a setting is, and how tall its letters stand, in the face it names.

    Args:
        setting: What is set, on an anchor or along a path; which of the two makes no difference.

    Returns:
        The width of its widest row, and the height above the baseline of the tallest ink in its
        first row, both in the setting's pixels. The height is the letters' own: `rise` lifts them
        and is not counted, so a figure is centred on a tick by lowering it half of this.

    Raises:
        ValueError: When the face cannot set a character of the text.
    """
    runs = [glyph_run(setting, row) for row in setting.lines or (setting.text,)]
    letters = [ring for word in runs[0].words for glyph in word.glyphs for ring in glyph.contours]
    top = max((float(ring[:, 1].max()) for ring in letters), default=0.0)
    lifted = setting.rise * setting.size if letters else 0.0
    return max(run.width for run in runs), top - lifted


@dataclass(frozen=True, eq=False)
class _Outline:
    """One character's outline in em units, and the character it is spaced as."""

    ch: str
    advance: float
    contours: tuple[np.ndarray, ...]


def _case(ch: str, *, small: bool) -> tuple[str, float]:
    """The character that is set for one that is asked for, and its share of the type size."""
    capital = ch.upper()
    if small and capital != ch and len(capital) == 1:
        return capital, SMALL_CAPITAL
    return ch, 1.0


def _set_down(outline: _Outline, setting: Setting, size: float, at: float) -> RunGlyph:
    """One letter at its place on the line, leaned and lifted."""
    rings = []
    for ring in outline.contours:
        x, y = ring[:, 0] * size, ring[:, 1] * size
        rings.append(np.stack([at + x + setting.slant * y, y + setting.rise * setting.size], 1))
    return RunGlyph(tuple(rings), at + outline.advance * size / 2)


@functools.lru_cache(maxsize=2048)
def _outline(font: OutlineFont, ch: str) -> _Outline:
    """One character's outline, from the face, from a likeness or built from its parts.

    Raises:
        ValueError: When the face cannot set it.
    """
    known = ch if font.has(ch) else _LIKENESS.get(ch, ch)
    if font.has(known):
        glyph = font.glyph(known)
        return _Outline(known, glyph.advance, tuple(np.asarray(path) for path in glyph.paths))
    built = _built(font, ch)
    if built is None:
        raise ValueError(f"the face {font.name} has no {ch!r} (U+{ord(ch):04X})")
    return built


def _built(font: OutlineFont, ch: str) -> _Outline | None:
    """An accented letter made of its base letter and the face's own accent, or None."""
    parts = unicodedata.normalize("NFD", ch)
    accent = _ACCENTS.get(parts[-1], "")
    if len(parts) != _BUILT_PARTS or not accent or not (font.has(parts[0]) and font.has(accent)):
        return None
    base, mark = font.glyph(parts[0]), font.glyph(accent)
    letter = [np.asarray(path) for path in base.paths]
    over = [np.asarray(path) for path in mark.paths]
    (left, _), (right, top) = _box(letter)
    (mark_left, foot), (mark_right, _) = _box(over)
    middle = (left + right - mark_left - mark_right) / 2 + _ACCENT_LEAN * top
    shift = np.array([middle, top + _ACCENT_GAP - foot])
    return _Outline(parts[0], base.advance, (*letter, *(ring + shift for ring in over)))


def _box(rings: list[np.ndarray]) -> tuple[tuple[float, float], tuple[float, float]]:
    """The least and the greatest corner of some contours."""
    points = np.concatenate(rings)
    low, high = points.min(0), points.max(0)
    return (float(low[0]), float(low[1])), (float(high[0]), float(high[1]))
