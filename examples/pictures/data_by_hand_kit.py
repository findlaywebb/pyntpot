"""What the charts drawn by hand share: a sheet of old paper, and what a hand does to it.

`Plate` is a page designed in full-size pixels and painted at any scale: `tint` rubs in crayon,
`paint` lays a density, `ink` draws lines with a pen, `letter` writes, and `age` is what a hundred
and fifty years do to paper after the ink is dry: it browns from its edges, takes thumb marks and
spots, and wears white where it was folded. `brush_marks` is the streaks a loaded brush leaves
in a flat colour. `noise` is soft noise at a size.

It is a helper, not a picture.
"""

import dataclasses
import functools
from collections.abc import Sequence
from pathlib import Path
from typing import Self

import numpy as np

from pyntpot.ink import (
    Canvas,
    Colour,
    PaperStyle,
    Pen,
    Sheet,
    blurred,
    composite,
    ink_lines,
    paper_plate,
    ramp,
    resized,
    rgb,
    save_image,
)
from pyntpot.letters import InkingStyle, Setting, inscribe, measure_setting, mixed_line

#: A lithographer's black, which is a warm one.
BLACK = "#231c18"
#: What old paper browns to, as a share of the light it still gives back.
TOAST = np.array([0.80, 0.66, 0.46], np.float32)
#: Soot and thumbs.
SOIL = np.array([0.62, 0.58, 0.52], np.float32)

#: The share of the spots that fall by themselves.
_STRAY = 0.6

type Line = np.ndarray | Sequence[tuple[float, float]]


def noise(shape: tuple[int, int], cell: tuple[float, float], seed: int) -> np.ndarray:
    """Soft noise from 0 to 1, its lumps about `cell` pixels down and across."""
    h, w = shape
    rng = np.random.default_rng(seed)
    rows, columns = (max(round(n / c), 1) + 3 for n, c in zip(shape, cell, strict=True))
    small = rng.random((rows, columns)).astype(np.float32)
    tall, wide = (round(n * max(c, 1)) + 1 for n, c in zip(small.shape, cell, strict=True))
    big = resized(small, w=wide, h=tall)
    down, across = (int(rng.integers(max(a - b, 1))) for a, b in zip(big.shape, shape, strict=True))
    return np.clip(big[down : down + h, across : across + w], 0, 1)


@dataclasses.dataclass(frozen=True)
class Folds:
    """Where a sheet was folded, as shares of its width and height, and how worn the folds are."""

    across: tuple[float, ...] = ()
    down: tuple[float, ...] = ()
    wear: float = 1.0


@dataclasses.dataclass(frozen=True)
class Plate:
    """A sheet of paper and what is on it so far, every length in full-size pixels."""

    sheet: Sheet
    style: PaperStyle
    image: np.ndarray
    bare: np.ndarray

    @classmethod
    def blank(cls, w: int, h: int, *, scale: float, seed: int, tint: str) -> Self:
        """Clean paper, `w` by `h` full-size pixels, painted at a scale."""
        style = PaperStyle(
            paper_hex=Colour(tint),
            paper_tooth=0.05,
            paper_worn=0.0,
            paper_vignette=0.0,
            paper_foxing=0.0,
        )
        sheet = Sheet(
            w=round(w * scale), h=round(h * scale), gran_px=3.0, seed=seed, fibre=0.3, scale=scale
        )
        paper = paper_plate(sheet, Canvas.pixels(w=sheet.w, h=sheet.h), style)
        return cls(sheet, style, paper, paper)

    @property
    def shape(self) -> tuple[int, int]:
        """Its height and width in render pixels."""
        return self.sheet.h, self.sheet.w

    def scaled(self, lines: Sequence[Line]) -> list[np.ndarray]:
        """Lines in full-size pixels, where they lie on the sheet."""
        return [np.asarray(line, np.float64) * self.sheet.scale for line in lines]

    def paint(self, layers: Sequence[tuple[np.ndarray, str, float]]) -> Self:
        """The plate with colours glazed over it: each a density, a colour and how clear it is."""
        stack = [
            (np.clip(d, 0, 1).astype(np.float32), rgb(Colour(c)), clear) for d, c, clear in layers
        ]
        return dataclasses.replace(self, image=composite(list(stack), self.image, self.style))

    def cover(self, density: np.ndarray, colour: str | np.ndarray) -> Self:
        """The plate with an opaque ink or body colour on it, hiding what is under it."""
        ink = rgb(Colour(colour)) if isinstance(colour, str) else colour
        laid = np.clip(density, 0, 1).astype(np.float32)[..., None]
        return dataclasses.replace(self, image=self.image + (ink - self.image) * laid)

    def ink(self, lines: Sequence[Line], pen: Pen, colour: str = BLACK, *, seed: int = 0) -> Self:
        """The plate with lines drawn on it."""
        if not lines:
            return self
        return self.cover(ink_lines(self.scaled(lines), pen, self.sheet, seed=seed), colour)

    def letter(self, words: Sequence[Setting], how: InkingStyle, *, seed: int = 0) -> Self:
        """The plate with words written on it, placed and sized in full-size pixels."""
        k = self.sheet.scale
        placed = [
            dataclasses.replace(
                each,
                text=printed(each.text),
                size=each.size * k,
                anchor=None if each.anchor is None else (each.anchor[0] * k, each.anchor[1] * k),
                path=None if each.path is None else np.asarray(each.path) * k,
            )
            for each in words
        ]
        written = inscribe(self.image, placed, self.sheet, how, seed=seed)
        return dataclasses.replace(self, image=written.astype(np.float32))

    def age(self, *, seed: int, folds: Folds | None = None, toned: float = 1.0) -> Self:
        """The plate after a century and a half: browned, handled, spotted and worn at its folds."""
        k, shape = self.sheet.scale, self.shape
        y, x = np.mgrid[0 : shape[0], 0 : shape[1]].astype(np.float32) / k
        edge = np.minimum(
            np.minimum(x, 1.6 * (shape[1] / k - x)), np.minimum(1.8 * y, shape[0] / k - y)
        )
        cloud = noise(shape, (520 * k, 700 * k), seed)
        cloud = 0.6 * cloud + 0.4 * noise(shape, (130 * k, 170 * k), seed + 1)
        brown = 0.13 * ramp(cloud, 0.25, 0.9)
        brown += 0.36 * ramp(cloud, 0.35, 0.85) * np.exp(-edge / (6 + 34 * cloud))
        brown += 0.13 * np.exp(-edge / 5)
        brown += 0.55 * _spots(shape, k, seed + 2)
        soil = 0.07 * ramp(noise(shape, (26 * k, 90 * k), seed + 3), 0.60, 1.0)
        soil *= ramp(noise(shape, (300 * k, 300 * k), seed + 5), 0.5, 0.95)
        image = self.image * _dyed(brown * toned, TOAST) * _dyed(soil * toned, SOIL)
        aged = dataclasses.replace(self, image=image.astype(np.float32))
        return aged if folds is None else aged._folded(folds, seed + 4)

    def _folded(self, folds: Folds, seed: int) -> Self:
        """The plate opened out again after years folded: a ridge, a line of dirt and lost ink."""
        k, shape = self.sheet.scale, self.shape
        y, x = np.mgrid[0 : shape[0], 0 : shape[1]].astype(np.float32) / k
        image, bare = self.image, self.bare * _dyed(np.full(shape, 0.10, np.float32), TOAST)
        ways = [(x, f * shape[1] / k, True) for f in folds.across]
        ways += [(y, f * shape[0] / k, False) for f in folds.down]
        for n, (at, middle, upright) in enumerate(ways):
            run = functools.partial(_along, shape, upright=upright)
            off = (
                at
                - middle
                - 2.4 * (run(420 * k, seed + 10 * n) - 0.5)
                - 1.0 * (run(24 * k, seed + 10 * n + 1) - 0.5)
            )
            ridge = 1 + 0.030 * np.exp(-np.abs(off) / 9) * np.sign(off)
            ridge += 0.014 * np.exp(-np.abs(off) / 70) * np.sign(off)
            dirt = (
                folds.wear
                * np.exp(-((off / 1.5) ** 2))
                * (0.12 + 0.36 * run(33 * k, seed + 10 * n + 2))
            )
            dirt += (
                folds.wear * 0.07 * np.exp(-np.abs(off + 2) / 7) * run(90 * k, seed + 10 * n + 3)
            )
            image = image * ridge[..., None] * _dyed(dirt, SOIL * TOAST)
            broken = (
                run(5 * k, seed + 10 * n + 4) * 0.35
                + run(17 * k, seed + 10 * n + 6) * 0.35
                + run(120 * k, seed + 10 * n + 5) * 0.5
            )
            broken = ramp(broken, 0.62, 0.86)
            lost = folds.wear * broken * np.exp(-(((off - 1.2) / 1.5) ** 2))
            image += (bare - image) * np.clip(lost, 0, 1)[..., None]
        return dataclasses.replace(self, image=np.clip(image, 0, 1).astype(np.float32))

    def write(self, path: Path) -> Path:
        """Save the plate as a picture, and return where."""
        save_image(np.clip(self.image, 0, 1), path, seed=self.sheet.seed)
        return path


def _along(shape: tuple[int, int], cell: float, seed: int, *, upright: bool) -> np.ndarray:
    """Noise that changes along a fold and not across it."""
    n = shape[0] if upright else shape[1]
    line = noise((n, 1), (cell, 1), seed)
    return line if upright else line.T


def _dyed(amount: np.ndarray, colour: np.ndarray) -> np.ndarray:
    """What to multiply a picture by to stain it, by amount, towards a colour."""
    return 1 - np.clip(amount, 0, 1)[..., None] * (1 - colour)


def _spots(shape: tuple[int, int], k: float, seed: int) -> np.ndarray:
    """Foxing: small brown spots with a soft edge, in loose company."""
    rng = np.random.default_rng(seed)
    out = np.zeros(shape, np.float32)
    h, w = shape
    homes = rng.random((7, 2)) * (h, w)
    for _ in range(max(round(h * w / k**2 / 42_000), 4)):
        home = homes[rng.integers(len(homes))]
        cy, cx = rng.random(2) * (h, w) if rng.random() < _STRAY else rng.normal(home, 190 * k)
        r = k * (1.1 + 6 * rng.random() ** 5)
        far = int(r * 4) + 2
        top, left = max(int(cy) - far, 0), max(int(cx) - far, 0)
        foot, right = min(int(cy) + far, h), min(int(cx) + far, w)
        if foot <= top or right <= left:
            continue
        y, x = np.mgrid[top:foot, left:right]
        d = np.hypot(y - cy, x - cx) / r
        spot = rng.uniform(0.15, 0.8) * (
            0.7 * np.exp(-((d / 0.8) ** 4)) + 0.3 * np.exp(-((d / 1.9) ** 2))
        )
        part = out[top : top + y.shape[0], left : left + y.shape[1]]
        np.maximum(part, spot, out=part)
    return out


@dataclasses.dataclass(frozen=True)
class Brushing:
    """How a flat colour was brushed on: how wide a stroke is, how far it goes, how streaky it is."""

    wide_px: float
    long_px: float
    streak: float = 0.5


def brush_marks(
    across: np.ndarray, along: np.ndarray, how: Brushing, *, seed: int
) -> tuple[np.ndarray, np.ndarray]:
    """How thick a brushed colour lies, about 1, and how dry the brush was, 0 to 1, over a shape.

    Each pixel's place `across` and `along` the strokes is in full-size pixels. Each stroke lies a
    little over the last, so there is a darker seam between two; it is loaded at its start, thins, and
    runs dry at its end; and the bristles leave lines in it.
    """
    rng = np.random.default_rng(seed)
    wander = np.interp(along, np.arange(0, 12_000, 90.0), rng.normal(0, 0.10 * how.wide_px, 134))
    place = (across + wander) / how.wide_px + 500
    lane = np.floor(place).astype(int) % 997
    inside = place - np.floor(place)
    load, start, shade = rng.random(997), rng.random(997), rng.normal(0, 1, 997)
    gone = (along / (how.long_px * (0.7 + 0.6 * load[lane])) + start[lane]) % 1
    seam = np.exp(-inside * how.wide_px / 2.2) + 0.5 * np.exp(-(1 - inside) * how.wide_px / 3.0)
    hairs = np.zeros_like(place, dtype=np.float32)
    for cell, share in ((1.6, 0.30), (4.0, 0.42), (11.0, 0.28)):
        lines = rng.random((41, 2048)).astype(np.float32)
        u = (across + 0.4 * wander) / cell + 9000
        hairs += share * _sampled(lines, along / (how.long_px * 0.35) + 3, u)
    uneven = 0.30 * seam + 0.9 * (hairs - 0.5) - 0.28 * (gone - 0.5) + 0.11 * shade[lane]
    thick = np.clip(1 + how.streak * uneven, 0, None).astype(np.float32)
    return thick, (ramp(gone, 0.55, 1.0) * (0.5 + hairs)).astype(np.float32)


def _sampled(table: np.ndarray, v: np.ndarray, u: np.ndarray) -> np.ndarray:
    """A table of noise read between its cells, wrapping round at its edges."""
    rows, columns = table.shape
    v0, u0 = np.floor(v).astype(int), np.floor(u).astype(int)
    fv, fu = v - v0, u - u0
    fv, fu = fv * fv * (3 - 2 * fv), fu * fu * (3 - 2 * fu)
    rows_at, columns_at = (v0 % rows, (v0 + 1) % rows), (u0 % columns, (u0 + 1) % columns)
    top, low = (table[r, columns_at[0]] * (1 - fu) + table[r, columns_at[1]] * fu for r in rows_at)
    return (top * (1 - fv) + low * fv).astype(np.float32)


def printed(text: str) -> str:
    """A text as a printer sets it: a curled apostrophe, and a long dash for two hyphens."""
    return text.replace("'", "\u2019").replace("--", "\u2014")


def turned(word: Setting, reads: float) -> Setting:
    """A word about its anchor, reading the way of an angle in degrees with y down."""
    x, y = word.anchor or (0.0, 0.0)
    way = np.array([np.cos(np.radians(reads)), np.sin(np.radians(reads))])
    foot = np.array([x, y]) + 0.33 * word.size * np.array([-way[1], way[0]])
    path = np.stack([foot - way * 2 * word.size, foot + way * 2 * word.size])
    return dataclasses.replace(word, anchor=None, path=path, align="middle")


def raised(word: Setting) -> list[Setting]:
    """A word with some of its letters lifted, as in "9.bre": `^` lifts them and the next sets them down."""
    x, y = word.anchor or (0.0, 0.0)
    out = []
    for n, text in enumerate(printed(word.text).split("^")):
        if not text:
            continue
        size = word.size * (0.66 if n % 2 else 1.0)
        piece = dataclasses.replace(word, text=text, size=size, anchor=(x, y), rise=0.62 * (n % 2))
        out.append(piece)
        x += measure_setting(piece)[0] + 0.04 * word.size
    return out


def in_a_line(pieces: Sequence[Setting]) -> list[Setting]:
    """Pieces of different sizes or faces set end to end, on the first one's anchor and by its align."""
    return list(mixed_line([dataclasses.replace(p, text=printed(p.text)) for p in pieces]))


def offset(plate: Plate, at: float, strength: float) -> Plate:
    """The plate with the ghost of its own ink, set off on the other side of a fold in a closed book.

    `at` is where the fold is, as a share of the width.
    """
    dark = np.clip(1 - plate.image.mean(-1) / np.maximum(plate.bare.mean(-1), 0.2), 0, 1)
    w = dark.shape[1]
    ghost = np.zeros_like(dark)
    middle = round(at * w)
    reach = min(middle, w - middle)
    ghost[:, middle - reach : middle + reach] = dark[:, middle - reach : middle + reach][:, ::-1]
    ghost = blurred(ghost, 1.6 * plate.sheet.scale) * (0.4 + 0.6 * plate.sheet.paper)
    image = plate.image * _dyed(strength * ghost, SOIL)
    return dataclasses.replace(plate, image=image.astype(np.float32))
